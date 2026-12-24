import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import edition, daily

class JournalTests(unittest.TestCase):
    def test_sample_and_catalog(self):
        sample=json.loads((ROOT/"sample_issue.json").read_text())
        self.assertGreaterEqual(sum(edition.words(x) for x in sample),4000)
        self.assertEqual(len(sample),8)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for date in ("2026-12-24","2026-12-25","2026-12-25"):
                record=edition.build_epub(date,sample,p/(date+".epub"))
                edition.publish_catalog(p,record,keep=2)
            feed=ET.parse(p/"catalog.xml").getroot()
            ns={"a":"http://www.w3.org/2005/Atom"}
            entries=feed.findall("a:entry",ns)
            self.assertEqual(len(entries),2)
            self.assertIn("2026-12-25",entries[0].find("a:title",ns).text)
            for e in entries:
                for l in e.findall("a:link",ns):
                    self.assertTrue((p/l.attrib["href"]).exists())
            rec=edition.build_epub("2026-12-26",sample,p/"2026-12-26.epub")
            edition.publish_catalog(p,rec,keep=2)
            self.assertFalse((p/"2026-12-24.epub").exists())
            self.assertFalse((p/"2026-12-24.jpg").exists())
            edition.validate_epub(p/"2026-12-26.epub")

    def test_choose_and_validate(self):
        cats=daily.CATEGORIES[:3]
        candidates=[{"id":i+1,"category":c,"title":c,"date":"2026-12-23","url":"https://example.com/"+str(i),"source":"Example","snippet":"This is a test source description. "*12} for i,c in enumerate(cats)]
        with patch("daily.ai",return_value={"selected":[{"id":1,"kind":"Deep read"},{"id":1,"kind":"Deep read"},{"id":999,"kind":"Briefing"}]}):
            choices=daily.choose(candidates)
        self.assertEqual(len(choices),3)
        self.assertEqual(len({c["id"] for c,_ in choices}),3)
        with patch("daily.extract",return_value=""),patch("daily.ai",return_value={"title":"A new explanation","deck":"Test","paragraphs":["This is original editorial analysis with no overlap."]}):
            article=daily.article(candidates[0],"Deep read")
            self.assertEqual(article["kind"],"Briefing")
            self.assertEqual(article["sources"][0]["url"],candidates[0]["url"])
        with patch("daily.extract",return_value=""),patch("daily.ai",return_value={"title":"A new explanation","paragraphs":[candidates[0]["snippet"]]}):
            self.assertIsNone(daily.article(candidates[0],"Briefing"))

    def test_missing_api_key_does_not_fallback(self):
        import os
        with patch.dict(os.environ,{"OPENROUTER_API_KEY":""}):
            with self.assertRaises(RuntimeError): daily.ai("test",{},80)

if __name__=="__main__": unittest.main()
