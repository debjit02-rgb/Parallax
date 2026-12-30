"""Build the browser test fixtures from a pinned QuixBugs source ZIP."""
import json,sys,zipfile
from pathlib import Path
from evaluate import request,SHA

def build(archive):
    out={}
    with zipfile.ZipFile(archive) as z:
        if z.comment.decode()!=SHA:
            raise ValueError('Wrong revision')
        for name in ('max_sublist_sum','is_valid_parenthesization'):
            req=request(name)
            spec=req['contract']
            def read(k):
                return z.read('QuixBugs-'+SHA+'/'+spec[k]).decode()
            out[name]=dict(path=spec['file'],source=read('file'),
              tests=[json.loads(line) for line in read('cases').splitlines() if line.strip()]
                +[[x['args'],x['expected']] for x in req['boundaries']])
    return dict(sha=SHA,cases=out)
if __name__=='__main__':
    Path('docs/live/cases.json').write_text(json.dumps(build(sys.argv[1]),indent=2)+'\n')
