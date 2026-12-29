#!/usr/bin/env python3
"""Read-only routing audit and scoped ECO regression; Python standard library only."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from routing_quality.board import load_board
from routing_quality.audit import audit,inventory
from routing_quality.regression import compare

def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def write(path,data,inputs):
    p=Path(path).resolve()
    if p.suffix.lower()!='.json' or p in [Path(x).resolve() for x in inputs]:raise ValueError('Output must be a separate JSON file')
    p.parent.mkdir(parents=True,exist_ok=True)
    # Never overwrite design or earlier evidence; choose a fresh output path.
    with p.open('x',encoding='utf-8') as f:json.dump(data,f,indent=2,ensure_ascii=False);f.write('\n')
def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='command',required=True)
    i=sub.add_parser('inventory');i.add_argument('board');i.add_argument('-o','--output',required=True)
    a=sub.add_parser('audit');a.add_argument('board');a.add_argument('--profile',required=True);a.add_argument('-o','--output',required=True);a.add_argument('--gate',action='store_true',help='Nonzero for measured FAIL/UNKNOWN; not full engineering signoff')
    c=sub.add_parser('compare');c.add_argument('baseline');c.add_argument('candidate');c.add_argument('--profile',required=True);c.add_argument('--scope',required=True);c.add_argument('-o','--output',required=True);c.add_argument('--gate',action='store_true',help='Nonzero for hard regression/scope failure; review residual risks separately')
    z=parser.parse_args(argv)
    try:
        if z.command=='inventory':r=inventory(load_board(z.board));inputs=[z.board];blocked=False
        elif z.command=='audit':r=audit(load_board(z.board),read(z.profile));inputs=[z.board,z.profile];blocked=r['geometry_gate'].startswith('BLOCKED')
        else:r=compare(load_board(z.baseline),load_board(z.candidate),read(z.profile),read(z.scope));inputs=[z.baseline,z.candidate,z.profile,z.scope];blocked=r['status']=='BLOCKED'
        write(z.output,r,inputs);print(json.dumps({'report':z.output,'status':r.get('geometry_gate',r.get('status','INVENTORY_ONLY'))},ensure_ascii=False))
        return 2 if blocked and getattr(z,'gate',False) else 0
    except (ValueError,KeyError,TypeError,OSError,OverflowError) as e:print('ERROR:',e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
