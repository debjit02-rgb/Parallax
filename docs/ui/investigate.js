// Live workspace. Recorded QR results stay in components.js and demo.js.
const projects={off_by_one:'Off-by-one',sort:'Sorting',pagination:'Pagination',date:'Gregorian dates',calculation:'Calculations'};
let stream,playback;
function closeLive(){stream?.close();clearInterval(playback)}
async function sendJob(path,body){
 const res=await fetch(path,{method:'POST',headers:{'X-Parallax-Token':token,'Content-Type':'application/json'},body:JSON.stringify(body)});
 if(!res.ok)throw Error((await res.json().catch(()=>({}))).error||'Request denied or service unavailable. Reload Studio.');
 return res.json()
}
function openProject(old={}){
 dialog.innerHTML=`<div class="between"><h2 id="modalTitle">New investigation</h2><button aria-label="Close" data-close>${icon('close')}</button></div>
 <form id="projectForm"><label>Source<select name="sample"><option value="">GitHub repository</option>${Object.entries(projects).map(([id,n])=>`<option value="${id}">Example · ${n}</option>`).join('')}</select></label>
 <fieldset><label>Authorized GitHub repository<input type="url" placeholder="https://github.com/owner/repository" name="repo" required></label>
 <label>Branch or commit<input name="ref" required value="main"></label>
 <label>Bug description or failing test<textarea name="bug" minlength="3" maxlength="1800" required></textarea></label>
 <label>Test scope<select name="scope"><option value="suite">Discovered repository tests</option><option value="function">One Python function · repository JSONL</option></select></label>
 <fieldset id="singleFunction" hidden disabled>
 <p>Only the selected standalone module and data file are used. Each line must be [arguments, expected]. No other repository tests run.</p>
 <label>Python module path<input name="modulePath" placeholder="src/pricing.py" required></label>
 <label>Function<input name="symbol" placeholder="subtotal" required></label>
 <label>JSONL path<input name="casePath" placeholder="cases/pricing.jsonl" required></label>
 </fieldset>
 <details><summary>Independent boundary checks</summary><p>Optional Python function checks. Without an independent check, a passing fix is only partially verified.</p>
 <textarea aria-label="Boundary JSON" name="boundaries" placeholder='[{"file":"maths.py","function":"double","args":[0],"expected":0}]'></textarea>
 <label>Final checks · JSON<textarea name="holdout" placeholder="Same format. Used only in clean verification."></textarea></label></details></fieldset>
 <label>Execution<select name="backend"><option value="wasi">Python · local WASI sandbox</option><option value="fly">Fly Sprites · metered</option></select></label>
 <div class="between"><label>Max hypotheses<input type="number" name="count" min="1" max="5" value="3" required></label>
 <label>Attempts per agent<input type="number" name="attempts" min="1" max="3" value="3" required></label></div>
 <p id="model"></p><label id="spend"><input type="checkbox" name="confirmed"> I approve metered execution for this run within server limits.</label>
 <p role="alert"></p><button class="white">Start investigation ${icon('arrow')}</button></form>`;
 const form=$('#projectForm'),f=form.elements;
 if(document.body.dataset.sprite==='private'){
   f.backend.options[0].textContent='Private controller · Python WASI';
   if(document.body.dataset.pool==='qr')f.backend.options[1].textContent='Three Fly workers · metered';
   else f.backend.options[1].remove();
   f.count.value='2';f.attempts.value='2';
 }
 if(document.body.dataset.model==='search')f.backend.options[1]?.remove();
 for(const [key,v] of Object.entries(old))if(f[key])f[key].value=['boundaries','holdout'].includes(key)?JSON.stringify(v):v;
 if(old.contract){
   f.scope.value='function';
   f.modulePath.value=old.contract.file;
   f.symbol.value=old.contract.function;
   f.casePath.value=old.contract.cases;
 }
 function update(){
 $('#singleFunction').disabled=$('#singleFunction').hidden=f.scope.value!=='function';
 form.querySelector('fieldset').disabled=form.querySelector('fieldset').hidden=!!f.sample.value;
 const paid=f.backend.value==='fly'||document.body.dataset.model==='hosted';
 $('#model').textContent=(document.body.dataset.model==='hosted'?'Source excerpts and test failures go to the configured hosted model.':document.body.dataset.model==='search'?'Python structural search only. No language model.':document.body.dataset.model==='gguf'?'Inference uses a local GGUF model.':'Inference uses local Ollama.')+(f.backend.value==='fly'? (document.body.dataset.pool==='qr'?' Existing Parallax Sprites, fresh Python WASI sandbox per trial.':' Fresh Sprites, one per trial.'):' Standard library Python only. No dependency installs.');
 $('#spend').hidden=!paid;f.confirmed.required=paid;f.confirmed.checked=false;
 }
 update();form.onchange=e=>{if(e.target!==f.confirmed)update()};
 $('[data-close]').onclick=()=>dialog.close();
 form.onsubmit=async e=>{
 e.preventDefault();const button=form.querySelector('button');button.disabled=true;
 try{
 const req=Object.fromEntries(new FormData(form));req.confirmed=f.confirmed.checked;
 if(req.scope==='function')req.contract={file:req.modulePath,function:req.symbol,cases:req.casePath};
 for(const key of ['modulePath','symbol','casePath','scope'])delete req[key];
 req.boundaries=JSON.parse(req.boundaries||'[]');
 req.holdout=JSON.parse(req.holdout||'[]');
 const row=await sendJob('/api/jobs',req);location.hash='run/'+row.id;dialog.close()
 }catch(error){form.querySelector('[role=alert]').textContent=error.message;button.disabled=false}
 };
 dialog.showModal()
}
function watchJob(row){
 const id=row.id;
 const routeGeneration=generation;
 let selected=0,tab='Overview',attempt=-1;
 const tabs=['Overview','Investigations','Evidence','Logs','Code diff','Results'];
 function draw(item,limit=null){
 const replayMode=limit!==null;
 const events=item.events.slice(0,limit??item.events.length);
 const result=(!replayMode||limit>=item.events.length)?item.result:null;
 const req=item.request,live=!replayMode&&item.status==='Running';
 const partial=replayMode?null:item.live;
 const agents=result?.agents||(partial?.agents?Object.values(partial.agents):null)||events.reduce((list,s)=>{
 const m=s.match(/^Agent (\d+) · (.+)/);if(!m)return list;
 const index=Number(m[1])-1;
 if(!list[index])list[index]={id:index+1,idea:m[2],attempts:[]};
 list[index].verdict=m[2].includes('passed')?m[2]:'Investigating';return list
 },[]).filter(Boolean);
 const agent=agents[selected]||agents[0],trials=agent?.attempts||[],trial=trials.at(attempt);
 const lines=events.map(s=>`<div class="log">${icon('terminal')}${esc(s)}</div>`).join('');
 const choices=agents.map((a,i)=>`<button class="candidate" data-agent="${i}" aria-pressed="${a===agent}">${icon(result?.winner===a.id?'check':'branch')}<span>Agent ${a.id}<small>${esc(a.verdict)}</small></span></button>`).join('');
 const evidence=(rows=[])=>rows.map(r=>`<details class="check"><summary>${point(r.ok)} ${esc(r.name)}</summary><pre>${esc(r.log||'Passed')}</pre></details>`).join('');
 const summary=rows=>rows?.length?`${rows.filter(r=>r.ok).length}/${rows.length} passed`:'No result';
 const graph=choices?`<div class="fan">${icon('graph')}<div>${choices}</div>${icon('list')}</div>`:'';
 const diffView=trial?.diff?`<pre class="review">${trial.diff.split('\n').map(l=>`<code class="${l.startsWith('+')?'green':l.startsWith('-')?'red':''}">${esc(l)}</code>`).join('\n')}</pre>`:'<p>No patch available for this attempt.</p>';
 const cards=agents.map((a,i)=>`<button class="between resultLine" data-agent="${i}">Agent ${a.id} <small>${esc(a.verdict)}</small> ${summary(a.attempts.at(-1)?.tests)}</button>`).join('');
 const timings=(result?.workers??[]).filter(w=>w.sandbox_removed).map(w=>
    `<div class="log">${esc(w.name)} · ${esc(w.phase)} · ${((w.end-w.start)*1000).toFixed(0)} ms · cleaned</div>`).join('');
 const inference=Array.isArray(result?.inference)?result.inference.map(e=>
    `<div class="log">GGUF · ${esc(e.phase)} · ${esc(e.reason||e.status)} · ${Number(e.ms)} ms${e.rss_kib?' · peak '+Math.ceil(e.rss_kib/1024)+' MiB':''}</div>`).join(''):'';
 const winner=agents.find(a=>a.id===result?.winner)?.attempts?.at(-1);
 const views={
 Overview:graph+(result?cards:lines),
 Investigations:graph+(agent?`<p>${esc(agent.idea)}</p>`:'')+events.filter(s=>s.startsWith('Agent '+agent?.id+' ·')).map(s=>`<div class="log">${esc(s)}</div>`).join(''),
 Evidence:`<h3>Baseline · ${summary(result?.base??partial?.base)}</h3>${evidence(result?.base??partial?.base)}<h3>Candidate · ${summary(trial?.tests)}</h3>${evidence(trial?.tests)}<h3>Clean rerun</h3>${evidence(agent?.clean)}`,
 Logs:lines+inference+timings,'Code diff':diffView,
 Results:cards+timings+`<p>${result?.winner?'Strongest passing candidate · Agent '+result.winner+(winner?.method?' · '+esc(winner.method):''):live?'Investigation in progress':'No verified fix found.'}</p>${evidence(agent?.clean)}`
 };
 const commands=live?'<button data-cancel>Cancel</button>':replayMode?'<button data-end>Exit replay</button>':'<button data-replay>Replay</button><button data-again>Retry</button>';
 const finding=agent?`<h3>Agent ${agent.id}</h3><p>${esc(agent.idea)}</p><small>${esc(agent.verdict)}</small>
 ${trials.length?`<select aria-label="Attempt">${trials.map((v,i)=>`<option value="${i}" ${v===trial?'selected':''}>Attempt ${i+1}</option>`).join('')}</select>`:''}
 ${trial?.method?'<p>'+esc(trial.method)+(trial.worker?' · '+esc(trial.worker):'')+'</p>':''}
 <p>${esc(trial?.error||summary(trial?.tests))}</p>
 ${trial?.regressions?.length?`<p class="red">Regressions · ${esc(trial.regressions.join(', '))}</p>`:''}
 ${tab==='Code diff'?'':diffView}
 ${result?.winner===agent.id&&trial===trials.at(-1)&&result.verdict==='Verified'?`<a class="btn" href="data:text/plain;charset=utf-8,${encodeURIComponent(trial.diff)}" download="parallax.patch">Download patch</a>`:''}`:live?'<p>Evidence will appear when checks finish.</p>':'<p>No patch was issued.</p>';
 $('#body').innerHTML=`<div class="workspace dynamic"><div class="shell full"><div class="surface">
 <div class="barline"><small>${replayMode?'Recorded replay':live?'Live investigation':'Saved investigation'} · ${id}</small><div class="actions">${commands}</div></div>
 <div class="layout"><aside class="incident"><div class="chip">${icon('branch')}</div><h2>${esc(item.title)}</h2><p>${esc(item.repo)}</p><small>${esc(req.ref)} · ${esc(result?.sha||partial?.sha||req.backend)}</small>
 ${req.contract?'<p>Selected function only · '+esc(req.contract.function)+' · '+esc(req.contract.cases)+'</p>':''}
 <p role="status">${esc(result?.verdict||(replayMode?'Replaying':item.status))}</p>
 ${result?`<small>${result.ms} ms · ${summary(result.base)} baseline</small>`:''}<div class="choices">${choices}</div></aside>
 <section class="work"><div class="tabs">${tabs.map(k=>`<button data-view="${k}" aria-pressed="${tab===k}">${k}</button>`).join('')}</div>
 <div class="center"><h3>${esc(events.at(-1)||'Preparing investigation')}</h3>${views[tab]}${live?'<div class="skeleton"></div>':''}</div></section>
 <aside class="finding">${finding}</aside></div></div></div></div>`;
 const body=$('#body');
 body.onclick=async e=>{
 const btn=e.target.closest('button');if(!btn)return;
 const data=btn.dataset;
 if('cancel' in data){btn.disabled=true;try{await sendJob('/api/cancel/'+id,{});btn.textContent='Cancelling…'}catch(err){btn.textContent=err.message;btn.disabled=false}return}
 if('again' in data)return openProject(result?.sha&&!req.sample?{...req,ref:result.sha}:req);
 if('replay' in data){
 clearInterval(playback);let n=1;tab='Overview';draw(item,n);
 playback=setInterval(()=>{draw(item,++n);if(n>=item.events.length)clearInterval(playback)},750);return
 }
 if('end' in data){clearInterval(playback);return draw(item)}
 if('agent' in data){selected=Number(data.agent);attempt=-1}
 if(data.view)tab=data.view;
 draw(item,limit)
 };
 body.onchange=e=>{if(e.target.tagName==='SELECT'){attempt=Number(e.target.value);draw(item,limit)}}
 }
 function apply(item){
 if(item.result?.winner)selected=item.result.agents.findIndex(a=>a.id===item.result.winner);
 draw(item);if(item.status!=='Running')stream?.close()
 }
 apply(row);
 if(row.status==='Running'){
 stream=new EventSource('/events/'+id);
 stream.onmessage=e=>{if(generation===routeGeneration)apply(JSON.parse(e.data))};
 stream.onerror=()=>{if($('#connection'))$('#connection').textContent='Reconnecting…'};
 stream.onopen=()=>{if($('#connection'))$('#connection').textContent='Connected'}
 }
}
