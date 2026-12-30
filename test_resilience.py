"""Real process and local network failures, plus deterministic protocol tests."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from lab import hosted, inference, model, pool, sandbox, service


class Recovery(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.grant=self.root/'grant'
        self.grant.write_text(json.dumps(dict(expires=int(time.time())+720,token='fixture')))
        self.grant.chmod(0o600)
        env=patch.dict(os.environ,dict(DATA_DIR=temp.name,POOL_TOKEN_FILE=str(self.grant),
            FLY_ORG='test',SPRITE_ADMIN_ONLY='yes',ENABLE_FLY='yes',FLY_WORKER_POOL='qr',
            PUBLIC_HOST='studio--parallax-control--default--test.sprites.app',MAX_TOTAL_JOBS='12',
            MAX_SPRITES='8',SPRITE_CONNECTOR='parallax-public',GITHUB_ALLOWLIST='fixture/app',
            PATH=os.environ['PATH'],HOME=temp.name),clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_restart_after_forced_controller_exit(self):
        code="""
import sys,time
from lab import service,engine
def wait(req,event,job):
    event('active')
    print('ready',flush=True)
    time.sleep(30)
engine.investigate=wait
s=service.Store(sys.argv[1])
s.start('owner',service.validate(dict(sample='sort',backend='wasi')))
time.sleep(30)
"""
        with subprocess.Popen([sys.executable,'-c',code,str(self.root)],stdout=subprocess.PIPE) as child:
            try:self.assertEqual(child.stdout.readline(),b'ready\n')
            finally:child.kill()
        s=service.Store(self.root)
        self.addCleanup(s.db.close)
        row,=s.rows('owner')
        self.assertEqual(row['status'],'Failed')
        self.assertEqual(row['events'][0],'active')
        self.assertFalse(s.rows('other'))

    def test_process_cancellation_and_timeout(self):
        for cancel in (True,False):
            job=sandbox.Job()
            target=self.root/str(cancel)
            code="import os,time,pathlib;pathlib.Path(%r).write_text(str(os.getpid()));time.sleep(15)"%str(target)
            if cancel:
                timer=threading.Timer(.6,job.cancel.set)
                timer.start()
                self.addCleanup(timer.cancel)
            with self.assertRaises(sandbox.Cancelled if cancel else TimeoutError):
                sandbox.process([sys.executable,'-c',code],'',1.5,job,{})
            with self.assertRaises(ProcessLookupError):os.kill(int(target.read_text()),0)

    def test_network_interruption(self):
        with socket.socket() as listener:
            listener.bind(('127.0.0.1',0))
            listener.listen()
            listener.settimeout(5)
            def drop():
                with listener.accept()[0] as conn:conn.recv(8192)
            thread=threading.Thread(target=drop)
            thread.start()
            os.environ['OLLAMA_URL']='http://127.0.0.1:%s'%listener.getsockname()[1]
            with self.assertRaises(RuntimeError):model.plan('fixture',1)
            thread.join(6)
            self.assertFalse(thread.is_alive())

    def test_reject_bad_response_and_release_slot(self):
        os.environ['GGUF_PATH']=__file__
        os.environ['MODEL_PROVIDER']='gguf'
        with patch.object(sandbox,'process',side_effect=['RESPONSE=[]','RESPONSE={"data":{"ideas":["one"]}}']):
            with self.assertRaises(inference.InferenceFailure):model.plan('fixture',1)
            self.assertEqual(model.plan('fixture',1),['one'])

    def test_expiry_and_scope(self):
        self.assertEqual(hosted.credentials(),'fixture')
        with patch.dict(os.environ,FLY_ACCESS_TOKEN='fixture'):
            with self.assertRaises(ValueError):hosted.credentials()
        self.grant.write_text(json.dumps(dict(token='fixture',expires=int(time.time())+5)))
        with self.assertRaises(ValueError):hosted.credentials()

    def test_stale_receipt_quarantine(self):
        folder=self.root/'pool-leases'
        folder.mkdir()
        path=folder/pool.available[0]
        path.write_text('a'*32)
        with patch.object(sandbox,'process',side_effect=[TimeoutError(),'b'*32,'notice\n'+'a'*32]):
            for expected in [True,True,False]:
                pool.reconcile(sandbox.Job())
                self.assertEqual(path.exists(),expected)

    def test_verifier_fails_closed(self):
        folder=self.root/'pool-leases'
        folder.mkdir()
        job=sandbox.Job()
        job.verifying=True
        job.exclude_worker=pool.available[0]
        for n in pool.available[1:]:(folder/n).touch()
        with self.assertRaisesRegex(RuntimeError,'No free worker'):
            sandbox.fly({'test_a.py':'x'},[],job)

    def test_production_rejects_undated_grant(self):
        self.grant.write_text('fixture')
        with patch.dict(os.environ,PRIVATE_POOL='yes'):
            with self.assertRaises(ValueError):hosted.credentials()

    def test_no_new_constant_answer(self):
        from lab import engine
        with self.assertRaises(ValueError):
            engine.protect('def f(x):return x','def f(x):return None')

    def test_multiline_endpoint(self):
        from lab import mutations,engine
        files={'items.py':'def window(items, stop):\n    return items[1:\n                 stop + 1]\n'}
        edits=mutations.ranked(files,set(files),'')
        candidate=next(e for _,r,e in edits if r=='slice endpoint offset')
        changed,_=engine.patch(files,set(files),candidate)
        self.assertIn('stop]',changed['items.py'])

    def test_duplicate_model_edits(self):
        from lab import engine
        edit=dict(file='logic.py',before='return value <= limit',after='return value > limit')
        def runner(files,checks,job):
            return [dict(name=n,log='',ok=False) for n in ['test_one','boundary/1','boundary/2']]
        with patch.object(model,'plan',return_value=['one','two']),patch.object(model,'edit',return_value=edit):
            result=engine.investigate(dict(sample='off_by_one',attempts=1),runner=runner)
        attempts=[a['attempts'][0] for a in result['agents']]
        self.assertEqual(sum('Duplicate patch' in t.get('error','') for t in attempts),1)
        self.assertEqual(sum('tests' in t for t in attempts),1)
