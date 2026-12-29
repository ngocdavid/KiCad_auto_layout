#!/usr/bin/env python3
"""Generate isolated exact-width Custom DRC candidate with V3.2 engineering floors.
Does not merge/install rules or modify project files. Requires native validation.
"""
import argparse,copy,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from routing_quality.audit import validate_profile
from routing_quality.board import digest,pos
from constraint_compiler.compiler import compile_profile

def compile_widths(style,engineering,strategy_constraints=None):
    layers=engineering['stackup']['layers'];validate_profile(style,layers)
    # Preserve every existing engineering constraint. A previously specified track
    # width may be superseded only if the reviewed style target is inside its range;
    # reject overlaps rather than silently modify prior rules.
    base=copy.deepcopy(engineering)
    if strategy_constraints is not None:
        from rule_engine.constraints import resolve_with_style
        if strategy_constraints['layers']!=layers or set(strategy_constraints['nets'])!=set(style['net_classes']):raise ValueError('V3.5 constraint scope does not match style')
        if resolve_with_style(strategy_constraints,style)['status']=='BLOCKED':raise ValueError('V3.5 numeric conflict with routing style')
        if any(r.get('region','*')!='*' and r.get('region')!='NORMAL' for r in strategy_constraints['rules']) or style.get('exceptions'):
            raise ValueError('Scoped exceptions require explicit native area rules and parity validation; fixed-width generator cannot safely encode them')
        base['net_memberships']=strategy_constraints['nets']
    rules=base.setdefault('rules',[])
    for cls,group in style['classes'].items():
        for layer,w in group['width_mm_by_layer'].items():
            overlaps=[r for r in rules if r['netclass']==cls and r['constraint']=='track_width' and r.get('layer') in (None,layer)]
            if overlaps:
                if len(overlaps)==1 and overlaps[0].get('layer')==layer and all(pos(overlaps[0]['limits'].get(k,0))==pos(w) for k in ('min','opt','max') if k in overlaps[0]['limits']) and set(overlaps[0]['limits'])=={'min','opt','max'}:
                    continue
                raise ValueError(f'Existing track_width scope overlaps {cls}/{layer}; reconcile reviewed constraints explicitly')
            rules.append({'netclass':cls,'layer':layer,'constraint':'track_width','limits':{'min':w,'opt':w,'max':w},'source':style['source'],'reviewed':True})
    text,report=compile_profile(base)
    report.update(routing_style_sha256=digest(style),status='CANDIDATE_UNVALIDATED',notes=['Confirm real effective net classes, including multiple-class assignments and precedence. Exact widths may reject legitimate local neck-downs; reconcile reviewed area exceptions explicitly. Do not install this candidate over existing project rules.','Via palette and ordinary 45-degree bends are checked independently by routing_quality_check.py; no unsupported native angle syntax generated.','Clearance, impedance, return-path and all original custom rules still require review.'])
    return text,report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--profile',required=True);p.add_argument('--engineering-profile',required=True);p.add_argument('--out-dir',type=Path,required=True);p.add_argument('--strategy-constraints');a=p.parse_args()
    try:
        text,report=compile_widths(json.loads(Path(a.profile).read_text(encoding='utf-8')),json.loads(Path(a.engineering_profile).read_text(encoding='utf-8')),json.loads(Path(a.strategy_constraints).read_text(encoding='utf-8')) if a.strategy_constraints else None)
        a.out_dir.mkdir(parents=True,exist_ok=False)
        (a.out_dir/'candidate.kicad_dru').write_text(text, encoding='utf-8');(a.out_dir/'constraint_report.json').write_text(json.dumps(report,indent=2)+'\n', encoding='utf-8')
        print('Candidate only: native syntax/DRC and human review required')
    except (ValueError,KeyError,TypeError,OSError) as e:p.exit(2,f'ERROR: {e}\n')
if __name__=='__main__':main()
