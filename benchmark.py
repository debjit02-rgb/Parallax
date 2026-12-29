"""Append one ordered local-only benchmark batch, including errors."""
import json, os, time, uuid
from pathlib import Path
from lab.engine import investigate, SAMPLES

if __name__=='__main__':
    provider=os.getenv('MODEL_PROVIDER','ollama')
    if provider not in ('ollama','gguf'):
        raise SystemExit('Benchmark requires local inference')
    if provider=='gguf' and not Path(os.getenv('GGUF_PATH','')).is_file():
        raise SystemExit('Set GGUF_PATH before benchmarking')
    output=Path('bench-results.jsonl' if provider=='ollama' else 'bench-gguf.jsonl')
    home=Path(os.getenv('WASI_HOME',''))
    if os.getenv('WASI_RUNTIME')=='package':
        import wasi_python
    elif not os.getenv('WASI_HOME') or not (home/'python.wasm').is_file() or not (home/'lib').is_dir():
        raise SystemExit('Missing WASI_HOME runtime. Historical results left intact.')
    batch=uuid.uuid4().hex
    for p in sorted(SAMPLES.iterdir()):
        if not (p/'case.json').is_file():continue
        start=time.monotonic()
        try:
            r=investigate({'sample':p.name,'count':2,'attempts':3},lambda x:print(x,flush=True))
        except Exception as e:
            r=dict(verdict='Execution failed',error=type(e).__name__,ms=round(1000*(time.monotonic()-start)))
        print('RESULT',p.name,r['verdict'],r['ms'],flush=True)
        with output.open('a') as f:
            f.write(json.dumps({'batch':batch,'project':p.name,'provider':provider,**r})+'\n')
