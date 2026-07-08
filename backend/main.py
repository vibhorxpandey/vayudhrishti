"""
VayuDrishti Backend — FastAPI Application
Hyperlocal Pollution Hotspot Engine
"""

import os
import json
import shutil
from pathlib import Path
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

from dotenv import load_dotenv

load_dotenv()

# --- Paths ---
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
UPLOAD_DIR = ROOT / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# --- App state (loaded at startup) ---
app_state = {}


def load_data():
    """Load all pre-generated data into memory."""
    with open(DATA / "wards.json", encoding="utf-8") as f:
        app_state["wards"] = json.load(f)
    with open(DATA / "sensors.json", encoding="utf-8") as f:
        app_state["sensors"] = json.load(f)
    with open(DATA / "citizen_reports.json", encoding="utf-8") as f:
        app_state["reports"] = json.load(f)

    # Load processed/classified reports if available
    processed_path = DATA / "processed.json"
    if processed_path.exists():
        with open(processed_path, encoding="utf-8") as f:
            app_state["processed"] = json.load(f)
    else:
        app_state["processed"] = []

    # Load sensor readings (pandas)
    import pandas as pd
    app_state["readings_df"] = pd.read_csv(DATA / "sensor_readings.csv",
                                            parse_dates=["timestamp"])
    app_state["weather_df"] = pd.read_csv(DATA / "weather.csv",
                                           parse_dates=["timestamp"])

    # Load satellite bounds
    sat_bounds_path = DATA / "satellite" / "bounds.json"
    if sat_bounds_path.exists():
        with open(sat_bounds_path) as f:
            app_state["sat_bounds"] = json.load(f)

    # Run hotspot engine and forecaster at startup
    from services.hotspot_engine import compute_hotspots
    from services.forecaster import train_and_forecast
    from services.alert_engine import generate_alerts

    app_state["hotspots"] = compute_hotspots(app_state)
    app_state["forecasts"] = train_and_forecast(app_state)
    app_state["alerts"] = generate_alerts(app_state["hotspots"], app_state["forecasts"])

    print(f"Loaded: {len(app_state['wards'])} wards, "
          f"{len(app_state['sensors'])} sensors, "
          f"{len(app_state['reports'])} reports, "
          f"{len(app_state.get('processed', []))} processed, "
          f"{len(app_state['hotspots'])} hotspots, "
          f"{len(app_state['alerts'])} alerts")


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_data()
    yield


# --- FastAPI App ---
app = FastAPI(
    title="VayuDrishti API",
    description="Hyperlocal Pollution Hotspot Engine — Gangapur East Demo",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploaded images and data images
app.mount("/static/images", StaticFiles(directory=str(DATA / "images")), name="images")
app.mount("/static/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
app.mount("/static/satellite", StaticFiles(directory=str(DATA / "satellite")), name="satellite")


# ============================================================
# ROUTES
# ============================================================

@app.get("/")
async def root():
    return {"name": "VayuDrishti API", "status": "running",
            "city": "Gangapur East", "sensors": len(app_state.get("sensors", []))}


# --- Reports ---
@app.post("/report")
async def submit_report(
    type: str = Form("photo"),
    text: str = Form(""),
    lat: float = Form(...),
    lng: float = Form(...),
    file: UploadFile = File(None),
):
    """Accept a citizen pollution report. Photos are classified by Gemini."""
    from services.gemini_vision import classify_report

    image_filename = None
    if file:
        ext = os.path.splitext(file.filename)[1] or ".jpg"
        image_filename = f"upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
        save_path = UPLOAD_DIR / image_filename
        with open(save_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

    # Classify via Gemini
    classification = await classify_report(
        report_type=type,
        text=text,
        image_path=str(UPLOAD_DIR / image_filename) if image_filename else None,
    )

    # Build report record
    report = {
        "id": f"RPT-LIVE-{datetime.now().strftime('%H%M%S')}",
        "type": type,
        "lat": lat,
        "lng": lng,
        "timestamp": datetime.now().isoformat(),
        "text": text,
        "image": image_filename,
        "classification": classification,
    }

    # Append to in-memory state
    app_state.setdefault("live_reports", []).append(report)

    # Return classification to citizen
    return {
        "status": "accepted",
        "report_id": report["id"],
        "classification": classification,
        "message_hi": _hindi_confirmation(classification),
        "message_en": f"Report registered. Detected: {classification.get('source_type', 'unknown')} "
                      f"(severity {classification.get('severity', '?')}/5)",
    }


def _hindi_confirmation(cls):
    """Generate Hindi confirmation message."""
    type_map = {
        "garbage_burning": "कचरा जलाने का धुआँ",
        "construction_dust": "निर्माण की धूल",
        "industrial_smoke": "औद्योगिक धुआँ",
        "vehicular": "वाहन प्रदूषण",
        "crop_residue": "पराली जलाना",
        "fog_or_cloud": "कोहरा/बादल (प्रदूषण नहीं)",
        "not_pollution": "प्रदूषण नहीं पाया गया",
    }
    source = cls.get("source_type", "unknown")
    severity = cls.get("severity", "?")
    label = type_map.get(source, source)
    return f"आपकी रिपोर्ट दर्ज हो गई। पहचान: {label} — गंभीरता {severity}/5"


@app.get("/reports")
async def get_reports():
    """Get all reports (pre-loaded + live)."""
    processed = app_state.get("processed", [])
    live = app_state.get("live_reports", [])
    # Merge: processed reports have classification, raw reports don't
    result = []
    for p in processed:
        result.append(p)
    for l in live:
        result.append(l)
    return {"reports": result, "total": len(result)}


@app.get("/reports/review-queue")
async def get_review_queue():
    """Get reports that need human review (out-of-scope, low confidence)."""
    processed = app_state.get("processed", [])
    queue = []
    for r in processed:
        cls = r.get("classification", {})
        if (cls.get("source_type") == "not_pollution" or
            cls.get("is_valid") is False or
            cls.get("confidence", 1) < 0.5):
            queue.append(r)
    return {"review_queue": queue, "total": len(queue)}


# --- Sensors ---
@app.get("/sensors")
async def get_sensors():
    return {"sensors": app_state.get("sensors", [])}


@app.get("/sensors/{sensor_id}/readings")
async def get_sensor_readings(sensor_id: str, hours: int = 48):
    """Get recent readings for a sensor."""
    df = app_state["readings_df"]
    sensor_df = df[df["sensor_id"] == sensor_id].tail(hours * 4)  # 4 readings/hour
    return {"sensor_id": sensor_id,
            "readings": sensor_df.to_dict("records")}


@app.get("/sensors/latest")
async def get_latest_readings():
    """Get the most recent reading per sensor."""
    df = app_state["readings_df"]
    latest = df.groupby("sensor_id").tail(1)
    return {"readings": latest.to_dict("records")}


# --- Wards ---
@app.get("/wards")
async def get_wards():
    return {"wards": app_state.get("wards", [])}


# --- Hotspots ---
@app.get("/hotspots")
async def get_hotspots():
    return {"hotspots": app_state.get("hotspots", [])}


# --- Forecast ---
@app.get("/forecast")
async def get_forecast(ward: str = None):
    """Get 24h PM2.5 forecast, optionally filtered by ward."""
    forecasts = app_state.get("forecasts", {})
    if ward:
        return {"ward": ward,
                "forecast": forecasts.get(ward, {})}
    return {"forecasts": forecasts}


# --- Alerts ---
@app.get("/alerts")
async def get_alerts():
    return {"alerts": app_state.get("alerts", [])}


@app.post("/webhook/alert")
async def webhook_alert(alert: dict):
    """Simulated WhatsApp Business Cloud API alert dispatch."""
    # Format as WhatsApp Business API message
    wa_message = {
        "messaging_product": "whatsapp",
        "to": alert.get("phone", "+919876543210"),
        "type": "template",
        "template": {
            "name": "vayudrishti_alert",
            "language": {"code": "hi"},
            "components": [
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": alert.get("ward", "Unknown Ward")},
                        {"type": "text", "text": alert.get("action", "inspection")},
                        {"type": "text", "text": alert.get("urgency", "HIGH")},
                        {"type": "text", "text": alert.get("rationale", "")},
                    ],
                }
            ],
        },
    }
    print(f"[ALERT DISPATCHED] Ward: {alert.get('ward')} | "
          f"Action: {alert.get('action')} | Urgency: {alert.get('urgency')}")
    return {"status": "dispatched", "whatsapp_message": wa_message}


# --- NL Query ---
@app.post("/ask")
async def ask_city(query: dict):
    """Natural language query over reports/hotspots using Gemini."""
    from services.nl_query import answer_query
    question = query.get("question", "")
    result = await answer_query(question, app_state)
    return result


# --- City summary (for split gauge) ---
@app.get("/summary")
async def city_summary():
    """City-level summary for the split gauge display."""
    df = app_state["readings_df"]

    # CPCB average (latest readings)
    cpcb = df[df["sensor_id"].str.startswith("CPCB")].groupby("sensor_id").tail(4)
    cpcb_avg = round(cpcb["pm25"].mean(), 1) if len(cpcb) > 0 else 0

    # Hotspot max (latest readings from hotspot sensors)
    hotspot_sensors = [s["id"] for s in app_state["sensors"]
                       if s["role"] in ("hotspot_a", "hotspot_b", "hotspot_c")]
    hs = df[df["sensor_id"].isin(hotspot_sensors)].groupby("sensor_id").tail(4)
    hotspot_max = round(hs["pm25"].max(), 1) if len(hs) > 0 else 0
    hotspot_max_sensor = hs.loc[hs["pm25"].idxmax(), "sensor_id"] if len(hs) > 0 else ""

    # Find which hotspot
    sensor_info = next((s for s in app_state["sensors"] if s["id"] == hotspot_max_sensor), {})

    def aqi_category(pm25):
        if pm25 <= 30: return "GOOD"
        if pm25 <= 60: return "SATISFACTORY"
        if pm25 <= 90: return "MODERATE"
        if pm25 <= 120: return "POOR"
        if pm25 <= 250: return "VERY POOR"
        return "SEVERE"

    return {
        "cpcb_city_average": {
            "pm25": cpcb_avg,
            "category": aqi_category(cpcb_avg),
            "label": "CPCB City Average",
        },
        "street_level_max": {
            "pm25": hotspot_max,
            "category": aqi_category(hotspot_max),
            "sensor": hotspot_max_sensor,
            "location": sensor_info.get("name", ""),
            "ward": sensor_info.get("ward", ""),
        },
        "gap_ratio": round(hotspot_max / max(cpcb_avg, 1), 1),
    }


# --- Weather ---
@app.get("/weather/current")
async def current_weather():
    df = app_state["weather_df"]
    latest = df.iloc[-1].to_dict()
    return latest


# --- Satellite ---
@app.get("/satellite/overlays")
async def satellite_overlays():
    """List available satellite AOD overlay images."""
    sat_dir = DATA / "satellite"
    overlays = []
    for f in sorted(sat_dir.glob("*.png")):
        overlays.append({
            "filename": f.name,
            "url": f"/static/satellite/{f.name}",
            "type": f.stem.replace("aod_", "").replace("_", " ").title(),
        })
    bounds = app_state.get("sat_bounds", {})
    return {"overlays": overlays, "bounds": bounds}
