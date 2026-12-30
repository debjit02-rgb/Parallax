self.onmessage=async ({data:{name,seed}})=>{
  try{
    const root="https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
    importScripts(root+"pyodide.js");
    const read=async file=>{
      const r=await fetch(file);
      if(!r.ok)throw Error(file);
      return r.text();
    };
    const [py,fixtures,search,runner]=await Promise.all([
      loadPyodide({indexURL:root}),read("cases.json"),read("mutations.py"),read("run.py")
    ]);
    self.report=s=>postMessage(JSON.parse(s));
    py.globals.set("case_name",name);
    py.globals.set("case_json",JSON.stringify(JSON.parse(fixtures).cases[name]));
    py.globals.set("run_seed",seed);
    py.runPython(search+"\n"+runner);
  }catch(e){console.error(e);postMessage({error:true})}
};
