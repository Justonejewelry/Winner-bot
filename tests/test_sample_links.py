import sys, unittest
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from sample_links import apply_sample_link, load_sample_registry, official_url
from intelligence import canonical_url, fingerprint
from sweep_links import clean_title

class SampleLinksTests(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 12, 29)
        self.item = {"url":"https://www.freeflys.com/sample/test/", "title":"Exact Product", "category":"Free sample", "status":"listed"}
        self.row = {"title":"Exact Product","route":"direct","offerUrl":"https://brand.example.com/request","evidenceType":"official","evidenceUrl":"https://brand.example.com/terms","costEvidence":"free-item","checkedOn":"2026-12-29"}
    def apply(self, **changes):
        registry={(canonical_url(self.item["url"]),clean_title(self.row["title"])):{**self.row,**changes}}
        item=dict(self.item)
        apply_sample_link(item,registry,self.today)
        return item
    def test_direct_does_not_confirm_shipping(self):
        item=self.apply()
        self.assertEqual(item["sampleRoute"],"direct")
        self.assertEqual(item["sampleCostEvidence"],"free-item")
        self.assertNotEqual(fingerprint(item),fingerprint(self.item))
    def test_stale_and_deadline(self):
        self.assertEqual(self.apply(checkedOn="2026-12-01")["sampleRoute"],"stale")
        self.assertNotIn("sampleRoute",self.apply(checkedOn="2026-12-30"))
        item=self.apply(deadline="2026-12-28")
        self.assertEqual(item["sampleRoute"],"unavailable")
        self.assertEqual(item["sampleOfferUrl"],"")
    def test_title_and_unsafe(self):
        self.item["title"]="Wrong product"
        self.assertNotIn("sampleRoute",self.apply())
        self.item["title"]="Exact Product"
        for url in ("https://www.freeflys.com/other","https://tryspree.com/offer","https://bit.ly/test","https://brand.example.com/redirect?url=bad"):
            self.assertFalse(official_url(url,self.item["url"]))
            self.assertNotIn("sampleRoute",self.apply(offerUrl=url))
    def test_directory_hostname_trailing_dot_is_not_official(self):
        for url in (
            "https://tryspree.com./offer",
            "https://www.TrySpree.com./offer",
            "https://rewards.tryspree.com./offer",
            "https://freebies.com./evidence",
        ):
            with self.subTest(url=url):
                self.assertEqual(official_url(url,self.item["url"]), "")
                self.assertNotIn("sampleRoute",self.apply(offerUrl=url))
                self.assertNotIn("sampleRoute",self.apply(evidenceUrl=url,costEvidence="free-delivery"))
        self.assertEqual(official_url("https://brand.example.com/offer",self.item["url"]),
                         "https://brand.example.com/offer")
        self.assertEqual(self.apply()["sampleRoute"],"direct")
    def test_source_reported_not_direct_or_free(self):
        self.assertNotIn("sampleRoute",self.apply(evidenceType="source-reported"))
        item=self.apply(route="manual",evidenceType="source-reported",costEvidence="free-delivery")
        self.assertEqual(item["sampleCostEvidence"],"unknown")
    def test_registry(self):
        registry = load_sample_registry()
        self.assertGreaterEqual(len(registry),19)
        shirt = next(x for x in registry.values() if "ShirtNSticker" in x["title"])
        item={"url":shirt["listingUrl"],"title":shirt["title"],"category":"Free sample"}
        apply_sample_link(item,registry,self.today)
        self.assertEqual(item["sampleRoute"],"direct")
        self.assertEqual(item["sampleCostEvidence"],"free-delivery")
