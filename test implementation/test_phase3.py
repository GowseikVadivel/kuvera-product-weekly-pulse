import pandas as pd
from src.theme_analysis import analyze_themes

def test_theme_analysis_caps_themes_and_preserves_exact_quote():
    df=pd.DataFrame({
        "review_id":["r1","r2","r3","r4","r5","r6"],
        "date":["2026-12-01"]*6,
        "rating":[1,2,4,5,3,4],
        "helpful_votes":[4,2,1,0,0,0],
        "review_text":[
            "Hidden charges and fee are confusing",
            "I was charged brokerage unexpectedly",
            "App is fast and easy",
            "Great portfolio and mutual fund tracking",
            "KYC verification took time",
            "Love the simple interface"
        ]
    })
    result=analyze_themes(df)
    assert len(result["themes"]) <= 5
    assert len(result["top_themes"]) <= 3
    assert len(result["quotes"]) == 3
    assert result["quotes"][0]["quote"] == "Hidden charges and fee are confusing"
    assert result["quotes"][0]["review_id"] == "r1"
    assert all(q["review_id"] in set(df.review_id) for q in result["quotes"])

def test_empty_input_returns_safe_empty_result():
    df=pd.DataFrame(columns=["review_id","date","review_text","rating"])
    result=analyze_themes(df)
    assert result["review_count"] == 0
    assert result["themes"] == []
    assert result["quotes"] == []

def test_unmatched_reviews_are_not_discarded():
    df=pd.DataFrame({"review_id":["a"],"date":["2026-12-01"],"rating":[3],
                     "review_text":["Wonderful experience"]})
    result=analyze_themes(df)
    assert result["themes"][0]["theme"] == "General app experience & support"
    assert result["themes"][0]["count"] == 1
