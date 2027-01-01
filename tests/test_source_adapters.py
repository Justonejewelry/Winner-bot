import sys
import unittest
import urllib.error
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from source_adapters import ContestCards, TrySpreeCards, feed_root, request, reported_deadline, safe_campaign_url, FST_PAGE
from intelligence import enrich


class Response:
    def __init__(self, body=b"good"): self.body = body
    def __enter__(self): return self
    def __exit__(self,*args): return False
    def read(self, size): return self.body


class SourceAdaptersTests(unittest.TestCase):
    def test_bounded_retry_and_denial(self):
        with patch("urllib.request.urlopen",side_effect=[OSError("timeout"),Response()]) as opening:
            delays=[]
            self.assertEqual(request("https://example.org",sleep=delays.append), b"good")
            self.assertEqual(opening.call_count,2)
            self.assertEqual(delays,[1])
        with patch("urllib.request.urlopen",side_effect=urllib.error.HTTPError("https://example.org",403,"denied",{},None)) as opening:
            with self.assertRaises(urllib.error.HTTPError):
                request("https://example.org",sleep=lambda _:self.fail("403 retry"))
            self.assertEqual(opening.call_count,1)
        with patch("urllib.request.urlopen",side_effect=urllib.error.HTTPError("https://example.org",429,"slow",{"Retry-After":"60"},None)) as opening:
            with self.assertRaises(urllib.error.HTTPError):
                request("https://example.org",sleep=lambda _:self.fail("429 retry"))
            self.assertEqual(opening.call_count,1)
        with patch("urllib.request.urlopen",side_effect=OSError("timeout")) as opening:
            with self.assertRaises(OSError):
                request("https://example.org",sleep=lambda _:None)
            self.assertEqual(opening.call_count,2)

    def test_xml_shape(self):
        self.assertEqual(feed_root(b"<rss><channel/></rss>").tag,"rss")
        self.assertTrue(feed_root(b'<feed xmlns="http://www.w3.org/2005/Atom"/>').tag.endswith("feed"))
        with self.assertRaises(ValueError):
            feed_root(b"<html><body>Unexpected page</body></html>")

    def test_exact_contest_cards(self):
        def card(slug,links,deadline="Last day to enter: Thu, Dec 31",cls="category-daily"):
            return f'<article class="post fst-card {cls}"><h2><a href="/contests/29/{slug}/">{slug}</a></h2><span>{deadline}</span>{links}</article>'
        direct='<a href="https://brand.example.org/">Enter giveaway</a>'
        html='<h2><a href="/contests/29/navigation/">Nav</a></h2>'+card("good",direct)+card("referral",'<a href="https://brand.example.org/?r=abc">Enter giveaway</a>')+card("expired",direct,"Ended Mon, Dec 28")+card("ambiguous",direct+'<a href="https://other.example.org/">Enter giveaway</a>')+card("unsafe",'<a href="javascript:alert(1)">Enter giveaway</a>')+card("ended-date",direct,"Last day to enter: Mon, Dec 28")
        p=ContestCards(date(2026,12,29));p.feed(html)
        self.assertEqual(p.parsed,6)
        self.assertEqual(len(p.rows),1)
        title,url,_,entry,category=p.rows[0]
        self.assertEqual(title,"good");self.assertEqual(entry["entryUrl"],"https://brand.example.org/")
        self.assertEqual(entry["entryLinkStatus"],"source-reported")
        self.assertEqual(entry["closeDate"],"2026-12-31");self.assertEqual(entry["entryFrequency"],"daily")
        self.assertEqual(category,"Daily entry")
        self.assertFalse(safe_campaign_url("https://brand.example.org/?affiliate=123", FST_PAGE))
        self.assertEqual(reported_deadline("Last day to enter: Fri, Jan 22, 2027",date(2026,12,29)),"2027-01-22")
        self.assertEqual(reported_deadline("Last day to enter: Sun, Dec 31",date(2026,12,29)),"")

    def test_malformed_campaign_link_does_not_abort_source(self):
        def card(slug, links):
            return f'<article class="fst-card category-daily"><h2><a href="/contests/29/{slug}/">{slug}</a></h2>{links}</article>'
        good = '<a href="https://brand.example.org/entry">Enter giveaway</a>'
        malformed_entry = '<a href="https://[broken">Enter giveaway</a>'
        malformed_rules = '<a href="https://[broken">Official Rules</a>'
        protocol_relative = '<a href="//other.example.org/entry">Enter giveaway</a>'
        html = (card("before", good) + card("bad-entry", malformed_entry)
                + card("bad-rules", good + malformed_rules)
                + card("after", protocol_relative))
        parser = ContestCards(date(2026, 12, 31))
        parser.feed(html)
        self.assertEqual(parser.parsed, 4)
        self.assertEqual([row[0] for row in parser.rows], ["before", "bad-rules", "after"])
        self.assertEqual(parser.rows[1][3]["rulesUrl"], "")
        self.assertEqual(parser.rows[1][3]["entryLinkStatus"], "source-reported")
        self.assertEqual(parser.rows[2][3]["entryUrl"], "https://other.example.org/entry")

    def test_sample_cards(self):
        def card(id,title,body):
            return f'<a href="/products/{id}-some-product"><span>{body}</span><h3>{title}</h3></a>'
        good="By mail No purchase US only · Online form"
        html=card(1,"Perfume Sample",good)+card(2,"Gift Card",good)+card(3,"Dog Toy",good+" Membership needed")+card(4,"Serum Sample","By mail No purchase Canada only · Online form")+card(5,"Coffee Sample",good+" subscription")+card(6,"Dog Treat Sample",good)+card(7,"Body Wash Sample","By mail US only · Online form")+card(8,"Serum Sample",good+" Ended")
        html+='<a href="/products/9-navigation">FREE sample</a>'
        p=TrySpreeCards(lambda title: "Gift Card" not in title);p.feed(html)
        self.assertEqual(p.parsed,8)
        self.assertEqual([x[0] for x in p.rows],["FREE Perfume Sample","FREE Dog Treat Sample"])
        self.assertEqual(p.rows[0][1],"https://www.tryspree.com/products/1-some-product")

    def test_retained_separate_bounded_and_recovery(self):
        source={"name":"Test","url":"https://example.org/feed","status":"ok","recordsSeen":1}
        old={"url":"https://example.org/sample","source":"Test","title":"Old sample","category":"Free sample","entryUrl":"https://example.org/form","status":"listed"}
        def build(day,rows,prev,source_status):
            return enrich({"generatedAt":f"2026-12-{day:02}T12:00:00+00:00","items":rows},prev,[{**source,"status":source_status,"recordsSeen":len(rows)},{"name":"Paused","url":"https://example.org/old","status":"paused","recordsSeen":0}])
        a=build(1,[old],{},"ok");b=build(2,[],a,"error")
        self.assertEqual(b["items"],[])
        self.assertEqual(b["intelligence"]["summary"]["sourcesChecked"],1)
        self.assertEqual(b["intelligence"]["summary"]["sourcesPaused"],1)
        retained=b["intelligence"]["retainedLeads"]
        self.assertEqual(len(retained),1);self.assertEqual(retained[0]["lastSeenAt"],a["generatedAt"])
        self.assertNotIn("entryUrl",retained[0])
        c=build(3,[],b,"filtered")
        self.assertEqual(c["intelligence"]["retainedLeads"],retained)
        self.assertEqual(build(10,[],c,"error")["intelligence"]["retainedLeads"],[])
        self.assertEqual(build(3,[dict(old)],b,"ok")["intelligence"]["retainedLeads"],[])
        self.assertEqual(build(3,[],b,"ok")["intelligence"]["retainedLeads"],[])
