import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import ROOT, build
from contrast import add_occupation, comparison
from refresh import quarters, refresh


class DataTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for name in ["web", "data"]:
            shutil.copytree(ROOT / name, self.root / name)
        for name in ["tool.json","README.md"]:
            shutil.copyfile(ROOT / name,self.root / name)

    def test_summaries_reconcile_and_are_linked(self):
        build(self.root)
        dist = self.root / "dist"
        index = json.loads((dist / "data/index.json").read_text())
        entries = index["quarters"]
        self.assertEqual(sum(q["row_count"] for q in entries),index["row_count"])
        base = "https://coolcode.ca/lmiatrail/"
        urls = [x[0].text for x in ET.parse(dist / "sitemap.xml").getroot()]
        self.assertEqual(len(urls),len(set(urls)))

        def check_offer_guidance(html):
            self.assertEqual(html.count('id="job-offer"'), 1)
            self.assertIn("https://antifraudcentre-centreantifraude.ca/scams-fraudes/job-emploi-eng.htm", html)
            self.assertIn("https://www.canada.ca/en/employment-social-development/services/foreign-workers/protected-rights.html", html)

        check_offer_guidance((dist / "index.html").read_text())
        for url in urls:
            self.assertTrue(url.startswith((base+"places/", base+"compliance/")))
            html=(dist / url.removeprefix(base) / "index.html").read_text()
            self.assertIn(f'rel="canonical" href="{url}"',html)
            if url.startswith(base + "places/"):
                check_offer_guidance(html)
        self.assertIn(base + "places/trends/", urls)
        trends = (dist / "places/trends/index.html").read_text()
        self.assertEqual(trends.count('class="pair"'),len(entries))
        self.assertIn('BreadcrumbList',trends)
        for entry in entries:
            self.assertIn(f'{entry["positions"]:,}<span class="sr"> approved positions',trends)
            self.assertIn(f'{entry["lmias"]:,}<span class="sr"> positive LMIAs',trends)
            self.assertIn('#quarter='+entry["quarter"],trends)
        annual = (dist / "compliance/decisions-by-year/index.html").read_text()
        data = json.loads((dist / "data/compliance.json").read_text())
        self.assertIn(f"{data['count']:,} decision records", annual)
        self.assertIn(base + "compliance/decisions-by-year/", urls)
        self.assertEqual(sum(r["day"] is None for r in data["rows"]), sum(
            1 for r in data["rows"] if r["day"] is None and r["decision"]))
        latest = entries[-1]
        qhtml = (dist / "places" / latest["quarter"].lower() / "index.html").read_text()
        self.assertIn(f'{latest["positions"]:,} positions', qhtml)
        self.assertIn(latest["url"],qhtml)
        html=(dist/'places/ontario/index.html').read_text()
        self.assertIn('class="measure positions"',html)
        self.assertIn("province=Ontario",html)
        self.assertIn("noc=63200",(dist/'places/noc-63200/index.html').read_text())
        self.assertNotIn("{{",(dist/'index.html').read_text())

    def test_two_counts_per_occupation(self):
        summary = {}
        for title, lmias, positions in [("11111-People", 3, 7), ("11111-People", 1, 2),
                                        ("22222-Another", 4, 6), ("(blank)", 1, 1)]:
            add_occupation(summary, "2026Q2", title, lmias, positions)
        self.assertEqual(list(summary), ["11111", "22222"])
        self.assertEqual(summary["11111"]["totals"]["2026Q2"], [4, 9, 2])
        entry = [{"quarter":"2026Q2", "url":"https://example.com/book.xlsx"}]
        cfg = {"quarter":"2026Q2", "pairs":{"two":["11111", "22222"]}}
        chart = comparison(summary, cfg, entry)
        self.assertIn('<strong>9</strong>', chart)
        self.assertIn('4 positive LMIAs', chart)
        for codes in [["11111","11111"],["11111","99999"]]:
            cfg["pairs"]["two"] = codes
            with self.assertRaisesRegex(ValueError, "two distinct"):
                comparison(summary, cfg, entry)
        with self.assertRaisesRegex(ValueError, "available comparison"):
            comparison(summary, cfg, [])

    def test_rejects_wrong_assessment_total(self):
        path=self.root/'web/data/index.json'
        data=json.loads(path.read_text())
        data["quarters"][0]["lmias"]+=1
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,"LMIA totals"):
            build(self.root)

    def test_extra_occupation_does_not_require_code_change(self):
        config = self.root/"data/sources.json"
        data=json.loads(config.read_text())
        data["occupation_guides"].append("85100")
        data["opening_comparison"]["pairs"]["kitchen"] = ["63200","63202"]
        config.write_text(json.dumps(data))
        build(self.root)
        self.assertTrue((self.root/"dist/places/noc-85100/index.html").exists())
        root = (self.root/"dist/index.html").read_text()
        payload = json.loads(re.search(r'id="comparison-data">(.*?)</script>', root)[1])
        self.assertEqual(payload["config"]["pairs"]["kitchen"], ["63200","63202"])
        self.assertIn("63202", payload["jobs"])

    def test_corrupt_shard_preserves_previous_build(self):
        build(self.root)
        before=(self.root/'dist/sitemap.xml').read_bytes()
        (self.root/'web/data/2025Q3.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'fingerprint'):
            build(self.root)
        self.assertEqual(before,(self.root/'dist/sitemap.xml').read_bytes())

    def test_missing_release_keeps_existing_check_time(self):
        config=json.loads((self.root/'data/sources.json').read_text())
        path = self.root/'web/data/index.json'
        before = path.read_bytes()
        resource={"language":["en"],"name":"2025Q3-Positive LMIA records","format":"XLSX","url":"https://open.canada.ca/sample.xlsx"}
        source={"success":True,"result":{"license_url":config['licence'],"resources":[resource]}}
        with self.assertRaisesRegex(ValueError,"Previously published"):
            refresh(self.root,read=lambda _:json.dumps(source).encode())
        self.assertEqual(before,path.read_bytes())

    def test_future_quarters_and_gaps(self):
        def record(key):
            return {"language":["en"],"format":"XLSX","name":key+"-Positive LMIA results","url":key}
        self.assertEqual(list(quarters([record("2026Q4"),record("2027Q1")],"2026Q4")),["2026Q4","2027Q1"])
        with self.assertRaisesRegex(ValueError,"Missing source quarter"):
            quarters([record("2026Q4"),record("2027Q2")],"2026Q4")


if __name__ == "__main__":
    unittest.main()
