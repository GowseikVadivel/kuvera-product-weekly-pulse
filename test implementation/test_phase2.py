from datetime import date
import pandas as pd
from src.analytics import summarize_reviews, comparison_period, compare_windows

def test_metrics_hand_calculated():
    df = pd.DataFrame({"rating":[1,2,3,4,5,None]})
    m = summarize_reviews(df)
    assert m["review_count"] == 6
    assert m["rated_review_count"] == 5
    assert m["average_rating"] == 3.0
    assert m["rating_distribution"] == {"1":1,"2":1,"3":1,"4":1,"5":1}
    assert m["positive_count"] == 2 and m["negative_count"] == 2

def test_previous_period_adjacent_same_length_inclusive():
    start, end = comparison_period(date(2026,12,1), date(2026,12,7))
    assert (start, end) == (date(2026,11,24), date(2026,11,30))

def test_no_window_leakage_and_change():
    df = pd.DataFrame({
        "date":[date(2026,11,24),date(2026,11,30),date(2026,12,1),date(2026,12,7),date(2026,12,8)],
        "rating":[3,4,5,1,5],
        "review_id":["a","b","c","d","e"],
        "review_text":["x"]*5
    })
    c = compare_windows(df,date(2026,12,1),date(2026,12,7))
    assert c["current"]["review_count"] == 2
    assert c["previous"]["review_count"] == 2
    assert c["current"]["average_rating"] == 3.0
    assert c["previous"]["average_rating"] == 3.5
    assert c["review_count_delta"] == 0
    assert c["average_rating_delta"] == -0.5
