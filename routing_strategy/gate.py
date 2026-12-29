"""V3.5 additional policy atop unchanged V3.4 engineering evidence validation."""
import json
from rule_engine.registry import hashes,ids,validate_ledger,conflicts
from routing_strategy.planner import schedule,corridor_audit
from routing_quality.board import load_board,digest
from engineering.gate import bundle_members,sha
from engineering.core import netlist
SCHEMA='kicad-auto-layout-v3.5-gates-1'
def extend(d,stage):
    d['strategy_v35']={'catalog_sha256':hashes(),'ledger':[{'id':i,'decision':'UNKNOWN','rationale':'','evidence':[]} for i in sorted(ids(stage))],'plan':None,'constraints':None,'conflicts':[], 'group_status':None,'classification':None}
    return d

def validate(path,stage,design,prior_plan=None,prior_classification=None):
    d,files=bundle_members(path); s=d.get('strategy_v35'); n=int(stage)
    if d.get('stage')!=str(stage) or d.get('input_sha256')!=sha(design):raise ValueError('V3.5 bundle design/stage mismatch')
    if not isinstance(s,dict) or s.get('catalog_sha256')!=hashes():raise ValueError('Missing/stale V3.5 registry')
    validate_ledger(s['ledger'],n,files)
    rows=s.get('conflicts',[]); expected={c['id'] for c in conflicts()}
    if len(rows)!=len(expected) or {r['id'] for r in rows}!=expected:raise ValueError('Incomplete conflict dispositions')
    for r in rows:
        if r.get('decision') not in ('RESOLVED','NOT_APPLICABLE') or not r.get('rationale') or not r.get('evidence') or not set(r['evidence'])<=files.keys():raise ValueError('Unresolved conflict '+r['id'])
    old={r['id']:r['decision'] for r in d['decisions']}
    if any(r['id'] in old and r['decision']!=old[r['id']] for r in s['ledger']):raise ValueError('Contradictory V3.4/V3.5 ledger decisions')
    def read(k):
        if s.get(k) not in files:raise ValueError('Missing V3.5 '+k)
        return json.loads(files[s[k]].read_text(encoding='utf-8'))
    if n==1:
        from routing_strategy.planner import validate_classification
        c=read('classification')
        if d.get('netlist') not in files or d.get('netlist_export') not in files:raise ValueError('V3.5 requires native XML classification evidence')
        exp=json.loads(files[d['netlist_export']].read_text(encoding='utf-8'))
        if exp.get('schema')!='native-netlist-export-3.4' or exp.get('status')!='EXPORTED' or exp.get('exit_code')!=0 or not exp.get('kicad_cli_version') or not exp.get('command') or exp.get('netlist_sha256')!=sha(files[d['netlist']]) or exp.get('schematic_sha256')!=sha(design):raise ValueError('Classification netlist provenance mismatch')
        validate_classification(c,set(netlist(files[d['netlist']]).values()))
        return c
    plan=read('plan'); board=load_board(design); result=schedule(plan,board); constraints=read('constraints')
    if set(constraints['nets'])!=set(plan['classification']) or constraints['layers']!=board['layers'] or any(set(v)!=set(plan['classification'][k]['classes']) for k,v in constraints['nets'].items()):raise ValueError('Constraint scopes differ from plan')
    style=json.loads(files[d['routing_profile']].read_text(encoding='utf-8'))
    from rule_engine.constraints import resolve_with_style
    if resolve_with_style(constraints,style)['status']=='BLOCKED':raise ValueError('Unresolved numeric constraint conflict with style')
    if prior_classification is not None:
        excluded=plan.get('schematic_only_nets',{})
        if set(prior_classification)!=set(plan['classification'])|set(excluded) or set(excluded)&set(plan['classification']) or any(not isinstance(v,str) or not v.strip() for v in excluded.values()):raise ValueError('PCB plan differs from schematic net coverage')
        if any(prior_classification[k]!=v for k,v in plan['classification'].items()):raise ValueError('PCB classification changed since Stage 1')
    if any(style['net_classes'].get(k)!=v['effective_class'] for k,v in plan['classification'].items()):raise ValueError('Plan classification differs from approved style')
    for g in plan['groups']:
        for net in g['nets']:
            c=style['classes'][style['net_classes'][net]]
            if not set(g['layers'])<=c['width_mm_by_layer'].keys():raise ValueError('Group layer lacks approved style width: '+g['id']+'/'+net)
    # Pin exact plan and constraint inputs from signed Stage 2.
    token=digest([plan,constraints]);
    if prior_plan is not None and token!=prior_plan:raise ValueError('Routing plan/constraints differ from signed Stage 2')
    if n>=3:
        state=read('group_status'); groups={g['id']:g for g in plan['groups']}; entries=state['groups']
        if state.get('plan_sha256')!=result['plan_sha256'] or state.get('board_sha256')!=board['sha256'] or len(entries)!=len(groups) or {r['id'] for r in entries}!=groups.keys():raise ValueError('Stale or incomplete group status')
        if [r['id'] for r in entries]!=result['order']:raise ValueError('Group history differs from approved schedule')
        seen=set(); locked={}
        for r in entries:
            if r.get('status')!='VERIFIED' or not r.get('rationale') or not r.get('evidence') or not set(r['evidence'])<=files.keys():raise ValueError('Unverified routing group '+r['id'])
            if not set(groups[r['id']]['depends_on'])<=seen:raise ValueError('Group history order violates dependency')
            if r.get('snapshot') not in files:raise ValueError('Missing group snapshot')
            snap=load_board(files[r['snapshot']]);
            if snap['layers']!=board['layers'] or snap['fixed_sha256']!=board['fixed_sha256']:raise ValueError('Group snapshot changed non-routing board content')
            lock_ids=r.get('lock_ids')
            if not isinstance(lock_ids,list) or len(lock_ids)!=len(set(lock_ids)) or not set(lock_ids)<=snap['objects'].keys():raise ValueError('Invalid group lock IDs')
            expected={i for i,o in snap['objects'].items() if o['net'] in groups[r['id']]['nets']}
            if set(lock_ids)!=expected:raise ValueError('Group locks do not cover observed routing objects')
            if not lock_ids and not r.get('no_tracks_reason'):raise ValueError('Empty group requires reviewed no-track reason')
            for i,f in locked.items():
                if i not in snap['objects'] or snap['objects'][i]['fingerprint']!=f:raise ValueError('Earlier group lock changed')
            for i in lock_ids:locked[i]=snap['objects'][i]['fingerprint']
            seen.add(r['id'])
        if any(i not in board['objects'] or board['objects'][i]['fingerprint']!=f for i,f in locked.items()):raise ValueError('Final board changed a group lock')
        if set(locked)!=set(board['objects']):raise ValueError('Final routing contains unlocked objects')
        from routing_strategy.planner import check_layers
        check_layers(plan,board)
        screened=corridor_audit(plan,board)['findings']; dispositions=state.get('corridor_dispositions',[])
        if len(dispositions)!=len(screened):raise ValueError('Missing corridor review')
        for f,r in zip(screened,dispositions):
            if r.get('finding')!=f or r.get('decision')!='ACCEPTED' or not r.get('rationale') or not r.get('evidence') or not set(r['evidence'])<=files.keys():raise ValueError('Unresolved corridor finding')
    return token
