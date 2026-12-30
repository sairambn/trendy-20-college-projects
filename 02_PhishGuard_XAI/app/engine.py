"""PhishGuard XAI Detection Engine (Pure Python 3 stdlib, zero external dependencies).

Implements:
1. URL Lexical & Structural Feature Extractor (24 features)
2. Unicode Homograph / Confusable Skeleton & Levenshtein Brand-Spoof Detector (35 brands)
3. Shannon Entropy Calculator (domain, path, query, max token)
4. Email / SMS Smishing Content Analyzer (header spoofing, urgency, OTP/KYC lures, embedded URLs)
5. Explainable Weighted Logistic Risk Classifier with per-feature attribution, MITRE ATT&CK tags,
   remediation steps, and benchmark evaluation metrics.
"""

from __future__ import annotations

import ipaddress
import math
import re
import unicodedata
from collections import Counter
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

# ---------------------------------------------------------------------------
# Reference Datasets (Offline, Curated Threat Intelligence)
# ---------------------------------------------------------------------------

TARGET_BRANDS: dict[str, list[str]] = {
    "paypal": ["paypal.com", "paypal.me"],
    "google": ["google.com", "google.co.in", "gmail.com", "accounts.google.com"],
    "microsoft": ["microsoft.com", "live.com", "outlook.com", "office.com", "microsoftonline.com"],
    "apple": ["apple.com", "icloud.com"],
    "amazon": ["amazon.com", "amazon.in", "amazon.co.uk", "aws.amazon.com"],
    "hdfc": ["hdfcbank.com", "hdfcbank.net"],
    "sbi": ["onlinesbi.sbi", "sbi.co.in", "onlinesbi.com"],
    "icici": ["icicibank.com"],
    "axisbank": ["axisbank.com"],
    "kotak": ["kotak.com"],
    "paytm": ["paytm.com"],
    "phonepe": ["phonepe.com"],
    "netflix": ["netflix.com"],
    "linkedin": ["linkedin.com"],
    "facebook": ["facebook.com", "fb.com"],
    "instagram": ["instagram.com"],
    "whatsapp": ["whatsapp.com"],
    "twitter": ["twitter.com", "x.com"],
    "github": ["github.com"],
    "dropbox": ["dropbox.com"],
    "adobe": ["adobe.com"],
    "coinbase": ["coinbase.com"],
    "binance": ["binance.com"],
    "metamask": ["metamask.io"],
    "chase": ["chase.com"],
    "wellsfargo": ["wellsfargo.com"],
    "citibank": ["citi.com", "citibank.com"],
    "bankofamerica": ["bankofamerica.com"],
    "dhl": ["dhl.com"],
    "fedex": ["fedex.com"],
    "usps": ["usps.com"],
    "telegram": ["telegram.org", "t.me"],
    "discord": ["discord.com"],
    "steam": ["steampowered.com", "steamcommunity.com"],
    "spotify": ["spotify.com"],
}

# Flattened set of known legitimate domains for allow-awareness and brand checks
ALL_BRAND_DOMAINS: set[str] = {
    domain for domains in TARGET_BRANDS.values() for domain in domains
}

URL_SHORTENERS: set[str] = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly",
    "rb.gy", "cutt.ly", "shorturl.at", "rebrand.ly", "tiny.cc", "bl.ink",
    "s.id", "v.gd", "bit.do", "mcaf.ee", "lnkd.in", "qr.ae",
}

RISKY_TLDS: set[str] = {
    "zip", "mov", "xyz", "tk", "ml", "ga", "cf", "gq", "top", "click",
    "loan", "work", "support", "online", "site", "buzz", "rest", "icu",
    "vip", "shop", "link", "live", "fit", "quest", "cfd", "sbs", "kim",
    "racing", "party", "stream", "download", "review", "date", "faith",
}

MULTI_PART_TLDS: set[str] = {
    "co.in", "gov.in", "org.in", "net.in", "ac.in", "edu.in", "firm.in",
    "co.uk", "org.uk", "gov.uk", "ac.uk", "com.au", "net.au", "org.au",
    "co.jp", "com.br", "co.nz", "co.za", "com.sg", "com.mx",
}

SUSPICIOUS_URL_KEYWORDS: tuple[str, ...] = (
    "login", "signin", "sign-in", "verify", "verification", "secure", "account",
    "update", "password", "passwd", "reset", "confirm", "banking", "billing",
    "suspend", "suspended", "unlock", "recover", "wallet", "kyc", "otp",
    "auth", "authenticate", "webscr", "refund", "claim", "alert", "limited",
    "security", "validation", "portal", "pan-update", "aadhaar",
)

# Cyrillic, Greek, and Latin lookalike characters mapped to ASCII skeleton
CONFUSABLES_MAP: dict[str, str] = {
    # Cyrillic lowercase
    "\u0430": "a",  # а
    "\u0435": "e",  # е
    "\u043e": "o",  # о
    "\u0440": "p",  # р
    "\u0441": "c",  # с
    "\u0443": "y",  # у
    "\u0445": "x",  # х
    "\u0455": "s",  # ѕ
    "\u0456": "i",  # і
    "\u0458": "j",  # ј
    "\u04bb": "h",  # һ
    "\u0501": "d",  # ԁ
    "\u051b": "q",  # ԛ
    "\u051d": "w",  # ԝ
    "\u043a": "k",  # к
    "\u043c": "m",  # м
    "\u043d": "h",  # н
    "\u0442": "t",  # т
    "\u0433": "r",  # г
    "\u0432": "b",  # в
    "\u04cf": "l",  # ӏ
    # Cyrillic uppercase
    "\u0410": "a",  # А
    "\u0412": "b",  # В
    "\u0415": "e",  # Е
    "\u041a": "k",  # К
    "\u041c": "m",  # М
    "\u041d": "h",  # Н
    "\u041e": "o",  # О
    "\u0420": "p",  # Р
    "\u0421": "c",  # С
    "\u0422": "t",  # Т
    "\u0425": "x",  # Х
    "\u0405": "s",  # Ѕ
    "\u0406": "i",  # І
    "\u0408": "j",  # Ј
    # Greek lowercase
    "\u03b1": "a",  # α
    "\u03b5": "e",  # ε
    "\u03bf": "o",  # ο
    "\u03c1": "p",  # ρ
    "\u03c5": "u",  # υ
    "\u03bd": "v",  # ν
    "\u03ba": "k",  # κ
    "\u03b9": "i",  # ι
    "\u03c7": "x",  # χ
    "\u03b7": "n",  # η
    "\u03c4": "t",  # τ
    "\u03b6": "z",  # ζ
    "\u03c9": "w",  # ω
    # Greek uppercase
    "\u0391": "a",  # Α
    "\u0392": "b",  # Β
    "\u0395": "e",  # Ε
    "\u0396": "z",  # Ζ
    "\u0397": "h",  # Η
    "\u0399": "i",  # Ι
    "\u039a": "k",  # Κ
    "\u039c": "m",  # Μ
    "\u039d": "n",  # Ν
    "\u039f": "o",  # Ο
    "\u03a1": "p",  # Ρ
    "\u03a4": "t",  # Τ
    "\u03a5": "y",  # Υ
    "\u03a7": "x",  # Χ
    # Fullwidth / mathematical / dotless Latin
    "\u0131": "i",  # ı
    "\u017f": "s",  # ſ
    "\u0261": "g",  # ɡ
    "\u0251": "a",  # ɑ
    "\u00e0": "a", "\u00e1": "a", "\u00e2": "a", "\u00e3": "a", "\u00e4": "a",
    "\u00e8": "e", "\u00e9": "e", "\u00ea": "e", "\u00eb": "e",
    "\u00ec": "i", "\u00ed": "i", "\u00ee": "i", "\u00ef": "i",
    "\u00f2": "o", "\u00f3": "o", "\u00f4": "o", "\u00f5": "o", "\u00f6": "o",
    "\u00f9": "u", "\u00fa": "u", "\u00fb": "u", "\u00fc": "u",
    "\u2010": "-", "\u2011": "-", "\u2013": "-", "\u2014": "-",
}

ASCII_LEET_MAP: dict[str, str] = {
    "0": "o",
    "1": "l",
    "3": "e",
    "4": "a",
    "5": "s",
    "6": "g",
    "7": "t",
    "8": "b",
    "@": "a",
    "$": "s",
}

URGENCY_PATTERNS: list[tuple[str, float]] = [
    ("account suspended", 1.3),
    ("account will be suspended", 1.5),
    ("account has been suspended", 1.5),
    ("temporarily suspended", 1.2),
    ("permanently blocked", 1.4),
    ("blocked within", 1.3),
    ("urgent action", 1.2),
    ("immediate action", 1.2),
    ("act immediately", 1.2),
    ("within 24 hours", 1.1),
    ("within 48 hours", 0.9),
    ("final warning", 1.3),
    ("final notice", 1.2),
    ("unauthorized access", 1.1),
    ("unauthorized login", 1.1),
    ("unusual sign-in", 0.9),
    ("security alert", 0.8),
    ("verify immediately", 1.3),
    ("expire today", 1.1),
    ("expires in", 0.8),
    ("legal action", 1.3),
    ("avoid suspension", 1.2),
    ("prevent closure", 1.2),
    ("deactivated", 1.1),
    ("locked out", 0.9),
]

CREDENTIAL_PATTERNS: list[tuple[str, float]] = [
    ("enter your password", 1.5),
    ("confirm your password", 1.4),
    ("reset your password", 0.8),
    ("verify your otp", 1.5),
    ("share otp", 1.6),
    ("one-time password", 1.1),
    ("cvv", 1.4),
    ("card number", 1.2),
    ("bank details", 1.3),
    ("kyc update", 1.4),
    ("update your kyc", 1.5),
    ("complete kyc", 1.3),
    ("pan card", 1.1),
    ("aadhaar", 1.1),
    ("upi pin", 1.6),
    ("netbanking password", 1.6),
    ("confirm your identity", 1.0),
    ("verify your account", 1.1),
    ("click here to verify", 1.3),
    ("click the link below", 1.0),
    ("login to claim", 1.3),
    ("reward waiting", 1.0),
    ("refund processed", 0.9),
    ("wire transfer", 1.1),
    ("gift card", 1.1),
    ("seed phrase", 1.8),
    ("recovery phrase", 1.7),
]

RISKY_ATTACHMENTS: tuple[str, ...] = (
    ".exe", ".scr", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".iso",
    ".img", ".apk", ".zip", ".rar", ".7z", ".html", ".hta", ".docm", ".xlsm",
)

MITRE_CATALOG: dict[str, dict[str, str]] = {
    "T1566.001": {
        "id": "T1566.001",
        "name": "Phishing: Spearphishing Attachment",
        "tactic": "Initial Access",
    },
    "T1566.002": {
        "id": "T1566.002",
        "name": "Phishing: Spearphishing Link",
        "tactic": "Initial Access",
    },
    "T1566.003": {
        "id": "T1566.003",
        "name": "Phishing: Spearphishing via Service / Smishing",
        "tactic": "Initial Access",
    },
    "T1036.005": {
        "id": "T1036.005",
        "name": "Masquerading: Match Legitimate Name or Location",
        "tactic": "Defense Evasion",
    },
    "T1027": {
        "id": "T1027",
        "name": "Obfuscated Files or Information",
        "tactic": "Defense Evasion",
    },
    "T1598.003": {
        "id": "T1598.003",
        "name": "Phishing for Information: Spearphishing Link",
        "tactic": "Reconnaissance",
    },
    "T1204.001": {
        "id": "T1204.001",
        "name": "User Execution: Malicious Link",
        "tactic": "Execution",
    },
    "T1583.001": {
        "id": "T1583.001",
        "name": "Acquire Infrastructure: Domains",
        "tactic": "Resource Development",
    },
}

# Logistic classifier weights for URL analysis (calibrated for strong F1 on real phishing patterns)
URL_BIAS = -2.35
URL_WEIGHTS: dict[str, tuple[float, str, str]] = {
    "homograph_attack": (4.20, "Unicode Homograph / Confusable", "Brand Spoofing"),
    "uses_punycode": (2.30, "Punycode (xn--) Encoding", "Brand Spoofing"),
    "mixed_scripts": (2.60, "Mixed Unicode Scripts in Host", "Brand Spoofing"),
    "typosquat_similarity": (3.40, "Brand Typosquat (Levenshtein)", "Brand Spoofing"),
    "brand_in_subdomain_or_path": (2.15, "Brand Impersonation in Subdomain/Path", "Brand Spoofing"),
    "has_ip_host": (3.10, "Raw / Obfuscated IP Host", "Structural"),
    "has_at_symbol": (2.75, "'@' Credential-Redirect Symbol", "Structural"),
    "has_double_slash_redirect": (1.60, "Double-Slash Path Redirect", "Structural"),
    "has_risky_tld": (1.85, "High-Abuse / Risky TLD", "Domain"),
    "is_shortener": (1.45, "URL Shortener Obfuscation", "Obfuscation"),
    "has_non_standard_port": (1.75, "Non-Standard Network Port", "Structural"),
    "is_http_only": (0.85, "Unencrypted HTTP Scheme", "Transport"),
    "subdomain_depth_risk": (1.35, "Excessive Subdomain Depth", "Structural"),
    "hyphen_abuse": (1.40, "Hostname Hyphen Abuse", "Lexical"),
    "url_length_risk": (1.10, "Abnormal URL Length", "Lexical"),
    "percent_encoding_risk": (1.45, "Hex / Percent-Encoding Ratio", "Obfuscation"),
    "digit_ratio_risk": (0.95, "High Hostname Digit Ratio", "Lexical"),
    "query_param_risk": (0.80, "Excessive Query Parameters", "Structural"),
    "suspicious_keywords_risk": (1.95, "Phishing Lure Keywords", "Semantic"),
    "domain_entropy_risk": (1.85, "High Domain Shannon Entropy (DGA)", "Entropy"),
    "path_query_entropy_risk": (1.10, "High Path/Query Token Entropy", "Entropy"),
    "known_brand_domain": (-2.40, "Verified Official Brand Domain", "Reputation"),
    "https_clean_tld": (-0.65, "HTTPS with Standard TLD", "Transport"),
}

# ---------------------------------------------------------------------------
# Core Mathematical & String Algorithms
# ---------------------------------------------------------------------------


def shannon_entropy(text: str) -> float:
    """Compute Shannon entropy H(X) = -sum(p(x) * log2(p(x))) in bits/character."""
    if not text:
        return 0.0
    length = len(text)
    counts = Counter(text)
    return round(
        -sum((count / length) * math.log2(count / length) for count in counts.values()),
        4,
    )


def levenshtein_distance(a: str, b: str) -> int:
    """Exact Levenshtein edit distance using O(min(|a|,|b|)) space DP."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ch_a in enumerate(a, start=1):
        curr = [i]
        for j, ch_b in enumerate(b, start=1):
            cost = 0 if ch_a == ch_b else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def sigmoid(z: float) -> float:
    """Numerically stable logistic sigmoid function."""
    if z >= 0:
        exp_neg = math.exp(-z)
        return 1.0 / (1.0 + exp_neg)
    exp_pos = math.exp(z)
    return exp_pos / (1.0 + exp_pos)


def _char_script(ch: str) -> str | None:
    """Return simplified Unicode script family for alphabetic characters."""
    if not ch.isalpha():
        return None
    name = unicodedata.name(ch, "")
    if "CYRILLIC" in name:
        return "CYRILLIC"
    if "GREEK" in name:
        return "GREEK"
    if "LATIN" in name:
        return "LATIN"
    if "ARMENIAN" in name:
        return "ARMENIAN"
    if "CHEROKEE" in name:
        return "CHEROKEE"
    if ord(ch) < 128:
        return "LATIN"
    return "OTHER"


def to_confusable_skeleton(text: str, leet: bool = True) -> str:
    """Map Unicode confusables (Cyrillic/Greek/diacritics) and visual ASCII tricks to skeleton."""
    normalized = unicodedata.normalize("NFKC", text).lower()
    out: list[str] = []
    for ch in normalized:
        if ch in CONFUSABLES_MAP:
            out.append(CONFUSABLES_MAP[ch])
        else:
            decomp = unicodedata.normalize("NFD", ch)
            base = "".join(c for c in decomp if unicodedata.category(c) != "Mn")
            if leet and base in ASCII_LEET_MAP:
                out.append(ASCII_LEET_MAP[base])
            else:
                out.append(base)
    skeleton = "".join(out)
    # Collapse common visual multi-character ligature spoofs
    skeleton = skeleton.replace("rn", "m").replace("vv", "w").replace("cl", "d")
    return skeleton


def split_domain(hostname: str) -> tuple[str, str, str, str]:
    """Return (subdomain, sld, tld, registered_domain) handling multi-part TLDs."""
    clean = hostname.strip(".").lower()
    if not clean:
        return "", "", "", ""
    if _detect_ip_address(clean):
        return "", clean, "", clean
    parts = clean.split(".")
    if len(parts) == 1:
        return "", parts[0], "", parts[0]
    if len(parts) >= 3 and ".".join(parts[-2:]) in MULTI_PART_TLDS:
        tld = ".".join(parts[-2:])
        sld = parts[-3]
        sub = ".".join(parts[:-3])
    else:
        tld = parts[-1]
        sld = parts[-2]
        sub = ".".join(parts[:-2])
    registered = f"{sld}.{tld}"
    return sub, sld, tld, registered


def _detect_ip_address(hostname: str) -> str | None:
    """Detect IPv4, IPv6, decimal, or hex-obfuscated IP address hosts."""
    host = hostname.strip("[]")
    if not host:
        return None
    try:
        ip = ipaddress.ip_address(host)
        return "ipv6" if ip.version == 6 else "ipv4"
    except ValueError:
        pass
    # Pure decimal integer IP like http://3232235777/
    if re.fullmatch(r"\d{8,10}", host):
        return "decimal_ip"
    # Hex dotted IP like 0x7f.0x0.0x0.0x1
    if re.fullmatch(r"(0x[0-9a-fA-F]+\.){3}0x[0-9a-fA-F]+", host):
        return "hex_ip"
    return None


def _decode_idna_safe(hostname: str) -> tuple[str, bool]:
    """Return (unicode_decoded_hostname, has_punycode)."""
    has_punycode = "xn--" in hostname.lower()
    if not has_punycode:
        return hostname, False
    try:
        decoded_labels: list[str] = []
        for label in hostname.split("."):
            if label.lower().startswith("xn--"):
                decoded_labels.append(label.encode("ascii").decode("idna"))
            else:
                decoded_labels.append(label)
        return ".".join(decoded_labels), True
    except (UnicodeError, ValueError):
        return hostname, True


def _normalize_url_input(raw_url: str) -> tuple[str, bool]:
    """Ensure URL has a scheme for urlparse while tracking whether scheme was explicit."""
    url = raw_url.strip()
    if not url:
        return "", False
    has_scheme = bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url))
    if not has_scheme:
        return "http://" + url, False
    return url, True


def _is_official_brand_domain(registered: str, hostname: str) -> str | None:
    """Return canonical brand name if hostname is an exact official domain of a tracked brand."""
    # Only consider ASCII pure domains to avoid homographs passing as official
    if not all(ord(c) < 128 for c in hostname):
        return None
    reg_lower = registered.lower()
    host_lower = hostname.lower()
    for brand, domains in TARGET_BRANDS.items():
        if reg_lower in domains or host_lower in domains:
            return brand
    return None


# ---------------------------------------------------------------------------
# Homograph & Brand-Spoof Analyzer
# ---------------------------------------------------------------------------


def detect_homograph_and_brand_spoof(
    hostname: str,
    subdomain: str,
    sld: str,
    path_and_query: str,
) -> dict[str, Any]:
    """Detect Unicode homographs, mixed scripts, punycode spoofs, and Levenshtein typosquats."""
    decoded_host, has_punycode = _decode_idna_safe(hostname)
    decoded_sub, decoded_sld, decoded_tld, decoded_reg = split_domain(decoded_host)

    # Identify scripts & non-ASCII confusable characters in hostname
    scripts: set[str] = set()
    confusable_chars: list[dict[str, str]] = []
    for ch in decoded_host:
        script = _char_script(ch)
        if script:
            scripts.add(script)
        if ord(ch) > 127:
            mapped = CONFUSABLES_MAP.get(ch, unicodedata.normalize("NFKD", ch)[:1])
            confusable_chars.append({
                "char": ch,
                "codepoint": f"U+{ord(ch):04X}",
                "looks_like": mapped,
                "name": unicodedata.name(ch, "UNKNOWN"),
            })

    mixed_scripts = len(scripts) > 1
    non_ascii_host = any(ord(ch) > 127 for ch in decoded_host)

    # Skeleton representation
    skeleton_sld = to_confusable_skeleton(decoded_sld, leet=True)
    skeleton_sld_noleet = to_confusable_skeleton(decoded_sld, leet=False)
    skeleton_host = to_confusable_skeleton(decoded_host, leet=True)

    official_brand = _is_official_brand_domain(decoded_reg, decoded_host)
    homograph_detected = False
    matched_brand: str | None = None
    best_distance: int | None = None
    best_similarity: float = 0.0
    spoof_reason: str | None = None
    brand_in_wrong_place: str | None = None

    # Check exact official domain first (cannot spoof itself if pure ASCII)
    if official_brand is None:
        # 1. Exact skeleton match against known brand (catches pаypаl, аpple, paypa1, g00gle, rnirrosoft)
        sld_compact = skeleton_sld.replace("-", "")
        sld_noleet_compact = skeleton_sld_noleet.replace("-", "")
        for brand in TARGET_BRANDS:
            if len(brand) < 3:
                continue
            if non_ascii_host and (
                brand == sld_noleet_compact
                or brand in sld_noleet_compact
                or brand == sld_compact
            ):
                homograph_detected = True
                matched_brand = brand
                best_distance = 0
                best_similarity = 1.0
                spoof_reason = (
                    f"Unicode homograph matches '{brand}' via confusable skeleton '{sld_noleet_compact}'."
                )
                break

        # 2. Pure ASCII visual/leet/Levenshtein typosquat check against SLD and hyphen-separated tokens
        if not homograph_detected:
            sld_tokens = [t for t in re.split(r"[-_]", decoded_sld.lower()) if t]
            candidates = [decoded_sld.lower(), skeleton_sld, sld_compact] + [
                to_confusable_skeleton(t, leet=True) for t in sld_tokens
            ]
            # Evaluate closest brand
            for brand in TARGET_BRANDS:
                if len(brand) < 3:
                    continue
                for cand in candidates:
                    if not cand or cand == brand and sld_compact != brand:
                        # Check if token inside compound domain impersonates brand (e.g. paypal-secure-login)
                        if cand == brand and decoded_sld.lower() != brand:
                            matched_brand = brand
                            best_distance = 0
                            best_similarity = 0.96
                            spoof_reason = (
                                f"Brand token '{brand}' embedded inside non-official domain '{decoded_reg}'."
                            )
                            break
                        continue
                    dist = levenshtein_distance(cand, brand)
                    max_len = max(len(cand), len(brand))
                    sim = 1.0 - (dist / max_len) if max_len else 0.0
                    # Strict thresholds prevent false positives on short unrelated words
                    max_allowed_dist = 1 if len(brand) <= 5 else 2
                    if cand == brand and decoded_sld.lower() != brand:
                        # Visual leet match like paypa1, g00gle, arnazon
                        matched_brand = brand
                        best_distance = 0
                        best_similarity = 0.98
                        spoof_reason = (
                            f"Visual character substitution (leet/ligature) impersonates '{brand}'."
                        )
                        break
                    if 0 < dist <= max_allowed_dist and sim >= 0.72:
                        if sim > best_similarity:
                            best_similarity = round(sim, 3)
                            best_distance = dist
                            matched_brand = brand
                            spoof_reason = (
                                f"Levenshtein distance {dist} ({round(sim * 100)}% similarity) "
                                f"between '{cand}' and '{brand}'."
                            )
                if homograph_detected or (matched_brand and best_distance == 0):
                    break

        # 3. Also catch non-ASCII punycode domains with confusable characters even if not in 35-brand list
        if non_ascii_host and confusable_chars and not homograph_detected and mixed_scripts:
            homograph_detected = True
            spoof_reason = (
                f"Mixed-script Unicode domain ({', '.join(sorted(scripts))}) contains confusable characters."
            )

        # 4. Brand appearing in subdomain or URL path while registered domain is unrelated
        sub_skel = to_confusable_skeleton(decoded_sub, leet=True)
        path_lower = unquote(path_and_query).lower()
        for brand in TARGET_BRANDS:
            if len(brand) < 4 and brand != "sbi":
                continue
            brand_regex = rf"(?<![a-z0-9]){re.escape(brand)}(?![a-z0-9])"
            if re.search(brand_regex, sub_skel) or re.search(brand_regex, path_lower):
                brand_in_wrong_place = brand
                if not matched_brand:
                    matched_brand = brand
                break

    return {
        "decoded_hostname": decoded_host,
        "has_punycode": has_punycode,
        "non_ascii_host": non_ascii_host,
        "scripts": sorted(scripts),
        "mixed_scripts": mixed_scripts,
        "confusable_chars": confusable_chars[:12],
        "skeleton_host": skeleton_host,
        "skeleton_sld": skeleton_sld,
        "official_brand": official_brand,
        "homograph_detected": homograph_detected,
        "matched_brand": matched_brand,
        "levenshtein_distance": best_distance,
        "brand_similarity": round(best_similarity, 3),
        "brand_in_wrong_place": brand_in_wrong_place,
        "spoof_reason": spoof_reason,
    }


# ---------------------------------------------------------------------------
# Feature Extraction & URL Analysis
# ---------------------------------------------------------------------------


def extract_url_features(raw_url: str) -> dict[str, Any]:
    """Extract 24+ real lexical, structural, entropy, and homograph features from a URL."""
    normalized_url, had_explicit_scheme = _normalize_url_input(raw_url)
    parsed = urlparse(normalized_url)
    scheme = (parsed.scheme or "http").lower()
    netloc = parsed.netloc
    hostname = (parsed.hostname or "").lower()
    try:
        port = parsed.port
    except ValueError:
        port = -1
    path = parsed.path or ""
    query = parsed.query or ""
    fragment = parsed.fragment or ""
    full_path_query = f"{path}?{query}" if query else path

    decoded_host, has_punycode = _decode_idna_safe(hostname)
    subdomain, sld, tld, registered = split_domain(decoded_host)

    # Core structural & lexical counts
    url_len = len(raw_url.strip())
    host_len = len(decoded_host)
    path_len = len(path)
    query_len = len(query)
    subdomain_labels = [lbl for lbl in subdomain.split(".") if lbl] if subdomain else []
    subdomain_depth = len(subdomain_labels)
    dot_count = decoded_host.count(".")
    hyphen_count_host = decoded_host.count("-")
    hyphen_count_url = raw_url.count("-")
    digits_host = sum(ch.isdigit() for ch in decoded_host)
    digit_ratio_host = round(digits_host / max(host_len, 1), 3)
    ip_type = _detect_ip_address(hostname)
    has_ip_host = ip_type is not None
    has_at_symbol = "@" in netloc or "@" in raw_url.split("?")[0]
    after_scheme = normalized_url.split("://", 1)[1] if "://" in normalized_url else normalized_url
    has_double_slash_redirect = "//" in after_scheme
    is_shortener = registered in URL_SHORTENERS or decoded_host in URL_SHORTENERS
    has_risky_tld = tld in RISKY_TLDS
    has_non_standard_port = port is not None and port not in (80, 443)
    is_http_only = scheme != "https" and had_explicit_scheme or (not had_explicit_scheme and scheme == "http")
    query_params = parse_qs(query, keep_blank_values=True)
    query_param_count = len(query_params)
    percent_matches = re.findall(r"%[0-9a-fA-F]{2}", raw_url)
    percent_encoding_ratio = round((len(percent_matches) * 3) / max(len(raw_url), 1), 3)
    special_char_count = sum(1 for ch in raw_url if ch in "@?=&%#;~")

    # Suspicious keyword hits (excluding exact official brand domain's benign base paths)
    lower_inspect = unquote(f"{subdomain}.{sld}.{path}?{query}").lower()
    found_keywords = sorted({kw for kw in SUSPICIOUS_URL_KEYWORDS if kw in lower_inspect})
    # For official domains like accounts.google.com/signin, do not penalize heavily
    suspicious_keyword_count = len(found_keywords)

    # Shannon Entropy metrics
    domain_entropy = shannon_entropy(sld.replace("-", ""))
    path_entropy = shannon_entropy(unquote(path).strip("/"))
    query_entropy = shannon_entropy(unquote(query))
    token_candidates = [
        t for t in re.split(r"[/\-_?.&=]+", unquote(f"{sld}/{path}/{query}")) if len(t) >= 8
    ]
    max_token_entropy = round(max((shannon_entropy(t) for t in token_candidates), default=0.0), 4)

    # Homograph / brand-spoof detection
    homograph = detect_homograph_and_brand_spoof(hostname, subdomain, sld, full_path_query)

    # Normalized risk signal vector (0.0 to 1.0 per feature) for the logistic model
    official = homograph["official_brand"] is not None
    signals: dict[str, float] = {
        "homograph_attack": 1.0 if homograph["homograph_detected"] else 0.0,
        "uses_punycode": 1.0 if homograph["has_punycode"] else 0.0,
        "mixed_scripts": 1.0 if homograph["mixed_scripts"] else 0.0,
        "typosquat_similarity": (
            round(homograph["brand_similarity"], 3)
            if (homograph["matched_brand"] and not official and not homograph["homograph_detected"] and homograph["levenshtein_distance"] is not None)
            else 0.0
        ),
        "brand_in_subdomain_or_path": 1.0 if (homograph["brand_in_wrong_place"] and not official) else 0.0,
        "has_ip_host": 1.0 if has_ip_host else 0.0,
        "has_at_symbol": 1.0 if has_at_symbol else 0.0,
        "has_double_slash_redirect": 1.0 if has_double_slash_redirect else 0.0,
        "has_risky_tld": 1.0 if has_risky_tld else 0.0,
        "is_shortener": 1.0 if is_shortener else 0.0,
        "has_non_standard_port": 1.0 if has_non_standard_port else 0.0,
        "is_http_only": 1.0 if (is_http_only and not official) else 0.0,
        "subdomain_depth_risk": min(max(subdomain_depth - 1, 0) / 3.0, 1.0) if not official else 0.0,
        "hyphen_abuse": min(max(hyphen_count_host - 1, 0) / 3.0, 1.0),
        "url_length_risk": min(max(url_len - 55, 0) / 85.0, 1.0) if not official else 0.0,
        "percent_encoding_risk": min(percent_encoding_ratio / 0.18, 1.0),
        "digit_ratio_risk": min(max(digit_ratio_host - 0.15, 0.0) / 0.35, 1.0) if not has_ip_host else 0.5,
        "query_param_risk": min(max(query_param_count - 2, 0) / 5.0, 1.0) if not official else 0.0,
        "suspicious_keywords_risk": (
            min(suspicious_keyword_count / 3.0, 1.0)
            if not official
            else min(suspicious_keyword_count / 6.0, 0.25)
        ),
        "domain_entropy_risk": (
            min(max(domain_entropy - 3.35, 0.0) / 1.0, 1.0)
            if (len(sld) >= 9 and not official)
            else 0.0
        ),
        "path_query_entropy_risk": (
            min(max(max(path_entropy, query_entropy) - 3.9, 0.0) / 1.1, 1.0)
            if (path_len + query_len >= 18 and not official)
            else 0.0
        ),
        "known_brand_domain": 1.0 if official else 0.0,
        "https_clean_tld": 1.0 if (scheme == "https" and not has_risky_tld and not is_shortener) else 0.0,
    }

    features: dict[str, Any] = {
        "url_length": url_len,
        "hostname_length": host_len,
        "path_length": path_len,
        "query_length": query_len,
        "scheme": scheme,
        "hostname": hostname,
        "decoded_hostname": decoded_host,
        "registered_domain": registered,
        "subdomain": subdomain,
        "tld": tld,
        "subdomain_depth": subdomain_depth,
        "dot_count": dot_count,
        "hyphen_count_host": hyphen_count_host,
        "hyphen_count_url": hyphen_count_url,
        "digit_ratio_host": digit_ratio_host,
        "has_ip_host": has_ip_host,
        "ip_type": ip_type,
        "has_at_symbol": has_at_symbol,
        "has_double_slash_redirect": has_double_slash_redirect,
        "is_shortener": is_shortener,
        "has_risky_tld": has_risky_tld,
        "port": port,
        "has_non_standard_port": has_non_standard_port,
        "uses_punycode": has_punycode,
        "is_http_only": is_http_only,
        "query_param_count": query_param_count,
        "percent_encoding_ratio": percent_encoding_ratio,
        "special_char_count": special_char_count,
        "suspicious_keywords": found_keywords,
        "suspicious_keyword_count": suspicious_keyword_count,
        "domain_entropy": domain_entropy,
        "path_entropy": path_entropy,
        "query_entropy": query_entropy,
        "max_token_entropy": max_token_entropy,
        "fragment_present": bool(fragment),
        "homograph_detected": homograph["homograph_detected"],
        "mixed_scripts": homograph["mixed_scripts"],
        "matched_brand": homograph["matched_brand"],
        "brand_similarity": homograph["brand_similarity"],
        "levenshtein_distance": homograph["levenshtein_distance"],
        "brand_in_subdomain_or_path": bool(homograph["brand_in_wrong_place"] and not official),
        "official_brand": homograph["official_brand"],
    }

    return {
        "features": features,
        "signals": signals,
        "homograph": homograph,
    }


def verdict_from_score(score: int) -> str:
    """Map 0-100 risk score to categorical verdict."""
    if score >= 75:
        return "Critical"
    if score >= 50:
        return "Phishing"
    if score >= 25:
        return "Suspicious"
    return "Safe"


def _build_url_attributions(
    signals: dict[str, float],
    features: dict[str, Any],
    homograph: dict[str, Any],
) -> list[dict[str, Any]]:
    """Build exact per-feature XAI attribution explanations sorted by magnitude."""
    items: list[dict[str, Any]] = []
    total_abs = 0.0

    explanation_map: dict[str, str] = {
        "homograph_attack": homograph["spoof_reason"] or "Non-ASCII confusable lookalikes detected.",
        "uses_punycode": f"Internationalized domain uses punycode ({features['hostname']} → {features['decoded_hostname']}).",
        "mixed_scripts": f"Mixed Unicode scripts found in host: {', '.join(homograph['scripts'])}.",
        "typosquat_similarity": homograph["spoof_reason"] or f"Domain resembles '{homograph['matched_brand']}'.",
        "brand_in_subdomain_or_path": f"Tracked brand '{homograph['brand_in_wrong_place']}' appears in subdomain/path of unrelated domain '{features['registered_domain']}'.",
        "has_ip_host": f"Hostname uses raw/obfuscated IP address ({features['ip_type']}) instead of a trusted domain.",
        "has_at_symbol": "Contains '@' symbol, which can mask the true destination host in URLs.",
        "has_double_slash_redirect": "Embedded '//' found after scheme, commonly used in open-redirect lures.",
        "has_risky_tld": f"TLD '.{features['tld']}' is statistically overrepresented in phishing campaigns.",
        "is_shortener": f"URL shortener '{features['registered_domain']}' conceals the final destination.",
        "has_non_standard_port": f"Uses unusual port {features['port']} instead of standard HTTP/HTTPS (80/443).",
        "is_http_only": "Unencrypted HTTP transport exposes submitted credentials in transit.",
        "subdomain_depth_risk": f"Contains {features['subdomain_depth']} subdomain levels to impersonate trusted hierarchy.",
        "hyphen_abuse": f"Hostname includes {features['hyphen_count_host']} hyphens, typical of spoofed domains.",
        "url_length_risk": f"URL length is {features['url_length']} characters (elevated obfuscation risk).",
        "percent_encoding_risk": f"Percent-encoding accounts for {round(features['percent_encoding_ratio'] * 100, 1)}% of URL length.",
        "digit_ratio_risk": f"Hostname contains {round(features['digit_ratio_host'] * 100, 1)}% digits.",
        "query_param_risk": f"Contains {features['query_param_count']} query parameters (possible tracking/redirect tokens).",
        "suspicious_keywords_risk": f"Phishing lure keywords found: {', '.join(features['suspicious_keywords'][:6])}.",
        "domain_entropy_risk": f"Second-level domain Shannon entropy is {features['domain_entropy']} bits/char (DGA-like randomness).",
        "path_query_entropy_risk": f"Path/query entropy reaches {max(features['path_entropy'], features['query_entropy'])} bits/char.",
        "known_brand_domain": f"Matches verified official ASCII domain for '{features['official_brand']}'.",
        "https_clean_tld": "Uses HTTPS encryption with a standard, non-high-risk TLD.",
    }

    for key, signal in signals.items():
        if signal == 0.0:
            continue
        weight, label, category = URL_WEIGHTS[key]
        contrib = round(weight * signal, 3)
        total_abs += abs(contrib)
        items.append({
            "feature": key,
            "label": label,
            "category": category,
            "signal": round(signal, 3),
            "weight": weight,
            "contribution": contrib,
            "direction": "risk" if contrib > 0 else "safe",
            "explanation": explanation_map.get(key, label),
        })

    for item in items:
        item["impact_pct"] = round((abs(item["contribution"]) / total_abs) * 100, 1) if total_abs else 0.0

    items.sort(key=lambda x: abs(x["contribution"]), reverse=True)
    return items


def _map_url_mitre(features: dict[str, Any], verdict: str) -> list[dict[str, str]]:
    tags: list[str] = []
    if verdict in ("Suspicious", "Phishing", "Critical"):
        tags.append("T1566.002")
        tags.append("T1204.001")
    if (
        features["homograph_detected"]
        or features["uses_punycode"]
        or features["brand_in_subdomain_or_path"]
        or (features["matched_brand"] and not features["official_brand"])
    ):
        tags.append("T1036.005")
    if (
        features["is_shortener"]
        or features["percent_encoding_ratio"] >= 0.08
        or features["domain_entropy"] >= 3.6
        or features["has_at_symbol"]
    ):
        tags.append("T1027")
    if features["has_risky_tld"] or features["has_ip_host"]:
        tags.append("T1583.001")
    if features["suspicious_keyword_count"] >= 2 and not features["official_brand"]:
        tags.append("T1598.003")
    seen: list[dict[str, str]] = []
    for tid in tags:
        if tid in MITRE_CATALOG:
            seen.append(MITRE_CATALOG[tid])
    return seen


def _build_url_remediations(features: dict[str, Any], verdict: str) -> list[str]:
    steps: list[str] = []
    if verdict == "Safe":
        steps.append("No phishing indicators exceeded risk thresholds. Still verify SSL certificate ownership before entering sensitive credentials.")
        return steps
    if features["homograph_detected"] or features["uses_punycode"]:
        steps.append("Block this IDN/punycode domain at the DNS firewall and alert users to lookalike Unicode characters.")
    if features["matched_brand"] and not features["official_brand"]:
        steps.append(f"Do not sign in. Navigate manually to the official '{features['matched_brand']}' domain via a bookmark.")
    if features["is_shortener"]:
        steps.append("Expand the shortened URL in an isolated sandbox before allowing clicks inside corporate mail.")
    if features["has_ip_host"]:
        steps.append("Block direct IP-hosted login portals at the web proxy / Secure Web Gateway.")
    if features["is_http_only"]:
        steps.append("Reject credential submissions over unencrypted HTTP and enforce HSTS policies.")
    if features["has_risky_tld"]:
        steps.append(f"Add heightened inspection or gateway quarantine rules for newly registered '.{features['tld']}' domains.")
    if features["domain_entropy"] >= 3.6:
        steps.append("Check DNS logs for beaconing or DGA-generated sibling domains originating from the same host.")
    steps.append("Report the indicator to your SOC / CERT-In / browser Safe Browsing feed and quarantine related messages.")
    return steps[:6]


def analyze_url(raw_url: str, rule_override: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run full explainable phishing detection on a URL."""
    cleaned = (raw_url or "").strip()
    if not cleaned:
        raise ValueError("URL cannot be empty.")

    extracted = extract_url_features(cleaned)
    features = extracted["features"]
    signals = extracted["signals"]
    homograph = extracted["homograph"]

    # Logistic scoring
    logit = URL_BIAS
    for key, val in signals.items():
        if val != 0.0:
            logit += URL_WEIGHTS[key][0] * val
    prob = sigmoid(logit)
    risk_score = int(round(max(0.0, min(1.0, prob)) * 100))

    # Confidence increases with distance from decision boundary (50%)
    confidence = round(min(0.99, max(0.55, 0.50 + abs(prob - 0.50))), 3)

    # Apply explicit allowlist/blocklist rule override if matched
    applied_rule = None
    if rule_override:
        applied_rule = rule_override
        if rule_override["rule_type"] == "allow":
            risk_score = min(risk_score, 8)
            confidence = 0.98
        elif rule_override["rule_type"] == "block":
            risk_score = max(risk_score, 95)
            confidence = 0.99

    verdict = verdict_from_score(risk_score)
    attributions = _build_url_attributions(signals, features, homograph)
    mitre_tags = _map_url_mitre(features, verdict)
    remediations = _build_url_remediations(features, verdict)

    return {
        "scan_type": "url",
        "target": cleaned,
        "risk_score": risk_score,
        "raw_logit": round(logit, 3),
        "probability": round(prob, 4),
        "verdict": verdict,
        "predicted_malicious": risk_score >= 50,
        "confidence": confidence,
        "features": features,
        "homograph": homograph,
        "attributions": attributions,
        "mitre_tags": mitre_tags,
        "remediations": remediations,
        "rule_override": applied_rule,
    }


# ---------------------------------------------------------------------------
# Email & SMS Smishing Content Analyzer
# ---------------------------------------------------------------------------

EMAIL_URL_REGEX = re.compile(
    r"(?:https?://[^\s<>\"'\)\]]+|www\.[^\s<>\"'\)\]]+)",
    re.IGNORECASE,
)

EMAIL_ADDR_REGEX = re.compile(r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})")


def _extract_email_domain(addr: str) -> str:
    match = EMAIL_ADDR_REGEX.search(addr or "")
    if not match:
        return ""
    return match.group(1).split("@", 1)[1].lower().strip(".")


def _extract_display_name(sender_raw: str) -> str:
    if "<" in sender_raw:
        return sender_raw.split("<", 1)[0].strip().strip('"').strip("'")
    return ""


def analyze_email(
    sender: str,
    subject: str,
    body: str,
    reply_to: str = "",
    channel: str = "email",
    rule_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Analyze Email or SMS/Smishing content, headers, social-engineering cues, and embedded URLs."""
    sender = (sender or "").strip()
    subject = (subject or "").strip()
    body = (body or "").strip()
    reply_to = (reply_to or "").strip()
    channel = "sms" if str(channel).lower() == "sms" else "email"

    if not body and not subject:
        raise ValueError("Provide email/SMS subject or body content to analyze.")

    combined_text = f"{subject}\n{body}".lower()
    sender_domain = _extract_email_domain(sender)
    reply_domain = _extract_email_domain(reply_to)
    display_name = _extract_display_name(sender)

    _, _, sender_tld, sender_reg = split_domain(sender_domain) if sender_domain else ("", "", "", "")
    _, _, _, reply_reg = split_domain(reply_domain) if reply_domain else ("", "", "", "")

    # 1. Header / Sender Spoof checks
    reply_to_mismatch = bool(sender_reg and reply_reg and sender_reg != reply_reg)
    sender_risky_tld = bool(sender_tld and sender_tld in RISKY_TLDS)

    claimed_brands: list[str] = []
    display_lower = display_name.lower()
    header_text = f"{display_lower} {subject.lower()}"
    for brand in TARGET_BRANDS:
        if len(brand) < 3:
            continue
        if re.search(rf"(?<![a-z0-9]){re.escape(brand)}(?![a-z0-9])", header_text):
            claimed_brands.append(brand)

    display_brand_spoof = False
    spoofed_brand_name = None
    sender_official_brand = _is_official_brand_domain(sender_reg, sender_domain) if sender_domain else None
    if claimed_brands and sender_domain:
        for brand in claimed_brands:
            official_domains = TARGET_BRANDS.get(brand, [])
            if sender_reg not in official_domains and sender_domain not in official_domains:
                display_brand_spoof = True
                spoofed_brand_name = brand
                break

    # Homograph check on sender domain
    sender_homograph = None
    if sender_domain:
        sub_s, sld_s, _, _ = split_domain(sender_domain)
        sender_homograph = detect_homograph_and_brand_spoof(sender_domain, sub_s, sld_s, "")

    # 2. Urgency / Fear / Threat keyword scoring
    urgency_hits: list[str] = []
    urgency_score = 0.0
    for phrase, weight in URGENCY_PATTERNS:
        if phrase in combined_text:
            urgency_hits.append(phrase)
            urgency_score += weight

    # 3. Credential / OTP / KYC / Payment harvesting phrases
    cred_hits: list[str] = []
    cred_score = 0.0
    for phrase, weight in CREDENTIAL_PATTERNS:
        if phrase in combined_text:
            cred_hits.append(phrase)
            cred_score += weight

    # 4. Risky attachment mentions
    attachment_hits = sorted({
        ext for ext in RISKY_ATTACHMENTS
        if re.search(rf"[a-zA-Z0-9_-]+{re.escape(ext)}\b", combined_text)
    })

    # 5. Embedded URL extraction & recursive URL Engine scan
    raw_urls = []
    seen_urls: set[str] = set()
    for match in EMAIL_URL_REGEX.findall(f"{subject}\n{body}"):
        clean_u = match.rstrip(".,;:!?)")
        if clean_u not in seen_urls:
            seen_urls.add(clean_u)
            raw_urls.append(clean_u)
    embedded_results = [analyze_url(u) for u in raw_urls[:8]]
    max_url_score = max((r["risk_score"] for r in embedded_results), default=0)
    malicious_url_count = sum(1 for r in embedded_results if r["risk_score"] >= 50)

    # 6. Build logistic score & attributions for email/SMS
    logit = -2.20
    attributions: list[dict[str, Any]] = []

    def add_attr(key: str, label: str, category: str, weight: float, signal: float, explanation: str) -> None:
        nonlocal logit
        if signal <= 0:
            return
        contrib = round(weight * signal, 3)
        logit += contrib
        attributions.append({
            "feature": key,
            "label": label,
            "category": category,
            "signal": round(signal, 3),
            "weight": weight,
            "contribution": contrib,
            "direction": "risk" if contrib > 0 else "safe",
            "explanation": explanation,
        })

    if display_brand_spoof:
        add_attr(
            "display_brand_spoof",
            "Sender Display/Domain Brand Mismatch",
            "Header Spoofing",
            2.90,
            1.0,
            f"Claims brand '{spoofed_brand_name}' but originates from unauthorized domain '{sender_reg}'.",
        )
    if reply_to_mismatch:
        add_attr(
            "reply_to_mismatch",
            "Reply-To Domain Mismatch",
            "Header Spoofing",
            2.15,
            1.0,
            f"Sender domain '{sender_reg}' differs from Reply-To domain '{reply_reg}'.",
        )
    if sender_homograph and (sender_homograph["homograph_detected"] or sender_homograph["has_punycode"]):
        add_attr(
            "sender_homograph",
            "Sender Domain Homograph / Punycode",
            "Brand Spoofing",
            3.30,
            1.0,
            sender_homograph["spoof_reason"] or f"Sender domain '{sender_domain}' uses confusable Unicode.",
        )
    if sender_risky_tld:
        add_attr(
            "sender_risky_tld",
            "Sender Risky TLD",
            "Domain",
            1.45,
            1.0,
            f"Sender domain uses high-abuse TLD '.{sender_tld}'.",
        )
    if urgency_hits:
        u_sig = min(urgency_score / 2.6, 1.0)
        add_attr(
            "urgency_language",
            "Urgency / Fear Pressure Patterns",
            "Social Engineering",
            2.10,
            u_sig,
            f"Detected {len(urgency_hits)} urgency phrase(s): {', '.join(urgency_hits[:5])}.",
        )
    if cred_hits:
        c_sig = min(cred_score / 2.4, 1.0)
        add_attr(
            "credential_harvesting",
            "Credential / OTP / KYC Lure",
            "Social Engineering",
            2.75,
            c_sig,
            f"Detected {len(cred_hits)} harvesting phrase(s): {', '.join(cred_hits[:5])}.",
        )
    if attachment_hits:
        add_attr(
            "risky_attachment",
            "Suspicious Attachment Extension",
            "Payload",
            2.20,
            1.0,
            f"References potentially dangerous attachment type(s): {', '.join(attachment_hits)}.",
        )
    if embedded_results:
        url_sig = min(max_url_score / 85.0, 1.0)
        if max_url_score >= 25:
            add_attr(
                "embedded_url_risk",
                "Highest-Risk Embedded URL",
                "URL Analysis",
                3.40,
                url_sig,
                f"{len(embedded_results)} link(s) inspected; peak URL risk score is {max_url_score}/100 ({malicious_url_count} malicious).",
            )
    if sender_official_brand and not reply_to_mismatch and max_url_score < 35 and not cred_hits:
        contrib = -1.60
        logit += contrib
        attributions.append({
            "feature": "verified_sender_domain",
            "label": "Verified Official Sender Domain",
            "category": "Reputation",
            "signal": 1.0,
            "weight": -1.60,
            "contribution": contrib,
            "direction": "safe",
            "explanation": f"Sender domain '{sender_reg}' matches official '{sender_official_brand}' domain.",
        })

    prob = sigmoid(logit)
    risk_score = int(round(max(0.0, min(1.0, prob)) * 100))

    # Ensure severely malicious embedded links always elevate email risk
    if max_url_score >= 80:
        risk_score = max(risk_score, min(98, max_url_score - 2))

    confidence = round(min(0.99, max(0.55, 0.50 + abs(prob - 0.50))), 3)

    applied_rule = None
    if rule_override:
        applied_rule = rule_override
        if rule_override["rule_type"] == "allow":
            risk_score = min(risk_score, 8)
            confidence = 0.98
        elif rule_override["rule_type"] == "block":
            risk_score = max(risk_score, 95)
            confidence = 0.99

    verdict = verdict_from_score(risk_score)
    total_abs = sum(abs(a["contribution"]) for a in attributions)
    for a in attributions:
        a["impact_pct"] = round((abs(a["contribution"]) / total_abs) * 100, 1) if total_abs else 0.0
    attributions.sort(key=lambda x: abs(x["contribution"]), reverse=True)

    # MITRE tags for email / smishing
    mitre_ids: list[str] = []
    if verdict in ("Suspicious", "Phishing", "Critical"):
        mitre_ids.append("T1566.003" if channel == "sms" else "T1566.002")
    if attachment_hits:
        mitre_ids.append("T1566.001")
    if display_brand_spoof or reply_to_mismatch or (sender_homograph and sender_homograph["homograph_detected"]):
        mitre_ids.append("T1036.005")
    if cred_hits:
        mitre_ids.append("T1598.003")
    if malicious_url_count > 0:
        mitre_ids.append("T1204.001")
    mitre_tags = [MITRE_CATALOG[tid] for tid in dict.fromkeys(mitre_ids) if tid in MITRE_CATALOG]

    remediations: list[str] = []
    if verdict == "Safe":
        remediations.append("Message shows no significant phishing indicators. Continue standard caution with unexpected attachments.")
    else:
        if display_brand_spoof or reply_to_mismatch:
            remediations.append("Verify SPF, DKIM, and DMARC alignment headers; do not reply to this message.")
        if cred_hits:
            remediations.append("Never share OTPs, passwords, UPI PINs, or KYC details through links sent via email or SMS.")
        if embedded_results and malicious_url_count > 0:
            remediations.append("Block all flagged embedded URLs in your proxy/email gateway and notify affected recipients.")
        if attachment_hits:
            remediations.append("Do not open attachments; submit file hashes to malware sandbox analysis.")
        remediations.append("Quarantine the message, reset credentials if already entered, and report to IT Security / SOC.")

    target_summary = sender or (f"SMS: {body[:48]}" if channel == "sms" else subject[:60])

    features = {
        "channel": channel,
        "sender": sender,
        "sender_domain": sender_domain,
        "reply_to": reply_to,
        "reply_domain": reply_domain,
        "reply_to_mismatch": reply_to_mismatch,
        "display_brand_spoof": display_brand_spoof,
        "spoofed_brand": spoofed_brand_name,
        "sender_risky_tld": sender_risky_tld,
        "urgency_hit_count": len(urgency_hits),
        "urgency_hits": urgency_hits,
        "credential_hit_count": len(cred_hits),
        "credential_hits": cred_hits,
        "attachment_hits": attachment_hits,
        "embedded_url_count": len(embedded_results),
        "malicious_url_count": malicious_url_count,
        "max_embedded_url_score": max_url_score,
        "subject_length": len(subject),
        "body_length": len(body),
    }

    return {
        "scan_type": channel,
        "target": target_summary,
        "subject": subject or ("(SMS Message)" if channel == "sms" else "(No Subject)"),
        "risk_score": risk_score,
        "raw_logit": round(logit, 3),
        "probability": round(prob, 4),
        "verdict": verdict,
        "predicted_malicious": risk_score >= 50,
        "confidence": confidence,
        "features": features,
        "embedded_urls": [
            {
                "url": r["target"],
                "risk_score": r["risk_score"],
                "verdict": r["verdict"],
                "matched_brand": r["features"].get("matched_brand"),
                "homograph_detected": r["features"].get("homograph_detected"),
            }
            for r in embedded_results
        ],
        "attributions": attributions,
        "mitre_tags": mitre_tags,
        "remediations": remediations[:6],
        "rule_override": applied_rule,
    }


# ---------------------------------------------------------------------------
# Benchmark Evaluation Metrics (Confusion Matrix, Precision, Recall, F1)
# ---------------------------------------------------------------------------


def evaluate_benchmark(records: list[dict[str, Any]], threshold: int = 50) -> dict[str, Any]:
    """Compute exact classification metrics across labeled benchmark records."""
    tp = tn = fp = fn = 0
    for rec in records:
        actual = 1 if rec.get("label") == "phishing" else 0
        pred = 1 if int(rec.get("risk_score", 0)) >= threshold else 0
        if actual == 1 and pred == 1:
            tp += 1
        elif actual == 0 and pred == 0:
            tn += 1
        elif actual == 0 and pred == 1:
            fp += 1
        else:
            fn += 1

    total = tp + tn + fp + fn
    accuracy = round((tp + tn) / total, 4) if total else 0.0
    precision = round(tp / (tp + fp), 4) if (tp + fp) else 0.0
    recall = round(tp / (tp + fn), 4) if (tp + fn) else 0.0
    f1 = round((2 * precision * recall) / (precision + recall), 4) if (precision + recall) else 0.0
    specificity = round(tn / (tn + fp), 4) if (tn + fp) else 0.0
    fpr = round(fp / (fp + tn), 4) if (fp + tn) else 0.0

    # Threshold sweep curve for interactive ROC/trade-off visualization
    curve: list[dict[str, Any]] = []
    for t in (20, 35, 50, 65, 80):
        ctp = ctn = cfp = cfn = 0
        for rec in records:
            actual = 1 if rec.get("label") == "phishing" else 0
            pred = 1 if int(rec.get("risk_score", 0)) >= t else 0
            if actual == 1 and pred == 1:
                ctp += 1
            elif actual == 0 and pred == 0:
                ctn += 1
            elif actual == 0 and pred == 1:
                cfp += 1
            else:
                cfn += 1
        cp = ctp / (ctp + cfp) if (ctp + cfp) else 0.0
        cr = ctp / (ctp + cfn) if (ctp + cfn) else 0.0
        cf1 = (2 * cp * cr) / (cp + cr) if (cp + cr) else 0.0
        curve.append({
            "threshold": t,
            "precision": round(cp, 4),
            "recall": round(cr, 4),
            "f1": round(cf1, 4),
            "fpr": round(cfp / (cfp + ctn), 4) if (cfp + ctn) else 0.0,
            "accuracy": round((ctp + ctn) / total, 4) if total else 0.0,
        })

    return {
        "threshold": threshold,
        "total": total,
        "confusion_matrix": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "specificity": specificity,
        "fpr": fpr,
        "threshold_curve": curve,
    }
