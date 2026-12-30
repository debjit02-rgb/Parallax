"""Local end-to-end runs. No hosted model or Fly access."""
import argparse
import json
import os
import time
from pathlib import Path
from lab import engine

SHA = '4257f44b0ff1181dedaedee6a447e133219fcebf'
REPO = 'https://github.com/jkoppel/QuixBugs'
CASES = {
    'max_sublist_sum': ('Maximum contiguous sum is wrong when the running sum becomes negative. Empty sublists allowed.',
                        [([[-8,3,4]],7),([[-4,-2]],0),([[3,-1,2]],4)]),
    'gcd': ('Greatest common divisor recursion fails for positive numbers. Check the Euclidean recurrence.',
            [([24,18],6),([0,12],12),([65,25],5)]),
    'lis': ('Length of the longest strictly increasing subsequence is wrong for a sequence with gaps.',
            [([[1,2,1,3]],3),([[6,6,6]],1),([[3,2,1,5]],2)]),
    'powerset': ('Return all subsets, preserving the order of the examples. Some subsets are missing.',
                 [([[1,2]],[[],[2],[1],[1,2]]),([[0]],[[],[0]])]),
    'is_valid_parenthesization': ('Reject unmatched open parentheses even if depth was never negative.',
                                  [(['(()'],False),([''],True),(['()()'],True)])
}

def request(name):
    if name not in CASES:
        return dict(sample=name)
    bug,checks=CASES[name]
    path='python_programs/'+name+'.py'
    return dict(repo=REPO,ref=SHA,bug=bug,
                contract=dict(file=path,function=name,cases='json_testcases/'+name+'.json'),
                boundaries=[dict(file=path,function=name,args=args,expected=expected) for args,expected in checks])

def run(name,workers):
    os.environ['CONCURRENCY']=str(workers)
    start=time.perf_counter()
    try:
        result=engine.investigate(dict(**request(name),count=2,attempts=3,backend='wasi'),lambda s:print(s,flush=True))
    except Exception as exc:
        result=dict(verdict='Execution failed',error=type(exc).__name__)
    return dict(project=name,workers=workers,wall=round(time.perf_counter()-start,3),**result)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--paired',help='Run one case with 1,2,2,1 workers')
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    if os.getenv('MODEL_PROVIDER','ollama') not in ('gguf','ollama'):
        raise SystemExit('Local inference required')
    trials=([(args.paired,w) for w in [1,2,2,1]] if args.paired else [(name,2) for name in CASES])
    Path(args.output).parent.mkdir(exist_ok=True,parents=True)
    with Path(args.output).open('x') as f:
        for name,w in trials:
            result=run(name,w)
            print('RESULT',name,w,result['verdict'],result['wall'],flush=True)
            print(json.dumps(result),file=f,flush=True)
