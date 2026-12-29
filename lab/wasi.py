"""Dedicated process. No inherited WASI environment, sockets, or writable preopens."""
import os,sys
from pathlib import Path
import wasmtime as w
home=Path(os.environ['WASI_HOME']).resolve()
config=w.Config()
config.consume_fuel=True
config.cranelift_opt_level='none'
config.cache=True
engine=w.Engine(config)
module=w.Module.from_file(engine,str(home/'python.wasm'))
wasi=w.WasiConfig()
wasi.argv=['/python.wasm','-B','-S','-c',sys.stdin.read()]
wasi.env=[('PYTHONHOME','/'),('PYTHONPATH','/repo'),('PYTHONHASHSEED','42')]
# Wasmtime bindings have shipped both boolean and explicit permissions APIs.
permissions=(w.DirPerms.READ,w.FilePerms.READ) if hasattr(w,'DirPerms') else (False,)
wasi.preopen_dir(str(home/'lib'),'/lib',*permissions)
wasi.preopen_dir(sys.argv[1],'/repo',*permissions)
wasi.inherit_stdout()
wasi.inherit_stderr()
link=w.Linker(engine)
link.define_wasi()
store=w.Store(engine)
store.set_limits(memory_size=192*1024*1024)
store.set_fuel(12_000_000_000)
store.set_wasi(wasi)
instance=link.instantiate(store,module)
instance.exports(store)['_start'](store)
