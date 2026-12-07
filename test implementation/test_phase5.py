from src.product_pulse import generate_product_pulse, validate_product_pulse

def fixture():
    metrics={"review_count":50,"average_rating":4.16,"positive_pct":70.0,"negative_pct":12.0}
    themes={"top_themes":[{"theme":"App experience","count":20,"share_pct":40.0,"avg_rating":4.1},
                          {"theme":"Funds","count":19,"share_pct":38.0,"avg_rating":4.2},
                          {"theme":"Fees","count":6,"share_pct":12.0,"avg_rating":3.0}]}
    quotes=[{"quote":"The app is useful","review_id":"r1","rating":5},
            {"quote":"Rates are unclear","review_id":"r2","rating":1},
            {"quote":"Please improve","review_id":"r3","rating":3}]
    fee={"label":"USD INR conversion fee confusion","evidence_count":1}
    expl={"status":"grounded"}
    return metrics,themes,fee,expl,quotes

def test_pulse_required_sections_and_under_250_words():
    m,t,f,e,q=fixture()
    p=generate_product_pulse(m,t,f,e,q,"2026-11-23","2026-12-07")
    assert p["word_count"]<=250
    assert validate_product_pulse(p,t,m)==[]
    assert "usd inr conversion fee confusion" in p["body"]

def test_pulse_blocks_empty_metrics():
    m,t,f,e,q=fixture()
    m["review_count"]=0
    p=generate_product_pulse(m,t,f,e,q,"x","y")
    assert any("eligible reviews" in x for x in validate_product_pulse(p,t,m))

def test_validation_detects_overlong_edit():
    m,t,f,e,q=fixture()
    p=generate_product_pulse(m,t,f,e,q,"2026-11-23","2026-12-07")
    p["body"] += " " + "word "*260
    p["word_count"]=len(p["body"].split())
    assert any("250" in x for x in validate_product_pulse(p,t,m))
