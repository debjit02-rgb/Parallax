// Static summaries only. No jobs, authentication or token-bearing fetches.
(()=>{
  const box=document.querySelector('#cloud');
  if(!box)return;
  const target=box.querySelector('#trialPanel');
  const buttons=[...box.querySelectorAll('button[data-cloud]')];
  function show(index){
    const r=cloudReplay.runs[index];
    buttons.forEach((button,i)=>button.setAttribute('aria-pressed',String(i===index)));
    const start=Math.min(...r.workers.map(w=>w.start));
    const span=Math.max(...r.workers.map(w=>w.end))-start;
    const table=r.agents.map((rows,i)=>rows.map((a,j)=>
      `<details class="trial"><summary><span>Agent ${i+1} · ${j+1}</span><span>${esc(a.method.replace('Python expression search · ','Search · '))}</span><strong class="${a.result===r.clean?'green':'muted'}">${esc(a.result)}</strong></summary>
      <p>${a.regressions.length?'Previously passing checks lost: '+a.regressions.map(esc).join(', '):a.result==='not executed'?'No test evidence for this attempt.':'No previously passing check failed.'}</p></details>`).join('')).join('');
    target.innerHTML=`<div><small>${esc(r.inference)} · ${(r.ms/1000).toFixed(3)} s</small>
      <h3>Baseline ${esc(r.base)} → clean rerun ${esc(r.clean)}</h3>
      <p>Expand a trial to see regressions.</p>${table}
      ${r.workers.length?`<h4>Worker intervals · guest clocks</h4>${r.workers.map(w=>`<div class="worker"><span>${esc(w.name)}</span><span class="track"><i style="margin-left:${100*(w.start-start)/span}%;width:${100*(w.end-w.start)/span}%"></i></span><span>${(w.end-w.start).toFixed(2)} s</span></div>`).join('')}
      <p>${r.workers.filter(w=>w.sandbox_removed).length} temporary directories removed. Final interval is the clean run.</p>`:'<p>Serial WASI on the private controller. No parallel workers used in this run.</p>'}</div>
      <div><small>Agent ${r.winner} · Verified on the displayed checks</small><h3>Restart a negative running sum at zero</h3>
      <p>For [−8, 3, 4], keeping the negative prefix hides the best slice [3, 4]. Both runs found the same change through expression search after model attempts.</p>
      <pre class="review">${cloudReplay.diff.split('\n').map(l=>`<code class="${l.startsWith('+')?'green':l.startsWith('-')?'red':''}">${esc(l)}</code>`).join('')}</pre>
      <p>Six repository checks, three boundaries and ${cloudReplay.extra} additional local oracle checks. One function only.</p>
      <a class="btn white" href="data:text/plain;charset=utf-8,${encodeURIComponent(cloudReplay.diff)}" download="max_sublist_sum.patch">Download verified diff ↓</a>
      <a class="btn" href="https://github.com/jkoppel/QuixBugs/blob/${r.sha}/python_programs/max_sublist_sum.py">View source ↗</a>
      <details><summary>Diff SHA-256</summary><small>${esc(r.patch_sha256)}</small></details></div>`;
  }
  buttons.forEach((btn,i)=>btn.onclick=()=>show(i));
  show(0);
})();
