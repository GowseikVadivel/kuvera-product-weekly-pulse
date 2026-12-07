import re
import os
import json
import urllib.request
import urllib.error
from datetime import date

def _word_count(text):
    return len(re.findall(r"\b[\w’'-]+\b", str(text)))

def _groq_refine_pulse(draft):
    """Optional evidence-preserving refinement using Groq's OpenAI-compatible API."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return draft, "Built-in evidence-based draft (Groq not configured)"
    model = os.getenv("GROQ_MODEL", "qwen/qwen3-32b").strip()
    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": (
                "You are a product insights analyst. Improve clarity and concision of this weekly product pulse. "
                "Preserve every factual number, review ID, quoted text, theme and caveat exactly; do not add claims. "
                "Keep required headings Top themes, Customer evidence, Key observation, Product actions. "
                "Return only the revised Markdown, maximum 250 words."
            )},
            {"role": "user", "content": draft}
        ]
    }
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=35) as response:
            result = json.loads(response.read().decode("utf-8"))
        refined = result["choices"][0]["message"]["content"].strip()
        if refined and _word_count(refined) <= 250 and all(h in refined for h in ("Top themes", "Customer evidence", "Key observation", "Product actions")):
            return refined, f"Groq · {model}"
        return draft, f"Built-in fallback (Groq output failed validation: {model})"
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, KeyError, IndexError, ValueError, TypeError):
        return draft, f"Built-in fallback (Groq unavailable: {model})"

def generate_product_pulse(metrics, themes, fee_issue, fee_explainer, quotes, period_start, period_end):
    """Build a concise evidence-tied pulse (<=250 words) with editable sections."""
    top = themes.get("top_themes", [])[:3]
    lines = [
        f"**Weekly Product Pulse | {period_start}–{period_end}**",
        f"**Coverage:** {metrics.get('review_count',0)} reviews; average rating {metrics.get('average_rating','N/A')}; "
        f"{metrics.get('positive_pct',0)}% positive (4–5★), {metrics.get('negative_pct',0)}% negative (1–2★).",
        "",
        "**Top themes**"
    ]
    for t in top:
        lines.append(f"- {t['theme']}: {t['count']} reviews ({t['share_pct']}%); mean rating {t.get('avg_rating','N/A')}.")
    lines += ["", "**Customer evidence**"]
    for q in quotes[:3]:
        # A verbatim excerpt bounded for readability; original review remains available via evidence view.
        quote = str(q["quote"]).strip()
        if len(quote) > 110:
            quote = quote[:107].rstrip() + "…"
        lines.append(f'- “{quote}” ({q["review_id"]}, {q["rating"]}★)')
    lines += ["", "**Key observation**"]
    if fee_issue:
        lines.append(
            f"- Reviews indicate a possible comprehension/transparency gap around {fee_issue['label'].lower()} "
            f"({fee_issue['evidence_count']} matching review(s)); this is user perception, not proof of incorrect billing."
        )
    elif top:
        lines.append(f"- Feedback is concentrated in {top[0]['theme'].lower()} ({top[0]['share_pct']}% of the selected window); "
                     "validate whether this reflects a persistent product issue before prioritizing.")
    else:
        lines.append("- No reliable theme signal in this period; avoid drawing a trend conclusion.")
    lines += ["", "**Product actions**",
        "- Instrument the leading issue: add a funnel/event or support tag and baseline its incidence.",
        "- Review representative low-rating cases with Product and Support; confirm root cause before changing UX.",
        "- Test a targeted in-product clarification or help-content update; measure contact rate and task completion."]
    if fee_explainer and fee_explainer.get("status")=="grounded":
        lines += ["", "**Support follow-up**", "- Reuse the reviewed fee explainer; verify source freshness before customer-facing publication."]
    draft="\n".join(lines)
    draft, generation_mode = _groq_refine_pulse(draft)
    # Hard ceiling; omit least-critical support-follow-up section if needed, then trim quotes.
    if _word_count(draft)>250 and "**Support follow-up**" in draft:
        draft=draft.split("\n**Support follow-up**")[0]
    return {
        "period_start":str(period_start),"period_end":str(period_end),
        "body":draft,"word_count":_word_count(draft),
        "source_review_ids":[q["review_id"] for q in quotes[:3]],
        "top_theme_names":[t["theme"] for t in top],
        "generated_on":date.today().isoformat(),
        "generation_mode": generation_mode,
    }

def validate_product_pulse(pulse, themes, metrics):
    errors=[]
    if pulse.get("word_count",999)>250:
        errors.append("Product pulse exceeds 250 words.")
    if pulse.get("word_count") != _word_count(pulse.get("body","")):
        errors.append("Word-count metadata does not match body.")
    expected=[t["theme"] for t in themes.get("top_themes",[])[:3]]
    if pulse.get("top_theme_names") != expected:
        errors.append("Pulse top themes do not match analysis output.")
    if metrics.get("review_count",0)<=0:
        errors.append("Cannot publish a pulse without eligible reviews.")
    for required in ["Top themes","Customer evidence","Key observation","Product actions"]:
        if required not in pulse.get("body",""):
            errors.append(f"Required section missing: {required}")
    return errors
