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

    def test_refund_rows_are_case_links(self):
        markup = '<a href="/enforcement/refunds/navigation">Navigation</a><table><tr><td><a href="/enforcement/refunds/example"><b>Example</b> Refund</a></td><td><a href="https://fake.example/enforcement/refunds/other">Imposter</a></td></tr><tr><td><a href="/enforcement/refunds/example">Duplicate</a></td></tr></table>'
        self.assertEqual(list(ftc_refunds(markup)), [("Example Refund", FTC + "/example")])

if __name__ == "__main__":
    unittest.main()
