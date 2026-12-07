import pandas as pd

def load_reviews(file_obj):
    # Strict UTF-8 first. Do not silently reinterpret text.
    file_obj.seek(0)
    return pd.read_csv(file_obj, encoding="utf-8")
