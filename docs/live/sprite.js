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
start.onclick=async()=>{
  reset();start.disabled=picker.disabled=true;
  statusLine.textContent='Requesting a pinned snapshot via parallax-public…';
  try{
    const r=await fetch('/run/'+picker.value,{method:'POST',headers:{'X-Parallax':'1'}});
    if(!r.ok)throw Error();
    const {key}=await r.json();
    for(let i=0;i<48;i++){
      await new Promise(resolve=>setTimeout(resolve,2000));
      const response=await fetch('/runs/'+key);
      const data=await response.json();
      if(!response.ok||data.error)throw Error();
      statusLine.textContent=data.log.slice(-4).join('  /  ');
      if(!data.done)continue;
      statusLine.textContent='Original · '+data.base+'/'+data.total+' passed · Fly Sprite · '+(data.ms/1000).toFixed(1)+' seconds';
      for(const row of data.trials)trial(row,data.total);
      if(!data.winner){$('result').textContent='No verified patch.';return}
      const card=node('article',''),link=node('a','Download verified patch ↓','download');
      url=URL.createObjectURL(new Blob([data.winner.diff],{type:'text/plain'}));
      link.href=url;link.download=picker.value+'.patch';
      card.append(node('h2','Verified · '+data.total+'/'+data.total+' passed'),
        node('p','The winning patch passed a fresh WASI rerun on the selected function.'),link);
      $('result').append(card);
      return;
    }
    throw Error();
  }catch{
    statusLine.textContent='Busy or unavailable. Try again in a minute, or ';
    const a=node('a','run the browser version');a.href='https://debjit02-rgb.github.io/Parallax/live/';statusLine.append(a);
  }finally{start.disabled=picker.disabled=false;start.textContent='Run again ↻'}
};
