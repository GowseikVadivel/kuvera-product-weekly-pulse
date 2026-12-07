import pandas as pd
from datetime import timedelta

RATING_ORDER = [1, 2, 3, 4, 5]

def summarize_reviews(df: pd.DataFrame) -> dict:
    """Deterministic metrics for a selected, validated review window."""
    n = int(len(df))
    ratings = pd.to_numeric(df.get("rating", pd.Series(dtype="float64")), errors="coerce")
    valid = ratings.dropna()
    distribution = {str(star): int((valid == star).sum()) for star in RATING_ORDER}
    percentages = {
        str(star): round((distribution[str(star)] / len(valid)) * 100, 1) if len(valid) else 0.0
        for star in RATING_ORDER
    }
    return {
        "review_count": n,
        "rated_review_count": int(len(valid)),
        "unrated_review_count": int(n - len(valid)),
        "average_rating": round(float(valid.mean()), 2) if len(valid) else None,
        "rating_distribution": distribution,
        "rating_percentages": percentages,
        "positive_count": int(((valid == 4) | (valid == 5)).sum()),
        "neutral_count": int((valid == 3).sum()),
        "negative_count": int(((valid == 1) | (valid == 2)).sum()),
        "positive_pct": round(float(((valid >= 4).sum() / len(valid)) * 100), 1) if len(valid) else 0.0,
        "negative_pct": round(float(((valid <= 2).sum() / len(valid)) * 100) , 1) if len(valid) else 0.0,
    }

def comparison_period(start, end):
    """Previous adjacent period of identical inclusive calendar-day length."""
    days = (end - start).days + 1
    previous_end = start - pd.Timedelta(days=1)
    previous_start = previous_end - pd.Timedelta(days=days - 1)
    return previous_start, previous_end

def compare_windows(df, start, end):
    prev_start, prev_end = comparison_period(start, end)
    current = df[df["date"].between(start, end, inclusive="both")].copy()
    previous = df[df["date"].between(prev_start, prev_end, inclusive="both")].copy()
    cur = summarize_reviews(current)
    prev = summarize_reviews(previous)
    count_delta = cur["review_count"] - prev["review_count"]
    count_pct = (round(count_delta / prev["review_count"] * 100, 1)
                 if prev["review_count"] else None)
    avg_delta = (round(cur["average_rating"] - prev["average_rating"], 2)
                 if cur["average_rating"] is not None and prev["average_rating"] is not None else None)
    return {
        "current": cur, "previous": prev,
        "current_period": (start, end),
        "previous_period": (prev_start, prev_end),
        "review_count_delta": count_delta,
        "review_count_change_pct": count_pct,
        "average_rating_delta": avg_delta,
        "current_reviews": current,
        "previous_reviews": previous,
    }
