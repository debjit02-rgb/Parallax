"""Opt-in existing QR Sprite pool. Each trial gets a private, read-only WASI snapshot."""
import base64, math, tempfile, secrets
from pathlib import Path
import json
import os
import re
import threading
from . import sandbox

slots = threading.BoundedSemaphore(3)
lock = threading.Lock()
available = ['parallax-3','parallax-1','parallax-2']


def script(files, guards, nonce=None):
    # Never interpolate repository text into shell or Python source.
    payload=json.dumps([files,sandbox.program(files,guards,'/repo')]).encode()
    trusted=(sandbox.HERE/'wasi.py').read_text()
    return (sandbox.HERE/'worker_setup.sh').read_text()+f"""
timeout -k 2s 45s env/bin/python3 -I - <<'PYTHON'
import base64,json,pathlib,subprocess,sys,os,time,tempfile
files,program=json.loads(base64.b64decode({base64.b64encode(payload)!r}))
start=time.time()
root=None
try:
    with tempfile.TemporaryDirectory() as d:
        root=pathlib.Path(d).resolve()
        for name,contents in files.items():
            path=root/name
            if not path.resolve().is_relative_to(root):raise ValueError('Unsafe path')
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(contents)
        env=dict(WASI_HOME=str(pathlib.Path('runtime').resolve()),HOME=os.environ['HOME'],RAYON_NUM_THREADS='1')
        subprocess.run([sys.executable,'-I','-c',{trusted!r},d],input=program,text=True,env=env,check=True,timeout=40)
finally:
    nonce={nonce!r}
    if nonce and root and not root.exists():
        receipt=pathlib.Path('.clean-'+nonce)
        receipt.write_text(nonce)
        receipt.replace('.last-clean')
print('PX_TIMING='+json.dumps([start,time.time(),not root.exists()]))
PYTHON
"""


def reconcile(job):
    """A disconnected controller may only release a lease on a matching receipt."""
    from .hosted import credentials
    folder=Path(os.environ['DATA_DIR'])/'pool-leases'
    with lock:
        pending=[folder/n for n in available if (folder/n).is_file()]
    for path in pending:
        job.check()
        try:
            nonce=path.read_text()
            if not re.fullmatch('[0-9a-f]{32}',nonce):continue
            args=[os.getenv('FLYCTL','flyctl'),'sprites','exec','-o',os.environ['FLY_ORG'],
                  '-s',path.name,'--http-post','--no-port-forward','--','bash','-c',
                  'cat "$HOME/.parallax-hackmas/.last-clean"']
            with tempfile.TemporaryDirectory() as home:
                env=dict(PATH=os.environ['PATH'],HOME=home,FLY_CONFIG_DIR=home,SPRITE_TOKEN=credentials())
                receipt=sandbox.process(args,'',25,job,env)
            with lock:
                if path.name in available and re.findall(r'(?m)^[0-9a-f]{32}$',receipt)==[nonce] and path.read_text()==nonce:
                    path.unlink()
        except (OSError,RuntimeError,TimeoutError,ValueError):
            job.check()


def execute(files,guards,job):
    if sandbox.language(files)!='python':raise ValueError('Existing pool requires Python WASI')
    org=os.getenv('FLY_ORG','')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,99}',org):raise ValueError('Set FLY_ORG')
    if os.getenv("SPRITE_ADMIN_ONLY")=="yes" and job.spawns==1:reconcile(job)
    while not slots.acquire(timeout=.5):job.check()
    with lock:
        exclude=getattr(job,'exclude_worker',None) if job.verifying else None
        choices=[i for i,n in enumerate(available) if n!=exclude and (os.getenv('SPRITE_ADMIN_ONLY')!='yes'
                 or not (Path(os.getenv('DATA_DIR','.parallax'))/'pool-leases'/n).exists())]
        if not choices:
            slots.release()
            raise RuntimeError('No free worker with confirmed cleanup')
        name=available.pop(choices[0])
        job.local.worker=name
    try:
        job.check()
        args=[os.getenv('FLYCTL','flyctl'),'sprites','exec','-o',org,'-s',name,
              '--http-post','--stdin','--no-port-forward','--','bash','-s']
        env={k:os.environ[k] for k in ('PATH','HOME','FLY_CONFIG_DIR','HTTPS_PROXY','HTTP_PROXY','NO_PROXY','SSL_CERT_FILE','SPRITE_TOKEN','FLY_API_TOKEN') if k in os.environ}
        hosted_run=os.getenv('SPRITE_ADMIN_ONLY')=='yes'
        lease=None
        if hosted_run:
            from .hosted import credentials
            # Ambiguous cancellation or remote failure leaves the slot unavailable
            # until an operator confirms cleanup, including after controller restart.
            grant=credentials()
            folder=Path(os.environ['DATA_DIR'])/'pool-leases'
            folder.mkdir(mode=0o700,parents=True,exist_ok=True)
            lease=folder/name
            nonce=secrets.token_hex(16)
            try:
                with os.fdopen(os.open(lease,os.O_CREAT|os.O_WRONLY|os.O_EXCL,0o600),'w') as handle:
                    handle.write(nonce)
                    handle.flush()
                    os.fsync(handle.fileno())
            except FileExistsError:raise RuntimeError('Worker awaiting cleanup review') from None
            with tempfile.TemporaryDirectory() as home:
                env=dict(PATH=os.environ['PATH'],HOME=home,FLY_CONFIG_DIR=home,SPRITE_TOKEN=grant)
                try:out=sandbox.process(args,script(files,guards,nonce),120,job,env)
                except sandbox.Cancelled:raise
                except (OSError,RuntimeError,ValueError,TimeoutError):
                    raise RuntimeError('Worker dispatch failed. Check lease before reuse') from None
        else:
            out=sandbox.process(args,script(files,guards),120,job,env)
        report,sep,timing=out.partition('PX_TIMING=')
        if not sep:raise RuntimeError('Missing pool cleanup evidence')
        start,end,clean=json.loads(timing)
        if clean is not True or not all(type(x) in (int,float) and math.isfinite(x) for x in (start,end)) or not 0<=end-start<=50:raise RuntimeError('Unconfirmed sandbox cleanup')
        if lease:lease.unlink()
        with job.lock:
            job.workers.append(dict(name=name,start=start,end=end,sandbox_removed=True,
                                    phase='verification' if job.verifying else 'trial'))
        return sandbox.results(report)
    finally:
        with lock:available.append(name)
        slots.release()
