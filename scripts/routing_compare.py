#!/usr/bin/env python3
"""Compare route exports and make a safe non-destructive candidate recommendation.

DRC pass must be independently attested by the caller; a score alone cannot approve a board.
"""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'algorithms'))
from routing_geometry import from_json,metrics

def quality(data):
 m=metrics(from_json(data),len(data.get('vias',[])))
 return m

def compare(baseline,candidate,weights):
 before=quality(baseline);after=quality(candidate)
 # Routing metrics are in raw KiCad internal units; compare normalized ratios only.
 cost_keys=[]
 for k in ['length_internal_units','vias','bends']:
  if k in before and isinstance(before[k],(float,int)):cost_keys.append(k)
 if not cost_keys:raise ValueError('No recognized comparable routing cost')
 def cost(m):
  return sum(weights.get(k,1)*m[k]/max(1,abs(before[k])) for k in cost_keys)
 bb,cc=cost(before),cost(after)
 return {'baseline':before,'candidate':after,'metric_keys':cost_keys,'baseline_cost':round(bb,6),'candidate_cost':round(cc,6),'improved':cc<bb-1e-9,'acceptance':'REVIEW_ONLY','requirements':['Native KiCad DRC both candidates','No new unconnected nets','Schematic–PCB parity','Critical-net/SI/PI/mechanical review']}

def main():
 p=argparse.ArgumentParser();p.add_argument('baseline');p.add_argument('candidate');p.add_argument('-o','--output',required=True);a=p.parse_args()
 r=compare(json.loads(Path(a.baseline).read_text(encoding='utf-8')),json.loads(Path(a.candidate).read_text(encoding='utf-8')),{'vias':2,'bends':0.5})
 Path(a.output).write_text(json.dumps(r,indent=2)+'\n', encoding='utf-8');print(json.dumps({'improved':r['improved'],'acceptance':r['acceptance'],'output':a.output}))
if __name__=='__main__':main()
