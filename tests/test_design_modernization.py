import unittest
from pathlib import Path


def _channel(value):
    value /= 255
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def _luminance(color):
    red, green, blue = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * _channel(red) + 0.7152 * _channel(green) + 0.0722 * _channel(blue)


def _contrast(foreground, background):
    light, dark = sorted((_luminance(foreground), _luminance(background)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


class DesignModernizationTests(unittest.TestCase):
    def setUp(self):
        self.html = (Path(__file__).parents[1] / "index.html").read_text(encoding="utf-8")

    def test_warm_standard_palette_and_chica_logo(self):
        self.assertIn("Chica Ching Design Modernization", self.html)
        self.assertIn("--bg:#211b18", self.html)
        self.assertIn("--accent:#35d07f", self.html)
        self.assertIn('src="assets/chica-map-logo.svg"', self.html)
        self.assertIn('alt=""', self.html)

    def test_standard_palette_contrast_regression(self):
        # Keep the approved Standard theme at WCAG AA (4.5:1) for normal text.
        pairs = (
            ("#fff8f2", "#211b18"),
            ("#decabd", "#332823"),
            ("#35d07f", "#332823"),
            ("#8ff0b4", "#211b18"),
            ("#b8f6cd", "#234c38"),
            ("#f4bf62", "#211b18"),
        )
        for foreground, background in pairs:
            with self.subTest(foreground=foreground, background=background):
                self.assertGreaterEqual(_contrast(foreground, background), 4.5)

    def test_clearview_remains_explicitly_high_contrast(self):
        self.assertIn("html.cv{--cv-bg:#000;--cv-fg:#fff", self.html)
        self.assertIn("data-cv-color=yellow", self.html)


if __name__ == "__main__":
    unittest.main()
