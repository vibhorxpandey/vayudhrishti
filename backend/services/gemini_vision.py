"""
Gemini Vision Service — Photo/Text Classification
Uses Gemini 2.5 Flash structured output to classify pollution reports.
"""

import os
import json
import base64
import asyncio
from pathlib import Path

try:
    from google import genai
    HAS_GENAI = True
except ImportError:
    try:
        import google.generativeai as genai
        HAS_GENAI = True
    except ImportError:
        HAS_GENAI = False

# Configure Gemini
API_KEY = os.getenv("GEMINI_API_KEY", "")
if API_KEY and HAS_GENAI:
    try:
        client = genai.Client(api_key=API_KEY)
    except Exception:
        import google.generativeai as genai
        genai.configure(api_key=API_KEY)
        client = None

CLASSIFICATION_SCHEMA = {
    "source_type": "one of: garbage_burning, construction_dust, industrial_smoke, vehicular, crop_residue, fog_or_cloud, not_pollution",
    "severity": "integer 1-5 (1=mild, 5=extreme)",
    "visual_cues": "list of strings describing what you see",
    "confidence": "float 0-1",
    "is_valid": "boolean — true if this is a genuine pollution report, false if fog/cloud/off-topic",
    "reasoning": "brief explanation of classification"
}

SYSTEM_PROMPT = """You are VayuDrishti, an expert air pollution classifier for Indian cities.

TASK: Classify the pollution source from the provided image and/or text.

CRITICAL RULES:
1. FOG/CLOUD DETECTION: Morning mist, fog, and low clouds are NOT pollution. Look for:
   - Uniform white/gray haze with no visible source → fog_or_cloud
   - Natural sky patterns, no smoke plumes → fog_or_cloud
   - Early morning (6-9 AM) reports with visibility complaints but no particulate source → likely fog
2. GARBAGE BURNING: Look for visible flames, dark/black smoke, waste piles, orange glow
3. CONSTRUCTION DUST: Brown/tan particulates, earthmoving equipment, road work
4. INDUSTRIAL SMOKE: Chimneys, factory structures, sustained gray/black plumes
5. VEHICULAR: Traffic congestion, exhaust pipes, road-level haze
6. CROP RESIDUE: Open field burning, agricultural context
7. NOT_POLLUTION: Completely unrelated (noise complaints, water issues, stray animals)

Respond ONLY with valid JSON matching this exact schema:
{
    "source_type": "garbage_burning|construction_dust|industrial_smoke|vehicular|crop_residue|fog_or_cloud|not_pollution",
    "severity": 1-5,
    "visual_cues": ["cue1", "cue2"],
    "confidence": 0.0-1.0,
    "is_valid": true/false,
    "reasoning": "brief explanation"
}"""


async def classify_report(report_type: str, text: str = "", image_path: str = None) -> dict:
    """Classify a citizen pollution report using Gemini 2.5 Flash."""
    if not API_KEY:
        return _fallback_classification(text)

    try:
        model = genai.GenerativeModel("gemini-2.5-flash")

        parts = [SYSTEM_PROMPT + "\n\nClassify this report:\n"]

        if text:
            parts.append(f"Report text: {text}\n")

        if image_path and os.path.exists(image_path):
            # Read and encode image
            with open(image_path, "rb") as f:
                image_data = f.read()

            # Determine MIME type
            ext = os.path.splitext(image_path)[1].lower()
            mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                        ".png": "image/png", ".webp": "image/webp"}
            mime = mime_map.get(ext, "image/jpeg")

            parts.append({
                "inline_data": {
                    "mime_type": mime,
                    "data": base64.b64encode(image_data).decode()
                }
            })

        response = model.generate_content(parts)
        result_text = response.text.strip()

        # Extract JSON from response
        result = _parse_json_response(result_text)
        if result:
            return result

        # Retry once on malformed JSON
        retry_prompt = (f"Your previous response was not valid JSON. "
                        f"Please respond with ONLY the JSON object. Previous: {result_text[:200]}")
        parts_retry = [SYSTEM_PROMPT, retry_prompt]
        if text:
            parts_retry.append(f"Report text: {text}")

        response2 = model.generate_content(parts_retry)
        result = _parse_json_response(response2.text.strip())
        if result:
            return result

        # Quarantine
        return {"source_type": "not_pollution", "severity": 0,
                "visual_cues": ["classification_failed"],
                "confidence": 0, "is_valid": False,
                "reasoning": "Failed to parse Gemini response after retry — quarantined"}

    except Exception as e:
        print(f"Gemini classification error: {e}")
        return _fallback_classification(text)


def _parse_json_response(text: str) -> dict:
    """Extract JSON object from Gemini response text."""
    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try extracting from markdown code block
    if "```" in text:
        for block in text.split("```"):
            block = block.strip()
            if block.startswith("json"):
                block = block[4:].strip()
            try:
                return json.loads(block)
            except json.JSONDecodeError:
                continue

    # Try finding { ... } substring
    start = text.find("{")
    end = text.rfind("}") + 1
    if start >= 0 and end > start:
        try:
            return json.loads(text[start:end])
        except json.JSONDecodeError:
            pass

    return None


def _fallback_classification(text: str) -> dict:
    """Keyword-based fallback when Gemini is unavailable."""
    text_lower = (text or "").lower()

    # Check fog FIRST — fog reports mention "smog", "haze" which could match pollution
    fog_keywords = ["fog", "kohra", "कोहरा", "mist", "morning haze", "कोहरे", "subah se", "सुबह से"]
    if any(kw in text_lower for kw in fog_keywords):
        # Additional context: if it mentions morning/subah + haze/white/dense, likely fog
        time_words = ["morning", "subah", "सुबह", "6 am", "7 am", "early"]
        haze_words = ["smog", "dense", "white", "haze", "visibility", "दिखता"]
        if any(tw in text_lower for tw in time_words) or any(hw in text_lower for hw in haze_words):
            return {
                "source_type": "fog_or_cloud",
                "severity": 1,
                "visual_cues": ["morning_haze", "low_visibility"],
                "confidence": 0.6,
                "is_valid": False,
                "reasoning": "Fallback: morning fog/mist detected — not pollution",
            }

    keywords = {
        "garbage_burning": ["garbage", "kachra", "कचरा", "waste", "burning", "jal", "fire", "aag", "आग", "dump", "कूड़ा"],
        "construction_dust": ["construction", "dust", "dhool", "धूल", "highway", "flyover", "nirman", "निर्माण"],
        "industrial_smoke": ["factory", "industrial", "chimney", "kiln", "bhatti", "कारखाना"],
        "vehicular": ["traffic", "vehicle", "truck", "exhaust", "vahan", "वाहन"],
    }

    for source, kws in keywords.items():
        if any(kw in text_lower for kw in kws):
            is_valid = source not in ("fog_or_cloud", "not_pollution")
            return {
                "source_type": source,
                "severity": 3,
                "visual_cues": ["keyword_match"],
                "confidence": 0.5,
                "is_valid": is_valid,
                "reasoning": f"Fallback keyword classification (Gemini unavailable). Matched: {source}",
            }

    # Check for out-of-scope
    oos_keywords = ["noise", "dog", "stray", "streetlight", "water", "drain", "pipeline"]
    if any(kw in text_lower for kw in oos_keywords):
        return {
            "source_type": "not_pollution",
            "severity": 0,
            "visual_cues": ["off_topic"],
            "confidence": 0.7,
            "is_valid": False,
            "reasoning": "Out-of-scope report — not pollution related",
        }

    return {
        "source_type": "not_pollution",
        "severity": 1,
        "visual_cues": ["unclassified"],
        "confidence": 0.3,
        "is_valid": False,
        "reasoning": "Fallback: unable to classify without Gemini API key",
    }


async def batch_classify(reports: list, data_dir: Path) -> list:
    """Batch classify all reports. Used by ingest_all.py."""
    results = []
    for i, report in enumerate(reports):
        image_path = None
        if report.get("image"):
            img = data_dir / "images" / report["image"]
            if img.exists():
                image_path = str(img)

        classification = await classify_report(
            report_type=report.get("type", "text"),
            text=report.get("text", ""),
            image_path=image_path,
        )

        result = {**report, "classification": classification}
        results.append(result)

        if (i + 1) % 20 == 0:
            print(f"  Classified {i + 1}/{len(reports)}")

    return results
