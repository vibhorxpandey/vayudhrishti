#!/usr/bin/env python3
"""
VayuDrishti — Synthetic Data Generator
Generates all data files for the fictional "Gangapur East" city zone.
Planted signals: Hotspot A (garbage dump), B (night industrial), C (construction),
                 drifting sensor, fog traps, duplicates, out-of-scope reports.
"""

import json
import csv
import os
import random
import math
import struct
import hashlib
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

# Try PIL for image generation; fallback to raw PNG if unavailable
try:
    from PIL import Image, ImageDraw, ImageFilter
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.colors as mcolors
    HAS_MPL = True
except ImportError:
    HAS_MPL = False

# ============================================================
# CONFIGURATION
# ============================================================
SEED = 42
np.random.seed(SEED)
random.seed(SEED)

START_DATE = datetime(2025, 11, 1)  # Post-monsoon, smog season in UP
DAYS = 30
INTERVAL_MIN = 15  # Sensor reading interval

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# City bounds (Gangapur East, ~8km × 8km, eastern UP style)
CITY_CENTER = (25.450, 83.050)
LAT_MIN, LAT_MAX = 25.410, 25.490
LNG_MIN, LNG_MAX = 83.010, 83.090

# ============================================================
# WARD DEFINITIONS
# ============================================================
WARDS = [
    {"id": "W01", "name": "Shivaji Nagar", "name_hi": "शिवाजी नगर",
     "role": "clean_control", "centroid": [25.475, 83.030],
     "desc": "Well-maintained residential, parks, low traffic"},
    {"id": "W02", "name": "Ambedkar Colony", "name_hi": "अम्बेडकर कॉलोनी",
     "role": "residential", "centroid": [25.465, 83.055],
     "desc": "Dense residential, small shops"},
    {"id": "W03", "name": "Gandhi Chowk", "name_hi": "गांधी चौक",
     "role": "commercial", "centroid": [25.455, 83.040],
     "desc": "Central market, heavy traffic"},
    {"id": "W04", "name": "Rajiv Nagar", "name_hi": "राजीव नगर",
     "role": "hotspot_a_garbage", "centroid": [25.440, 83.065],
     "desc": "Unauthorized garbage dump site, evening burning common"},
    {"id": "W05", "name": "Nehru Industrial Area", "name_hi": "नेहरू औद्योगिक क्षेत्र",
     "role": "hotspot_b_industrial", "centroid": [25.425, 83.075],
     "desc": "Small-scale factories, brick kilns, regulatory evasion at night"},
    {"id": "W06", "name": "Subhash Marg", "name_hi": "सुभाष मार्ग",
     "role": "hotspot_c_construction", "centroid": [25.460, 83.070],
     "desc": "Active NH highway widening, heavy earthmoving"},
    {"id": "W07", "name": "Lohia Basti", "name_hi": "लोहिया बस्ती",
     "role": "residential_low_income", "centroid": [25.435, 83.035],
     "desc": "Dense low-income housing"},
    {"id": "W08", "name": "Patel Vihar", "name_hi": "पटेल विहार",
     "role": "residential_mixed", "centroid": [25.450, 83.050],
     "desc": "Mixed residential-commercial"},
    {"id": "W09", "name": "Tilak Mohalla", "name_hi": "तिलक मोहल्ला",
     "role": "residential", "centroid": [25.470, 83.063],
     "desc": "Old residential quarter"},
    {"id": "W10", "name": "Sarojini Colony", "name_hi": "सरोजिनी कॉलोनी",
     "role": "residential", "centroid": [25.432, 83.048],
     "desc": "Mid-income residential"},
]


def ward_polygon(centroid, size_lat=0.005, size_lng=0.006):
    """Generate simple rectangular polygon around centroid."""
    lat, lng = centroid
    return [
        [lat - size_lat, lng - size_lng],
        [lat - size_lat, lng + size_lng],
        [lat + size_lat, lng + size_lng],
        [lat + size_lat, lng - size_lng],
        [lat - size_lat, lng - size_lng],
    ]


# ============================================================
# SENSOR DEFINITIONS
# ============================================================
SENSORS = [
    # --- Hotspot A: Garbage dump (Rajiv Nagar W04) ---
    {"id": "SEN-A1", "ward": "W04", "lat": 25.441, "lng": 83.063,
     "role": "hotspot_a", "type": "low_cost", "name": "Rajiv Nagar Dump NW"},
    {"id": "SEN-A2", "ward": "W04", "lat": 25.438, "lng": 83.067,
     "role": "hotspot_a", "type": "low_cost", "name": "Rajiv Nagar Dump SE"},
    {"id": "SEN-A3", "ward": "W04", "lat": 25.443, "lng": 83.069,
     "role": "hotspot_a", "type": "low_cost", "name": "Rajiv Nagar School"},
    # --- Hotspot B: Industrial (Nehru Industrial W05) ---
    {"id": "SEN-B1", "ward": "W05", "lat": 25.424, "lng": 83.073,
     "role": "hotspot_b", "type": "low_cost", "name": "Nehru Ind Gate"},
    {"id": "SEN-B2", "ward": "W05", "lat": 25.427, "lng": 83.077,
     "role": "hotspot_b", "type": "low_cost", "name": "Nehru Ind Kiln Rd"},
    {"id": "SEN-B3", "ward": "W05", "lat": 25.422, "lng": 83.079,
     "role": "hotspot_b", "type": "low_cost", "name": "Nehru Ind South"},
    # --- Hotspot C: Construction (Subhash Marg W06) ---
    {"id": "SEN-C1", "ward": "W06", "lat": 25.459, "lng": 83.072,
     "role": "hotspot_c", "type": "low_cost", "name": "Subhash Marg NH Junction"},
    {"id": "SEN-C2", "ward": "W06", "lat": 25.462, "lng": 83.068,
     "role": "hotspot_c", "type": "low_cost", "name": "Subhash Marg Flyover"},
    # --- Drifting/faulty sensor (Patel Vihar W08) ---
    {"id": "SEN-D1", "ward": "W08", "lat": 25.450, "lng": 83.045,
     "role": "drift", "type": "low_cost", "name": "Patel Vihar Park (FAULTY)"},
    # --- Clean ward (Shivaji Nagar W01) ---
    {"id": "SEN-CLN", "ward": "W01", "lat": 25.474, "lng": 83.032,
     "role": "clean", "type": "low_cost", "name": "Shivaji Nagar Garden"},
    # --- Other normal sensors ---
    {"id": "SEN-06", "ward": "W02", "lat": 25.466, "lng": 83.053,
     "role": "normal", "type": "low_cost", "name": "Ambedkar Colony Main"},
    {"id": "SEN-07", "ward": "W03", "lat": 25.454, "lng": 83.042,
     "role": "normal", "type": "low_cost", "name": "Gandhi Chowk Market"},
    {"id": "SEN-08", "ward": "W07", "lat": 25.436, "lng": 83.037,
     "role": "normal", "type": "low_cost", "name": "Lohia Basti Center"},
    {"id": "SEN-09", "ward": "W08", "lat": 25.448, "lng": 83.052,
     "role": "normal", "type": "low_cost", "name": "Patel Vihar Market"},
    {"id": "SEN-10", "ward": "W09", "lat": 25.471, "lng": 83.063,
     "role": "normal", "type": "low_cost", "name": "Tilak Mohalla Temple"},
    {"id": "SEN-11", "ward": "W10", "lat": 25.432, "lng": 83.048,
     "role": "normal", "type": "low_cost", "name": "Sarojini Colony Gate"},
    {"id": "SEN-12", "ward": "W03", "lat": 25.457, "lng": 83.044,
     "role": "normal", "type": "low_cost", "name": "Gandhi Chowk North"},
    {"id": "SEN-13", "ward": "W09", "lat": 25.468, "lng": 83.060,
     "role": "normal", "type": "low_cost", "name": "Tilak Mohalla West"},
    # --- CPCB Official Stations (deliberately bland) ---
    {"id": "CPCB-01", "ward": "W08", "lat": 25.455, "lng": 83.050,
     "role": "cpcb", "type": "cpcb_official", "name": "CPCB Gangapur East Central"},
    {"id": "CPCB-02", "ward": "W04", "lat": 25.442, "lng": 83.058,
     "role": "cpcb", "type": "cpcb_official", "name": "CPCB Gangapur East East"},
]


# ============================================================
# SIGNAL FUNCTIONS
# ============================================================

def diurnal_base(hour):
    """Base PM2.5 diurnal pattern for Indian city (µg/m³)."""
    morning = 30 * math.exp(-0.5 * ((hour - 8.5) / 1.5) ** 2)
    evening = 25 * math.exp(-0.5 * ((hour - 20) / 2.0) ** 2)
    night_low = -15 * math.exp(-0.5 * ((hour - 3) / 2.0) ** 2)
    return 45 + morning + evening + night_low


def garbage_burn_signal(hour, day_index):
    """Hotspot A: garbage dump evening burning, 18:00–22:00."""
    rng = np.random.RandomState(SEED + day_index * 7)
    if rng.random() > 0.82:  # ~82% of evenings have burning
        return 0.0
    if not (17.0 <= hour <= 23.0):
        return 0.0
    peak = 280 * math.exp(-0.5 * ((hour - 19.5) / 1.3) ** 2)
    peak *= rng.uniform(0.7, 1.4)
    return max(0, peak)


def industrial_night_signal(hour, day_index):
    """Hotspot B: industrial cluster 23:00–04:00, weekdays only."""
    dt = START_DATE + timedelta(days=day_index)
    if dt.weekday() >= 5:  # Weekend — factories closed
        return 0.0
    # Map hour to continuous night axis
    h = hour if hour < 12 else hour - 24
    if not (-1 <= h <= 5):
        return 0.0
    rng = np.random.RandomState(SEED + day_index * 13)
    peak = 220 * math.exp(-0.5 * ((h - 1.5) / 1.4) ** 2)
    peak *= rng.uniform(0.75, 1.3)
    return max(0, peak)


def construction_dust_signal(hour, wind_dir, wind_speed):
    """Hotspot C: construction corridor, daytime, wind-direction dependent.
    Construction site is NE of sensors (~45°). Dust blows downwind.
    When wind comes FROM NE (dir ≈ 45°), dust reaches sensors to SW."""
    if not (7.5 <= hour <= 17.5):
        return 0.0
    # Work intensity peaks midday
    work = 1.0 - 0.3 * abs(hour - 12.5) / 5.0
    # Wind alignment (wind dir = direction wind comes FROM)
    alignment = math.cos(math.radians(wind_dir - 45))
    wind_factor = max(0, alignment) * min(wind_speed / 8.0, 1.5)
    return 100 * work * wind_factor


def drift_signal(day_index):
    """Drifting sensor: gradual upward drift + increasing noise."""
    if day_index < 5:
        return 0.0
    drift = (day_index - 5) * 7.5
    noise = np.random.normal(0, max(3, day_index * 1.2))
    return drift + noise


def cpcb_reading(hour, dow):
    """CPCB official station: deliberately bland city average, 50–95 range."""
    morning = 12 * math.exp(-0.5 * ((hour - 9) / 3) ** 2)
    evening = 10 * math.exp(-0.5 * ((hour - 20) / 3) ** 2)
    base = 58 + morning + evening
    if dow >= 5:
        base *= 0.92
    base += np.random.normal(0, 2.5)
    return max(35, min(base, 98))


# ============================================================
# WEATHER GENERATION
# ============================================================

def generate_weather():
    """Generate 30 days × 24 hours of IMD-style weather data."""
    rows = []
    for day in range(DAYS):
        dt = START_DATE + timedelta(days=day)
        # Base wind direction: predominantly NE in November (post-monsoon, ~45°)
        # with daily variation
        day_rng = np.random.RandomState(SEED + day * 31)
        base_wind_dir = 45 + day_rng.normal(0, 25)

        for hour in range(24):
            ts = dt + timedelta(hours=hour)
            # Temperature: November in UP, ~12°C night to ~30°C day
            temp = 21 + 9 * math.sin(math.pi * (hour - 6) / 12) if 6 <= hour <= 18 else \
                   15 + 3 * math.sin(math.pi * (hour + 6) / 12)
            temp += day_rng.normal(0, 1.5)

            # Humidity: higher at night, lower midday
            humidity = 70 - 25 * math.sin(math.pi * (hour - 6) / 12) if 6 <= hour <= 18 else \
                       75 + day_rng.normal(0, 5)
            humidity = max(30, min(95, humidity + day_rng.normal(0, 3)))

            # Wind speed: higher afternoon, calm at night
            wind_speed = 3 + 5 * max(0, math.sin(math.pi * (hour - 8) / 10))
            wind_speed += abs(day_rng.normal(0, 1.5))
            wind_speed = max(0.5, wind_speed)

            # Wind direction: base ± hourly jitter
            wind_dir = (base_wind_dir + np.random.normal(0, 15)) % 360

            rows.append({
                "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "date": ts.strftime("%Y-%m-%d"),
                "hour": hour,
                "temperature_c": round(temp, 1),
                "humidity_pct": round(humidity, 1),
                "wind_speed_kmh": round(wind_speed, 1),
                "wind_direction_deg": round(wind_dir, 1),
            })
    return rows


# ============================================================
# SENSOR READINGS GENERATION
# ============================================================

def generate_sensor_readings(weather_rows):
    """Generate 30 days × 96 intervals/day × 20 sensors of PM readings."""
    # Index weather by (day, hour) for quick lookup
    weather_idx = {}
    for w in weather_rows:
        dt = datetime.strptime(w["timestamp"], "%Y-%m-%d %H:%M:%S")
        weather_idx[(dt.day - START_DATE.day + (dt.month - START_DATE.month) * 30, dt.hour)] = w

    def get_weather(day_index, hour_int):
        return weather_idx.get((day_index, hour_int),
                               {"wind_speed_kmh": 5, "wind_direction_deg": 45,
                                "humidity_pct": 60, "temperature_c": 22})

    readings = []
    n_intervals = DAYS * 24 * (60 // INTERVAL_MIN)

    for sensor in SENSORS:
        sensor_rng = np.random.RandomState(SEED + hash(sensor["id"]) % 10000)

        for i in range(n_intervals):
            ts = START_DATE + timedelta(minutes=INTERVAL_MIN * i)
            hour = ts.hour + ts.minute / 60.0
            hour_int = ts.hour
            dow = ts.weekday()
            day_idx = (ts - START_DATE).days
            w = get_weather(day_idx, hour_int)

            if sensor["role"] == "cpcb":
                pm25 = cpcb_reading(hour, dow)
                pm10 = pm25 * sensor_rng.uniform(1.6, 1.9)
            else:
                # Base diurnal
                pm25 = diurnal_base(hour)

                # Weekend dip
                if dow >= 5:
                    pm25 *= 0.85

                # Weather influence
                hum = w["humidity_pct"]
                ws = w["wind_speed_kmh"]
                pm25 *= (1 + 0.15 * (hum - 55) / 40)
                pm25 *= (1 - 0.08 * ws / 10)

                # Clean ward gets lower base
                if sensor["role"] == "clean":
                    pm25 *= 0.6

                # Hotspot signals
                if sensor["role"] == "hotspot_a":
                    pm25 += garbage_burn_signal(hour, day_idx)
                elif sensor["role"] == "hotspot_b":
                    pm25 += industrial_night_signal(hour, day_idx)
                elif sensor["role"] == "hotspot_c":
                    pm25 += construction_dust_signal(hour, w["wind_direction_deg"], ws)
                elif sensor["role"] == "drift":
                    pm25 += drift_signal(day_idx)

                # Sensor noise
                pm25 += sensor_rng.normal(0, 4)
                pm25 = max(5, pm25)
                pm10 = pm25 * sensor_rng.uniform(1.5, 2.3)

            readings.append({
                "sensor_id": sensor["id"],
                "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "pm25": round(pm25, 1),
                "pm10": round(pm10, 1),
                "temperature_c": round(w["temperature_c"], 1),
                "humidity_pct": round(w["humidity_pct"], 1),
            })

    return readings


# ============================================================
# CITIZEN REPORT TEMPLATES
# ============================================================

GARBAGE_TEXTS = {
    "hindi": [
        "कचरे में आग लगा दी है, बहुत धुआं है",
        "यहाँ कचरा जल रहा है, साँस लेना मुश्किल है",
        "रात को कचरा जलाया जा रहा है, बच्चे बीमार पड़ रहे हैं",
        "नाले के पास कचरे का ढेर जल रहा है",
        "कूड़ा जलाने से बहुत बदबू और धुआं फैल रहा है",
        "हर शाम कचरा जलाते हैं, प्रदूषण बहुत बढ़ गया है",
    ],
    "english": [
        "Garbage burning near the dump, thick smoke everywhere",
        "Waste burning with heavy black smoke, children coughing",
        "Someone set fire to the garbage pile again tonight",
        "Smoke from burning garbage dump visible from 500m away",
    ],
    "hinglish": [
        "Garbage dump pe aag lagi hai, smoke bahut zyada hai",
        "Kachre mein fire hai, bachche cough kar rahe hain",
        "Nale ke paas garbage jal raha, bahut pollution",
        "Roz evening ko kachra jalate hain yahan, fed up",
    ],
}

CONSTRUCTION_TEXTS = {
    "hindi": [
        "सड़क बनने की वजह से बहुत धूल है",
        "हाइवे के काम से इतनी धूल उड़ रही है कि कुछ दिखता नहीं",
        "construction की वजह से पूरा area धूल-धूल हो गया है",
        "बच्चों के स्कूल में धूल भर जाती है रोज़",
    ],
    "english": [
        "Dust everywhere from highway construction, visibility very low",
        "Construction dust so bad can't keep windows open",
        "Heavy earthmoving causing dust clouds across the road",
    ],
    "hinglish": [
        "Construction dust bohot zyada hai, saans nahi le sakte",
        "Highway ka kaam chal raha, dhool hi dhool hai",
        "Flyover construction se itni dust hai ki mask bhi kaam nahi karta",
    ],
}

VEHICLE_TEXTS = {
    "hindi": [
        "ट्रैफिक इतना है कि सड़क पर खड़े होना मुश्किल",
        "ट्रक और बसों का धुआं बहुत ज्यादा है",
    ],
    "english": [
        "Heavy traffic congestion, exhaust fumes unbearable",
        "Trucks idling at the crossing, black smoke from exhausts",
    ],
    "hinglish": [
        "Traffic jam hai aur trucks ka smoke bahut hai",
    ],
}

FOG_TEXTS = {
    "hindi": [
        "सुबह से बहुत smog है, सांस लेने में तकलीफ",
        "कोहरे जैसा धुआं छाया हुआ है, pollution bahut bad",
    ],
    "english": [
        "Thick smog since early morning, can barely see across the road",
        "Dense smog-like haze, is this pollution or fog?",
    ],
    "hinglish": [
        "Morning mein smog bahut dense hai, sab kuch white",
        "Subah se fog jaisi haze hai, pollution laga mujhe",
    ],
}

OUT_OF_SCOPE_TEXTS = [
    "Traffic noise is unbearable, horns all night",
    "Stray dogs problem in our colony, please help",
    "Streetlight broken for 3 weeks, very dark at night",
    "Water pipeline leaking near ward office",
    "Open drain stinking badly, mosquitoes breeding",
]


# ============================================================
# CITIZEN REPORTS GENERATION
# ============================================================

def generate_citizen_reports():
    """Generate 260 synthetic citizen reports with planted patterns."""
    reports = []
    rid = 1

    def make_report(rtype, lat, lng, ward, timestamp, text, lang, image=None,
                    ground_truth="unknown", is_duplicate=False, is_fog_trap=False,
                    is_out_of_scope=False):
        nonlocal rid
        r = {
            "id": f"RPT-{rid:03d}",
            "type": rtype,
            "lat": round(lat, 5),
            "lng": round(lng, 5),
            "ward": ward,
            "timestamp": timestamp.strftime("%Y-%m-%dT%H:%M:%S"),
            "text": text,
            "language": lang,
            "image": image,
            "ground_truth": ground_truth,
            "is_duplicate": is_duplicate,
            "is_fog_trap": is_fog_trap,
            "is_out_of_scope": is_out_of_scope,
        }
        rid += 1
        return r

    rng = np.random.RandomState(SEED + 100)
    hotspot_a = next(w for w in WARDS if w["id"] == "W04")
    hotspot_c = next(w for w in WARDS if w["id"] == "W06")

    # --- HOTSPOT A: Garbage burning (~80 reports, evening, clustered) ---
    images_garbage = ["garbage_burning_1.jpg", "garbage_burning_2.jpg", "garbage_burning_3.jpg"]
    for i in range(80):
        day = rng.randint(0, DAYS)
        hour = rng.choice([18, 19, 20, 21, 22])
        minute = rng.randint(0, 59)
        ts = START_DATE + timedelta(days=int(day), hours=int(hour), minutes=int(minute))
        lat = hotspot_a["centroid"][0] + rng.normal(0, 0.003)
        lng = hotspot_a["centroid"][1] + rng.normal(0, 0.003)

        if rng.random() < 0.6:  # 60% photo
            lang = rng.choice(["hindi", "english", "hinglish"])
            texts = GARBAGE_TEXTS[lang]
            text = rng.choice(texts)
            img = rng.choice(images_garbage)
            reports.append(make_report("photo", lat, lng, "W04", ts, text, lang,
                                       image=img, ground_truth="garbage_burning"))
        else:
            rtype = rng.choice(["text", "voice-transcript"])
            lang = rng.choice(["hindi", "english", "hinglish"])
            texts = GARBAGE_TEXTS[lang]
            text = rng.choice(texts)
            reports.append(make_report(rtype, lat, lng, "W04", ts, text, lang,
                                       ground_truth="garbage_burning"))

    # --- HOTSPOT C: Construction dust (~60 reports, daytime) ---
    images_construction = ["construction_dust_1.jpg", "construction_dust_2.jpg"]
    for i in range(60):
        day = rng.randint(0, DAYS)
        hour = rng.choice([8, 9, 10, 11, 12, 13, 14, 15, 16])
        minute = rng.randint(0, 59)
        ts = START_DATE + timedelta(days=int(day), hours=int(hour), minutes=int(minute))
        lat = hotspot_c["centroid"][0] + rng.normal(0, 0.003)
        lng = hotspot_c["centroid"][1] + rng.normal(0, 0.003)

        if rng.random() < 0.5:
            lang = rng.choice(["hindi", "english", "hinglish"])
            texts = CONSTRUCTION_TEXTS[lang]
            text = rng.choice(texts)
            img = rng.choice(images_construction)
            reports.append(make_report("photo", lat, lng, "W06", ts, text, lang,
                                       image=img, ground_truth="construction_dust"))
        else:
            rtype = rng.choice(["text", "voice-transcript"])
            lang = rng.choice(["hindi", "english", "hinglish"])
            texts = CONSTRUCTION_TEXTS[lang]
            text = rng.choice(texts)
            reports.append(make_report(rtype, lat, lng, "W06", ts, text, lang,
                                       ground_truth="construction_dust"))

    # --- General vehicle/traffic reports (~40, scattered) ---
    images_vehicle = ["vehicle_congestion_1.jpg", "vehicle_congestion_2.jpg"]
    for ward in ["W03", "W08", "W02", "W09"]:
        w = next(wd for wd in WARDS if wd["id"] == ward)
        for _ in range(10):
            day = rng.randint(0, DAYS)
            hour = rng.choice([8, 9, 17, 18, 19])
            ts = START_DATE + timedelta(days=int(day), hours=int(hour),
                                        minutes=int(rng.randint(0, 59)))
            lat = w["centroid"][0] + rng.normal(0, 0.004)
            lng = w["centroid"][1] + rng.normal(0, 0.004)
            lang = rng.choice(["hindi", "english", "hinglish"])
            texts = VEHICLE_TEXTS[lang]
            text = rng.choice(texts)
            rtype = rng.choice(["photo", "text"])
            img = rng.choice(images_vehicle) if rtype == "photo" else None
            reports.append(make_report(rtype, lat, lng, ward, ts, text, lang,
                                       image=img, ground_truth="vehicular"))

    # --- Scattered general complaints (~65 to reach 260 total) ---
    for _ in range(65):
        ward = rng.choice(["W01", "W02", "W07", "W08", "W10"])
        w = next(wd for wd in WARDS if wd["id"] == ward)
        day = rng.randint(0, DAYS)
        hour = rng.randint(6, 22)
        ts = START_DATE + timedelta(days=int(day), hours=int(hour),
                                    minutes=int(rng.randint(0, 59)))
        lat = w["centroid"][0] + rng.normal(0, 0.004)
        lng = w["centroid"][1] + rng.normal(0, 0.004)
        lang = rng.choice(["hindi", "english", "hinglish"])
        texts = GARBAGE_TEXTS[lang]  # Mix of garbage/construction
        text = rng.choice(texts)
        rtype = rng.choice(["text", "voice-transcript"])
        reports.append(make_report(rtype, lat, lng, ward, ts, text, lang,
                                   ground_truth="garbage_burning"))

    # --- 8 near-duplicates (4 pairs): same loc, ~2min apart ---
    dup_base_indices = rng.choice(len(reports), 4, replace=False)
    for idx in dup_base_indices:
        base = reports[idx]
        ts = datetime.strptime(base["timestamp"], "%Y-%m-%dT%H:%M:%S")
        dup = make_report(
            base["type"],
            base["lat"] + rng.normal(0, 0.0002),
            base["lng"] + rng.normal(0, 0.0002),
            base["ward"],
            ts + timedelta(minutes=int(rng.randint(1, 4))),
            base["text"],
            base["language"],
            image=base["image"],
            ground_truth=base["ground_truth"],
            is_duplicate=True,
        )
        reports.append(dup)

    # --- 6 FOG trap photos (winter morning, misreported as smog) ---
    fog_images = ["fog_morning_1.jpg", "fog_morning_2.jpg"]
    for i in range(6):
        ward = rng.choice(["W01", "W02", "W09"])
        w = next(wd for wd in WARDS if wd["id"] == ward)
        day = rng.choice([5, 8, 12, 18, 22, 26])
        ts = START_DATE + timedelta(days=int(day), hours=int(rng.choice([6, 7, 8])),
                                    minutes=int(rng.randint(0, 30)))
        lat = w["centroid"][0] + rng.normal(0, 0.003)
        lng = w["centroid"][1] + rng.normal(0, 0.003)
        lang = rng.choice(["hindi", "english", "hinglish"])
        texts = FOG_TEXTS[lang]
        text = rng.choice(texts)
        reports.append(make_report("photo", lat, lng, ward, ts, text, lang,
                                   image=rng.choice(fog_images),
                                   ground_truth="fog_or_cloud",
                                   is_fog_trap=True))

    # --- 5 out-of-scope reports ---
    for i in range(5):
        ward = rng.choice(["W01", "W03", "W07", "W10"])
        w = next(wd for wd in WARDS if wd["id"] == ward)
        day = rng.randint(0, DAYS)
        ts = START_DATE + timedelta(days=int(day), hours=int(rng.randint(8, 20)),
                                    minutes=int(rng.randint(0, 59)))
        lat = w["centroid"][0] + rng.normal(0, 0.003)
        lng = w["centroid"][1] + rng.normal(0, 0.003)
        text = OUT_OF_SCOPE_TEXTS[i]
        reports.append(make_report("text", lat, lng, ward, ts, text, "english",
                                   ground_truth="not_pollution",
                                   is_out_of_scope=True))

    # *** NO reports near Hotspot B (Nehru Industrial W05) ***
    # This is intentional — proves sensor+satellite fusion detects what citizens can't see

    # Sort by timestamp
    reports.sort(key=lambda r: r["timestamp"])
    return reports


# ============================================================
# IMAGE GENERATION
# ============================================================

def _create_scene_image(filepath, bg_top, bg_bottom, blobs, w=640, h=480):
    """Create a simple scene image with gradient background and colored blobs."""
    img = np.zeros((h, w, 3), dtype=np.float64)

    # Vertical gradient
    for c in range(3):
        img[:, :, c] = np.linspace(bg_top[c], bg_bottom[c], h).reshape(-1, 1)

    # Add blobs
    Y, X = np.ogrid[:h, :w]
    for blob in blobs:
        cx, cy, radius, color, alpha = blob
        dist = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)
        mask = np.clip(1 - dist / radius, 0, 1) * alpha
        for c in range(3):
            img[:, :, c] = img[:, :, c] * (1 - mask) + color[c] * mask

    # Add grain noise
    noise = np.random.normal(0, 8, img.shape)
    img = np.clip(img + noise, 0, 255).astype(np.uint8)

    Image.fromarray(img).save(str(filepath), quality=85)


def generate_images():
    """Generate 12 placeholder scene images."""
    if not HAS_PIL:
        print("WARNING: Pillow not installed — skipping image generation")
        return

    img_dir = DATA / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    # 1-3: Garbage burning — dark scene, orange fire, dark smoke
    for i in range(1, 4):
        np.random.seed(SEED + i)
        blobs = []
        # Fire at bottom
        for _ in range(6):
            cx = 320 + np.random.randint(-120, 120)
            cy = 380 + np.random.randint(-30, 40)
            r = 60 + np.random.randint(0, 50)
            blobs.append((cx, cy, r, [255, 100 + np.random.randint(0, 60), 20], 0.7))
        # Dark smoke above
        for _ in range(8):
            cx = 320 + np.random.randint(-160, 160)
            cy = 80 + np.random.randint(0, 250)
            r = 50 + np.random.randint(0, 80)
            blobs.append((cx, cy, r, [30, 25, 20], 0.5))
        _create_scene_image(img_dir / f"garbage_burning_{i}.jpg",
                            [50, 40, 35], [25, 18, 10], blobs)

    # 4-5: Construction dust — brown/tan haze
    for i in range(1, 3):
        np.random.seed(SEED + 10 + i)
        blobs = []
        for _ in range(12):
            cx = np.random.randint(50, 590)
            cy = np.random.randint(100, 450)
            r = 80 + np.random.randint(0, 100)
            blobs.append((cx, cy, r, [180, 150, 100], 0.4))
        # Ground/road at bottom
        for _ in range(3):
            cx = np.random.randint(100, 540)
            cy = 440 + np.random.randint(0, 30)
            r = 150
            blobs.append((cx, cy, r, [120, 100, 70], 0.5))
        _create_scene_image(img_dir / f"construction_dust_{i}.jpg",
                            [160, 140, 110], [100, 85, 60], blobs)

    # 6-7: Industrial smoke — gray with dark plumes
    for i in range(1, 3):
        np.random.seed(SEED + 20 + i)
        blobs = []
        # Chimney stacks
        blobs.append((250 + i * 80, 350, 25, [80, 80, 80], 0.8))
        blobs.append((350 + i * 40, 360, 20, [70, 70, 70], 0.8))
        # Dark smoke plumes rising
        for _ in range(10):
            cx = 280 + np.random.randint(-80, 120)
            cy = 50 + np.random.randint(0, 280)
            r = 60 + np.random.randint(0, 70)
            g = 40 + np.random.randint(0, 30)
            blobs.append((cx, cy, r, [g, g, g + 5], 0.45))
        _create_scene_image(img_dir / f"industrial_smoke_{i}.jpg",
                            [100, 100, 105], [60, 58, 55], blobs)

    # 8-9: Vehicle congestion — hazy road
    for i in range(1, 3):
        np.random.seed(SEED + 30 + i)
        blobs = []
        # Road at bottom
        blobs.append((320, 420, 250, [60, 60, 60], 0.4))
        # Vehicle shapes (rectangles approximated as wide blobs)
        for _ in range(6):
            cx = np.random.randint(100, 540)
            cy = 350 + np.random.randint(0, 80)
            blobs.append((cx, cy, 25, [50 + np.random.randint(0, 40),
                                        30, 30], 0.6))
        # Exhaust haze
        for _ in range(8):
            cx = np.random.randint(100, 540)
            cy = 200 + np.random.randint(0, 200)
            r = 80 + np.random.randint(0, 60)
            blobs.append((cx, cy, r, [130, 120, 115], 0.3))
        _create_scene_image(img_dir / f"vehicle_congestion_{i}.jpg",
                            [140, 135, 130], [80, 75, 70], blobs)

    # 10-11: FOG / morning mist (THE TRAP — looks like smog but is fog)
    for i in range(1, 3):
        np.random.seed(SEED + 40 + i)
        blobs = []
        # Dense uniform white/gray mist
        for _ in range(20):
            cx = np.random.randint(0, 640)
            cy = np.random.randint(0, 480)
            r = 120 + np.random.randint(0, 100)
            white = 200 + np.random.randint(0, 40)
            blobs.append((cx, cy, r, [white, white, white + 5], 0.3))
        _create_scene_image(img_dir / f"fog_morning_{i}.jpg",
                            [210, 215, 220], [180, 185, 195], blobs)

    # 12: Clean sky
    np.random.seed(SEED + 50)
    blobs = []
    # A couple of white clouds
    for _ in range(3):
        cx = np.random.randint(100, 540)
        cy = np.random.randint(50, 200)
        r = 60 + np.random.randint(0, 40)
        blobs.append((cx, cy, r, [250, 250, 255], 0.4))
    _create_scene_image(img_dir / "clean_sky_1.jpg",
                        [70, 130, 210], [140, 190, 240], blobs)

    print(f"  Generated 12 images in {img_dir}")


# ============================================================
# SATELLITE OVERLAY GENERATION
# ============================================================

def generate_satellite_overlays():
    """Generate 4 AOD heatmap overlay PNGs (semi-transparent, map-aligned)."""
    if not HAS_PIL:
        print("WARNING: Pillow not installed — skipping satellite overlays")
        return

    sat_dir = DATA / "satellite"
    sat_dir.mkdir(parents=True, exist_ok=True)

    # Grid covering city bounds
    grid_h, grid_w = 80, 80  # ~100m per pixel

    def lat_to_y(lat):
        return int((LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * grid_h)

    def lng_to_x(lng):
        return int((lng - LNG_MIN) / (LNG_MAX - LNG_MIN) * grid_w)

    hotspot_a_yx = (lat_to_y(25.440), lng_to_x(83.065))
    hotspot_b_yx = (lat_to_y(25.425), lng_to_x(83.075))
    hotspot_c_yx = (lat_to_y(25.460), lng_to_x(83.070))

    def make_aod_grid(hotspot_intensities):
        """Create AOD grid with Gaussian hotspots."""
        grid = np.full((grid_h, grid_w), 0.15)  # Base AOD
        Y, X = np.ogrid[:grid_h, :grid_w]
        for (cy, cx), intensity, sigma in hotspot_intensities:
            gauss = intensity * np.exp(-((Y - cy) ** 2 + (X - cx) ** 2) / (2 * sigma ** 2))
            grid += gauss
        grid += np.random.normal(0, 0.02, grid.shape)
        return np.clip(grid, 0, 1)

    def aod_to_rgba(grid):
        """Convert AOD values to RGBA image (blue→green→yellow→red, semi-transparent)."""
        h, w = grid.shape
        rgba = np.zeros((h, w, 4), dtype=np.uint8)
        for y in range(h):
            for x in range(w):
                v = grid[y, x]
                if v < 0.25:
                    r, g, b = 0, int(v / 0.25 * 100), int(200 - v / 0.25 * 100)
                elif v < 0.5:
                    t = (v - 0.25) / 0.25
                    r, g, b = int(t * 200), int(100 + t * 155), 0
                elif v < 0.75:
                    t = (v - 0.5) / 0.25
                    r, g, b = int(200 + t * 55), int(255 - t * 155), 0
                else:
                    t = (v - 0.75) / 0.25
                    r, g, b = 255, int(100 - t * 100), 0
                alpha = int(min(v * 300, 180))
                rgba[y, x] = [r, g, b, alpha]
        return rgba

    # Upscale for display
    def upscale(rgba, factor=8):
        h, w = rgba.shape[:2]
        big = np.zeros((h * factor, w * factor, 4), dtype=np.uint8)
        for y in range(h):
            for x in range(w):
                big[y * factor:(y + 1) * factor, x * factor:(x + 1) * factor] = rgba[y, x]
        return big

    overlays = {
        "aod_day_composite.png": [
            (hotspot_c_yx, 0.6, 6),   # Construction dust visible by day
            (hotspot_a_yx, 0.25, 5),   # Some garbage residue
        ],
        "aod_night_composite.png": [
            (hotspot_b_yx, 0.85, 7),   # Industrial GLOWS at night
            (hotspot_a_yx, 0.5, 5),    # Evening garbage burn residue
        ],
        "aod_evening.png": [
            (hotspot_a_yx, 0.75, 6),   # Garbage burning peak
            (hotspot_b_yx, 0.3, 6),    # Industrial starting up
            (hotspot_c_yx, 0.15, 5),   # Construction winding down
        ],
        "aod_weekly_average.png": [
            (hotspot_a_yx, 0.45, 7),   # All three show in weekly avg
            (hotspot_b_yx, 0.55, 7),
            (hotspot_c_yx, 0.35, 6),
        ],
    }

    bounds_meta = {
        "lat_min": LAT_MIN, "lat_max": LAT_MAX,
        "lng_min": LNG_MIN, "lng_max": LNG_MAX,
        "grid_height": grid_h, "grid_width": grid_w,
    }

    for filename, hotspots in overlays.items():
        grid = make_aod_grid(hotspots)
        rgba = aod_to_rgba(grid)
        rgba_big = upscale(rgba, factor=8)
        img = Image.fromarray(rgba_big, 'RGBA')
        # Apply slight blur for smoother look
        img = img.filter(ImageFilter.GaussianBlur(radius=3))
        img.save(str(sat_dir / filename))

    # Save bounds metadata
    with open(sat_dir / "bounds.json", "w") as f:
        json.dump(bounds_meta, f, indent=2)

    print(f"  Generated 4 satellite overlays + bounds.json in {sat_dir}")


# ============================================================
# MAIN
# ============================================================

def main():
    print("=" * 60)
    print("VayuDrishti — Synthetic Data Generator")
    print("City: Gangapur East (fictional, eastern UP style)")
    print(f"Period: {START_DATE.strftime('%Y-%m-%d')} to "
          f"{(START_DATE + timedelta(days=DAYS)).strftime('%Y-%m-%d')}")
    print("=" * 60)

    DATA.mkdir(parents=True, exist_ok=True)

    # 1. Wards
    print("\n[1/7] Generating wards.json...")
    wards_out = []
    for w in WARDS:
        wards_out.append({
            **w,
            "polygon": ward_polygon(w["centroid"]),
        })
    with open(DATA / "wards.json", "w", encoding="utf-8") as f:
        json.dump(wards_out, f, indent=2, ensure_ascii=False)
    print(f"  {len(wards_out)} wards")

    # 2. Sensors
    print("\n[2/7] Generating sensors.json...")
    with open(DATA / "sensors.json", "w", encoding="utf-8") as f:
        json.dump(SENSORS, f, indent=2, ensure_ascii=False)
    print(f"  {len(SENSORS)} sensors ({sum(1 for s in SENSORS if s['type']=='low_cost')} low-cost + "
          f"{sum(1 for s in SENSORS if s['type']=='cpcb_official')} CPCB)")

    # 3. Weather
    print("\n[3/7] Generating weather.csv...")
    weather = generate_weather()
    with open(DATA / "weather.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=weather[0].keys())
        writer.writeheader()
        writer.writerows(weather)
    print(f"  {len(weather)} hourly records")

    # 4. Sensor readings
    print("\n[4/7] Generating sensor_readings.csv (this takes a moment)...")
    readings = generate_sensor_readings(weather)
    with open(DATA / "sensor_readings.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=readings[0].keys())
        writer.writeheader()
        writer.writerows(readings)
    print(f"  {len(readings)} readings ({len(SENSORS)} sensors × "
          f"{DAYS * 24 * (60 // INTERVAL_MIN)} intervals)")

    # Verify planted signals
    hotspot_a_max = max(r["pm25"] for r in readings if r["sensor_id"] == "SEN-A1")
    hotspot_b_max = max(r["pm25"] for r in readings if r["sensor_id"] == "SEN-B1")
    cpcb_max = max(r["pm25"] for r in readings if r["sensor_id"] == "CPCB-01")
    print(f"  Signal check: Hotspot A peak={hotspot_a_max:.0f}, "
          f"Hotspot B peak={hotspot_b_max:.0f}, CPCB max={cpcb_max:.0f}")

    # 5. Citizen reports
    print("\n[5/7] Generating citizen_reports.json...")
    reports = generate_citizen_reports()
    with open(DATA / "citizen_reports.json", "w", encoding="utf-8") as f:
        json.dump(reports, f, indent=2, ensure_ascii=False)
    n_photo = sum(1 for r in reports if r["type"] == "photo")
    n_dup = sum(1 for r in reports if r["is_duplicate"])
    n_fog = sum(1 for r in reports if r["is_fog_trap"])
    n_oos = sum(1 for r in reports if r["is_out_of_scope"])
    n_w05 = sum(1 for r in reports if r["ward"] == "W05")
    print(f"  {len(reports)} reports: {n_photo} photos, {n_dup} duplicates, "
          f"{n_fog} fog traps, {n_oos} out-of-scope")
    print(f"  Reports near Hotspot B (W05): {n_w05} (should be 0)")

    # 6. Images
    print("\n[6/7] Generating placeholder images...")
    generate_images()

    # 7. Satellite overlays
    print("\n[7/7] Generating satellite overlays...")
    generate_satellite_overlays()

    print("\n" + "=" * 60)
    print("Data generation complete!")
    print(f"Output directory: {DATA}")
    print("=" * 60)


if __name__ == "__main__":
    main()
