"""Public US resource and FTC refund directory parsing; no forms or personal data."""
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

STATES = {
    "AL": "Alabama",
    "AK": "Alaska",
    "AZ": "Arizona",
    "AR": "Arkansas",
    "CA": "California",
    "CO": "Colorado",
    "CT": "Connecticut",
    "DE": "Delaware",
    "DC": "District of Columbia",
    "FL": "Florida",
    "GA": "Georgia",
    "HI": "Hawaii",
    "ID": "Idaho",
    "IL": "Illinois",
    "IN": "Indiana",
    "IA": "Iowa",
    "KS": "Kansas",
    "KY": "Kentucky",
    "LA": "Louisiana",
    "ME": "Maine",
    "MD": "Maryland",
    "MA": "Massachusetts",
    "MI": "Michigan",
    "MN": "Minnesota",
    "MS": "Mississippi",
    "MO": "Missouri",
    "MT": "Montana",
    "NE": "Nebraska",
    "NV": "Nevada",
    "NH": "New Hampshire",
    "NJ": "New Jersey",
    "NM": "New Mexico",
    "NY": "New York",
    "NC": "North Carolina",
    "ND": "North Dakota",
    "OH": "Ohio",
    "OK": "Oklahoma",
    "OR": "Oregon",
    "PA": "Pennsylvania",
    "RI": "Rhode Island",
    "SC": "South Carolina",
    "SD": "South Dakota",
    "TN": "Tennessee",
    "TX": "Texas",
    "UT": "Utah",
    "VT": "Vermont",
    "VA": "Virginia",
    "WA": "Washington",
    "WV": "West Virginia",
    "WI": "Wisconsin",
    "WY": "Wyoming",
    "AS": "American Samoa",
    "GU": "Guam",
    "MP": "Northern Mariana Islands",
    "PR": "Puerto Rico",
    "VI": "U.S. Virgin Islands"
}
NAUPA = "https://unclaimed.org/search/"
SOCIAL = "https://www.usa.gov/state-social-services"
FTC = "https://www.ftc.gov/enforcement/refunds"

class DirectoryLinks(HTMLParser):
    """Extract link labels and paths with an indication of table-cell context."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.href = None
        self.parts = []
        self.cell = 0

    def handle_starttag(self, tag, attrs):
        if tag == "td":
            self.cell += 1
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.parts = []

    def handle_data(self, data):
        if self.href is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "a":
            if self.href:
                self.links.append((" ".join(" ".join(self.parts).split()), self.href, self.cell > 0))
            self.href = None
            self.parts = []
        if tag == "td":
            self.cell = max(0, self.cell - 1)

def links(content, base):
    parser = DirectoryLinks()
    parser.feed(content.decode("utf-8", errors="replace") if isinstance(content, bytes) else content)
    for title, href, in_cell in parser.links:
        try:
            url = urljoin(base, href)
            parsed = urlsplit(url)
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                continue
            yield title, url, in_cell
        except ValueError:
            continue

def state_links(content, base):
    """Only exact state labels in the trusted directory, no place-name guessing."""
    seen = set()
    names = {name.casefold(): code for code, name in STATES.items()}
    for title, url, _ in links(content, base):
        match = re.fullmatch(r"(.+?)\s*\(([A-Z]{2})\)", title)
        code = names.get(title.casefold())
        if match and names.get(match.group(1).casefold()) == match.group(2):
            code = match.group(2)
        if not code or code in seen or urlsplit(url).hostname == urlsplit(base).hostname:
            continue
        seen.add(code)
        # NAUPA still lists the Texas legacy root. The Comptroller's official
        # search link is https://claimittexas.gov/:
        # https://comptroller.texas.gov/programs/unclaimed/
        # Correct only this observed referral, not arbitrary URLs or agencies.
        if base == NAUPA and code == "TX" and url in (
            "https://claimittexas.org", "https://claimittexas.org/"
        ):
            url = "https://claimittexas.gov/"
        yield code, STATES[code], url

def ftc_refunds(content):
    """Only FTC case-detail links in table cells, never navigation or third-party links."""
    seen = set()
    for title, url, in_cell in links(content, FTC):
        parsed = urlsplit(url)
        if (not in_cell or not title or parsed.hostname != "www.ftc.gov"
                or not re.fullmatch(r"/enforcement/refunds/[^/]+/?", parsed.path)
                or parsed.path in seen):
            continue
        seen.add(parsed.path)
        yield title, url

