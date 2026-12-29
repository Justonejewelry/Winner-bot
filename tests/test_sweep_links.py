import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from sweep_links import explicit_links, direct_url, apply_curated_link, load_registry
from intelligence import fingerprint


class SweepLinksTests(unittest.TestCase):
    def test_explicit_entry_and_rules(self):
        result = explicit_links('<a href="https://sponsor.example.com/campaign">Enter giveaway</a><a href="https://sponsor.example.com/rules">Official Rules</a>', "https://www.infinitesweeps.com/sweepstake/123.html")
        self.assertEqual(result["entryUrl"], "https://sponsor.example.com/campaign")
        self.assertEqual(result["rulesUrl"], "https://sponsor.example.com/rules")
        self.assertEqual(result["entryLinkStatus"], "source-reported")

    def test_reject_redirect_directory_shortener_ambiguous_or_unsafe(self):
        for url in ["https://www.infinitesweeps.com/click/?SID=123", "https://bit.ly/foo", "https://a.example.com/redirect?url=foo", "https://user:pass@example.com/enter", "http://example.com/enter", "https://127.0.0.1/enter", "https://a.example.com/login", "javascript:alert(1)"]:
            self.assertEqual(direct_url(url), "", url)
        self.assertEqual(explicit_links('<a href="https://example.com/a">Enter giveaway</a><a href="https://example.com/b">Enter here</a>', "https://www.infinitesweeps.com/sweepstake/a"), {})
        self.assertEqual(explicit_links('<a href="https://example.com/a">Buy now</a>', "https://www.infinitesweeps.com/sweepstake/a"), {})

    def test_real_registry_exact_match(self):
        registry = load_registry()
        listing = next(x for x in registry.values() if "19 Crimes" in x["title"])
        item = {"url": listing["listingUrl"], "title": listing["title"]}
        apply_curated_link(item, registry, date(2026, 12, 29))
        self.assertEqual(item["entryUrl"], listing["entryUrl"])
        self.assertEqual(item["entryLinkStatus"], "sponsor-located")
        self.assertEqual(item["entryFrequency"], "daily")
        self.assertEqual(item["closeDate"], "2026-12-31")
        wrong = {"url": item["url"], "title": "Different campaign"}
        apply_curated_link(wrong, registry, date(2026, 12, 29))
        self.assertNotIn("entryUrl", wrong)

    def test_link_changes_change_fingerprint(self):
        base = {"title":"Example", "url":"https://directory.example.com/abc"}
        self.assertEqual(fingerprint(base), fingerprint({**base, "entryUrl": ""}))
        self.assertNotEqual(fingerprint(base), fingerprint({**base, "entryUrl": "https://example.com/enter"}))


if __name__ == "__main__":
    unittest.main()
