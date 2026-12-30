"""Private, single-user dashboard for launching a fresh investigation."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from threading import Lock,Thread
import os, base64, hmac, logging, time
from lab import service
from pathlib import Path
import json, datetime, mimetypes, secrets, traceback, urllib.parse
from engine import ROOT,investigate
from run import render

TOKEN=secrets.token_urlsafe()
lock=Lock()
status='Ready'
report=render(json.loads((ROOT/'docs/ui/demo.js').read_text().split('=',1)[1].strip().rstrip(';'))).encode()
records=[]
guard=Lock()

def event(message):
    with guard:
        records[0]['events'].append(message)

def launch(run,mode):
    global status,report
    try:
        data=investigate(run if mode!='offline' else None,mode!='offline',mode=='fly',notify=event)
        result=render(data).encode()
        (ROOT/'report.html').write_bytes(result)
        report=result
        with guard:
            records[0].update(status='Completed',data=data)
        status='Completed · '+data['time']
    except Exception as exc:
        traceback.print_exc()
        message='Check the selected run and integration settings.'
        if isinstance(exc, FileNotFoundError):message='Required CLI not found. Check gh or flyctl on your PATH.'
        elif isinstance(exc,ConnectionError) or type(exc).__name__=='URLError':message='Check that Ollama is running and qwen2.5:7b-instruct is available.'
        elif isinstance(exc,ValueError):message='Could not verify the incident or candidate set. Check the workflow and model output.'
        elif type(exc).__name__=='CalledProcessError':message='Check CLI sign-in, run ID, and access to the selected service.'
        event(message)
        with guard:
            records[0].update(status='Failed')
        status='Failed · '+type(exc).__name__+' · See terminal. Previous report retained.'
    finally:
        lock.release()

STORE=None
def store():
    global STORE
    with guard:
        if STORE is None: STORE=service.Store(os.getenv('DATA_DIR','.parallax'))
        return STORE

def private_sprite():
    # Only for a loopback service behind the Fly admin-only Sprite proxy.
    return (os.getenv('SPRITE_ADMIN_ONLY')=='yes' and
            os.getenv('PUBLIC_HOST','').startswith('studio--parallax-control--') and
            os.getenv('PUBLIC_HOST','').endswith('.sprites.app') and
            not os.getenv('PARALLAX_USERS'))

class Handler(BaseHTTPRequestHandler):
    def reply(self,body,code=200,mime="text/html; charset=utf-8"):
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','SAMEORIGIN')
        self.send_header('Referrer-Policy','no-referrer')
        self.end_headers()
        self.wfile.write(body)
    def authorize(self):
        self.owner='local'
        self.hosted=bool(os.environ.get('PUBLIC_HOST'))
        expected=os.environ.get('PUBLIC_HOST',f'127.0.0.1:{self.server.server_port}')
        if self.headers.get('Host')!=expected:
            self.send_error(403);return False
        if self.hosted and private_sprite():
            self.owner='sprite-admin'
            return True
        if self.hosted or os.getenv('PARALLAX_USERS'):
            try:
                scheme,encoded=self.headers.get('Authorization','').split(' ',1)
                user,pw=base64.b64decode(encoded,validate=True).decode().split(':',1)
                known=json.loads(os.environ['PARALLAX_USERS']).get(user)
                if scheme!='Basic' or not known or len(known)<16 or not hmac.compare_digest(known.encode(),pw.encode()):raise ValueError()
                self.owner=user
            except (ValueError,KeyError):
                self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Parallax"');self.end_headers();return False
        return True
    def as_json(self,value,code=200):
        self.reply(json.dumps(value).encode(),code,'application/json')
    def do_GET(self):
        path=urllib.parse.urlsplit(self.path).path
        if path=='/healthz':return self.as_json({'ok':True})
        if not self.authorize():return
        if path.startswith('/events/'):return service.stream(self,store(),path[8:])
        if path.startswith('/api/jobs/'):
            row=store().get(self.owner,path[10:])
            return self.as_json(row,200 if row else 404)
        if path=='/api/jobs':return self.as_json(store().rows(self.owner))
        if path=='/report' and (self.hosted or self.owner!='local'):return self.send_error(404)
        if path=='/report':return self.reply(report)
        if path=='/state':
            saved=store().summaries(self.owner)
            with guard:
                payload=json.dumps(sorted((records if self.owner=='local' and not self.hosted else [])+saved,key=lambda x:x['date'],reverse=True)).encode()
            return self.reply(payload,mime='application/json')
        ui=ROOT/'docs/ui'
        if path in {'/ui/'+f.name for f in ui.iterdir() if f.is_file()}:
            return self.reply((ui/path[4:]).read_bytes(),mime=mimetypes.guess_type(path)[0] or 'application/octet-stream')
        if path not in ('/','/index.html'):return self.send_error(404)
        provider=os.getenv('MODEL_PROVIDER','ollama')
        if provider not in ('hosted','ollama','gguf','search'):return self.send_error(503)
        page=(ROOT/'docs/index.html').read_text().replace('<body>',f'<body data-qr="{int(self.owner=="local" and not self.hosted)}" data-model="{provider}"><input type="hidden" name="token" value="{TOKEN}">')
        if os.getenv('FLY_WORKER_POOL')=='qr' and os.getenv('ENABLE_FLY')=='yes':
            page=page.replace('<body ', '<body data-pool="qr" ',1)
        if private_sprite():
            page=page.replace('<body ', '<body data-sprite="private" ',1)
        self.reply(page.encode())
    def do_POST(self):
        global status
        if not self.authorize():return
        if self.headers.get('Origin')!=('https://' if self.hosted else 'http://')+self.headers['Host']:
            return self.send_error(403)
        size=self.headers.get('Content-Length','')
        if not size.isdecimal() or int(size)>16384:return self.send_error(400)
        if self.path.startswith('/api/'):
            if self.headers.get('X-Parallax-Token')!=TOKEN:return self.send_error(403)
            if self.path.startswith('/api/cancel/'):
                ok=store().cancel(self.owner,self.path[12:])
                return self.as_json({'cancelled':ok},202 if ok else 404)
            if self.path!='/api/jobs':return self.send_error(404)
            try:
                req=service.validate(json.loads(self.rfile.read(int(size))))
                return self.as_json({'id':store().start(self.owner,req)},202)
            except RuntimeError as exc:return self.as_json({'error':str(exc)},429)
            except (TypeError,KeyError,ValueError,AttributeError,OSError,RecursionError,OverflowError):
                return self.as_json({'error':'Check URL, branch, boundary JSON, execution settings and spending permissions.'},400)
        if self.path!='/start' or self.hosted or self.owner!='local':return self.send_error(403)
        args=dict(urllib.parse.parse_qsl(self.rfile.read(int(size)).decode()))
        if args.get('token')!=TOKEN:return self.send_error(403)
        run,mode=args.get('run',''),args.get('mode','')
        if not run.isdecimal() or len(run)>18 or mode not in ('offline','local','fly'):return self.send_error(400)
        if mode=='fly' and (os.getenv('ENABLE_FLY')!='yes' or args.get('confirmed')!='yes'):return self.send_error(403)
        if not lock.acquire(False):return self.send_error(409)
        identifier=secrets.token_hex(4)
        with guard:
            records.insert(0,dict(id=identifier,run=int(run) if mode!='offline' else None,
                repo='Local fixture' if mode=='offline' else 'debjit02-rgb/Parallax',
                mode=mode,status='Running',events=[],date=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')))
            del records[50:]
        status='Investigating · showing last successful report'
        Thread(target=launch,args=(int(run),mode),daemon=True).start()
        if self.headers.get('Accept')=='application/json':
            return self.reply(json.dumps({'id':identifier}).encode(),202,'application/json')
        self.send_response(303)
        self.send_header('Location','/')
        self.end_headers()
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8765)
    port=parser.parse_args().port
    logging.basicConfig(level=logging.INFO)
    if os.getenv('PUBLIC_HOST') and not os.getenv('PARALLAX_USERS') and not private_sprite():raise SystemExit('Configure PARALLAX_USERS')
    store()
    leases=sorted((store_dir.name for store_dir in (Path(os.getenv('DATA_DIR','.parallax'))/'leases').glob('px-job-*') if store_dir.is_file()))
    if leases:logging.warning('Review outstanding Sprite leases before enabling Fly: %s', ', '.join(leases))
    with ThreadingHTTPServer(('0.0.0.0' if os.getenv('PUBLIC_HOST') and not private_sprite() else '127.0.0.1',port),Handler) as server:
        print(f'Parallax Studio at http://127.0.0.1:{port}',flush=True)
        server.serve_forever()
