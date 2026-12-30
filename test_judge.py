import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import judge


class JudgeTests(unittest.TestCase):
    def test_limit(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d)/'counts.sqlite'
            for i in range(30):
                self.assertTrue(judge.reserve(db, i*45))
                self.assertFalse(judge.reserve(db, i*45+1))
            self.assertFalse(judge.reserve(db,9999999))

    def test_only_fixed_examples(self):
        with self.assertRaises(ValueError):
            judge.investigate('https://example.com',print)

    def test_no_download_on_partial_result(self):
        item = dict(method='search',tests=[dict(ok=True)],regressions=[],diff='patch')
        result = dict(sha=judge.SHA,base=[dict(ok=False)],agents=[dict(id=1,attempts=[item])],
                      verdict='Partially verified',winner=1,ms=123)
        with patch.object(judge.engine,'investigate',return_value=result):
            self.assertIsNone(judge.investigate(judge.CASES[0],print)['winner'])
