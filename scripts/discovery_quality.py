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

# Public index evidence is intentionally separate from local user decisions.
EVIDENCE_SCHEMA_VERSION = 1

def classify_evidence(item, today=None):
    """Describe only the public evidence available; never establish approval or eligibility."""
    from urllib.parse import urlsplit

    today = today or datetime.now(timezone.utc).date()
    def host(url):
        try:
            p = urlsplit(str(url or ""))
            return p.hostname.lower() if p.scheme == "https" and p.hostname and not p.username and not p.password else ""
        except (ValueError, TypeError):
            return ""

    source = str(item.get("source") or "")
    listing_host = host(item.get("url"))
    directory = item.get("status") == "directory"
    if directory:
        kind = "directory"
    elif source == "Grants.gov public API" and listing_host in ("grants.gov", "www.grants.gov"):
        kind = "official-listing"
    elif source == "FTC active refund notices" and listing_host in ("ftc.gov", "www.ftc.gov"):
        kind = "official-listing"
    elif source == "Sponsor campaign library (previously located)":
        kind = "previously-located"
    elif "(third-party index)" in source or source in ("Freeflys sample directory", "TrySpree by-mail sample listing"):
        kind = "third-party-listing"
    else:
        kind = "unclassified-listing"

    # Preserve invalid/anomalous source dates even after quality normalization erased them.
    close, state = normalize_deadline(item.get("closeDate"), today)
    if item.get("dateState") in ("invalid", "anomalous"):
        close, state = "", item["dateState"]
    offer, offer_state = normalize_deadline(item.get("sampleOfferDeadline"), today)
    if directory:
        deadline_state, deadline = "not-applicable", ""
    elif state in ("invalid", "anomalous") or offer_state in ("invalid", "anomalous"):
        deadline_state, deadline = "invalid", ""
    elif close and offer and close != offer:
        deadline_state, deadline = "conflicting", ""
    elif close or offer:
        deadline = close or offer
        deadline_state = "expired" if deadline < today.isoformat() else "date-reported"
    else:
        deadline_state, deadline = "not-reported", ""

    cost = item.get("sampleCostEvidence")
    try:
        checked_date = date.fromisoformat(str(item.get("sampleCheckedOn") or ""))
        checked = checked_date.isoformat()
        fresh = 0 <= (today - checked_date).days <= 14
    except ValueError:
        checked, fresh = "", False
    official_cost = bool(item.get("sampleEvidenceType") == "official" and
                         host(item.get("sampleEvidenceUrl")) and fresh and
                         item.get("sampleRoute") in ("direct", "manual", "program"))
    if directory:
        cost_state = "not-applicable"
    elif cost == "fee-required":
        # A fee warning is never converted into a free or review-ready record.
        cost_state = "known-fee"
    elif not cost:
        cost_state = "unknown"
    elif cost not in ("unknown", "free-item", "free-delivery"):
        cost_state = "unrecognized"
    elif official_cost and cost == "free-delivery":
        cost_state = "source-reports-free-delivery"
    elif official_cost and cost == "free-item":
        cost_state = "source-reports-free-item"
    else:
        cost_state = "unknown"
    # No public scan can establish the user's own zero-cost or eligibility decision.
    return {
        "schemaVersion": EVIDENCE_SCHEMA_VERSION,
        "sourceKind": kind,
        "eligibilityState": "not-applicable" if directory else "unverified",
        "costState": cost_state,
        "deadlineState": deadline_state,
        "deadline": deadline,
        "costCheckedOn": checked if official_cost else "",
        "userVerificationState": "not-applicable" if directory else "not-verified",
    }


def evidence_summary(records):
    from collections import Counter
    rows = [x["evidence"] for x in records]
    return {
        "schemaVersion": EVIDENCE_SCHEMA_VERSION,
        "sourceRecords": len(rows),
        "sourceKinds": dict(Counter(x["sourceKind"] for x in rows)),
        "costStates": dict(Counter(x["costState"] for x in rows)),
        "deadlineStates": dict(Counter(x["deadlineState"] for x in rows)),
        "userVerificationStates": dict(Counter(x["userVerificationState"] for x in rows)),
    }


# Keep aggregate expiration aligned with the public-evidence contract, including
# source-reported alternate sample deadlines. Retain legacy quality score fields.
def quality_summary(records):
    return {
        "higherConfidence": sum(1 for x in records if x.get("qualityScore", 0) >= 65),
        "needsReview": sum(1 for x in records if 40 <= x.get("qualityScore", 0) < 65),
        "lowConfidence": sum(1 for x in records if x.get("qualityScore", 0) < 40),
        "expired": sum(1 for x in records if x["evidence"]["deadlineState"] == "expired"),
        "anomalousDates": sum(1 for x in records if x.get("dateState") == "anomalous"),
    }
