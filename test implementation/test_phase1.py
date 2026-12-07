from datetime import date
import pandas as pd
from src.validation import validate_reviews
from src.windows import apply_window

def test_validation_required_and_optional():
    df = pd.DataFrame({"review_id":["a","b"],"date":["2026-12-01","bad"],
                       "review_text":["ok","text"],"rating":[5,8]})
    r = validate_reviews(df)
    assert r["valid_rows"] == 1
    assert r["quarantined_rows"] == 1
    assert int(r["valid"].iloc[0]["rating"]) == 5

def test_window_band_nonoverlap():
    df = pd.DataFrame({"date":[date(2026,12,7)-pd.Timedelta(days=i) for i in [1,14,15,28,29,56,57,84,85]]})
    selected, start, end = apply_window(df, "2–4 weeks", date(2026,12,7))
    assert set(selected["date"]) == {date(2026,11,22), date(2026,11,9)}

def test_custom_range_reversed():
    df = pd.DataFrame({"date":[]})
    try:
        apply_window(df, "Custom date range", date(2026,12,7), date(2026,12,8), date(2026,12,7))
    except ValueError:
        return
    assert False
