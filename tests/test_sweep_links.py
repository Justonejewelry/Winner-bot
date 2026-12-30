import sys
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from sweep_links import explicit_links, direct_url, apply_curated_link, load_registry, retained_campaigns, CAMPAIGN_LIBRARY_NAME, canonical_url, verified_daily_window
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

    def test_campaign_library_retains_only_researched_current_absent_links(self):
        import hashlib
        row = {
            "listingUrl": "https://www.infinitesweeps.com/sweepstake/a.html",
            "title": "Example Campaign",
            "entryUrl": "https://sponsor.example.com/campaign",
            "rulesUrl": "https://sponsor.example.com/rules",
            "checkedOn": "2026-12-29",
            "closeDate": "2027-01-10",
            "entryFrequency": "daily",
        }
        key = canonical_url(row["listingUrl"])
        today = date(2026, 12, 30)
        results = list(retained_campaigns([], {key: row}, today))
        self.assertEqual(len(results), 1)
        item = results[0]
        self.assertEqual(item["id"], "sweep-" + hashlib.sha256(row["listingUrl"].encode()).hexdigest()[:16])
        self.assertEqual(item["source"], CAMPAIGN_LIBRARY_NAME)
        self.assertEqual(item["entryUrl"], row["entryUrl"])
        self.assertEqual(item["rulesUrl"], row["rulesUrl"])
        self.assertIn("not rechecked", item["entryLinkNote"])
        self.assertEqual(item["closeDate"], row["closeDate"])
        self.assertFalse(list(retained_campaigns([{"url": row["listingUrl"], "title": "Different campaign"}], {key: row}, today)))
        for changes in ({"closeDate": ""}, {"closeDate": "2026-12-29"}, {"checkedOn": "2026-12-31"},
                        {"checkedOn": "2026-11-01"}, {"entryUrl": "https://bit.ly/unsafe"}, {"closeDate": "invalid"}):
            modified = {**row, **changes}
            self.assertFalse(list(retained_campaigns([], {key: modified}, today)), changes)
        self.assertEqual(len(list(retained_campaigns([], {key: row}, date(2027, 1, 10)))), 1)
        self.assertFalse(list(retained_campaigns([], {key: row}, date(2027, 1, 11))))

    def test_official_rules_only_never_implies_direct_entry(self):
        registry = load_registry()
        row = next(x for x in registry.values() if "Hyro - $2K" in x["title"])
        item = {"url": row["listingUrl"], "title": row["title"], "entryUrl": "https://example.org/ambiguous"}
        apply_curated_link(item, registry, date(2026, 12, 29))
        self.assertEqual(item["entryUrl"], "")
        self.assertEqual(item["rulesUrl"], row["rulesUrl"])
        self.assertEqual(item["entryLinkStatus"], "rules-located")
        self.assertEqual(item["entryMethod"], "manual-email")
        self.assertEqual(item["closeDate"], "2027-02-10")
        key = canonical_url(row["listingUrl"])
        retained = list(retained_campaigns([], {key: row}, date(2026, 12, 30)))
        self.assertEqual(len(retained), 1)
        self.assertFalse(retained[0]["entryUrl"])
        self.assertEqual(retained[0]["entryLinkStatus"], "rules-located")
        for changes in ({"rulesUrl": "https://bit.ly/unsafe"}, {"entryMethod": ""}, {"entryUrl": "https://bit.ly/unsafe"}, {"title": "wrong title"}):
            modified = {**row, **changes}
            trial = {"url": row["listingUrl"], "title": row["title"]}
            apply_curated_link(trial, {key: modified}, date(2026, 12, 29))
            self.assertNotIn("entryLinkStatus", trial, changes)

    def test_manual_campaigns_never_supply_a_guided_entry(self):
        registry=load_registry()
        for title,method in (("MidCurrent", "manual-newsletter"),("Rutherford Hill", "manual-newsletter"),("Shine Supply","manual-nomination"),("Mayberry","manual-contest")):
            row=next(x for x in registry.values() if title in x["title"])
            item={"url":row["listingUrl"],"title":row["title"],"entryUrl":"https://example.org/ambiguous"}
            apply_curated_link(item,registry,date(2026,12,29))
            self.assertEqual(item["entryUrl"],"")
            self.assertEqual(item["entryMethod"],method)
            self.assertEqual(item["entryLinkStatus"],"rules-located")

    def test_verified_daily_window_exact_cutoff_and_schema(self):
        row = next(x for x in load_registry().values() if "Axiom" in x["title"])
        window = verified_daily_window(row)
        self.assertEqual(window["entryResetZone"], "America/Los_Angeles")
        self.assertEqual(window["entryActionLimit"], 1)
        self.assertEqual(window["entryDrawingEntries"], 25)
        for changes in ({"entryActionLimit": True}, {"entryActionLimit": 25}, {"entryResetZone": "PST"}, {"entryClosesAt": "2027-01-01T08:00:00Z"}, {"entryFrequency": "weekly"}):
            self.assertFalse(verified_daily_window({**row, **changes}), changes)
        key = canonical_url(row["listingUrl"])
        before = datetime(2027, 1, 1, 7, 58, 59, tzinfo=timezone.utc)
        exact = datetime.fromisoformat(window["entryClosesAt"].replace("Z", "+00:00"))
        self.assertEqual(len(list(retained_campaigns([], {key: row}, before.date(), before))), 1)
        self.assertFalse(list(retained_campaigns([], {key: row}, exact.date(), exact)))
        unsafe = {**row, "rulesUrl": "https://bit.ly/fake"}
        item = {"url": row["listingUrl"], "title": row["title"]}
        apply_curated_link(item, {key: unsafe}, date(2026, 12, 29))
        self.assertNotIn("entryResetZone", item)
        self.assertNotEqual(fingerprint(row), fingerprint({**row, "entryResetZone":"America/New_York"}))

    def test_link_changes_change_fingerprint(self):
        base = {"title":"Example", "url":"https://directory.example.com/abc"}
        self.assertEqual(fingerprint(base), fingerprint({**base, "entryUrl": ""}))
        self.assertNotEqual(fingerprint(base), fingerprint({**base, "entryUrl": "https://example.com/enter"}))


if __name__ == "__main__":
    unittest.main()
