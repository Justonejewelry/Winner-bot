"""Conservative, dated sample research. No requests or enrollment are performed."""
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from intelligence import canonical_url
from sweep_links import clean_title, direct_url

SAMPLE_DIRECTORIES = {"freeflys.com", "tryspree.com", "freebies.com", "freestuff.com",
                      "freebie-depot.com", "hip2save.com", "sampleoffers.com"}
TTL_DAYS = 14


def official_url(value, source=""):
    url = direct_url(value, source, allow_root=True)
    # Match the canonical host used by direct_url, including DNS root-dot notation.
    host = (urlsplit(url).hostname or "").lower().rstrip(".")
    return "" if any(host == h or host.endswith("." + h) for h in SAMPLE_DIRECTORIES) else url


def load_sample_registry(path=None):
    try:
        rows = json.loads(Path(path or Path(__file__).resolve().parents[1] / "data" / "sample-offer-links.json").read_text())
        return {(canonical_url(x["listingUrl"]), clean_title(x["title"])): x for x in rows
                if isinstance(x, dict) and canonical_url(x.get("listingUrl")) and x.get("title")}
    except (OSError, ValueError, TypeError, KeyError):
        return {}


def apply_sample_link(item, registry, today=None):
    today = today or date.today()
    if item.get("status") == "directory" or not any(k in item.get("category", "").lower() for k in ("sample", "freebie")):
        return
    source = item.get("url", "")
    row = registry.get((canonical_url(source), clean_title(item.get("title"))))
    if not row:
        return
    try:
        checked = date.fromisoformat(row["checkedOn"])
        deadline = date.fromisoformat(row["deadline"]) if row.get("deadline") else None
    except (ValueError, KeyError, TypeError):
        return
    if checked > today:
        return
    if (today - checked).days > TTL_DAYS:
        item.update(sampleRoute="stale", sampleCheckedOn=str(checked), sampleOfferNote="Previous research requires a new source check.")
        return
    route = row.get("route")
    evidence_type = row.get("evidenceType")
    if route not in ("direct", "manual", "program", "unavailable") or evidence_type not in ("official", "source-reported"):
        return
    offer = official_url(row.get("offerUrl"), source)
    evidence = official_url(row.get("evidenceUrl"), source) if evidence_type == "official" else source
    if not evidence or (route == "direct" and (not offer or evidence_type != "official")):
        return
    if deadline and deadline < today:
        route = "unavailable"
    cost = row.get("costEvidence")
    if cost not in ("free-delivery", "free-item", "unknown") or evidence_type != "official":
        cost = "unknown"
    item.update(sampleRoute=route, sampleOfferUrl=offer if route != "unavailable" else "",
                sampleEvidenceUrl=evidence, sampleEvidenceType=evidence_type, sampleCostEvidence=cost,
                sampleCheckedOn=str(checked), sampleOfferNote=str(row.get("note") or "")[:500],
                sampleOfferDeadline=str(deadline) if deadline else "")
