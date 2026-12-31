#!/usr/bin/env python3
"""Read-only public opportunity discovery. Never submits entries or claims."""
import hashlib
import html
import json
import re
import urllib.error
import urllib.request
from urllib.parse import urljoin, urlsplit
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

from discovery_quality import annotate_quality
from intelligence import canonical_url, enrich
from nationwide import NAUPA, SOCIAL, FTC, state_links, ftc_refunds
from sweep_links import (explicit_links, load_registry, apply_curated_link,
                         retained_campaigns, CAMPAIGN_LIBRARY_NAME, CAMPAIGN_LIBRARY_URL, clean_title)

from sample_links import load_sample_registry, apply_sample_link
from source_adapters import (request, feed_root, ContestCards, TrySpreeCards, safe_campaign_url, FST_FEED, FST_PAGE, TRYSPREE_PAGE, PAUSED_SAMPLE_FEED)

OUT = Path("data/discoveries.json")
NOW = datetime.now(timezone.utc).isoformat()
items, errors, source_counts, source_results = [], [], {}, {}
try:
    previous = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
except (OSError, ValueError):
    previous = {}


def source_result(name, url, status, count, **diagnostics):
    source_results[name] = {"name": name, "url": url, "status": status, "recordsSeen": count, **diagnostics}


def add_item(item):
    item.setdefault("geography", "unknown")
    item.setdefault("discoveredAt", NOW)
    items.append(item)
    source_counts[item.get("source", "Unknown source")] = source_counts.get(item.get("source", "Unknown source"), 0) + 1

def local_text(node, name):
    for child in list(node):
        if child.tag.rsplit("}", 1)[-1] == name:
            return "".join(child.itertext()).strip()
    return ""

def parse_feed(url, include_entry=False):
    root = feed_root(request(url))
    nodes = [n for n in root.iter() if n.tag.rsplit("}", 1)[-1] in ("item", "entry")]
    parsed = []
    for node in nodes:
        title = local_text(node, "title")
        link = local_text(node, "link")
        if not link:
            for child in list(node):
                if child.tag.rsplit("}", 1)[-1] == "link" and child.attrib.get("rel", "alternate") == "alternate":
                    link = child.attrib.get("href", "")
                    if link:
                        break
        markup = local_text(node, "description") or local_text(node, "summary") or local_text(node, "content")
        rich = local_text(node, "encoded") or local_text(node, "content") or markup
        description = html.unescape(re.sub(r"<[^>]+>", " ", markup))
        description = " ".join(description.split())[:700]
        if title and link.startswith(("https://", "http://")):
            parsed.append((title, link, description, explicit_links(rich, link)) if include_entry else (title, link, description))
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
        rows = parse_feed(url, include_entry=True)[:150]
        for title, link, description, entry in rows:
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
                "verification": "Not sponsor-verified by Chica Ching",
                **entry
            })
        source_result(full_source, url, "ok" if rows else "empty", len(rows))
    except Exception as exc:
        source_result(full_source, url, "error", source_counts.get(full_source, 0))
        errors.append(source + ": " + str(exc)[:180])

# Recover the supplementary contest source using its own public HTML cards
# only if the RSS response parsed empty/filtered or was structurally invalid.
FST_NAME = "Free Stuff Times Contests (third-party index)"
try:
    feed_count, fallback_reason, rows = 0, "", []
    try:
        raw_rows = parse_feed(FST_FEED, include_entry=True)[:150]
        feed_count = len(raw_rows)
        rows = [(title, link, description, {**entry, "entryUrl":safe_campaign_url(entry.get("entryUrl"), link)}, "All sweepstakes")
                for title,link,description,entry in raw_rows if safe_campaign_url(entry.get("entryUrl"),link)]
        if not rows:
            fallback_reason = "RSS returned no usable explicit entry links."
    except (ET.ParseError, ValueError):
        fallback_reason = "RSS response was not a parseable feed."
    except urllib.error.HTTPError as exc:
        if exc.code not in (404, 410):
            raise
        fallback_reason = "RSS endpoint no longer available (HTTP "+str(exc.code)+")."
    method, endpoint = "RSS", FST_FEED
    parsed = feed_count
    if fallback_reason:
        method, endpoint = "public HTML fallback", FST_PAGE
        parser = ContestCards(datetime.now(timezone.utc).date())
        parser.feed(request(FST_PAGE).decode("utf-8", errors="replace"))
        rows, parsed = parser.rows[:50], parser.parsed
    for title, link, description, entry, kind in rows:
        add_item({"id":"sweep-"+hashlib.sha256(link.encode()).hexdigest()[:16],
                  "title":title,"category":"Sweepstakes — "+kind+" — rules review required",
                  "url":link,"source":FST_NAME,"sourceUrl":endpoint,"summary":description or "Directory entry link; official terms unverified.",
                  "status":"listed","closeDate":"","agency":"","verification":"Not sponsor-verified by Chica Ching",**entry})
    source_result(FST_NAME,endpoint,"ok" if rows else "filtered" if parsed else "empty",len(rows),
                  method=method,recordsParsed=parsed,reason=fallback_reason+(" No usable explicit campaign links." if not rows else ""))
except Exception as exc:
    source_result(FST_NAME,FST_FEED,"error",0,reason="Source request failed; no alternate access attempted after transport denial.")
    errors.append(FST_NAME+": "+str(exc)[:180])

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
# A merchandise lead must describe an actual item, not merely a signup, prize or service.
def merchandise_lead(title):
    t = title.lower()
    if not re.match(r"^(?:[\d,]+\s+)?free\b", t):
        return False
    if re.search(r"\b(?:gift cards?|cash|money|nielsen|retailer|fetch|sweepstakes|giveaway|winners?|membership|subscription|newsletter|gym|tickets?|download|software|film|admission|screening|amazon vine|companies|birthday freebies|free stuff|free samples by mail|free beauty samples|free perfume samples|free baby stuff)\b", t):
        return False
    return bool(re.search(r"\b(?:sample[s]?|product[s]?|toy[s]?|food|drink|sprite|snack[s]?|bar[s]?|perfume[s]?|parfum|cream|mask|gel|strips|pouches|wipes|kits?|treats|makeup|skincare|boxes?|rinse|pot|shampoo|conditioner|deodorant|body wash|chocolate|candy|lip|serum|saline|socks|laundry bag|ear plugs|calendars?|stickers?|diapers?|photo print)\b", t))

# The historical Really Free Samples RSS has repeatedly returned no usable
# offers; its public site is a directory with mixed-cost/legacy offers, not a
# current claim feed. Preserve its status explicitly, replace with TrySpree.
source_result("Really Free Samples RSS", PAUSED_SAMPLE_FEED, "paused", 0,
              reason="Retired from scheduled checks: repeated empty feed; current item-level offers not verified. Replaced by TrySpree's filtered public card page.")
TRY_NAME = "TrySpree by-mail sample listing"
try:
    parser = TrySpreeCards(merchandise_lead)
    parser.feed(request(TRYSPREE_PAGE).decode("utf-8", errors="replace"))
    for title, link, description in parser.rows[:40]:
        add_item({"id":"sample-"+hashlib.sha256(link.encode()).hexdigest()[:16],"title":title,
                  "category":"Free sample — official offer review required","url":link,"source":TRY_NAME,
                  "sourceUrl":TRYSPREE_PAGE,"summary":description,"status":"listed","closeDate":"","agency":"",
                  "verification":"Third-party listing; brand offer and total $0 not independently verified"})
    source_result(TRY_NAME,TRYSPREE_PAGE,"ok" if parser.rows else "filtered" if parser.parsed else "empty",
                  min(len(parser.rows),40),method="public HTML cards",recordsParsed=parser.parsed,
                  reason="Only physical US mail/online-form cards labeled no purchase; membership, ads and fee-risk methods excluded.")
except Exception as exc:
    source_result(TRY_NAME,TRYSPREE_PAGE,"error",0,reason="Public sample listing request failed.")
    errors.append(TRY_NAME+": "+str(exc)[:180])

# The /free-samples/ landing page is a category directory; the by-mail page
# actually contains individual offers. Limit parsing to the offer-list sections.
SAMPLE_PAGE = "https://www.freeflys.com/free-samples-by-mail/"
class SampleListingParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.heading = None
        self.heading_text = ""
        self.list_active = False
        self.li_depth = 0
        self.anchor = None
        self.items = []
        self.seen = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("h1", "h2", "h3"):
            self.heading = tag
            self.heading_text = ""
            self.anchor = None
        elif tag == "li":
            self.li_depth += 1
        elif self.list_active and self.li_depth and tag == "a" and attrs.get("href"):
            self.anchor = [attrs["href"], ""]

    def handle_endtag(self, tag):
        if self.heading == tag:
            heading = " ".join(self.heading_text.lower().replace("’", "'").split())
            self.list_active = heading.startswith("today's free samples by mail") or heading.startswith("more recent free samples by mail")
            self.heading = None
        elif tag == "li":
            self.li_depth = max(0, self.li_depth - 1)
        elif tag == "a" and self.anchor:
            href, title = self.anchor
            self.anchor = None
            title = " ".join(title.split())
            link = urljoin(SAMPLE_PAGE, href)
            parsed = urlsplit(link)
            if (parsed.scheme == "https" and parsed.hostname in ("www.freeflys.com", "freeflys.com")
                and not parsed.username and not parsed.password
                and re.match(r"^/(?:free-samples|free-stuff-freebies)/[^/]+/?$", parsed.path)
                and merchandise_lead(title)):
                link = "https://www.freeflys.com" + parsed.path.rstrip("/") + "/"
                if link not in self.seen:
                    self.seen.add(link)
                    self.items.append((title, link))

    def handle_data(self, data):
        if self.heading is not None:
            self.heading_text += data
        elif self.anchor:
            self.anchor[1] += data

try:
    parser = SampleListingParser()
    parser.feed(request(SAMPLE_PAGE).decode("utf-8", errors="replace"))
    for title, link in parser.items[:100]:
        add_item({
            "id": "sample-" + hashlib.sha256(link.encode()).hexdigest()[:16],
            "title": title,
            "category": "Free sample — official offer review required",
            "url": link,
            "source": "Freeflys sample directory",
            "sourceUrl": SAMPLE_PAGE,
            "summary": "Merchandise lead from a sample directory, not a confirmed brand offer. Check availability, redemption method, shipping, limits, eligibility, privacy and no-purchase/no-fee terms.",
            "status": "listed",
            "closeDate": "",
            "agency": "",
            "verification": "Directory listing; brand offer not independently verified"
        })
    source_result("Freeflys sample directory", SAMPLE_PAGE, "ok" if parser.items else "empty", min(len(parser.items), 100))
    if not parser.items:
        source_results["Freeflys sample directory"]["reason"] = "No specific merchandise leads parsed; check source markup."
except Exception as exc:
    source_result("Freeflys sample directory", SAMPLE_PAGE, "error", source_counts.get("Freeflys sample directory", 0))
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
        "summary": summary + " Review the current official terms before joining; Chica Ching does not apply or submit forms.",
        "status": "directory",
        "closeDate": "",
        "agency": "",
        "verification": "Official program page; availability and selection are not guaranteed"
    })

# Official resource finders are directories, not claims of current benefits.
resource_items = [
    ("USA.gov Benefits Finder", "https://www.usa.gov/benefit-finder", "USAGov", "Explore potential federal benefits by category. Eligibility and funding vary.", "Benefits"),
    ("Unclaimed money: federal and state databases", "https://www.usa.gov/unclaimed-money", "USAGov", "Check multiple official money recovery databases, including states where you previously lived.", "Recovery"),
    ("Search every state for unclaimed property", NAUPA, "NAUPA state directory", "Choose each state where you have lived or done business. Use the official state program; never pay a finder.", "Recovery"),
    ("Search participating states together", "https://www.missingmoney.com/", "NAUPA MissingMoney", "Free multi-state search; not every state participates. Confirm any match at the state program.", "Recovery"),
    ("Workers Owed Wages", "https://webapps.dol.gov/wow", "U.S. Department of Labor", "Search for unpaid wages already collected by the Wage and Hour Division; this is not a guarantee of payment.", "Recovery"),
    ("FTC active refund programs", FTC, "FTC refund directory", "Review the official refund list. Some refunds are automatic or have closed application periods; verify the specific case.", "Recovery"),
    ("State social service agencies", SOCIAL, "USAGov state directory", "Find the agency for your state or territory and check local program availability.", "Benefits"),
    ("211 local help", "https://211.org/about-us/your-local-211", "United Way 211", "Find local food, housing and utility resources. Eligibility and availability vary.", "Benefits"),
    ("VA Discover Your Benefits", "https://www.va.gov/discover-your-benefits/introduction", "U.S. Department of Veterans Affairs", "Explore potential benefits for veterans, family members, caregivers and survivors; the tool does not confirm eligibility.", "Veteran"),
    ("CareerOneStop Training Finder", "https://www.careeronestop.org/LocalHelp/EmploymentAndTraining/find-WIOA-training-programs.aspx", "CareerOneStop / U.S. Department of Labor", "Search workforce training programs. Confirm local availability, costs and eligibility.", "Income")
]
for title, url, source, summary, purpose in resource_items:
    add_item({
        "id": "resource-" + hashlib.sha256(url.encode()).hexdigest()[:16],
        "title": title, "category": "Official resource directory",
        "url": url, "source": source, "sourceUrl": url, "summary": summary,
        "status": "directory", "closeDate": "", "agency": source,
        "geography": "nationwide", "purpose": purpose,
        "verification": "Official government directory; verify program requirements" if "gov" in url.split("/")[2] else "Reference directory; verify program requirements"
    })

# State resource links come from authoritative national directories. No ZIP inference.
# These are reference paths, not current local offers or eligibility determinations.
for source, url, purpose, suffix in [
    ("NAUPA state links", NAUPA, "Recovery", "unclaimed property"),
    ("USAGov state agency links", SOCIAL, "Benefits", "social services"),
]:
    try:
        rows = list(state_links(request(url), url))
        for code, name, link in rows:
            add_item({
                "id": "state-" + purpose.lower() + "-" + code.lower(),
                "title": name + " — " + suffix, "category": "Official resource directory",
                "url": link, "source": source, "sourceUrl": url,
                "summary": "Official state referral from the national directory. Confirm the destination, program availability and personal eligibility; never pay a finder.",
                "status": "directory", "closeDate": "", "agency": source, "geography": "state",
                "states": [code], "purpose": purpose,
                "verification": "State agency link listed by national directory; not individually checked"
            })
        source_result(source, url, "ok" if rows else "empty", len(rows))
    except Exception as exc:
        source_result(source, url, "error", 0)
        errors.append(source + ": " + str(exc)[:180])

# Read-only official refund notices. An active program is not necessarily accepting claims.
try:
    rows = list(ftc_refunds(request(FTC)))
    for title, link in rows:
        add_item({
            "id": "ftc-" + hashlib.sha256(link.encode()).hexdigest()[:16],
            "title": title, "category": "Refund / recovery notice",
            "url": link, "source": "FTC active refund notices", "sourceUrl": FTC,
            "summary": "Listed in the FTC active refund program table. Read the exact case terms: payments may be automatic, limited to eligible consumers, or no longer accepting applications.",
            "status": "listed", "closeDate": "", "agency": "Federal Trade Commission",
            "geography": "unknown", "purpose": "Recovery",
            "verification": "Official FTC notice; claim availability and eligibility not checked"
        })
    source_result("FTC active refund notices", FTC, "ok" if rows else "empty", len(rows))
except Exception as exc:
    source_result("FTC active refund notices", FTC, "error", 0)
    errors.append("FTC active refund notices: " + str(exc)[:180])

# Match exact independently researched campaign links and retain source listing identity.
registry = load_registry()
sample_registry = load_sample_registry()
scan_now = datetime.now(timezone.utc)
scan_day = scan_now.date()
for item in items:
    if "sweepstakes" in item.get("category", "").lower() and item.get("status") != "directory":
        apply_curated_link(item, registry, scan_day)
    apply_sample_link(item, sample_registry, scan_day)

# Short RSS feeds may stop listing campaigns before official deadlines. Keep
# recently researched, dated campaigns as separately attributed references.
retained = list(retained_campaigns(items, registry, scan_day, scan_now))
for item in retained:
    add_item(item)
source_result(CAMPAIGN_LIBRARY_NAME, CAMPAIGN_LIBRARY_URL, "directory", len(retained))

# Deduplicate by normalized listing URL while retaining all source attribution.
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
        if not prior.get("entryUrl") and (item.get("entryUrl") or item.get("entryLinkStatus") == "rules-located"):
            prior.update({k: v for k, v in item.items() if k.startswith("entryLink") or k in ("entryUrl", "rulesUrl", "entryFrequency", "entryMethod", "entryResetZone", "entryActionLimit", "entryClosesAt", "entryDrawingEntries")})
        if len(item.get("summary", "")) > len(prior.get("summary", "")):
            prior["summary"] = item["summary"]

# Two discovery feeds may point to the same actual campaign form. Keep the
# first listing identity and source provenance; never queue duplicate direct entries.
records, entries = [], {}
freeflys_titles = {clean_title(x["title"]):x for x in dedup.values() if x.get("source")=="Freeflys sample directory"}
for item in dedup.values():
    if item.get("source")==TRY_NAME:
        prior=freeflys_titles.get(clean_title(item.get("title")))
        if prior:
            prior["alsoFoundAt"]=sorted(set(prior.get("alsoFoundAt",[]))|{TRY_NAME})
            continue
    entry_key = canonical_url(item.get("entryUrl")) if "sweepstakes" in item.get("category", "").lower() else ""
    if entry_key and entry_key in entries:
        prior = entries[entry_key]
        prior["alsoFoundAt"] = sorted(set(prior.get("alsoFoundAt", [])) | {item.get("source", "Unknown source")} | set(item.get("alsoFoundAt", [])))
        if item.get("entryResetZone") and item.get("entryLinkStatus") == "sponsor-located" and clean_title(item.get("title")) == clean_title(prior.get("title")):
            prior.update({k: item[k] for k in ("entryResetZone", "entryActionLimit", "entryClosesAt", "entryDrawingEntries", "entryFrequency", "rulesUrl", "closeDate", "entryLinkStatus", "entryLinkEvidence", "entryLinkCheckedOn", "entryLinkNote") if k in item})
        continue
    if entry_key:
        entries[entry_key] = item
    records.append(item)
for item in records:
    annotate_quality(item, scan_now)

# Fixed directories are recorded explicitly, not described as live checks.
for item in items:
    name = item.get("source", "Unknown source")
    if name not in source_results:
        source_result(name, item.get("sourceUrl", ""), "directory", source_counts.get(name, 0))
sources = [{"name": x["name"], "url": x["url"],
            "type": "Reference directory (not checked live)" if x["status"] == "directory" else "Paused source (not checked)" if x["status"] == "paused" else "Public read-only discovery source",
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
