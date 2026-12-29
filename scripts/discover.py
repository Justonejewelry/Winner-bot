#!/usr/bin/env python3
"""Read-only public opportunity discovery. Never submits entries or claims."""
import hashlib
import html
import json
import re
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

from discovery_quality import annotate_quality
from intelligence import canonical_url, enrich

OUT = Path("data/discoveries.json")
NOW = datetime.now(timezone.utc).isoformat()
items, errors, source_counts, source_results = [], [], {}, {}
try:
    previous = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
except (OSError, ValueError):
    previous = {}


def source_result(name, url, status, count):
    source_results[name] = {"name": name, "url": url, "status": status, "recordsSeen": count}


def request(url, data=None, content_type=None):
    headers = {"User-Agent": "WinnerBot/2.0 (+read-only public opportunity index)"}
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as response:
        body = response.read(5_000_001)
        if len(body) > 5_000_000:
            raise ValueError("Public source response exceeded the 5 MB limit")
        return body

def add_item(item):
    item.setdefault("discoveredAt", NOW)
    items.append(item)
    source_counts[item.get("source", "Unknown source")] = source_counts.get(item.get("source", "Unknown source"), 0) + 1

def local_text(node, name):
    for child in list(node):
        if child.tag.rsplit("}", 1)[-1] == name:
            return "".join(child.itertext()).strip()
    return ""

def parse_feed(url):
    root = ET.fromstring(request(url))
    nodes = root.findall(".//item") or [n for n in root.iter() if n.tag.rsplit("}", 1)[-1] == "entry"]
    parsed = []
    for node in nodes:
        title = local_text(node, "title")
        link = local_text(node, "link")
        if not link:
            for child in list(node):
                if child.tag.rsplit("}", 1)[-1] == "link":
                    link = child.attrib.get("href", "")
                    if link:
                        break
        description = local_text(node, "description") or local_text(node, "summary") or local_text(node, "content")
        description = html.unescape(re.sub(r"<[^>]+>", " ", description))
        description = " ".join(description.split())[:700]
        if title and link.startswith(("https://", "http://")):
            parsed.append((title, link, description))
    return parsed

# Grants.gov: multiple focused searches and pagination instead of repeatedly taking only
# the first 30 matches from five broad queries. Results remain eligibility-unverified.
grant_keywords = [
    "veteran", "workforce training", "small business", "housing",
    "student", "rural", "community development", "technology"
]
grant_ids = set()
grant_failures = 0
grant_successes = 0
for keyword in grant_keywords:
    try:
        for page in range(2):
            payload = json.dumps({
                "rows": 30, "startRecordNum": page * 30,
                "keyword": keyword, "oppStatuses": "posted"
            }).encode()
            raw = json.loads(request(
                "https://api.grants.gov/v1/api/search2", payload, "application/json"
            ))
            if raw.get("errorcode") != 0:
                raise ValueError("Grants.gov API returned a non-zero error code")
            hits = raw.get("data", {}).get("oppHits", [])
            grant_successes += 1
            for hit in hits:
                ident = str(hit.get("id", "")).strip()
                if not ident or ident in grant_ids:
                    continue
                grant_ids.add(ident)
                add_item({
                    "id": "grants-" + ident,
                    "title": hit.get("title") or "Untitled federal funding opportunity",
                    "category": "Federal grant — eligibility review",
                    "url": "https://www.grants.gov/search-results-detail/" + ident,
                    "source": "Grants.gov public API",
                    "sourceUrl": "https://www.grants.gov/",
                    "summary": "Federal funding listing. Applicant eligibility, costs, match requirements, and whether individuals may apply must be checked in the official notice.",
                    "status": hit.get("oppStatus", "posted"),
                    "closeDate": hit.get("closeDate", ""),
                    "agency": hit.get("agencyName", ""),
                    "verification": "Official listing; applicant eligibility unverified"
                })
            if len(hits) < 30:
                break
    except Exception as exc:
        grant_failures += 1
        errors.append("Grants.gov (" + keyword + "): " + str(exc)[:180])
source_result("Grants.gov public API", "https://www.grants.gov/",
              "partial" if grant_failures and grant_successes else "error" if grant_failures else "ok" if grant_ids else "empty",
              len(grant_ids))

# Sweepstakes: separate all-entry, instant-win and daily-entry feeds to widen coverage.
sweep_feeds = [
    ("Infinite Sweeps — All Sweepstakes", "https://www.infinitesweeps.com/RSS/", "All sweepstakes"),
    ("Infinite Sweeps — Instant Wins", "https://www.infinitesweeps.com/RSS/instant-win/", "Instant win"),
    ("Infinite Sweeps — Daily Entry", "https://www.infinitesweeps.com/RSS/daily-entry/", "Daily entry"),
    ("Infinite Sweeps — One Entry", "https://www.infinitesweeps.com/RSS/one-entry/", "One-time entry")
]
for source, url, feed_kind in sweep_feeds:
    full_source = source + " (third-party index)"
    try:
        rows = parse_feed(url)[:150]
        for title, link, description in rows:
            add_item({
                "id": "sweep-" + hashlib.sha256(link.encode()).hexdigest()[:16],
                "title": title,
                "category": "Sweepstakes — " + feed_kind + " — rules review required",
                "url": link,
                "source": source + " (third-party index)",
                "sourceUrl": url,
                "summary": description or "Third-party lead. Open the sponsor's official rules and verify eligibility, entry limits, deadline, no-purchase method and privacy terms.",
                "status": "listed",
                "closeDate": "",
                "agency": "",
                "verification": "Not sponsor-verified by Winner Bot"
            })
        source_result(full_source, url, "ok" if rows else "empty", len(rows))
    except Exception as exc:
        source_result(full_source, url, "error", source_counts.get(full_source, 0))
        errors.append(source + ": " + str(exc)[:180])

# A larger sweepstakes directory is provided as a discovery directory, not misrepresented
# as a feed of individually parsed contests.
add_item({
    "id": "directory-sweepstakes-advantage",
    "title": "Sweepstakes Advantage — New, Daily and Instant-Win Directories",
    "category": "Sweepstakes directory",
    "url": "https://www.sweepsadvantage.com/",
    "source": "Sweepstakes Advantage directory",
    "sourceUrl": "https://www.sweepsadvantage.com/",
    "summary": "Browse newly added, daily-entry, one-time and instant-win contests. These are third-party leads; verify each sponsor's official rules and free-entry method.",
    "status": "directory",
    "closeDate": "",
    "agency": "",
    "verification": "Directory only; individual contests require sponsor-rule review"
})

# Free sample RSS feeds. Every offer remains a lead until the brand's own terms are checked.
sample_feeds = [
    ("Really Free Samples RSS", "https://www.reallyfreesamples.com/rss.xml"),
]
for source, url in sample_feeds:
    try:
        rows = parse_feed(url)[:150]
        for title, link, description in rows:
            add_item({
                "id": "sample-" + hashlib.sha256(link.encode()).hexdigest()[:16],
                "title": title,
                "category": "Free sample — official offer review required",
                "url": link,
                "source": source,
                "sourceUrl": url,
                "summary": description or "Sample-directory lead. Confirm the brand's official offer, availability, shipping, eligibility, fees and privacy terms.",
                "status": "listed",
                "closeDate": "",
                "agency": "",
                "verification": "Third-party directory listing; brand offer not independently verified"
            })
        source_result(source, url, "ok" if rows else "empty", len(rows))
    except Exception as exc:
        source_result(source, url, "error", source_counts.get(source, 0))
        errors.append(source + ": " + str(exc)[:180])

# Freeflys: tolerate markup changes by collecting heading links from articles and nearby cards.
class SampleListingParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.article = False
        self.heading = 0
        self.current = None
        self.items = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "article":
            self.article = True
            self.current = {"title": "", "url": ""}
        elif self.article and tag in ("h2", "h3") and self.current is not None:
            self.heading += 1
        elif self.article and self.heading and tag == "a" and attrs.get("href"):
            self.current["url"] = attrs["href"]

    def handle_endtag(self, tag):
        if tag in ("h2", "h3") and self.heading:
            self.heading -= 1
        elif tag == "article" and self.article:
            title = " ".join((self.current or {}).get("title", "").split())
            url = (self.current or {}).get("url", "")
            if title and url.startswith("https://"):
                self.items.append((title, url))
            self.article = False
            self.current = None

    def handle_data(self, data):
        if self.article and self.heading and self.current is not None:
            self.current["title"] += data

try:
    parser = SampleListingParser()
    parser.feed(request("https://www.freeflys.com/free-samples/").decode("utf-8", errors="replace"))
    for title, link in parser.items[:100]:
        add_item({
            "id": "sample-" + hashlib.sha256(link.encode()).hexdigest()[:16],
            "title": title,
            "category": "Free sample — official offer review required",
            "url": link,
            "source": "Freeflys sample directory",
            "sourceUrl": "https://www.freeflys.com/free-samples/",
            "summary": "Sample-directory lead. Confirm availability, free shipping, eligibility, limits, privacy terms and that no paid trial or purchase is required.",
            "status": "listed",
            "closeDate": "",
            "agency": "",
            "verification": "Directory listing; brand offer not independently verified"
        })
    source_result("Freeflys sample directory", "https://www.freeflys.com/free-samples/", "ok" if parser.items else "empty", min(len(parser.items), 100))
    if not parser.items:
        errors.append("Freeflys: page loaded but no sample cards were parsed; check source markup")
except Exception as exc:
    source_result("Freeflys sample directory", "https://www.freeflys.com/free-samples/", "error", source_counts.get("Freeflys sample directory", 0))
    errors.append("Freeflys sample directory: " + str(exc)[:180])

# Evergreen, official product-testing programs. These are enrollment directories, not
# promises of selection or guaranteed shipments; each program's own terms control.
testing_programs = [
    ("Highlight Product Testing", "https://www.letshighlight.com/product-testers/apply", "Free to join; selected participants receive products and provide feedback. Selection is not guaranteed."),
    ("MESH01 Tester Community", "https://www.mesh01.com/become-a-tester", "Free to join; invitations depend on tester fit. No payment is required to join or receive a test product."),
    ("MIER MiTesting", "https://www.miersports.com/pages/free-product-testing", "Product testing by application; check current program rules and selection requirements."),
    ("Ipsos iSay Product Testing", "https://www.ipsosisay.com/en-us/product-testing", "Members may be invited to product tests and follow-up surveys; rewards and selection vary."),
    ("Peekage Product Sampling", "https://peekage.com/faq", "Free membership with samples and product studies for selected members; some other offer types may involve purchases or cashback."),
]
for title, url, summary in testing_programs:
    add_item({
        "id": "testing-" + hashlib.sha256(url.encode()).hexdigest()[:16],
        "title": title,
        "category": "Free sample / product testing directory",
        "url": url,
        "source": title + " (official program)",
        "sourceUrl": url,
        "summary": summary + " Review the current official terms before joining; Winner Bot does not apply or submit forms.",
        "status": "directory",
        "closeDate": "",
        "agency": "",
        "verification": "Official program page; availability and selection are not guaranteed"
    })

# Official resource finders are directories, not claims of current benefits.
resource_items = [
    ("USA.gov Benefits Finder", "https://www.usa.gov/benefit-finder", "USA.gov", "Official federal benefits finder. Eligibility and funding vary by program."),
    ("CareerOneStop Training Finder", "https://www.careeronestop.org/LocalHelp/EmploymentAndTraining/find-WIOA-training-programs.aspx", "CareerOneStop / U.S. Department of Labor", "Search workforce training programs. Confirm local availability, costs and eligibility."),
    ("Texas Unclaimed Property Search", "https://claimittexas.gov/", "Texas Comptroller of Public Accounts", "Search the official Texas unclaimed property program. A result is not proof of ownership."),
    ("Texas 2-1-1 Assistance Directory", "https://www.211texas.org/", "Texas Health and Human Services", "Find local health and human-services resources. Availability and eligibility vary.")
]
for title, url, source, summary in resource_items:
    add_item({
        "id": "resource-" + hashlib.sha256(url.encode()).hexdigest()[:16],
        "title": title,
        "category": "Official resource directory",
        "url": url,
        "source": source,
        "sourceUrl": url,
        "summary": summary,
        "status": "directory",
        "closeDate": "",
        "agency": source,
        "verification": "Official government directory; program requirements vary"
    })

# Deduplicate by normalized URL while retaining all source attribution.
dedup = {}
for item in items:
    key = canonical_url(item["url"])
    if not key:
        continue
    if key not in dedup:
        dedup[key] = item
    else:
        prior = dedup[key]
        source_names = set(prior.get("alsoFoundAt", []))
        if item.get("source") != prior.get("source"):
            source_names.add(item.get("source", "Unknown source"))
        prior["alsoFoundAt"] = sorted(source_names)
        if len(item.get("summary", "")) > len(prior.get("summary", "")):
            prior["summary"] = item["summary"]

records = list(dedup.values())
for item in records:
    annotate_quality(item)

# Fixed directories are recorded explicitly, not described as live checks.
for item in items:
    name = item.get("source", "Unknown source")
    if name not in source_results:
        source_result(name, item.get("sourceUrl", ""), "directory", source_counts.get(name, 0))
sources = [{"name": x["name"], "url": x["url"],
            "type": "Reference directory (not checked live)" if x["status"] == "directory" else "Public read-only discovery source",
            "recordsSeen": x["recordsSeen"]} for x in sorted(source_results.values(), key=lambda x: x["name"])]
if not records:
    raise SystemExit("No listings retrieved; refusing to publish an empty discovery index.")
OUT.parent.mkdir(parents=True, exist_ok=True)
index = {
    "generatedAt": NOW,
    "count": len(records),
    "qualitySummary": {
        "higherConfidence": sum(1 for x in records if x.get("qualityScore", 0) >= 65),
        "needsReview": sum(1 for x in records if 40 <= x.get("qualityScore", 0) < 65),
        "lowConfidence": sum(1 for x in records if x.get("qualityScore", 0) < 40),
        "expired": sum(1 for x in records if x.get("dateState") == "expired"),
        "anomalousDates": sum(1 for x in records if x.get("dateState") == "anomalous")
    },
    "sources": sources,
    "items": sorted(records, key=lambda x: x.get("closeDate") or "9999-99-99"),
    "errors": errors
}
enrich(index, previous, list(source_results.values()))
temp = OUT.with_suffix(".tmp")
temp.write_text(json.dumps(index, indent=2), encoding="utf-8")
temp.replace(OUT)
print(f"Wrote {len(records)} unique discovery records from {len(sources)} sources; {len(errors)} source errors.")
print(json.dumps(index["intelligence"]["summary"], sort_keys=True))
