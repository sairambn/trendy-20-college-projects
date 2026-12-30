"""Pure Python 3 stdlib fraud detection, XAI reason-code, and ROC/AUC evaluation engine.

Zero external dependencies. Implements:
1. Haversine great-circle distance and geo-impossible travel velocity detection.
2. Modified Z-score (Iglewicz & Hoaglin MAD-based robust outlier detector).
3. Multi-signal weighted fraud ensemble scorer (0-100) with logistic probability calibration.
4. Explainable AI (XAI) point-contribution reason codes & risk tier classification.
5. Dynamic Model Evaluation & Threshold Simulator (Confusion Matrix, ROC Curve, exact AUC
   via trapezoidal integration, PR-AUC, score histogram, and INR financial impact).
"""

from __future__ import annotations

import math
import statistics
from datetime import datetime, timezone
from typing import Any

EARTH_RADIUS_KM = 6371.0088
IMPOSSIBLE_TRAVEL_SPEED_KMH = 900.0
SUSPICIOUS_TRAVEL_SPEED_KMH = 500.0
MODIFIED_Z_CONSTANT = 0.6745

# Risky Merchant Category Codes (MCC) mapped to base risk metadata
MCC_CATALOG: dict[str, dict[str, Any]] = {
    "grocery": {"label": "Grocery & Supermarkets", "code": "5411", "risk_points": 0, "category": "Low"},
    "dining": {"label": "Dining & Restaurants", "code": "5812", "risk_points": 0, "category": "Low"},
    "utilities": {"label": "Utilities & Telecom", "code": "4900", "risk_points": 0, "category": "Low"},
    "healthcare": {"label": "Pharmacy & Healthcare", "code": "5912", "risk_points": 0, "category": "Low"},
    "fuel": {"label": "Fuel & Transport", "code": "5541", "risk_points": 2, "category": "Low"},
    "retail": {"label": "General Retail", "code": "5311", "risk_points": 2, "category": "Low"},
    "saas_software": {"label": "Cloud & SaaS Subscriptions", "code": "5734", "risk_points": 4, "category": "Moderate"},
    "hotel_travel": {"label": "Airlines & Hotels", "code": "4511", "risk_points": 5, "category": "Moderate"},
    "digital_goods": {"label": "Digital Goods & App Stores", "code": "5815", "risk_points": 7, "category": "Elevated"},
    "electronics_luxury": {"label": "Luxury Electronics & Jewelry", "code": "5944", "risk_points": 9, "category": "Elevated"},
    "gift_cards": {"label": "Prepaid Gift Cards & Vouchers", "code": "5999", "risk_points": 12, "category": "High"},
    "online_gambling": {"label": "Betting & Online Gaming", "code": "7995", "risk_points": 13, "category": "High"},
    "forex_broker": {"label": "Forex & Remittance Broker", "code": "6051", "risk_points": 12, "category": "High"},
    "wire_transfer": {"label": "International Wire Transfer", "code": "4829", "risk_points": 13, "category": "High"},
    "crypto_exchange": {"label": "Cryptocurrency Exchange", "code": "6050", "risk_points": 14, "category": "Critical"},
}

LOCATION_PRESETS: list[dict[str, Any]] = [
    {"city": "Mumbai", "country": "IN", "lat": 19.0760, "lon": 72.8777},
    {"city": "Bengaluru", "country": "IN", "lat": 12.9716, "lon": 77.5946},
    {"city": "New Delhi", "country": "IN", "lat": 28.6139, "lon": 77.2090},
    {"city": "Hyderabad", "country": "IN", "lat": 17.3850, "lon": 78.4867},
    {"city": "Chennai", "country": "IN", "lat": 13.0827, "lon": 80.2707},
    {"city": "Pune", "country": "IN", "lat": 18.5204, "lon": 73.8567},
    {"city": "Kolkata", "country": "IN", "lat": 22.5726, "lon": 88.3639},
    {"city": "Dubai", "country": "AE", "lat": 25.2048, "lon": 55.2708},
    {"city": "Singapore", "country": "SG", "lat": 1.3521, "lon": 103.8198},
    {"city": "London", "country": "GB", "lat": 51.5074, "lon": -0.1278},
    {"city": "New York", "country": "US", "lat": 40.7128, "lon": -74.0060},
    {"city": "Lagos", "country": "NG", "lat": 6.5244, "lon": 3.3792},
    {"city": "Moscow", "country": "RU", "lat": 55.7558, "lon": 37.6173},
    {"city": "Tokyo", "country": "JP", "lat": 35.6762, "lon": 139.6503},
]

SCENARIO_PRESETS: list[dict[str, Any]] = [
    {
        "id": "normal_grocery",
        "label": "Normal Grocery",
        "badge": "LEGIT",
        "description": "Routine daytime supermarket purchase in customer's home city on known device.",
        "customer_id": "CUST-101",
        "amount": 2450,
        "merchant": "Nature's Basket Bandra",
        "mcc": "grocery",
        "channel": "POS_CHIP",
        "city": "Mumbai",
        "country": "IN",
        "lat": 19.0760,
        "lon": 72.8777,
        "device_id": "DEV-MUM-IPH15",
        "is_new_device": False,
        "is_vpn_proxy": False,
        "ip_country": "IN",
        "offset_minutes": 180,
        "local_hour": 14,
        "expected_label": 0,
    },
    {
        "id": "impossible_travel",
        "label": "Impossible Travel Mumbai→London 20m",
        "badge": "CRITICAL",
        "description": "Card used in London just 20 minutes after a Mumbai transaction (>21,500 km/h!).",
        "customer_id": "CUST-101",
        "amount": 148500,
        "merchant": "Mayfair Luxury Watches",
        "mcc": "electronics_luxury",
        "channel": "POS_SWIPE",
        "city": "London",
        "country": "GB",
        "lat": 51.5074,
        "lon": -0.1278,
        "device_id": "DEV-LON-UNK99",
        "is_new_device": True,
        "is_vpn_proxy": False,
        "ip_country": "GB",
        "offset_minutes": 20,
        "local_hour": 3,
        "expected_label": 1,
    },
    {
        "id": "card_testing",
        "label": "Card Testing Burst",
        "badge": "HIGH",
        "description": "Small ₹49 probe on prepaid gift cards shortly after multiple micro-authorizations.",
        "customer_id": "CUST-103",
        "amount": 49,
        "merchant": "QuickVoucher Online",
        "mcc": "gift_cards",
        "channel": "WEB_CNP",
        "city": "Bengaluru",
        "country": "IN",
        "lat": 12.9716,
        "lon": 77.5946,
        "device_id": "DEV-BOT-EMU04",
        "is_new_device": True,
        "is_vpn_proxy": True,
        "ip_country": "RU",
        "offset_minutes": 4,
        "local_hour": 2,
        "expected_label": 1,
    },
    {
        "id": "account_takeover_wire",
        "label": "Account Takeover Wire",
        "badge": "CRITICAL",
        "description": "Massive off-hour international wire transfer from Lagos via VPN on brand new device.",
        "customer_id": "CUST-102",
        "amount": 425000,
        "merchant": "Apex Global Remit",
        "mcc": "wire_transfer",
        "channel": "NETBANKING",
        "city": "Lagos",
        "country": "NG",
        "lat": 6.5244,
        "lon": 3.3792,
        "device_id": "DEV-NG-WIN77",
        "is_new_device": True,
        "is_vpn_proxy": True,
        "ip_country": "NL",
        "offset_minutes": 35,
        "local_hour": 3,
        "expected_label": 1,
    },
    {
        "id": "crypto_vpn",
        "label": "Late-Night Crypto VPN",
        "badge": "HIGH",
        "description": "High-value crypto exchange deposit at 02:30 AM behind a proxy with IP mismatch.",
        "customer_id": "CUST-105",
        "amount": 92000,
        "merchant": "CoinVault Offshore",
        "mcc": "crypto_exchange",
        "channel": "WEB_CNP",
        "city": "New Delhi",
        "country": "IN",
        "lat": 28.6139,
        "lon": 77.2090,
        "device_id": "DEV-TOR-NODE1",
        "is_new_device": True,
        "is_vpn_proxy": True,
        "ip_country": "US",
        "offset_minutes": 90,
        "local_hour": 2,
        "expected_label": 1,
    },
    {
        "id": "legit_travel_hotel",
        "label": "Legit Business Hotel",
        "badge": "REVIEW",
        "description": "Plausible domestic flight distance hotel booking during daytime on known laptop.",
        "customer_id": "CUST-104",
        "amount": 18500,
        "merchant": "Taj Residency Hyderabad",
        "mcc": "hotel_travel",
        "channel": "WEB_CNP",
        "city": "Hyderabad",
        "country": "IN",
        "lat": 17.3850,
        "lon": 78.4867,
        "device_id": "DEV-DEL-MBP14",
        "is_new_device": False,
        "is_vpn_proxy": False,
        "ip_country": "IN",
        "offset_minutes": 260,
        "local_hour": 16,
        "expected_label": 0,
    },
]


def parse_iso_timestamp(value: str | datetime) -> datetime:
    """Parse an ISO-8601 timestamp into a timezone-aware UTC datetime."""
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    raw = str(value).strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two GPS coordinates."""
    phi1 = math.radians(float(lat1))
    phi2 = math.radians(float(lat2))
    d_phi = math.radians(float(lat2) - float(lat1))
    d_lambda = math.radians(float(lon2) - float(lon1))

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    a = min(1.0, max(0.0, a))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return EARTH_RADIUS_KM * c


def compute_travel_velocity(
    prev_tx: dict[str, Any] | None,
    lat: float,
    lon: float,
    timestamp: str | datetime,
) -> dict[str, Any]:
    """Compute geo-travel distance, elapsed minutes, implied speed (km/h), and flags."""
    if not prev_tx:
        return {
            "has_previous": False,
            "prev_city": None,
            "prev_country": None,
            "distance_km": 0.0,
            "delta_minutes": None,
            "speed_kmh": 0.0,
            "is_impossible_travel": False,
        }

    prev_lat = float(prev_tx.get("lat", 0.0))
    prev_lon = float(prev_tx.get("lon", 0.0))
    prev_ts = parse_iso_timestamp(prev_tx["timestamp"])
    cur_ts = parse_iso_timestamp(timestamp)

    distance_km = haversine_km(prev_lat, prev_lon, lat, lon)
    delta_seconds = abs((cur_ts - prev_ts).total_seconds())
    delta_minutes = delta_seconds / 60.0

    if distance_km < 1.0:
        speed_kmh = 0.0
        is_impossible = False
    elif delta_seconds < 1.0:
        # Essentially simultaneous transaction >50 km away -> teleport velocity cap
        speed_kmh = distance_km * 3600.0 if distance_km >= 50.0 else distance_km * 60.0
        is_impossible = distance_km >= 50.0
    else:
        speed_kmh = distance_km / (delta_seconds / 3600.0)
        is_impossible = distance_km >= 50.0 and speed_kmh > IMPOSSIBLE_TRAVEL_SPEED_KMH

    return {
        "has_previous": True,
        "prev_city": prev_tx.get("city", "Unknown"),
        "prev_country": prev_tx.get("country", ""),
        "distance_km": round(distance_km, 2),
        "delta_minutes": round(delta_minutes, 1),
        "speed_kmh": round(min(speed_kmh, 99999.0), 1),
        "is_impossible_travel": bool(is_impossible),
    }


def modified_z_score(value: float, history_values: list[float]) -> tuple[float, float, float]:
    """Compute Iglewicz & Hoaglin MAD-based Modified Z-score.

    Returns (z_score, median, mad).
    Formula: M_i = 0.6745 * (x_i - median) / MAD
    Handles zero-MAD edge cases with Mean Absolute Deviation fallback.
    """
    clean = [float(v) for v in history_values if v is not None and math.isfinite(float(v))]
    val = float(value)
    if not clean:
        return 0.0, val, 0.0

    med = float(statistics.median(clean))
    abs_devs = [abs(v - med) for v in clean]
    mad = float(statistics.median(abs_devs))

    if mad > 1e-6:
        z = MODIFIED_Z_CONSTANT * (val - med) / mad
    else:
        mean_ad = sum(abs_devs) / len(abs_devs)
        if mean_ad > 1e-6:
            z = (val - med) / (1.253314 * mean_ad)
        else:
            # Constant baseline history
            scale = max(abs(med) * 0.2, 1.0)
            z = (val - med) / scale

    return round(z, 2), round(med, 2), round(mad, 2)


def classify_risk_tier(score: float) -> str:
    """Map composite 0-100 risk score to operational FinTech decision tier."""
    if score >= 75.0:
        return "BLOCK"
    if score >= 55.0:
        return "MANUAL_REVIEW"
    if score >= 30.0:
        return "STEP_UP_OTP"
    return "APPROVE"


def calibrate_probability(score: float) -> float:
    """Convert ensemble score (0-100) into a smooth fraud probability via logistic map."""
    # Center inflection at score=52 with crisp slope
    logit = (float(score) - 52.0) / 11.5
    logit = max(-20.0, min(20.0, logit))
    prob = 1.0 / (1.0 + math.exp(-logit))
    return round(prob, 4)


def _format_inr(amount: float) -> str:
    return f"₹{amount:,.0f}"


def score_transaction(
    tx: dict[str, Any],
    customer: dict[str, Any],
    recent_history: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run the full multi-signal FinShield FraudAI ensemble scorer with XAI explanation.

    Returns composite score (0-100), risk tier, probability, telemetry metrics,
    and sorted XAI point-contribution reason codes.
    """
    recent_history = list(recent_history or [])
    reasons: list[dict[str, Any]] = []

    amount = max(0.0, float(tx.get("amount", 0.0)))
    mcc_key = str(tx.get("mcc", "retail")).lower()
    mcc_info = MCC_CATALOG.get(mcc_key, {"label": mcc_key.replace("_", " ").title(), "code": "0000", "risk_points": 4, "category": "Moderate"})
    lat = float(tx.get("lat", customer.get("home_lat", 0.0)))
    lon = float(tx.get("lon", customer.get("home_lon", 0.0)))
    city = str(tx.get("city", customer.get("home_city", "Unknown")))
    country = str(tx.get("country", customer.get("home_country", "IN"))).upper()
    ip_country = str(tx.get("ip_country", country)).upper()
    is_new_device = bool(tx.get("is_new_device", False))
    is_vpn_proxy = bool(tx.get("is_vpn_proxy", False))
    channel = str(tx.get("channel", "WEB_CNP")).upper()
    tx_ts = parse_iso_timestamp(tx.get("timestamp") or datetime.now(timezone.utc).isoformat())

    # Build chronological prior transactions strictly before (or excluding exact same id)
    tx_id = tx.get("id")
    prior_txns = [
        h for h in recent_history
        if (tx_id is None or h.get("id") != tx_id)
        and parse_iso_timestamp(h["timestamp"]) <= tx_ts
    ]
    prior_txns.sort(key=lambda r: parse_iso_timestamp(r["timestamp"]))
    prev_tx = prior_txns[-1] if prior_txns else None

    # --- Signal 1: Amount Anomaly (MAD-based Modified Z-score) ---
    typical_amounts = customer.get("typical_amounts") or []
    if isinstance(typical_amounts, str):
        import json
        try:
            typical_amounts = json.loads(typical_amounts)
        except Exception:
            typical_amounts = []
    if not typical_amounts:
        base_med = float(customer.get("median_amount", customer.get("avg_amount", 2500.0)))
        typical_amounts = [base_med * f for f in (0.6, 0.8, 0.95, 1.0, 1.1, 1.25, 1.4)]

    z_score, med_amt, mad_amt = modified_z_score(amount, typical_amounts)
    if z_score >= 12.0:
        pts = 28
        sev = "CRITICAL"
    elif z_score >= 6.0:
        pts = 24
        sev = "HIGH"
    elif z_score >= 3.5:
        pts = 18
        sev = "HIGH"
    elif z_score >= 2.2:
        pts = 11
        sev = "MEDIUM"
    elif z_score >= 1.5:
        pts = 5
        sev = "LOW"
    else:
        pts = 0
        sev = "NONE"

    if pts > 0:
        reasons.append({
            "code": "AMOUNT_ZSCORE",
            "signal": "Amount Anomaly (MAD Z-Score)",
            "points": pts,
            "severity": sev,
            "detail": f"{_format_inr(amount)} is {z_score:.2f}σ above median {_format_inr(med_amt)} (MAD {_format_inr(mad_amt)})",
        })

    # --- Signal 2: Haversine Geo-Impossible Travel Velocity ---
    travel = compute_travel_velocity(prev_tx, lat, lon, tx_ts)
    home_lat = float(customer.get("home_lat", lat))
    home_lon = float(customer.get("home_lon", lon))
    dist_from_home_km = round(haversine_km(home_lat, home_lon, lat, lon), 2)

    if travel["is_impossible_travel"]:
        speed = travel["speed_kmh"]
        pts = 30 if speed >= 1500 else 25
        reasons.append({
            "code": "IMPOSSIBLE_TRAVEL",
            "signal": "Geo-Impossible Travel",
            "points": pts,
            "severity": "CRITICAL",
            "detail": (
                f"{speed:,.0f} km/h implied ({travel['prev_city']} → {city}, "
                f"{travel['distance_km']:,.0f} km in {travel['delta_minutes']:.1f} min; limit {IMPOSSIBLE_TRAVEL_SPEED_KMH:.0f} km/h)"
            ),
        })
    elif travel["has_previous"] and travel["distance_km"] >= 80 and travel["speed_kmh"] >= SUSPICIOUS_TRAVEL_SPEED_KMH:
        reasons.append({
            "code": "HIGH_TRAVEL_VELOCITY",
            "signal": "Rapid Geo Displacement",
            "points": 16,
            "severity": "HIGH",
            "detail": (
                f"{travel['speed_kmh']:,.0f} km/h ({travel['prev_city']} → {city}, "
                f"{travel['distance_km']:,.0f} km in {travel['delta_minutes']:.1f} min)"
            ),
        })
    elif travel["has_previous"] and travel["distance_km"] >= 200 and travel["speed_kmh"] >= 220:
        reasons.append({
            "code": "TRAVEL_SHIFT",
            "signal": "Unusual Location Shift",
            "points": 8,
            "severity": "LOW",
            "detail": f"Moved {travel['distance_km']:,.0f} km from {travel['prev_city']} to {city} in {travel['delta_minutes']:.0f} min",
        })
    elif country != str(customer.get("home_country", "IN")).upper() and dist_from_home_km > 1200:
        reasons.append({
            "code": "FOREIGN_GEO",
            "signal": "Foreign Transaction Origin",
            "points": 9,
            "severity": "MEDIUM",
            "detail": f"Transacted in {city} ({country}), {dist_from_home_km:,.0f} km from home ({customer.get('home_city')})",
        })

    # --- Signal 3: Rolling 1-Hour Velocity Burst ---
    window_txns = [
        h for h in prior_txns
        if 0 <= (tx_ts - parse_iso_timestamp(h["timestamp"])).total_seconds() <= 3600
    ]
    velocity_1h_count = len(window_txns) + 1
    velocity_1h_amount = round(sum(float(h.get("amount", 0.0)) for h in window_txns) + amount, 2)

    if velocity_1h_count >= 5:
        pts = 18
        sev = "HIGH"
    elif velocity_1h_count >= 3:
        pts = 12
        sev = "MEDIUM"
    elif velocity_1h_count == 2 and velocity_1h_amount > med_amt * 5.0:
        pts = 9
        sev = "MEDIUM"
    else:
        pts = 0
        sev = "NONE"

    if pts > 0:
        reasons.append({
            "code": "VELOCITY_BURST",
            "signal": "1-Hour Velocity Burst",
            "points": pts,
            "severity": sev,
            "detail": f"{velocity_1h_count} txns totaling {_format_inr(velocity_1h_amount)} inside rolling 60-min window",
        })

    # --- Signal 4: Card-Testing Micro-Amount Burst Pattern ---
    micro_threshold = 250.0
    prior_micro_1h = [h for h in window_txns if float(h.get("amount", 0.0)) <= micro_threshold]
    if amount <= micro_threshold and len(prior_micro_1h) >= 2:
        reasons.append({
            "code": "CARD_TESTING_BURST",
            "signal": "Card-Testing Micro Burst",
            "points": 24,
            "severity": "CRITICAL",
            "detail": f"Micro-probe {_format_inr(amount)} follows {len(prior_micro_1h)} small authorizations within 60 min",
        })
    elif amount <= micro_threshold and (is_new_device or is_vpn_proxy or mcc_info["risk_points"] >= 10):
        reasons.append({
            "code": "CARD_TESTING_PROBE",
            "signal": "Suspicious Micro-Probe",
            "points": 14,
            "severity": "MEDIUM",
            "detail": f"Low-value {_format_inr(amount)} authorization paired with elevated device/MCC risk",
        })

    # --- Signal 5: Risky Merchant Category (MCC) ---
    mcc_pts = int(mcc_info["risk_points"])
    if mcc_pts > 0:
        sev = "HIGH" if mcc_pts >= 12 else ("MEDIUM" if mcc_pts >= 7 else "LOW")
        reasons.append({
            "code": "MCC_RISK",
            "signal": f"Merchant Category ({mcc_info['category']})",
            "points": mcc_pts,
            "severity": sev,
            "detail": f"MCC {mcc_info['code']} — {mcc_info['label']}",
        })

    # --- Signal 6: Odd-Hour Circadian Anomaly ---
    local_hour = tx.get("local_hour")
    if local_hour is None:
        # Approximate IST (+5:30) for IN customers, else UTC hour
        if country == "IN":
            local_hour = (tx_ts.hour + 5 + (1 if tx_ts.minute >= 30 else 0)) % 24
        else:
            local_hour = tx_ts.hour
    local_hour = int(local_hour) % 24
    start_h = int(customer.get("active_hour_start", 8))
    end_h = int(customer.get("active_hour_end", 22))
    is_odd_hour = (local_hour < start_h or local_hour > end_h)
    if 1 <= local_hour <= 4:
        reasons.append({
            "code": "CIRCADIAN_ODD_HOUR",
            "signal": "Deep Night Activity",
            "points": 10,
            "severity": "MEDIUM",
            "detail": f"Authorized at {local_hour:02d}:00 local (typical active window {start_h:02d}:00–{end_h:02d}:00)",
        })
    elif is_odd_hour:
        reasons.append({
            "code": "OFF_HOURS",
            "signal": "Off-Hours Activity",
            "points": 5,
            "severity": "LOW",
            "detail": f"Authorized at {local_hour:02d}:00 local outside normal {start_h:02d}:00–{end_h:02d}:00 band",
        })

    # --- Signal 7: Device / VPN / Proxy / IP Country Mismatch ---
    dev_pts = 0
    dev_parts: list[str] = []
    if is_new_device:
        dev_pts += 9
        dev_parts.append("Unrecognized device fingerprint")
    if is_vpn_proxy:
        dev_pts += 10
        dev_parts.append("VPN/Proxy/Tor exit node detected")
    if ip_country and ip_country != country:
        dev_pts += 11
        dev_parts.append(f"IP origin ({ip_country}) mismatches txn country ({country})")
    if dev_pts > 0:
        capped_dev_pts = min(22, dev_pts)
        sev = "CRITICAL" if capped_dev_pts >= 19 else ("HIGH" if capped_dev_pts >= 11 else "MEDIUM")
        reasons.append({
            "code": "DEVICE_NETWORK_RISK",
            "signal": "Device & Network Risk",
            "points": capped_dev_pts,
            "severity": sev,
            "detail": " · ".join(dev_parts),
        })

    # --- Channel modifier for high-risk CNP / Netbanking on unusual amount ---
    if channel in ("NETBANKING", "API_WIRE") and amount > max(med_amt * 4.0, 50000.0):
        reasons.append({
            "code": "HIGH_VALUE_RAIL",
            "signal": "High-Value Electronic Rail",
            "points": 6,
            "severity": "MEDIUM",
            "detail": f"{channel} rail carrying {_format_inr(amount)} (elevated irreversibility risk)",
        })

    # Sort descending by contribution
    reasons.sort(key=lambda r: (-r["points"], r["code"]))
    raw_score = sum(int(r["points"]) for r in reasons)
    risk_score = round(min(100.0, max(0.0, float(raw_score))), 1)
    risk_tier = classify_risk_tier(risk_score)
    fraud_prob = calibrate_probability(risk_score)

    return {
        "risk_score": risk_score,
        "raw_score": raw_score,
        "score_capped": raw_score > 100,
        "fraud_probability": fraud_prob,
        "risk_tier": risk_tier,
        "reason_codes": reasons,
        "summary": ", ".join(f"+{r['points']} {r['signal']}" for r in reasons[:4]) if reasons else "No significant risk signals triggered",
        "telemetry": {
            "z_score": z_score,
            "customer_median": med_amt,
            "customer_mad": mad_amt,
            "distance_from_prev_km": travel["distance_km"],
            "distance_from_home_km": dist_from_home_km,
            "delta_minutes": travel["delta_minutes"],
            "travel_speed_kmh": travel["speed_kmh"],
            "prev_city": travel["prev_city"],
            "is_impossible_travel": travel["is_impossible_travel"],
            "velocity_1h_count": velocity_1h_count,
            "velocity_1h_amount": velocity_1h_amount,
            "local_hour": local_hour,
            "mcc_label": mcc_info["label"],
            "mcc_code": mcc_info["code"],
        },
    }


def _confusion_at_threshold(
    rows: list[tuple[float, int, float]],
    threshold: float,
) -> dict[str, int]:
    tp = fp = tn = fn = 0
    for score, label, _amount in rows:
        pred = 1 if score >= threshold else 0
        if pred == 1 and label == 1:
            tp += 1
        elif pred == 1 and label == 0:
            fp += 1
        elif pred == 0 and label == 0:
            tn += 1
        else:
            fn += 1
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn}


def evaluate_model(
    transactions: list[dict[str, Any]],
    threshold: float = 55.0,
    avg_fp_friction_inr: float = 350.0,
) -> dict[str, Any]:
    """Evaluate ensemble predictions against ground-truth fraud labels at a threshold.

    Computes TP/FP/TN/FN, Precision, Recall, F1, Accuracy, FPR, Specificity, exact ROC curve
    & AUC via trapezoidal rule, PR-AUC, score distribution histogram, optimal F1 threshold,
    and INR fraud-saved vs customer-friction economics.
    """
    threshold = max(0.0, min(100.0, float(threshold)))
    avg_fp_friction_inr = max(0.0, float(avg_fp_friction_inr))

    rows: list[tuple[float, int, float]] = [
        (float(tx.get("risk_score", 0.0)), int(tx.get("is_fraud_label", 0)), float(tx.get("amount", 0.0)))
        for tx in transactions
    ]

    total = len(rows)
    positives = sum(1 for _s, y, _a in rows if y == 1)
    negatives = total - positives

    # Confusion matrix at requested threshold
    tp = fp = tn = fn = 0
    fraud_prevented = 0.0
    fraud_missed = 0.0
    for score, label, amount in rows:
        pred = 1 if score >= threshold else 0
        if pred == 1 and label == 1:
            tp += 1
            fraud_prevented += amount
        elif pred == 1 and label == 0:
            fp += 1
        elif pred == 0 and label == 0:
            tn += 1
        else:
            fn += 1
            fraud_missed += amount

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    accuracy = (tp + tn) / total if total > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0

    # Exact ROC curve across sentinel + unique score thresholds (decreasing threshold -> increasing FPR)
    unique_scores = sorted({s for s, _y, _a in rows}, reverse=True)
    roc_thresholds = [101.0] + unique_scores + [0.0]
    roc_points: list[dict[str, float]] = []
    seen_xy: set[tuple[float, float]] = set()
    for t in roc_thresholds:
        cm = _confusion_at_threshold(rows, t)
        cur_tpr = cm["tp"] / positives if positives > 0 else 0.0
        cur_fpr = cm["fp"] / negatives if negatives > 0 else 0.0
        key = (round(cur_fpr, 6), round(cur_tpr, 6))
        if key not in seen_xy:
            seen_xy.add(key)
            roc_points.append({
                "threshold": round(min(100.0, t), 1),
                "fpr": round(cur_fpr, 4),
                "tpr": round(cur_tpr, 4),
            })

    roc_points.sort(key=lambda p: (p["fpr"], p["tpr"]))
    if not roc_points or (roc_points[0]["fpr"] > 0.0 or roc_points[0]["tpr"] > 0.0):
        roc_points.insert(0, {"threshold": 100.0, "fpr": 0.0, "tpr": 0.0})
    if roc_points[-1]["fpr"] < 1.0 or roc_points[-1]["tpr"] < 1.0:
        roc_points.append({"threshold": 0.0, "fpr": 1.0, "tpr": 1.0})

    # Trapezoidal integration for exact ROC-AUC
    auc = 0.0
    for i in range(1, len(roc_points)):
        x1, y1 = roc_points[i - 1]["fpr"], roc_points[i - 1]["tpr"]
        x2, y2 = roc_points[i]["fpr"], roc_points[i]["tpr"]
        auc += (x2 - x1) * (y1 + y2) / 2.0
    auc = max(0.0, min(1.0, auc))

    # Precision-Recall curve & exact PR-AUC (always anchored at recall=0.0, precision=1.0)
    pr_points: list[dict[str, float]] = [{"threshold": 100.0, "recall": 0.0, "precision": 1.0}]
    for t in sorted(set(unique_scores + [100.0, 0.0]), reverse=True):
        cm = _confusion_at_threshold(rows, t)
        r = cm["tp"] / positives if positives > 0 else 0.0
        p = cm["tp"] / (cm["tp"] + cm["fp"]) if (cm["tp"] + cm["fp"]) > 0 else 1.0
        pr_points.append({"threshold": round(t, 1), "recall": round(r, 4), "precision": round(p, 4)})
    pr_points.sort(key=lambda pt: (pt["recall"], -pt["precision"]))
    pr_auc = 0.0
    for i in range(1, len(pr_points)):
        r1, p1 = pr_points[i - 1]["recall"], pr_points[i - 1]["precision"]
        r2, p2 = pr_points[i]["recall"], pr_points[i]["precision"]
        if r2 > r1:
            pr_auc += (r2 - r1) * (p1 + p2) / 2.0
    pr_auc = max(0.0, min(1.0, pr_auc))

    # Optimal F1 threshold sweep (0..100 step 1)
    best_t = 55
    best_f1 = -1.0
    best_net = -1e18
    best_net_t = 55
    for t in range(0, 101):
        cm = _confusion_at_threshold(rows, float(t))
        p = cm["tp"] / (cm["tp"] + cm["fp"]) if (cm["tp"] + cm["fp"]) > 0 else 0.0
        r = cm["tp"] / (cm["tp"] + cm["fn"]) if (cm["tp"] + cm["fn"]) > 0 else 0.0
        cur_f1 = (2.0 * p * r / (p + r)) if (p + r) > 0 else 0.0
        if cur_f1 > best_f1 or (abs(cur_f1 - best_f1) < 1e-9 and abs(t - 55) < abs(best_t - 55)):
            best_f1 = cur_f1
            best_t = t
        prev_amt = sum(a for s, y, a in rows if s >= t and y == 1)
        net = prev_amt - (cm["fp"] * avg_fp_friction_inr)
        if net > best_net:
            best_net = net
            best_net_t = t

    # Score distribution histogram (10 bins: 0-9, 10-19, ..., 90-100)
    histogram = []
    for b in range(10):
        lo = b * 10
        hi = 100 if b == 9 else (b + 1) * 10 - 0.001
        legit_c = sum(1 for s, y, _a in rows if y == 0 and lo <= s <= hi)
        fraud_c = sum(1 for s, y, _a in rows if y == 1 and lo <= s <= hi)
        histogram.append({
            "bin": f"{lo}-{100 if b == 9 else lo + 9}",
            "start": lo,
            "end": 100 if b == 9 else lo + 10,
            "legit": legit_c,
            "fraud": fraud_c,
        })

    friction_cost = fp * avg_fp_friction_inr
    net_savings = fraud_prevented - friction_cost

    return {
        "threshold": round(threshold, 1),
        "sample_size": total,
        "positives": positives,
        "negatives": negatives,
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "metrics": {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "accuracy": round(accuracy, 4),
            "fpr": round(fpr, 4),
            "tpr": round(recall, 4),
            "specificity": round(specificity, 4),
            "auc": round(auc, 4),
            "pr_auc": round(pr_auc, 4),
        },
        "roc_curve": roc_points,
        "pr_curve": pr_points,
        "histogram": histogram,
        "financial": {
            "avg_fp_friction_inr": round(avg_fp_friction_inr, 2),
            "fraud_prevented_inr": round(fraud_prevented, 2),
            "fraud_missed_inr": round(fraud_missed, 2),
            "total_fraud_exposure_inr": round(fraud_prevented + fraud_missed, 2),
            "friction_cost_inr": round(friction_cost, 2),
            "net_savings_inr": round(net_savings, 2),
            "optimal_f1_threshold": best_t,
            "optimal_f1": round(best_f1, 4),
            "optimal_net_threshold": best_net_t,
        },
    }
