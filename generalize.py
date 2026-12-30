"""Five BugsInPy historical function regressions. No upstream code is imported here."""
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
import urllib.request
from unittest.mock import patch

from lab import engine, source, sandbox

DIGESTS={
    "tornado": "72ca1125172bb23e1864782175cee25d383a144ea1073e60923e398b9bcb4a0f",
    "black": "5b70bf29db38f7c7f1dc3bd452cc0e812f59fbd09df70981a12ea215891b7c21",
    "youtube-dl": "6452e59a02035f4a1c04fb3094adf6f882a1b6c5d741432ae1a2f6beb7a1b793",
    "keras": "6ad785db5827f2d47e7823d6a0f5b4fe9c4a8e4fcbe356251a70b6ee216f1ba8",
    "tqdm": "205b5254a0cb1b7c2f86362a2b49cc39e125a50adb023ec02b398fb7a638ca77"
}

# Each tuple identifies an unmodified function and the minimal standard-library context.
# Wrappers normalize JSON inputs/outputs and stay outside the editable source.
CASES = [
    ('tornado',9,'tornadoweb/tornado','c9d2a3fa573987629ad576e991c2f3b65f4daab4','tornado/httputil.py',
     'url_concat','from urllib.parse import urlparse,parse_qsl,urlencode,urlunparse','url_concat(a[0],list(map(tuple,a[1])) if isinstance(a[1],list) else a[1])',
     'Concatenating None arguments should leave the URL unchanged.',
     [(['https://x/p',None],'https://x/p'),(['https://x/p',{'a':'b'}],'https://x/p?a=b')],
     [(['/q?k=1#z',None],'/q?k=1#z'),(['/p', [['n','1'],['n','2']]],'/p?n=1&n=2')]),
    ('black',17,'psf/black','bbc09a4f013f2a584f143f3f5e3f76f6082367d4','black.py',
     'decode_bytes','from __future__ import annotations\nimport io,tokenize','list(decode_bytes(a[0].encode()))',
     'Decoding empty input should yield empty text with the default LF newline.',
     [([''],['','utf-8','\n']),(['a\r\n'],['a\n','utf-8','\r\n'])],
     [(['x\ny'],['x\ny','utf-8','\n']),(['\r\n'],['\n','utf-8','\r\n']),(['é'],['é','utf-8','\n'])]),
    ('youtube-dl',43,'ytdl-org/youtube-dl','cecaaf3f58ad9f544dbb79af1e565d9353fa2b2d','youtube_dl/utils.py',
     'url_basename','import re','url_basename(*a)',
     'URL basename should work for deeply nested paths and omit query strings.',
     [(['https://x/a/b/c.mp4'],'c.mp4'),(['https://x/video'],'video')],
     [(['https://x/a/b/c/d?q=1'],'d'),(['https://x/'],''),(['//x/a/b/c/'],'c')]),
    ('keras',9,'keras-team/keras','0cd3b07eb5de1aaaad84d1ff7f7c2ed7dab4b23c','docs/autogen.py',
     'process_list_block','import re','process_list_block(a[0],0,len(a[0]),0,"MARK")[1]',
     'List blocks lose their last character before a blank line.',
     [(['abc\n\ndef'],'abc'),(['foo'],'foo')],
     [(['item!\n\nmore'],'item!'),(['abc\nx\n\nend'],'abc\nx'),(['xyz'],'xyz')]),
    ('tqdm',1,'tqdm/tqdm','8cc777fe8401a05d07f2c97e65d15e4460feab88','tqdm/contrib/__init__.py',
     'tenumerate','def tqdm_auto(seq,*args,**kwargs):return seq','[list(v) for v in tenumerate(*a)]',
     'Enumeration of a list ignores a nonzero starting index.',
     [([['a'],3],[[3,'a']]),([['x'],0],[[0,'x']])],
     [([[1,2],-1],[[-1,1],[0,2]]),([[],8],[]),([['x','y'],17],[[17,'x'],[18,'y']])])
]


def run(case,cache):
    name,num,repo,sha,path,symbol,imports,adapter,bug,visible,hidden=case
    url=f'https://raw.githubusercontent.com/{repo}/{sha}/{path}'
    file=cache/(name+'.txt')
    if not file.exists():
        with urllib.request.urlopen(url,timeout=35) as response:
            file.write_bytes(response.read(2_000_000))
    if hashlib.sha256(file.read_bytes()).hexdigest()!=DIGESTS[name]:
        raise ValueError('Snapshot digest mismatch')
    text=file.read_text()
    fn=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==symbol)
    body=ast.get_source_segment(text,fn)
    files={'subject.py':imports+'\n'+body+'\n',
           'adapter.py':f'from subject import {symbol}\ndef check(*a):return {adapter}\n',
           'test_case.py':'from adapter import check\n'+''.join(
            f'def test_{i}(): assert check(*{args!r}) == {expected!r}\n'
            for i,(args,expected) in enumerate(visible))}
    def checks(rows):
        return [dict(file='adapter.py',function='check',args=a,expected=e) for a,e in rows]
    # Verify the failing and passing controls before any inference.
    baseline=sandbox.wasi(files,[],sandbox.Job())
    if [r['ok'] for r in baseline]!=[False,True] or '::collection' in str(baseline):
        raise ValueError('Unexpected baseline '+str(baseline)[:300])
    req=dict(repo='https://github.com/'+repo,ref=sha,bug=bug,holdout=checks(hidden),
             count=2,attempts=3,backend='wasi')
    with patch.object(source,'github',return_value=(sha,files)),patch.object(source,'context',return_value=('subject.py:1\n'+files['subject.py'],{'subject.py'})):
        r=engine.investigate(req)
    result=dict(project=name,bug=num,source=url,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                function=symbol,verdict=r['verdict'],baseline=engine.summary(baseline),ms=r['ms'],
                held_back=len(hidden),attempts=[[t.get('method','none')+' / '+(engine.summary(t['tests']) if 'tests' in t else t.get('error','unexecuted')) for t in a['attempts']] for a in r['agents']])
    result['provider']=r['provider']
    if r['winner']:
        agent=r['agents'][r['winner']-1]
        trial=agent['attempts'][-1]
        result.update(winner=trial['method'],clean=engine.summary(agent['clean']),diff_sha256=hashlib.sha256(trial['diff'].encode()).hexdigest())
    return result


if __name__=='__main__':
    if os.getenv('MODEL_PROVIDER') not in ('gguf','search'):raise SystemExit('Local GGUF or search only')
    cache=Path(sys.argv[1]);cache.mkdir(exist_ok=True)
    for case in CASES:
        try:r=run(case,cache)
        except Exception as exc:r=dict(project=case[0],error=source.scrub(exc)[:300])
        print(json.dumps(r),flush=True)
