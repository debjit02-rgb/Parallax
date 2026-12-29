"""Private, single-user dashboard for launching a fresh investigation."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from threading import Lock,Thread
import html, secrets, traceback, urllib.parse
from engine import ROOT,investigate
from run import render

TOKEN=secrets.token_urlsafe()
lock=Lock()
status='Ready'
report=(ROOT/'docs/index.html').read_bytes()
def launch(run,mode):
    global status,report
    try:
        data=investigate(run if mode!='offline' else None,mode!='offline',mode=='fly')
        result=render(data).encode()
        (ROOT/'report.html').write_bytes(result)
        report=result
        status='Completed · '+data['time']
    except Exception as exc:
        traceback.print_exc()
        status='Failed · '+type(exc).__name__+' · See terminal. Previous report retained.'
    finally:
        lock.release()

class Handler(BaseHTTPRequestHandler):
    def reply(self,body,code=200):
        self.send_response(code)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','SAMEORIGIN')
        self.send_header('Referrer-Policy','no-referrer')
        self.end_headers()
        self.wfile.write(body)
    def valid(self):
        return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
    def do_GET(self):
        if not self.valid():return self.send_error(403)
        if self.path=='/report':return self.reply(report)
        if self.path!='/':return self.send_error(404)
        busy=lock.locked()
        page=f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
        {'<meta http-equiv="refresh" content="4">' if busy else ''}
        <title>Parallax Studio</title><style>
        body{{margin:0;background:#10121d;color:#ddd;font:14px system-ui}}
        form{{display:flex;align-items:center;flex-wrap:wrap;gap:12px;padding:14px 4%}}
        button,input,select{{background:#202638;color:#eee;border:1px solid #545871;border-radius:7px;padding:9px}}
        button{{background:#c1afff;color:#18132d;cursor:pointer;font-weight:bold}}
        iframe{{border:0;width:100%;height:calc(100dvh - 80px)}}span{{color:#91e7ce}}</style>
        <form method="post" action="/start"><strong>Studio</strong>
        <input type="hidden" name="token" value="{TOKEN}">
        <label>Run <input name="run" value="52571916669" pattern="[0-9]{{1,18}}" size="13" required></label>
        <select name="mode" aria-label="Execution mode"><option value="offline">Offline presets</option>
        <option value="local">GitHub + Qwen</option><option value="fly">Fly + Qwen · uses cloud credits</option></select>
        <button {'disabled' if busy else ''}>Investigate</button><span>{html.escape(status)}</span></form>
        <iframe title="Last successful report" src="/report"></iframe>"""
        self.reply(page.encode())
    def do_POST(self):
        global status
        if not self.valid() or self.path!='/start' or self.headers.get('Origin')!='http://'+self.headers['Host']:
            return self.send_error(403)
        size=self.headers.get('Content-Length','')
        if not size.isdecimal() or int(size)>1024:return self.send_error(400)
        args=dict(urllib.parse.parse_qsl(self.rfile.read(int(size)).decode()))
        if args.get('token')!=TOKEN:return self.send_error(403)
        run,mode=args.get('run',''),args.get('mode','')
        if not run.isdecimal() or len(run)>18 or mode not in ('offline','local','fly'):return self.send_error(400)
        if not lock.acquire(False):return self.send_error(409)
        status='Investigating · showing last successful report'
        Thread(target=launch,args=(int(run),mode),daemon=True).start()
        self.send_response(303)
        self.send_header('Location','/')
        self.end_headers()
if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',8765),Handler) as server:
        print('Parallax Studio at http://127.0.0.1:8765',flush=True)
        server.serve_forever()
