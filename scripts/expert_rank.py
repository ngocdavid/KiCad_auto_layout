#!/usr/bin/env python3
"""Non-destructive ranking of placement candidates. Never auto-applies to PCB.

Only accepts improvement on measurable quality rules; requires downstream native DRC.
"""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'algorithms'))
from expert_rule_engine import evaluate,load_catalog

def rank(base, candidates, catalog, metadata):
    base_report=evaluate(base,catalog,metadata)
    base_hard={f['id']:f['status'] for f in base_report['findings'] if f['priority']=='hard'}
    results=[]
    for name,data in candidates:
        report=evaluate(data,catalog,metadata)
        hard={f['id']:f['status'] for f in report['findings'] if f['priority']=='hard'}
        regress=[k for k in base_hard if base_hard[k]=='PASS' and hard.get(k)!='PASS']
        # Unknown hard checks are never treated as verified.
        findings=[f for f in report['findings'] if f['mode']=='auto']
        penalties=sum({'hard':1000,'electrical':100,'quality':10}[f['priority']]
                      for f in findings if f['status']=='REVIEW')
        score=(len(regress),penalties,sum(f['status']=='UNKNOWN' for f in findings))
        results.append({'name':name,'rank_key':list(score),'regressed_hard_rules':regress,
                        'counts':report['counts'],'native_drc_required':True})
    return {'schema':'expert-placement-rank-3.0','baseline_counts':base_report['counts'],
            'ranked':sorted(results,key=lambda r:(r['rank_key'],r['name'])),
            'selected_for_automatic_application':None,
            'limitations':['Review-only ranking; no manipulation of real KiCad board',
                           'Unknown is not pass. Check all hard/electrical rules in KiCad/datasheets.']}

def main():
    a=argparse.ArgumentParser();a.add_argument('baseline');a.add_argument('candidates',nargs='+');a.add_argument('-m','--metadata',required=True);a.add_argument('-o','--output',required=True)
    x=a.parse_args();catalog=load_catalog(Path(__file__).resolve().parents[1]/'expert_rules/catalog.json')
    meta=json.loads(Path(x.metadata).read_text(encoding='utf-8'));base=json.loads(Path(x.baseline).read_text(encoding='utf-8'))
    result=rank(base,[(n,json.loads(Path(n).read_text(encoding='utf-8'))) for n in x.candidates],catalog,meta)
    Path(x.output).write_text(json.dumps(result,indent=2)+'\n', encoding='utf-8');print(json.dumps(result['ranked'],indent=2))
if __name__=='__main__':main()
