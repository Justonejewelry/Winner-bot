import json
import os
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from intelligence import canonical_url, enrich, identity, MAX_HISTORY


def record(path, title="Lead"):
    return {"url": "https://example.org/" + path, "title": title, "category": "Resource", "summary": "Details",
            "verification": "Unverified", "status": "listed"}


def scan(at, rows, previous=None, status="ok"):
    return enrich({"generatedAt": at, "items": rows}, previous or {},
                  [{"name": "Test feed", "url": "https://example.org/feed", "status": status, "recordsSeen": len(rows)},
                   {"name": "Directory", "url": "https://example.org/guide", "status": "directory", "recordsSeen": 1}])


class IntelligenceTests(unittest.TestCase):
    def test_tracking_parameters_removed_but_significant_ids_kept(self):
        self.assertEqual(canonical_url("HTTPS://example.org:443/A?id=123&Utm_source=test#anchor"),
                         "https://example.org/A?id=123")
        self.assertNotEqual(identity(record("A")), identity(record("a")))
        self.assertNotEqual(identity(record("a?ref=1")), identity(record("a?ref=2")))
        self.assertEqual(canonical_url("javascript:alert(1)"), "")
        self.assertEqual(canonical_url("https://user:pass@example.org/a"), "")

    def test_baseline_new_change_absence_and_return(self):
        a = scan("2026-12-01T00:00:00+00:00", [record("a"), record("b")])
        self.assertEqual(a["intelligence"]["summary"]["baseline"], 2)
        self.assertEqual(a["intelligence"]["summary"]["new"], 0)
        b = scan("2026-12-01T06:00:00+00:00", [record("a", "Revised"), record("c")], a)
        self.assertEqual(b["intelligence"]["summary"]["updated"], 1)
        self.assertEqual(b["intelligence"]["summary"]["new"], 1)
        self.assertEqual(b["intelligence"]["summary"]["notReturned"], 1)
        self.assertEqual(b["items"][0]["firstSeenAt"], a["generatedAt"])
        self.assertEqual(b["items"][0]["lastSeenAt"], b["generatedAt"])
        c = scan("2026-12-01T12:00:00+00:00", [record("a", "Revised"), record("b"), record("c")], b)
        self.assertEqual(c["intelligence"]["summary"]["reappeared"], 1)
        self.assertEqual(c["intelligence"]["summary"]["unchanged"], 2)
        self.assertEqual(len(c["intelligence"]["history"]), 3)

    def test_health_warnings_and_reference_directories(self):
        a = scan("2026-12-01T00:00:00+00:00", [record("a")])
        b = scan("2026-12-01T06:00:00+00:00", [], a, "partial")
        c = scan("2026-12-01T12:00:00+00:00", [], b, "error")
        meta = c["intelligence"]
        self.assertEqual(meta["summary"]["sourcesChecked"], 1)
        self.assertEqual(meta["summary"]["sourcesHealthy"], 0)
        self.assertEqual(meta["summary"]["sourcesWithWarnings"], 1)
        health = next(s for s in meta["sourceHealth"] if s["name"] == "Test feed")
        self.assertEqual(health["consecutiveWarnings"], 2)
        self.assertEqual(health["lastHealthyAt"], a["generatedAt"])
        self.assertEqual(meta["summary"]["notReturned"], 0)
        self.assertEqual(meta["summary"]["absent"], 1)
        self.assertEqual(c["items"], [])  # no stale phantom availability

    def test_handle_legacy_index_without_new_lead_inflation(self):
        prior = {"generatedAt": "2026-12-01T00:00:00+00:00", "items": [record("a")]}
        out = scan("2026-12-01T06:00:00+00:00", [record("a")], prior)
        self.assertEqual(out["intelligence"]["summary"]["unchanged"], 1)
        self.assertEqual(out["intelligence"]["summary"]["new"], 0)

    def test_retention_and_bounded_history(self):
        from datetime import datetime, timedelta, timezone
        at = datetime(2026, 11, 1, tzinfo=timezone.utc)
        prev = scan(at.isoformat(), [record("old")])
        for i in range(1, 40):
            prev = scan((at+timedelta(days=i)).isoformat(), [record("current")], prev)
        self.assertEqual(len(prev["intelligence"]["history"]), MAX_HISTORY)
        self.assertNotIn(identity(record("old")), prev["intelligence"]["state"])

    def test_collector_with_mock_public_sources(self):
        class Resp:
            def __init__(self, body): self.body = body
            def __enter__(self): return self
            def __exit__(self, *_): return False
            def read(self, _size=-1): return self.body
        def fake(req, timeout):
            url = req.full_url
            if "api.grants.gov" in url:
                return Resp(json.dumps({"errorcode": 0, "data": {"oppHits": [{"id":"1","title":"Veteran program","closeDate":"", "oppStatus":"posted"}]}}).encode())
            if url == "https://unclaimed.org/search/":
                return Resp(b'<a href="https://example.gov/ca-property">California</a><a href="https://example.gov/ny-property">New York</a><a href="https://claimittexas.org/">Texas</a>')
            if url == "https://www.usa.gov/state-social-services":
                return Resp(b'<a href="https://example.gov/ca-benefits">California (CA)</a>')
            if url == "https://www.ftc.gov/enforcement/refunds":
                return Resp(b'<table><tr><td><a href="/enforcement/refunds/example">Example Refund</a></td></tr></table>')
            if "instant-win" in url:
                raise OSError("source unavailable")
            if "freeflys" in url:
                return Resp(b"<html><h2>Today's Free Samples by Mail:</h2><ul><li><a href='/free-samples/free-20oz-sprite/'>FREE 20oz Sprite</a></li><li><a href='/free-stuff-freebies/free-kong-toy-for-dogs-or-cats/'>FREE KONG Toy for Dogs or Cats</a></li><li><a href='/free-samples/gift-card/'>FREE Gift Card</a></li><li><a href='https://example.org/sample'>FREE Sample Box</a></li><li><a href='/free-samples/free-20oz-sprite/'>FREE 20oz Sprite</a></li></ul><h2>Other posts</h2><ul><li><a href='/free-samples/free-cream/'>FREE Cream Sample</a></li></ul></html>")
            if "reallyfreesamples" in url:
                raise AssertionError("Retired source must not be fetched")
            if "tryspree.com" in url:
                return Resp(b'<a href="/products/12-free-perfume"><span>By mail No purchase US only Online form</span><h3>Perfume Sample</h3></a>')
            if "freestufftimes.com" in url:
                if url.endswith("/feed/"):
                    return Resp(b"<rss><channel></channel></rss>")
                return Resp(b'<article class="post fst-card category-one-entry"><h2><a href="/contests/29/example-sweep/">Example direct sweep</a></h2><a href="https://example.org/enter">Enter giveaway</a><a href="https://example.org/rules">Official Rules</a></article>')
            return Resp(b"<rss><channel><item><title>Contest</title><link>https://example.org/prize?utm_source=feed</link><description>Read rules</description></item></channel></rss>")
        old = Path.cwd()
        try:
            with tempfile.TemporaryDirectory() as temp:
                os.chdir(temp)
                with patch("urllib.request.urlopen", side_effect=fake), patch("time.sleep"):
                    runpy.run_path(str(SCRIPTS/"discover.py"), run_name="__main__")
                    first = json.loads(Path("data/discoveries.json").read_text())
                    runpy.run_path(str(SCRIPTS/"discover.py"), run_name="__main__")
                    second = json.loads(Path("data/discoveries.json").read_text())
                self.assertEqual(first["evidenceSummary"]["sourceRecords"], len(first["items"]))
                self.assertTrue(all(i["evidence"]["userVerificationState"] in ("not-verified","not-applicable") for i in first["items"]))
                self.assertEqual(first["intelligence"]["summary"]["sourcesWithWarnings"], 1)
                self.assertEqual(first["intelligence"]["summary"]["sourcesPaused"], 1)
                self.assertTrue(any(i["source"]=="TrySpree by-mail sample listing" for i in first["items"]))
                self.assertTrue(any(h.get("method")=="public HTML fallback" and h["status"]=="ok" for h in first["intelligence"]["sourceHealth"]))
                self.assertTrue(any(i.get("entryUrl") == "https://example.org/enter" and i.get("entryLinkStatus") == "source-reported" for i in first["items"]))
                self.assertEqual({i["title"] for i in first["items"] if i.get("source") == "Freeflys sample directory"}, {"FREE 20oz Sprite", "FREE KONG Toy for Dogs or Cats"})
                self.assertEqual(sum(i.get("geography") == "state" for i in first["items"]), 4)
                for snapshot in (first, second):
                    matches = [i for i in snapshot["items"] if i["id"] == "state-recovery-tx"]
                    self.assertEqual(len(matches), 1)
                    tx = matches[0]
                    self.assertEqual(tx["url"], "https://claimittexas.gov/")
                    self.assertEqual(tx["sourceUrl"], "https://unclaimed.org/search/")
                    self.assertEqual(tx["status"], "directory")
                    self.assertEqual(tx["states"], ["TX"])
                    self.assertEqual(tx["evidence"]["sourceKind"], "directory")
                    self.assertEqual(tx["evidence"]["userVerificationState"], "not-applicable")
                    self.assertFalse(any(i["url"] == "https://claimittexas.org/" for i in snapshot["items"]))
                self.assertEqual(next(i for i in second["items"] if i["id"] == "state-recovery-tx")["changeStatus"], "unchanged")
                self.assertTrue(any(i.get("states") == ["NY"] and i.get("purpose") == "Recovery" for i in first["items"]))
                self.assertTrue(any(i["title"] == "Example Refund" and i["geography"] == "unknown" for i in first["items"]))
                self.assertEqual(second["intelligence"]["summary"]["new"], 0)
                self.assertEqual(second["intelligence"]["summary"]["unchanged"], len(first["items"]))
                self.assertEqual(sum("/prize" in i["url"] for i in second["items"]), 1)
                self.assertFalse(any(x["status"] == "directory" and x["lastCheckedAt"] for x in second["intelligence"]["sourceHealth"]))
        finally:
            os.chdir(old)


if __name__ == "__main__":
    unittest.main()
