import re
from datetime import datetime, timezone, date

def classify_eligibility(title, summary, category):
    # Only interpret applicant language from the actual title/category. The generated
    # boilerplate summary explicitly says "individuals may apply" and must not create
    # a false individual-eligibility classification.
    text = " ".join((title or "", category or "")).lower()
    if re.search(r"individuals? (are |may be |can be )?(not eligible|ineligible)|organizations only|nonprofits? only|government entities only|eligible organizations", text):
        return "organization", "Organization-only wording detected; confirm official rules"
    if re.search(r"small business|business owners?|entrepreneurs?", text):
        return "business", "Business-oriented wording; requirements unverified"
    if re.search(r"\b(individual|person|household|resident|worker|job seeker|student|veteran)\b", text):
        return "individual-review", "Individual-oriented wording; official eligibility still unverified"
    return "unknown", "Applicant type not established from listing text"

def normalize_deadline(value, today=None):
    raw = str(value or "").strip()
    if not raw:
        return "", "none"
    today = today or datetime.now(timezone.utc).date()
    try:
        parsed = date.fromisoformat(raw[:10])
    except ValueError:
        try:
            parsed = datetime.strptime(raw, "%m/%d/%Y").date()
        except ValueError:
            return "", "invalid"
    if parsed.year > today.year + 5:
        return "", "anomalous"
    if parsed < today:
        return parsed.isoformat(), "expired"
    return parsed.isoformat(), "open"

def annotate_quality(item):
    eligibility, note = classify_eligibility(item.get("title"), item.get("summary"), item.get("category"))
    close, date_state = normalize_deadline(item.get("closeDate"))
    item["closeDate"], item["dateState"] = close, date_state
    item["eligibility"], item["eligibilityNote"] = eligibility, note
    source = str(item.get("source", "")).lower()
    if "grants.gov" in source:
        score = 35
    elif "official program" in source or "government" in source:
        score = 25
    else:
        score = 15
    score += 15 if str(item.get("url", "")).startswith("https://") else 0
    score += 10 if item.get("title") else 0
    score += 10 if item.get("summary") else 0
    score += 10 if date_state in ("open", "none") else 0
    score -= 20 if date_state in ("invalid", "anomalous") else 0
    item["qualityScore"] = max(0, min(100, score))
    item["qualityLabel"] = "Higher confidence source" if score >= 65 else "Review source and details" if score >= 40 else "Low confidence / incomplete"
    return item
