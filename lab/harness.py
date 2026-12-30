"""This script is sent as text to a disposable sandbox. Never import repository files on the host."""
import sys, unittest, traceback, json, importlib.util, inspect
sys.path.insert(0,ROOT)
sys.path.insert(0,ROOT+'/src')
checks=[]
def record(name,ok,log=''):
    checks.append({'name':name,'ok':ok,'log':log[-1300:]})
def load(path):
    spec=importlib.util.spec_from_file_location(path[:-3].replace('/','.'),ROOT+'/'+path)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    return mod
class Outcome(unittest.TestResult):
    def addSuccess(self,test):record(test.id(),True)
    def addError(self,test,err):record(test.id(),False,''.join(traceback.format_exception(*err)))
    addFailure=addError
    def addUnexpectedSuccess(self,test):record(test.id(),False,'Skipped: unexpected success')
    def addExpectedFailure(self,test,err):record(test.id(),False,'Skipped: expected failure')
    def addSkip(self,test,reason):record(test.id(),False,'Skipped: '+reason)
    def addSubTest(self,test,subtest,err):
        if err:self.addFailure(test,err)
for path in TESTS:
    try:
        count=len(checks)
        mod=load(path)
        unittest.defaultTestLoader.loadTestsFromModule(mod).run(Outcome())
        for n,f in sorted(vars(mod).items()):
            if n.startswith('test_') and inspect.isfunction(f):
                try:
                    if (inspect.iscoroutinefunction(f) or inspect.isgeneratorfunction(f)
                            or inspect.isasyncgenfunction(f) or any(
                                p.default is inspect.Parameter.empty and p.kind not in
                                (p.VAR_POSITIONAL,p.VAR_KEYWORD) for p in inspect.signature(f).parameters.values())):
                        record(path+'::collection/'+n,False,'Unsupported test signature or fixture')
                        continue
                    f()
                    record(path+'::'+n,True)
                except Exception:record(path+'::'+n,False,traceback.format_exc())
        if len(checks)==count and (path.split('/')[-1].startswith('test_') or path.endswith('_test.py')):
            record(path+'::collection',False,'No supported tests discovered')
    except Exception:record(path+'::collection',False,traceback.format_exc())
for i,case in enumerate(BOUNDARIES):
    try:
        actual=getattr(load(case['file']),case['function'])(*case['args'])
        record('boundary/'+str(i+1),actual==case['expected'],'Boundary mismatch' if actual!=case['expected'] else '')
    except Exception:record('boundary/'+str(i+1),False,'Boundary raised an exception')
print('PARALLAX_RESULT='+json.dumps(checks))
