"""Frozen function-level evaluation. Repository source only enters WASI."""
import json,sys,zipfile,os
from unittest.mock import patch
from evaluate import SHA,CASES,request,engine
from lab import source
tasks={
'bitcount':('Count the set bits of a nonnegative integer.',[([0],0),([17],2)]),
'bucketsort':('Sort integers in ascending order including duplicates.',[([[2,0,2],3],[0,2,2]),([[0],1],[0])]),
'get_factors':('Return prime factors in ascending order with multiplicity.',[([49],[7,7]),([17],[17])]),
'levenshtein':('Compute the minimum number of single-character insertions, deletions and replacements.',[(['a','b'],1),(['abc','abc'],0)]),
'next_permutation':('Find the next lexicographic permutation.',[([[1,3,2]],[2,1,3]),([[2,1,3]],[2,3,1])])}
def run(z):
    if z.comment.decode()!=SHA:raise ValueError('revision')
    os.environ['MODEL_PROVIDER']='search'
    with patch.dict(CASES,tasks):
        for n in tasks:
            req=request(n)
            c=req['contract']
            snap=source.contract_snapshot({p:z.read('QuixBugs-'+SHA+'/'+p).decode() for p in (c['file'],c['cases'])},c)
            req['holdout']=req.pop('boundaries')
            try:
                with patch.object(source,'github',return_value=(SHA,snap)):
                    r=engine.investigate(dict(req,count=2,attempts=3,backend='wasi'))
                print(n,r['verdict'],engine.summary(r['base']),[engine.summary(a['clean']) for a in r['agents'] if 'clean' in a],flush=True)
            except Exception as e: print(n,type(e).__name__,source.scrub(str(e))[:140],flush=True)
if __name__=='__main__':
    with zipfile.ZipFile(sys.argv[1]) as z:run(z)
