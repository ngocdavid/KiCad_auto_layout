#!/usr/bin/env python3
"""Read-only layout expert report. Does not advance workflow gates."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'algorithms'))
from expert_rule_engine import load_catalog,evaluate

def main(argv=None):
    p=argparse.ArgumentParser(description='Advisory expert PCB layout analysis (no PCB writes)')
    p.add_argument('placement_json',help='placement_geometry_export.py output')
    p.add_argument('-m','--metadata',help='reviewer-approved functional groups / pad constraints JSON')
    p.add_argument('-r','--routing',help='optional per-net routing metrics JSON')
    p.add_argument('-c','--catalog',default=str(Path(__file__).resolve().parents[1]/'expert_rules'/'catalog.json'))
    p.add_argument('-o','--output',required=True)
    args=p.parse_args(argv)
    try:
        src=Path(args.placement_json)
        board=json.loads(src.read_text(encoding='utf-8'))
        catalog=load_catalog(args.catalog)
        meta=json.loads(Path(args.metadata).read_text(encoding='utf-8')) if args.metadata else {}
        routing=json.loads(Path(args.routing).read_text(encoding='utf-8')) if args.routing else None
        out=evaluate(board,catalog,meta,routing,src)
        target=Path(args.output)
        if target.resolve()==src.resolve():raise ValueError('Cannot overwrite input')
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        print(json.dumps(out['counts'],ensure_ascii=False))
        return 0  # review results are not ERC/DRC pass/fail
    except (ValueError,OSError,KeyError,TypeError) as e:
        print('expert_review error:',e,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
