import unittest, json
from unittest.mock import patch
import engine,planner,incident
from run import render
class Tests(unittest.TestCase):
    def test_baseline_and_choice(self):
        data=engine.investigate()
        self.assertEqual(data['base']['score'],6)
        self.assertEqual(data['winner'],'exclusive')
        self.assertEqual([x['score'] for x in data['rows']],[5,8,7])
        self.assertIn('Exclusive expiry',render(data))
    def test_choice_set(self):
        self.assertEqual([i for i in planner.CHOICES if engine.evaluate(i)['score']==8],['exclusive'])
    def test_ambiguous(self):
        rows=[dict(id=i,passed=[True]*8) for i in range(3)]
        self.assertIsNone(engine.decide(rows))
        for r in rows:r['passed'][0]=False
        self.assertIsNone(engine.decide(rows))
        with self.assertRaises(ValueError):engine.decide(rows[:2])
    def test_model_bounds(self):
        for ids in [('early','early','round'),('x','round','strict')]:
            with self.assertRaises(ValueError):planner.validate([dict(id=k,reason='a') for k in ids])
    def test_controller(self):
        with patch('engine.remote') as call:
            def fake(name,code,*args):
                if args:return dict(run=1,sha='a'*40)
                import subprocess,sys
                return json.loads(subprocess.check_output([sys.executable,'-I','-'],input=code.encode()))
            call.side_effect=fake
            self.assertEqual(engine.investigate(1,fly=True)['winner'],'exclusive')
    def test_input(self):
        with self.assertRaises(ValueError):incident.fetch('../test')
        with patch('incident.subprocess.check_output',return_value=b'{"conclusion":"success"}'):
            with self.assertRaises(ValueError):incident.fetch(1)
    def test_output_escape(self):
        self.assertNotIn('</script><img',render(dict(reason='</script><img src=x>')))
