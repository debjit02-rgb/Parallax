const $=id=>document.getElementById(id);
const picker=$('case'),start=$('start'),statusLine=$('status');
let url;
function node(tag,text,cls=''){
  const n=document.createElement(tag);
  n.textContent=text;n.className=cls;return n;
}
function reset(){
  if(url)URL.revokeObjectURL(url);
  $('trials').replaceChildren();$('result').replaceChildren();
  statusLine.textContent='Choose an example to begin.';
  $('bug').textContent=picker.value==='max_sublist_sum'
    ?'A negative running sum hides a better sublist. For [−8, 3, 4], the answer should be 7.'
    :'The function accepts unfinished pairs. “(()” should return False.';
}
picker.onchange=reset;reset();
function trial(t,total){
  const box=node('details',''),title=node('summary','');
  const n=$('trials').children.length+1;
  title.append(node('strong',n+' · '+t.method),node('span',t.passed+'/'+total+' passed · '+t.regressions+' regressions',t.passed===total?'pass':'fail'));
  const code=node('pre','');
  for(const line of t.diff.trimEnd().split('\n')){
    code.append(node('span',line+'\n',line.startsWith('+')?'pass':line.startsWith('-')?'fail':''));
  }
  box.append(title,code);box.open=t.passed===total;$('trials').append(box);
}
start.onclick=()=>{
  reset();start.disabled=picker.disabled=true;
  const name=picker.value,seed=crypto.getRandomValues(new Uint32Array(1))[0];
  const worker=new Worker('runner.js');
  let total,base;
  statusLine.textContent='Loading Python and the pinned source…';
  const timer=setTimeout(fail,90000);
  function stop(){clearTimeout(timer);worker.terminate();start.disabled=picker.disabled=false;start.textContent='Run again ↻'}
  function fail(){stop();statusLine.textContent='Run unavailable. Retry or open the recorded Fly runs above.'}
  worker.onerror=fail;
  worker.onmessage=({data:r})=>{
    if(r.error)return fail();
    if(r.total){total=r.total;base=r.base;statusLine.textContent='Original · '+base+'/'+total+' passed. Comparing edits…'}
    if(r.trial)trial(r.trial,total);
    if(!r.done)return;
    stop();statusLine.textContent='Original · '+base+'/'+total+' passed. Expand any edit to inspect its diff.';
    if(!r.winner){$('result').textContent='No edit passed verification.';return}
    const card=node('article',''),link=node('a','Download verified patch ↓','download');
    url=URL.createObjectURL(new Blob([r.winner.diff],{type:'text/plain'}));
    link.href=url;link.download=name+'.patch';
    card.append(node('h2','Verified · '+total+'/'+total+' tests passed'),
      node('p','A fresh Python namespace passed all original checks and '+r.extra+' generated cases. Seed '+seed+'.'),link);
    $('result').append(card);
  };
  worker.postMessage({name,seed});
};
