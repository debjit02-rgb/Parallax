// Offline contract for recorded evidence, using an in-memory view adapter.
const fs=require('node:fs'), vm=require('node:vm'),assert=require('node:assert/strict');
const buttons=[0,1].map(()=>({setAttribute(k,v){this[k]=v}})),target={};
const ctx=vm.createContext({document:{querySelector:()=>({querySelector:()=>target,querySelectorAll:()=>buttons})}});
for(const name of ['components','cloud','replays'])vm.runInContext(fs.readFileSync('docs/ui/'+name+'.js','utf8'),ctx);
for (const i of [0,1,0]){
  buttons[i].onclick();assert.equal(buttons[i]['aria-pressed'],'true');
  assert.equal((target.innerHTML.match(/class="worker"/g)||[]).length,i?0:6);
  assert.match(target.innerHTML,/Previously passing checks lost/);
  const diff=decodeURIComponent(target.innerHTML.match(/charset=utf-8,([^"]+)/)[1]);
  assert.equal(require('node:crypto').createHash('sha256').update(diff).digest('hex'),JSON.parse(fs.readFileSync('cloud-validation.json'))[i?'hosted':'distributed'].patch_sha256);
}
console.log('Both recordings, all worker rows, regressions and patch bytes passed');
