"""SQLite persistence layer for AgriSense SmartFarm.

Tables:
- farm_plots: saved soil tests, NPK/climate readings, recommended crop & profit forecast
- irrigation_logs: historical ET0 / irrigation scheduling records per plot
- market_prices: regional commodity prices (INR/tonne & INR/quintal) for all 16 crops
"""

from __future__ import annotations

import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.engine import CROP_PROFILES, recommend_crops

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "agrisense.db"
_DB_LOCK = threading.Lock()


SEED_PLOTS: list[dict[str, Any]] = [
    {
        "plot_name": "Cauvery Delta Block A",
        "farmer_name": "Senthil Murugan",
        "region": "Thanjavur, Tamil Nadu",
        "soil_type": "Alluvial Clay Loam",
        "area_acres": 4.5,
        "N": 82, "P": 49, "K": 41,
        "temperature": 24.5, "humidity": 83, "ph": 6.4, "rainfall": 232,
        "notes": "Canal-irrigated Kharif samba paddy plot with high organic silt.",
    },
    {
        "plot_name": "Sutlej Canal Plot 3",
        "farmer_name": "Harpreet Singh Gill",
        "region": "Ludhiana, Punjab",
        "soil_type": "Indo-Gangetic Loam",
        "area_acres": 6.0,
        "N": 96, "P": 53, "K": 45,
        "temperature": 16.2, "humidity": 52, "ph": 6.8, "rainfall": 74,
        "notes": "Rabi wheat belt; laser-leveled field with sprinkler support.",
    },
    {
        "plot_name": "Vidarbha Black Vertisol",
        "farmer_name": "Rajesh Deshmukh",
        "region": "Yavatmal, Maharashtra",
        "soil_type": "Deep Black Cotton Soil",
        "area_acres": 5.2,
        "N": 116, "P": 46, "K": 21,
        "temperature": 26.8, "humidity": 76, "ph": 7.2, "rainfall": 82,
        "notes": "Drip-installed cotton block; check whitefly trap counts weekly.",
    },
    {
        "plot_name": "Anantapur Dryland West",
        "farmer_name": "Lakshmi Narayana",
        "region": "Anantapur, Andhra Pradesh",
        "soil_type": "Semi-Arid Red Sandy",
        "area_acres": 3.8,
        "N": 41, "P": 25, "K": 20,
        "temperature": 30.8, "humidity": 33, "ph": 7.0, "rainfall": 37,
        "notes": "Rainfed drought-hardy pearl millet and pulse rotation plot.",
    },
    {
        "plot_name": "Coorg Slope Terrace 2",
        "farmer_name": "Kavitha Bopanna",
        "region": "Kodagu, Karnataka",
        "soil_type": "Highland Forest Laterite",
        "area_acres": 3.0,
        "N": 100, "P": 28, "K": 31,
        "temperature": 25.0, "humidity": 59, "ph": 6.5, "rainfall": 162,
        "notes": "Shade-grown Arabica coffee estate under silver oak canopy.",
    },
    {
        "plot_name": "Malwa Plateau East",
        "farmer_name": "Devendra Patidar",
        "region": "Indore, Madhya Pradesh",
        "soil_type": "Medium Black Loam",
        "area_acres": 7.5,
        "N": 31, "P": 62, "K": 42,
        "temperature": 25.4, "humidity": 70, "ph": 6.4, "rainfall": 104,
        "notes": "Broad-bed furrow soybean plot; Rhizobium seed inoculated.",
    },
    {
        "plot_name": "Nashik Ridge Drip Unit",
        "farmer_name": "Sunita Pawar",
        "region": "Nashik, Maharashtra",
        "soil_type": "Friable Red Loam",
        "area_acres": 2.4,
        "N": 86, "P": 51, "K": 66,
        "temperature": 22.1, "humidity": 44, "ph": 6.6, "rainfall": 47,
        "notes": "Rabi onion export block with micro-sprinkler moisture control.",
    },
    {
        "plot_name": "Kuttanad Coastal Grove",
        "farmer_name": "Joseph Varghese",
        "region": "Alappuzha, Kerala",
        "soil_type": "Coastal Sandy Loam",
        "area_acres": 2.8,
        "N": 25, "P": 19, "K": 33,
        "temperature": 27.8, "humidity": 92, "ph": 6.0, "rainfall": 184,
        "notes": "High-humidity coconut palm garden with coir-pith mulching.",
    },
    {
        "plot_name": "Yamuna Cool Loam B",
        "farmer_name": "Manoj Verma",
        "region": "Agra, Uttar Pradesh",
        "soil_type": "Sandy Loam",
        "area_acres": 3.5,
        "N": 110, "P": 71, "K": 120,
        "temperature": 17.4, "humidity": 72, "ph": 5.7, "rainfall": 60,
        "notes": "Cold-belt potato ridge field; monitor late blight humidity alerts.",
    },
    {
        "plot_name": "Saurashtra Coastal Plot",
        "farmer_name": "Nilesh Patel",
        "region": "Junagadh, Gujarat",
        "soil_type": "Calcareous Sandy Loam",
        "area_acres": 4.0,
        "N": 26, "P": 55, "K": 36,
        "temperature": 27.3, "humidity": 58, "ph": 6.2, "rainfall": 63,
        "notes": "Summer/Kharif groundnut field with sprinkler irrigation at pegging.",
    },
]

SEED_IRRIGATION_LOGS: list[dict[str, Any]] = [
    {"plot_index": 0, "log_date": "2026-12-20", "crop_name": "Rice", "et0_mm": 4.12, "etc_mm": 4.94, "rain_mm": 1.2, "net_irr_mm": 4.16, "liters_applied": 75750, "method": "AWD Basin"},
    {"plot_index": 1, "log_date": "2026-12-21", "crop_name": "Wheat", "et0_mm": 2.45, "etc_mm": 2.82, "rain_mm": 0.0, "net_irr_mm": 2.82, "liters_applied": 68470, "method": "Sprinkler"},
    {"plot_index": 2, "log_date": "2026-12-22", "crop_name": "Cotton", "et0_mm": 4.65, "etc_mm": 5.49, "rain_mm": 0.0, "net_irr_mm": 5.49, "liters_applied": 115520, "method": "Drip Fertigation"},
    {"plot_index": 4, "log_date": "2026-12-23", "crop_name": "Coffee", "et0_mm": 3.55, "etc_mm": 3.37, "rain_mm": 2.5, "net_irr_mm": 1.37, "liters_applied": 16630, "method": "Micro-sprinkler"},
    {"plot_index": 6, "log_date": "2026-12-24", "crop_name": "Onion", "et0_mm": 4.30, "etc_mm": 4.52, "rain_mm": 0.0, "net_irr_mm": 4.52, "liters_applied": 43900, "method": "Micro-sprinkler"},
    {"plot_index": 8, "log_date": "2026-12-25", "crop_name": "Potato", "et0_mm": 2.68, "etc_mm": 3.08, "rain_mm": 0.0, "net_irr_mm": 3.08, "liters_applied": 43620, "method": "Ridge-Furrow"},
    {"plot_index": 9, "log_date": "2026-12-26", "crop_name": "Groundnut", "et0_mm": 4.92, "etc_mm": 5.66, "rain_mm": 0.0, "net_irr_mm": 5.66, "liters_applied": 91620, "method": "Sprinkler"},
    {"plot_index": 7, "log_date": "2026-12-27", "crop_name": "Coconut", "et0_mm": 3.88, "etc_mm": 3.88, "rain_mm": 4.0, "net_irr_mm": 0.68, "liters_applied": 7700, "method": "Basin Drip"},
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    if db_path is not None:
        return Path(db_path)
    env_path = os.environ.get("AGRISENSE_DB_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_PATH


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = resolve_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def init_db(db_path: str | Path | None = None) -> Path:
    """Create schema if missing and idempotently seed realistic initial data."""
    path = resolve_db_path(db_path)
    with _DB_LOCK:
        conn = get_connection(path)
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS farm_plots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plot_name TEXT NOT NULL,
                    farmer_name TEXT NOT NULL DEFAULT 'Farm Owner',
                    region TEXT NOT NULL DEFAULT 'General',
                    soil_type TEXT NOT NULL DEFAULT 'Loamy',
                    area_acres REAL NOT NULL DEFAULT 2.0,
                    n_kg_ha REAL NOT NULL,
                    p_kg_ha REAL NOT NULL,
                    k_kg_ha REAL NOT NULL,
                    temperature REAL NOT NULL,
                    humidity REAL NOT NULL,
                    ph REAL NOT NULL,
                    rainfall REAL NOT NULL,
                    recommended_crop TEXT NOT NULL,
                    confidence_pct REAL NOT NULL,
                    expected_yield_t_ha REAL NOT NULL DEFAULT 0,
                    est_net_profit_ha REAL NOT NULL DEFAULT 0,
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS irrigation_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plot_id INTEGER,
                    log_date TEXT NOT NULL,
                    crop_name TEXT NOT NULL,
                    et0_mm REAL NOT NULL,
                    etc_mm REAL NOT NULL,
                    rain_mm REAL NOT NULL,
                    net_irr_mm REAL NOT NULL,
                    liters_applied REAL NOT NULL,
                    method TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (plot_id) REFERENCES farm_plots(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS market_prices (
                    crop_id TEXT PRIMARY KEY,
                    crop_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    season TEXT NOT NULL,
                    price_inr_per_tonne REAL NOT NULL,
                    price_inr_per_quintal REAL NOT NULL,
                    trend TEXT NOT NULL DEFAULT 'stable',
                    updated_at TEXT NOT NULL
                );
                """
            )

            now = _utc_now()
            price_count = conn.execute("SELECT COUNT(*) FROM market_prices").fetchone()[0]
            if price_count == 0:
                trends = ["up", "stable", "up", "down", "stable", "up", "stable", "up", "up", "stable", "down", "stable", "up", "up", "stable", "up"]
                for idx, crop in enumerate(CROP_PROFILES):
                    p_tonne = float(crop["price_inr_per_tonne"])
                    conn.execute(
                        """
                        INSERT INTO market_prices (crop_id, crop_name, category, season, price_inr_per_tonne, price_inr_per_quintal, trend, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (crop["id"], crop["name"], crop["category"], crop["season"], p_tonne, round(p_tonne / 10.0, 2), trends[idx % len(trends)], now),
                    )

            plot_count = conn.execute("SELECT COUNT(*) FROM farm_plots").fetchone()[0]
            plot_ids: list[int] = []
            if plot_count == 0:
                for p in SEED_PLOTS:
                    soil_vec = {k: p[k] for k in ("N", "P", "K", "temperature", "humidity", "ph", "rainfall")}
                    rec = recommend_crops(soil_vec, top_k=1)["recommendations"][0]
                    yp = rec["yield_profit"]
                    cur = conn.execute(
                        """
                        INSERT INTO farm_plots (
                            plot_name, farmer_name, region, soil_type, area_acres,
                            n_kg_ha, p_kg_ha, k_kg_ha, temperature, humidity, ph, rainfall,
                            recommended_crop, confidence_pct, expected_yield_t_ha, est_net_profit_ha,
                            notes, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            p["plot_name"], p["farmer_name"], p["region"], p["soil_type"], p["area_acres"],
                            p["N"], p["P"], p["K"], p["temperature"], p["humidity"], p["ph"], p["rainfall"],
                            rec["name"], rec["confidence_pct"], yp["expected_yield_t_ha"],
                            yp["economics_per_ha"]["net_profit_inr"], p["notes"], now, now,
                        ),
                    )
                    plot_ids.append(int(cur.lastrowid))

                for log in SEED_IRRIGATION_LOGS:
                    pid = plot_ids[log["plot_index"]] if log["plot_index"] < len(plot_ids) else None
                    conn.execute(
                        """
                        INSERT INTO irrigation_logs (plot_id, log_date, crop_name, et0_mm, etc_mm, rain_mm, net_irr_mm, liters_applied, method, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (pid, log["log_date"], log["crop_name"], log["et0_mm"], log["etc_mm"], log["rain_mm"], log["net_irr_mm"], log["liters_applied"], log["method"], now),
                    )

            conn.commit()
        finally:
            conn.close()
    return path


def _row_to_plot(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "plot_name": row["plot_name"],
        "farmer_name": row["farmer_name"],
        "region": row["region"],
        "soil_type": row["soil_type"],
        "area_acres": round(float(row["area_acres"]), 2),
        "N": float(row["n_kg_ha"]),
        "P": float(row["p_kg_ha"]),
        "K": float(row["k_kg_ha"]),
        "temperature": float(row["temperature"]),
        "humidity": float(row["humidity"]),
        "ph": float(row["ph"]),
        "rainfall": float(row["rainfall"]),
        "recommended_crop": row["recommended_crop"],
        "confidence_pct": round(float(row["confidence_pct"]), 2),
        "expected_yield_t_ha": round(float(row["expected_yield_t_ha"]), 2),
        "est_net_profit_ha": round(float(row["est_net_profit_ha"]), 2),
        "notes": row["notes"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_plots(db_path: str | Path | None = None, search: str = "", region: str = "") -> list[dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        clauses = []
        params: list[Any] = []
        if search:
            like = f"%{search.strip()}%"
            clauses.append("(plot_name LIKE ? OR farmer_name LIKE ? OR recommended_crop LIKE ? OR region LIKE ?)")
            params.extend([like, like, like, like])
        if region:
            clauses.append("region LIKE ?")
            params.append(f"%{region.strip()}%")
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = conn.execute(f"SELECT * FROM farm_plots {where_sql} ORDER BY id DESC", params).fetchall()
        return [_row_to_plot(r) for r in rows]
    finally:
        conn.close()


def get_plot(plot_id: int, db_path: str | Path | None = None) -> dict[str, Any] | None:
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM farm_plots WHERE id = ?", (int(plot_id),)).fetchone()
        return _row_to_plot(row) if row else None
    finally:
        conn.close()


def get_price_overrides(db_path: str | Path | None = None) -> dict[str, float]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT crop_id, price_inr_per_tonne FROM market_prices").fetchall()
        return {r["crop_id"]: float(r["price_inr_per_tonne"]) for r in rows}
    finally:
        conn.close()


def list_market_prices(db_path: str | Path | None = None) -> list[dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT * FROM market_prices ORDER BY crop_name ASC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def create_plot(payload: dict[str, Any], db_path: str | Path | None = None) -> dict[str, Any]:
    plot_name = str(payload.get("plot_name", "")).strip()
    if not plot_name:
        raise ValueError("Field 'plot_name' is required.")
    farmer_name = str(payload.get("farmer_name", "Farm Owner")).strip() or "Farm Owner"
    region = str(payload.get("region", "General")).strip() or "General"
    soil_type = str(payload.get("soil_type", "Loamy")).strip() or "Loamy"
    notes = str(payload.get("notes", "")).strip()[:500]
    area_acres = max(0.05, float(payload.get("area_acres", 2.0)))

    soil_vec = {
        "N": float(payload["N"]),
        "P": float(payload["P"]),
        "K": float(payload["K"]),
        "temperature": float(payload["temperature"]),
        "humidity": float(payload["humidity"]),
        "ph": float(payload["ph"]),
        "rainfall": float(payload["rainfall"]),
    }
    prices = get_price_overrides(db_path)
    rec = recommend_crops(soil_vec, top_k=1, price_overrides=prices)["recommendations"][0]
    yp = rec["yield_profit"]
    now = _utc_now()

    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            cur = conn.execute(
                """
                INSERT INTO farm_plots (
                    plot_name, farmer_name, region, soil_type, area_acres,
                    n_kg_ha, p_kg_ha, k_kg_ha, temperature, humidity, ph, rainfall,
                    recommended_crop, confidence_pct, expected_yield_t_ha, est_net_profit_ha,
                    notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    plot_name, farmer_name, region, soil_type, area_acres,
                    soil_vec["N"], soil_vec["P"], soil_vec["K"],
                    soil_vec["temperature"], soil_vec["humidity"], soil_vec["ph"], soil_vec["rainfall"],
                    rec["name"], rec["confidence_pct"], yp["expected_yield_t_ha"],
                    yp["economics_per_ha"]["net_profit_inr"], notes, now, now,
                ),
            )
            conn.commit()
            new_id = int(cur.lastrowid)
        finally:
            conn.close()
    return get_plot(new_id, db_path)  # type: ignore[return-value]


def update_plot(plot_id: int, payload: dict[str, Any], db_path: str | Path | None = None) -> dict[str, Any] | None:
    existing = get_plot(plot_id, db_path)
    if not existing:
        return None

    merged = dict(existing)
    for field in ("plot_name", "farmer_name", "region", "soil_type", "notes"):
        if field in payload and payload[field] is not None:
            merged[field] = str(payload[field]).strip()
    if not merged["plot_name"]:
        raise ValueError("Field 'plot_name' cannot be empty.")

    for field in ("area_acres", "N", "P", "K", "temperature", "humidity", "ph", "rainfall"):
        if field in payload and payload[field] is not None and payload[field] != "":
            merged[field] = float(payload[field])
    merged["area_acres"] = max(0.05, float(merged["area_acres"]))

    soil_vec = {k: float(merged[k]) for k in ("N", "P", "K", "temperature", "humidity", "ph", "rainfall")}
    prices = get_price_overrides(db_path)
    rec = recommend_crops(soil_vec, top_k=1, price_overrides=prices)["recommendations"][0]
    yp = rec["yield_profit"]
    now = _utc_now()

    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            conn.execute(
                """
                UPDATE farm_plots SET
                    plot_name = ?, farmer_name = ?, region = ?, soil_type = ?, area_acres = ?,
                    n_kg_ha = ?, p_kg_ha = ?, k_kg_ha = ?, temperature = ?, humidity = ?, ph = ?, rainfall = ?,
                    recommended_crop = ?, confidence_pct = ?, expected_yield_t_ha = ?, est_net_profit_ha = ?,
                    notes = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    merged["plot_name"], merged["farmer_name"], merged["region"], merged["soil_type"], merged["area_acres"],
                    soil_vec["N"], soil_vec["P"], soil_vec["K"],
                    soil_vec["temperature"], soil_vec["humidity"], soil_vec["ph"], soil_vec["rainfall"],
                    rec["name"], rec["confidence_pct"], yp["expected_yield_t_ha"],
                    yp["economics_per_ha"]["net_profit_inr"], merged["notes"][:500], now, int(plot_id),
                ),
            )
            conn.commit()
        finally:
            conn.close()
    return get_plot(plot_id, db_path)


def delete_plot(plot_id: int, db_path: str | Path | None = None) -> bool:
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            cur = conn.execute("DELETE FROM farm_plots WHERE id = ?", (int(plot_id),))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()


def log_irrigation(entry: dict[str, Any], db_path: str | Path | None = None) -> dict[str, Any]:
    now = _utc_now()
    log_date = str(entry.get("log_date") or datetime.now().strftime("%Y-%m-%d"))
    plot_id = entry.get("plot_id")
    if plot_id is not None:
        plot_id = int(plot_id)
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            cur = conn.execute(
                """
                INSERT INTO irrigation_logs (plot_id, log_date, crop_name, et0_mm, etc_mm, rain_mm, net_irr_mm, liters_applied, method, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    plot_id, log_date, str(entry["crop_name"]),
                    float(entry["et0_mm"]), float(entry["etc_mm"]), float(entry["rain_mm"]),
                    float(entry["net_irr_mm"]), float(entry["liters_applied"]),
                    str(entry.get("method", "Drip")), now,
                ),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM irrigation_logs WHERE id = ?", (int(cur.lastrowid),)).fetchone()
            return dict(row)
        finally:
            conn.close()


def get_dashboard_summary(db_path: str | Path | None = None) -> dict[str, Any]:
    conn = get_connection(db_path)
    try:
        plots = [_row_to_plot(r) for r in conn.execute("SELECT * FROM farm_plots ORDER BY id DESC").fetchall()]
        logs = [dict(r) for r in conn.execute("SELECT * FROM irrigation_logs ORDER BY log_date DESC, id DESC LIMIT 12").fetchall()]
        prices = [dict(r) for r in conn.execute("SELECT * FROM market_prices ORDER BY crop_name ASC").fetchall()]
    finally:
        conn.close()

    total_plots = len(plots)
    total_acres = round(sum(p["area_acres"] for p in plots), 2)
    avg_n = round(sum(p["N"] for p in plots) / total_plots, 1) if total_plots else 0.0
    avg_p = round(sum(p["P"] for p in plots) / total_plots, 1) if total_plots else 0.0
    avg_k = round(sum(p["K"] for p in plots) / total_plots, 1) if total_plots else 0.0
    avg_ph = round(sum(p["ph"] for p in plots) / total_plots, 2) if total_plots else 0.0
    avg_humidity = round(sum(p["humidity"] for p in plots) / total_plots, 1) if total_plots else 0.0
    avg_profit_ha = round(sum(p["est_net_profit_ha"] for p in plots) / total_plots, 0) if total_plots else 0.0
    avg_et0 = round(sum(l["et0_mm"] for l in logs) / len(logs), 2) if logs else 0.0
    total_liters_logged = round(sum(l["liters_applied"] for l in logs), 0)

    crop_counts: dict[str, int] = {}
    for p in plots:
        crop_counts[p["recommended_crop"]] = crop_counts.get(p["recommended_crop"], 0) + 1
    crop_distribution = [
        {"crop": k, "count": v}
        for k, v in sorted(crop_counts.items(), key=lambda x: x[1], reverse=True)
    ]

    return {
        "kpis": {
            "total_plots": total_plots,
            "total_acres": total_acres,
            "avg_n": avg_n,
            "avg_p": avg_p,
            "avg_k": avg_k,
            "avg_ph": avg_ph,
            "avg_humidity": avg_humidity,
            "avg_profit_ha_inr": avg_profit_ha,
            "avg_et0_mm": avg_et0,
            "total_liters_logged": total_liters_logged,
            "crop_catalog_count": len(CROP_PROFILES),
        },
        "crop_distribution": crop_distribution,
        "recent_plots": plots[:6],
        "all_plots_npk": [
            {"id": p["id"], "name": p["plot_name"], "crop": p["recommended_crop"], "N": p["N"], "P": p["P"], "K": p["K"], "ph": p["ph"]}
            for p in plots[:10]
        ],
        "irrigation_logs": logs,
        "market_prices": prices,
    }
