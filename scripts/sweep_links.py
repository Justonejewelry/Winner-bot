"""Read-only sweepstakes destination extraction. Never follows redirectors, signs in or submits."""
import hashlib
import ipaddress
import json
import re
from datetime import date, datetime, timezone, time
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import urljoin, urlsplit
from intelligence import canonical_url

DIRECTORY_HOSTS = {
    "infinitesweeps.com", "infinitesweeps.ca", "sweepsadvantage.com",
    "freestufftimes.com", "sweepstakesfanatics.com", "sweepsatlas.com",
    "contestgirl.com", "thefreebieguy.com", "vonbeau.com", "sweepstakestoday.com",
    "sweepstakesbible.com", "sweepsdb.com",
}
SHORT_HOSTS = {"bit.ly", "tinyurl.com", "t.co", "is.gd", "ow.ly", "goo.gl", "aka.ms", "linktr.ee", "buff.ly"}
ENTRY_LABEL = re.compile(r"^(?:click here to enter|enter(?:\s+(?:here|giveaway|sweepstakes|promotion|now|this sweepstakes|to win))?|entry form|official entry(?: page| form)?|go to entry(?: page| form)?)$", re.I)
RULES_LABEL = re.compile(r"^(?:view\s+(?:the\s+)?|read\s+(?:the\s+)?)?official rules$", re.I)


def direct_url(value, source="", allow_root=False):
    """Only explicit HTTPS destinations; no directory/shortener/redirect wrappers."""
    try:
        value = str(value or "").strip()
        if not value or len(value) > 2048 or re.search(r"[\x00-\x20\\{}<>]", value):
            return ""
        u = urlsplit(value)
        host = (u.hostname or "").lower().rstrip(".")
        source_host = (urlsplit(source).hostname or "").lower().removeprefix("www.")
        if (
            u.scheme != "https" or not host or u.username or u.password or
            u.port not in (None, 443) or "." not in host or "xn--" in host or
            host.removeprefix("www.") == source_host or
            any(host == h or host.endswith("." + h) for h in DIRECTORY_HOSTS | SHORT_HOSTS) or
            host.endswith((".local", ".internal", ".test", ".localhost"))
        ):
            return ""
        try:
            ipaddress.ip_address(host)
            return ""
        except ValueError:
            pass
        if not re.fullmatch(r"[a-z0-9.-]+", host):
            return ""
        if not allow_root and u.path in ("", "/"):
            return ""
        if re.search(r"(?:^|/)(?:click|redirect|out|tracking|track|go|login|signin|sign-in)(?:[./]|$)", u.path, re.I):
            return ""
        if re.search(r"(?:^|&)(?:redirect|returl|returnurl|destination|url)=", u.query, re.I):
            return ""
        return value
    except (TypeError, ValueError):
        return ""


class AnchorParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.anchor = None
        self.anchors = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.anchor = [dict(attrs).get("href", ""), ""]

    def handle_data(self, data):
        if self.anchor is not None:
            self.anchor[1] += data

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor is not None:
            self.anchors.append(self.anchor)
            self.anchor = None


def explicit_links(markup, listing_url):
    parser = AnchorParser()
    parser.feed(str(markup or "")[:100_000])
    entries, rules = set(), set()
    for href, label in parser.anchors:
        label = " ".join(label.split()).strip(" →↗»›:!").strip()
        try:
            url = direct_url(urljoin(listing_url, href), listing_url)
        except ValueError:
            continue
        if not url:
            continue
        if ENTRY_LABEL.fullmatch(label):
            entries.add(url)
        elif RULES_LABEL.fullmatch(label):
            rules.add(url)
    if len(entries) != 1:
        return {}
    return {"entryUrl": next(iter(entries)), "rulesUrl": next(iter(rules)) if len(rules) == 1 else "",
            "entryLinkStatus": "source-reported", "entryLinkEvidence": listing_url}


def clean_title(title):
    return " ".join(re.sub(r"[™®©]", "", str(title or "")).casefold().split())


def load_registry(path=None):
    try:
        path = path or Path(__file__).resolve().parents[1] / "data" / "sweep-entry-links.json"
        rows = json.loads(Path(path).read_text(encoding="utf-8"))
        return {canonical_url(x["listingUrl"]): x for x in rows
                if isinstance(x, dict) and canonical_url(x.get("listingUrl")) and x.get("title")}
    except (OSError, ValueError, TypeError, KeyError):
        return {}


def verified_daily_window(row):
    """Only explicitly curated midnight-to-midnight daily limits. No inferred timezone."""
    if row.get("entryFrequency") != "daily" or type(row.get("entryActionLimit")) is not int or row.get("entryActionLimit") != 1:
        return {}
    zone, cutoff = row.get("entryResetZone"), row.get("entryClosesAt")
    if zone not in ("America/Los_Angeles", "America/New_York", "America/Chicago", "America/Denver"):
        return {}
    if not isinstance(cutoff, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", cutoff):
        return {}
    try:
        instant = datetime.fromisoformat(cutoff.replace("Z", "+00:00"))
        if instant.astimezone(ZoneInfo(zone)).date().isoformat() != row.get("closeDate"):
            return {}
    except (ValueError, TypeError):
        return {}
    result = {"entryResetZone": zone, "entryActionLimit": 1, "entryClosesAt": cutoff}
    units = row.get("entryDrawingEntries")
    if type(units) is int and 1 <= units <= 10000:
        result["entryDrawingEntries"] = units
    return result


def apply_curated_link(item, registry, today=None):
    """Match a current listing exactly, not just a brand name or guessed URL."""
    today = today or date.today()
    row = registry.get(canonical_url(item.get("url")))
    if not row or clean_title(item.get("title")) != clean_title(row.get("title")):
        return
    entry = direct_url(row.get("entryUrl"), item.get("url", ""), allow_root=True)
    rules = direct_url(row.get("rulesUrl"), item.get("url", ""), allow_root=True)
    method = row.get("entryMethod")
    rules_only = method in ("manual-email", "manual-review", "manual-newsletter", "manual-nomination", "manual-contest") and not row.get("entryUrl") and bool(rules)
    if not entry and not rules_only:
        return
    try:
        checked = date.fromisoformat(row["checkedOn"])
        close = date.fromisoformat(row["closeDate"]) if row.get("closeDate") else None
    except (ValueError, KeyError, TypeError):
        return
    if checked > today or (not close and (today - checked).days > 30):
        return
    item.update(entryUrl=entry, rulesUrl=rules, entryLinkStatus="rules-located" if rules_only else "sponsor-located",
                entryLinkEvidence=rules or entry, entryLinkCheckedOn=str(checked),
                entryLinkNote=str(row.get("note") or "")[:350])
    if rules_only:
        item["entryMethod"] = method
    # A sponsor may run multiple separately named prize packages with an
    # identical directory title. A curated display name distinguishes them.
    if row.get("displayTitle"):
        item["title"] = str(row["displayTitle"])[:250]
    if close:
        item["closeDate"] = str(close)
    if row.get("entryFrequency") in ("daily", "weekly", "one"):
        item["entryFrequency"] = row["entryFrequency"]
    if entry and rules:
        item.update(verified_daily_window(row))


# Registry records are research references, not fresh network checks. A limited
# retention window prevents a short or temporarily broken RSS feed from hiding
# a known in-period campaign, without pretending that its form is still open.
CAMPAIGN_LIBRARY_NAME = "Sponsor campaign library (previously located)"
CAMPAIGN_LIBRARY_URL = "https://github.com/Justonejewelry/Winner-bot/blob/main/data/sweep-entry-links.json"
RETENTION_DAYS = 30


def retained_campaigns(items, registry, today=None, now=None):
    """Yield registry-only campaigns with a known deadline and recent research.

    A listing already present in this scan (even with a changed title) takes
    precedence. Never retain an unknown deadline, expired or future-checked
    campaign. Network availability is deliberately not inferred.
    """
    today = today or date.today()
    now = now or datetime.combine(today, time.min, tzinfo=timezone.utc)
    seen = {canonical_url(item.get("url")) for item in items}
    for key, row in registry.items():
        if key in seen:
            continue
        try:
            checked = date.fromisoformat(row["checkedOn"])
            close = date.fromisoformat(row["closeDate"])
        except (ValueError, KeyError, TypeError):
            continue
        window = verified_daily_window(row) if row.get("entryUrl") and row.get("rulesUrl") else {}
        ended = (now >= datetime.fromisoformat(window["entryClosesAt"].replace("Z", "+00:00"))) if window else close < today
        if ended or checked > today or (today - checked).days > RETENTION_DAYS:
            continue
        link = str(row.get("listingUrl") or "")
        if not key or key != canonical_url(link) or not row.get("title"):
            continue
        # Preserve the original listing identity and the exact hash used by
        # the feed collector; the same campaign will not reset user history.
        frequency = row.get("entryFrequency")
        kind = {"daily": "Daily entry", "one": "One-time entry", "weekly": "Weekly entry"}.get(frequency, "All sweepstakes")
        item = {
            "id": "sweep-" + hashlib.sha256(link.encode()).hexdigest()[:16],
            "title": row["title"],
            "category": "Sweepstakes — " + kind + " — rules review required",
            "url": link,
            "source": CAMPAIGN_LIBRARY_NAME,
            "sourceUrl": CAMPAIGN_LIBRARY_URL,
            "status": "listed",
            "closeDate": str(close),
            "agency": "",
            "summary": "Retained from the campaign library because it was previously located and the recorded deadline has not passed. The entry page was not rechecked in this scan; check current official rules and availability before entering.",
            "verification": "Previously located sponsor destination; current availability and eligibility unverified",
        }
        apply_curated_link(item, registry, today)
        if item.get("entryUrl") or item.get("entryLinkStatus") == "rules-located":
            item["entryLinkNote"] = ("Previously located; not rechecked in this scan. " + item.get("entryLinkNote", ""))[:350]
            if row.get("entryFrequency") == "daily" and "instant win" in row["title"].casefold():
                item["category"] = "Sweepstakes — Instant win — rules review required"
            yield item
