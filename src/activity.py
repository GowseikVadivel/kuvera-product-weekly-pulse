"""Workflow activity ledger and completion summary helpers."""
from datetime import datetime, timezone
from pathlib import Path
import json

def read_activity(path):
    p=Path(path)
    if not p.exists():
        return []
    rows=[]
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        try: rows.append(json.loads(line))
        except json.JSONDecodeError: continue
    return rows

def workflow_summary(dataset_name, quality_report, start, end, eligible_count,
                    themes_count, fee_status, pulse_words, publish_result=None):
    return {
        "dataset": dataset_name,
        "quality": {
            "input_rows": quality_report.get("input_rows", 0),
            "valid_rows": quality_report.get("valid_rows", 0),
            "quarantined_rows": quality_report.get("quarantined_rows", 0),
            "duplicate_ids": quality_report.get("duplicate_ids", 0),
        },
        "reporting_window": {"start": str(start), "end": str(end), "eligible_reviews": int(eligible_count)},
        "themes_identified": int(themes_count),
        "fee_explainer_status": fee_status,
        "pulse_word_count": int(pulse_words),
        "publishing": publish_result or {"status": "not approved / not attempted"},
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
