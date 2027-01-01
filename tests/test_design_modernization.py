import unittest
from pathlib import Path

class DesignModernizationTests(unittest.TestCase):
    def setUp(self):
        self.html = (Path(__file__).parents[1] / "index.html").read_text(encoding="utf-8")

    def test_warm_standard_palette_and_chica_logo(self):
        self.assertIn("Chica Ching Design Modernization", self.html)
        self.assertIn("--bg:#211b18", self.html)
        self.assertIn("--accent:#35d07f", self.html)
        self.assertIn('src="assets/chica-map-logo.svg"', self.html)
        self.assertIn('alt="Chica"', self.html)

    def test_clearview_remains_explicitly_high_contrast(self):
        self.assertIn("html.cv{--cv-bg:#000;--cv-fg:#fff", self.html)
        self.assertIn("data-cv-color=yellow", self.html)

if __name__ == "__main__":
    unittest.main()
