"""Trusted controller operations. No imports from the investigated snapshot."""
import json
import os
import re
import subprocess
from pathlib import Path


def decide(baseline, trials):
    """Rank only complete matching inventories, preserving original agent order on ties."""
    names = [row['name'] for row in baseline]
    if not names or len(names) != len(set(names)):
        raise ValueError('Invalid baseline')
    eligible = []
    for trial in trials:
        rows = trial['tests']
        if [row['name'] for row in rows] == names and all(row['ok'] is True for row in rows):
            eligible.append((trial['size'], trial['id']))
    return [i for _, i in sorted(eligible)]


def dispatch(task, source):
    if task['op'] == 'rank':
        return decide(task['base'], task['trials'])
    if task['op'] != 'snapshot':
        raise ValueError('Unknown controller operation')
    info = json.loads(subprocess.check_output(
        ['sprite-env', 'connectors', 'find', 'parallax-public'], timeout=15))
    if info.get('match') != 'connected':
        raise RuntimeError('GitHub connector unavailable')
    gateway = info['connector']['gateway_base_url'].rstrip('/')
    if not re.fullmatch(r'https?://[^\s?#]+', gateway):
        raise ValueError('Invalid connector gateway')
    sha, files = source.github(task['repo'], task['ref'], task['contract'], gateway=gateway)
    return dict(sha=sha, files=files, language=source.language(files))


def request(job, task):
    from . import sandbox
    if os.getenv('ENABLE_FLY') != 'yes':
        raise ValueError('Fly spending is disabled')
    if os.getenv('SPRITE_ADMIN_ONLY')=='yes':
        from . import source,hosted
        hosted.credentials()
        job.check()
        result=dispatch(task,source)
        job.check()
        return result
    name = os.getenv('FLY_CONTROLLER', 'parallax-control')
    org = os.getenv('FLY_ORG', '')
    if not re.fullmatch(r'parallax-control(?:-[a-z0-9-]+)?', name) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9-]{0,99}', org):
        raise ValueError('Set FLY_ORG and a dedicated parallax-control Sprite')
    # Only trusted application code enters the interpreter. Input is encoded JSON.
    root = Path(__file__).parent
    code = (root/'source.py').read_text() + '\n' + Path(__file__).read_text()
    code += f'\nimport sys\nprint(json.dumps(dispatch(json.loads({json.dumps(task)!r}), sys.modules[__name__])))\n'
    args = [os.getenv('FLYCTL','flyctl'), 'sprites','exec','-o',org,'-s',name,
            '--stdin','--no-port-forward','--timeout','100s','--','python3','-I','-']
    if os.getenv('FLY_HTTP_POST')=='yes':
        args[args.index('--timeout'):args.index('--')]=['--http-post']
    env = {k:os.environ[k] for k in ('PATH','HOME','FLY_CONFIG_DIR','HTTPS_PROXY','HTTP_PROXY','NO_PROXY','SSL_CERT_FILE','SPRITE_TOKEN','FLY_API_TOKEN') if k in os.environ}
    return json.loads(sandbox.process(args,code,110,job,env,limit=10000000))


def snapshot(req, job):
    from . import source
    source.authorize(req['repo'],req['ref'])
    data = request(job, dict(op='snapshot',repo=req['repo'],ref=req['ref'],contract=req.get('contract')))
    sha, files = data['sha'], data['files']
    if not re.fullmatch('[0-9a-f]{40}',sha) or not isinstance(files,dict) or len(files)>350:
        raise ValueError('Invalid controller snapshot')
    for path, content in files.items():
        if (not re.fullmatch(r'[a-zA-Z0-9_][\w./-]{0,199}',path) or '..' in path.split('/')
                or not isinstance(content,str) or source.scrub(content)!=content):
            raise ValueError('Invalid controller file')
    if source.language(files)!=data['language']:
        raise ValueError('Controller language mismatch')
    return sha, files


def review(job, base, agents):
    def inventory(rows):
        return [dict(name=row['name'],ok=row['ok']) for row in rows]
    trials = []
    for agent in agents:
        if agent['verdict'] == 'Partially verified':
            last=agent['attempts'][-1]
            trials.append(dict(id=agent['id'],size=len(last['diff']),tests=inventory(last['tests'])))
    expected = decide(base,trials)
    if request(job,dict(op='rank',base=inventory(base),trials=trials)) != expected:
        raise RuntimeError('Controller and Studio disagree on candidate ranking')
