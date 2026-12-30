import os,sys,time,json,subprocess,tempfile,threading,secrets,selectors,signal,logging,re
from pathlib import Path
from .source import testfile,language,scrub

HERE=Path(__file__).resolve().parent
class Cancelled(Exception):pass
class Job:
    def __init__(self,cancel=None):
        self.cancel=cancel or threading.Event()
        self.deadline=time.monotonic()+min(1800,int(os.getenv('JOB_SECONDS','900')))
        self.lock=threading.Lock()
        self.spawns=0
        self.workers=[]
        self.inference=[]
        self.local=threading.local()
        self.verifying=False
        self.publish=lambda update:None
    def check(self):
        if self.cancel.is_set():raise Cancelled('Cancelled')
        if time.monotonic()>self.deadline:raise TimeoutError('Job timed out')

def process(args,data,timeout,job,env,limit=300000):
    end=time.monotonic()+timeout
    with tempfile.TemporaryFile() as inp,selectors.DefaultSelector() as sel:
        inp.write(data.encode());inp.seek(0)
        p=subprocess.Popen(args,stdin=inp,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,start_new_session=True)
        sel.register(p.stdout,selectors.EVENT_READ)
        out=bytearray()
        try:
            while True:
                if job:job.check()
                if time.monotonic()>end:raise TimeoutError('Worker deadline exceeded')
                if sel.select(.1):
                    chunk=os.read(p.stdout.fileno(),65536)
                    if not chunk:break
                    out.extend(chunk)
                    if len(out)>limit:raise ValueError('Worker output limit reached')
            if p.wait(timeout=2):raise RuntimeError('Worker or CLI failed: '+scrub(out.decode(errors='replace')[-350:]))
            return out.decode(errors='replace')
        finally:
            if p.poll() is None:
                os.killpg(p.pid,signal.SIGKILL)
                p.wait()
            p.stdout.close()

def program(files,guards,root):
    tests=[n for n in sorted(files) if testfile(n) and n.endswith('.py') and not n.endswith('__init__.py')]
    return f'ROOT={root!r}\nTESTS={tests!r}\nBOUNDARIES={guards!r}\n'+(HERE/'harness.py').read_text()

def results(raw):
    if raw.count('PARALLAX_RESULT=')!=1:raise ValueError('No test report')
    rows=json.loads(raw.rsplit('PARALLAX_RESULT=',1)[1])
    if not isinstance(rows,list) or not 0<len(rows)<=300:raise ValueError('Expected 1–300 discovered checks')
    for r in rows:
        if not isinstance(r,dict) or not isinstance(r.get('name'),str) or not isinstance(r.get('log'),str) or set(r)!={'name','ok','log'} or type(r['ok'])!=bool:raise ValueError('Bad test report')
        r['log']=scrub(r['log'])[-1200:]
        r['name']=scrub(r['name'])[:160]
    return rows

def wasi(files,guards,job):
    if language(files)!='python':raise ValueError('Node suites require Fly execution')
    home=os.getenv('WASI_HOME','')
    packaged=os.getenv('WASI_RUNTIME')=='package'
    if not packaged and (not home or not (Path(home)/'python.wasm').is_file() or not (Path(home)/'lib').is_dir()):raise ValueError('Set WASI_HOME to the installed CPython WASI directory')
    with tempfile.TemporaryDirectory() as d:
        for n,s in files.items():
            path=Path(d,n)
            if not path.resolve().is_relative_to(Path(d).resolve()):raise ValueError('Unsafe path')
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(s)
        env={'HOME':str(Path.home()),'WASI_HOME':str(Path(home).resolve()),'PATH':'/usr/bin:/bin'}
        worker='package_wasi.py' if packaged else 'wasi.py'
        return results(process([sys.executable,'-I',str(HERE/worker),d],program(files,guards,'/repo'),240 if packaged else 30,job,env))

def fly(files,guards,job):
    if os.getenv('ENABLE_FLY')!='yes':raise ValueError('Fly spending is disabled')
    with job.lock:
        if job.spawns>=int(os.getenv('MAX_SPRITES','8')) - int(not job.verifying):raise ValueError('Sprite budget exhausted')
        job.spawns+=1
    job.check()
    if os.getenv('SPRITE_ADMIN_ONLY')=='yes':
        from .hosted import credentials
        credentials()
    if os.getenv('FLY_WORKER_POOL')=='qr':
        from . import pool
        return pool.execute(files,guards,job)
    script=remote_script(files,guards)
    name='px-job-'+secrets.token_hex(10)
    cli=os.getenv('FLYCTL','flyctl')
    env={k:v for k,v in os.environ.items() if k in ('PATH','HOME','FLY_CONFIG_DIR','HTTPS_PROXY','HTTP_PROXY','NO_PROXY','SSL_CERT_FILE','SPRITE_TOKEN','FLY_API_TOKEN')}
    org=os.getenv('FLY_ORG','')
    if org and not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9-]{0,99}',org):
        raise ValueError('Invalid Fly organization')
    def call(args,stdin='',cleanup=False):
        if org:args=[args[0],'-o',org,*args[1:]]
        return process([cli,'sprites',*args],stdin,50 if cleanup else 90,None if cleanup else job,env)
    ledger=Path(os.getenv('DATA_DIR','.parallax'))/'leases'
    ledger.mkdir(parents=True,exist_ok=True)
    lease=ledger/name
    with lease.open('x') as record:
        json.dump({'org':org or None,'created_at':time.time()},record)
        record.flush()
        os.fsync(record.fileno())
    try:
        call(['create',name,'--skip-console','--ephemeral-disk','--idle-timeout','30s','--max-cpus','1','--max-ram-gb','1'])
    except BaseException:
        # A failed create can mean an existing name, a rejected request or a lost reply.
        # Only destroy a Sprite after successful acknowledgement of our own create.
        logging.warning('Creation unconfirmed. Inspect lease %s',name)
        raise
    evidence=dict(name=name,created=time.time(),destroyed=False)
    with job.lock:job.workers.append(evidence)
    try:
        policy={'rules':[{'domain':'*','action':'deny'}]}
        endpoint='/v1/sprites/'+name+'/policy/network'
        call(['api',endpoint,'-X','POST','-H','Content-Type: application/json','-d',json.dumps(policy)])
        if json.loads(call(['api',endpoint])).get('rules')!=policy['rules']:
            raise RuntimeError('Sprite network policy was not confirmed')
        job.check()
        evidence['start']=time.time()
        options=['--timeout','45s']
        command=['python3','-I','-']
        if os.getenv('FLY_HTTP_POST')=='yes':
            options=['--http-post']
            command=['timeout','-k','2s','45s',*command]
        return results(call(['exec','-s',name,'--stdin','--no-port-forward',*options,'--',*command],script))
    finally:
        evidence['end']=time.time()
        for attempt in range(2):
            try:
                call(['destroy',name,'--yes','--wait'],cleanup=True)
                evidence['destroyed']=True
                lease.unlink(missing_ok=True)
                break
            except Exception as exc:
                if attempt:
                    logging.error('Sprite cleanup unconfirmed. Inspect lease %s',name)
                    raise RuntimeError('Sprite cleanup unconfirmed. Inspect lease '+name) from exc

def remote_script(files,guards):
    node=language(files)=='node'
    if node and guards:raise ValueError('Boundary calls require Python')
    if node:
        tests=[p for p in files if testfile(p) and p.endswith(('.js','.mjs','.ts','.cjs'))]
        body=(HERE/'node_harness.py').read_text()
        body=f'TESTS={tests!r}\n'+body
    else:body=program(files,guards,'.')
    return f"""import pathlib,os,json,re,sys,subprocess,tempfile
workdir=tempfile.TemporaryDirectory()
os.chdir(workdir.name)
for n,s in {files!r}.items():
 p=pathlib.Path(n)
 if p.is_absolute() or '..' in p.parts:raise ValueError()
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(s)
path_env=os.environ.get('PATH',os.defpath)
os.environ.clear()
os.environ['PATH']=path_env
{body}"""
