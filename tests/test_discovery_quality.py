import sys
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from discovery_quality import classify_eligibility, normalize_deadline, annotate_quality


class DiscoveryQualityTests(unittest.TestCase):
    def test_individual_language_is_review_not_verified(self):
        kind, note = classify_eligibility("Veteran training opportunity", "", "grant")
        self.assertEqual(kind, "individual-review")
        self.assertIn("unverified", note)

    def test_boilerplate_summary_does_not_misclassify_every_grant_as_individual(self):
        kind, _ = classify_eligibility(
            "Fiscal Year Service Area Competition",
            "Applicant eligibility and whether individuals may apply are not verified.",
            "Federal grant — eligibility review"
        )
        self.assertEqual(kind, "unknown")

    def test_organization_only_is_flagged(self):
        kind, _ = classify_eligibility("Eligible organizations only", "", "grant")
        self.assertEqual(kind, "organization")

    def test_unknown_eligibility_is_not_assumed(self):
        kind, _ = classify_eligibility("Community opportunity", "", "listing")
        self.assertEqual(kind, "unknown")

    def test_anomalous_far_future_date_is_removed(self):
        value, state = normalize_deadline("2099-12-31", today=date(2026, 12, 28))
        self.assertEqual(value, "")
        self.assertEqual(state, "anomalous")

    def test_invalid_date_is_flagged(self):
        value, state = normalize_deadline("2026-02-31", today=date(2026, 1, 1))
        self.assertEqual(value, "")
        self.assertEqual(state, "invalid")

    def test_expired_date_is_preserved_and_flagged(self):
        value, state = normalize_deadline("2025-01-01", today=date(2026, 1, 1))
        self.assertEqual(value, "2025-01-01")
        self.assertEqual(state, "expired")

    def test_exact_sponsor_cutoff_overrides_utc_date(self):
        item = {"title":"Fixture", "closeDate":"2026-12-31", "entryFrequency":"daily", "entryLinkStatus":"sponsor-located", "entryActionLimit":1, "entryResetZone":"America/Los_Angeles", "entryClosesAt":"2027-01-01T07:59:00Z"}
        before = datetime(2027, 1, 1, 7, 58, 59, tzinfo=timezone.utc)
        exact = datetime(2027, 1, 1, 7, 59, tzinfo=timezone.utc)
        self.assertEqual(annotate_quality(dict(item), before)["dateState"], "open")
        self.assertEqual(annotate_quality(dict(item), exact)["dateState"], "expired")
        self.assertEqual(annotate_quality({**item, "entryLinkStatus":"source-reported"}, before)["dateState"], "expired")

    def test_quality_score_is_bounded(self):
        item = annotate_quality({"title": "Example", "url": "https://example.org", "source": "USA.gov", "summary": "A listing"})
        self.assertGreaterEqual(item["qualityScore"], 0)
        self.assertLessEqual(item["qualityScore"], 100)


if __name__ == "__main__":
    unittest.main()
