"""Run pinned Python fixtures only. Browser receives no credentials or repository input."""
import json,difflib,random
from js import report

def run(name, spec, seed):
    path=spec['path']
    original=spec['source']
    tests=spec['tests']
    def test(src, cases):
        namespace={}
        exec(compile(src,path,'exec'),namespace)
        return [namespace[name](*args)==expected for args,expected in cases]
    def send(**data):
        report(json.dumps(data))
    baseline=test(original,tests)
    send(base=sum(baseline),total=len(tests))
    context='negative running sum' if name=='max_sublist_sum' else 'unmatched open parentheses'
    trials=[]
    for score,reason,edit in ranked({path:original},[path],context):
        before,after=edit['before'],edit['after']
        if original.count(before)!=1:continue
        src=original.replace(before,after)
        passed=test(src,tests)
        diff=''.join(difflib.unified_diff(original.splitlines(True),src.splitlines(True),'a/'+path,'b/'+path))
        record=dict(method=reason,passed=sum(passed),regressions=sum(a and not b for a,b in zip(baseline,passed)),diff=diff)
        send(trial=record)
        trials.append((src,passed,record))
        if len(trials)==3:break
    rng=random.Random(seed)
    checks=[]
    for _ in range(100):
        if name=='max_sublist_sum':
            x=[rng.randint(-30,30) for _ in range(rng.randrange(15))]
            expected=max(sum(x[i:j]) for i in range(len(x)+1) for j in range(i,len(x)+1))
        else:
            x=''.join(rng.choices('()',k=rng.randrange(18)))
            rest=x
            while '()' in rest:rest=rest.replace('()','')
            expected=not rest
        checks.append(([x],expected))
    for src,passed,record in trials:
        if all(passed) and all(test(src,tests+checks)):
            send(done=True,winner=record,extra=len(checks))
            return
    send(done=True,winner=None)

run(case_name,json.loads(case_json),int(run_seed))
