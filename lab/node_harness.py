"""Executed inside a Sprite only. Node's built-in test runner, no installs."""
checks=[]
for test in TESTS:
    command=['node','--test','--test-reporter=tap','./'+test]
    run=subprocess.run(command,capture_output=True,text=True,timeout=25,env={'PATH':os.environ['PATH']})
    report=run.stdout
    log=(report+run.stderr)[-1300:]
    counts=dict(re.findall(r'^# (tests|skipped|todo|cancelled|fail) (\d+)$',report,re.M))
    cases=re.findall(r'^(not ok|ok) \d+ - (.*)$',report,re.M)
    if (not cases or not int(counts.get('tests',0)) or
        any(int(counts.get(k,0)) for k in ('skipped','todo','cancelled')) or
        (run.returncode and all(status=='ok' for status,_ in cases)) or
        'ERR_MODULE_NOT_FOUND' in log or 'SyntaxError:' in log or 'MODULE_NOT_FOUND' in log):
        checks.append(dict(name=test+'::collection',ok=False,log=log))
        continue
    for i,(status,label) in enumerate(cases,1):
        checks.append(dict(name=f'{test}::{i} {label}',ok=status=='ok',log='' if status=='ok' else log))
print('PARALLAX_RESULT='+json.dumps(checks))
