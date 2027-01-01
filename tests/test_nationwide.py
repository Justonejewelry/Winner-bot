import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from nationwide import STATES, NAUPA, SOCIAL, FTC, state_links, ftc_refunds

class NationwideTests(unittest.TestCase):
    def test_geography(self):
        self.assertEqual(len(STATES), 56)
        self.assertEqual(STATES["DC"], "District of Columbia")
        self.assertEqual(STATES["AK"], "Alaska")
        self.assertEqual(STATES["PR"], "Puerto Rico")

    def test_exact_official_directory_labels(self):
        markup = '<a href="https://example.gov/claims">California</a><a href="https://example.gov/ny">New York (NY)</a><a href="https://example.gov/ny2">New York (NY)</a><a href="https://example.gov/bad">Texas news</a><a href="javascript:alert(1)">Texas</a><a href="https://fake.example/">Ohio (TX)</a>'
        self.assertEqual(list(state_links(markup, NAUPA)), [
            ("CA", "California", "https://example.gov/claims"),
            ("NY", "New York", "https://example.gov/ny"),
        ])

    def test_only_secure_links(self):
        markup = '<a href="http://example.gov">Texas</a><a href="https://user:pass@example.gov">Florida</a><a href="https://example.gov">Alaska</a>'
        self.assertEqual(list(state_links(markup, SOCIAL)), [("AK", "Alaska", "https://example.gov")])

    def test_texas_legacy_naupa_referral_uses_official_search(self):
        markup = (
            '<a href="https://claimittexas.org/">Texas</a>'
            '<a href="https://claimittexas.org">Texas (TX)</a>'
            '<a href="https://example.gov/claims">Arizona</a>'
        )
        self.assertEqual(list(state_links(markup, NAUPA)), [
            ("TX", "Texas", "https://claimittexas.gov/"),
            ("AZ", "Arizona", "https://example.gov/claims"),
        ])
        self.assertEqual(list(state_links(
            '<a href="https://claimittexas.org">Texas (TX)</a>', NAUPA
        )), [("TX", "Texas", "https://claimittexas.gov/")])

    def test_texas_referral_correction_is_narrow(self):
        fixtures = [
            (NAUPA, "Texas", "https://claimittexas.gov/"),
            (NAUPA, "Texas", "https://claimittexas.org/other"),
            (NAUPA, "Texas", "https://claimittexas.org/?q=example"),
            (NAUPA, "Texas", "https://claimittexas.org.example/"),
            (SOCIAL, "Texas", "https://claimittexas.org/"),
            (NAUPA, "Ohio", "https://claimittexas.org/"),
        ]
        for base, label, url in fixtures:
            with self.subTest(base=base, label=label, url=url):
                self.assertEqual(list(state_links(
                    f'<a href="{url}">{label}</a>', base
                ))[0][2], url)

    def test_refund_rows_are_case_links(self):
        markup = '<a href="/enforcement/refunds/navigation">Navigation</a><table><tr><td><a href="/enforcement/refunds/example"><b>Example</b> Refund</a></td><td><a href="https://fake.example/enforcement/refunds/other">Imposter</a></td></tr><tr><td><a href="/enforcement/refunds/example">Duplicate</a></td></tr></table>'
        self.assertEqual(list(ftc_refunds(markup)), [("Example Refund", FTC + "/example")])

if __name__ == "__main__":
    unittest.main()
