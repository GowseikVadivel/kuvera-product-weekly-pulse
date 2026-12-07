from datetime import date

# Official Kuvera sources. Re-check before demos because pricing can change.
OFFICIAL_SOURCES = [
    {
        "title": "Kuvera by CRED — US Stocks Pricing",
        "url": "https://kuvera.in/us-stocks/pricing",
        "domain": "kuvera.in",
        "source_type": "Official pricing page",
        "supports": "Brokerage, GST, platform/AMC, withdrawal, bank remittance and FX-spread disclosures.",
    },
    {
        "title": "Kuvera — Global Access disclosure",
        "url": "https://kuvera.in/global-access",
        "domain": "kuvera.in",
        "source_type": "Official product/regulatory disclosure",
        "supports": "Account structure and disclosed charges for its Global Access offering.",
    },
]

# Match customer wording flexibly. We look for FX/currency context plus cost/rate
# context; not every occurrence of the generic word 'bank' qualifies.
FX_CONTEXT = (
    "exchange rate", "usd-inr", "inr-usd", "currency conversion", "forex",
    "fx", "dollar rate", "rupee rate", "usd", "inr", "currency", "conversion",
    "remittance", "depositing money", "withdrawal rate", "market rate"
)
COST_CONTEXT = (
    "fee", "fees", "charge", "charges", "markup", "mark up", "spread", "cost",
    "costs", "charging", "charged", "charging more", "higher rate", "lose money",
    "bank rate", "bank charges", "remittance fee"
)

def detect_fee_issue(reviews):
    """Detect selected-window FX/fee concerns using robust phrase groups."""
    if reviews is None or len(reviews) == 0:
        return None
    matches = []
    for _, row in reviews.iterrows():
        text = str(row.get("review_text", "")).strip()
        low = " ".join(text.lower().replace("–", "-").replace("—", "-").split())
        has_fx = any(term in low for term in FX_CONTEXT)
        has_cost = any(term in low for term in COST_CONTEXT)
        # Avoid unrelated generic 'cost' statements: require FX context too.
        if has_fx and has_cost:
            try:
                rating = int(row["rating"]) if str(row.get("rating", "")).lower() not in ("<na>", "nan", "none", "") else None
            except (TypeError, ValueError):
                rating = None
            matches.append({
                "review_id": str(row.get("review_id", "")),
                "date": str(row.get("date", "")),
                "rating": rating,
                "quote": text,
            })
    if not matches:
        return None
    return {
        "issue_id": "fx_conversion_rate_and_charge_transparency",
        "label": "Confusion about USD–INR conversion rates and conversion charges",
        "evidence_count": len(matches),
        "evidence": matches,
        "interpretation": (
            "Reviewers report perceived differences between displayed exchange rates and "
            "market/bank benchmarks and ask about conversion charges. This is customer "
            "perception—not proof of an incorrect rate, hidden fee, or platform markup."
        ),
    }

def build_fee_explainer(issue, checked_on=None):
    checked_on = checked_on or date.today().isoformat()
    if not issue or not issue.get("evidence"):
        return {
            "status": "blocked_no_evidence",
            "bullets": [],
            "sources": OFFICIAL_SOURCES,
            "last_checked": checked_on,
            "message": (
                "No FX/fee-related review matched the selected date window. "
                "Official pricing links are still shown below as reference; this is not "
                "a review-derived explanation."
            ),
        }

    bullets = [
        "Kuvera’s current US Stocks pricing page lists brokerage at 0.25% per order, capped at $25, plus 18% GST on brokerage.",
        "The pricing page states no account-opening charge, no annual maintenance/platform fee, and no Kuvera withdrawal fee; GST on currency conversion and bank charges may apply.",
        "Kuvera states that the investor’s bank may charge a remittance fee and include its FX spread in the exchange rate offered.",
        "The pricing page describes GST on currency conversion as applying to a slab-based value determined under GST rules; it is not described as 18% of the full remittance.",
        "A review reporting a rate difference cannot establish the precise bank quote, applied spread, tax calculation, or whether a transaction was processed incorrectly. Compare the app rate and itemized confirmation with the bank/remittance receipt.",
    ]
    return {
        "status": "grounded",
        "issue": issue["label"],
        "evidence_count": issue["evidence_count"],
        "evidence": issue["evidence"],
        "bullets": bullets,
        "sources": OFFICIAL_SOURCES,
        "last_checked": checked_on,
        "limitations": [
            "This explanation addresses reported FX/conversion-cost concerns only.",
            "It does not assert Kuvera or a bank made an error.",
            "The official pricing page is live and may change; revisit it before external publication.",
            "The separate Global Access disclosure may refer to an account/product route; verify applicability to the user's specific product journey.",
        ],
    }

def validate_fee_explainer(explainer):
    errors = []
    if explainer.get("status") != "grounded":
        return ["Explainer is not evidence-grounded."]
    bullets = explainer.get("bullets", [])
    if not bullets or len(bullets) > 6:
        errors.append("Explainer must contain between 1 and 6 bullets.")
    if len(explainer.get("sources", [])) < 2:
        errors.append("At least two official sources are required.")
    for src in explainer.get("sources", []):
        if src.get("domain") != "kuvera.in" or not src.get("url", "").startswith("https://kuvera.in/"):
            errors.append("Source must be an HTTPS official Kuvera URL.")
    if not explainer.get("last_checked"):
        errors.append("Last checked date is required.")
    joined = " ".join(bullets).lower()
    forbidden = ["you were charged incorrectly", "kuvera overcharged", "kuvera hidden fee"]
    if any(term in joined for term in forbidden):
        errors.append("Unsupported accusatory claim detected.")
    return errors
