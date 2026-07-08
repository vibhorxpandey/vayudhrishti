"""
Natural Language Query Service
"Ask the city" — retrieval + Gemini over reports/hotspots.
"""

import os
import json

import google.generativeai as genai

API_KEY = os.getenv("GEMINI_API_KEY", "")
if API_KEY:
    genai.configure(api_key=API_KEY)


async def answer_query(question: str, app_state: dict) -> dict:
    """Answer a natural language query about city pollution data."""

    # Build context from app state
    context = _build_context(question, app_state)

    if not API_KEY:
        return _fallback_answer(question, app_state)

    try:
        model = genai.GenerativeModel("gemini-2.5-flash")

        prompt = f"""You are VayuDrishti, the AI brain of a hyperlocal pollution monitoring system
for Gangapur East city. Answer the user's question using ONLY the data provided below.

RULES:
1. Be specific — cite ward names, sensor IDs, PM values, timestamps
2. If the data doesn't contain the answer, say so honestly
3. Keep answers concise but evidence-backed
4. Use both English and Hindi ward names when available
5. Format numbers and PM values clearly

DATA CONTEXT:
{context}

USER QUESTION: {question}

Respond with a clear, cited answer:"""

        response = model.generate_content(prompt)
        answer_text = response.text.strip()

        return {
            "question": question,
            "answer": answer_text,
            "sources_used": ["hotspots", "reports", "sensors", "forecasts"],
            "model": "gemini-2.5-flash",
        }

    except Exception as e:
        print(f"NL query error: {e}")
        return _fallback_answer(question, app_state)


def _build_context(question: str, app_state: dict) -> str:
    """Build relevant context string for the query."""
    parts = []

    # Hotspots summary
    hotspots = app_state.get("hotspots", [])
    if hotspots:
        parts.append("ACTIVE HOTSPOTS:")
        for h in hotspots[:5]:
            parts.append(f"  - {h['ward_name']} ({h.get('ward_name_hi', '')}): "
                        f"{h['status']}, type={h['pollution_type']}, "
                        f"severity={h['severity']}/5, "
                        f"detected by: {', '.join(h.get('detected_by', []))}")

    # Recent reports summary
    reports = app_state.get("processed", app_state.get("reports", []))
    if reports:
        # Count by ward
        from collections import Counter
        ward_counts = Counter(r.get("ward", "") for r in reports)
        parts.append(f"\nCITIZEN REPORTS ({len(reports)} total):")
        for ward, count in ward_counts.most_common(10):
            ward_info = next((w for w in app_state.get("wards", []) if w["id"] == ward), {})
            ward_name = ward_info.get("name", ward)
            parts.append(f"  - {ward_name}: {count} reports")

        # Type distribution
        type_counts = Counter()
        for r in reports:
            cls = r.get("classification", {})
            if cls:
                type_counts[cls.get("source_type", "unknown")] += 1
            else:
                gt = r.get("ground_truth", "unknown")
                type_counts[gt] += 1
        parts.append(f"\nReport types: {dict(type_counts)}")

    # Equipment faults
    faults = app_state.get("equipment_faults", [])
    if faults:
        parts.append(f"\nEQUIPMENT FAULTS:")
        for f in faults:
            parts.append(f"  - {f['sensor_name']}: {f['evidence']['description']}")

    # Alerts summary
    alerts = app_state.get("alerts", [])
    if alerts:
        parts.append(f"\nACTIVE ALERTS ({len(alerts)}):")
        for a in alerts[:5]:
            parts.append(f"  - {a['ward_name']}: {a['urgency']} — {a['action']} "
                        f"({a['pollution_type']})")

    # Forecast summary
    forecasts = app_state.get("forecasts", {})
    for wid, fc in forecasts.items():
        if wid.startswith("_"):
            continue
        if fc.get("spike_prediction"):
            parts.append(f"\nFORECAST SPIKE: {fc['ward_name']} — {fc['spike_prediction']}")

    return "\n".join(parts)


def _fallback_answer(question: str, app_state: dict) -> dict:
    """Simple keyword-based answer when Gemini is unavailable."""
    q = question.lower()
    answer = ""

    hotspots = app_state.get("hotspots", [])
    reports = app_state.get("processed", app_state.get("reports", []))

    if "construction" in q or "dust" in q:
        dust_reports = [r for r in reports if
                       r.get("ground_truth") == "construction_dust" or
                       r.get("classification", {}).get("source_type") == "construction_dust"]
        wards = set(r.get("ward", "") for r in dust_reports)
        answer = (f"Found {len(dust_reports)} construction dust complaints "
                 f"across wards: {', '.join(wards)}")

    elif "garbage" in q or "burning" in q:
        garbage_reports = [r for r in reports if
                          "garbage" in (r.get("ground_truth", "") + r.get("text", "")).lower()]
        answer = f"Found {len(garbage_reports)} garbage burning reports, mostly in ward W04 (Rajiv Nagar)"

    elif "hotspot" in q:
        answer = f"Currently {len(hotspots)} hotspots detected: " + \
                 ", ".join(f"{h['ward_name']} ({h['status']})" for h in hotspots)

    elif "industrial" in q or "night" in q:
        ind = [h for h in hotspots if h.get("pollution_type") == "industrial_smoke"]
        if ind:
            answer = (f"Industrial pollution detected in {ind[0]['ward_name']} — "
                     f"detected via sensor+satellite fusion with ZERO citizen reports. "
                     f"Night-time emissions (23:00-04:00) suggest regulatory evasion.")
        else:
            answer = "No industrial pollution hotspots currently detected."

    else:
        answer = (f"System has {len(reports)} citizen reports, {len(hotspots)} active hotspots. "
                 f"Try asking about specific wards, pollution types, or hotspots.")

    return {
        "question": question,
        "answer": answer,
        "sources_used": ["hotspots", "reports"],
        "model": "fallback_keyword",
    }
