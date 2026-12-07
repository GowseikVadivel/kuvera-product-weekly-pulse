import re
import pandas as pd

# Transparent, deterministic lexical grouping for this milestone. A review may
# belong to one dominant theme only; ties use this declared priority order.
THEME_RULES = [
    ("Fees, charges & pricing", [
        "fee", "fees", "charge", "charges", "brokerage", "expense ratio",
        "exit load", "hidden cost", "transaction cost", "gst", "tax"
    ]),
    ("App reliability & performance", [
        "crash", "crashes", "bug", "bugs", "slow", "loading", "freeze",
        "freezes", "error", "errors", "down", "not working", "server",
        "technical", "login issue"
    ]),
    ("Account, KYC & transactions", [
        "kyc", "account", "verification", "verify", "withdraw", "withdrawal",
        "deposit", "payment", "bank", "redeem", "redemption", "transaction",
        "sip failed", "mandate"
    ]),
    ("Investments, funds & information", [
        "fund", "funds", "portfolio", "returns", "investment", "invest",
        "stock", "stocks", "mutual", "sip", "nav", "recommendation",
        "research", "performance"
    ]),
    ("General app experience & support", [
        "interface", "ui", "ux", "easy", "difficult", "confusing",
        "navigation", "feature", "features", "support", "customer service",
        "experience", "helpful", "great", "good", "bad", "love", "hate"
    ]),
]

def _normalize(text):
    return re.sub(r"\s+", " ", str(text)).strip()

def _theme_scores(text):
    lowered = _normalize(text).lower()
    scores = []
    for label, terms in THEME_RULES:
        score = sum(1 for term in terms if term in lowered)
        scores.append(score)
    return scores

def analyze_themes(df: pd.DataFrame, max_themes=5) -> dict:
    """Assign reviews to <=5 auditable keyword themes; preserve raw evidence."""
    if max_themes < 1 or max_themes > 5:
        raise ValueError("max_themes must be between 1 and 5.")
    if df.empty:
        return {"themes": [], "top_themes": [], "quotes": [], "positive_signals": [],
                "pain_points": [], "neutral_signals": [], "review_count": 0,
                "method": "Deterministic keyword taxonomy"}

    work = df.copy()
    assignments, matched_terms = [], []
    labels = [x[0] for x in THEME_RULES[:max_themes]]
    for text in work["review_text"].fillna(""):
        scores = _theme_scores(text)[:max_themes]
        if max(scores, default=0) == 0:
            # Keep the analysis bounded to five groups: uncategorized text is
            # conservatively routed to the broad general-experience bucket.
            assignments.append(labels[-1])
            matched_terms.append([])
        else:
            # Stable tie-break by taxonomy ordering.
            idx = scores.index(max(scores))
            assignments.append(labels[idx])
            matched_terms.append([term for term in THEME_RULES[idx][1] if term in _normalize(text).lower()])
    work["theme"] = assignments
    work["matched_terms"] = matched_terms

    themes = []
    for label, group in work.groupby("theme", sort=False):
        themes.append({
            "theme": label,
            "count": int(len(group)),
            "share_pct": round(len(group) / len(work) * 100, 1),
            "avg_rating": round(float(pd.to_numeric(group["rating"], errors="coerce").mean()), 2)
                if "rating" in group and pd.to_numeric(group["rating"], errors="coerce").notna().any() else None,
            "review_ids": group["review_id"].astype(str).tolist(),
            "evidence": group[["review_id","date","rating","review_text"]].head(5).to_dict("records"),
        })
    themes.sort(key=lambda x: (-x["count"], x["theme"]))
    top_themes = themes[:3]

    # Select 3 authentic review records, preferably from distinct top themes.
    quote_rows = []
    quote_pool = work.copy()
    if "helpful_votes" in quote_pool:
        quote_pool["_helpful"] = pd.to_numeric(quote_pool["helpful_votes"], errors="coerce").fillna(0)
    else:
        quote_pool["_helpful"] = 0
    quote_pool["_text_len"] = quote_pool["review_text"].astype(str).str.len()
    quote_pool = quote_pool.sort_values(["_helpful","_text_len"], ascending=[False,False], kind="stable")
    used_themes = set()
    for _, row in quote_pool.iterrows():
        if len(quote_rows) >= 3:
            break
        theme = row["theme"]
        if theme in used_themes and len(quote_rows) < len(top_themes):
            continue
        quote_rows.append({
            "review_id": str(row["review_id"]),
            "date": str(row["date"]),
            "rating": int(row["rating"]) if pd.notna(row.get("rating")) else None,
            "theme": theme,
            "quote": _normalize(row["review_text"]),
            "helpful_votes": int(row["_helpful"]),
        })
        used_themes.add(theme)
    # Fill remaining quote slots if fewer than 3 distinct themes are represented.
    if len(quote_rows) < min(3, len(work)):
        used_ids = {q["review_id"] for q in quote_rows}
        for _, row in quote_pool.iterrows():
            if str(row["review_id"]) in used_ids:
                continue
            quote_rows.append({
                "review_id": str(row["review_id"]), "date": str(row["date"]),
                "rating": int(row["rating"]) if pd.notna(row.get("rating")) else None,
                "theme": row["theme"], "quote": _normalize(row["review_text"]),
                "helpful_votes": int(row["_helpful"]),
            })
            if len(quote_rows) == 3:
                break

    ratings = pd.to_numeric(work.get("rating", pd.Series(index=work.index,dtype="float64")), errors="coerce")
    positive = work[ratings >= 4]
    pain = work[ratings <= 2]
    neutral = work[ratings == 3]

    def signals(group, kind):
        return [{
            "review_id": str(row["review_id"]), "theme": row["theme"],
            "rating": int(row["rating"]) if pd.notna(row.get("rating")) else None,
            "text": _normalize(row["review_text"])
        } for _, row in group.head(5).iterrows()]

    return {
        "themes": themes, "top_themes": top_themes, "quotes": quote_rows,
        "positive_signals": signals(positive, "positive"),
        "pain_points": signals(pain, "pain"),
        "neutral_signals": signals(neutral, "neutral"),
        "review_count": int(len(work)),
        "method": "Deterministic keyword taxonomy; one dominant theme per review",
        "taxonomy": [{"theme": label, "keywords": terms} for label, terms in THEME_RULES[:max_themes]],
    }
