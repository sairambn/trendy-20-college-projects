"""SQLite persistence layer for FinShield FraudAI.

Manages schema initialization, deterministic realistic seeding (8 customer profiles +
30 labeled transactions dynamically scored by engine.score_transaction), investigation
cases, audit logs, and RFC-4180 formula-safe CSV export.
"""

from __future__ import annotations

import csv
import io
import json
import os
import sqlite3
import statistics
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

from app.engine import score_transaction

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "finshield.db"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _safe_csv_cell(value: Any) -> str:
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def _mad(values: list[float]) -> float:
    med = statistics.median(values)
    return float(statistics.median([abs(v - med) for v in values]))


@contextmanager
def connect(db_path: Path | str = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS customers (
    id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    home_city TEXT NOT NULL,
    home_country TEXT NOT NULL,
    home_lat REAL NOT NULL,
    home_lon REAL NOT NULL,
    account_tier TEXT NOT NULL,
    kyc_status TEXT NOT NULL,
    avg_amount REAL NOT NULL,
    median_amount REAL NOT NULL,
    mad_amount REAL NOT NULL,
    typical_amounts_json TEXT NOT NULL,
    active_hour_start INTEGER NOT NULL,
    active_hour_end INTEGER NOT NULL,
    known_devices_json TEXT NOT NULL,
    account_age_days INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    amount REAL NOT NULL,
    currency TEXT NOT NULL DEFAULT 'INR',
    merchant TEXT NOT NULL,
    mcc TEXT NOT NULL,
    channel TEXT NOT NULL,
    city TEXT NOT NULL,
    country TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    device_id TEXT NOT NULL,
    is_new_device INTEGER NOT NULL DEFAULT 0,
    is_vpn_proxy INTEGER NOT NULL DEFAULT 0,
    ip_country TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    local_hour INTEGER NOT NULL,
    risk_score REAL NOT NULL,
    raw_score INTEGER NOT NULL,
    fraud_probability REAL NOT NULL,
    risk_tier TEXT NOT NULL,
    reason_codes_json TEXT NOT NULL,
    summary TEXT NOT NULL,
    is_fraud_label INTEGER NOT NULL DEFAULT 0,
    review_status TEXT NOT NULL DEFAULT 'OPEN',
    reviewer_notes TEXT NOT NULL DEFAULT '',
    reviewed_at TEXT,
    distance_from_prev_km REAL NOT NULL DEFAULT 0,
    travel_speed_kmh REAL NOT NULL DEFAULT 0,
    delta_minutes REAL,
    z_score REAL NOT NULL DEFAULT 0,
    velocity_1h_count INTEGER NOT NULL DEFAULT 1,
    velocity_1h_amount REAL NOT NULL DEFAULT 0,
    is_impossible_travel INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS investigation_cases (
    id TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL UNIQUE,
    priority TEXT NOT NULL,
    status TEXT NOT NULL,
    assigned_to TEXT NOT NULL,
    action_taken TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    action TEXT NOT NULL,
    details TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tx_customer ON transactions(customer_id);
CREATE INDEX IF NOT EXISTS idx_tx_timestamp ON transactions(timestamp);
CREATE INDEX IF NOT EXISTS idx_tx_tier ON transactions(risk_tier);
"""


def _build_seed_customers() -> list[dict[str, Any]]:
    return [
        {
            "id": "CUST-101",
            "full_name": "Aarav Mehta",
            "email": "aarav.mehta@finmail.in",
            "phone": "+91-98201-44102",
            "home_city": "Mumbai",
            "home_country": "IN",
            "home_lat": 19.0760,
            "home_lon": 72.8777,
            "account_tier": "Platinum",
            "kyc_status": "VERIFIED_FULL",
            "typical_amounts": [1400, 1850, 2100, 2350, 2600, 2900, 3400, 4200, 5100],
            "active_hour_start": 8,
            "active_hour_end": 22,
            "known_devices": ["DEV-MUM-IPH15", "DEV-MUM-MBA"],
            "account_age_days": 1420,
        },
        {
            "id": "CUST-102",
            "full_name": "Priya Nair",
            "email": "priya.nair@cloudops.in",
            "phone": "+91-98450-88321",
            "home_city": "Bengaluru",
            "home_country": "IN",
            "home_lat": 12.9716,
            "home_lon": 77.5946,
            "account_tier": "Signature",
            "kyc_status": "VERIFIED_FULL",
            "typical_amounts": [950, 1200, 1600, 2200, 2800, 3500, 4400, 6200, 7800],
            "active_hour_start": 9,
            "active_hour_end": 23,
            "known_devices": ["DEV-BLR-PX8", "DEV-BLR-TP14"],
            "account_age_days": 980,
        },
        {
            "id": "CUST-103",
            "full_name": "Rohan Kulkarni",
            "email": "rohan.k@campusmail.edu",
            "phone": "+91-97654-22019",
            "home_city": "Pune",
            "home_country": "IN",
            "home_lat": 18.5204,
            "home_lon": 73.8567,
            "account_tier": "Standard",
            "kyc_status": "VERIFIED_MIN",
            "typical_amounts": [320, 480, 650, 800, 950, 1100, 1450, 1900, 2400],
            "active_hour_start": 9,
            "active_hour_end": 23,
            "known_devices": ["DEV-PNQ-SAM23"],
            "account_age_days": 290,
        },
        {
            "id": "CUST-104",
            "full_name": "Vikramaditya Singh",
            "email": "vikram@delhiholdings.in",
            "phone": "+91-98110-55901",
            "home_city": "New Delhi",
            "home_country": "IN",
            "home_lat": 28.6139,
            "home_lon": 77.2090,
            "account_tier": "Wealth HNI",
            "kyc_status": "VERIFIED_FULL",
            "typical_amounts": [4500, 6800, 9200, 12500, 15000, 19500, 24000, 31000, 38000],
            "active_hour_start": 7,
            "active_hour_end": 22,
            "known_devices": ["DEV-DEL-MBP14", "DEV-DEL-IPH16P"],
            "account_age_days": 2150,
        },
        {
            "id": "CUST-105",
            "full_name": "Ananya Sharma",
            "email": "ananya.design@studio.in",
            "phone": "+91-99002-77410",
            "home_city": "Hyderabad",
            "home_country": "IN",
            "home_lat": 17.3850,
            "home_lon": 78.4867,
            "account_tier": "Gold",
            "kyc_status": "VERIFIED_FULL",
            "typical_amounts": [850, 1150, 1500, 1950, 2400, 3100, 3900, 4800, 5600],
            "active_hour_start": 8,
            "active_hour_end": 22,
            "known_devices": ["DEV-HYD-IPH14", "DEV-HYD-IPAD"],
            "account_age_days": 740,
        },
        {
            "id": "CUST-106",
            "full_name": "Karthik Subramanian",
            "email": "karthik.s@chennaitech.in",
            "phone": "+91-94440-11288",
            "home_city": "Chennai",
            "home_country": "IN",
            "home_lat": 13.0827,
            "home_lon": 80.2707,
            "account_tier": "SMB Business",
            "kyc_status": "VERIFIED_FULL",
            "typical_amounts": [3200, 4800, 6100, 7500, 8900, 10500, 12800, 15400, 18200],
            "active_hour_start": 8,
            "active_hour_end": 21,
            "known_devices": ["DEV-MAA-WIN11", "DEV-MAA-OP12"],
            "account_age_days": 1680,
        },
        {
            "id": "CUST-107",
            "full_name": "Meera Chatterjee",
            "email": "meera.c@kolkatamedia.in",
            "phone": "+91-98300-66423",
            "home_city": "Kolkata",
            "home_country": "IN",
            "home_lat": 22.5726,
            "home_lon": 88.3639,
            "account_tier": "Gold",
            "kyc_status": "VERIFIED_FULL",
            "typical_amounts": [700, 1050, 1400, 1750, 2100, 2650, 3200, 3900, 4500],
            "active_hour_start": 7,
            "active_hour_end": 21,
            "known_devices": ["DEV-CCU-IPH13"],
            "account_age_days": 1120,
        },
        {
            "id": "CUST-108",
            "full_name": "Siddharth Verma",
            "email": "sid.verma@globalconsult.ae",
            "phone": "+91-98199-33045",
            "home_city": "Mumbai",
            "home_country": "IN",
            "home_lat": 19.0760,
            "home_lon": 72.8777,
            "account_tier": "Platinum",
            "kyc_status": "VERIFIED_FULL",
            "typical_amounts": [2200, 3100, 4400, 5600, 7200, 8900, 11400, 14200, 17500],
            "active_hour_start": 8,
            "active_hour_end": 23,
            "known_devices": ["DEV-MUM-FOLD5", "DEV-MUM-LENOVO"],
            "account_age_days": 1890,
        },
    ]


def _build_seed_transactions() -> list[dict[str, Any]]:
    """30 realistic labeled transactions (18 legit, 12 fraud) spanning 24 hours.

    Includes normal everyday spend, slight edge-case legit travel/electronics (for
    realistic ROC tradeoff), impossible travel pairs, card-testing micro-bursts,
    account takeover wires, and odd-hour crypto/gambling anomalies.
    """
    # Anchor to a fixed deterministic recent day (2026-12-29 UTC) so charts always look rich
    base = datetime(2026, 12, 29, 0, 0, 0, tzinfo=timezone.utc)

    def ts(hour: int, minute: int, day_offset: int = 0) -> str:
        return (base + timedelta(days=day_offset, hours=hour, minutes=minute)).isoformat().replace("+00:00", "Z")

    return [
        # --- CUST-101 Aarav Mehta (Mumbai) : Legit + Impossible Travel Mumbai->London in 20m ---
        {"id": "TX-5001", "customer_id": "CUST-101", "amount": 2150, "merchant": "D-Mart Express Powai", "mcc": "grocery", "channel": "POS_CHIP", "city": "Mumbai", "country": "IN", "lat": 19.1176, "lon": 72.9060, "device_id": "DEV-MUM-IPH15", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(4, 15), "local_hour": 9, "is_fraud_label": 0},
        {"id": "TX-5002", "customer_id": "CUST-101", "amount": 1840, "merchant": "Blue Tokai Coffee", "mcc": "dining", "channel": "POS_NFC", "city": "Mumbai", "country": "IN", "lat": 19.0607, "lon": 72.8362, "device_id": "DEV-MUM-IPH15", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(6, 40), "local_hour": 12, "is_fraud_label": 0},
        {"id": "TX-5003", "customer_id": "CUST-101", "amount": 3290, "merchant": "Tata Power Utility", "mcc": "utilities", "channel": "UPI", "city": "Mumbai", "country": "IN", "lat": 19.0760, "lon": 72.8777, "device_id": "DEV-MUM-MBA", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(10, 5), "local_hour": 15, "is_fraud_label": 0},
        {"id": "TX-5004", "customer_id": "CUST-101", "amount": 146500, "merchant": "Mayfair Luxury Timepieces", "mcc": "electronics_luxury", "channel": "POS_SWIPE", "city": "London", "country": "GB", "lat": 51.5074, "lon": -0.1278, "device_id": "DEV-LON-UNK99", "is_new_device": True, "is_vpn_proxy": False, "ip_country": "GB", "timestamp": ts(10, 25), "local_hour": 10, "is_fraud_label": 1},

        # --- CUST-102 Priya Nair (Bengaluru) : Legit + Account Takeover Wire (Lagos/VPN) ---
        {"id": "TX-5005", "customer_id": "CUST-102", "amount": 1450, "merchant": "Apollo Pharmacy Indiranagar", "mcc": "healthcare", "channel": "POS_CHIP", "city": "Bengaluru", "country": "IN", "lat": 12.9784, "lon": 77.6408, "device_id": "DEV-BLR-PX8", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(3, 50), "local_hour": 9, "is_fraud_label": 0},
        {"id": "TX-5006", "customer_id": "CUST-102", "amount": 4990, "merchant": "CloudScale SaaS Billing", "mcc": "saas_software", "channel": "WEB_CNP", "city": "Bengaluru", "country": "IN", "lat": 12.9716, "lon": 77.5946, "device_id": "DEV-BLR-TP14", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(8, 12), "local_hour": 13, "is_fraud_label": 0},
        {"id": "TX-5007", "customer_id": "CUST-102", "amount": 388000, "merchant": "Global Swift Remit Ltd", "mcc": "wire_transfer", "channel": "NETBANKING", "city": "Lagos", "country": "NG", "lat": 6.5244, "lon": 3.3792, "device_id": "DEV-NG-WIN77", "is_new_device": True, "is_vpn_proxy": True, "ip_country": "NL", "timestamp": ts(21, 18), "local_hour": 2, "is_fraud_label": 1},
        {"id": "TX-5008", "customer_id": "CUST-102", "amount": 2250, "merchant": "Swiggy Instamart", "mcc": "grocery", "channel": "UPI", "city": "Bengaluru", "country": "IN", "lat": 12.9716, "lon": 77.5946, "device_id": "DEV-BLR-PX8", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(13, 10), "local_hour": 18, "is_fraud_label": 0},

        # --- CUST-103 Rohan Kulkarni (Pune) : Card-Testing Micro-Burst ---
        {"id": "TX-5009", "customer_id": "CUST-103", "amount": 680, "merchant": "Zomato Dining", "mcc": "dining", "channel": "UPI", "city": "Pune", "country": "IN", "lat": 18.5204, "lon": 73.8567, "device_id": "DEV-PNQ-SAM23", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(7, 20), "local_hour": 12, "is_fraud_label": 0},
        {"id": "TX-5010", "customer_id": "CUST-103", "amount": 49, "merchant": "FastGift Voucher Store", "mcc": "gift_cards", "channel": "WEB_CNP", "city": "Pune", "country": "IN", "lat": 18.5204, "lon": 73.8567, "device_id": "DEV-BOT-EMU04", "is_new_device": True, "is_vpn_proxy": True, "ip_country": "RU", "timestamp": ts(19, 32), "local_hour": 1, "is_fraud_label": 1},
        {"id": "TX-5011", "customer_id": "CUST-103", "amount": 99, "merchant": "GameCredits Digital", "mcc": "digital_goods", "channel": "WEB_CNP", "city": "Pune", "country": "IN", "lat": 18.5204, "lon": 73.8567, "device_id": "DEV-BOT-EMU04", "is_new_device": True, "is_vpn_proxy": True, "ip_country": "RU", "timestamp": ts(19, 36), "local_hour": 1, "is_fraud_label": 1},
        {"id": "TX-5012", "customer_id": "CUST-103", "amount": 149, "merchant": "PrepaidKey Hub", "mcc": "gift_cards", "channel": "WEB_CNP", "city": "Pune", "country": "IN", "lat": 18.5204, "lon": 73.8567, "device_id": "DEV-BOT-EMU04", "is_new_device": True, "is_vpn_proxy": True, "ip_country": "RU", "timestamp": ts(19, 41), "local_hour": 1, "is_fraud_label": 1},
        {"id": "TX-5013", "customer_id": "CUST-103", "amount": 18500, "merchant": "CryptoDrop Express", "mcc": "crypto_exchange", "channel": "WEB_CNP", "city": "Pune", "country": "IN", "lat": 18.5204, "lon": 73.8567, "device_id": "DEV-BOT-EMU04", "is_new_device": True, "is_vpn_proxy": True, "ip_country": "RU", "timestamp": ts(19, 46), "local_hour": 1, "is_fraud_label": 1},

        # --- CUST-104 Vikramaditya Singh (New Delhi HNI) : Legit high-ticket + mild FP + Moscow jump ---
        {"id": "TX-5014", "customer_id": "CUST-104", "amount": 12800, "merchant": "Bukhara ITC Maurya", "mcc": "dining", "channel": "POS_CHIP", "city": "New Delhi", "country": "IN", "lat": 28.5973, "lon": 77.1734, "device_id": "DEV-DEL-IPH16P", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(9, 10), "local_hour": 14, "is_fraud_label": 0},
        {"id": "TX-5015", "customer_id": "CUST-104", "amount": 42000, "merchant": "Taj Dubai Palm", "mcc": "hotel_travel", "channel": "WEB_CNP", "city": "Dubai", "country": "AE", "lat": 25.2048, "lon": 55.2708, "device_id": "DEV-DEL-MBP14", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "AE", "timestamp": ts(15, 20), "local_hour": 19, "is_fraud_label": 0},
        {"id": "TX-5016", "customer_id": "CUST-104", "amount": 215000, "merchant": "Moscow FX Desk", "mcc": "forex_broker", "channel": "API_WIRE", "city": "Moscow", "country": "RU", "lat": 55.7558, "lon": 37.6173, "device_id": "DEV-RU-LIN02", "is_new_device": True, "is_vpn_proxy": True, "ip_country": "CY", "timestamp": ts(15, 50), "local_hour": 18, "is_fraud_label": 1},
        {"id": "TX-5017", "customer_id": "CUST-104", "amount": 7400, "merchant": "IndianOil Fuel Station", "mcc": "fuel", "channel": "POS_CHIP", "city": "New Delhi", "country": "IN", "lat": 28.6139, "lon": 77.2090, "device_id": "DEV-DEL-IPH16P", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(3, 15), "local_hour": 8, "is_fraud_label": 0},

        # --- CUST-105 Ananya Sharma (Hyderabad) : Legit + Late-night Crypto VPN ---
        {"id": "TX-5018", "customer_id": "CUST-105", "amount": 1650, "merchant": "Ratnadeep Supermarket", "mcc": "grocery", "channel": "UPI", "city": "Hyderabad", "country": "IN", "lat": 17.4401, "lon": 78.3489, "device_id": "DEV-HYD-IPH14", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(5, 30), "local_hour": 11, "is_fraud_label": 0},
        {"id": "TX-5019", "customer_id": "CUST-105", "amount": 3800, "merchant": "Adobe Creative Cloud", "mcc": "saas_software", "channel": "WEB_CNP", "city": "Hyderabad", "country": "IN", "lat": 17.3850, "lon": 78.4867, "device_id": "DEV-HYD-IPAD", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(11, 0), "local_hour": 16, "is_fraud_label": 0},
        {"id": "TX-5020", "customer_id": "CUST-105", "amount": 64000, "merchant": "BitSphere Offshore", "mcc": "crypto_exchange", "channel": "WEB_CNP", "city": "Hyderabad", "country": "IN", "lat": 17.3850, "lon": 78.4867, "device_id": "DEV-TOR-NODE9", "is_new_device": True, "is_vpn_proxy": True, "ip_country": "US", "timestamp": ts(22, 10), "local_hour": 3, "is_fraud_label": 1},
        {"id": "TX-5021", "customer_id": "CUST-105", "amount": 29500, "merchant": "Apple Store Online IN", "mcc": "electronics_luxury", "channel": "WEB_CNP", "city": "Hyderabad", "country": "IN", "lat": 17.3850, "lon": 78.4867, "device_id": "DEV-HYD-NEWMAC", "is_new_device": True, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(14, 15), "local_hour": 19, "is_fraud_label": 0},  # realistic borderline legit purchase

        # --- CUST-106 Karthik Subramanian (Chennai SMB) : Legit + Gambling ATO ---
        {"id": "TX-5022", "customer_id": "CUST-106", "amount": 8900, "merchant": "Airtel Business Fiber", "mcc": "utilities", "channel": "NETBANKING", "city": "Chennai", "country": "IN", "lat": 13.0827, "lon": 80.2707, "device_id": "DEV-MAA-WIN11", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(4, 5), "local_hour": 9, "is_fraud_label": 0},
        {"id": "TX-5023", "customer_id": "CUST-106", "amount": 6400, "merchant": "Reliance Retail Supply", "mcc": "retail", "channel": "POS_CHIP", "city": "Chennai", "country": "IN", "lat": 13.0604, "lon": 80.2496, "device_id": "DEV-MAA-OP12", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(8, 45), "local_hour": 14, "is_fraud_label": 0},
        {"id": "TX-5024", "customer_id": "CUST-106", "amount": 96000, "merchant": "LuckyBet Casino Live", "mcc": "online_gambling", "channel": "WEB_CNP", "city": "Singapore", "country": "SG", "lat": 1.3521, "lon": 103.8198, "device_id": "DEV-SG-AND88", "is_new_device": True, "is_vpn_proxy": True, "ip_country": "PH", "timestamp": ts(20, 42), "local_hour": 4, "is_fraud_label": 1},

        # --- CUST-107 Meera Chatterjee (Kolkata) : Legit + High-Value Wire Spike ---
        {"id": "TX-5025", "customer_id": "CUST-107", "amount": 1820, "merchant": "Spencer's Daily Kolkata", "mcc": "grocery", "channel": "POS_CHIP", "city": "Kolkata", "country": "IN", "lat": 22.5726, "lon": 88.3639, "device_id": "DEV-CCU-IPH13", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(6, 10), "local_hour": 11, "is_fraud_label": 0},
        {"id": "TX-5026", "customer_id": "CUST-107", "amount": 2400, "merchant": "MedPlus Diagnostics", "mcc": "healthcare", "channel": "UPI", "city": "Kolkata", "country": "IN", "lat": 22.5726, "lon": 88.3639, "device_id": "DEV-CCU-IPH13", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(12, 20), "local_hour": 17, "is_fraud_label": 0},
        {"id": "TX-5027", "customer_id": "CUST-107", "amount": 134000, "merchant": "Apex Remittance Global", "mcc": "wire_transfer", "channel": "NETBANKING", "city": "Kolkata", "country": "IN", "lat": 22.5726, "lon": 88.3639, "device_id": "DEV-UNK-CHR91", "is_new_device": True, "is_vpn_proxy": False, "ip_country": "NG", "timestamp": ts(23, 5), "local_hour": 4, "is_fraud_label": 1},

        # --- CUST-108 Siddharth Verma (Mumbai) : Legit Travel + Borderline VPN + Impossible Jump ---
        {"id": "TX-5028", "customer_id": "CUST-108", "amount": 6800, "merchant": "IndiGo Airlines Booking", "mcc": "hotel_travel", "channel": "WEB_CNP", "city": "Mumbai", "country": "IN", "lat": 19.0896, "lon": 72.8656, "device_id": "DEV-MUM-LENOVO", "is_new_device": False, "is_vpn_proxy": False, "ip_country": "IN", "timestamp": ts(5, 0), "local_hour": 10, "is_fraud_label": 0},
        {"id": "TX-5029", "customer_id": "CUST-108", "amount": 14200, "merchant": "Corporate VPN SaaS", "mcc": "saas_software", "channel": "WEB_CNP", "city": "Mumbai", "country": "IN", "lat": 19.0760, "lon": 72.8777, "device_id": "DEV-MUM-FOLD5", "is_new_device": False, "is_vpn_proxy": True, "ip_country": "IN", "timestamp": ts(16, 15), "local_hour": 21, "is_fraud_label": 0},  # realistic borderline legit using corporate VPN
        {"id": "TX-5030", "customer_id": "CUST-108", "amount": 84500, "merchant": "Times Sq Digital Electronics", "mcc": "electronics_luxury", "channel": "WEB_CNP", "city": "New York", "country": "US", "lat": 40.7128, "lon": -74.0060, "device_id": "DEV-NYC-SAF3", "is_new_device": True, "is_vpn_proxy": False, "ip_country": "US", "timestamp": ts(16, 40), "local_hour": 11, "is_fraud_label": 1},
    ]


def _row_to_customer(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    d["typical_amounts"] = json.loads(d.pop("typical_amounts_json", "[]"))
    d["known_devices"] = json.loads(d.pop("known_devices_json", "[]"))
    return d


def _row_to_tx(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    d["reason_codes"] = json.loads(d.pop("reason_codes_json", "[]"))
    d["is_new_device"] = bool(d["is_new_device"])
    d["is_vpn_proxy"] = bool(d["is_vpn_proxy"])
    d["is_impossible_travel"] = bool(d["is_impossible_travel"])
    d["is_fraud_label"] = int(d["is_fraud_label"])
    return d


def _initial_review_status(risk_tier: str) -> str:
    if risk_tier == "APPROVE":
        return "AUTO_APPROVED"
    if risk_tier == "STEP_UP_OTP":
        return "OTP_CHALLENGED"
    return "OPEN"


def init_db(db_path: Path | str = DEFAULT_DB_PATH, seed_if_empty: bool = True) -> None:
    """Create schema and deterministically seed 8 customers + 30 scored transactions."""
    now = _utc_now_iso()
    with connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        if not seed_if_empty:
            return
        cur = conn.execute("SELECT COUNT(*) FROM customers")
        if cur.fetchone()[0] > 0:
            return

        customers_by_id: dict[str, dict[str, Any]] = {}
        for c in _build_seed_customers():
            amounts = c["typical_amounts"]
            avg_amt = round(sum(amounts) / len(amounts), 2)
            med_amt = round(float(statistics.median(amounts)), 2)
            mad_amt = round(_mad(amounts), 2)
            row_data = {
                **c,
                "avg_amount": avg_amt,
                "median_amount": med_amt,
                "mad_amount": mad_amt,
            }
            customers_by_id[c["id"]] = row_data
            conn.execute(
                """INSERT INTO customers (
                    id, full_name, email, phone, home_city, home_country, home_lat, home_lon,
                    account_tier, kyc_status, avg_amount, median_amount, mad_amount,
                    typical_amounts_json, active_hour_start, active_hour_end,
                    known_devices_json, account_age_days, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    c["id"], c["full_name"], c["email"], c["phone"],
                    c["home_city"], c["home_country"], c["home_lat"], c["home_lon"],
                    c["account_tier"], c["kyc_status"], avg_amt, med_amt, mad_amt,
                    json.dumps(amounts), c["active_hour_start"], c["active_hour_end"],
                    json.dumps(c["known_devices"]), c["account_age_days"], now,
                ),
            )

        # Score seed transactions chronologically per customer so travel speed & velocity burst are exact
        seed_txns = sorted(_build_seed_transactions(), key=lambda t: (t["timestamp"], t["id"]))
        history_by_cust: dict[str, list[dict[str, Any]]] = {cid: [] for cid in customers_by_id}

        for raw_tx in seed_txns:
            cust = customers_by_id[raw_tx["customer_id"]]
            scored = score_transaction(raw_tx, cust, history_by_cust[raw_tx["customer_id"]])
            tel = scored["telemetry"]
            tier = scored["risk_tier"]
            review_status = _initial_review_status(tier)

            conn.execute(
                """INSERT INTO transactions (
                    id, customer_id, amount, currency, merchant, mcc, channel,
                    city, country, lat, lon, device_id, is_new_device, is_vpn_proxy,
                    ip_country, timestamp, local_hour, risk_score, raw_score,
                    fraud_probability, risk_tier, reason_codes_json, summary,
                    is_fraud_label, review_status, reviewer_notes, reviewed_at,
                    distance_from_prev_km, travel_speed_kmh, delta_minutes, z_score,
                    velocity_1h_count, velocity_1h_amount, is_impossible_travel, created_at
                ) VALUES (?, ?, ?, 'INR', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', NULL, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    raw_tx["id"], raw_tx["customer_id"], float(raw_tx["amount"]),
                    raw_tx["merchant"], raw_tx["mcc"], raw_tx["channel"],
                    raw_tx["city"], raw_tx["country"], float(raw_tx["lat"]), float(raw_tx["lon"]),
                    raw_tx["device_id"], int(raw_tx["is_new_device"]), int(raw_tx["is_vpn_proxy"]),
                    raw_tx["ip_country"], raw_tx["timestamp"], int(tel["local_hour"]),
                    scored["risk_score"], int(scored["raw_score"]), scored["fraud_probability"],
                    tier, json.dumps(scored["reason_codes"]), scored["summary"],
                    int(raw_tx["is_fraud_label"]), review_status,
                    tel["distance_from_prev_km"], tel["travel_speed_kmh"], tel["delta_minutes"],
                    tel["z_score"], tel["velocity_1h_count"], tel["velocity_1h_amount"],
                    int(tel["is_impossible_travel"]), now,
                ),
            )

            history_by_cust[raw_tx["customer_id"]].append(raw_tx)

            if tier in ("MANUAL_REVIEW", "BLOCK"):
                case_id = f"CASE-{raw_tx['id'].split('-')[-1]}"
                priority = "CRITICAL" if tier == "BLOCK" else "HIGH"
                assignee = "Tier-2 Fraud Ops" if tier == "BLOCK" else "Analyst Queue"
                conn.execute(
                    """INSERT INTO investigation_cases (
                        id, transaction_id, priority, status, assigned_to,
                        action_taken, notes, created_at, updated_at
                    ) VALUES (?, ?, ?, 'OPEN', ?, '', ?, ?, ?)""",
                    (
                        case_id, raw_tx["id"], priority, assignee,
                        f"Auto-escalated by FinShield ensemble ({scored['risk_score']:.0f}/100): {scored['summary']}",
                        now, now,
                    ),
                )

        conn.execute(
            """INSERT INTO audit_logs (entity_type, entity_id, action, details, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            ("SYSTEM", "SEED", "INIT_COMPLETE", "Seeded 8 customer profiles and 30 scored labeled transactions.", now),
        )


def list_customers(db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    with connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM customers ORDER BY id ASC").fetchall()
        customers = [_row_to_customer(r) for r in rows]

        stats_rows = conn.execute(
            """SELECT customer_id,
                      COUNT(*) AS tx_count,
                      SUM(amount) AS total_spend,
                      AVG(risk_score) AS avg_risk,
                      MAX(risk_score) AS max_risk,
                      SUM(CASE WHEN is_fraud_label = 1 THEN 1 ELSE 0 END) AS fraud_count,
                      SUM(CASE WHEN risk_tier IN ('BLOCK','MANUAL_REVIEW') THEN 1 ELSE 0 END) AS alert_count
               FROM transactions
               GROUP BY customer_id"""
        ).fetchall()
        stats_map = {r["customer_id"]: dict(r) for r in stats_rows}

        last_tx_rows = conn.execute(
            """SELECT t.customer_id, t.city, t.country, t.timestamp, t.risk_tier
               FROM transactions t
               INNER JOIN (
                   SELECT customer_id, MAX(timestamp) AS max_ts
                   FROM transactions GROUP BY customer_id
               ) latest ON t.customer_id = latest.customer_id AND t.timestamp = latest.max_ts"""
        ).fetchall()
        last_map = {r["customer_id"]: dict(r) for r in last_tx_rows}

        for c in customers:
            s = stats_map.get(c["id"], {})
            last = last_map.get(c["id"], {})
            c["stats"] = {
                "tx_count": int(s.get("tx_count") or 0),
                "total_spend": round(float(s.get("total_spend") or 0.0), 2),
                "avg_risk": round(float(s.get("avg_risk") or 0.0), 1),
                "max_risk": round(float(s.get("max_risk") or 0.0), 1),
                "fraud_count": int(s.get("fraud_count") or 0),
                "alert_count": int(s.get("alert_count") or 0),
                "last_city": last.get("city", c["home_city"]),
                "last_country": last.get("country", c["home_country"]),
                "last_timestamp": last.get("timestamp"),
                "last_tier": last.get("risk_tier", "APPROVE"),
            }
        return customers


def get_customer(customer_id: str, db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    with connect(db_path) as conn:
        row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
        return _row_to_customer(row) if row else None


def get_recent_customer_txns(
    customer_id: str,
    db_path: Path | str = DEFAULT_DB_PATH,
    limit: int = 100,
) -> list[dict[str, Any]]:
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM transactions WHERE customer_id = ? ORDER BY timestamp ASC LIMIT ?",
            (customer_id, limit),
        ).fetchall()
        return [_row_to_tx(r) for r in rows]


def list_transactions(
    db_path: Path | str = DEFAULT_DB_PATH,
    q: str = "",
    tier: str = "",
    status: str = "",
    customer_id: str = "",
    label: str = "",
    limit: int = 200,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []

    if q:
        like = f"%{q.strip()}%"
        clauses.append("(t.id LIKE ? OR t.merchant LIKE ? OR t.city LIKE ? OR c.full_name LIKE ? OR t.summary LIKE ?)")
        params.extend([like, like, like, like, like])
    if tier and tier.upper() != "ALL":
        clauses.append("t.risk_tier = ?")
        params.append(tier.upper())
    if status and status.upper() != "ALL":
        if status.upper() == "QUEUE":
            clauses.append("(t.review_status IN ('OPEN','ESCALATED') OR t.risk_tier IN ('BLOCK','MANUAL_REVIEW'))")
        else:
            clauses.append("t.review_status = ?")
            params.append(status.upper())
    if customer_id and customer_id.upper() != "ALL":
        clauses.append("t.customer_id = ?")
        params.append(customer_id)
    if label in ("0", "1"):
        clauses.append("t.is_fraud_label = ?")
        params.append(int(label))

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        SELECT t.*, c.full_name AS customer_name, c.home_city AS customer_home_city,
               c.account_tier AS customer_tier, ic.id AS case_id, ic.priority AS case_priority,
               ic.status AS case_status
        FROM transactions t
        JOIN customers c ON c.id = t.customer_id
        LEFT JOIN investigation_cases ic ON ic.transaction_id = t.id
        {where}
        ORDER BY t.timestamp DESC, t.id DESC
        LIMIT ?
    """
    params.append(max(1, min(1000, int(limit))))

    with connect(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
        return [_row_to_tx(r) for r in rows]


def get_transaction(tx_id: str, db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    with connect(db_path) as conn:
        row = conn.execute(
            """SELECT t.*, c.full_name AS customer_name, c.email AS customer_email,
                      c.home_city AS customer_home_city, c.home_country AS customer_home_country,
                      c.median_amount AS customer_median_amount, c.mad_amount AS customer_mad_amount,
                      c.account_tier AS customer_tier,
                      ic.id AS case_id, ic.priority AS case_priority,
                      ic.status AS case_status, ic.assigned_to AS case_assigned_to,
                      ic.notes AS case_notes
               FROM transactions t
               JOIN customers c ON c.id = t.customer_id
               LEFT JOIN investigation_cases ic ON ic.transaction_id = t.id
               WHERE t.id = ?""",
            (tx_id,),
        ).fetchone()
        return _row_to_tx(row) if row else None


def create_transaction(payload: dict[str, Any], db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any]:
    customer_id = str(payload.get("customer_id", "")).strip()
    customer = get_customer(customer_id, db_path)
    if not customer:
        raise ValueError(f"Unknown customer_id: {customer_id}")

    amount = float(payload.get("amount", 0))
    if amount <= 0 or amount > 100_000_000:
        raise ValueError("Amount must be between 0.01 and 100,000,000.")

    merchant = str(payload.get("merchant", "")).strip()[:120]
    if not merchant:
        raise ValueError("Merchant name is required.")

    mcc = str(payload.get("mcc", "retail")).strip().lower()
    channel = str(payload.get("channel", "WEB_CNP")).strip().upper()
    city = str(payload.get("city", customer["home_city"])).strip()[:80]
    country = str(payload.get("country", customer["home_country"])).strip().upper()[:4]
    lat = float(payload.get("lat", customer["home_lat"]))
    lon = float(payload.get("lon", customer["home_lon"]))
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        raise ValueError("Invalid latitude/longitude coordinates.")

    device_id = str(payload.get("device_id", "")).strip()[:60] or (
        customer["known_devices"][0] if customer["known_devices"] else "DEV-UNKNOWN"
    )
    is_new_device = bool(payload.get("is_new_device", False)) or (
        device_id not in customer["known_devices"] and "is_new_device" not in payload
    )
    is_vpn_proxy = bool(payload.get("is_vpn_proxy", False))
    ip_country = str(payload.get("ip_country", country)).strip().upper()[:4]
    timestamp = str(payload.get("timestamp") or _utc_now_iso()).strip()
    local_hour = payload.get("local_hour")
    is_fraud_label = 1 if int(payload.get("is_fraud_label", 0)) else 0

    history = get_recent_customer_txns(customer_id, db_path)
    candidate = {
        "customer_id": customer_id,
        "amount": amount,
        "merchant": merchant,
        "mcc": mcc,
        "channel": channel,
        "city": city,
        "country": country,
        "lat": lat,
        "lon": lon,
        "device_id": device_id,
        "is_new_device": is_new_device,
        "is_vpn_proxy": is_vpn_proxy,
        "ip_country": ip_country,
        "timestamp": timestamp,
        "local_hour": local_hour,
    }
    scored = score_transaction(candidate, customer, history)
    tel = scored["telemetry"]
    tier = scored["risk_tier"]
    review_status = _initial_review_status(tier)
    tx_id = f"TX-{uuid.uuid4().hex[:6].upper()}"
    now = _utc_now_iso()

    with connect(db_path) as conn:
        conn.execute(
            """INSERT INTO transactions (
                id, customer_id, amount, currency, merchant, mcc, channel,
                city, country, lat, lon, device_id, is_new_device, is_vpn_proxy,
                ip_country, timestamp, local_hour, risk_score, raw_score,
                fraud_probability, risk_tier, reason_codes_json, summary,
                is_fraud_label, review_status, reviewer_notes, reviewed_at,
                distance_from_prev_km, travel_speed_kmh, delta_minutes, z_score,
                velocity_1h_count, velocity_1h_amount, is_impossible_travel, created_at
            ) VALUES (?, ?, ?, 'INR', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', NULL, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                tx_id, customer_id, amount, merchant, mcc, channel,
                city, country, lat, lon, device_id, int(is_new_device), int(is_vpn_proxy),
                ip_country, timestamp, int(tel["local_hour"]),
                scored["risk_score"], int(scored["raw_score"]), scored["fraud_probability"],
                tier, json.dumps(scored["reason_codes"]), scored["summary"],
                is_fraud_label, review_status,
                tel["distance_from_prev_km"], tel["travel_speed_kmh"], tel["delta_minutes"],
                tel["z_score"], tel["velocity_1h_count"], tel["velocity_1h_amount"],
                int(tel["is_impossible_travel"]), now,
            ),
        )

        if tier in ("MANUAL_REVIEW", "BLOCK"):
            case_id = f"CASE-{tx_id.split('-')[-1]}"
            priority = "CRITICAL" if tier == "BLOCK" else "HIGH"
            assignee = "Tier-2 Fraud Ops" if tier == "BLOCK" else "Analyst Queue"
            conn.execute(
                """INSERT INTO investigation_cases (
                    id, transaction_id, priority, status, assigned_to,
                    action_taken, notes, created_at, updated_at
                ) VALUES (?, ?, ?, 'OPEN', ?, '', ?, ?, ?)""",
                (case_id, tx_id, priority, assignee, f"Auto-created: {scored['summary']}", now, now),
            )

        conn.execute(
            """INSERT INTO audit_logs (entity_type, entity_id, action, details, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            ("TRANSACTION", tx_id, f"SCORED_{tier}", f"Score {scored['risk_score']:.0f}/100 for {customer['full_name']} — ₹{amount:,.0f} at {merchant}", now),
        )

    created = get_transaction(tx_id, db_path)
    assert created is not None
    return created


def review_transaction(
    tx_id: str,
    action: str,
    notes: str = "",
    is_fraud_label: int | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any] | None:
    action_u = action.strip().upper()
    status_map = {
        "APPROVE": ("APPROVED", "RESOLVED_LEGIT", 0),
        "BLOCK": ("BLOCKED", "RESOLVED_FRAUD", 1),
        "ESCALATE": ("ESCALATED", "ESCALATED", None),
    }
    if action_u not in status_map:
        raise ValueError("action must be APPROVE, BLOCK, or ESCALATE")

    review_status, case_status, inferred_label = status_map[action_u]
    now = _utc_now_iso()
    clean_notes = notes.strip()[:500]

    with connect(db_path) as conn:
        existing = conn.execute("SELECT id, is_fraud_label FROM transactions WHERE id = ?", (tx_id,)).fetchone()
        if not existing:
            return None

        new_label = int(existing["is_fraud_label"])
        if is_fraud_label in (0, 1):
            new_label = int(is_fraud_label)
        elif inferred_label is not None:
            new_label = inferred_label

        conn.execute(
            """UPDATE transactions
               SET review_status = ?, reviewer_notes = ?, reviewed_at = ?, is_fraud_label = ?
               WHERE id = ?""",
            (review_status, clean_notes, now, new_label, tx_id),
        )

        case_row = conn.execute("SELECT id FROM investigation_cases WHERE transaction_id = ?", (tx_id,)).fetchone()
        if case_row:
            conn.execute(
                """UPDATE investigation_cases
                   SET status = ?, action_taken = ?, notes = ?, updated_at = ?
                   WHERE transaction_id = ?""",
                (case_status, action_u, clean_notes or f"Analyst marked {action_u}", now, tx_id),
            )
        else:
            case_id = f"CASE-{tx_id.split('-')[-1]}"
            priority = "CRITICAL" if action_u in ("BLOCK", "ESCALATE") else "NORMAL"
            conn.execute(
                """INSERT INTO investigation_cases (
                    id, transaction_id, priority, status, assigned_to,
                    action_taken, notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'Analyst Override', ?, ?, ?, ?)""",
                (case_id, tx_id, priority, case_status, action_u, clean_notes or f"Manual review: {action_u}", now, now),
            )

        conn.execute(
            """INSERT INTO audit_logs (entity_type, entity_id, action, details, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            ("INVESTIGATION", tx_id, f"ANALYST_{action_u}", clean_notes or f"Decision set to {review_status}", now),
        )

    return get_transaction(tx_id, db_path)


def delete_transaction(tx_id: str, db_path: Path | str = DEFAULT_DB_PATH) -> bool:
    now = _utc_now_iso()
    with connect(db_path) as conn:
        existing = conn.execute("SELECT id, merchant, amount FROM transactions WHERE id = ?", (tx_id,)).fetchone()
        if not existing:
            return False
        conn.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
        conn.execute(
            """INSERT INTO audit_logs (entity_type, entity_id, action, details, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            ("TRANSACTION", tx_id, "DELETED", f"Removed {existing['merchant']} (₹{existing['amount']:,.0f})", now),
        )
        return True


def list_audit_logs(db_path: Path | str = DEFAULT_DB_PATH, limit: int = 12) -> list[dict[str, Any]]:
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (max(1, min(100, limit)),)
        ).fetchall()
        return [dict(r) for r in rows]


def get_dashboard_stats(db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any]:
    from app.engine import evaluate_model

    txns = list_transactions(db_path, limit=500)
    customers = list_customers(db_path)
    eval_data = evaluate_model(txns, threshold=55.0)

    total_volume = sum(float(t["amount"]) for t in txns)
    blocked_volume = sum(float(t["amount"]) for t in txns if t["risk_tier"] == "BLOCK" or t["review_status"] == "BLOCKED")
    fraud_volume = sum(float(t["amount"]) for t in txns if t["is_fraud_label"] == 1)
    open_cases = sum(1 for t in txns if t["review_status"] in ("OPEN", "ESCALATED"))
    impossible_count = sum(1 for t in txns if t["is_impossible_travel"])
    avg_score = (sum(float(t["risk_score"]) for t in txns) / len(txns)) if txns else 0.0

    # Tier breakdown
    tier_counts = {"APPROVE": 0, "STEP_UP_OTP": 0, "MANUAL_REVIEW": 0, "BLOCK": 0}
    for t in txns:
        tier_counts[t["risk_tier"]] = tier_counts.get(t["risk_tier"], 0) + 1

    # 24-hour local_hour distribution for SVG bar chart
    hourly = [{"hour": h, "label": f"{h:02d}", "legit": 0, "fraud": 0, "flagged": 0} for h in range(24)]
    for t in txns:
        h = int(t["local_hour"]) % 24
        if t["is_fraud_label"] == 1:
            hourly[h]["fraud"] += 1
        else:
            hourly[h]["legit"] += 1
        if t["risk_score"] >= 55:
            hourly[h]["flagged"] += 1

    # Scatter plot points (risk_score vs log-scaled/raw amount)
    scatter = [
        {
            "id": t["id"],
            "customer_name": t.get("customer_name", t["customer_id"]),
            "merchant": t["merchant"],
            "amount": float(t["amount"]),
            "risk_score": float(t["risk_score"]),
            "risk_tier": t["risk_tier"],
            "is_fraud_label": int(t["is_fraud_label"]),
            "city": t["city"],
            "travel_speed_kmh": float(t["travel_speed_kmh"]),
        }
        for t in txns
    ]

    # MCC risk aggregation
    mcc_agg: dict[str, dict[str, Any]] = {}
    for t in txns:
        m = t["mcc"]
        bucket = mcc_agg.setdefault(m, {"mcc": m, "count": 0, "fraud": 0, "volume": 0.0, "avg_score": 0.0})
        bucket["count"] += 1
        bucket["fraud"] += int(t["is_fraud_label"])
        bucket["volume"] += float(t["amount"])
        bucket["avg_score"] += float(t["risk_score"])
    mcc_breakdown = []
    for m, b in mcc_agg.items():
        b["avg_score"] = round(b["avg_score"] / b["count"], 1)
        b["volume"] = round(b["volume"], 2)
        mcc_breakdown.append(b)
    mcc_breakdown.sort(key=lambda x: (-x["avg_score"], -x["fraud"]))

    top_alerts = sorted(txns, key=lambda t: (-t["risk_score"], -t["amount"]))[:6]

    return {
        "kpis": {
            "total_transactions": len(txns),
            "total_customers": len(customers),
            "total_volume_inr": round(total_volume, 2),
            "blocked_volume_inr": round(blocked_volume, 2),
            "fraud_exposure_inr": round(fraud_volume, 2),
            "fraud_count": sum(1 for t in txns if t["is_fraud_label"] == 1),
            "open_cases": open_cases,
            "impossible_travel_alerts": impossible_count,
            "avg_risk_score": round(avg_score, 1),
            "model_auc": eval_data["metrics"]["auc"],
            "model_f1": eval_data["metrics"]["f1"],
            "false_positive_rate": eval_data["metrics"]["fpr"],
            "precision": eval_data["metrics"]["precision"],
            "recall": eval_data["metrics"]["recall"],
        },
        "tier_counts": tier_counts,
        "hourly_series": hourly,
        "scatter_points": scatter,
        "mcc_breakdown": mcc_breakdown[:8],
        "top_alerts": top_alerts,
        "audit_logs": list_audit_logs(db_path, limit=10),
    }


def export_transactions_csv(db_path: Path | str = DEFAULT_DB_PATH) -> str:
    txns = list_transactions(db_path, limit=1000)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "tx_id", "timestamp", "customer_id", "customer_name", "amount_inr", "merchant",
        "mcc", "channel", "city", "country", "ip_country", "is_new_device",
        "is_vpn_proxy", "distance_km", "delta_minutes", "travel_speed_kmh",
        "is_impossible_travel", "z_score", "velocity_1h_count", "risk_score",
        "fraud_probability", "risk_tier", "is_fraud_label", "review_status",
        "summary", "reviewer_notes",
    ])
    for t in txns:
        writer.writerow([
            _safe_csv_cell(t["id"]),
            _safe_csv_cell(t["timestamp"]),
            _safe_csv_cell(t["customer_id"]),
            _safe_csv_cell(t.get("customer_name", "")),
            f"{float(t['amount']):.2f}",
            _safe_csv_cell(t["merchant"]),
            _safe_csv_cell(t["mcc"]),
            _safe_csv_cell(t["channel"]),
            _safe_csv_cell(t["city"]),
            _safe_csv_cell(t["country"]),
            _safe_csv_cell(t["ip_country"]),
            "YES" if t["is_new_device"] else "NO",
            "YES" if t["is_vpn_proxy"] else "NO",
            f"{float(t['distance_from_prev_km']):.2f}",
            "" if t["delta_minutes"] is None else f"{float(t['delta_minutes']):.1f}",
            f"{float(t['travel_speed_kmh']):.1f}",
            "YES" if t["is_impossible_travel"] else "NO",
            f"{float(t['z_score']):.2f}",
            int(t["velocity_1h_count"]),
            f"{float(t['risk_score']):.1f}",
            f"{float(t['fraud_probability']):.4f}",
            _safe_csv_cell(t["risk_tier"]),
            int(t["is_fraud_label"]),
            _safe_csv_cell(t["review_status"]),
            _safe_csv_cell(t["summary"]),
            _safe_csv_cell(t["reviewer_notes"]),
        ])
    return buf.getvalue()
