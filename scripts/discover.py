#!/usr/bin/env python3
"""Read-only public opportunity discovery. Never submits entries or claims."""
import hashlib, html, json, re, urllib.request
from html.parser import HTMLParser
from datetime import datetime, timezone, date
from pathlib import Path
from xml.etree import ElementTree as ET

OUT = Path("data/discoveries.json")
NOW = datetime.now(timezone.utc).isoformat()
items, errors = [], []

from datetime import datetime, timezone, date

def classify_eligibility(title, summary, category):
    text = ' '.join((title or '', summary or '', category or '')).lower()
    if re.search(r'individuals? (are |may be |can be )?(not eligible|ineligible)|organizations only|nonprofits? only|government entities only', text):
        return 'organization', 'Organization-only wording detected; confirm official rules'
    if re.search(r'small business|business owners?|entrepreneurs?', text):
        return 'business', 'Business-oriented wording; requirements unverified'
    if re.search(r'individual|person|household|resident|worker|job seeker|student|veteran', text):
        return 'individual-review', 'Individual-oriented wording; official eligibility still unverified'
    return 'unknown', 'Applicant type not established from listing text'

def normalize_deadline(value, today=None):
    raw = str(value or '').strip()
    if not raw: return '', 'none'
    today = today or datetime.now(timezone.utc).date()
    try: parsed = date.fromisoformat(raw[:10])
    except ValueError:
        try: parsed = datetime.strptime(raw, '%m/%d/%Y').date()
        except ValueError: return '', 'invalid'
    if parsed.year > today.year + 5: return '', 'anomalous'
    if parsed < today: return parsed.isoformat(), 'expired'
    return parsed.isoformat(), 'open'

def annotate_quality(item):
    eligibility, note = classify_eligibility(item.get('title'), item.get('summary'), item.get('category'))
    close, date_state = normalize_deadline(item.get('closeDate'))
    item['closeDate'], item['dateState'] = close, date_state
    item['eligibility'], item['eligibilityNote'] = eligibility, note
    source = str(item.get('source', '')).lower()
    score = 35 if 'grants.gov' in source else 15 if ('infinite sweeps' in source or 'freeflys' in source) else 20
    score += 15 if str(item.get('url', '')).startswith('https://') else 0
    score += 10 if item.get('title') else 0
    score += 10 if item.get('summary') else 0
    score += 10 if date_state in ('open', 'none') else 0
    score -= 20 if date_state in ('invalid', 'anomalous') else 0
    item['qualityScore'] = max(0, min(100, score))
    item['qualityLabel'] = 'Higher confidence source' if score >= 65 else 'Review source and details' if score >= 40 else 'Low confidence / incomplete'
    return item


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

# Official resource finders are directories, not claims of current benefits.
items.extend([
    {'id':'resource-usa-benefits','title':'USA.gov Benefits Finder','category':'Official resource directory — benefits','url':'https://www.usa.gov/benefit-finder','source':'USA.gov','sourceUrl':'https://www.usa.gov/','summary':'Official federal benefits finder. Eligibility and funding vary by program.','status':'directory','closeDate':'','agency':'U.S. General Services Administration','discoveredAt':NOW,'verification':'Official government directory; each program requires eligibility review'},
    {'id':'resource-careeronestop','title':'CareerOneStop Training Finder','category':'Official resource directory — workforce training','url':'https://www.careeronestop.org/LocalHelp/EmploymentAndTraining/find-WIOA-training-programs.aspx','source':'CareerOneStop / U.S. Department of Labor','sourceUrl':'https://www.careeronestop.org/','summary':'Search workforce training programs. Confirm local availability, tuition, fees, funding, and eligibility with the provider.','status':'directory','closeDate':'','agency':'U.S. Department of Labor','discoveredAt':NOW,'verification':'Official government directory; program eligibility varies'},
    {'id':'resource-texas-unclaimed','title':'Texas Unclaimed Property Search','category':'Official resource directory — unclaimed property','url':'https://claimittexas.gov/','source':'Texas Comptroller of Public Accounts','sourceUrl':'https://comptroller.texas.gov/','summary':'Search the official Texas unclaimed property program. A result is not proof of ownership; identity and documentation are required.','status':'directory','closeDate':'','agency':'Texas Comptroller of Public Accounts','discoveredAt':NOW,'verification':'Official state portal; ownership must be proven'},
    {'id':'resource-211-texas','title':'Texas 2-1-1 Assistance Directory','category':'Official resource directory — local assistance','url':'https://www.211texas.org/','source':'Texas Health and Human Services','sourceUrl':'https://www.hhs.texas.gov/','summary':'Find local health and human-services resources. Availability and eligibility vary by provider and location.','status':'directory','closeDate':'','agency':'Texas Health and Human Services','discoveredAt':NOW,'verification':'Official state-supported directory; provider eligibility varies'}
])
items = [annotate_quality(item) for item in items]

# Deduplicate by canonical opportunity URL; preserve one result per listing.
dedup = {}
for item in items:
    key = item["url"].split("#", 1)[0].rstrip("/")
    dedup[key] = item

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({
    "generatedAt": NOW,
    "count": len(dedup),
    "qualitySummary": {
        "higherConfidence": sum(1 for x in dedup.values() if x.get("qualityScore", 0) >= 65),
        "needsReview": sum(1 for x in dedup.values() if 40 <= x.get("qualityScore", 0) < 65),
        "lowConfidence": sum(1 for x in dedup.values() if x.get("qualityScore", 0) < 40),
        "expired": sum(1 for x in dedup.values() if x.get("dateState") == "expired"),
        "anomalousDates": sum(1 for x in dedup.values() if x.get("dateState") == "anomalous")
    },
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
