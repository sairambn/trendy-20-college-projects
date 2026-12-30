"""ChainCert Verify — SHA-256 Blockchain, Merkle Tree & Proof-of-Work Engine."""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any

DEFAULT_DIFFICULTY = 3


def sha256_hex(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def compute_certificate_hash(cert: dict[str, Any]) -> str:
    """Deterministic SHA-256 digest of immutable credential fields."""
    fields = {
        "cert_id": str(cert.get("cert_id", "")).strip(),
        "student_name": str(cert.get("student_name", "")).strip(),
        "roll_number": str(cert.get("roll_number", "")).strip(),
        "degree": str(cert.get("degree", "")).strip(),
        "department": str(cert.get("department", "")).strip(),
        "institution": str(cert.get("institution", "")).strip(),
        "cgpa": round(float(cert.get("cgpa", 0.0)), 2),
        "issue_date": str(cert.get("issue_date", "")).strip(),
    }
    return sha256_hex(canonical_json(fields))


def compute_merkle_root(hashes: list[str]) -> str:
    """Binary Merkle tree root from leaf hashes (duplicates last odd node)."""
    if not hashes:
        return sha256_hex("EMPTY_MERKLE_TREE")
    level = list(hashes)
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        next_level: list[str] = []
        for i in range(0, len(level), 2):
            next_level.append(sha256_hex(level[i] + level[i + 1]))
        level = next_level
    return level[0]


def compute_block_hash(block: dict[str, Any]) -> str:
    header = {
        "block_index": int(block["block_index"]),
        "timestamp": str(block["timestamp"]),
        "prev_hash": str(block["prev_hash"]),
        "merkle_root": str(block["merkle_root"]),
        "nonce": int(block["nonce"]),
        "difficulty": int(block.get("difficulty", DEFAULT_DIFFICULTY)),
    }
    return sha256_hex(canonical_json(header))


def mine_block(
    block_index: int,
    prev_hash: str,
    certs: list[dict[str, Any]],
    difficulty: int = DEFAULT_DIFFICULTY,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Proof-of-Work mining finding nonce such that hash starts with `difficulty` zeros."""
    diff = max(1, min(int(difficulty), 5))
    target = "0" * diff
    ts = timestamp or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    leaf_hashes = [c.get("cert_hash") or compute_certificate_hash(c) for c in certs]
    merkle_root = compute_merkle_root(leaf_hashes)
    nonce = 0
    started = time.perf_counter()
    while True:
        candidate = {
            "block_index": block_index,
            "timestamp": ts,
            "prev_hash": prev_hash,
            "merkle_root": merkle_root,
            "nonce": nonce,
            "difficulty": diff,
        }
        digest = compute_block_hash(candidate)
        if digest.startswith(target):
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
            candidate["block_hash"] = digest
            candidate["mine_ms"] = elapsed_ms
            return candidate
        nonce += 1


def verify_chain(blocks: list[dict[str, Any]], certs_by_block: dict[int, list[dict[str, Any]]]) -> dict[str, Any]:
    """Full cryptographic audit checking prev_hash links, Merkle roots, PoW & leaf digests."""
    ordered = sorted(blocks, key=lambda b: int(b["block_index"]))
    issues: list[dict[str, Any]] = []
    block_statuses: list[dict[str, Any]] = []

    for i, block in enumerate(ordered):
        b_idx = int(block["block_index"])
        block_issues: list[str] = []
        expected_prev = "0" * 64 if i == 0 else ordered[i - 1]["block_hash"]
        if block["prev_hash"] != expected_prev:
            block_issues.append("Previous-hash link broken (chain fork/tamper detected)")

        certs = certs_by_block.get(b_idx, [])
        recomputed_leaves = [compute_certificate_hash(c) for c in certs]
        for c, leaf in zip(certs, recomputed_leaves):
            if c.get("cert_hash") != leaf:
                block_issues.append(f"Certificate {c.get('cert_id')} payload altered vs stored SHA-256 leaf")

        recomputed_merkle = compute_merkle_root(recomputed_leaves)
        if block["merkle_root"] != recomputed_merkle:
            block_issues.append("Merkle root mismatch against certificates in block")

        recomputed_hash = compute_block_hash(block)
        if block["block_hash"] != recomputed_hash:
            block_issues.append("Block header hash mismatch")

        diff = int(block.get("difficulty", DEFAULT_DIFFICULTY))
        if not str(block["block_hash"]).startswith("0" * diff):
            block_issues.append(f"Proof-of-Work invalid (expected {diff} leading zeros)")

        valid = len(block_issues) == 0
        block_statuses.append({"block_index": b_idx, "valid": valid, "issues": block_issues})
        for msg in block_issues:
            issues.append({"block_index": b_idx, "message": msg})

    return {
        "chain_valid": len(issues) == 0,
        "blocks_checked": len(ordered),
        "issue_count": len(issues),
        "issues": issues,
        "block_statuses": block_statuses,
    }


def make_qr_matrix(text: str, size: int = 21) -> list[list[int]]:
    """Deterministic QR-style SVG verification matrix (visual fingerprint with finder patterns)."""
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    grid = [[0 for _ in range(size)] for _ in range(size)]

    def draw_finder(r0: int, c0: int) -> None:
        for r in range(7):
            for c in range(7):
                border = r in (0, 6) or c in (0, 6)
                center = 2 <= r <= 4 and 2 <= c <= 4
                grid[r0 + r][c0 + c] = 1 if (border or center) else 0

    draw_finder(0, 0)
    draw_finder(0, size - 7)
    draw_finder(size - 7, 0)
    bit_idx = 0
    for r in range(size):
        for c in range(size):
            in_finder = (r < 8 and c < 8) or (r < 8 and c >= size - 8) or (r >= size - 8 and c < 8)
            if in_finder:
                continue
            byte = digest[(bit_idx // 8) % len(digest)]
            grid[r][c] = (byte >> (bit_idx % 8)) & 1
            bit_idx += 1
    return grid
