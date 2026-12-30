"""Recheck actual QuixBugs patches against unseen, generated inputs inside WASI."""
import argparse
import itertools
import json
import math
from pathlib import Path
from evaluate import request,SHA
from lab import engine,sandbox,source


def generate(name):
    if name=='gcd':
        for a,b in itertools.product(range(25),repeat=2):
            if a or b:
                yield [a,b],math.gcd(a,b)
    elif name=='max_sublist_sum':
        for v in itertools.product(range(-2,3),repeat=4):
            yield [list(v)],max(sum(v[a:b]) for a in range(5) for b in range(a,5))
    else:
        raise ValueError('No independent reference for this function')


def verify(result):
    if result['verdict']!='Verified' or result['sha']!=SHA:
        raise ValueError('Need verified, pinned evidence')
    name=result['project']
    req=request(name)
    sha,files=source.github(req['repo'],SHA,req['contract'])
    if sha!=SHA:raise ValueError('Wrong revision')
    agent=next(a for a in result['agents'] if a['id']==result['winner'])
    files=engine.reapply(files,agent['attempts'][-1])
    cases=[dict(file=req['contract']['file'],function=name,args=args,expected=expected)
           for args,expected in generate(name)]
    passed=0
    for i in range(0,len(cases),125):
        group=cases[i:i+125]
        rows=sandbox.wasi(files,group,sandbox.Job())
        ids=[r['name'] for r in rows if r['name'].startswith('boundary/')]
        if ids!=[f'boundary/{n+1}' for n in range(len(group))] or not all(r['ok'] for r in rows):
            raise ValueError('Independent check failed')
        passed+=len(group)
    return passed


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('results',type=Path)
    args=parser.parse_args()
    for line in args.results.read_text().splitlines():
        row=json.loads(line)
        if row.get('winner') and row['project'] in ('gcd','max_sublist_sum'):
            print(row['project'],verify(row),'additional cases passed',flush=True)
