import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from discovery_quality import classify_eligibility, normalize_deadline, annotate_quality, classify_evidence, evidence_summary, quality_summary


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

    def test_quality_score_is_bounded(self):
        item = annotate_quality({"title": "Example", "url": "https://example.org", "source": "USA.gov", "summary": "A listing"})
        self.assertGreaterEqual(item["qualityScore"], 0)
        self.assertLessEqual(item["qualityScore"], 100)

    def test_public_evidence_cannot_self_verify(self):
        today = date(2026, 12, 30)
        record = {"status": "listed", "source": "TrySpree by-mail sample listing",
                  "sampleCostEvidence": "free-delivery", "sampleEvidenceType": "official",
                  "sampleEvidenceUrl": "https://brand.example/offer", "sampleCheckedOn": "2026-12-29",
                  "sampleRoute": "direct", "closeDate": "2026-12-31"}
        e = classify_evidence(record, today)
        self.assertEqual(e["sourceKind"], "third-party-listing")
        self.assertEqual(e["costState"], "source-reports-free-delivery")
        self.assertEqual(e["deadlineState"], "date-reported")
        self.assertEqual(e["eligibilityState"], "unverified")
        self.assertEqual(e["userVerificationState"], "not-verified")
        for overrides in ({"sampleCheckedOn": "2026-12-01"}, {"sampleCheckedOn": "2027-01-01"},
                          {"sampleEvidenceUrl": "javascript:alert(1)"}, {"sampleEvidenceType":"source-reported"},
                          {"sampleRoute":"stale"}):
            self.assertEqual(classify_evidence({**record, **overrides}, today)["costState"], "unknown")
        self.assertEqual(classify_evidence({**record,"sampleCostEvidence":"free-item"},today)["costState"],"source-reports-free-item")
        self.assertEqual(classify_evidence({**record,"sampleCostEvidence":"fee-required"},today)["costState"],"known-fee")
        self.assertEqual(classify_evidence({**record,"sampleCostEvidence":"mystery"},today)["costState"],"unrecognized")
        self.assertEqual(classify_evidence({**record,"sampleCostEvidence":None},today)["costState"],"unknown")

    def test_source_and_deadline_states(self):
        today = date(2026, 12, 30)
        self.assertEqual(classify_evidence({"status":"directory"},today)["sourceKind"],"directory")
        self.assertEqual(classify_evidence({"status":"directory"},today)["deadlineState"],"not-applicable")
        official = {"source":"Grants.gov public API","url":"https://www.grants.gov/search-results-detail/1"}
        self.assertEqual(classify_evidence(official,today)["sourceKind"],"official-listing")
        self.assertNotEqual(classify_evidence({**official,"url":"https://notgrants.gov/example"},today)["sourceKind"],"official-listing")
        self.assertEqual(classify_evidence({},today)["deadlineState"],"not-reported")
        self.assertEqual(classify_evidence({"closeDate":"2026-12-29"},today)["deadlineState"],"expired")
        self.assertEqual(classify_evidence({"dateState":"anomalous","closeDate":""},today)["deadlineState"],"invalid")
        self.assertEqual(classify_evidence({"closeDate":"2026-12-31","sampleOfferDeadline":"2027-01-01"},today)["deadlineState"],"conflicting")
        rows = [{"evidence":classify_evidence(row,today)} for row in (official,{"status":"directory"},{})]
        summary = evidence_summary(rows)
        self.assertEqual(summary["sourceRecords"],3)
        self.assertEqual(summary["sourceKinds"],{"official-listing":1,"directory":1,"unclassified-listing":1})
        self.assertEqual(summary["userVerificationStates"],{"not-verified":2,"not-applicable":1})

    def test_quality_summary_expiry_follows_evidence(self):
        today = date(2026, 12, 31)
        rows = [
            {"dateState": "none", "sampleOfferDeadline": "2026-12-27", "qualityScore": 50},
            {"dateState": "open", "closeDate": "2027-01-01", "qualityScore": 80},
            {"dateState": "anomalous", "qualityScore": 30},
            {"dateState": "open", "closeDate": "2027-01-01", "sampleOfferDeadline": "2027-01-02", "qualityScore": 50},
            {"status": "directory", "qualityScore": 50},
        ]
        for row in rows:
            row["evidence"] = classify_evidence(row, today)
        summary = quality_summary(rows)
        self.assertEqual(summary["expired"], 1)
        self.assertEqual(summary["expired"], evidence_summary(rows)["deadlineStates"]["expired"])
        self.assertEqual(summary["anomalousDates"], 1)
        self.assertEqual(summary["higherConfidence"], 1)
        self.assertEqual(summary["needsReview"], 3)
        self.assertEqual(summary["lowConfidence"], 1)


if __name__ == "__main__":
    unittest.main()
