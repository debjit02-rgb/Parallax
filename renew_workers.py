"""Run on the operator machine only, after checking free capacity."""
import json
import os
import subprocess
import time
import secrets


def issue():
    start=int(time.time())
    args=[os.getenv('FLYCTL','flyctl'),'tokens','create','sprites','-o','personal',
          '--name','parallax-'+secrets.token_hex(6),'--expiry','12m']
    for n in range(1,4):
        args.extend(['--sprite',f'parallax-{n}=read,exec'])
    result=subprocess.run(args,capture_output=True,text=True,timeout=65)
    token=result.stdout.strip()
    if result.returncode or not token or any(c.isspace() for c in token):
        raise RuntimeError('Could not issue scoped worker grant')
    return json.dumps(dict(token=token,expires=start+720))


def install(payload):
    # No credential appears in the command line or in a log.
    script="""set -eu
umask 077
cd "$HOME/.parallax-hackmas"
file=$(mktemp .workers.XXXXXXXX)
trap 'rm -f "$file"' EXIT
cat > "$file"
mv -fT "$file" workers.json
"""
    args=[os.getenv('FLYCTL','flyctl'),'sprites','exec','-o','personal','-s','parallax-control',
          '--http-post','--stdin','--no-port-forward','--','bash','-c',script]
    result=subprocess.run(args,input=payload,text=True,capture_output=True,timeout=70)
    if result.returncode:raise RuntimeError('Worker grant delivery failed')


if __name__=='__main__':
    install(issue())
