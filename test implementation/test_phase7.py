from src.activity import workflow_summary, read_activity
import json

def test_workflow_summary_has_run_checkpoints():
    report={"input_rows":10,"valid_rows":9,"quarantined_rows":1,"duplicate_ids":0}
    summary=workflow_summary("reviews.csv",report,"2026-12-01","2026-12-07",8,4,"grounded",123)
    assert summary["dataset"]=="reviews.csv"
    assert summary["quality"]["valid_rows"]==9
    assert summary["reporting_window"]["eligible_reviews"]==8
    assert summary["pulse_word_count"]==123
    assert summary["publishing"]["status"]=="not approved / not attempted"

def test_activity_reader_skips_malformed_lines(tmp_path):
    path=tmp_path/"activity.jsonl"
    path.write_text(json.dumps({"timestamp_utc":"x"}) + chr(10) + "not-json" + chr(10), encoding="utf-8")
    assert len(read_activity(path))==1
