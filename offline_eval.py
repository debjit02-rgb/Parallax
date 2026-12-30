"""Pinned offline version of evaluate.py. ZIP entries are data only."""
import json,os,sys,zipfile
from pathlib import Path
from unittest.mock import patch
from evaluate import engine,request,CASES,SHA,REPO
from lab import source

def run(archive):
    with zipfile.ZipFile(archive) as z:
        if z.comment.decode()!=SHA:raise ValueError('Wrong QuixBugs revision')
        def read(repo,ref,contract):
            if (repo,ref)!=(REPO,SHA):raise ValueError('Unexpected revision')
            snap={}
            for name in [contract['file'],contract['cases']]:
                info=z.getinfo('QuixBugs-'+SHA+'/'+name)
                if info.file_size>200000:raise ValueError('Oversized file')
                snap[name]=z.read(info).decode()
            return SHA,source.contract_snapshot(snap,contract)
        with patch.object(source,'github',read):
            for name in sorted(p.name for p in engine.SAMPLES.iterdir() if p.is_dir())+list(CASES):
                try:
                    r=engine.investigate(dict(**request(name),count=2,attempts=3,backend='wasi'))
                except Exception as exc:
                    r=dict(verdict='Execution failed',error=str(exc)[:200])
                print(json.dumps(dict(project=name,**r)),flush=True)
if __name__=='__main__':
    if os.getenv('MODEL_PROVIDER') not in ('search','ollama','gguf'):raise SystemExit('Choose search, ollama or gguf')
    run(sys.argv[1])
