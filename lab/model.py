import os,json,urllib.request,re
from .source import scrub

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):raise ValueError('Provider redirect refused')
def schema(fields):
    return {'type':'object','properties':{k:{'type':'string'} for k in fields},'required':fields,'additionalProperties':False}
def ask(prompt,shape,job=None):
    if os.getenv('MODEL_PROVIDER')=='gguf':
        from .inference import generate
        return generate(prompt,shape,job)
    hosted=os.getenv('MODEL_PROVIDER','ollama')=='hosted'
    headers={'Content-Type':'application/json'}
    if hosted:
        if os.getenv('ENABLE_HOSTED')!='yes':raise ValueError('Hosted inference disabled')
        url=os.getenv('MODEL_URL','')
        if not url.startswith('https://') or not os.environ.get('MODEL_KEY'):raise ValueError('Missing hosted model configuration')
        headers['Authorization']='Bearer '+os.environ['MODEL_KEY']
        body=dict(model=os.environ['MODEL_NAME'],messages=[dict(role='user',content=prompt)],response_format={'type':'json_schema','json_schema':{'name':'response','strict':True,'schema':shape}},max_tokens=650)
    else:
        url=os.getenv('OLLAMA_URL','http://127.0.0.1:11434')+'/api/generate'
        if not re.fullmatch(r'http://(localhost|127\.0\.0\.1|ollama):\d+/api/generate',url):raise ValueError('Invalid local Ollama endpoint')
        body=dict(model=os.getenv('OLLAMA_MODEL','qwen2.5:7b-instruct'),prompt=prompt,format=shape,stream=False,options=dict(temperature=0.1,num_predict=500,num_ctx=6144))
    try:
        req=urllib.request.Request(url,json.dumps(body).encode(),headers)
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=100) as r:
            out=json.loads(r.read(200000))
        return json.loads(out['choices'][0]['message']['content'] if hosted else out['response'])
    except Exception as e:raise RuntimeError('Model unavailable or invalid structured response') from e

def plan(ctx,count,job=None):
    shape={'type':'object','properties':{'ideas':{'type':'array','minItems':1,'maxItems':count,'items':{'type':'string'}}},'required':['ideas'],'additionalProperties':False}
    if os.getenv('MODEL_PROVIDER')=='gguf':
        shape['properties']['ideas']['items']['maxLength']=90 if os.getenv('GGUF_COMPACT')=='yes' else 200
        shape['properties']['ideas']['minItems']=min(2,count)
    raw=ask('Trace the first failed example by hand with actual inputs. Identify the earliest incorrect intermediate value. Treat tests as immutable contracts. Only propose implementation changes, never blame the tests. Find up to '+str(count)+' distinct, plausible repair hypotheses based on these failures. Prefer fewer sound explanations. Each idea is one short specific sentence. Return JSON ideas.\n'+ctx,shape,job)
    ideas=raw.get('ideas',[]) if isinstance(raw,dict) else []
    if not isinstance(ideas,list) or not 1<=len(ideas)<=count or not all(type(x)==str and 1<=len(x.strip())<=420 for x in ideas):raise ValueError('Invalid hypotheses')
    unique={}
    for idea in ideas:
        key=tuple(sorted(set(re.findall(r'\w+',idea.casefold()))))
        if key:unique.setdefault(key,scrub(idea.strip()))
    if not unique:raise ValueError('Empty hypotheses')
    return list(unique.values())

def edit(ctx,idea,feedback,job=None,choices=None):
    shape=schema(['file','before','after'])
    if choices:shape['properties']['file']={'type':'string','enum':sorted(choices)}
    if os.getenv('MULTI_EDIT')=='yes' and os.getenv('MODEL_PROVIDER')!='gguf':
        batch={'type':'object','required':['edits'],'additionalProperties':False,
               'properties':{'edits':{'type':'array','minItems':1,'maxItems':4,'items':shape}}}
        raw=ask('Return edits for one atomic repair. Trace imported helpers, base cases, running extrema, units and bounds. Fix the earliest divergent state. Use the fewest unique source lines needed across the selected files. Each before is one original line, each after one replacement (Python can use up to six lines relative to original indentation). Preserve signatures and tests. No imports or constant answers.\n'+ctx+'\nHypothesis: '+idea+'\nFeedback: '+feedback,batch,job)
        if not isinstance(raw,dict) or not isinstance(raw.get('edits'),list) or not 1<=len(raw['edits'])<=4:
            raise ValueError('Invalid edit set')
        return [validate_edit(item) for item in raw['edits']]
    if choices and os.getenv('MODEL_PROVIDER')=='gguf':
        # Constrain file and original statement, never the proposed replacement.
        shape['properties']['file']={'enum':sorted(choices)}
        shape['properties']['after']['maxLength']=200
        snippet=ctx.split('\nSource:\n')[-1]
        if len(choices)==1 and next(iter(choices)).endswith('.py'):
            snippet=compact_source(snippet)
        lines=sorted({s.strip() for s in snippet.splitlines()
                      if 0<len(s.strip())<300 and (not s.strip().endswith(':') or s.lstrip().startswith(('if ', 'elif ')))
                      and not re.match(r'^.+:\d+$',s) and not s.lstrip().startswith(('#','raise ','import ','from '))})
        if lines and len(lines)<=60:shape['properties']['before']={'enum':lines}
        response=ask('Repair one line of code. Set after to the changed line. Do not repeat the original line. Keep all variable names. For invalid inputs, check existing guards first. Preserve indentation and trailing colons.\n'+ctx.split('Failures:')[0]+'\nFirst failing check: '+ctx.split('Failures:')[-1].split('Original tests:')[0][:460]+'\nSource:\n'+snippet+'\nTests:\n'+ctx.split('Original tests:\n')[-1].split('\nSource:')[0][:800]+'\nHypothesis: '+idea+'\nPrior feedback: '+feedback[:300],shape,job)
    else:response=ask('Fix this bug. Return one JSON edit: file is a relative path WITHOUT the line number, before is ONE exact existing source line, after is its replacement (Python allows six lines with relative indentation). Preserve indentation. No test edits, no new imports, no hardcoded answers. Use the simplest general implementation. Trace inputs and intermediate assignments first. Prefer correcting a wrong intermediate assignment over compensating later. Prefer standard library options. On retry, change a different line or approach.\n'+ctx+'\nInvestigate: '+idea+'\nPrevious attempt: '+feedback,shape,job)
    return validate_edit(response)

def validate_edit(response):
    if not isinstance(response,dict) or set(response)!={'file','before','after'} or not all(type(x)==str and 0<len(x)<=500 and len(x.splitlines()) <= (6 if k=='after' else 1) for k,x in response.items()):raise ValueError('Invalid candidate edit')
    return response

def compact_source(text):
    """Exclude standalone documentation from model edits when a complete snippet parses."""
    import ast
    lines=text.splitlines()
    start=int(bool(lines and re.fullmatch(r'.+\.py:\d+',lines[0])))
    try:
        tree=ast.parse('\n'.join(lines[start:]))
    except (SyntaxError,ValueError,RecursionError):
        return text
    for node in ast.walk(tree):
        if isinstance(node,ast.Expr) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str):
            if not lines[start+node.lineno-1][:node.col_offset].strip() and not lines[start+node.end_lineno-1][node.end_col_offset:].strip():
                for i in range(node.lineno-1,node.end_lineno):
                    lines[start+i]=''
    return '\n'.join(line for line in lines if line.strip())
