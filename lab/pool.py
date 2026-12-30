"""Opt-in existing QR Sprite pool. Each trial gets a private, read-only WASI snapshot."""
import base64
import json
import os
import re
import threading
from . import sandbox

slots = threading.BoundedSemaphore(3)
lock = threading.Lock()
available = ['parallax-3','parallax-1','parallax-2']


def script(files, guards):
    # Never interpolate repository text into shell or Python source.
    payload=json.dumps([files,sandbox.program(files,guards,'/repo')]).encode()
    trusted=(sandbox.HERE/'wasi.py').read_text()
    return (sandbox.HERE/'worker_setup.sh').read_text()+f"""
timeout -k 2s 45s env/bin/python3 -I - <<'PYTHON'
import base64,json,pathlib,subprocess,sys,os,time,tempfile
files,program=json.loads(base64.b64decode({base64.b64encode(payload)!r}))
start=time.time()
with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d)
    for name,contents in files.items():
        path=root/name
        if not path.resolve().is_relative_to(root):raise ValueError('Unsafe path')
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(contents)
    env=dict(WASI_HOME=str(pathlib.Path('runtime').resolve()),HOME=os.environ['HOME'],RAYON_NUM_THREADS='1')
    subprocess.run([sys.executable,'-I','-c',{trusted!r},d],input=program,text=True,env=env,check=True,timeout=40)
print('PX_TIMING='+json.dumps([start,time.time(),not root.exists()]))
PYTHON
"""


def execute(files,guards,job):
    if sandbox.language(files)!='python':raise ValueError('Existing pool requires Python WASI')
    org=os.getenv('FLY_ORG','')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,99}',org):raise ValueError('Set FLY_ORG')
    while not slots.acquire(timeout=.5):job.check()
    with lock:name=available.pop(0)
    try:
        job.check()
        args=[os.getenv('FLYCTL','flyctl'),'sprites','exec','-o',org,'-s',name,
              '--http-post','--stdin','--no-port-forward','--','bash','-s']
        env={k:os.environ[k] for k in ('PATH','HOME','FLY_CONFIG_DIR','HTTPS_PROXY','HTTP_PROXY','NO_PROXY','SSL_CERT_FILE','SPRITE_TOKEN','FLY_API_TOKEN') if k in os.environ}
        out=sandbox.process(args,script(files,guards),120,job,env)
        report,sep,timing=out.partition('PX_TIMING=')
        if not sep:raise RuntimeError('Missing pool cleanup evidence')
        start,end,clean=json.loads(timing)
        if clean is not True or end<start:raise RuntimeError('Unconfirmed sandbox cleanup')
        with job.lock:
            job.workers.append(dict(name=name,start=start,end=end,sandbox_removed=True,
                                    phase='verification' if job.verifying else 'trial'))
        return sandbox.results(report)
    finally:
        with lock:available.append(name)
        slots.release()
