"""Pure-Python agronomic intelligence engine for AgriSense SmartFarm.

Zero external dependencies — uses only the Python 3 standard library.

Algorithms implemented:
1. Gaussian Naive Bayes (GNB) Crop Classifier with log-sum-exp softmax
   normalization across 16 major crops and 7 soil/climate features.
2. NPK Fertilizer Deficit & Dosage Solver with commercial bag conversion
   (DAP 18-46-0 first to credit nitrogen, then Urea 46% N, then MOP 60% K2O)
   and Indian MRP cost estimation per hectare and per acre.
3. Liebig's Law of the Minimum Yield & Profit Simulator.
4. FAO-56 Hargreaves-Samani ET0 Reference Evapotranspiration & Irrigation
   Scheduler with USDA SCS effective rainfall and stage-based Kc.
5. Rule-Weighted Plant Disease Symptom Triage with organic and chemical
   treatment guidance.
"""

from __future__ import annotations

import math
from typing import Any

FEATURES: tuple[str, ...] = (
    "N",
    "P",
    "K",
    "temperature",
    "humidity",
    "ph",
    "rainfall",
)

FEATURE_META: dict[str, dict[str, Any]] = {
    "N": {"label": "Nitrogen (N)", "unit": "kg/ha", "min": 0, "max": 220, "step": 1},
    "P": {"label": "Phosphorus (P)", "unit": "kg/ha", "min": 0, "max": 150, "step": 1},
    "K": {"label": "Potassium (K)", "unit": "kg/ha", "min": 0, "max": 220, "step": 1},
    "temperature": {"label": "Temperature", "unit": "°C", "min": 5, "max": 45, "step": 0.5},
    "humidity": {"label": "Humidity", "unit": "%", "min": 10, "max": 100, "step": 1},
    "ph": {"label": "Soil pH", "unit": "pH", "min": 3.5, "max": 9.5, "step": 0.1},
    "rainfall": {"label": "Rainfall", "unit": "mm/season", "min": 20, "max": 300, "step": 1},
}

HECTARE_TO_ACRE = 2.47105381
ACRE_MM_TO_LITERS = 4046.8564224  # 1 mm water depth over 1 acre
HA_MM_TO_LITERS = 10000.0         # 1 mm water depth over 1 hectare

# Realistic Indian commercial fertilizer bag specifications & reference prices (INR)
FERTILIZER_SPECS: dict[str, dict[str, Any]] = {
    "DAP": {
        "name": "DAP (Di-Ammonium Phosphate 18-46-0)",
        "n_pct": 0.18,
        "p_pct": 0.46,
        "k_pct": 0.0,
        "bag_kg": 50.0,
        "bag_price_inr": 1350.0,
    },
    "UREA": {
        "name": "Urea (46% N, Neem-Coated)",
        "n_pct": 0.46,
        "p_pct": 0.0,
        "k_pct": 0.0,
        "bag_kg": 45.0,
        "bag_price_inr": 266.50,
    },
    "MOP": {
        "name": "MOP (Muriate of Potash 60% K2O)",
        "n_pct": 0.0,
        "p_pct": 0.0,
        "k_pct": 0.60,
        "bag_kg": 50.0,
        "bag_price_inr": 1700.0,
    },
}

# 16 major crops with agronomic Gaussian distributions (mean, std) per feature,
# plus yield potential, duration, Kc curve, default market price (INR/tonne),
# base non-fertilizer cost (INR/ha), and agronomic guidance.
CROP_PROFILES: list[dict[str, Any]] = [
    {
        "id": "rice",
        "name": "Rice",
        "category": "Cereal",
        "season": "Kharif",
        "emoji": "🌾",
        "stats": {
            "N": (80, 12), "P": (48, 8), "K": (40, 7),
            "temperature": (24.0, 2.8), "humidity": (82, 5), "ph": (6.4, 0.5), "rainfall": (235, 30),
        },
        "potential_yield_t_ha": 6.2,
        "price_inr_per_tonne": 23000,
        "base_cost_inr_ha": 36000,
        "duration_days": 125,
        "kc": {"initial": 1.05, "mid": 1.20, "late": 0.90},
        "irrigation_method": "Alternate Wetting & Drying (AWD) / Basin",
        "soil_preference": "Clay loam, alluvial delta with good water retention",
    },
    {
        "id": "wheat",
        "name": "Wheat",
        "category": "Cereal",
        "season": "Rabi",
        "emoji": "🌿",
        "stats": {
            "N": (95, 14), "P": (52, 8), "K": (45, 7),
            "temperature": (16.5, 2.5), "humidity": (52, 7), "ph": (6.8, 0.45), "rainfall": (75, 16),
        },
        "potential_yield_t_ha": 4.9,
        "price_inr_per_tonne": 24250,
        "base_cost_inr_ha": 29000,
        "duration_days": 120,
        "kc": {"initial": 0.40, "mid": 1.15, "late": 0.40},
        "irrigation_method": "Sprinkler / Border Strip (CRI + 4 stages)",
        "soil_preference": "Well-drained Indo-Gangetic loam or silt loam",
    },
    {
        "id": "maize",
        "name": "Maize",
        "category": "Cereal",
        "season": "Kharif / Rabi",
        "emoji": "🌽",
        "stats": {
            "N": (78, 12), "P": (46, 8), "K": (22, 5),
            "temperature": (23.0, 2.8), "humidity": (65, 7), "ph": (6.3, 0.45), "rainfall": (85, 18),
        },
        "potential_yield_t_ha": 5.8,
        "price_inr_per_tonne": 22250,
        "base_cost_inr_ha": 27500,
        "duration_days": 105,
        "kc": {"initial": 0.35, "mid": 1.20, "late": 0.60},
        "irrigation_method": "Drip / Furrow at knee-high & tasseling",
        "soil_preference": "Deep fertile sandy loam to silty loam",
    },
    {
        "id": "cotton",
        "name": "Cotton",
        "category": "Fiber",
        "season": "Kharif",
        "emoji": "☁️",
        "stats": {
            "N": (118, 15), "P": (46, 8), "K": (20, 5),
            "temperature": (26.5, 2.5), "humidity": (76, 6), "ph": (7.1, 0.5), "rainfall": (80, 16),
        },
        "potential_yield_t_ha": 2.6,
        "price_inr_per_tonne": 71210,
        "base_cost_inr_ha": 44000,
        "duration_days": 165,
        "kc": {"initial": 0.35, "mid": 1.18, "late": 0.65},
        "irrigation_method": "Drip Fertigation / Alternate Furrow",
        "soil_preference": "Deep black cotton soil (Vertisol) with lime nodules",
    },
    {
        "id": "sugarcane",
        "name": "Sugarcane",
        "category": "Cash Crop",
        "season": "Annual",
        "emoji": "🎋",
        "stats": {
            "N": (150, 18), "P": (65, 10), "K": (95, 14),
            "temperature": (28.5, 2.8), "humidity": (74, 7), "ph": (6.7, 0.5), "rainfall": (155, 25),
        },
        "potential_yield_t_ha": 88.0,
        "price_inr_per_tonne": 3400,
        "base_cost_inr_ha": 95000,
        "duration_days": 330,
        "kc": {"initial": 0.40, "mid": 1.25, "late": 0.75},
        "irrigation_method": "Sub-surface Drip / Paired-Row Furrow",
        "soil_preference": "Deep well-drained loamy soil rich in organic matter",
    },
    {
        "id": "chickpea",
        "name": "Chickpea",
        "category": "Pulse",
        "season": "Rabi",
        "emoji": "🫘",
        "stats": {
            "N": (38, 9), "P": (68, 10), "K": (80, 10),
            "temperature": (18.8, 2.5), "humidity": (20, 6), "ph": (7.3, 0.5), "rainfall": (72, 16),
        },
        "potential_yield_t_ha": 1.9,
        "price_inr_per_tonne": 54400,
        "base_cost_inr_ha": 22000,
        "duration_days": 100,
        "kc": {"initial": 0.40, "mid": 1.00, "late": 0.35},
        "irrigation_method": "Light Sprinkler at branching & pod-fill",
        "soil_preference": "Sandy loam to deep black soil with neutral-alkaline pH",
    },
    {
        "id": "groundnut",
        "name": "Groundnut",
        "category": "Oilseed",
        "season": "Kharif / Summer",
        "emoji": "🥜",
        "stats": {
            "N": (25, 7), "P": (55, 9), "K": (35, 7),
            "temperature": (27.5, 2.5), "humidity": (58, 7), "ph": (6.2, 0.45), "rainfall": (62, 14),
        },
        "potential_yield_t_ha": 2.4,
        "price_inr_per_tonne": 67830,
        "base_cost_inr_ha": 33000,
        "duration_days": 115,
        "kc": {"initial": 0.40, "mid": 1.15, "late": 0.60},
        "irrigation_method": "Sprinkler / Drip during pegging & pod formation",
        "soil_preference": "Loose, friable sandy loam (easy peg penetration)",
    },
    {
        "id": "banana",
        "name": "Banana",
        "category": "Fruit",
        "season": "Annual",
        "emoji": "🍌",
        "stats": {
            "N": (102, 14), "P": (82, 10), "K": (52, 8),
            "temperature": (27.4, 2.2), "humidity": (81, 5), "ph": (6.5, 0.45), "rainfall": (108, 18),
        },
        "potential_yield_t_ha": 38.0,
        "price_inr_per_tonne": 16000,
        "base_cost_inr_ha": 115000,
        "duration_days": 320,
        "kc": {"initial": 0.50, "mid": 1.15, "late": 1.00},
        "irrigation_method": "Inline Drip Fertigation (daily pulse)",
        "soil_preference": "Rich, well-drained alluvial or red loamy soil",
    },
    {
        "id": "mango",
        "name": "Mango",
        "category": "Fruit",
        "season": "Perennial",
        "emoji": "🥭",
        "stats": {
            "N": (22, 7), "P": (27, 7), "K": (30, 6),
            "temperature": (31.2, 2.6), "humidity": (50, 7), "ph": (5.8, 0.55), "rainfall": (96, 18),
        },
        "potential_yield_t_ha": 11.5,
        "price_inr_per_tonne": 38000,
        "base_cost_inr_ha": 58000,
        "duration_days": 240,
        "kc": {"initial": 0.60, "mid": 0.90, "late": 0.70},
        "irrigation_method": "Ring Basin / Micro-sprinkler during fruit set",
        "soil_preference": "Deep well-drained laterite or alluvial loam",
    },
    {
        "id": "coffee",
        "name": "Coffee",
        "category": "Plantation",
        "season": "Perennial",
        "emoji": "☕",
        "stats": {
            "N": (101, 14), "P": (28, 7), "K": (30, 6),
            "temperature": (25.2, 2.2), "humidity": (59, 7), "ph": (6.6, 0.45), "rainfall": (160, 24),
        },
        "potential_yield_t_ha": 1.35,
        "price_inr_per_tonne": 210000,
        "base_cost_inr_ha": 72000,
        "duration_days": 270,
        "kc": {"initial": 0.90, "mid": 0.95, "late": 0.95},
        "irrigation_method": "Overhead Blossom Sprinkler + Shade Mulch",
        "soil_preference": "Deep humus-rich acidic-neutral forest laterite",
    },
    {
        "id": "tomato",
        "name": "Tomato",
        "category": "Vegetable",
        "season": "Rabi / Summer",
        "emoji": "🍅",
        "stats": {
            "N": (95, 13), "P": (62, 9), "K": (78, 10),
            "temperature": (23.5, 2.4), "humidity": (66, 7), "ph": (6.3, 0.4), "rainfall": (68, 15),
        },
        "potential_yield_t_ha": 32.0,
        "price_inr_per_tonne": 14000,
        "base_cost_inr_ha": 82000,
        "duration_days": 110,
        "kc": {"initial": 0.60, "mid": 1.15, "late": 0.80},
        "irrigation_method": "Drip with Silver-Black Plastic Mulch",
        "soil_preference": "Well-drained fertile sandy loam, high humus",
    },
    {
        "id": "potato",
        "name": "Potato",
        "category": "Vegetable",
        "season": "Rabi",
        "emoji": "🥔",
        "stats": {
            "N": (112, 14), "P": (72, 10), "K": (122, 14),
            "temperature": (17.2, 2.2), "humidity": (72, 7), "ph": (5.6, 0.45), "rainfall": (62, 14),
        },
        "potential_yield_t_ha": 26.0,
        "price_inr_per_tonne": 13500,
        "base_cost_inr_ha": 78000,
        "duration_days": 95,
        "kc": {"initial": 0.50, "mid": 1.15, "late": 0.75},
        "irrigation_method": "Ridge-Furrow / Sprinkler (avoid waterlogging)",
        "soil_preference": "Cool loose slightly acidic sandy loam",
    },
    {
        "id": "onion",
        "name": "Onion",
        "category": "Vegetable",
        "season": "Rabi / Late Kharif",
        "emoji": "🧅",
        "stats": {
            "N": (85, 12), "P": (50, 8), "K": (65, 9),
            "temperature": (22.0, 2.5), "humidity": (44, 7), "ph": (6.6, 0.45), "rainfall": (48, 12),
        },
        "potential_yield_t_ha": 24.0,
        "price_inr_per_tonne": 15500,
        "base_cost_inr_ha": 64000,
        "duration_days": 115,
        "kc": {"initial": 0.70, "mid": 1.05, "late": 0.85},
        "irrigation_method": "Micro-sprinkler / Drip (stop 15 days pre-harvest)",
        "soil_preference": "Friable red or alluvial loam with low salinity",
    },
    {
        "id": "soybean",
        "name": "Soybean",
        "category": "Oilseed",
        "season": "Kharif",
        "emoji": "🌱",
        "stats": {
            "N": (30, 8), "P": (62, 9), "K": (42, 7),
            "temperature": (25.5, 2.4), "humidity": (70, 6), "ph": (6.4, 0.45), "rainfall": (102, 18),
        },
        "potential_yield_t_ha": 2.3,
        "price_inr_per_tonne": 48920,
        "base_cost_inr_ha": 26000,
        "duration_days": 100,
        "kc": {"initial": 0.40, "mid": 1.15, "late": 0.50},
        "irrigation_method": "Rainfed + Broad-Bed Furrow (protective irrigation)",
        "soil_preference": "Well-drained medium black or clay loam soil",
    },
    {
        "id": "coconut",
        "name": "Coconut",
        "category": "Plantation",
        "season": "Perennial",
        "emoji": "🥥",
        "stats": {
            "N": (24, 7), "P": (18, 6), "K": (32, 7),
            "temperature": (27.6, 2.2), "humidity": (92, 4), "ph": (6.0, 0.55), "rainfall": (180, 28),
        },
        "potential_yield_t_ha": 12.0,  # nut-equivalent tonnes/ha (~12,000 nuts)
        "price_inr_per_tonne": 25000,
        "base_cost_inr_ha": 52000,
        "duration_days": 365,
        "kc": {"initial": 0.90, "mid": 1.00, "late": 0.95},
        "irrigation_method": "Basin Drip (4 emitters/palm) + Husk Mulch",
        "soil_preference": "Coastal sandy loam, red loam, or alluvial soil",
    },
    {
        "id": "millet",
        "name": "Millet",
        "category": "Cereal",
        "season": "Kharif",
        "emoji": "🌾",
        "stats": {
            "N": (42, 10), "P": (24, 7), "K": (20, 6),
            "temperature": (30.5, 2.8), "humidity": (34, 7), "ph": (6.9, 0.55), "rainfall": (38, 12),
        },
        "potential_yield_t_ha": 2.1,
        "price_inr_per_tonne": 26250,
        "base_cost_inr_ha": 17500,
        "duration_days": 85,
        "kc": {"initial": 0.30, "mid": 1.00, "late": 0.35},
        "irrigation_method": "Rainfed / Life-saving Drip at grain filling",
        "soil_preference": "Shallow red, rocky, or arid sandy soils",
    },
]

CROPS_BY_ID: dict[str, dict[str, Any]] = {c["id"]: c for c in CROP_PROFILES}
CROPS_BY_NAME: dict[str, dict[str, Any]] = {c["name"].lower(): c for c in CROP_PROFILES}

SOIL_PRESETS: list[dict[str, Any]] = [
    {
        "id": "alluvial_delta",
        "name": "Alluvial Delta",
        "region": "Cauvery / Krishna / Gangetic Delta",
        "description": "Humid fertile clay-loam ideal for paddy and water-loving crops.",
        "values": {"N": 82, "P": 49, "K": 41, "temperature": 24.5, "humidity": 83, "ph": 6.4, "rainfall": 230},
    },
    {
        "id": "deccan_black",
        "name": "Deccan Black Soil",
        "region": "Maharashtra / Vidarbha / Telangana",
        "description": "Deep Vertisol rich in calcium & clay, ideal for cotton and soybean.",
        "values": {"N": 115, "P": 45, "K": 22, "temperature": 27.0, "humidity": 75, "ph": 7.2, "rainfall": 82},
    },
    {
        "id": "semi_arid",
        "name": "Semi-Arid",
        "region": "Rajasthan / North Gujarat / Anantapur",
        "description": "Low rainfall, dry heat, drought-hardy millet & pulse zone.",
        "values": {"N": 40, "P": 25, "K": 21, "temperature": 31.0, "humidity": 32, "ph": 7.0, "rainfall": 36},
    },
    {
        "id": "highland_laterite",
        "name": "Highland Laterite",
        "region": "Western Ghats / Coorg / Chikmagalur",
        "description": "High-rainfall, humus-rich upland soil suited for coffee & spice systems.",
        "values": {"N": 100, "P": 29, "K": 31, "temperature": 25.0, "humidity": 60, "ph": 6.5, "rainfall": 162},
    },
    {
        "id": "indo_gangetic_rabi",
        "name": "Indo-Gangetic Loam",
        "region": "Punjab / Haryana / Western UP",
        "description": "Cool winter Rabi belt tailored for wheat, potato & vegetables.",
        "values": {"N": 96, "P": 53, "K": 46, "temperature": 16.5, "humidity": 53, "ph": 6.8, "rainfall": 74},
    },
    {
        "id": "coastal_sandy",
        "name": "Coastal Sandy",
        "region": "Kerala / Konkan / Coastal Tamil Nadu",
        "description": "Very high humidity & heavy monsoon rainfall suited for coconut.",
        "values": {"N": 26, "P": 19, "K": 34, "temperature": 28.0, "humidity": 91, "ph": 6.0, "rainfall": 185},
    },
]

SYMPTOM_CATALOG: list[dict[str, str]] = [
    {"id": "yellowing", "label": "Leaf Yellowing (Chlorosis)", "icon": "🟡"},
    {"id": "spots", "label": "Dark / Necrotic Spots", "icon": "⚫"},
    {"id": "wilting", "label": "Wilting / Drooping", "icon": "🥀"},
    {"id": "powder", "label": "White Powdery Coating", "icon": "❄️"},
    {"id": "rust", "label": "Orange / Brown Pustules (Rust)", "icon": "🟠"},
    {"id": "curling", "label": "Leaf Curling / Puckering", "icon": "🌀"},
    {"id": "rot", "label": "Stem / Root / Fruit Rot", "icon": "🟤"},
    {"id": "blight", "label": "Scorched Margins (Blight)", "icon": "🔥"},
    {"id": "stunting", "label": "Stunted Growth", "icon": "📉"},
    {"id": "honeydew", "label": "Sticky Honeydew / Sooty Mold", "icon": "💧"},
]

DISEASE_KNOWLEDGE_BASE: list[dict[str, Any]] = [
    {
        "id": "rice_blast",
        "name": "Rice Blast (Magnaporthe oryzae)",
        "crops": ["rice"],
        "symptoms": {"spots": 0.40, "blight": 0.30, "yellowing": 0.15, "wilting": 0.15},
        "pathogen": "Fungal",
        "base_severity": "High",
        "env_bonus": {"min_humidity": 80, "min_temp": 20, "max_temp": 28},
        "description": "Spindle/diamond-shaped gray lesions with brown borders on leaves and neck nodes; can cause blank panicles.",
        "organic": "Apply Pseudomonas fluorescens (10 g/L) foliar spray, avoid excess nitrogen top-dressing, maintain AWD irrigation, and incorporate neem cake.",
        "chemical": "Spray Tricyclazole 75% WP @ 0.6 g/L or Azoxystrobin 23% SC @ 1 mL/L at early boot/neck-emergence stage.",
        "prevention": "Use blast-resistant varieties, treat seeds with Carbendazim/Bio-agent, and ensure balanced K + Silica nutrition.",
    },
    {
        "id": "rice_bacterial_blight",
        "name": "Bacterial Leaf Blight (Xanthomonas oryzae)",
        "crops": ["rice"],
        "symptoms": {"blight": 0.45, "yellowing": 0.35, "wilting": 0.20},
        "pathogen": "Bacterial",
        "base_severity": "High",
        "env_bonus": {"min_humidity": 78, "min_temp": 24, "max_temp": 34},
        "description": "Wavy yellow-to-straw-colored drying starting from leaf tips and margins; bacterial ooze visible in morning dew.",
        "organic": "Drain standing water temporarily, spray fresh cow-dung extract (20%) supernatant, and add potash to strengthen cell walls.",
        "chemical": "Apply Copper Oxychloride 50% WP @ 2.5 g/L + Streptocycline @ 0.15 g/L (15 g/100 L water) in severe outbreaks.",
        "prevention": "Avoid clipping seedling tips at transplanting and split nitrogen applications across 3 doses.",
    },
    {
        "id": "wheat_rust",
        "name": "Stripe / Leaf Rust (Puccinia spp.)",
        "crops": ["wheat"],
        "symptoms": {"rust": 0.55, "yellowing": 0.25, "stunting": 0.10, "blight": 0.10},
        "pathogen": "Fungal",
        "base_severity": "High",
        "env_bonus": {"min_humidity": 55, "min_temp": 10, "max_temp": 22},
        "description": "Yellow-orange powdery pustules arranged in stripes or scattered on leaf blades reducing grain filling sharply.",
        "organic": "Use Trichoderma viride seed coating and neem oil 3% preventive spray along field borders at first detection.",
        "chemical": "Spray Propiconazole 25% EC @ 1 mL/L or Tebuconazole 25.9% EC @ 1 mL/L immediately on appearance; repeat after 14 days if persistent.",
        "prevention": "Grow rust-resistant cultivars and avoid late sowing in humid foothill zones.",
    },
    {
        "id": "wheat_powdery_mildew",
        "name": "Powdery Mildew (Blumeria graminis)",
        "crops": ["wheat"],
        "symptoms": {"powder": 0.60, "yellowing": 0.20, "stunting": 0.20},
        "pathogen": "Fungal",
        "base_severity": "Moderate",
        "env_bonus": {"min_humidity": 60, "min_temp": 15, "max_temp": 22},
        "description": "White cottony/powdery fungal patches on upper leaf surfaces and sheaths causing premature senescence.",
        "organic": "Dust wettable sulfur (0.2%) or spray baking soda + mild soap solution (5 g/L) at early onset.",
        "chemical": "Apply Azoxystrobin 18.2% + Difenoconazole 11.4% SC @ 1 mL/L or Carbendazim 50% WP @ 1 g/L.",
        "prevention": "Ensure adequate row spacing for canopy airflow and avoid excessive nitrogen.",
    },
    {
        "id": "tomato_early_blight",
        "name": "Early Blight (Alternaria solani)",
        "crops": ["tomato", "potato"],
        "symptoms": {"spots": 0.45, "blight": 0.25, "yellowing": 0.20, "rot": 0.10},
        "pathogen": "Fungal",
        "base_severity": "Moderate",
        "env_bonus": {"min_humidity": 65, "min_temp": 22, "max_temp": 30},
        "description": "Concentric 'bullseye' dark brown spots on older lower leaves accompanied by yellow halos and premature defoliation.",
        "organic": "Prune affected bottom leaves, mulch soil to stop splash, and spray Trichoderma harzianum or Bacillus subtilis (5 g/L).",
        "chemical": "Spray Mancozeb 75% WP @ 2.5 g/L or Chlorothalonil 75% WP @ 2 g/L alternating with Azoxystrobin @ 1 mL/L.",
        "prevention": "Practice 3-year crop rotation outside Solanaceae and irrigate strictly via drip.",
    },
    {
        "id": "late_blight",
        "name": "Late Blight (Phytophthora infestans)",
        "crops": ["potato", "tomato"],
        "symptoms": {"blight": 0.40, "rot": 0.30, "spots": 0.20, "wilting": 0.10},
        "pathogen": "Oomycete (Water Mold)",
        "base_severity": "Critical",
        "env_bonus": {"min_humidity": 80, "min_temp": 12, "max_temp": 22},
        "description": "Rapid water-soaked dark blotches turning necrotic with white fuzzy growth underneath in cool, foggy weather.",
        "organic": "Apply Bordeaux mixture (1%) or copper hydroxide preventively before wet spells; immediately rogue infected tubers/vines.",
        "chemical": "Spray Cymoxanil 8% + Mancozeb 64% WP @ 2.5 g/L or Metalaxyl-M 4% + Mancozeb 64% WP @ 2.5 g/L.",
        "prevention": "Use certified disease-free seed tubers, ridge well, and avoid overhead irrigation late in the day.",
    },
    {
        "id": "leaf_curl_virus",
        "name": "Leaf Curl Virus Complex (Begomovirus)",
        "crops": ["tomato", "cotton", "banana"],
        "symptoms": {"curling": 0.50, "stunting": 0.25, "yellowing": 0.15, "honeydew": 0.10},
        "pathogen": "Viral (Whitefly / Aphid Vector)",
        "base_severity": "High",
        "env_bonus": {"min_humidity": 40, "min_temp": 26, "max_temp": 38},
        "description": "Upward/downward leaf rolling, vein clearing, thick leathery blades, and severe dwarfing transmitted by sucking vectors.",
        "organic": "Install yellow sticky traps (20/ha), spray neem oil (1500 ppm @ 5 mL/L) or soap-garlic emulsion, and border with maize barrier rows.",
        "chemical": "Control vector with Imidacloprid 17.8% SL @ 0.5 mL/L or Diafenthiuron 50% WP @ 1.2 g/L; rogue severely infected plants.",
        "prevention": "Raise seedlings under 40-mesh insect-proof net and eliminate alternate weed hosts around bunds.",
    },
    {
        "id": "fusarium_wilt",
        "name": "Fusarium / Vascular Wilt (Fusarium spp.)",
        "crops": ["chickpea", "banana", "cotton", "tomato", "onion"],
        "symptoms": {"wilting": 0.50, "yellowing": 0.25, "rot": 0.15, "stunting": 0.10},
        "pathogen": "Fungal (Soil-borne)",
        "base_severity": "High",
        "env_bonus": {"min_humidity": 45, "min_temp": 24, "max_temp": 32},
        "description": "Sudden daytime drooping and yellowing of lower leaves progressing upward; brown vascular discoloration inside split stems.",
        "organic": "Drench root zone with Trichoderma viride (5 g/L) enriched FYM/vermicompost (2.5 t/ha) and maintain soil solarization pre-sowing.",
        "chemical": "Soil drench with Carbendazim 50% WP @ 2 g/L or Thiophanate-methyl 70% WP @ 1.5 g/L around healthy neighboring plants.",
        "prevention": "Use wilt-resistant cultivars, avoid deep root injury during weeding, and ensure positive field drainage.",
    },
    {
        "id": "powdery_mildew_general",
        "name": "Powdery Mildew (Erysiphe / Leveillula spp.)",
        "crops": ["mango", "cotton", "chickpea", "soybean", "groundnut", "tomato", "onion"],
        "symptoms": {"powder": 0.60, "curling": 0.15, "yellowing": 0.15, "blight": 0.10},
        "pathogen": "Fungal",
        "base_severity": "Moderate",
        "env_bonus": {"min_humidity": 50, "min_temp": 18, "max_temp": 29},
        "description": "Talcum-like white fungal mat covering tender leaves, flowers, or panicles, reducing photosynthesis and fruit set.",
        "organic": "Spray potassium bicarbonate (5 g/L) or wettable sulfur 80% WP (2 g/L) during cool morning hours.",
        "chemical": "Apply Hexaconazole 5% EC @ 1.5 mL/L or Dinocap 48% EC @ 0.5 mL/L at 12-day intervals.",
        "prevention": "Prune dense inner canopy branches to improve sunlight penetration and air movement.",
    },
    {
        "id": "rust_broadleaf",
        "name": "Foliar Rust (Puccinia / Uromyces / Phakopsora)",
        "crops": ["soybean", "groundnut", "coffee", "maize", "sugarcane"],
        "symptoms": {"rust": 0.55, "spots": 0.20, "yellowing": 0.15, "blight": 0.10},
        "pathogen": "Fungal",
        "base_severity": "Moderate",
        "env_bonus": {"min_humidity": 68, "min_temp": 18, "max_temp": 28},
        "description": "Reddish-brown to orange eruptive pustules on undersides of leaves releasing rusty spore dust when rubbed.",
        "organic": "Apply Bordeaux mixture (0.5%) in coffee/perennials or neem-based bio-fungicide early at symptom initiation.",
        "chemical": "Spray Propiconazole 25% EC @ 1 mL/L or Trifloxystrobin + Tebuconazole @ 0.7 g/L for fast knockdown.",
        "prevention": "Clear crop residue after harvest and avoid overlapping planting cycles.",
    },
    {
        "id": "anthracnose_rot",
        "name": "Anthracnose & Collar/Fruit Rot (Colletotrichum)",
        "crops": ["mango", "banana", "coconut", "onion", "coffee", "tomato", "groundnut"],
        "symptoms": {"rot": 0.45, "spots": 0.35, "blight": 0.20},
        "pathogen": "Fungal",
        "base_severity": "High",
        "env_bonus": {"min_humidity": 75, "min_temp": 24, "max_temp": 32},
        "description": "Sunken black-to-brown lesions on leaves, twigs, stems, or fruits with salmon-pink spore ooze in wet conditions.",
        "organic": "Apply Pseudomonas fluorescens spray, prune dead twigs, and use hot-water dip (52 °C, 5 min) for post-harvest mango hygiene.",
        "chemical": "Spray Copper Oxychloride @ 2.5 g/L or Carbendazim 12% + Mancozeb 63% WP @ 2 g/L before monsoon peak.",
        "prevention": "Ensure wide canopy spacing, good soil drainage, and balanced calcium + potassium nutrition.",
    },
    {
        "id": "sap_sucker_complex",
        "name": "Aphid / Mealybug / Scale Sooty Mold Complex",
        "crops": ["cotton", "mango", "coconut", "sugarcane", "maize", "coffee", "millet"],
        "symptoms": {"honeydew": 0.55, "curling": 0.20, "yellowing": 0.15, "stunting": 0.10},
        "pathogen": "Insect Pest + Secondary Fungus",
        "base_severity": "Moderate",
        "env_bonus": {"min_humidity": 55, "min_temp": 22, "max_temp": 34},
        "description": "Glossy sticky honeydew deposits followed by black sooty mold coating leaves, triggered by sucking insects.",
        "organic": "Spray insecticidal potassium soap (5 mL/L) + neem oil (3 mL/L), and release ladybird beetles / lacewings.",
        "chemical": "Apply Acetamiprid 20% SP @ 0.4 g/L or Thiamethoxam 25% WG @ 0.3 g/L targeting tender undersides.",
        "prevention": "Control ant colonies tending honeydew pests and avoid excess succulent nitrogen growth.",
    },
    {
        "id": "maize_turcicum_blight",
        "name": "Northern Corn Leaf Blight (Exserohilum turcicum)",
        "crops": ["maize", "millet", "sugarcane"],
        "symptoms": {"blight": 0.45, "spots": 0.30, "yellowing": 0.15, "stunting": 0.10},
        "pathogen": "Fungal",
        "base_severity": "Moderate",
        "env_bonus": {"min_humidity": 70, "min_temp": 18, "max_temp": 27},
        "description": "Long cigar-shaped gray-green to tan necrotic lesions along leaf veins causing severe dry-down before cob maturity.",
        "organic": "Incorporate Trichoderma-treated compost and destroy infected stubble through deep summer ploughing.",
        "chemical": "Spray Mancozeb 75% WP @ 2.5 g/L or Zineb 75% WP @ 2.5 g/L at knee-high and tasseling stages.",
        "prevention": "Plant tolerant hybrids and rotate cereals with legumes such as soybean or chickpea.",
    },
    {
        "id": "nutrient_chlorosis",
        "name": "Nitrogen / Iron Deficiency Chlorosis",
        "crops": [c["id"] for c in CROP_PROFILES],
        "symptoms": {"yellowing": 0.55, "stunting": 0.30, "curling": 0.10, "blight": 0.05},
        "pathogen": "Abiotic / Nutritional Disorder",
        "base_severity": "Low",
        "env_bonus": {"min_humidity": 10, "min_temp": 10, "max_temp": 45},
        "description": "Uniform pale yellowing (N deficiency on older leaves) or interveinal yellowing (Fe/Zn on young leaves) without distinct pathogen lesions.",
        "organic": "Foliar spray vermiwash (10%) or seaweed extract + apply decomposed FYM / bio-fertilizers (Rhizobium/Azospirillum).",
        "chemical": "Corrective foliar spray of Urea 1% (10 g/L) or chelated Fe-EDTA / ZnSO4 @ 2 g/L; verify soil pH is within 6.0–7.2.",
        "prevention": "Schedule routine NPK + micronutrient soil tests every cropping season.",
    },
]


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _resolve_crop(crop_identifier: str | None) -> dict[str, Any]:
    if not crop_identifier:
        return CROPS_BY_ID["rice"]
    key = str(crop_identifier).strip().lower()
    if key in CROPS_BY_ID:
        return CROPS_BY_ID[key]
    if key in CROPS_BY_NAME:
        return CROPS_BY_NAME[key]
    for crop in CROP_PROFILES:
        if key in crop["id"] or key in crop["name"].lower():
            return crop
    raise ValueError(f"Unknown crop '{crop_identifier}'. Available crops: {', '.join(c['name'] for c in CROP_PROFILES)}")


def _gaussian_log_pdf(x: float, mean: float, std: float) -> float:
    sigma = max(std, 1e-4)
    z = (x - mean) / sigma
    return -0.5 * math.log(2.0 * math.pi) - math.log(sigma) - 0.5 * z * z


def _feature_suitability(x: float, mean: float, std: float) -> float:
    """Normalized suitability score in [0, 1] peaking at 1.0 at the agronomic mean."""
    sigma = max(std, 1e-4)
    z = (x - mean) / (1.8 * sigma)
    return round(math.exp(-0.5 * z * z), 4)


def _log_sum_exp(values: list[float]) -> float:
    m = max(values)
    return m + math.log(sum(math.exp(v - m) for v in values))


def _validate_soil_inputs(params: dict[str, Any]) -> dict[str, float]:
    cleaned: dict[str, float] = {}
    for feat in FEATURES:
        if feat not in params or params[feat] is None or params[feat] == "":
            raise ValueError(f"Missing required soil/climate feature: {feat}")
        try:
            val = float(params[feat])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid numeric value for {feat}: {params[feat]}") from exc
        if math.isnan(val) or math.isinf(val):
            raise ValueError(f"Non-finite value for {feat}")
        meta = FEATURE_META[feat]
        cleaned[feat] = _clamp(val, float(meta["min"]), float(meta["max"]))
    return cleaned


def list_crops() -> list[dict[str, Any]]:
    """Return catalog metadata for all 16 embedded crop profiles."""
    result = []
    for crop in CROP_PROFILES:
        result.append({
            "id": crop["id"],
            "name": crop["name"],
            "category": crop["category"],
            "season": crop["season"],
            "emoji": crop["emoji"],
            "optimum": {f: crop["stats"][f][0] for f in FEATURES},
            "std": {f: crop["stats"][f][1] for f in FEATURES},
            "potential_yield_t_ha": crop["potential_yield_t_ha"],
            "price_inr_per_tonne": crop["price_inr_per_tonne"],
            "base_cost_inr_ha": crop["base_cost_inr_ha"],
            "duration_days": crop["duration_days"],
            "kc": crop["kc"],
            "irrigation_method": crop["irrigation_method"],
            "soil_preference": crop["soil_preference"],
        })
    return result


def calculate_fertilizer(
    crop_name: str,
    n_current: float,
    p_current: float,
    k_current: float,
    area: float = 1.0,
    area_unit: str = "ha",
) -> dict[str, Any]:
    """Solve NPK deficits into commercial DAP (18-46-0), Urea (46% N), and MOP (60% K2O) bags.

    DAP is solved first to fulfill phosphorus deficit, and its 18% nitrogen content
    is credited toward the nitrogen requirement before sizing Urea bags.
    """
    crop = _resolve_crop(crop_name)
    unit = "acre" if str(area_unit).strip().lower() in ("acre", "acres", "ac") else "ha"
    area_val = max(0.05, float(area))
    area_ha = area_val / HECTARE_TO_ACRE if unit == "acre" else area_val
    area_acre = area_ha * HECTARE_TO_ACRE

    target_n = float(crop["stats"]["N"][0])
    target_p = float(crop["stats"]["P"][0])
    target_k = float(crop["stats"]["K"][0])

    n_curr = _clamp(float(n_current), 0.0, 400.0)
    p_curr = _clamp(float(p_current), 0.0, 300.0)
    k_curr = _clamp(float(k_current), 0.0, 400.0)

    n_diff = round(target_n - n_curr, 2)  # >0 means deficit, <0 means surplus
    p_diff = round(target_p - p_curr, 2)
    k_diff = round(target_k - k_curr, 2)

    n_deficit = max(0.0, n_diff)
    p_deficit = max(0.0, p_diff)
    k_deficit = max(0.0, k_diff)

    dap_spec = FERTILIZER_SPECS["DAP"]
    urea_spec = FERTILIZER_SPECS["UREA"]
    mop_spec = FERTILIZER_SPECS["MOP"]

    # Step 1: DAP fulfills P2O5/P deficit
    dap_kg_ha = p_deficit / dap_spec["p_pct"] if p_deficit > 0 else 0.0
    n_from_dap_kg_ha = dap_kg_ha * dap_spec["n_pct"]

    # Step 2: Urea fulfills remaining N deficit after crediting DAP's N
    remaining_n_kg_ha = max(0.0, n_deficit - n_from_dap_kg_ha)
    urea_kg_ha = remaining_n_kg_ha / urea_spec["n_pct"] if remaining_n_kg_ha > 0 else 0.0

    # Step 3: MOP fulfills K deficit
    mop_kg_ha = k_deficit / mop_spec["k_pct"] if k_deficit > 0 else 0.0

    # Compute exact bags & costs
    def _pack(kg_ha: float, spec: dict[str, Any]) -> dict[str, Any]:
        kg_acre = kg_ha / HECTARE_TO_ACRE
        kg_total = kg_ha * area_ha
        bags_ha = kg_ha / spec["bag_kg"]
        bags_acre = kg_acre / spec["bag_kg"]
        bags_total = kg_total / spec["bag_kg"]
        bags_to_buy = math.ceil(bags_total) if kg_total > 0.1 else 0
        cost_ha = bags_ha * spec["bag_price_inr"]
        cost_acre = bags_acre * spec["bag_price_inr"]
        cost_total_exact = bags_total * spec["bag_price_inr"]
        cost_total_rounded_bags = bags_to_buy * spec["bag_price_inr"]
        return {
            "product": spec["name"],
            "bag_kg": spec["bag_kg"],
            "bag_price_inr": spec["bag_price_inr"],
            "kg_per_ha": round(kg_ha, 2),
            "kg_per_acre": round(kg_acre, 2),
            "kg_for_area": round(kg_total, 2),
            "bags_per_ha": round(bags_ha, 2),
            "bags_per_acre": round(bags_acre, 2),
            "bags_for_area": round(bags_total, 2),
            "bags_to_buy": bags_to_buy,
            "cost_per_ha_inr": round(cost_ha, 2),
            "cost_per_acre_inr": round(cost_acre, 2),
            "cost_for_area_inr": round(cost_total_exact, 2),
            "cost_rounded_bags_inr": round(cost_total_rounded_bags, 2),
        }

    dap = _pack(dap_kg_ha, dap_spec)
    urea = _pack(urea_kg_ha, urea_spec)
    mop = _pack(mop_kg_ha, mop_spec)

    total_cost_ha = round(dap["cost_per_ha_inr"] + urea["cost_per_ha_inr"] + mop["cost_per_ha_inr"], 2)
    total_cost_acre = round(dap["cost_per_acre_inr"] + urea["cost_per_acre_inr"] + mop["cost_per_acre_inr"], 2)
    total_cost_area = round(dap["cost_for_area_inr"] + urea["cost_for_area_inr"] + mop["cost_for_area_inr"], 2)

    schedule = [
        {
            "stage": "Basal (At Sowing / Transplanting)",
            "instruction": (
                f"Apply 100% DAP ({dap['kg_for_area']:.1f} kg), 50% MOP ({mop['kg_for_area']*0.5:.1f} kg), "
                f"and 33% Urea ({urea['kg_for_area']*0.33:.1f} kg) thoroughly mixed into root zone."
            ),
        },
        {
            "stage": "Active Vegetative (25–30 Days After Sowing)",
            "instruction": f"Top-dress 34% Urea ({urea['kg_for_area']*0.34:.1f} kg) when soil is moist.",
        },
        {
            "stage": "Flowering / Panicle / Fruit Initiation",
            "instruction": (
                f"Apply remaining 33% Urea ({urea['kg_for_area']*0.33:.1f} kg) and "
                f"50% MOP ({mop['kg_for_area']*0.5:.1f} kg) for grain/fruit filling."
            ),
        },
    ]

    organic_notes = []
    if n_diff < -15:
        organic_notes.append("Nitrogen is in surplus — skip basal urea to prevent lodging and nitrate leaching.")
    if p_diff < -15:
        organic_notes.append("Phosphorus is already high — rely on PSB bio-fertilizer rather than adding DAP.")
    if k_diff < -15:
        organic_notes.append("Potassium is abundant — monitor magnesium/calcium balance in soil.")
    if not organic_notes:
        organic_notes.append("Co-apply 5 t/ha well-decomposed FYM or 2 t/ha vermicompost to raise nutrient use efficiency by 15–20%.")

    return {
        "crop": {"id": crop["id"], "name": crop["name"], "category": crop["category"], "season": crop["season"]},
        "area": {"value": round(area_val, 3), "unit": unit, "ha": round(area_ha, 3), "acre": round(area_acre, 3)},
        "target_npk_kg_ha": {"N": target_n, "P": target_p, "K": target_k},
        "current_npk_kg_ha": {"N": n_curr, "P": p_curr, "K": k_curr},
        "balance_kg_ha": {"N": n_diff, "P": p_diff, "K": k_diff},
        "deficit_kg_ha": {"N": round(n_deficit, 2), "P": round(p_deficit, 2), "K": round(k_deficit, 2)},
        "n_credit_from_dap_kg_ha": round(n_from_dap_kg_ha, 2),
        "remaining_n_for_urea_kg_ha": round(remaining_n_kg_ha, 2),
        "dosage": {"DAP": dap, "UREA": urea, "MOP": mop},
        "total_cost_per_ha_inr": total_cost_ha,
        "total_cost_per_acre_inr": total_cost_acre,
        "total_cost_for_area_inr": total_cost_area,
        "application_schedule": schedule,
        "advisory_notes": organic_notes,
    }


def simulate_yield_profit(
    crop_name: str,
    soil_params: dict[str, Any],
    price_overrides: dict[str, float] | None = None,
    area_ha: float = 1.0,
) -> dict[str, Any]:
    """Predict yield (t/ha) using Liebig's Law of the Minimum + net profit & ROI %."""
    crop = _resolve_crop(crop_name)
    cleaned = _validate_soil_inputs(soil_params)
    area = max(0.05, float(area_ha))

    factors: dict[str, float] = {}
    for feat in FEATURES:
        mu, sd = crop["stats"][feat]
        factors[feat] = _feature_suitability(cleaned[feat], mu, sd)

    limiting_feature = min(factors, key=lambda k: factors[k])
    limiting_score = factors[limiting_feature]
    mean_score = sum(factors.values()) / len(factors)

    # Liebig-weighted response factor (limiting nutrient/climate dominates growth ceiling)
    liebig_factor = _clamp(0.60 * limiting_score + 0.40 * mean_score, 0.20, 1.0)
    expected_yield_t_ha = round(crop["potential_yield_t_ha"] * liebig_factor, 2)
    expected_yield_total = round(expected_yield_t_ha * area, 2)

    fert = calculate_fertilizer(crop["id"], cleaned["N"], cleaned["P"], cleaned["K"], area=1.0, area_unit="ha")
    fert_cost_ha = fert["total_cost_per_ha_inr"]

    unit_price = float(crop["price_inr_per_tonne"])
    if price_overrides:
        override = price_overrides.get(crop["id"]) or price_overrides.get(crop["name"].lower())
        if override and override > 0:
            unit_price = float(override)

    gross_revenue_ha = round(expected_yield_t_ha * unit_price, 2)
    total_cost_ha = round(float(crop["base_cost_inr_ha"]) + fert_cost_ha, 2)
    net_profit_ha = round(gross_revenue_ha - total_cost_ha, 2)
    roi_pct = round((net_profit_ha / total_cost_ha) * 100.0, 1) if total_cost_ha > 0 else 0.0
    breakeven_yield = round(total_cost_ha / unit_price, 2) if unit_price > 0 else 0.0

    lim_val = cleaned[limiting_feature]
    lim_opt = crop["stats"][limiting_feature][0]
    lim_direction = "low" if lim_val < lim_opt else "high"
    lim_label = FEATURE_META[limiting_feature]["label"]

    return {
        "crop_id": crop["id"],
        "crop_name": crop["name"],
        "potential_yield_t_ha": crop["potential_yield_t_ha"],
        "expected_yield_t_ha": expected_yield_t_ha,
        "expected_yield_total_t": expected_yield_total,
        "yield_efficiency_pct": round(liebig_factor * 100.0, 1),
        "limiting_factor": {
            "feature": limiting_feature,
            "label": lim_label,
            "score": limiting_score,
            "current": lim_val,
            "optimum": lim_opt,
            "status": f"{lim_direction} vs optimum ({lim_opt} {FEATURE_META[limiting_feature]['unit']})",
        },
        "factor_scores": factors,
        "economics_per_ha": {
            "market_price_inr_per_tonne": round(unit_price, 2),
            "gross_revenue_inr": gross_revenue_ha,
            "base_cultivation_cost_inr": float(crop["base_cost_inr_ha"]),
            "fertilizer_cost_inr": fert_cost_ha,
            "total_input_cost_inr": total_cost_ha,
            "net_profit_inr": net_profit_ha,
            "roi_pct": roi_pct,
            "breakeven_yield_t_ha": breakeven_yield,
        },
        "net_profit_total_inr": round(net_profit_ha * area, 2),
        "area_ha": round(area, 3),
    }


def recommend_crops(
    soil_params: dict[str, Any],
    top_k: int = 5,
    price_overrides: dict[str, float] | None = None,
    area_ha: float = 1.0,
) -> dict[str, Any]:
    """Classify soil & climate vector using Gaussian Naive Bayes (equal class priors).

    Returns exact normalized softmax probabilities over all 16 crops, plus the Top K
    ranked crops with suitability breakdown, Liebig yield/profit forecast, and
    NPK fertilizer cost preview.
    """
    cleaned = _validate_soil_inputs(soil_params)
    k = max(1, min(int(top_k), len(CROP_PROFILES)))
    log_prior = math.log(1.0 / len(CROP_PROFILES))

    raw_log_posts: list[float] = []
    per_crop_details: list[dict[str, Any]] = []

    for crop in CROP_PROFILES:
        log_lik = 0.0
        breakdown: dict[str, float] = {}
        for feat in FEATURES:
            mu, sd = crop["stats"][feat]
            log_lik += _gaussian_log_pdf(cleaned[feat], mu, sd)
            breakdown[feat] = _feature_suitability(cleaned[feat], mu, sd)
        log_post = log_prior + log_lik
        raw_log_posts.append(log_post)
        per_crop_details.append({"crop": crop, "log_likelihood": log_lik, "log_posterior": log_post, "breakdown": breakdown})

    norm_const = _log_sum_exp(raw_log_posts)
    scored: list[dict[str, Any]] = []
    for item in per_crop_details:
        prob = math.exp(item["log_posterior"] - norm_const)
        crop = item["crop"]
        scored.append({
            "crop_id": crop["id"],
            "name": crop["name"],
            "category": crop["category"],
            "season": crop["season"],
            "emoji": crop["emoji"],
            "probability": prob,
            "confidence_pct": round(prob * 100.0, 2),
            "log_likelihood": round(item["log_likelihood"], 4),
            "suitability_score": round((sum(item["breakdown"].values()) / len(FEATURES)) * 100.0, 1),
            "feature_suitability": item["breakdown"],
            "duration_days": crop["duration_days"],
            "soil_preference": crop["soil_preference"],
            "optimum": {f: crop["stats"][f][0] for f in FEATURES},
        })

    scored.sort(key=lambda r: r["probability"], reverse=True)
    top_items = scored[:k]

    # Attach yield/profit simulation to Top K recommendations
    for item in top_items:
        sim = simulate_yield_profit(item["crop_id"], cleaned, price_overrides=price_overrides, area_ha=area_ha)
        item["yield_profit"] = sim

    prob_sum = sum(r["probability"] for r in scored)
    return {
        "inputs": cleaned,
        "model": "Gaussian Naive Bayes (7 features × 16 crops, log-sum-exp softmax)",
        "total_classes": len(CROP_PROFILES),
        "probability_sum": round(prob_sum, 8),
        "recommendations": top_items,
        "all_probabilities": {r["crop_id"]: round(r["probability"], 8) for r in scored},
    }


def _extraterrestrial_radiation_ra_mm(latitude_deg: float, day_of_year: int) -> float:
    """Compute FAO-56 extraterrestrial radiation Ra expressed in equivalent mm/day.

    1 MJ m^-2 day^-1 ≈ 0.408 mm day^-1 (latent heat of vaporization = 2.45 MJ/kg).
    """
    lat_rad = math.radians(_clamp(latitude_deg, -60.0, 60.0))
    doy = int(_clamp(day_of_year, 1, 365))
    dr = 1.0 + 0.033 * math.cos((2.0 * math.pi / 365.0) * doy)
    delta = 0.409 * math.sin((2.0 * math.pi / 365.0) * doy - 1.39)
    cos_ws = _clamp(-math.tan(lat_rad) * math.tan(delta), -1.0, 1.0)
    ws = math.acos(cos_ws)
    gsc = 0.0820  # solar constant MJ m^-2 min^-1
    ra_mj = (24.0 * 60.0 / math.pi) * gsc * dr * (
        ws * math.sin(lat_rad) * math.sin(delta)
        + math.cos(lat_rad) * math.cos(delta) * math.sin(ws)
    )
    return max(0.5, ra_mj * 0.408)


def _effective_rainfall_mm(rainfall_mm_day: float) -> float:
    """Daily effective rainfall approximation (USDA SCS simplified ratio)."""
    r = max(0.0, float(rainfall_mm_day))
    if r <= 2.0:
        return round(r * 0.65, 3)
    if r <= 10.0:
        return round(r * 0.80, 3)
    return round(min(r * 0.72, 25.0), 3)


def calculate_irrigation(
    temp_min: float,
    temp_max: float,
    humidity: float = 60.0,
    rainfall_daily_mm: float = 0.0,
    crop_name: str = "rice",
    stage: str = "mid",
    latitude_deg: float = 18.5,
    day_of_year: int = 165,
    area_acres: float = 1.0,
) -> dict[str, Any]:
    """Estimate daily ET0 (Hargreaves-Samani), ETc, and irrigation volume (L/acre/day)."""
    t_min = float(temp_min)
    t_max = float(temp_max)
    if t_max < t_min:
        t_min, t_max = t_max, t_min
    t_mean = 0.5 * (t_min + t_max)
    t_range = max(0.0, t_max - t_min)
    rh = _clamp(float(humidity), 5.0, 100.0)
    rain = max(0.0, float(rainfall_daily_mm))
    area_ac = max(0.05, float(area_acres))

    crop = _resolve_crop(crop_name)
    stage_key = str(stage).strip().lower()
    if stage_key not in ("initial", "mid", "late"):
        stage_key = "mid"
    kc = float(crop["kc"][stage_key])

    ra_mm = _extraterrestrial_radiation_ra_mm(latitude_deg, day_of_year)

    # Classic FAO-56 Hargreaves-Samani ET0 (mm/day)
    et0_hargreaves = 0.0023 * (t_mean + 17.8) * math.sqrt(t_range) * ra_mm

    # Gentle humidity correction factor (bounded 0.82 to 1.15) to account for arid vs humid advection
    rh_factor = _clamp(1.0 + (60.0 - rh) * 0.003, 0.82, 1.15)
    et0_mm = max(0.2, et0_hargreaves * rh_factor)

    etc_mm = et0_mm * kc
    p_eff_mm = _effective_rainfall_mm(rain)
    net_irr_mm = max(0.0, etc_mm - p_eff_mm)

    # Assume 85% application efficiency for drip/precision scheduling
    gross_irr_mm = net_irr_mm / 0.85

    liters_per_acre_day = net_irr_mm * ACRE_MM_TO_LITERS
    gross_liters_per_acre_day = gross_irr_mm * ACRE_MM_TO_LITERS
    liters_per_ha_day = net_irr_mm * HA_MM_TO_LITERS
    total_liters_day = liters_per_acre_day * area_ac

    if net_irr_mm <= 0.1:
        status = "No Irrigation Needed (Rainfall Sufficient)"
        interval_days = 7
        urgency = "Low"
    elif net_irr_mm < 3.0:
        status = "Light / Maintenance Irrigation"
        interval_days = 4
        urgency = "Low"
    elif net_irr_mm < 5.5:
        status = "Moderate Irrigation Required"
        interval_days = 2
        urgency = "Moderate"
    else:
        status = "High Water Demand — Prioritize Drip Pulse"
        interval_days = 1
        urgency = "High"

    # Build 7-day rolling advisory schedule (mild sinusoidal diurnal drift for realism)
    days = []
    for d in range(1, 8):
        drift = 1.0 + 0.04 * math.sin(d * 1.1)
        d_etc = round(etc_mm * drift, 2)
        d_rain = round(rain if d == 1 else rain * 0.35 if d % 3 == 0 else 0.0, 2)
        d_peff = _effective_rainfall_mm(d_rain)
        d_net = round(max(0.0, d_etc - d_peff), 2)
        days.append({
            "day": f"Day {d}",
            "etc_mm": d_etc,
            "rain_mm": d_rain,
            "effective_rain_mm": d_peff,
            "net_irr_mm": d_net,
            "liters_per_acre": round(d_net * ACRE_MM_TO_LITERS, 0),
            "action": "Skip (rainfed)" if d_net < 0.2 else ("Irrigate" if d_net >= 3.5 or d % interval_days == 0 else "Monitor"),
        })

    return {
        "crop": {"id": crop["id"], "name": crop["name"], "stage": stage_key, "kc": kc},
        "method_recommended": crop["irrigation_method"],
        "inputs": {
            "temp_min_c": round(t_min, 1),
            "temp_max_c": round(t_max, 1),
            "temp_mean_c": round(t_mean, 1),
            "humidity_pct": round(rh, 1),
            "rainfall_daily_mm": round(rain, 2),
            "latitude_deg": round(float(latitude_deg), 2),
            "day_of_year": int(_clamp(day_of_year, 1, 365)),
            "area_acres": round(area_ac, 2),
        },
        "solar_ra_mm_day": round(ra_mm, 2),
        "et0_hargreaves_raw_mm_day": round(et0_hargreaves, 2),
        "humidity_adjustment_factor": round(rh_factor, 3),
        "et0_mm_day": round(et0_mm, 2),
        "etc_mm_day": round(etc_mm, 2),
        "effective_rainfall_mm_day": round(p_eff_mm, 2),
        "net_irrigation_mm_day": round(net_irr_mm, 2),
        "gross_irrigation_mm_day": round(gross_irr_mm, 2),
        "liters_per_acre_day": round(liters_per_acre_day, 0),
        "gross_liters_per_acre_day": round(gross_liters_per_acre_day, 0),
        "liters_per_ha_day": round(liters_per_ha_day, 0),
        "total_liters_for_area_day": round(total_liters_day, 0),
        "recommended_interval_days": interval_days,
        "status": status,
        "urgency": urgency,
        "seven_day_schedule": days,
    }


def triage_disease(
    crop_name: str,
    symptoms: list[str],
    humidity: float = 65.0,
    temperature: float = 25.0,
) -> dict[str, Any]:
    """Rank likely plant diseases using rule-weighted symptom & climate matching."""
    crop = _resolve_crop(crop_name)
    valid_ids = {s["id"] for s in SYMPTOM_CATALOG}
    selected = [str(s).strip().lower() for s in (symptoms or []) if str(s).strip().lower() in valid_ids]
    selected_set = set(selected)
    if not selected_set:
        raise ValueError("Please select at least one visible symptom for disease triage.")

    rh = _clamp(float(humidity), 5.0, 100.0)
    temp = _clamp(float(temperature), 0.0, 50.0)

    matches: list[dict[str, Any]] = []
    for entry in DISEASE_KNOWLEDGE_BASE:
        crop_match = crop["id"] in entry["crops"]
        weights: dict[str, float] = entry["symptoms"]
        matched_symptoms = [sym for sym in weights if sym in selected_set]
        if not matched_symptoms:
            continue

        # Symptom coverage (recall relative to disease signature) + precision relative to user input
        weighted_hit = sum(weights[sym] for sym in matched_symptoms)
        total_weight = sum(weights.values())
        recall = weighted_hit / total_weight if total_weight > 0 else 0.0
        precision = len(matched_symptoms) / len(selected_set)

        base_score = 0.65 * recall + 0.35 * precision
        # Crop specificity boost
        score = base_score * (1.20 if crop_match else 0.55)

        # Environmental favorability modifier
        eb = entry["env_bonus"]
        env_match = (rh >= eb["min_humidity"]) and (eb["min_temp"] <= temp <= eb["max_temp"])
        if env_match:
            score *= 1.12

        confidence = round(_clamp(score * 82.0, 8.0, 98.0), 1)

        # Severity escalated slightly if env is conducive and many symptoms match
        severity = entry["base_severity"]
        if env_match and len(matched_symptoms) >= 3 and severity == "Moderate":
            severity = "High"

        matches.append({
            "disease_id": entry["id"],
            "name": entry["name"],
            "pathogen": entry["pathogen"],
            "crop_specific": crop_match,
            "confidence_pct": confidence,
            "severity": severity,
            "climate_conducive": env_match,
            "matched_symptoms": matched_symptoms,
            "description": entry["description"],
            "organic_treatment": entry["organic"],
            "chemical_treatment": entry["chemical"],
            "prevention": entry["prevention"],
        })

    matches.sort(key=lambda m: (m["crop_specific"], m["confidence_pct"]), reverse=True)
    top_matches = matches[:4]

    if not top_matches:
        top_matches = [{
            "disease_id": "general_stress",
            "name": "Unclassified Abiotic / Stress Syndrome",
            "pathogen": "Environmental / Nutrient Stress",
            "crop_specific": False,
            "confidence_pct": 42.0,
            "severity": "Low",
            "climate_conducive": False,
            "matched_symptoms": list(selected_set),
            "description": "The selected symptom combination does not strongly match a single fungal/bacterial disease in the rule base.",
            "organic_treatment": "Inspect leaf undersides with a hand lens, apply seaweed extract bio-stimulant, and review soil moisture drainage.",
            "chemical_treatment": "Avoid blind fungicide spraying; collect a fresh sample for the nearest Krishi Vigyan Kendra (KVK) plant clinic.",
            "prevention": "Maintain routine field scouting and soil pH balance.",
        }]

    primary = top_matches[0]
    return {
        "crop": {"id": crop["id"], "name": crop["name"], "emoji": crop["emoji"]},
        "symptoms_checked": list(selected_set),
        "environment": {"humidity_pct": round(rh, 1), "temperature_c": round(temp, 1)},
        "primary_severity": primary["severity"],
        "matches": top_matches,
        "disclaimer": "Advisory triage only. Follow label dosage, PHI (pre-harvest interval), and local agricultural extension guidance before applying pesticides.",
    }
