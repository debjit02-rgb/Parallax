"""Out-of-band validation. No oracle results enter proposal generation."""
import sys,json,zipfile,hashlib,itertools as it
from evaluate import SHA,request,CASES
from lab import source,engine,sandbox
from verify_external import generate

def extra(n):
    if n in ('gcd','max_sublist_sum'):yield from generate(n)
    elif n=='lis':
        for v in it.product(range(3),repeat=5):
            yield [list(v)],max(len(set(s)) for k in range(6) for s in it.combinations(v,k) if list(s)==sorted(s))
    elif n=='powerset':
        for k in range(6):
            v=list(range(k))
            yield [v],[[x for x,b in zip(v,bits) if b] for bits in it.product((0,1),repeat=k)]
    elif n=='is_valid_parenthesization':
        for k in range(8):
            for seq in it.product('()',repeat=k):
                line=''.join(seq);s=line
                while '()' in s:s=s.replace('()','')
                yield [line],not s
    elif n=='date':
        import calendar
        for year in range(1800,2200):yield [year],calendar.isleap(year)
    elif n=='calculation':
        for a,b,c in it.product(range(1,9),range(1,5),(0,25,50,100)):
            yield [a,b,c],a*b*(100-c)/100
    elif n=='pagination':
        for size,num in it.product(range(1,7),range(1,8)):
            v=list(range(12))
            yield [v,num,size],[x for i,x in enumerate(v) if i//size+1==num]
    elif n=='sort':
        for v in it.product((-1,0,1),repeat=4):yield [list(v)],sorted(v)[::-1]
    elif n=='off_by_one':
        for a,b in it.product(range(-4,5),repeat=2):yield [a,b],a-b<0
    else:raise ValueError(n)

def audit(z,r):
    n=r['project']
    if n in CASES:
        c=request(n)['contract']
        assert z.comment.decode()==r['sha']==SHA
        files=source.contract_snapshot({s:z.read('QuixBugs-'+SHA+'/'+s).decode() for s in (c['file'],c['cases'])},c)
    else:
        files,case=engine.sample(n);c=case['boundaries'][0]
        assert hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()==r['sha']
    win=next(a for a in r['agents'] if a['id']==r['winner'])
    trial=win['attempts'][-1]
    updated=engine.reapply(files,trial)
    tests=[dict(file=c['file'],function=c['function'],args=a,expected=e) for a,e in extra(n)]
    passed=0
    for i in range(0,len(tests),100):
        batch=tests[i:i+100]
        rows=sandbox.wasi(updated,batch,sandbox.Job())
        by=[x for x in rows if x['name'].startswith('boundary/')]
        assert [x['name'] for x in by]==['boundary/'+str(j+1) for j in range(len(batch))]
        assert all(x['ok'] for x in rows if x not in by)
        passed+=sum(x['ok'] for x in by)
    return dict(passed=passed,total=len(tests),patch_sha256=hashlib.sha256(trial['diff'].encode()).hexdigest())
if __name__=='__main__':
    with zipfile.ZipFile(sys.argv[1]) as z,open(sys.argv[2]) as f:
        for r in map(json.loads,f):
            record={k:r[k] for k in ('project','verdict','ms','provider','sha')}
            if r.get('winner'):record.update(audit(z,r))
            print(json.dumps(record),flush=True)
