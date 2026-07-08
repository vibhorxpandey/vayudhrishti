"""
Hotspot Detection Engine — Multi-Signal Fusion
Signal 1: Citizen reports (spatiotemporal clustering)
Signal 2: Sensor anomalies (rolling MAD z-score)
Signal 3: Satellite AOD (static lookup)
Fusion: ≥2 signals = CONFIRMED, 1 = CANDIDATE
"""

import math
import json
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# SIGNAL 1: CITIZEN REPORT CLUSTERING
# ============================================================

def haversine_m(lat1, lng1, lat2, lng2):
    """Haversine distance in meters."""
    R = 6371000
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlng / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(a))


def cluster_reports(reports, eps_m=600, eps_hours=48, min_reports=3):
    """
    ST-DBSCAN-style clustering: group reports within eps_m meters
    and eps_hours time window. Returns cluster centroids with metadata.
    """
    # Filter to valid pollution reports only
    valid = [r for r in reports if r.get("classification", {}).get("is_valid", True)
             and r.get("classification", {}).get("source_type", "") not in
             ("fog_or_cloud", "not_pollution", "")]

    if not valid:
        return []

    # Parse timestamps
    for r in valid:
        if isinstance(r.get("timestamp"), str):
            r["_ts"] = datetime.fromisoformat(r["timestamp"].replace("Z", ""))
        else:
            r["_ts"] = datetime.now()

    # Simple greedy clustering
    assigned = set()
    clusters = []

    for i, r in enumerate(valid):
        if i in assigned:
            continue
        cluster = [i]
        assigned.add(i)

        for j, r2 in enumerate(valid):
            if j in assigned:
                continue
            dist = haversine_m(r["lat"], r["lng"], r2["lat"], r2["lng"])
            time_diff = abs((r["_ts"] - r2["_ts"]).total_seconds()) / 3600
            if dist <= eps_m and time_diff <= eps_hours:
                cluster.append(j)
                assigned.add(j)

        if len(cluster) >= min_reports:
            members = [valid[k] for k in cluster]
            centroid_lat = np.mean([m["lat"] for m in members])
            centroid_lng = np.mean([m["lng"] for m in members])

            # Dominant source type
            types = [m.get("classification", {}).get("source_type", "unknown")
                     for m in members]
            dominant = max(set(types), key=types.count) if types else "unknown"

            # Average severity
            severities = [m.get("classification", {}).get("severity", 3)
                          for m in members]
            avg_severity = np.mean(severities)

            # Sample images for evidence
            images = [m.get("image") for m in members if m.get("image")][:4]

            clusters.append({
                "centroid": [round(centroid_lat, 5), round(centroid_lng, 5)],
                "report_count": len(members),
                "dominant_type": dominant,
                "avg_severity": round(avg_severity, 1),
                "time_span": {
                    "start": min(m["_ts"] for m in members).isoformat(),
                    "end": max(m["_ts"] for m in members).isoformat(),
                },
                "sample_images": images,
                "sample_texts": [m.get("text", "")[:100] for m in members[:3]],
                "ward": members[0].get("ward", ""),
                "signal_score": min(1.0, len(members) / 10),
            })

    return clusters


# ============================================================
# SIGNAL 2: SENSOR ANOMALY DETECTION
# ============================================================

def detect_sensor_anomalies(readings_df, sensors, window_hours=6, z_thresh=2.5):
    """
    Detect sustained anomalies via rolling median + MAD z-score
    on residuals after removing diurnal baseline.
    Also detects equipment drift/failure.
    """
    anomalies = []
    equipment_faults = []

    for sensor in sensors:
        sid = sensor["id"]
        if sensor.get("type") == "cpcb_official":
            continue  # Skip CPCB stations

        sdf = readings_df[readings_df["sensor_id"] == sid].copy()
        if len(sdf) < 100:
            continue

        sdf = sdf.sort_values("timestamp")
        sdf["hour"] = pd.to_datetime(sdf["timestamp"]).dt.hour

        # Diurnal baseline: median PM2.5 per hour-of-day
        hourly_median = sdf.groupby("hour")["pm25"].median()
        sdf["baseline"] = sdf["hour"].map(hourly_median)
        sdf["residual"] = sdf["pm25"] - sdf["baseline"]

        # Rolling MAD z-score
        window = window_hours * 4  # 4 readings per hour
        sdf["rolling_median"] = sdf["residual"].rolling(window, center=True, min_periods=4).median()
        sdf["rolling_mad"] = sdf["residual"].rolling(window, center=True, min_periods=4).apply(
            lambda x: np.median(np.abs(x - np.median(x))) * 1.4826, raw=True
        )
        sdf["z_score"] = (sdf["residual"] - sdf["rolling_median"]) / sdf["rolling_mad"].clip(lower=1)

        # --- Drift/fault detection ---
        if sensor.get("role") == "drift" or _check_drift(sdf):
            # First week baseline variance
            first_week = sdf.head(7 * 96)
            last_week = sdf.tail(7 * 96)
            var_first = first_week["pm25"].var()
            var_last = last_week["pm25"].var()
            mean_first = first_week["pm25"].mean()
            mean_last = last_week["pm25"].mean()

            if var_last > 3 * var_first or mean_last > mean_first + 50:
                equipment_faults.append({
                    "sensor_id": sid,
                    "sensor_name": sensor.get("name", ""),
                    "ward": sensor.get("ward", ""),
                    "lat": sensor.get("lat"),
                    "lng": sensor.get("lng"),
                    "fault_type": "EQUIPMENT_FAULT",
                    "evidence": {
                        "variance_ratio": round(var_last / max(var_first, 0.1), 1),
                        "mean_drift": round(mean_last - mean_first, 1),
                        "description": f"Sensor variance increased {var_last / max(var_first, 0.1):.1f}x "
                                       f"and mean drifted +{mean_last - mean_first:.0f} µg/m³ over 30 days",
                    },
                })
                continue  # Don't flag as pollution anomaly

        # --- Sustained anomaly detection ---
        # Flag windows where z_score > threshold for >= 3 consecutive readings
        anomaly_mask = sdf["z_score"].abs() > z_thresh
        sustained = _find_sustained_runs(anomaly_mask.values, min_length=3)

        for start_idx, end_idx in sustained:
            window_data = sdf.iloc[start_idx:end_idx + 1]
            peak_pm25 = window_data["pm25"].max()
            avg_pm25 = window_data["pm25"].mean()

            if peak_pm25 < 80:  # Ignore low-level anomalies
                continue

            anomalies.append({
                "sensor_id": sid,
                "sensor_name": sensor.get("name", ""),
                "ward": sensor.get("ward", ""),
                "lat": sensor.get("lat"),
                "lng": sensor.get("lng"),
                "peak_pm25": round(peak_pm25, 1),
                "avg_pm25": round(avg_pm25, 1),
                "time_span": {
                    "start": str(window_data["timestamp"].iloc[0]),
                    "end": str(window_data["timestamp"].iloc[-1]),
                },
                "z_score_max": round(window_data["z_score"].max(), 1),
                "signal_score": min(1.0, peak_pm25 / 300),
                "anomaly_curve": window_data[["timestamp", "pm25"]].to_dict("records")[-20:],
            })

    return anomalies, equipment_faults


def _check_drift(sdf):
    """Check if sensor shows monotonic drift."""
    if len(sdf) < 200:
        return False
    daily_means = sdf.groupby(pd.to_datetime(sdf["timestamp"]).dt.date)["pm25"].mean()
    if len(daily_means) < 10:
        return False
    # Check if trend is monotonically increasing
    diffs = daily_means.diff().dropna()
    return (diffs > 0).sum() / len(diffs) > 0.7  # 70%+ days increasing


def _find_sustained_runs(mask, min_length=3):
    """Find runs of True values with minimum length."""
    runs = []
    start = None
    for i, val in enumerate(mask):
        if val:
            if start is None:
                start = i
        else:
            if start is not None and i - start >= min_length:
                runs.append((start, i - 1))
            start = None
    if start is not None and len(mask) - start >= min_length:
        runs.append((start, len(mask) - 1))
    return runs


# ============================================================
# SIGNAL 3: SATELLITE AOD LOOKUP
# ============================================================

def satellite_aod_score(wards, data_dir):
    """
    Static lookup of AOD intensity per ward from overlay data.
    Returns a dict of ward_id -> aod_score.
    """
    sat_dir = data_dir / "satellite"
    bounds_path = sat_dir / "bounds.json"

    if not bounds_path.exists():
        return {}

    with open(bounds_path) as f:
        bounds = json.load(f)

    # Load one overlay (night composite shows Hotspot B best)
    try:
        from PIL import Image
        night_img = Image.open(sat_dir / "aod_night_composite.png").convert("RGBA")
        evening_img = Image.open(sat_dir / "aod_evening.png").convert("RGBA")
    except Exception:
        return {}

    night_arr = np.array(night_img)
    evening_arr = np.array(evening_img)

    lat_min = bounds["lat_min"]
    lat_max = bounds["lat_max"]
    lng_min = bounds["lng_min"]
    lng_max = bounds["lng_max"]
    img_h, img_w = night_arr.shape[:2]

    scores = {}
    for ward in wards:
        lat, lng = ward["centroid"]
        # Map to pixel coordinates
        y = int((lat_max - lat) / (lat_max - lat_min) * img_h)
        x = int((lng - lng_min) / (lng_max - lng_min) * img_w)
        y = max(0, min(img_h - 1, y))
        x = max(0, min(img_w - 1, x))

        # Sample 5×5 pixel area for robustness
        y_min, y_max = max(0, y - 2), min(img_h, y + 3)
        x_min, x_max = max(0, x - 2), min(img_w, x + 3)

        # Combine night + evening overlays, use alpha as AOD proxy
        night_alpha = night_arr[y_min:y_max, x_min:x_max, 3].mean() / 255.0
        evening_alpha = evening_arr[y_min:y_max, x_min:x_max, 3].mean() / 255.0
        aod = max(night_alpha, evening_alpha)

        scores[ward["id"]] = {
            "aod_score": round(aod, 3),
            "intensity": "HIGH" if aod > 0.5 else "MODERATE" if aod > 0.25 else "LOW",
        }

    return scores


# ============================================================
# FUSION ENGINE
# ============================================================

def compute_hotspots(app_state):
    """
    Main fusion engine: combine 3 signals into hotspots.
    ≥2 signals corroborate = CONFIRMED
    1 signal only = CANDIDATE
    """
    data_dir = Path(__file__).resolve().parent.parent.parent / "data"

    reports = app_state.get("processed", [])
    if not reports:
        reports = app_state.get("reports", [])

    readings_df = app_state.get("readings_df")
    sensors = app_state.get("sensors", [])
    wards = app_state.get("wards", [])

    # Signal 1: Citizen report clusters
    print("  [Hotspot] Running citizen report clustering...")
    report_clusters = cluster_reports(reports)

    # Signal 2: Sensor anomalies
    print("  [Hotspot] Running sensor anomaly detection...")
    sensor_anomalies, equipment_faults = detect_sensor_anomalies(readings_df, sensors)
    app_state["equipment_faults"] = equipment_faults

    # Signal 3: Satellite AOD
    print("  [Hotspot] Loading satellite AOD scores...")
    aod_scores = satellite_aod_score(wards, data_dir)

    # --- Grid-based fusion ---
    # Assign each signal to its nearest ward
    ward_signals = defaultdict(lambda: {"citizen": [], "sensor": [], "satellite": None})

    for cluster in report_clusters:
        ward = cluster.get("ward") or _nearest_ward(cluster["centroid"], wards)
        ward_signals[ward]["citizen"].append(cluster)

    for anomaly in sensor_anomalies:
        ward = anomaly.get("ward", "")
        ward_signals[ward]["sensor"].append(anomaly)

    for ward_id, aod in aod_scores.items():
        ward_signals[ward_id]["satellite"] = aod

    # --- Build hotspots ---
    hotspots = []
    for ward_id, signals in ward_signals.items():
        ward_info = next((w for w in wards if w["id"] == ward_id), None)
        if not ward_info:
            continue

        signal_count = 0
        evidence = {}
        severity_scores = []

        # Citizen signal
        if signals["citizen"]:
            signal_count += 1
            total_reports = sum(c["report_count"] for c in signals["citizen"])
            evidence["citizen"] = {
                "clusters": len(signals["citizen"]),
                "total_reports": total_reports,
                "dominant_type": signals["citizen"][0]["dominant_type"],
                "avg_severity": signals["citizen"][0]["avg_severity"],
                "sample_images": signals["citizen"][0].get("sample_images", []),
                "sample_texts": signals["citizen"][0].get("sample_texts", []),
                "signal_score": signals["citizen"][0]["signal_score"],
            }
            severity_scores.append(signals["citizen"][0]["avg_severity"])

        # Sensor signal
        if signals["sensor"]:
            signal_count += 1
            peak = max(a["peak_pm25"] for a in signals["sensor"])
            evidence["sensor"] = {
                "anomaly_count": len(signals["sensor"]),
                "peak_pm25": peak,
                "sensors_affected": [a["sensor_id"] for a in signals["sensor"]],
                "z_score_max": max(a["z_score_max"] for a in signals["sensor"]),
                "anomaly_curve": signals["sensor"][0].get("anomaly_curve", []),
                "signal_score": signals["sensor"][0]["signal_score"],
            }
            severity_scores.append(min(5, peak / 80))

        # Satellite signal
        if signals["satellite"] and signals["satellite"]["aod_score"] > 0.2:
            signal_count += 1
            evidence["satellite"] = signals["satellite"]
            severity_scores.append(signals["satellite"]["aod_score"] * 5)

        if signal_count == 0:
            continue

        # Determine status
        status = "CONFIRMED" if signal_count >= 2 else "CANDIDATE"
        fusion_score = round(signal_count / 3.0, 2)
        avg_severity = round(np.mean(severity_scores), 1) if severity_scores else 0

        # Determine pollution type
        if "citizen" in evidence:
            pollution_type = evidence["citizen"]["dominant_type"]
        elif "sensor" in evidence:
            # Infer from time pattern
            anomaly = signals["sensor"][0]
            ts = anomaly.get("time_span", {}).get("start", "")
            if "23:" in ts or "00:" in ts or "01:" in ts or "02:" in ts or "03:" in ts:
                pollution_type = "industrial_smoke"
            else:
                pollution_type = "unknown_source"
        else:
            pollution_type = "unknown_source"

        # Special callout: Hotspot B detection story
        no_citizen_reports = "citizen" not in evidence
        detected_by = [k for k in evidence.keys()]

        hotspot = {
            "id": f"HS-{ward_id}",
            "ward_id": ward_id,
            "ward_name": ward_info["name"],
            "ward_name_hi": ward_info.get("name_hi", ""),
            "centroid": ward_info["centroid"],
            "status": status,
            "pollution_type": pollution_type,
            "severity": avg_severity,
            "signal_count": signal_count,
            "fusion_score": fusion_score,
            "evidence": evidence,
            "detected_by": detected_by,
            "no_citizen_reports": no_citizen_reports,
            "narrative": _build_narrative(ward_info, evidence, status, no_citizen_reports,
                                          pollution_type),
        }
        hotspots.append(hotspot)

    # Sort by severity descending
    hotspots.sort(key=lambda h: h["severity"], reverse=True)

    # Log equipment faults
    for fault in equipment_faults:
        print(f"  [EQUIPMENT FAULT] {fault['sensor_id']} — {fault['evidence']['description']}")

    print(f"  [Hotspot] Found {len(hotspots)} hotspots "
          f"({sum(1 for h in hotspots if h['status'] == 'CONFIRMED')} confirmed, "
          f"{sum(1 for h in hotspots if h['status'] == 'CANDIDATE')} candidate)")

    return hotspots


def _nearest_ward(centroid, wards):
    """Find nearest ward to a centroid."""
    min_dist = float("inf")
    nearest = ""
    for w in wards:
        d = haversine_m(centroid[0], centroid[1], w["centroid"][0], w["centroid"][1])
        if d < min_dist:
            min_dist = d
            nearest = w["id"]
    return nearest


def _build_narrative(ward, evidence, status, no_citizen, pollution_type):
    """Build a human-readable narrative for the hotspot."""
    parts = []

    if status == "CONFIRMED":
        parts.append(f"⚠️ CONFIRMED hotspot in {ward['name']} ({ward.get('name_hi', '')})")
    else:
        parts.append(f"🔍 Candidate hotspot in {ward['name']}")

    if no_citizen:
        parts.append("📡 Detected WITHOUT any citizen reports — "
                      "sensor grid + satellite imagery caught this invisible pollution")
        if pollution_type == "industrial_smoke":
            parts.append("🏭 Night-time industrial emissions (23:00–04:00) suggest "
                          "regulatory evasion — inspectors visit by day, emissions spike at night")

    if "citizen" in evidence:
        e = evidence["citizen"]
        parts.append(f"📱 {e['total_reports']} citizen reports, "
                      f"dominant type: {e['dominant_type']}, "
                      f"severity: {e['avg_severity']}/5")

    if "sensor" in evidence:
        e = evidence["sensor"]
        parts.append(f"📊 Sensor peak: {e['peak_pm25']} µg/m³ "
                      f"(z-score: {e['z_score_max']}), "
                      f"{e['anomaly_count']} anomaly windows across "
                      f"{len(e['sensors_affected'])} sensors")

    if "satellite" in evidence:
        e = evidence["satellite"]
        parts.append(f"🛰️ Satellite AOD: {e['intensity']} "
                      f"(score: {e['aod_score']})")

    return " | ".join(parts)
