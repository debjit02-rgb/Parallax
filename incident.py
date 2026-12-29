"""Read only the reviewed GitHub incident and verify its origin."""
import base64,json,subprocess,sys,urllib.request
REPO='debjit02-rgb/Parallax'
SOURCE='def valid(age, ttl):\n    return 0 <= age <= ttl\n'
def fetch(run,connector=False):
    if not str(run).isdigit(): raise ValueError('Numeric Actions run ID required')
    if connector:
        c=json.loads(subprocess.check_output(['sprite-env','connectors','find','parallax-public'],timeout=15))
        if c.get('match')!='connected': raise RuntimeError('Public GitHub connector unavailable')
        base=c['connector']['gateway_base_url'].rstrip('/')
    def read(path):
        url=f'/repos/{REPO}/'+path
        if connector:
            with urllib.request.urlopen(base+url,timeout=20) as response: return json.load(response)
        return json.loads(subprocess.check_output(['gh','api',url],timeout=35))
    path=f'actions/runs/{run}'
    info=read(path)
    if info['conclusion']!='failure' or info['path']!='.github/workflows/incident.yml':
        raise ValueError('Expected a failed Parallax incident workflow')
    sha=info['head_sha']
    jobs=read(path+'/jobs')['jobs']
    if not any(s['name']=='Reject expired QR passes' and s['conclusion']=='failure' for j in jobs for s in j['steps']):
        raise ValueError('Unrelated workflow failure')
    if base64.b64decode(read('contents/attendance.py?ref='+sha)['content']).decode()!=SOURCE:
        raise ValueError('Unreviewed input')
    return dict(run=int(run),sha=sha,repo=REPO)
if __name__=='__main__': print(json.dumps(fetch(sys.argv[1],True)))
