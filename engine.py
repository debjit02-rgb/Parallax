import concurrent.futures, datetime, json, os, pathlib, subprocess, sys, tempfile, time
import incident, planner

ROOT=pathlib.Path(__file__).resolve().parent
CASES=[('At expiry',60,60,False),('Just issued',0,60,True),('Last valid second',59,60,True),
       ('Already expired',61,60,False),('Future timestamp',-1,60,False),('Zero lifetime',0,0,False),
       ('Fractional age',59.5,60,True),('Short lifetime',1,2,True)]
BASE='0 <= age <= ttl'
def remote(name,code,*args):
    fly=os.getenv('FLYCTL','flyctl')
    command=[fly,'sprites','exec','-o','personal','-s',name,'--http-post','--','python3','-',*args]
    return json.loads(subprocess.check_output(command,input=code.encode(),timeout=110))

def evaluate(key,worker=None):
    expr=BASE if key=='baseline' else planner.CHOICES[key]
    source=incident.SOURCE.replace(BASE,expr)
    code=source+f'\nimport json\nprint(json.dumps([valid(a,t) for _,a,t,_ in {CASES!r}]))'
    start=time.monotonic()
    if worker:
        actual=remote(worker,code)
    else:
        with tempfile.TemporaryDirectory() as d:
            actual=json.loads(subprocess.check_output([sys.executable,'-I','-c',code],cwd=d,timeout=8))
    if not isinstance(actual,list) or len(actual)!=len(CASES) or any(type(v)!=bool for v in actual):
        raise ValueError('Invalid result')
    passed=[v is c[3] for v,c in zip(actual,CASES)]
    return dict(id=key,expr=expr,actual=actual,passed=passed,score=sum(passed),worker=worker or 'Local Python',
                ms=round((time.monotonic()-start)*1000))

def decide(rows):
    if len(rows)!=3 or len({r['id'] for r in rows})!=3: raise ValueError('Incomplete comparison')
    ok=[r['id'] for r in rows if len(r['passed'])==len(CASES) and all(r['passed'])]
    return ok[0] if len(ok)==1 else None

def investigate(run=None,ai=False,fly=False,local_source=False,notify=lambda message: None):
    notify("Checking GitHub incident" if run else "Checking local fixture")
    if fly and not run: raise ValueError('Sprite mode requires an Actions run')
    if run:
        meta=remote('parallax-control',(ROOT/'incident.py').read_text(),str(run)) if fly and not local_source else incident.fetch(run)
    else:
        if (ROOT/'attendance.py').read_text()!=incident.SOURCE: raise ValueError('Unsupported fixture')
        meta={'repo':'Local fixture'}
    control='parallax-control' if fly else None
    notify("Running baseline checks")
    base=evaluate('baseline',control)
    failures=[c[0] for c,b in zip(CASES,base['passed']) if not b]
    if failures!=['At expiry','Zero lifetime']: raise ValueError('Failure did not reproduce')
    notify("Baseline failed at expiry and zero lifetime")
    notify("Requesting Qwen hypotheses" if ai else "Loading preset hypotheses")
    items=planner.propose(failures) if ai else [dict(id=k,reason='Preset experiment') for k in ('early','exclusive','round')]
    notify("Testing three candidates in parallel")
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(evaluate,p['id'],f'parallax-{i}' if fly else None) for i,p in enumerate(items,1)]
        for job in concurrent.futures.as_completed(jobs):
            row=job.result()
            notify(f"{row['id']} · {row['score']}/{len(CASES)} passed")
        rows=[dict(j.result(),reason=p['reason']) for j,p in zip(jobs,items)]
    notify("Comparing evidence")
    review=decide(rows)
    if fly:
        code='import json\nCASES='+repr(CASES)+'\n'+__import__('inspect').getsource(decide)+'\nprint(json.dumps(decide('+repr(rows)+')))'
        if remote(control,code)!=review: raise ValueError('Verdict mismatch')
    return dict(meta=meta,connector=fly and not local_source,ai=ai,fly=fly,base=base,rows=rows,cases=CASES,winner=review,
                time=datetime.datetime.now(datetime.timezone.utc).strftime('%d %b %Y %H:%M UTC'))
