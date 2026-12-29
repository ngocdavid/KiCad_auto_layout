#!/usr/bin/env python3
"""Read-only V3.5 registry, constraint intersection, planning and candidate ranking CLI."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from rule_engine.registry import registry,conflicts,hashes,ids
from rule_engine.constraints import resolve,resolve_with_style
from routing_strategy.planner import schedule,corridor_audit,verify_locks,rank
from routing_quality.board import load_board

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='cmd',required=True)
    r=sp.add_parser('registry');r.add_argument('--stage',type=int,choices=range(1,6))
    c=sp.add_parser('resolve');c.add_argument('constraints');c.add_argument('--style')
    for k in ('plan','corridors'):
        t=sp.add_parser(k);t.add_argument('board');t.add_argument('--plan',required=True)
    l=sp.add_parser('locks');l.add_argument('before');l.add_argument('after');l.add_argument('--ids',required=True)
    k=sp.add_parser('rank');k.add_argument('candidates')
    for x in (r,c,l,k,*[sp.choices[n] for n in ('plan','corridors')]):x.add_argument('-o',required=True)
    a=p.parse_args()
    if a.cmd=='registry':
        rules=registry(); selected=ids(a.stage) if a.stage else set(rules);out={'rules':{i:rules[i] for i in sorted(selected)},'conflicts':conflicts(),'hashes':hashes(),'count':len(selected)}
    elif a.cmd=='resolve':out=resolve_with_style(read(a.constraints),read(a.style)) if a.style else resolve(read(a.constraints))
    elif a.cmd in ('plan','corridors'):
        plan=read(a.plan);b=load_board(a.board);out=schedule(plan,b)
        if a.cmd=='corridors':out=corridor_audit(plan,b)
    elif a.cmd=='locks':out=verify_locks(load_board(a.before),load_board(a.after),read(a.ids))
    else:out=rank(read(a.candidates))
    dest=Path(a.o);dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('x', encoding='utf-8') as f:json.dump(out,f,indent=2,ensure_ascii=False);f.write('\n')
    print(out.get('status','EXPORTED'));return 2 if out.get('status')=='BLOCKED' else 0
if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,TypeError,KeyError,OSError,ArithmeticError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
