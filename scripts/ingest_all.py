#!/usr/bin/env python3
"""
Batch-process all 260 citizen reports through Gemini vision pipeline.
Caches results to data/processed.json so the demo never re-burns quota.

Usage:
    cd backend
    python ../scripts/ingest_all.py
"""

import asyncio
import json
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from services.gemini_vision import batch_classify


async def main():
    data_dir = Path(__file__).resolve().parent.parent / "data"
    output_path = data_dir / "processed.json"

    # Load reports
    with open(data_dir / "citizen_reports.json", encoding="utf-8") as f:
        reports = json.load(f)

    print(f"Processing {len(reports)} reports through Gemini pipeline...")
    print(f"API Key configured: {'YES' if os.getenv('GEMINI_API_KEY') else 'NO (using fallback)'}")

    results = await batch_classify(reports, data_dir)

    # Save
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    # Stats
    types = {}
    fog_correct = 0
    oos_correct = 0
    for r in results:
        cls = r.get("classification", {})
        st = cls.get("source_type", "unknown")
        types[st] = types.get(st, 0) + 1

        if r.get("is_fog_trap") and st == "fog_or_cloud":
            fog_correct += 1
        if r.get("is_out_of_scope") and st == "not_pollution":
            oos_correct += 1

    print(f"\nClassification distribution:")
    for t, count in sorted(types.items(), key=lambda x: -x[1]):
        print(f"  {t}: {count}")

    fog_total = sum(1 for r in results if r.get("is_fog_trap"))
    oos_total = sum(1 for r in results if r.get("is_out_of_scope"))
    print(f"\nFog trap accuracy: {fog_correct}/{fog_total}")
    print(f"Out-of-scope accuracy: {oos_correct}/{oos_total}")
    print(f"\nSaved to {output_path}")


if __name__ == "__main__":
    asyncio.run(main())
