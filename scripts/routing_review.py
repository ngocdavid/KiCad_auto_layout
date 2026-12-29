#!/usr/bin/env python3
"""Inspect an exported routing JSON and produce NON-DESTRUCTIVE recommendations."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'algorithms'))
from routing_geometry import from_json,plan_merges,metrics

def main():
    p=argparse.ArgumentParser();p.add_argument('routing_json');p.add_argument('-o','--output',required=True);a=p.parse_args()
    d=json.loads(Path(a.routing_json).read_text(encoding='utf-8'))
    segs=from_json(d);protected={tuple(pt) for pt in d.get('protected_points',[])}
    ops=plan_merges(segs,protected)
    data={'schema':'kicad-route-review-v2.6','source':a.routing_json,'metrics':metrics(segs,len(d.get('vias',[]))),
          'safe_collinear_merge_candidates':ops,
          'limitations':['Only exact collinear segment mergers are proposed; no net geometry/routing changes.',
                         'Bend statistics are approximate, not SI/PI/EMC sign-off.',
                         'Apply only using KiCad working copy followed by DRC; unchanged geometry still must be checked.']}
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(data,indent=2), encoding='utf-8')
    print(json.dumps({'segments':data['metrics']['segments'],'bends':data['metrics']['bends'],'candidate_merges':len(ops),'output':str(out)},indent=2))
if __name__=='__main__':main()
