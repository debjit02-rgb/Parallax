import unittest
from lab.model import compact_source

class SourceTests(unittest.TestCase):
    def test_guard(self):
        s='m.py:1\ndef f(x):\n    """Example\n    >>> f(4)\n    """\n    if x < 1:\n        return x'
        self.assertEqual(compact_source(s),'m.py:1\ndef f(x):\n    if x < 1:\n        return x')
    def test_partial(self):
        self.assertEqual(compact_source('    if x:'),'    if x:')
