import json
import unittest
from pathlib import Path
from engine import investigate
from run import render

class FrontendTests(unittest.TestCase):
    def test_evidence_matches_local_experiments(self):
        recorded = json.loads(Path("docs/ui/demo.js").read_text().split("=", 1)[1].strip().rstrip(";"))
        local = investigate()
        outcomes = {r["id"]: r["actual"] for r in local["rows"]}
        self.assertEqual(recorded["winner"], local["winner"])
        for row in recorded["rows"]:
            self.assertEqual(outcomes[row["id"]], row["actual"])

    def test_portable_report(self):
        page = render(investigate())
        self.assertIn("mountReport(", page)
        self.assertNotIn("/*REPORT*/", page)
        self.assertNotIn("<script src", page)
        self.assertNotIn("url(geist", page)
        self.assertNotIn("fetch(", page)

    def test_live_progress(self):
        events = []
        report = investigate(notify=events.append)
        for row in report["rows"]:
            self.assertIn(f"{row['id']} · {row['score']}/8 passed", events)
        self.assertEqual(events[-1], "Comparing evidence")
