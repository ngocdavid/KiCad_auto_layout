"""Read-only V3.7 signature verification for experimental RC3 routing groups."""
import base64,json,copy
from pathlib import Path
from cryptography.exceptions import InvalidSignature
from routing_quality.board import load_board
from routing_strategy.planner import schedule
from rule_engine.constraints import resolve_with_style,number
from engineering.gate import bundle_members
from .router import digest,nm
from .transaction import sha


def constrain(doc,plan,constraints,style,group_id):
    """Reject unsupported spatial/electrical scopes, never relax signed limits."""
    d=copy.deepcopy(doc); g=next((g for g in plan['groups'] if g['id']==group_id),None)
    if not g or g['type']!='GENERAL_GPIO' or g.get('generic_router') is not True:raise ValueError('Only signed generic GPIO group supported')
    if set(d['allowed_nets'])!=set(g['nets']) or any(plan['classification'][n].get('generic_router_approved') is not True for n in g['nets']):raise ValueError('Exact approved group net scope required')
    if not set(d['board']['routing_layers'])<=set(g['layers']):raise ValueError('Routing layer outside signed group')
    if d['board']['via_allowed_layers'] and not {'F.Cu','B.Cu'}<=set(g['layers']):raise ValueError('Through-via endpoints outside signed group')
    if not set(g['nets'])<=set(constraints['nets']) or not set(d['board']['routing_layers'])<=set(constraints['layers']):raise ValueError('Incomplete signed constraint coverage')
    if d['board']['via_allowed_layers'] and not set(d['board']['physical_layers'])<=set(constraints['layers']):raise ValueError('Via requires constraints for entire physical stack')
    if style.get('exceptions') or style.get('bus_corridors'):raise ValueError('Special style exceptions/corridors require manual review')
    if constraints['regions']!=['NORMAL']:raise ValueError('Spatial constraints require manual routing')
    result=resolve_with_style(constraints,style)
    if result['status']=='BLOCKED':raise ValueError('Signed constraint conflict')
    rules=d['rules'];fields={'track_width_mm':'track_width_mm','clearance_mm':'clearance_mm','via_diameter_mm':'via_diameter_mm','drill_mm':'via_drill_mm','annular_ring_mm':None}
    for n in g['nets']:
        c=style['classes'][style['net_classes'][n]]
        if any(nm(c['width_mm_by_layer'][l])!=nm(rules['track_width_mm']) for l in d['board']['routing_layers']):raise ValueError('Uniform width differs from signed style')
        if number(rules['clearance_mm'])<number(c['clearance_mm']):raise ValueError('Clearance below signed style')
        if d['board']['via_allowed_layers'] and not any(v['type']=='through' and v['span']==['F.Cu','B.Cu'] and nm(v['diameter_mm'])==nm(rules['via_diameter_mm']) and nm(v['drill_mm'])==nm(rules['via_drill_mm']) for v in c.get('via_palette',[])):raise ValueError('Via outside signed style palette')
    for row in result['constraints']:
        if row['net'] not in g['nets']:continue
        field=row['field']
        if field not in fields:raise ValueError('Unsupported electrical constraint: '+field)
        if field=='track_width_mm' and row['layer'] not in d['board']['routing_layers']:continue
        if field=='clearance_mm' and row['layer'] not in d['board']['routing_layers'] and not d['board']['via_allowed_layers']:continue
        v=(number(rules['via_diameter_mm'])-number(rules['via_drill_mm']))/2 if field=='annular_ring_mm' else number(rules[fields[field]])
        if (row['minimum'] is not None and v<number(row['minimum'])) or (row['maximum'] is not None and v>number(row['maximum'])):raise ValueError('Outside signed bounds: '+field)
    # Reserve every other group's corridor, even if its net is not yet routed.
    for other in plan['groups']:
        if other['id']==group_id:continue
        for c in other.get('corridors',[]):
            a,b,x,y=c['rect_mm'];d['board']['obstacles'].append({'type':'rect','x1':a,'y1':b,'x2':x,'y2':y,'layers':[c['layer']],'source':'signed_reserved_corridor'})
    # Own corridors require confinement not implemented in RC3.
    if g.get('corridors'):raise ValueError('Own corridor containment not supported')
    return d


def scope(project,doc,group_id,receipt=None,*,draft=False):
    import workflow
    from evidence_engine.lifecycle import SCHEMA
    root=Path(project).resolve(); manifest=workflow.read(root)
    if manifest['schema']!=SCHEMA:raise ValueError('V3.7 signed workflow required')
    for i in (1,2):
        ok,why=workflow.approved(root,manifest,i)
        if not ok:raise ValueError(f'Stage {i}: {why}')
    e=manifest['stages']['2']['evidence']; signed=load_board(root/e['board']['path'])
    b,files=bundle_members(root/e['engineering_gate']['path']);s=b['strategy_v35']
    def read(k):return json.loads(files[k].read_text(encoding='utf-8'))
    plan=read(s['plan']);constraints=read(s['constraints']);style=read(b['routing_profile']); order=schedule(plan,signed)['order']
    if group_id not in order:raise ValueError('Unknown group')
    if doc.get('mode')!='NATIVE_EXPERIMENT':raise ValueError('Signed scope requires native reviewed model')
    src=Path(doc['source_board']).resolve()
    if src.parent!=root or sha(src)!=doc['source_sha256']:raise ValueError('Current project PCB required')
    current=load_board(src); old=signed['objects'];new=current['objects'];prefix=order[:order.index(group_id)]
    if current['fixed_sha256']!=signed['fixed_sha256'] or current['zone_fill_sha256']!=signed['zone_fill_sha256'] or any(k not in new or new[k]['fingerprint']!=v['fingerprint'] for k,v in old.items()):raise ValueError('Signed Stage 2 geometry/copper changed')
    pin={'schema':'v38-signed-prefix-1','stage2_approval_digest':manifest['stages']['2']['approval']['digest'],'plan_sha256':digest(plan),'board_sha256':current['sha256'],'completed_groups':prefix,'locks':{k:v['fingerprint'] for k,v in sorted(new.items())}}
    if prefix:
        prior_nets={n for g in plan['groups'] if g['id'] in prefix for n in g['nets']}
        if any(new[k]['net'] not in prior_nets for k in set(new)-set(old)):raise ValueError('Added copper outside predecessor scope')
        if draft:return {**pin,'reviewer':'','rationale':''}
        if not isinstance(receipt,dict):raise ValueError('Prior groups require trusted human prefix receipt')
        payload=receipt.get('payload',{})
        if any(payload.get(k)!=v for k,v in pin.items()) or not payload.get('reviewer') or not payload.get('rationale'):raise ValueError('Stale/incomplete prefix receipt')
        try:workflow.trusted_public_key().verify(base64.b64decode(receipt['signature'],validate=True),digest(payload).encode('ascii'))
        except (InvalidSignature,ValueError,KeyError,TypeError) as exc:raise ValueError('Invalid prefix signature') from exc
    elif current['sha256']!=signed['sha256']:raise ValueError('First group requires exact signed Stage 2 PCB')
    if draft:return {**pin,'reviewer':'','rationale':''}
    d=constrain(doc,plan,constraints,style,group_id)
    d['signed_scope']={'group':group_id,'plan_sha256':digest(plan),'stage2_approval_digest':pin['stage2_approval_digest'],'locks':pin['locks'],'prefix':prefix,'receipt_sha256':digest(receipt) if receipt else None}
    return d
