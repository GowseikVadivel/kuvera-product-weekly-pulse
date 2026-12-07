import pandas as pd
from src.fee_explainer import detect_fee_issue, build_fee_explainer, validate_fee_explainer

def test_review_drives_specific_fx_fee_issue_and_explainer():
    df=pd.DataFrame({"review_id":["x"],"date":["2026-11-30"],"rating":[1],
        "review_text":["USD-INR exchange rate differs; conversion charges seem high"]})
    issue=detect_fee_issue(df)
    assert issue and issue["evidence_count"]==1
    out=build_fee_explainer(issue,checked_on="2026-12-07")
    assert out["status"]=="grounded"
    assert len(out["bullets"])<=6
    assert len(out["sources"])==2
    assert validate_fee_explainer(out)==[]

def test_no_fee_evidence_blocks_explainer():
    df=pd.DataFrame({"review_id":["x"],"date":["2026-11-30"],"rating":[5],
        "review_text":["Great app for investing"]})
    issue=detect_fee_issue(df)
    out=build_fee_explainer(issue)
    assert out["status"]=="blocked_no_evidence"
    assert out["bullets"]==[]

def test_bad_non_official_source_fails_validation():
    out=build_fee_explainer({"label":"test","evidence_count":1,"evidence":[{"quote":"x"}]})
    out["sources"][0]["domain"]="not-kuvera.example"
    assert any("official Kuvera" in e for e in validate_fee_explainer(out))
