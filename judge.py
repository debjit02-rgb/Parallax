"""Restricted, single-process demo on a separate named HTTP service."""
import json
from contextlib import closing
import os
import secrets
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from evaluate import SHA, request
from lab import engine

CASES = ('max_sublist_sum', 'is_valid_parenthesization')
ORIGIN = 'https://debjit02-rgb.github.io'
HOST = 'https://judge--parallax-control--default--debjit-modak.sprites.app'
ASSETS = {'/':'live/index.html','/live.css':'live/live.css','/live.js':'live/live.js',
          '/sprite.js':'live/sprite.js','/ui/mark.svg':'ui/mark.svg',
          '/ui/geist.woff2':'ui/geist.woff2','/ui/geist-mono.woff2':'ui/geist-mono.woff2',
          '/QuixBugs-LICENSE.txt':'live/QuixBugs-LICENSE.txt'}
DB = Path.home() / '.parallax-judge.sqlite'
lock = threading.Lock()
runs = {}


def reserve(db, now):
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute('CREATE TABLE IF NOT EXISTS runs (started INTEGER)')
        count, last = conn.execute('SELECT count(*), max(started) FROM runs').fetchone()
        if count >= 30 or (last is not None and now-last < 45):
            return False
        conn.execute('INSERT INTO runs VALUES (?)', (now,))
    return True


def investigate(name, notify):
    if name not in CASES:
        raise ValueError('Unknown example')
    req = request(name)
    req.update(count=2, attempts=2, backend='wasi')
    result = engine.investigate(req, notify)
    if result['sha'] != SHA:
        raise ValueError('Revision changed')
    trials = []
    winner = None
    for agent in result['agents']:
        for attempt in agent['attempts']:
            if 'regressions' not in attempt:
                continue
            row = dict(method=f"Agent {agent['id']} · "+attempt['method'].split(' · ')[-1],
                       diff=attempt['diff'], passed=sum(t['ok'] for t in attempt['tests']),
                       regressions=len(attempt['regressions']))
            trials.append(row)
            if (result['verdict']=='Verified' and agent['id']==result['winner']
                    and attempt is agent['attempts'][-1]):
                winner = row
    return dict(base=sum(t['ok'] for t in result['base']), total=len(result['base']),
                trials=trials, winner=winner, done=True, ms=result['ms'])


def work(key, name):
    log = []
    def update(text):
        log.append(text)
        runs[key] = dict(log=log.copy())
    try:
        runs[key] = dict(investigate(name, update), log=log)
    except Exception as exc:
        print('Investigation stopped:', type(exc).__name__, flush=True)
        runs[key] = dict(error=True)
    finally:
        lock.release()


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(6)

    def reply(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Access-Control-Allow-Origin', ORIGIN)
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'X-Parallax')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.reply(200, {})

    def do_GET(self):
        if self.path in ASSETS:
            import mimetypes
            file = Path(__file__).parent / 'docs' / ASSETS[self.path]
            body = file.read_bytes()
            if self.path == '/':
                body = body.replace(b'../', b'https://debjit02-rgb.github.io/Parallax/').replace(
                    b'live.js',b'sprite.js').replace(b'Compare three edits',b'Compare competing edits').replace(
                    b'100 new inputs',b'a fresh sandbox').replace(
                    b'Runs in your browser using Python and WebAssembly. The first run downloads the runtime.',
                    b'Live on Fly.io / GitHub connector / Two parallel WASI agents. One run at a time.')
            self.send_response(200)
            self.send_header('Content-Type',(mimetypes.guess_type(file.name)[0] or 'application/octet-stream')+'; charset=utf-8')
            self.send_header('Content-Length',str(len(body)))
            self.send_header('X-Content-Type-Options','nosniff')
            self.end_headers()
            return self.wfile.write(body)
        if self.path == '/health':
            return self.reply(200, dict(ready=True))
        key = self.path.removeprefix('/runs/')
        if self.path.startswith('/runs/') and key in runs:
            return self.reply(200, runs[key])
        self.reply(404, {})

    def do_POST(self):
        if self.headers.get('Origin') not in (HOST, ORIGIN) or self.headers.get('X-Parallax') != '1':
            return self.reply(403, {})
        if (self.path not in ['/run/'+case for case in CASES]
                or self.headers.get('Content-Length','0') != '0' or 'Transfer-Encoding' in self.headers):
            return self.reply(400, {})
        if not lock.acquire(False):
            return self.reply(429, {})
        try:
            if not reserve(DB, int(time.time())):
                lock.release()
                return self.reply(429, {})
            key = secrets.token_hex(16)
            runs[key] = dict(log=[])
            threading.Thread(target=work,args=(key,self.path.split('/')[-1]),daemon=True).start()
        except Exception:
            if lock.locked():
                lock.release()
            return self.reply(503, {})
        self.reply(202, dict(key=key))


if __name__=='__main__':
    os.environ.update(SPRITE_CONNECTOR='parallax-public', GITHUB_ALLOWLIST='jkoppel/QuixBugs',
                      JOB_SECONDS='85', MODEL_PROVIDER='search', CONCURRENCY='2', ENABLE_FLY='no',
                      WASI_HOME=str(Path.home()/'.parallax-hackmas/runtime'))
    ThreadingHTTPServer(('0.0.0.0', 8766), Handler).serve_forever()
