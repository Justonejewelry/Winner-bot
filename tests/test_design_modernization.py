import base64
import hashlib
import re
import xml.etree.ElementTree as ET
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
        self.modernization_css = self.html.split(
            "/* Chica Ching Design Modernization: warm human-centered Standard theme */", 1
        )[1].split("</style>", 1)[0]

    def css_color(self, token):
        match = re.search(rf"{re.escape(token)}:(#[0-9a-fA-F]{{6}})", self.modernization_css)
        self.assertIsNotNone(match, f"missing modernization color {token}")
        return match.group(1).lower()

    def test_warm_standard_palette_and_chica_logo(self):
        self.assertIn("Chica Ching Design Modernization", self.html)
        self.assertEqual(self.css_color("--bg"), "#211b18")
        self.assertEqual(self.css_color("--accent"), "#35d07f")
        self.assertRegex(
            self.html,
            r'<div class="brandmark"><img src="assets/chica-map-green\.svg" alt="Chica Ching logo"></div>',
        )

    def test_actual_map_mascot_and_offline_asset(self):
        root = Path(__file__).parents[1]
        mark = ET.parse(root / "assets/chica-map-green.svg").getroot()
        ns = {"svg": "http://www.w3.org/2000/svg"}
        image = mark.find("svg:image", ns)
        self.assertIsNotNone(image)
        encoded = image.attrib["{http://www.w3.org/1999/xlink}href"]
        self.assertTrue(encoded.startswith("data:image/png;base64,"))
        original = base64.b64decode(encoded.split(",", 1)[1], validate=True)
        git_blob = hashlib.sha1(f"blob {len(original)}\0".encode() + original).hexdigest()
        self.assertEqual(git_blob, "159a1672b5aa7a2aa67ab08265ac2bd55a6990b8")
        matrix = mark.find(".//svg:feColorMatrix", ns)
        values = [float(n) for n in matrix.attrib["values"].split()]
        self.assertEqual(len(values), 20)
        def transform(rgb):
            rgba = (*rgb, 255, 255)
            return tuple(round(sum(v * c for v, c in zip(values[i:i+5], rgba))) for i in (0, 5, 10))
        for gray in (0, 24, 128, 255):
            self.assertEqual(transform((gray, gray, gray)), (gray, gray, gray))
        self.assertEqual(transform((197, 19, 175)), (53, 208, 127))
        self.assertIn("'./assets/chica-map-green.svg'", (root / "sw.js").read_text())

    def test_standard_palette_contrast_regression(self):
        # Parse the approved Standard theme so future palette edits cannot bypass AA coverage.
        active_tab = re.search(
            r"\.tab\.active\{[^}]*background:(#[0-9a-fA-F]{6})[^}]*color:(#[0-9a-fA-F]{6})",
            self.modernization_css,
        )
        self.assertIsNotNone(active_tab, "missing active-tab modernization colors")
        link = re.search(r"a\{color:(#[0-9a-fA-F]{6})", self.modernization_css)
        self.assertIsNotNone(link, "missing modernization link color")
        pairs = (
            (self.css_color("--text"), self.css_color("--bg")),
            (self.css_color("--muted"), self.css_color("--surface")),
            (self.css_color("--accent"), self.css_color("--surface")),
            (link.group(1), self.css_color("--bg")),
            (active_tab.group(2), active_tab.group(1)),
            (self.css_color("--warn"), self.css_color("--bg")),
        )
        for foreground, background in pairs:
            with self.subTest(foreground=foreground, background=background):
                self.assertGreaterEqual(_contrast(foreground, background), 4.5)

    def test_clearview_remains_explicitly_high_contrast(self):
        self.assertIn("html.cv{--cv-bg:#000;--cv-fg:#fff", self.html)
        self.assertIn("data-cv-color=yellow", self.html)


if __name__ == "__main__":
    unittest.main()
