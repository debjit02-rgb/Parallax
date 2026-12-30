"""Local-only controls. Read public archives as text, execute solely through WASI."""
import ast,json,os,sys,zipfile
from pathlib import Path
from unittest.mock import patch
from lab import source,engine
from evaluate import SHA

def function(folder,slug,rev,path,fn):
    with zipfile.ZipFile(folder/(slug+'.zip')) as z:
        if z.comment.decode()!=rev:raise ValueError('Unexpected revision')
        key=slug+'/'+path
        if z.getinfo(key).file_size>500000:raise ValueError('Large module')
        text=z.read(key).decode()
        node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==fn)
        return ast.get_source_segment(text,node)+'\n'

def run(label,files,fn,extra,desc):
    # Local transport substitute, never call GitHub or a provider.
    final=[]
    if fn=='find_in_sorted':
        final=[dict(file='unit.py',function=fn,args=[arr,x],expected=arr.index(x) if x in arr else -1)
               for size in range(1,8) for arr in [list(range(0,2*size,2))] for x in range(-1,size*2+1)]
    with patch.object(source,'github',return_value=(label,files)):
        r=engine.investigate(dict(repo='offline',ref='offline',bug=desc,backend='wasi',holdout=final,count=2,attempts=3,
             boundaries=[dict(file='unit.py',function=fn,args=a,expected=b) for a,b in extra]))
    audit=None
    if fn=='find_in_sorted' and r['winner']:
        agent=next(x for x in r['agents'] if x['id']==r['winner'])
        snapshot=engine.reapply(files,agent['attempts'][-1])
        guards=[dict(file='unit.py',function=fn,args=[arr,x],expected=arr.index(x) if x in arr else -1)
                for size in (0,2,4,6,8,10) for arr in [list(range(-9,-9+size*3,3))] for x in range(-11,22,2)]
        evidence=engine.sandbox.wasi(snapshot,guards,engine.sandbox.Job())
        audit=engine.summary([t for t in evidence if t['name'].startswith('boundary/')])
    decision=r['verdict']
    if audit and any(not t['ok'] for t in evidence):decision='Rejected by oracle'
    print(json.dumps(dict(decision=decision,oracle=audit,case=label,baseline=engine.summary(r['base']),verdict=r['verdict'],clean=[engine.summary(a['clean']) for a in r['agents'] if 'clean' in a],ms=r['ms'])),flush=True)

if __name__=='__main__':
    folder=Path(sys.argv[1])
    os.environ.update(MODEL_PROVIDER='search',SPRITE_CONNECTOR='')
    clamp=function(folder,'boltons-master','d31d821d56c8f7756af9c30a864077f2e5855321','boltons/mathutils.py','clamp')
    checks='from unit import clamp\ndef test_inside(): assert clamp(2,0,4)==2\ndef test_top(): assert clamp(9,0,4)==4\n'
    for tag,s in [('original',clamp),('seeded',clamp.replace('min(max(', 'max(max('))]:
        run('boltons-'+tag,{'unit.py':s,'test_u.py':checks},'clamp',[([-7,0,4],0)],'Clamp inside both bounds')
    ps=function(folder,'more-itertools-master','a49d0c5db3087f8788b0c0c9cf11769e1240850d','more_itertools/recipes.py','powerset')
    for tag,s in [('original',ps),('seeded',ps.replace('len(s) + 1','len(s) - 1'))]:
        run('more-itertools-'+tag,{'helpers.py':'from itertools import chain, combinations\n'+s,
             'unit.py':'from helpers import powerset\ndef count(a): return len(list(powerset(a)))\n',
             'test_u.py':'from unit import count\ndef test_three(): assert count([1,2,3])==8\ndef test_nonnegative(): assert count([])>=0\n'},
             'count',[([[]],1),([[0,0]],4)],'Missing subsets in imported helper')
    fn='find_in_sorted'
    s=function(folder,'QuixBugs-'+SHA,SHA,'python_programs/'+fn+'.py',fn)
    run('QuixBugs-recursive-search',{'unit.py':s,'test_u.py':'from unit import find_in_sorted as f\ndef test_empty(): assert f([],1)==-1\ndef test_absent(): assert f([1],2)==-1\n'},fn,[([[1,2],2],1)],'Binary search recursion stalls')
    run('contradictory',{'unit.py':'def f(x): return x+1\n','test_u.py':'from unit import f\ndef test_a(): assert f(1)==1\ndef test_b(): assert f(1)==2\n'},'f',[([1],2)],'Inconsistent outputs')
