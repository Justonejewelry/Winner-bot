"""Regression checks for accessible names of legacy dialogs and their icon close buttons."""
from html.parser import HTMLParser
from pathlib import Path
import unittest


DIALOGS = {
    "moreSheet": ("More sections", None, "Close tools and settings"),
    "oppDialog": (None, "oppHeading", "Close opportunity form"),
    "detailDialog": (None, "detailTitle", "Close opportunity details"),
    "winDialog": (None, "winDialogHeading", "Close realized win form"),
    "sampleDialog": (None, "sampleDialogHeading", "Close sample offer form"),
    "ideaDialog": (None, "ideaDialogHeading", "Close research idea form"),
}


class DialogParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.dialogs = {}
        self.ids = {}
        self.current = None
        self.button = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids[attrs["id"]] = self.ids.get(attrs["id"], 0) + 1
        if tag == "dialog":
            self.current = attrs.get("id")
            self.dialogs[self.current] = {"attrs": attrs, "headings": [], "buttons": []}
        if self.current is None:
            return
        if tag == "h2" and "id" in attrs:
            self.dialogs[self.current]["headings"].append(attrs["id"])
        if tag == "button":
            self.button = {"attrs": attrs, "text": ""}
            self.dialogs[self.current]["buttons"].append(self.button)

    def handle_data(self, data):
        if self.button is not None:
            self.button["text"] += data

    def handle_endtag(self, tag):
        if tag == "button":
            self.button = None
        if tag == "dialog":
            self.current = None


class DialogAccessibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.parsed = DialogParser()
        cls.parsed.feed((root / "index.html").read_text(encoding="utf-8"))

    def test_dialog_names_reference_their_own_unique_heading(self):
        for dialog_id, (label, heading, _) in DIALOGS.items():
            with self.subTest(dialog=dialog_id):
                dialog = self.parsed.dialogs[dialog_id]
                if label:
                    self.assertEqual(dialog["attrs"].get("aria-label"), label)
                else:
                    self.assertEqual(dialog["attrs"].get("aria-labelledby"), heading)
                    self.assertIn(heading, dialog["headings"])
                    self.assertEqual(self.parsed.ids.get(heading), 1)

    def test_all_dialogs_have_an_accessible_name(self):
        for dialog_id, dialog in self.parsed.dialogs.items():
            with self.subTest(dialog=dialog_id):
                attrs = dialog["attrs"]
                if attrs.get("aria-label", "").strip():
                    continue
                heading = attrs.get("aria-labelledby")
                self.assertTrue(heading)
                self.assertIn(heading, dialog["headings"])
                self.assertEqual(self.parsed.ids.get(heading), 1)

    def test_icon_close_buttons_have_action_names_and_do_not_submit(self):
        for dialog_id, (_, _, label) in DIALOGS.items():
            with self.subTest(dialog=dialog_id):
                buttons = self.parsed.dialogs[dialog_id]["buttons"]
                icons = [b for b in buttons if "data-close" in b["attrs"] and b["text"].strip() == "✕"]
                self.assertEqual(len(icons), 1)
                self.assertEqual(icons[0]["attrs"].get("aria-label"), label)
                self.assertEqual(icons[0]["attrs"].get("type"), "button")


if __name__ == "__main__":
    unittest.main()
