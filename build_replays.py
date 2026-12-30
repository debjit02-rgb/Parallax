"""Publish only reviewed aggregate fields and the digest-matched winning patch."""
from pathlib import Path
import hashlib,json
cloud=json.loads(Path('cloud-validation.json').read_text())
r=next(d for d in json.loads(Path('evidence/development.json').read_text()) if d['project']=='max_sublist_sum')
agent=next(a for a in r['agents'] if a['id']==r['winner'])
diff=agent['attempts'][-1]['diff']
runs=[]
for key in ['distributed','hosted']:
    d=cloud[key]
    if d['sha']!=r['sha'] or d['patch_sha256']!=hashlib.sha256(diff.encode()).hexdigest() or d['verdict']!='Verified' or d['clean']!='9/9':
        raise ValueError('Evidence mismatch')
    runs.append({k:d[k] for k in ['sha','inference','ms','agents','base','winner','clean','patch_sha256']})
    runs[-1]['workers']=d.get('workers',[])
Path('docs/ui/cloud.js').write_text('const cloudReplay = '+json.dumps(dict(diff=diff,runs=runs,extra=cloud['additional_checks']['max_sublist_sum']),indent=2)+';\n')
