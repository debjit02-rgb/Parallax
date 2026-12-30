import json
import os
import tempfile
import unittest
from unittest.mock import patch
from lab import controller,engine,model,pool,sandbox,service,source
import studio


class Release(unittest.TestCase):
    def test_atomic(self):
        files={'a.py':'def f(x):\n    y=x+1\n'+'\n'*10+'    return y+2\n',
               'b.py':'def g(n):\n    return n+1\n'}
        edits=[dict(file='a.py',before='y=x+1',after='y=x-1'),
               dict(file='a.py',before='return y+2',after='return y-2'),
               dict(file='b.py',before='return n+1',after='return n-1')]
        with patch.dict(os.environ,{'MULTI_EDIT':'yes','MODEL_PROVIDER':'ollama'}),patch.object(model,'ask',return_value={'edits':edits}):
            self.assertEqual(model.edit('','',''),edits)
        result,changes=engine.candidate(files,set(files),edits)
        self.assertEqual(engine.reapply(files,dict(diff=''.join(changes.values()),changes=changes)),result)
        self.assertEqual(changes['a.py'].count('@@ -'),2)
        with self.assertRaises(ValueError):engine.candidate(files,{'a.py'},edits)
        with self.assertRaises(ValueError):engine.candidate(files,set(files),edits+[edits[0]])
        with self.assertRaises(ValueError):engine.apply_diff('drift',changes['a.py'])

    def test_dependencies(self):
        files={'test_x.py':'from pkg.foo import f','src/pkg/foo.py':'from .bar import b','src/pkg/bar.py':'def b(): return 1'}
        self.assertEqual(source.dependencies(files)['test_x.py'],{'src/pkg/foo.py'})
        self.assertEqual(source.dependencies(files)['src/pkg/foo.py'],{'src/pkg/bar.py'})

    def test_ranking(self):
        base=[dict(name='x',ok=False)]
        tests=[dict(name='x',ok=True)]
        self.assertEqual(controller.decide(base,[dict(id=1,size=1,tests=base),dict(id=2,size=3,tests=tests)]),[2])
        with patch.object(controller,'request',return_value=[1]),self.assertRaises(RuntimeError):
            controller.review(sandbox.Job(),base,[])

    def test_gateway_required(self):
        with patch.object(controller.subprocess,'check_output',return_value=b'{}'),self.assertRaises(RuntimeError):
            controller.dispatch({'op':'snapshot'},source)
        with patch.dict(os.environ,{'PUBLIC_HOST':'example.org','GITHUB_ALLOWLIST':'foo/bar'}),self.assertRaises(ValueError):
            controller.snapshot(dict(repo='https://github.com/bad/repo',ref='main'),sandbox.Job())

    def test_pool_cleanup(self):
        files={'test_one.py':'def test_a(): assert 1'}
        with patch.dict(os.environ,{'FLY_ORG':'personal','ENABLE_FLY':'yes','FLY_WORKER_POOL':'qr'}),patch.object(sandbox,'process',return_value='PARALLAX_RESULT=[]') as cli:
            with self.assertRaisesRegex(RuntimeError,'cleanup'):sandbox.fly(files,[],sandbox.Job())
            self.assertEqual(cli.call_args.args[0][2],'exec')
            self.assertNotIn(files['test_one.py'],cli.call_args.args[1])
            self.assertEqual(len(pool.available),3)

    def test_persistent_limit(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'MAX_TOTAL_JOBS':'1'}):
            store=service.Store(d)
            store.save('first',dict(id='one',status='Completed'))
            store.db.close()
            store=service.Store(d)
            with self.assertRaises(RuntimeError):store.start('second',{})
            store.db.close()

    def test_private_proxy(self):
        with patch.dict(os.environ,{'PUBLIC_HOST':'public.example','SPRITE_ADMIN_ONLY':'yes'},clear=True):
            self.assertFalse(studio.private_sprite())
            os.environ['PUBLIC_HOST']='studio--parallax-control--default--example.sprites.app'
            self.assertTrue(studio.private_sprite())
