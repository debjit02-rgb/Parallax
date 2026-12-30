"""Single-instance persistent queue with owner-scoped records and cancellation."""
import os,sqlite3,json,threading,secrets,time,datetime,logging,re
from pathlib import Path
from . import engine,source,sandbox

def validate(data):
    if not isinstance(data,dict):raise ValueError('Request object required')
    if any(not isinstance(data.get(k,''),str) for k in ('sample','repo','ref','bug','backend')):
        raise ValueError('Invalid source fields')
    for key in ('count','attempts'):
        value=data.get(key,3)
        if type(value) not in (int,str) or not str(value).isascii() or not str(value).isdigit():
            raise ValueError('Invalid agent or attempt count')
    req={k:data[k] for k in ('sample','repo','ref','bug','backend','count','attempts','boundaries','holdout','contract') if k in data}
    if req.get('backend') not in ('wasi','fly'):raise ValueError('Choose an executor')
    if req['backend']=='fly' and (os.getenv('ENABLE_FLY')!='yes' or data.get('confirmed') is not True):
        raise ValueError('Fly is disabled or lacks explicit budget approval')
    if req['backend']=='fly' and os.getenv('MODEL_PROVIDER')=='search':
        raise ValueError('Offline search is local only')
    if req['backend']=='fly' and os.getenv('SPRITE_ADMIN_ONLY')=='yes':
        from .hosted import credentials
        credentials()
    if os.getenv('MODEL_PROVIDER')=='hosted' and (os.getenv('ENABLE_HOSTED')!='yes' or data.get('confirmed') is not True):
        raise ValueError('Hosted model use is disabled or not confirmed')
    if not 1<=int(req.get('count',3))<=5 or not 1<=int(req.get('attempts',3))<=3:raise ValueError('Invalid agent or attempt count')
    req.update(count=int(req.get('count',3)),attempts=int(req.get('attempts',3)))
    if 'contract' in req:
        if req.get('sample'):raise ValueError('Samples have their own checks')
        source.validate_contract(req['contract'])
    if req.get('sample'):
        _,case=engine.sample(req['sample'])
        req.update(repo='Example / '+req['sample'],bug=case['bug'],ref='local')
    else:
        source.authorize(req['repo'],req['ref'])
        if not 3<=len(req['bug'].strip())<=1800:raise ValueError('Provide a bug description or failing test')
    if not isinstance(req.get('boundaries',[]),list) or len(req.get('boundaries',[]))>15:raise ValueError('Up to 15 boundary cases')
    if not isinstance(req.get('holdout',[]),list) or len(req.get('holdout',[]))>100:
        raise ValueError('Up to 100 final checks')
    for c in req.get('boundaries',[])+req.get('holdout',[]):
        if (not isinstance(c,dict) or set(c)!={'file','function','args','expected'}
            or not isinstance(c['file'],str) or not c['file'].endswith('.py')
            or not isinstance(c['function'],str) or not re.fullmatch('[A-Za-z][A-Za-z0-9_]*',c['function'])
            or not isinstance(c['args'],list)):
            raise ValueError('Invalid boundary specification')
    json.dumps(req,allow_nan=False)
    if source.scrub(json.dumps(req))!=json.dumps(req):raise ValueError('Potential secret in request')
    return req

class Store:
    def __init__(self,root):
        root=Path(root);root.mkdir(exist_ok=True,parents=True)
        self.db=sqlite3.connect(root/'history.sqlite',check_same_thread=False)
        self.db.execute('pragma journal_mode=WAL')
        self.db.execute('create table if not exists runs (id text primary key, owner text, body text)')
        self.lock=threading.RLock()
        self.jobs={}
        self.rates={}
        for owner,body in self.db.execute('select owner,body from runs').fetchall():
            row=json.loads(body)
            if row['status']=='Running':
                row.update(status='Failed',verdict='Execution failed')
                row['events'].append('Interrupted by server restart. Review and retry.')
                self.save(owner,row)
    def save(self,owner,row):
        with self.lock,self.db:
            self.db.execute('insert into runs values (?,?,?) on conflict(id) do update set body=excluded.body where owner=excluded.owner',(row['id'],owner,json.dumps(row)))
    def rows(self,owner):
        with self.lock:
            return [json.loads(r[0]) for r in self.db.execute('select body from runs where owner=? order by rowid desc limit 100',(owner,))]
    def summaries(self,owner):
        keys=('id','date','repo','mode','status','title','verdict','ms')
        with self.lock:
            cursor=self.db.execute('select body from runs where owner=? order by rowid desc limit 100',(owner,))
            return [{k:r[k] for k in keys if k in r} for r in map(lambda x:json.loads(x[0]),cursor)]

    def get(self,owner,key):
        with self.lock:
            row=self.db.execute('select body from runs where owner=? and id=?',(owner,key)).fetchone()
            return json.loads(row[0]) if row else None
    def cancel(self,owner,key):
        with self.lock:
            row=self.get(owner,key)
            if not row or row['status']!='Running' or key not in self.jobs:return False
            self.jobs[key].cancel.set()
            return True
    def start(self,owner,req):
        with self.lock:
            cap=int(os.getenv('MAX_TOTAL_JOBS','0'))
            if cap and self.db.execute('select count(*) from runs').fetchone()[0]>=cap:
                raise RuntimeError('Studio job budget exhausted')
            now=time.monotonic()
            recent=[t for t in self.rates.get(owner,[]) if now-t<60]
            if len(recent)>=6 or len(self.jobs)>=int(os.getenv('MAX_JOBS','2')):raise RuntimeError('Rate or active job limit reached')
            self.rates[owner]=recent+[now]
            key=secrets.token_hex(8)
            row=dict(id=key,repo=req['repo'],title=req['bug'],mode=req['backend'],request=req,status='Running',events=[],date=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S'))
            job=sandbox.Job()
            self.save(owner,row)
            self.jobs[key]=job
            threading.Thread(target=self.work,args=(owner,row,job),daemon=True).start()
            return key
    def work(self,owner,row,job):
        start=time.monotonic()
        def event(s):
            with self.lock:
                row['events'].append(source.scrub(s)[:600])
                self.save(owner,row)
        def publish(update):
            with self.lock:
                live=row.setdefault('live',{})
                if 'agent' in update:
                    agent=json.loads(json.dumps(update['agent']))
                    live.setdefault('agents',{})[str(agent['id'])]=agent
                else:live.update(update)
                self.save(owner,row)
        job.publish=publish
        logging.info('start %s',row['id'])
        try:
            result=engine.investigate(row['request'],event,job)
            job.check()
            row.pop('live',None)
            row.update(status='Failed' if result['verdict']=='Execution failed' else 'Completed',result=result,verdict=result['verdict'])
        except sandbox.Cancelled:
            row.update(status='Cancelled',verdict='Inconclusive')
            event('Cancelled by owner')
        except Exception as e:
            row.update(status='Failed',verdict='Execution failed')
            event('Execution failed · '+(str(e)[:220] if isinstance(e,(ValueError,TimeoutError,RuntimeError)) else type(e).__name__+' · check repository, configuration or service access'))
        finally:
            with self.lock:
                row['ms']=round((time.monotonic()-start)*1000)
                if job.cancel.is_set() and row['status']!='Cancelled':
                    row.pop('result',None)
                    row.update(status='Cancelled',verdict='Inconclusive')
                    row['events'].append('Cancelled by owner')
                self.save(owner,row)
                self.jobs.pop(row['id'],None)
                logging.info('finished %s %s',row['id'],row['status'])

def stream(handler,store,key):
    row=store.get(handler.owner,key)
    if not row:return handler.send_error(404)
    handler.send_response(200)
    handler.send_header('Content-Type','text/event-stream')
    handler.send_header('Cache-Control','no-store')
    handler.send_header('X-Accel-Buffering','no')
    handler.end_headers()
    previous=None
    try:
        for i in range(3600):
            if previous!=row:
                handler.wfile.write(('data: '+json.dumps(row)+'\n\n').encode())
                previous=row
            elif i%20==0:handler.wfile.write(b': keepalive\n\n')
            handler.wfile.flush()
            if row['status']!='Running':break
            time.sleep(.5)
            row=store.get(handler.owner,key)
    except (BrokenPipeError,ConnectionResetError):pass
