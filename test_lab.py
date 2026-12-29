"""Offline orchestration tests. No repository code runs on the host."""
import base64,io,json,os,sys,tempfile,threading,unittest,urllib.request,urllib.error,zipfile
from pathlib import Path
from unittest.mock import patch,Mock
import studio
from lab import engine,model,sandbox,source,service

REQUEST=dict(repo='https://github.com/example/units',ref='main',bug='Clamp negative inventory',attempts=1,
             backend='wasi',boundaries=[dict(file='src/units.py',function='stock',args=[-3],expected=0)])
FILES={'src/units.py':'def stock(n):\n    return min(n, 0)\n',
       'tests/test_units.py':'from units import stock\ndef test_positive(): assert stock(2)==2\ndef test_zero(): assert stock(0)==0\n'}
EDIT=dict(file='src/units.py',before='return min(n, 0)',after='return max(n, 0)')
def checks(a=True,b=True,c=True):
    return [dict(name=name,ok=ok,log='' if ok else 'AssertionError')
            for name,ok in zip(['tests/test_units.py::test_positive','tests/test_units.py::test_zero','boundary/1'],[a,b,c])]

class Lab(unittest.TestCase):
    def setUp(self):
        clean=patch.dict(os.environ,{},clear=True)
        clean.start()
        self.addCleanup(clean.stop)

    def run_case(self,results):
        run=Mock(side_effect=results)
        with patch.object(source,'github',return_value=('a'*40,FILES)),patch.object(model,'plan',return_value=['Clamp lower bound']),patch.object(model,'edit',return_value=EDIT):
            return engine.investigate(REQUEST,runner=run)

    def test_mock_github_snapshot_and_clean_reapply(self):
        data=io.BytesIO()
        with zipfile.ZipFile(data,'w') as archive:
            for name,s in FILES.items():archive.writestr('snapshot/'+name,s)
            archive.writestr('snapshot/.env','ignored')
        api=Mock()
        api.open.side_effect=[io.BytesIO(json.dumps({'sha':'a'*40}).encode()),io.BytesIO(data.getvalue())]
        snapshots=[]
        def runner(files,guards,job):
            snapshots.append(files)
            return checks('max(' in files['src/units.py'])
        with patch('urllib.request.build_opener',return_value=api),patch.object(model,'ask',side_effect=[{'ideas':['Clamp lower bound']},EDIT]):
            result=engine.investigate(REQUEST,runner=runner)
        self.assertEqual(result['verdict'],'Verified')
        self.assertEqual(snapshots,[FILES,{**FILES,'src/units.py':'def stock(n):\n    return max(n, 0)\n'},snapshots[-2]])
        self.assertIsNot(snapshots[1],snapshots[2])
        self.assertTrue(api.open.call_args.args[0].full_url.endswith('/zipball/'+'a'*40))

    def test_no_failure_or_skip(self):
        self.assertEqual(self.run_case([checks()])['verdict'],'Inconclusive')
        base=checks(False)
        base[0]['log']='Skipped: feature unavailable'
        self.assertEqual(self.run_case([base])['verdict'],'Execution failed')

    def test_regression(self):
        r=self.run_case([checks(False),checks(True,False)])
        self.assertIsNone(r['winner'])
        self.assertEqual(r['agents'][0]['attempts'][0]['regressions'],['tests/test_units.py::test_zero'])

    def test_no_patch(self):
        for rows in [checks(False),checks(True,True,False),checks()[1:]]:
            self.assertEqual(self.run_case([checks(False),rows])['verdict'],'Rejected')

    def test_clean_failure(self):
        for rerun in (checks(False),TimeoutError()):
            self.assertIsNone(self.run_case([checks(False),checks(),rerun])['winner'])

    def test_concurrency(self):
        gate=threading.Barrier(2,timeout=3)
        def edit(*args):
            gate.wait()
            return EDIT
        with patch.object(source,'github',return_value=('a'*40,FILES)),patch.object(model,'plan',return_value=['first','second']),patch.object(model,'edit',side_effect=edit):
            r=engine.investigate(REQUEST,runner=lambda *_:checks(False))
        self.assertEqual([a['verdict'] for a in r['agents']],['Rejected','Rejected'])

    def test_bad_input(self):
        for change in [dict(count=True),dict(attempts=1.5),dict(ref='../branch'),dict(repo='http://localhost'),dict(backend='fly',confirmed=True),dict(boundaries=[{}])]:
            with self.assertRaises(ValueError):service.validate({**REQUEST,**change})
        with self.assertRaises(ValueError):engine.patch(FILES,set(FILES),{**EDIT,'file':'tests/test_units.py'})

    def test_provider_failure(self):
        os.environ['OLLAMA_URL']='http://127.0.0.1:0'
        with self.assertRaisesRegex(RuntimeError,'Model unavailable'):model.plan('fixture',2)
        os.environ['MODEL_PROVIDER']='hosted'
        with self.assertRaises(ValueError):service.validate(REQUEST)

    def test_worker_limit_and_cancel(self):
        with self.assertRaises(TimeoutError):
            sandbox.process([sys.executable,'-I','-c','import time;time.sleep(5)'],'',.05,sandbox.Job(),{})
        job=sandbox.Job()
        job.cancel.set()
        with self.assertRaises(sandbox.Cancelled):engine.investigate({'sample':'date'},job=job)

    def test_lease_cleanup(self):
        with tempfile.TemporaryDirectory() as root:
            os.environ.update(DATA_DIR=root,ENABLE_FLY='yes')
            with patch.object(sandbox,'process',side_effect=['','','{}',TimeoutError(),'']) as calls:
                with self.assertRaisesRegex(RuntimeError,'policy'):sandbox.fly(FILES,[],sandbox.Job())
            self.assertEqual([c.args[0][2] for c in calls.call_args_list],['create','api','api','destroy','destroy'])
            self.assertEqual(list(Path(root,'leases').iterdir()),[])
            with self.assertLogs(level='ERROR'), patch.object(sandbox,'process',side_effect=['',TimeoutError(),TimeoutError(),TimeoutError()]):
                with self.assertRaisesRegex(RuntimeError,'cleanup'):sandbox.fly(FILES,[],sandbox.Job())
            self.assertEqual(len(list(Path(root,'leases').iterdir())),1)

    def test_unconfirmed_creation_preserves_lease(self):
        with tempfile.TemporaryDirectory() as root:
            os.environ.update(DATA_DIR=root,ENABLE_FLY='yes',FLY_ORG='test-org')
            with self.assertLogs(level='WARNING'), patch.object(sandbox,'process',side_effect=TimeoutError()) as cli:
                with self.assertRaises(TimeoutError):sandbox.fly(FILES,[],sandbox.Job())
            self.assertEqual(cli.call_count,1)
            self.assertEqual(cli.call_args.args[0][2:5],['create','-o','test-org'])
            lease,=Path(root,'leases').iterdir()
            self.assertEqual(json.loads(lease.read_text())['org'],'test-org')

    def test_sprite_cancel_cleanup(self):
        with tempfile.TemporaryDirectory() as root:
            os.environ.update(DATA_DIR=root,ENABLE_FLY='yes',FLY_ORG='test-org')
            policy=json.dumps({'rules':[{'domain':'*','action':'deny'}]})
            with patch.object(sandbox,'process',side_effect=['','',policy,sandbox.Cancelled(),'']) as cli:
                with self.assertRaises(sandbox.Cancelled):sandbox.fly(FILES,[],sandbox.Job())
            calls=cli.call_args_list
            self.assertEqual([c.args[0][2] for c in calls],['create','api','api','exec','destroy'])
            self.assertTrue(all(c.args[0][3:5]==['-o','test-org'] for c in calls))
            self.assertIsNone(calls[-1].args[3])
            self.assertFalse(list(Path(root,'leases').iterdir()))

    def test_restart_and_owner(self):
        with tempfile.TemporaryDirectory() as d:
            store=service.Store(d)
            store.save('one',dict(id='abc',status='Running',events=[]))
            store.db.close()
            store=service.Store(d)
            self.assertEqual(store.get('one','abc')['status'],'Failed')
            self.assertIsNone(store.get('two','abc'))
            self.assertFalse(store.cancel('two','abc'))
            store.db.close()

    def test_node_adapter(self):
        for ext in ('js','ts'):
            name='lib/units.'+ext
            files={name:'function stock(n) {\n  return Math.min(n, 0);\n}\n','units.test.'+ext:''}
            changed,_=engine.patch(files,{name},dict(file=name,before='return Math.min(n, 0);',after='return Math.max(n, 0);'))
            compile(sandbox.remote_script(changed,[]),'sprite','exec')
            self.assertIn('Math.max',changed[name])

    def test_cancel_active_job_and_retry(self):
        entered=threading.Event()
        def gated(files,guards,job):
            entered.set()
            job.cancel.wait(3)
            job.check()
        def finished(store,key):
            for _ in range(100):
                row=store.get('owner',key)
                if row['status']!='Running':return row
                threading.Event().wait(.02)
            self.fail('Job did not finish')
        with tempfile.TemporaryDirectory() as root:
            store=service.Store(root)
            req=service.validate(dict(sample='date',backend='wasi'))
            with patch.object(sandbox,'wasi',gated):
                key=store.start('owner',req)
                self.assertTrue(entered.wait(2))
                self.assertFalse(store.cancel('other',key))
                self.assertTrue(store.cancel('owner',key))
                row=finished(store,key)
                self.assertEqual(row['status'],'Cancelled')
            retry=store.start('owner',service.validate(row['request']))
            self.assertNotEqual(retry,key)
            self.assertEqual(finished(store,retry)['status'],'Failed')
            self.assertEqual(len(store.summaries('owner')),2)
            store.db.close()

    def test_http_auth_history_events_and_failure(self):
        with tempfile.TemporaryDirectory() as d,patch.object(studio,'STORE',None),patch.object(studio.Handler,'log_message'),studio.ThreadingHTTPServer(('127.0.0.1',0),studio.Handler) as srv:
            os.environ.update(DATA_DIR=d,PARALLAX_USERS=json.dumps({'reader':'x'*18}))
            url=f'http://127.0.0.1:{srv.server_port}'
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            def request(path,body=None,auth=True):
                headers={'Origin':url,'X-Parallax-Token':studio.TOKEN}
                if auth:headers['Authorization']='Basic '+base64.b64encode(b'reader:'+b'x'*18).decode()
                with urllib.request.urlopen(urllib.request.Request(url+path,body,headers),timeout=4) as res:return res.read()
            try:
                with self.assertRaises(urllib.error.HTTPError) as err:request('/state',auth=False)
                self.assertEqual(err.exception.code,401)
                err.exception.close()
                self.assertEqual(json.loads(request('/state')),[])
                key=json.loads(request('/api/jobs',b'{"sample":"date","backend":"wasi"}'))['id']
                self.assertIn(b'WASI_HOME',request('/events/'+key))
                self.assertEqual(json.loads(request('/api/jobs/'+key))['status'],'Failed')
            finally:
                srv.shutdown()
                if studio.STORE:studio.STORE.db.close()

class TrustedHarnessTests(unittest.TestCase):
    """Only these literal, reviewed examples may execute here. No model or repository input."""
    def test_reviewed_python(self):
        import subprocess
        files={'test_reviewed.py':'def test_add(): assert 2+2==4\ndef test_subtract(): assert 3-1==1\n'}
        with tempfile.TemporaryDirectory() as d:
            raw=subprocess.check_output([sys.executable,'-I','-'],cwd=d,input=sandbox.remote_script(files,[]),text=True)
        self.assertEqual([r['ok'] for r in sandbox.results(raw)],[True,False])

    def test_reviewed_node(self):
        import subprocess,shutil
        if not shutil.which('node') or int(subprocess.check_output(['node','-p','process.versions.node.split(".")[0]']))<24:
            self.skipTest('Node 24+ not installed')
        for ext,annotation in [('js',''),('ts',': number')]:
            body="""const test = require('node:test');
const assert = require('node:assert/strict');
const n%s = 2;
test('positive', () => assert.equal(n,2));
test('negative', () => assert.equal(n,3));
"""%annotation
            files={'reviewed.test.'+ext:body}
            with tempfile.TemporaryDirectory() as d:
                raw=subprocess.check_output([sys.executable,'-I','-'],cwd=d,input=sandbox.remote_script(files,[]),text=True)
            rows=sandbox.results(raw)
            self.assertEqual([r['ok'] for r in rows],[True,False],rows)
