import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from lab.engine import apply_diff

ROOT = Path(__file__).parent
LIVE = ROOT / "docs/live"


class LiveTests(unittest.TestCase):
    def test_browser_search_and_download(self):
        search = (LIVE / "mutations.py").read_text()
        self.assertEqual(search, (ROOT / "lab/mutations.py").read_text())
        fixtures = json.loads((LIVE / "cases.json").read_text())
        for name, case in fixtures["cases"].items():
            with self.subTest(name=name):
                events = []
                js = types.SimpleNamespace(report=lambda s: events.append(json.loads(s)))
                with patch.dict(sys.modules, {"js": js}):
                    exec(search + "\n" + (LIVE / "run.py").read_text(),
                         dict(case_name=name, case_json=json.dumps(case), run_seed=39))
                self.assertEqual(events[0]["base"], 4)
                self.assertEqual(len(events), 5)
                self.assertTrue(any(t["trial"]["regressions"] for t in events[1:-1]))
                self.assertEqual(events[-1]["extra"], 100)
                fixed = apply_diff(case["source"], events[-1]["winner"]["diff"])
                namespace = {}
                exec(fixed, namespace)
                for args, expected in case["tests"]:
                    self.assertEqual(namespace[name](*args), expected)
