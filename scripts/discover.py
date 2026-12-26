#!/usr/bin/env python3
"""Read-only public opportunity discovery. Never submits entries or claims."""
import hashlib, html, json, re, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

OUT = Path("data/discoveries.json")
NOW = datetime.now(timezone.utc).isoformat()
items, errors = [], []

def request(url, data=None, content_type=None):
    headers = {"User-Agent": "FreeValueIntelligenceEngine/1.0 (+read-only public opportunity index)"}
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as response:
        return response.read()

# Official federal funding listings. Grant eligibility is never inferred from keywords.
for keyword in ["veteran", "individual", "workforce training", "small business", "housing"]:
    try:
        payload = json.dumps({
            "rows": 30, "startRecordNum": 0, "keyword": keyword,
            "oppStatuses": "posted"
        }).encode()
        raw = json.loads(request("https://api.grants.gov/v1/api/search2", payload, "application/json"))
        if raw.get("errorcode") != 0:
            raise ValueError("Grants.gov API returned a non-zero error code")
        for hit in raw.get("data", {}).get("oppHits", []):
            ident = str(hit.get("id", "")).strip()
            if not ident:
                continue
            items.append({
                "id": "grants-" + ident,
                "title": hit.get("title") or "Untitled federal funding opportunity",
                "category": "Federal grant — eligibility review",
                "url": "https://www.grants.gov/search-results-detail/" + ident,
                "source": "Grants.gov public API",
                "sourceUrl": "https://www.grants.gov/",
                "summary": "Federal funding listing. Applicant eligibility, costs, match requirements, and whether individuals may apply are NOT verified by this index.",
                "status": hit.get("oppStatus", "posted"),
                "closeDate": hit.get("closeDate", ""),
                "agency": hit.get("agencyName", ""),
                "discoveredAt": NOW,
                "verification": "Official listing; applicant eligibility unverified"
            })
    except Exception as exc:
        errors.append("Grants.gov (" + keyword + "): " + str(exc)[:180])

# Curated third-party sweepstakes index. Every item remains unverified until its sponsor rules are checked.
feed_url = "https://www.infinitesweeps.com/RSS/"
try:
    xml = request(feed_url)
    root = ET.fromstring(xml)
    for node in root.findall(".//item")[:100]:
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        desc = html.unescape(re.sub(r"<[^>]+>", " ", node.findtext("description") or ""))
        desc = " ".join(desc.split())[:420]
        if not title or not link.startswith(("https://", "http://")):
            continue
        items.append({
            "id": "sweep-" + hashlib.sha256(link.encode()).hexdigest()[:16],
            "title": title,
            "category": "Sweepstakes — rules review required",
            "url": link,
            "source": "Infinite Sweeps RSS (third-party index)",
            "sourceUrl": "https://www.infinitesweeps.com/feeds/",
            "summary": desc or "Third-party listing. Open sponsor's official rules and confirm free entry, eligible states, deadline, and no purchase requirement.",
            "status": "listed",
            "closeDate": "",
            "agency": "",
            "discoveredAt": NOW,
            "verification": "Not sponsor-verified by this app"
        })
except Exception as exc:
    errors.append("Infinite Sweeps RSS: " + str(exc)[:180])

# Deduplicate by canonical opportunity URL; preserve one result per listing.
dedup = {}
for item in items:
    key = item["url"].split("#", 1)[0].rstrip("/")
    dedup[key] = item

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({
    "generatedAt": NOW,
    "count": len(dedup),
    "sources": [
        {"name": "Grants.gov", "url": "https://www.grants.gov/", "type": "Official federal API"},
        {"name": "Infinite Sweeps", "url": "https://www.infinitesweeps.com/feeds/", "type": "Third-party sweepstakes RSS"}
    ],
    "items": sorted(dedup.values(), key=lambda x: x.get("closeDate") or "9999-99-99"),
    "errors": errors
}, indent=2), encoding="utf-8")
print(f"Wrote {len(dedup)} discovery records; {len(errors)} source errors.")
if not dedup:
    print("No listings retrieved; the pipeline still publishes an empty, timestamped result.")
