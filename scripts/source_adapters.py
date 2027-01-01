"""Bounded read-only source adapters. A parsed directory is not verified terms."""
import re
import time
import urllib.error
import urllib.request
from datetime import date, datetime
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urljoin, urlsplit
from xml.etree import ElementTree as ET

from sweep_links import ENTRY_LABEL, RULES_LABEL, direct_url, explicit_links

FST_FEED = "https://www.freestufftimes.com/contests/feed/"
FST_PAGE = "https://www.freestufftimes.com/contests/"
TRYSPREE_PAGE = "https://www.tryspree.com/?free=1"
PAUSED_SAMPLE_FEED = "https://www.reallyfreesamples.com/rss.xml"
TRANSIENT = {408, 429, 500, 502, 503, 504}
REFERRAL = {"r", "ref", "referral", "referrer", "aff", "affiliate", "affiliate_id", "partner", "tag"}
MAX_BYTES = 5_000_000


def request(url, data=None, content_type=None, sleep=None):
    """Retry once, only transient errors. No alternate endpoint on access denial."""
    sleep = sleep or time.sleep
    headers = {"User-Agent": "WinnerBot/2.1 (+read-only public opportunity index)"}
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, headers=headers)
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=15) as response:
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise ValueError("Public source response exceeded the 5 MB limit")
                return body
        except urllib.error.HTTPError as exc:
            if attempt or exc.code not in TRANSIENT:
                raise
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            if retry_after and (not retry_after.isdecimal() or int(retry_after) > 5):
                raise
            if exc.code == 429 and not retry_after:
                raise
            sleep(max(1, int(retry_after or 1)))
        except (OSError, TimeoutError):
            if attempt:
                raise
            sleep(1)


def text(value):
    return " ".join(str(value or "").split())


def feed_root(body):
    root = ET.fromstring(body)
    if root.tag.rsplit("}", 1)[-1].lower() not in ("rss", "rdf", "feed"):
        raise ValueError("Response is not an RSS or Atom feed")
    return root


def listing_url(href, base, pattern):
    try:
        u = urlsplit(urljoin(base, href))
        base_host = urlsplit(base).hostname.removeprefix("www.")
        if (u.scheme != "https" or not u.hostname or u.hostname.removeprefix("www.") != base_host
                or u.username or u.password or u.port or not re.fullmatch(pattern, u.path)):
            return ""
        return "https://www." + base_host + u.path
    except (TypeError, ValueError, AttributeError):
        return ""


def safe_campaign_url(value, source):
    url = direct_url(value, source, allow_root=True)
    if not url:
        return ""
    try:
        if any(k.lower() in REFERRAL for k, _ in parse_qsl(urlsplit(url).query)):
            return ""
    except ValueError:
        return ""
    return url


def card_campaign_url(href, listing):
    """Reject an unparseable card link without aborting the source scan."""
    try:
        return safe_campaign_url(urljoin(listing, href), listing)
    except (TypeError, ValueError):
        return ""


def reported_deadline(value, today):
    """Use explicit year or current year only with matching weekday; never roll forward."""
    match = re.search(r"Last day to enter:\s*([A-Za-z]{3}),\s*([A-Za-z]{3})\s+(\d{1,2})(?:,\s*(\d{4}))?\b", value)
    if not match:
        return ""
    weekday, month, day, year = match.groups()
    try:
        d = datetime.strptime(f"{month} {day} {year or today.year}", "%b %d %Y").date()
        return d.isoformat() if d.strftime("%a").lower() == weekday.lower() else ""
    except ValueError:
        return ""


class ContestCards(HTMLParser):
    """Only real source article cards, exact heading and unambiguous entry label."""
    def __init__(self, today):
        super().__init__(convert_charrefs=True)
        self.today, self.card, self.depth, self.heading, self.anchor = today, None, 0, False, None
        self.rows, self.seen, self.parsed = [], set(), 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "article":
            if self.card is not None:
                self.depth += 1
            elif "fst-card" in classes:
                self.card = {"text": [], "head": [], "anchors": [], "classes": classes}
                self.depth = 1
        if self.card is None:
            return
        if tag == "h2":
            self.heading = True
        elif tag == "a" and attrs.get("href"):
            self.anchor = [attrs["href"], [], self.heading]

    def handle_data(self, value):
        if self.card is not None:
            self.card["text"].append(value)
            if self.anchor is not None:
                self.anchor[1].append(value)

    def handle_endtag(self, tag):
        if self.card is None:
            return
        if tag == "a" and self.anchor is not None:
            href, label, heading = self.anchor
            self.card["anchors"].append((href, text(" ".join(label)), heading))
            self.anchor = None
        if tag == "h2":
            self.heading = False
        if tag == "article":
            self.depth -= 1
            if not self.depth:
                self.finish()
                self.card, self.anchor, self.heading = None, None, False

    def finish(self):
        c = self.card
        body = text(" ".join(c["text"]))
        heads = [(listing_url(h, FST_PAGE, r"/contests/\d{1,2}/[a-zA-Z0-9-]+/?"), label)
                 for h, label, heading in c["anchors"] if heading]
        heads = [(u,t) for u,t in heads if u and t]
        if len(heads) != 1:
            return
        link, title = heads[0]
        self.parsed += 1
        if link in self.seen or re.search(r"\b(?:this giveaway ended|ended (?:Mon|Tue|Wed|Thu|Fri|Sat|Sun))\b", body, re.I):
            return
        deadline = reported_deadline(body, self.today)
        if deadline and deadline < self.today.isoformat():
            return
        # A directory label is not an independent sponsor verification. Reject
        # referral/redirect destinations and ambiguous multiple entry links.
        entries = {card_campaign_url(h,link) for h,label,_ in c["anchors"] if ENTRY_LABEL.fullmatch(label)}
        rules = {card_campaign_url(h,link) for h,label,_ in c["anchors"] if RULES_LABEL.fullmatch(label)}
        entries.discard("");rules.discard("")
        if len(entries) != 1:
            return
        category = next((label for cls,label in (("category-daily","Daily entry"),("category-one-entry","One-time entry"),("category-instant-win","Instant win"),("category-weekly","Weekly entry")) if cls in c["classes"]), "All sweepstakes")
        entry = {"entryUrl": next(iter(entries)), "rulesUrl": next(iter(rules)) if len(rules)==1 else "",
                 "entryLinkStatus":"source-reported", "entryLinkEvidence":link,
                 "entryLinkNote":"Directory's explicit entry link; official terms, eligibility, fee, and availability not checked."}
        if deadline:
            entry["closeDate"] = deadline
            entry["entryLinkNote"] += " Deadline reported by directory; confirm official cutoff/time zone."
        if category in ("Daily entry","One-time entry","Weekly entry"):
            entry["entryFrequency"] = {"Daily entry":"daily","One-time entry":"one","Weekly entry":"weekly"}[category]
        self.seen.add(link)
        self.rows.append((title,link,"Public contest listing with an explicit external entry link. Independently verify the sponsor and official rules.",entry,category))


class TrySpreeCards(HTMLParser):
    """Parse only identified public product cards, not the promotional links or guides."""
    def __init__(self, eligible):
        super().__init__(convert_charrefs=True)
        self.eligible, self.card, self.heading = eligible, None, False
        self.rows, self.seen, self.parsed = [], set(), 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            link = listing_url(attrs.get("href",""), TRYSPREE_PAGE, r"/products/\d+-[a-zA-Z0-9-]+/?")
            if link:
                self.card = {"link":link,"head":[],"text":[]}
                self.heading = False
        elif tag == "h3" and self.card:
            self.heading = True

    def handle_data(self, value):
        if self.card:
            self.card["text"].append(value)
            if self.heading:
                self.card["head"].append(value)

    def handle_endtag(self, tag):
        if not self.card:
            return
        if tag == "h3":
            self.heading = False
        if tag == "a":
            c, self.card, self.heading = self.card, None, False
            title, body = text(" ".join(c["head"])), text(" ".join(c["text"]))
            if not title:
                return
            self.parsed += 1
            if (c["link"] in self.seen or not re.search(r"\bBy mail\b", body, re.I)
                or not re.search(r"\bNo purchase\b", body, re.I)
                or not re.search(r"\bOnline form\b", body, re.I)
                or not re.search(r"\bUS (?:only|and|&)", body, re.I)
                or re.search(r"\b(?:apply to test|membership needed|sign in first|join|subscription|cash back|rebate|coupon|gift card|sweepstakes|giveaway|out of stock|ended|supplement|trial|survey)\b", body, re.I)
                or not self.eligible("FREE "+title)):
                return
            self.seen.add(c["link"])
            # Only with an explicit product card. Do not copy community reviews,
            # personal information, descriptions, photos or marketing statements.
            self.rows.append(("FREE "+title if not title.lower().startswith("free ") else title,
                              c["link"], "TrySpree lists a physical by-mail item with a no-purchase and US online-form label. Brand availability, eligibility and total cost are not independently verified."))
