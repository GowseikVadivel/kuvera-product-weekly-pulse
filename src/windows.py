from datetime import timedelta
import pandas as pd

def window_options():
    return {
        "Last 2 weeks": "0–14 days ago",
        "2–4 weeks": "15–28 days ago",
        "4–8 weeks": "29–56 days ago",
        "8–12 weeks": "57–84 days ago",
        "Custom date range": "Inclusive dates, maximum 12 weeks",
    }

def apply_window(df, choice, analysis_date, custom_start=None, custom_end=None):
    if choice == "Last 2 weeks":
        start, end = analysis_date - timedelta(days=14), analysis_date
    elif choice == "2–4 weeks":
        start, end = analysis_date - timedelta(days=28), analysis_date - timedelta(days=15)
    elif choice == "4–8 weeks":
        start, end = analysis_date - timedelta(days=56), analysis_date - timedelta(days=29)
    elif choice == "8–12 weeks":
        start, end = analysis_date - timedelta(days=84), analysis_date - timedelta(days=57)
    elif choice == "Custom date range":
        if custom_start is None or custom_end is None:
            raise ValueError("Choose both custom start and end dates.")
        start, end = custom_start, custom_end
        if start > end:
            raise ValueError("Start date must be on or before end date.")
        if (end - start).days > 84:
            raise ValueError("Custom range cannot exceed 12 weeks (84 days).")
    else:
        raise ValueError("Unknown review window.")
    if start > analysis_date or end > analysis_date:
        raise ValueError("Review period cannot extend beyond the analysis date.")
    filtered = df[df["date"].between(start, end, inclusive="both")].copy()
    return filtered.reset_index(drop=True), start, end
