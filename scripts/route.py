#!/usr/bin/env python3
"""Route v2.6 candidate JSON only after geometry review; never edits KiCad."""
import argparse,hashlib,json,sys,re
from pathlib import Path
import copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'algorithms'))
from router import Rule
from ripup import plan
from electrical_rules import review as electrical_review

def prepare_strategy(doc, strategy, group_id, style):
    """Explicit opt-in to one approved generic group; reserve other groups' corridors.
    Only single-layer trace candidates; no change to existing copper. The caller must
    verify signed plan, predecessor status and geometry in the project workflow.
    """
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from routing_strategy.planner import schedule
    from routing_quality.board import load_board,nm
    from routing_quality.audit import validate_profile
    if not doc.get('source_board'):raise ValueError('Strategy routing needs exact source board')
    b=load_board(doc['source_board'])
    if b['sha256']!=doc.get('source_sha256'):raise ValueError('Stale source board')
    schedule(strategy,b);validate_profile(style,b['layers'])
    g=next((g for g in strategy['groups'] if g['id']==group_id),None)
    if g is None or g.get('generic_router') is not True or g['type']!='GENERAL_GPIO' or len(g['layers'])!=1:raise ValueError('Only approved single-layer general GPIO groups supported')
    if doc.get('target')!='GENERIC_LOW_RISK':raise ValueError('Strategy adapter requires GENERIC_LOW_RISK')
    out=copy.deepcopy(doc);layer=g['layers'][0];selected=set(g['nets']); names={n['name'] for n in out['nets']}
    if not selected<=names or not selected<=set(out.get('generic_allowed_nets',[])):raise ValueError('Missing reviewed group endpoints')
    if any(n['start']['layer']!=layer or n['end']['layer']!=layer for n in out['nets'] if n['name'] in selected):raise ValueError('Group endpoint layer mismatch')
    if layer not in out['board']['layers']:raise ValueError('Group layer absent from extracted geometry')
    if any(style['net_classes'].get(n)!=strategy['classification'][n]['effective_class'] for n in selected):raise ValueError('Style and plan class mismatch')
    rule=Rule(**out.get('rules',{}))
    for n in selected:
        c=style['classes'][style['net_classes'][n]]
        if layer not in c['width_mm_by_layer'] or nm(rule.track_width)!=nm(c['width_mm_by_layer'][layer]) or nm(rule.clearance)<nm(c['clearance_mm']):raise ValueError('Router dimensions differ from approved style')
    out['board']['layers']=[layer];out['generic_allowed_nets']=sorted(selected);out['protected_nets']=sorted(set(out.get('protected_nets',[]))| (names-selected))
    for other in strategy['groups']:
        if other['id']==group_id:continue
        for c in other.get('corridors',[]):
            if c['layer']==layer:
                x1,y1,x2,y2=c['rect_mm'];out['board'].setdefault('obstacles',[]).append({'type':'rect','x1':x1,'y1':y1,'x2':x2,'y2':y2,'layers':[layer],'source':'strategy_corridor'})
    return out

def run(doc,attempts=12):
    if doc.get('schema') not in ('kicad-geometry-v2.6','kicad-routing-input-v2.6'):
        raise ValueError('Unknown input schema')
    board=doc['board']
    if doc.get('source_board'):
        source=Path(doc['source_board'])
        if not source.is_file() or source.suffix!='.kicad_pcb':raise ValueError('Missing source PCB')
        if hashlib.sha256(source.read_bytes()).hexdigest()!=doc.get('source_sha256'):
            raise ValueError('Stale board source SHA256')
    opts=doc.get('rules',{})
    if set(opts)-set(Rule.__dataclass_fields__):raise ValueError('Unknown routing rule')
    r=Rule(**opts)
    nets=doc.get('nets',[])
    protected=set(doc.get('protected_nets',[]))
    electrical=doc.get('electrical')
    if doc.get('target') not in ('ARM_EMBEDDED','GENERIC_LOW_RISK'):
        raise ValueError('Explicit target ARM_EMBEDDED or GENERIC_LOW_RISK required')
    if doc['target']=='GENERIC_LOW_RISK':
        if doc.get('generic_risk_reviewed') is not True:
            raise ValueError('Generic low risk profile must be reviewed')
        # Fail-closed: ONLY explicitly reviewed low-speed nets can be routed.
        names={n['name'] for n in nets}
        allowed=set(doc.get('generic_allowed_nets',[]))
        if not allowed <= names:raise ValueError('Generic allowlist contains unknown net')
        review=doc.get('generic_net_reviews',{})
        if not isinstance(review,dict):raise ValueError('generic_net_reviews object required')
        for name in allowed:
            entry=review.get(name)
            if not isinstance(entry,dict) or entry.get('classification')!='LOW_SPEED' or not entry.get('reviewer') or not entry.get('rationale'):
                raise ValueError('Generic allowlisted net requires LOW_SPEED engineer review: '+name)
        protected.update(names-allowed)
    if doc['target']=='GENERIC_LOW_RISK' and not doc.get('generic_risk_reviewed'):
        raise ValueError('GENERIC_LOW_RISK requires explicit human-reviewed risk declaration')
    if doc.get('target')=='ARM_EMBEDDED' and electrical is None:
        raise ValueError('ARM embedded routing requires engineer-reviewed electrical/stackup profile')
    if doc['target']=='ARM_EMBEDDED':
        audit=electrical_review(electrical,[n['name'] for n in nets])
        if audit['errors']:raise ValueError('Electrical/EMI/stackup review failed: '+'; '.join(audit['errors']))
        protected.update(audit['protected_nets'])
    # Endpoint pad bbox exclusions happen per-net in the planner.
    # All unrelated pad geometry remains blocked.
    result=plan(board,nets,r,protected,attempts)
    return {'schema':'kicad-routing-candidates-v2.6','source_sha256':doc.get('source_sha256'),
       **result,'acceptance':'NATIVE_DRC_AND_ENGINEER_APPROVAL_REQUIRED',
       'electrical_review':'PASS' if electrical is not None else 'GENERIC_EXPLICITLY_EXEMPT',
       'notes':['This planner does not modify existing KiCad copper',
       'Rip-up only discards proposed routes between attempts',
       'KiCad native DRC and electrical connectivity are mandatory']}

def main():
    pa=argparse.ArgumentParser(description=__doc__)
    pa.add_argument('input');pa.add_argument('-o','--output',required=True)
    pa.add_argument('--attempts',type=int,default=12)
    pa.add_argument('--strategy-plan');pa.add_argument('--strategy-group');pa.add_argument('--strategy-style')
    a=pa.parse_args()
    try:
        doc=json.loads(Path(a.input).read_text(encoding='utf-8'))
        if any((a.strategy_plan,a.strategy_group,a.strategy_style)):
            if not all((a.strategy_plan,a.strategy_group,a.strategy_style)):raise ValueError('All strategy options required')
            doc=prepare_strategy(doc,json.loads(Path(a.strategy_plan).read_text(encoding='utf-8')),a.strategy_group,json.loads(Path(a.strategy_style).read_text(encoding='utf-8')))
        result=run(doc,a.attempts)
        out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(result,indent=2)+'\n', encoding='utf-8')
        print(json.dumps({'status':result['status'],'chosen_attempt':result.get('chosen_attempt'), 'output':str(out)}))
        if result['status']=='PARTIAL_CANDIDATE':sys.exit(3)
    except (ValueError,TypeError,KeyError,RuntimeError) as e:
        print('REJECTED:',e,file=sys.stderr);sys.exit(2)
if __name__=='__main__':main()
