import argparse, json, pathlib
from engine import investigate,ROOT
def render(data):
    ui=ROOT/'docs/ui'
    style=(ui/'style.css').read_text().split('/* core */')[-1]
    template=(ROOT/'dashboard.html').read_text().replace('/*STYLE*/',style)
    return template.replace('/*COMPONENTS*/',(ui/'components.js').read_text()).replace('/*REPORT*/null',json.dumps(data).replace('<',r'\u003c'))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=int)
    p.add_argument('--ai',action='store_true')
    p.add_argument('--fly',action='store_true')
    p.add_argument('--local-source',action='store_true')
    p.add_argument('--out',type=pathlib.Path,default=pathlib.Path('report.html'))
    a=p.parse_args()
    d=investigate(a.run,a.ai,a.fly,a.local_source)
    print(json.dumps(d,indent=2))
    a.out.write_text(render(d))
