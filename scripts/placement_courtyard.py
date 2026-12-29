#!/usr/bin/env python3
"""Rerank V2 multi-start placements against conservative courtyards and true pad HPWL.

Does not modify KiCad file. Requires exported courtyard data from placement_geometry_export.py.
"""
import argparse,copy,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'algorithms'))
from placement_geometry import legal,pad_hpwl
sys.path.insert(0,str(Path(__file__).resolve().parent))
import placement

def evaluate_candidate(original,candidate,cfg):
 base={f['ref']:f for f in original['footprints']};fs=[]
 if original.get('geometry_status')=='REVIEW_ONLY':raise ValueError('Unverified courtyard export is review-only')
 if len(candidate['footprints'])!=len(base) or {f['ref'] for f in candidate['footprints']}!=set(base):raise ValueError('Footprint coverage mismatch')
 for item in candidate['footprints']:
  f=dict(base[item['ref']]);
  if (f.get('locked') or f['ref'] in cfg.get('locked_refs',[])) and any(item.get(k,f.get(k))!=f.get(k) for k in ('x','y','rotation')):raise ValueError('Locked footprint moved: '+f['ref'])
  f.update({k:item[k] for k in ('x','y','rotation') if k in item});fs.append(f)
 problems=legal(fs,original['board'],cfg)
 pad_cost=pad_hpwl(fs,original.get('nets',[]))
 score=placement.evaluate(candidate['footprints'],original,cfg)[0]+pad_cost*float(cfg.get('pad_hpwl_weight',2.0))
 return {'valid':not problems,'problems':problems,'score':round(score,4),'pad_hpwl_mm':pad_cost,'footprints':fs}

def optimize(data,cfg,starts,iterations):
 if any('local_courtyard' not in f for f in data['footprints']):raise ValueError('All footprints must contain local_courtyard (no bbox fallback)')
 baseline_issues=legal(data['footprints'],data['board'],cfg)
 if baseline_issues:raise ValueError('Initial courtyard placement invalid: '+', '.join(baseline_issues[:10]))
 winners=[]
 # Core placement search optimizes simple rectangles; courtyard-aware reranker scores only verified candidates.
 for k in range(starts):
  cc=dict(cfg);cc['seed']=int(cfg.get('seed',42))+k
  candidate=placement.optimize(data,cc,1,iterations)
  result=evaluate_candidate(data,candidate,cfg)
  if result['valid']:winners.append((result,candidate))
 baseline={'schema':'kicad-auto-layout-v2-placement-1','footprints':copy.deepcopy(data['footprints'])}
 base_eval=evaluate_candidate(data,baseline,cfg);winners.append((base_eval,baseline))
 best,chosen=min(winners,key=lambda v:v[0]['score'])
 return {'schema':'kicad-auto-layout-v2-placement-1','source_board':data.get('source_board'),'board':data['board'],'footprints':[{k:f[k] for k in ('ref','x','y','rotation')} for f in best['footprints']],'locked_refs':sorted(set(cfg.get('locked_refs',[]))|{f['ref'] for f in data['footprints'] if f.get('locked')}),'selection':{'score':best['score'],'pad_hpwl_mm':best['pad_hpwl_mm'],'valid_candidates':len(winners),'attempted':starts+1,'baseline_score':base_eval['score']},'warnings':['Courtyard boxes are conservative, not native KiCad DRC.','Reject any candidate moving locked objects and run KiCad DRC before acceptance.']}

def main():
 p=argparse.ArgumentParser();p.add_argument('board_json');p.add_argument('-c','--constraints',default=str(Path(__file__).resolve().parent.parent/'config/placement_courtyard.json'));p.add_argument('-o','--output',required=True);p.add_argument('--starts',type=int,default=12);p.add_argument('--iterations',type=int,default=2000);a=p.parse_args()
 data=json.loads(Path(a.board_json).read_text(encoding='utf-8'));cfg=json.loads(Path(a.constraints).read_text(encoding='utf-8'));result=optimize(data,cfg,a.starts,a.iterations);Path(a.output).write_text(json.dumps(result,indent=2)+'\n', encoding='utf-8');print(json.dumps(result['selection'],indent=2))
if __name__=='__main__':main()
