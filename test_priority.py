import io,json,os,tempfile,threading,time,unittest,hashlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from lab import engine,controller,model,pool,hosted,service,sandbox,source
import studio

class Priority(unittest.TestCase):
    def setUp(self):
        runtime=os.getenv('WASI_HOME')
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        token=self.root/'grant'
        token.write_text('mock-only');token.chmod(0o600)
        env=patch.dict(os.environ,dict(SPRITE_ADMIN_ONLY='yes',PUBLIC_HOST='studio--parallax-control--default--test.sprites.app',
            ENABLE_FLY='yes',FLY_WORKER_POOL='qr',FLY_ORG='test',SPRITE_CONNECTOR='parallax-public',
            DATA_DIR=str(self.root),POOL_TOKEN_FILE=str(token),MAX_TOTAL_JOBS='12',MAX_SPRITES='8',
            GITHUB_ALLOWLIST='example/project',HOME=str(Path.home()),PATH=os.environ['PATH']),clear=True)
        env.start();self.addCleanup(env.stop)
        if runtime:os.environ["P1_TEST_RUNTIME"]=runtime
    def test_generated_worker(self):
        import subprocess,sys
        runtime=os.environ.get("P1_TEST_RUNTIME")
        if not runtime:self.skipTest("WASI_HOME required")
        payload=pool.script({"test_fixture.py":"def test_math(): assert 2+2==4"},[])
        code=payload.split("<<'PYTHON'\n",1)[1].split("\nPYTHON",1)[0]
        (self.root/"runtime").symlink_to(Path(runtime).resolve())
        result=subprocess.run([sys.executable,"-I","-"],input=code,text=True,
            cwd=self.root,capture_output=True,timeout=50)
        self.assertEqual(result.returncode,0,result.stderr)
        report,timing=result.stdout.split("PX_TIMING=")
        self.assertTrue(json.loads(timing)[2])
        self.assertTrue(sandbox.results(report)[0]["ok"])
    def test_secrets(self):
        self.assertEqual(hosted.credentials(),'mock-only')
        with patch.dict(os.environ,FLY_API_TOKEN='mock'):
            with self.assertRaises(ValueError):hosted.credentials()
        (self.root/'grant').chmod(0o644)
        with self.assertRaises(ValueError):hosted.credentials()
    def test_budget(self):
        job=sandbox.Job();job.spawns=7
        with self.assertRaises(ValueError):sandbox.fly({},[],job)
        with self.assertRaises(ValueError):service.validate(dict(backend='fly',sample='sort'))
    def test_quarantine(self):
        with patch.object(sandbox,'process',side_effect=sandbox.Cancelled()):
            with self.assertRaises(sandbox.Cancelled):sandbox.fly({'test_a.py':'x'},[],sandbox.Job())
        self.assertEqual(len(list((self.root/'pool-leases').iterdir())),1)
        self.assertEqual(len(pool.available),3)
    def test_parallel(self):
        gate=threading.Barrier(3,timeout=4)
        def simulate(args,script,timeout,job,env):
            self.assertEqual(env['SPRITE_TOKEN'],'mock-only')
            self.assertNotIn('mock-only',script)
            self.assertNotIn('FLY_API_TOKEN',env)
            gate.wait()
            return 'PARALLAX_RESULT=[{"name":"x","ok":true,"log":""}]\nPX_TIMING=[1,2,true]'
        job=sandbox.Job()
        from concurrent.futures import ThreadPoolExecutor
        with patch.object(sandbox,'process',simulate),ThreadPoolExecutor(3) as workers:
            list(workers.map(lambda _:sandbox.fly({'test_a.py':'x'},[],job),range(3)))
        self.assertEqual(len({w['name'] for w in job.workers}),3)
        self.assertFalse(list((self.root/'pool-leases').iterdir()))
    def test_connector(self):
        with patch.object(controller,'dispatch',return_value={'ok':True}) as dispatch:
            self.assertTrue(controller.request(sandbox.Job(),dict(op='snapshot'))['ok'])
            dispatch.assert_called_once()
    def test_multiple(self):
        files={'a.py':'def f(x):\n    return x + 1\n','b.py':'def g(x):\n    return x - 1\n'}
        updated,changes=engine.candidate(files,set(files),[
            dict(file='a.py',before='return x + 1',after='z = x - 1\nreturn z'),
            dict(file='b.py',before='return x - 1',after='return x + 1')])
        self.assertEqual(engine.reapply(files,dict(diff=''.join(changes.values()),changes=changes)),updated)
        with self.assertRaises(ValueError):engine.protect('def f(x): return x','def f(x): return 1')
    def test_unique(self):
        with patch.object(model,'ask',return_value={'ideas':['Check bounds.', 'check BOUNDS','Fix offsets']}):
            self.assertEqual(model.plan('',3),['Check bounds.','Fix offsets'])
    def test_download(self):
        bundle=json.loads(Path('docs/ui/cloud.js').read_text().partition(' = ')[2].strip().rstrip(';'))
        for run in bundle['runs']:
            self.assertEqual(hashlib.sha256(bundle['diff'].encode()).hexdigest(),run['patch_sha256'])
    def request(self,path,body=None,token=studio.TOKEN):
        inp=json.dumps(body).encode() if body is not None else b''
        host=os.environ['PUBLIC_HOST']
        raw=(f'{"POST" if inp else "GET"} {path} HTTP/1.0\r\nHost: {host}\r\nOrigin: https://{host}\r\nX-Parallax-Token: {token}\r\nContent-Length: {len(inp)}\r\n\r\n').encode()+inp
        out=io.BytesIO()
        conn=SimpleNamespace(makefile=lambda *a:io.BytesIO(raw),sendall=out.write)
        with patch.object(studio.Handler,'log_message'):studio.Handler(conn,('127.0.0.1',0),SimpleNamespace(server_port=8765))
        head,_,data=out.getvalue().partition(b'\r\n\r\n')
        return int(head.split()[1]),data
    def test_routes(self):
        store=service.Store(self.root)
        self.addCleanup(store.db.close)
        with patch.object(studio,'STORE',store):
            self.assertIn(b'data-pool="qr"',self.request('/')[1])
            self.assertEqual(self.request('/api/jobs',{},'wrong')[0],403)
            self.assertEqual(self.request('/api/jobs',{'backend':'fly','sample':'sort'})[0],400)
            self.assertEqual(self.request('/state')[1],b'[]')
            for _ in range(2):
                code,data=self.request('/api/jobs',{'backend':'wasi','sample':'date'})
                self.assertEqual(code,202)
                key=json.loads(data)['id']
                self.assertIn(b'WASI_HOME',self.request('/events/'+key)[1])
                self.assertEqual(json.loads(self.request('/api/jobs/'+key)[1])['status'],'Failed')
            self.assertEqual(len(json.loads(self.request('/state')[1])),2)
    def test_restart(self):
        store=service.Store(self.root)
        store.save('a',dict(id='pending',status='Running',events=[]));store.db.close()
        store=service.Store(self.root)
        self.assertEqual(store.get('a','pending')['status'],'Failed')
        self.assertIsNone(store.get('b','pending'));store.db.close()
    def test_blind_gate(self):
        os.environ.pop("SPRITE_CONNECTOR")
        files={'m.py':'def f(x):\n    return x+1\n','test_m.py':'def test_a(): assert False\n'}
        seen=[]
        def run(snapshot,guards,job):
            seen.append((len(guards),job.verifying))
            return [dict(name='first',ok=True,log=''),dict(name='second',ok=len(seen)>1,log='m.py wrong')]+[dict(name='boundary/1',ok=False,log='mismatch') for _ in guards]
        req=dict(repo='unused',ref='main',bug='arithmetic',count=1,attempts=1,
                 holdout=[dict(file='m.py',function='f',args=[42],expected=41)])
        with patch.object(source,'github',return_value=('a'*40,files)),patch.object(model,'plan',return_value=['offset']),patch.object(model,'edit',return_value=dict(file='m.py',before='return x+1',after='return x-1')):
            result=engine.investigate(req,runner=run)
        self.assertEqual(seen,[(0,False),(0,False),(1,True)])
        self.assertIsNone(result['winner'])
        self.assertEqual(result['verdict'],'Rejected')
    def test_local_job(self):
        if not os.getenv('P1_TEST_RUNTIME'):self.skipTest('Provide P1_TEST_RUNTIME for offline integration')
        os.environ.update(WASI_HOME=os.environ['P1_TEST_RUNTIME'],MODEL_PROVIDER='search')
        store=service.Store(self.root)
        self.addCleanup(store.db.close)
        key=store.start('one',service.validate(dict(backend='wasi',sample='pagination',count=2,attempts=2)))
        until=time.monotonic()+60
        while key in store.jobs and time.monotonic()<until:time.sleep(.1)
        row=store.get('one',key)
        self.assertEqual(row.get('verdict'),'Verified',row['events'])
        self.assertIsNone(store.get('two',key))
