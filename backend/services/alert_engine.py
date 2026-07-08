"""
Alert & Dispatch Engine
Rules over hotspots + forecasts → ranked municipal action queue.
"""


def generate_alerts(hotspots, forecasts):
    """
    Generate ranked municipal action queue from hotspots and forecasts.
    Each alert has: ward, action, urgency, evidence trace, rationale.
    """
    alerts = []
    alert_id = 1

    ACTION_MAP = {
        "garbage_burning": {
            "action": "cleanup_crew",
            "secondary": "water_mist_cannon",
            "description": "Deploy cleanup crew to clear burning waste + water mist to suppress particulates",
            "pm_reduction": "Expected 40-60% PM reduction within 2 hours of intervention",
        },
        "construction_dust": {
            "action": "water_mist_cannon",
            "secondary": "inspection_team",
            "description": "Deploy water mist cannons along construction corridor + check dust suppression compliance",
            "pm_reduction": "Water misting typically reduces PM10 by 30-50% in 500m radius",
        },
        "industrial_smoke": {
            "action": "inspection_team",
            "secondary": "cleanup_crew",
            "description": "Schedule inspection — night-time emissions suggest regulatory evasion",
            "pm_reduction": "Enforcement action can eliminate 80-100% of illegal emissions",
        },
        "vehicular": {
            "action": "traffic_diversion",
            "secondary": "water_mist_cannon",
            "description": "Activate traffic diversion + deploy mist cannons at congestion points",
            "pm_reduction": "Traffic management reduces vehicular PM by 20-30%",
        },
        "unknown_source": {
            "action": "inspection_team",
            "secondary": "water_mist_cannon",
            "description": "Send inspection team to identify and mitigate pollution source",
            "pm_reduction": "Source identification enables targeted 40-80% PM reduction",
        },
    }

    for hotspot in hotspots:
        if hotspot["status"] not in ("CONFIRMED", "CANDIDATE"):
            continue

        ptype = hotspot.get("pollution_type", "unknown_source")
        action_info = ACTION_MAP.get(ptype, ACTION_MAP["unknown_source"])

        # Urgency based on severity and signal count
        severity = hotspot.get("severity", 0)
        if severity >= 4 and hotspot["status"] == "CONFIRMED":
            urgency = "CRITICAL"
        elif severity >= 3 or hotspot["status"] == "CONFIRMED":
            urgency = "HIGH"
        elif severity >= 2:
            urgency = "MEDIUM"
        else:
            urgency = "LOW"

        # Special handling for night-time industrial
        schedule_note = ""
        if ptype == "industrial_smoke" and hotspot.get("no_citizen_reports"):
            schedule_note = ("⏰ SCHEDULE 01:00 AM INSPECTION — "
                            "emissions occur only at night when inspectors are absent. "
                            "Daytime visits will find nothing.")

        # Forecast spike warning
        ward_forecast = forecasts.get(hotspot["ward_id"], {})
        spike = ward_forecast.get("spike_prediction", "")

        alert = {
            "id": f"ALT-{alert_id:03d}",
            "ward_id": hotspot["ward_id"],
            "ward_name": hotspot["ward_name"],
            "ward_name_hi": hotspot.get("ward_name_hi", ""),
            "action": action_info["action"],
            "secondary_action": action_info["secondary"],
            "urgency": urgency,
            "pollution_type": ptype,
            "severity": severity,
            "description": action_info["description"],
            "pm_reduction_rationale": action_info["pm_reduction"],
            "schedule_note": schedule_note,
            "forecast_warning": spike,
            "evidence_summary": hotspot.get("narrative", ""),
            "detected_by": hotspot.get("detected_by", []),
            "no_citizen_reports": hotspot.get("no_citizen_reports", False),
            "hotspot_id": hotspot["id"],
            "centroid": hotspot.get("centroid", []),
        }

        alerts.append(alert)
        alert_id += 1

    # Sort by urgency priority
    urgency_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    alerts.sort(key=lambda a: (urgency_order.get(a["urgency"], 9), -a["severity"]))

    print(f"  [Alerts] Generated {len(alerts)} dispatch alerts "
          f"({sum(1 for a in alerts if a['urgency'] == 'CRITICAL')} critical, "
          f"{sum(1 for a in alerts if a['urgency'] == 'HIGH')} high)")

    return alerts
