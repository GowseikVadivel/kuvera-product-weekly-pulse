import pandas as pd

REQUIRED = ["review_id", "date", "review_text"]
OPTIONAL = ["rating", "helpful_votes", "developer_replied"]

def validate_reviews(df: pd.DataFrame) -> dict:
    warnings = []
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))

    work = df.copy()
    work["source_row"] = range(2, len(work) + 2)  # CSV row numbers including header
    for col in ["review_id", "review_text"]:
        work[col] = work[col].astype("string").str.strip()
    work["date_parsed"] = pd.to_datetime(work["date"], errors="coerce").dt.date

    reasons = []
    for _, row in work.iterrows():
        row_reasons = []
        if pd.isna(row["review_id"]) or not str(row["review_id"]).strip():
            row_reasons.append("missing review_id")
        if pd.isna(row["date_parsed"]):
            row_reasons.append("unparseable date")
        if pd.isna(row["review_text"]) or not str(row["review_text"]).strip():
            row_reasons.append("blank review_text")
        reasons.append("; ".join(row_reasons))
    work["quarantine_reason"] = reasons
    base_valid = work[work["quarantine_reason"] == ""].copy()
    quarantined = work[work["quarantine_reason"] != ""].copy()

    # Deterministic duplicate-ID policy: stable sort by date then ID and keep first.
    duplicate_ids = int(base_valid["review_id"].duplicated(keep="first").sum())
    if duplicate_ids:
        warnings.append(f"{duplicate_ids} duplicate review_id row(s) detected; retaining first after stable date/ID sort.")
        base_valid = base_valid.sort_values(["date_parsed", "review_id", "source_row"], kind="stable")
        dup = base_valid["review_id"].duplicated(keep="first")
        duplicate_rows = base_valid[dup].copy()
        duplicate_rows["quarantine_reason"] = "duplicate review_id"
        quarantined = pd.concat([quarantined, duplicate_rows], ignore_index=True)
        base_valid = base_valid[~dup].copy()

    if "rating" in base_valid:
        numeric = pd.to_numeric(base_valid["rating"], errors="coerce")
        bad = numeric.notna() & ((numeric < 1) | (numeric > 5) | (numeric % 1 != 0))
        if bad.any():
            warnings.append(f"{int(bad.sum())} invalid rating value(s) converted to null.")
        base_valid["rating"] = numeric.where(~bad & numeric.between(1, 5), pd.NA).astype("Int64")
    if "helpful_votes" in base_valid:
        numeric = pd.to_numeric(base_valid["helpful_votes"], errors="coerce")
        bad = numeric.notna() & ((numeric < 0) | (numeric % 1 != 0))
        if bad.any():
            warnings.append(f"{int(bad.sum())} invalid helpful_votes value(s) converted to null.")
        base_valid["helpful_votes"] = numeric.where(~bad & (numeric >= 0), pd.NA).astype("Int64")
    if "developer_replied" in base_valid:
        normalized = base_valid["developer_replied"].astype("string").str.strip().str.lower()
        mapping = {"yes": True, "no": False, "true": True, "false": False, "1": True, "0": False}
        invalid = normalized.notna() & ~normalized.isin(mapping)
        if invalid.any():
            warnings.append(f"{int(invalid.sum())} invalid developer_replied value(s) converted to null.")
        base_valid["developer_replied"] = normalized.map(mapping).astype("boolean")

    base_valid = base_valid.drop(columns=["date"], errors="ignore").rename(columns={"date_parsed": "date"})
    min_date = min(base_valid["date"]) if len(base_valid) else None
    max_date = max(base_valid["date"]) if len(base_valid) else None
    return {
        "input_rows": len(df),
        "valid_rows": len(base_valid),
        "quarantined_rows": len(quarantined),
        "duplicate_ids": duplicate_ids,
        "date_min": min_date,
        "date_max": max_date,
        "warnings": warnings,
        "valid": base_valid.drop(columns=["quarantine_reason"], errors="ignore").reset_index(drop=True),
        "quarantined": quarantined.reset_index(drop=True),
    }
