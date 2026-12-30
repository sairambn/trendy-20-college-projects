"""Comprehensive unit & HTTP integration tests for ResumeLens NLP."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

os.environ["RESUMELENS_QUIET"] = "1"

from app.db import (
    create_job,
    create_resume,
    delete_analysis,
    delete_job,
    delete_resume,
    get_dashboard_stats,
    get_job,
    get_resume,
    init_db,
    list_analyses,
    list_jobs,
    list_resumes,
    update_job,
    update_resume,
)
from app.engine import (
    ALL_SKILLS,
    SKILL_SYNONYMS,
    analyze_resume_against_jd,
    build_idf,
    build_upskilling_roadmap,
    compute_similarity_report,
    compute_tfidf_vector,
    cosine_similarity,
    extract_skills,
    rank_candidates_for_jd,
    score_ats_and_star,
    tokenize,
)
from app.server import create_server


class TestNLPPipeline(unittest.TestCase):
    def test_tokenization_unigrams_bigrams_and_stopwords(self) -> None:
        text = "Built scalable microservices in Python and deployed Kubernetes clusters for the company."
        tokens = tokenize(text, remove_stopwords=True, stem=True, include_bigrams=True)
        self.assertNotIn("and", tokens)
        self.assertNotIn("the", tokens)
        self.assertNotIn("for", tokens)
        self.assertNotIn("company", tokens)  # domain stopword
        self.assertIn("python", tokens)
        self.assertIn("kubernete", tokens)  # stemmed kubernetes (trailing 's' removed)
        # Ensure bigrams are produced with underscore delimiter
        self.assertTrue(any("_" in t for t in tokens))

    def test_tokenization_preserves_tech_symbols(self) -> None:
        tokens = tokenize("Proficient in C++, C#, .NET, Node.js, and CI/CD pipelines.", include_bigrams=False)
        self.assertIn("c++", tokens)
        self.assertIn("c#", tokens)
        self.assertIn(".net", tokens)
        self.assertIn("ci/cd", tokens)

    def test_taxonomy_size_and_synonym_normalization(self) -> None:
        self.assertGreaterEqual(len(ALL_SKILLS), 140)
        self.assertGreaterEqual(len(SKILL_SYNONYMS), 80)

        sample = "Experienced with k8s, postgres, JS, ts, reactjs, sklearn, nlp, pentesting, and CICD."
        extracted = extract_skills(sample)
        skills = set(extracted["skills"])
        for expected in (
            "kubernetes",
            "postgresql",
            "javascript",
            "typescript",
            "react",
            "scikit-learn",
            "natural language processing",
            "penetration testing",
            "ci/cd",
        ):
            self.assertIn(expected, skills, f"Expected normalized skill '{expected}'")
        self.assertEqual(extracted["matched_synonyms"].get("k8s"), "kubernetes")
        self.assertEqual(extracted["matched_synonyms"].get("postgres"), "postgresql")

    def test_no_false_positive_short_terms(self) -> None:
        prose = "We regularly prepare reports and go through great customer reviews."
        skills = set(extract_skills(prose)["skills"])
        self.assertNotIn("r", skills)
        self.assertNotIn("go", skills)


class TestTFIDFAndCosine(unittest.TestCase):
    def test_cosine_identical_and_disjoint_bounds(self) -> None:
        doc_a = tokenize("Python FastAPI PostgreSQL Redis Docker Kubernetes AWS")
        doc_b = tokenize("Bakery pastry flour oven frosting sourdough bread")
        idf = build_idf([doc_a, doc_b])
        vec_a = compute_tfidf_vector(doc_a, idf)
        vec_b = compute_tfidf_vector(doc_b, idf)

        self.assertAlmostEqual(cosine_similarity(vec_a, vec_a), 1.0, places=5)
        self.assertAlmostEqual(cosine_similarity(vec_a, vec_b), 0.0, places=5)
        self.assertEqual(cosine_similarity({}, vec_a), 0.0)

    def test_similarity_report_bounds_and_terms(self) -> None:
        resume = "Engineered Python FastAPI REST APIs with PostgreSQL, Redis, Docker, and Kubernetes on AWS."
        jd = "Seeking Python developer skilled in FastAPI, PostgreSQL, Docker, Kubernetes, Terraform, and Kafka."
        rep = compute_similarity_report(resume, jd)
        self.assertGreaterEqual(rep["cosine_similarity"], 0.0)
        self.assertLessEqual(rep["cosine_similarity"], 1.0)
        self.assertGreater(rep["similarity_percent"], 20.0)
        self.assertTrue(len(rep["shared_terms"]) > 0)
        self.assertTrue(len(rep["missing_terms"]) > 0)


class TestATSStarAndRoadmap(unittest.TestCase):
    def test_star_scoring_distinguishes_strong_vs_weak_bullets(self) -> None:
        strong_resume = """
        Priya Nair
        priya@example.edu | +91 98765 43210 | linkedin.com/in/priya | github.com/priya

        Professional Summary
        Software Engineer with experience building scalable cloud APIs.

        Experience
        - Architected Python FastAPI microservices serving 50,000+ users and reduced latency by 42% using Redis.
        - Automated Docker and Kubernetes CI/CD pipelines, saving ₹18L annually and cutting deploy time by 3x.
        - Built PostgreSQL indexing strategy improving checkout throughput by $1.2M per quarter.

        Skills
        Python, FastAPI, PostgreSQL, Redis, Docker, Kubernetes

        Projects
        - Built an open-source API profiler with 400+ GitHub stars.

        Education
        B.Tech in Computer Science

        Certifications
        AWS Certified Developer
        """
        weak_resume = """
        Summary
        Fresh graduate looking for a role.
        - Worked on a website.
        - Helped with database tasks.
        - Responsible for team meetings.
        """
        strong_audit = score_ats_and_star(strong_resume)
        weak_audit = score_ats_and_star(weak_resume)

        self.assertGreater(strong_audit["ats_score"], weak_audit["ats_score"] + 25)
        self.assertGreater(strong_audit["star_score"], weak_audit["star_score"] + 25)
        self.assertEqual(strong_audit["bullet_summary"]["strong"], strong_audit["bullet_summary"]["total"])
        self.assertTrue(strong_audit["contact"]["email"])
        self.assertTrue(strong_audit["contact"]["phone"])
        self.assertTrue(strong_audit["contact"]["link"])
        self.assertGreaterEqual(strong_audit["bullet_summary"]["quantified"], 3)

    def test_skill_gaps_and_roadmap_prioritization(self) -> None:
        resume = "Skills: Python, SQL, Docker, Git"
        jd = """
        Required Qualifications:
        - Python, SQL, FastAPI, PostgreSQL, Kubernetes
        Preferred / Nice to Have:
        - Terraform, Prometheus
        """
        analysis = analyze_resume_against_jd(resume, jd, job_title="Backend Engineer", candidate_name="Alex")
        matched_names = {s["name"] for s in analysis["skills"]["matched_skills"]}
        missing_names = {s["name"] for s in analysis["skills"]["missing_skills"]}
        bonus_names = {s["name"] for s in analysis["skills"]["bonus_skills"]}

        self.assertIn("python", matched_names)
        self.assertIn("sql", matched_names)
        self.assertIn("kubernetes", missing_names)
        self.assertIn("terraform", missing_names)
        self.assertIn("docker", bonus_names)

        roadmap = analysis["roadmap"]
        self.assertTrue(len(roadmap) >= 4)
        # Critical required items must precede preferred Medium items
        self.assertEqual(roadmap[0]["priority"], "Critical")
        self.assertEqual(roadmap[-1]["priority"], "Medium")
        # Direct helper test
        self.assertEqual(build_upskilling_roadmap([]), [])


class TestDatabaseAndRanking(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test_resumelens.db"
        init_db(self.db_path, seed=True)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_seed_counts_and_dashboard(self) -> None:
        jobs = list_jobs(self.db_path)
        resumes = list_resumes(self.db_path)
        analyses = list_analyses(db_path=self.db_path)
        self.assertEqual(len(jobs), 4)
        self.assertEqual(len(resumes), 6)
        self.assertGreaterEqual(len(analyses), 10)

        stats = get_dashboard_stats(self.db_path)
        self.assertEqual(stats["kpis"]["total_jobs"], 4)
        self.assertEqual(stats["kpis"]["total_resumes"], 6)
        self.assertTrue(len(stats["top_skill_gaps"]) > 0)

    def test_specialists_rank_first_for_their_target_jds(self) -> None:
        jobs = list_jobs(self.db_path)
        resumes = list_resumes(self.db_path)
        expected_winners = {
            "Senior Full-Stack Engineer": "Ananya Sharma",
            "Data Scientist — Applied NLP & ML": "Rohan Deshmukh",
            "Cybersecurity Analyst (SOC & AppSec)": "Kavya Nair",
            "Product Manager — B2B SaaS Platform": "Vikram Iyer",
        }
        for job in jobs:
            ranking = rank_candidates_for_jd(job, resumes)
            top = ranking["leaderboard"][0]
            self.assertEqual(
                top["candidate_name"],
                expected_winners[job["title"]],
                f"Expected {expected_winners[job['title']]} to rank #1 for {job['title']}, got {top['candidate_name']}",
            )
            scores = [item["composite_score"] for item in ranking["leaderboard"]]
            self.assertEqual(scores, sorted(scores, reverse=True))

    def test_crud_jobs_resumes_analyses(self) -> None:
        job = create_job(
            {"title": "Cloud DevOps Engineer", "company": "SkyOps", "description": "Docker, k8s, Terraform, AWS"},
            db_path=self.db_path,
        )
        self.assertIn("kubernetes", job["skills"])
        updated_job = update_job(job["id"], {"company": "SkyOps Global"}, db_path=self.db_path)
        self.assertEqual(updated_job["company"], "SkyOps Global")  # type: ignore[index]
        self.assertTrue(delete_job(job["id"], db_path=self.db_path))
        self.assertIsNone(get_job(job["id"], db_path=self.db_path))

        res = create_resume(
            {"candidate_name": "Dev Test", "content": "Python SQL Docker postgres developer with AWS experience."},
            db_path=self.db_path,
        )
        self.assertIn("postgresql", res["skills"])
        upd_res = update_resume(res["id"], {"target_role": "Backend Engineer"}, db_path=self.db_path)
        self.assertEqual(upd_res["target_role"], "Backend Engineer")  # type: ignore[index]
        self.assertTrue(delete_resume(res["id"], db_path=self.db_path))
        self.assertIsNone(get_resume(res["id"], db_path=self.db_path))

        analyses = list_analyses(db_path=self.db_path)
        self.assertTrue(delete_analysis(analyses[0]["id"], db_path=self.db_path))


class TestHTTPAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "api_test.db"
        cls.server = create_server(host="127.0.0.1", port=0, db_path=cls.db_path, seed=True)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)
        cls.tmp.cleanup()

    def _req(self, method: str, path: str, payload: dict | None = None) -> tuple[int, dict | str, str]:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        # Bypass any ambient HTTP_PROXY so loopback requests hit our test server directly
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(req, timeout=5) as resp:
                ctype = resp.headers.get("Content-Type", "")
                raw = resp.read().decode("utf-8")
                parsed = json.loads(raw) if "application/json" in ctype else raw
                return resp.status, parsed, ctype
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8")
            ctype = err.headers.get("Content-Type", "")
            parsed = json.loads(raw) if "application/json" in ctype else raw
            return err.code, parsed, ctype

    def test_health_dashboard_taxonomy_and_static(self) -> None:
        code, body, _ = self._req("GET", "/api/health")
        self.assertEqual(code, 200)
        self.assertEqual(body["status"], "ok")  # type: ignore[index]
        self.assertGreaterEqual(body["taxonomy_skills"], 140)  # type: ignore[index]

        code, dash, _ = self._req("GET", "/api/dashboard")
        self.assertEqual(code, 200)
        self.assertEqual(dash["kpis"]["total_jobs"], 4)  # type: ignore[index]

        code, tax, _ = self._req("GET", "/api/taxonomy")
        self.assertEqual(code, 200)
        self.assertEqual(tax["category_count"], 8)  # type: ignore[index]

        code, html, ctype = self._req("GET", "/")
        self.assertEqual(code, 200)
        self.assertIn("text/html", ctype)
        self.assertIn("ResumeLens", html)

    def test_api_crud_analyze_rank_and_export(self) -> None:
        # Create Job
        code, job, _ = self._req(
            "POST",
            "/api/jobs",
            {"title": "MLOps Engineer", "company": "ModelOps", "description": "Python, Docker, k8s, AWS, PyTorch, MLOps"},
        )
        self.assertEqual(code, 201)
        job_id = job["id"]  # type: ignore[index]

        # Create Resume
        code, res, _ = self._req(
            "POST",
            "/api/resumes",
            {
                "candidate_name": "=FormulaInjectTest",
                "content": "Contact: a@b.com | +91 98111 22222\n- Deployed PyTorch models using Docker, k8s, and AWS reducing latency by 35%.",
            },
        )
        self.assertEqual(code, 201)
        res_id = res["id"]  # type: ignore[index]

        # Analyze & save
        code, analysis, _ = self._req("POST", "/api/analyze", {"resume_id": res_id, "job_id": job_id, "save": True})
        self.assertEqual(code, 200)
        self.assertIsNotNone(analysis["saved_id"])  # type: ignore[index]
        self.assertGreater(analysis["composite_score"], 40.0)  # type: ignore[index]

        # Rank
        code, rank, _ = self._req("GET", f"/api/rank/{job_id}")
        self.assertEqual(code, 200)
        self.assertEqual(rank["candidate_count"], 7)  # type: ignore[index]

        # CSV export & formula-injection safety
        code, csv_text, ctype = self._req("GET", "/api/export/csv")
        self.assertEqual(code, 200)
        self.assertIn("text/csv", ctype)
        self.assertIn("'=FormulaInjectTest", csv_text)

        # Validation & 404 errors
        code, _, _ = self._req("POST", "/api/analyze", {"resume_text": "short", "job_text": "short"})
        self.assertEqual(code, 400)
        code, _, _ = self._req("GET", "/api/jobs/999999")
        self.assertEqual(code, 404)

        # Cleanup
        self._req("DELETE", f"/api/analyses/{analysis['saved_id']}")  # type: ignore[index]
        self._req("DELETE", f"/api/jobs/{job_id}")
        self._req("DELETE", f"/api/resumes/{res_id}")


if __name__ == "__main__":
    unittest.main()
