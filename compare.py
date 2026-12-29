"""Paired wall-clock benchmarks. Never includes inference or cloud traffic."""
import concurrent.futures
import hashlib
import json
import statistics
import time
import argparse
from pathlib import Path
from lab.engine import sample, apply_diff, SAMPLES
from lab.sandbox import wasi, Job

def inventory(rows):
    return [(r['name'],r['ok']) for r in rows]

def workload(path):
    records=[json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    names=sorted(p.name for p in SAMPLES.iterdir() if (p/'case.json').is_file())
    batch=records[-len(names):]
    if [row['project'] for row in batch]!=names:
        raise ValueError('Last batch is incomplete or out of order')
    if len({row.get('batch') for row in batch})!=1 or any('agents' not in row for row in batch):
        raise ValueError('Mixed or failed benchmark batch')
    tasks=[]
    for row in batch:
        files,case=sample(row['project'])
        if hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()!=row['sha']:
            raise ValueError('Sample changed since recording')
        for agent in row['agents']:
            for trial in agent['attempts']:
                if 'tests' not in trial:continue
                name=trial['file']
                snapshot={**files,name:apply_diff(files[name],trial['diff'])}
                tasks.append((snapshot,case['boundaries'],inventory(trial['tests'])))
    if not tasks:raise ValueError('No executed trials in batch')
    return tasks

def trial(task):
    snapshot,guards,expected=task
    if inventory(wasi(snapshot,guards,Job()))!=expected:
        raise ValueError('Recorded evidence mismatch')

def qr_trial(key):
    from engine import evaluate
    row=evaluate(key)
    if row['score']!={'early':5,'exclusive':8,'round':7}[key]:
        raise ValueError('QR check mismatch')

def compare(tasks,run,workers):
    timings={1:[],workers:[]}
    for n in [1,workers,workers,1]:
        start=time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=n) as pool:
            list(pool.map(run,tasks))
        elapsed=time.perf_counter()-start
        timings[n].append(elapsed)
        print(f'{n} workers · {len(tasks)} trials · {elapsed:.6f} seconds',flush=True)
    ratio=statistics.median(timings[1])/statistics.median(timings[workers])
    print(f'Sequential / parallel median wall time: {ratio:.3f}x')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--qr',action='store_true',help='Only benchmark the trusted offline QR demo')
    parser.add_argument('--results',default='bench-results.jsonl',help='Path to saved local trials')
    args=parser.parse_args()
    if args.qr:compare(['early','exclusive','round']*5,qr_trial,3)
    else:compare(workload(args.results),trial,3)
