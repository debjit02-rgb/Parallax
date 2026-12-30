"""Read a pinned snapshot as data. No checkout, import, build or install."""
import ast,io,json,os,re,zipfile,urllib.request,urllib.parse,hashlib
from pathlib import PurePosixPath

LIMIT=12_000_000
SECRET=re.compile(r'(?i)(?:gh[pousr]_\w{20,}|github_pat_\w+|AKIA[A-Z0-9]{16}|sk-[\w-]{20,}|-----BEGIN [\w ]*PRIVATE KEY-----|(?:password|secret|token|api[_-]?key|authorization)\s*[:=]\s*\S+|Bearer\s+\S+)')
def scrub(text):
    text=SECRET.sub('[redacted]',str(text))
    for k in ('MODEL_KEY','GITHUB_TOKEN','SPRITE_TOKEN','FLY_API_TOKEN','PARALLAX_USERS'):
        v=os.getenv(k)
        if v:text=text.replace(v,'[redacted]')
    return text

def validate(repo,ref):
    m=re.fullmatch(r'https://github\.com/([A-Za-z0-9_-]{1,100}/[A-Za-z0-9_][A-Za-z0-9_.-]{0,99})/?',repo)
    if not m or '..' in repo or not re.fullmatch(r'[a-zA-Z0-9_][\w./-]{0,150}',ref) or '..' in ref:
        raise ValueError('Use an HTTPS GitHub repository and valid branch or commit.')
    return m[1].removesuffix('.git')

class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not newurl.startswith('https://codeload.github.com/'):raise ValueError('Unexpected GitHub redirect')
        return urllib.request.Request(newurl)

def authorize(repo,ref):
    slug=validate(repo,ref)
    allowed={s.strip().lower() for s in os.getenv('GITHUB_ALLOWLIST','').split(',') if s.strip()}
    if os.getenv('PUBLIC_HOST') and slug.lower() not in allowed:
        raise ValueError('Repository is outside the server allowlist')
    return slug,allowed

def github(repo,ref,contract=None,*,gateway=None):
    if contract is not None:validate_contract(contract)
    slug,allowed=authorize(repo,ref)
    def read(path):
        req=urllib.request.Request((gateway or 'https://api.github.com')+'/repos/'+slug+path,headers={'User-Agent':'Parallax-Studio'})
        if not gateway and slug.lower() in allowed and os.getenv('GITHUB_TOKEN'):
            req.add_unredirected_header('Authorization','Bearer '+os.environ['GITHUB_TOKEN'])
        with urllib.request.build_opener(Redirect).open(req,timeout=35) as r:b=r.read(LIMIT+1)
        if len(b)>LIMIT:raise ValueError('Archive exceeds 12 MB')
        return b
    sha=json.loads(read('/commits/'+urllib.parse.quote(ref,safe='')))['sha']
    if not re.fullmatch('[0-9a-f]{40}',sha):raise ValueError('Invalid commit')
    files={}
    with zipfile.ZipFile(io.BytesIO(read('/zipball/'+sha))) as z:
        if len(z.infolist())>5000:raise ValueError('Too many entries')
        total=0
        for entry in z.infolist():
            name=entry.filename.partition('/')[2]
            path=PurePosixPath(name)
            if not re.fullmatch(r'[a-zA-Z0-9_][\w./-]{0,199}',name) or any(x.startswith('.') or x in ('node_modules','vendor','venv','dist','build','__pycache__') for x in path.parts):continue
            if contract is not None:
                if name not in (contract['file'],contract['cases']):continue
            elif path.suffix not in ('.py','.ts','.js','.mjs','.cjs') and path.name not in ('package.json','requirements.txt','pyproject.toml'):continue
            if name in files or entry.external_attr>>28==10 or name!=str(path) or entry.file_size>150000:raise ValueError('Unsafe or oversized source file')
            if re.search(r'(^|/)(secrets?|credentials?|settings_local)\.',name,re.I):continue
            total+=entry.file_size
            if total>1_500_000 or len(files)>=350:raise ValueError('Supported source limit is 350 files / 1.5 MB')
            text=z.read(entry).decode()
            if scrub(text)!=text:raise ValueError('Potential embedded secret. Remove it before investigating.')
            files[name]=text
    return sha,contract_snapshot(files,contract) if contract is not None else files

def testfile(name):
    return bool(re.search(r'(^|/)(__tests__|tests?|spec)(/|\.)|(^|/)test_|[._](test|spec)\.',name,re.I))
def language(files):
    for lang,ext in [('python',('.py',)),('node',('.js','.ts','.cjs','.mjs'))]:
        if any(testfile(n) and n.endswith(ext) for n in files):return lang
    raise ValueError('No supported test files found')
def dependencies(files):
    """Static, local imports only. No import resolution through the host."""
    modules={n.removesuffix('.py').removesuffix('/__init__').replace('/','.'):n
             for n in files if n.endswith('.py')}
    graph={}
    for path,text in files.items():
        if not path.endswith('.py'):continue
        try:tree=ast.parse(text)
        except (SyntaxError,ValueError,RecursionError):continue
        package=path.split('/')[:-1]
        targets=set()
        for node in ast.walk(tree):
            if isinstance(node,ast.Import):
                targets.update(a.name for a in node.names)
            elif isinstance(node,ast.ImportFrom):
                prefix=package[:len(package)+1-node.level] if node.level else []
                module='.'.join(prefix+[node.module or '']).strip('.')
                targets.add(module)
                targets.update((module+'.'+a.name).strip('.') for a in node.names)
        graph[path]={modules[key] for t in targets for key in (t,'src.'+t) if key in modules}
    return graph

def context(files,bug,trace):
    graph=dependencies(files)
    direct={dep for n in graph if n in trace or n[:-3].replace('/','.')+'::' in trace for dep in graph[n]}
    indirect=set()
    frontier=direct
    for _ in range(4):
        frontier={dep for n in frontier for dep in graph.get(n,())}-direct-indirect
        indirect.update(frontier)

    tokens=set(re.findall(r'\b\w{4,}\b',bug.lower()))
    blocks=[]
    for n,s in files.items():
        if testfile(n) or not n.endswith(('.py','.ts','.js','.mjs','.cjs')):continue
        pieces=[]
        if n.endswith('.py'):
            try:
                module=ast.parse(s)
                lines=s.splitlines(True)
                for x in ast.walk(module):
                    if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)):
                        pieces.append((x.lineno,''.join(lines[x.lineno-1:x.end_lineno])))
                        if len(pieces)>=80:break
            except (SyntaxError,ValueError):pass
        for start,part in pieces or [(1,s)]:
            score=4*(n in direct)+2*(n in indirect)+8*(n in trace)+len(tokens & set(re.findall(r'\w+', (n+' '+part).lower())))+5*bool(re.search(r'\b'+re.escape(part.split('(')[0].split()[-1] if part.split('(')[0].split() else 'unknown')+r'\b',trace))
            blocks.append((score,n,start,part[:2500]))
    if not blocks:raise ValueError('No editable source found')
    ordered=sorted(blocks,reverse=True)
    # Give dependencies a slot before returning more functions from the same module.
    chosen=[]; seen=set()
    for block in ordered:
        if block[1] not in seen and block[1] in direct|indirect|{x[1] for x in ordered[:2]}:
            chosen.append(block);seen.add(block[1])
        if len(chosen)==3:break
    chosen=(chosen+[x for x in ordered if x not in chosen])[:5]
    return '\n'.join(f'{n}:{i}\n{x}' for _,n,i,x in chosen)[:7500],{n for _,n,_,_ in chosen}

def validate_contract(spec):
    """A selected dependency-free module and a checked-in JSON-lines contract."""
    if (not isinstance(spec,dict) or set(spec)!={'file','function','cases'}
            or not all(isinstance(v,str) and len(v)<=200 for v in spec.values())
            or not re.fullmatch(r'(?:[A-Za-z_]\w*/)*[A-Za-z_]\w*\.py',spec['file'])
            or testfile(spec['file'])
            or not re.fullmatch(r'[A-Za-z]\w*',spec['function'])
            or not re.fullmatch(r'(?:[\w-]+/)*[\w-]+\.jsonl?',spec['cases'])):
        raise ValueError('Choose a Python module, function and repository JSONL case file')

def contract_snapshot(files,spec):
    validate_contract(spec)
    name,func,casefile=spec['file'],spec['function'],spec['cases']
    if name not in files or casefile not in files:
        raise ValueError('Selected source or case file missing from revision')
    module=name[:-3].replace('/','.')
    # All arguments come from JSON, encoded as literals, never interpolated as expressions.
    lines=[f'from {module} import {func} as subject']
    for line in files[casefile].splitlines():
        if not line.strip():continue
        case=json.loads(line)
        json.dumps(case,allow_nan=False)
        if not isinstance(case,list) or len(case)!=2 or not isinstance(case[0],list) or len(lines)>200:
            raise ValueError('Expected up to 200 [arguments, expected] rows')
        args,expected=case
        lines.append(f'def test_row_{len(lines)}():\n    assert subject(*{args!r}) == {expected!r}')
    if len(lines)<2:raise ValueError('No JSONL checks')
    return {name:files[name],'test_parallax_contract.py':'\n'.join(lines)+'\n'}
