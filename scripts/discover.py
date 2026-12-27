#!/usr/bin/env python3
"""Read-only public opportunity discovery. Never submits entries or claims."""
import hashlib, html, json, re, urllib.request
from html.parser import HTMLParser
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

# Free sample directory. This is discovery only: every offer must be checked at the brand's official page.
class SampleListingParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.in_article = False; self.heading_depth = 0
        self.current = None; self.items = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "article":
            self.in_article = True; self.current = {"title": "", "url": ""}
        elif self.in_article and tag in ("h2", "h3") and ("entry-title" in classes or not self.current.get("title")):
            self.heading_depth += 1
        elif self.in_article and self.heading_depth and tag == "a" and attrs.get("href"):
            self.current["url"] = attrs["href"]
    def handle_endtag(self, tag):
        if tag in ("h2", "h3") and self.heading_depth:
            self.heading_depth -= 1
        elif tag == "article" and self.in_article:
            title = " ".join(self.current.get("title", "").split())
            url = self.current.get("url", "")
            if title and url.startswith("https://"):
                self.items.append((title, url))
            self.in_article = False; self.current = None
    def handle_data(self, data):
        if self.in_article and self.heading_depth and self.current is not None:
            self.current["title"] += data

try:
    page = request("https://www.freeflys.com/free-samples/")
    parser = SampleListingParser()
    parser.feed(page.decode("utf-8", errors="replace"))
    for title, link in parser.items[:100]:
        items.append({
            "id": "sample-" + hashlib.sha256(link.encode()).hexdigest()[:16],
            "title": title,
            "category": "Free sample — official offer review required",
            "url": link,
            "source": "Freeflys sample directory",
            "sourceUrl": "https://www.freeflys.com/free-samples/",
            "summary": "Sample-directory lead only. Open the brand's official offer and confirm availability, free shipping, eligibility, limits, privacy terms and that no paid trial or purchase is required.",
            "status": "listed",
            "closeDate": "",
            "agency": "",
            "discoveredAt": NOW,
            "verification": "Directory listing; brand offer not independently verified"
        })
    if not parser.items:
        errors.append("Freeflys: page loaded but no sample cards were parsed; check source markup")
except Exception as exc:
    errors.append("Freeflys sample directory: " + str(exc)[:180])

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
        {"name": "Infinite Sweeps", "url": "https://www.infinitesweeps.com/feeds/", "type": "Third-party sweepstakes RSS"},
        {"name": "Freeflys", "url": "https://www.freeflys.com/free-samples/", "type": "Third-party free-sample directory; listings require brand verification"}
    ],
    "items": sorted(dedup.values(), key=lambda x: x.get("closeDate") or "9999-99-99"),
    "errors": errors
}, indent=2), encoding="utf-8")
print(f"Wrote {len(dedup)} discovery records; {len(errors)} source errors.")
if not dedup:
    print("No listings retrieved; the pipeline still publishes an empty, timestamped result.")
