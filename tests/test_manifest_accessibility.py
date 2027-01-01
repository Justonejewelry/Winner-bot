"""Keep the installed app usable in both screen orientations."""
import json
from pathlib import Path
import unittest


class ManifestAccessibilityTests(unittest.TestCase):
    def test_orientation_does_not_lock_the_installed_app(self):
        root = Path(__file__).resolve().parents[1]
        manifest = json.loads((root / "manifest.webmanifest").read_text(encoding="utf-8"))
        # A general-purpose dashboard has no essential single orientation.
        # Omission or the explicit "any" value must not constrain rotation.
        self.assertIn(manifest.get("orientation"), (None, "any"))


if __name__ == "__main__":
    unittest.main()
