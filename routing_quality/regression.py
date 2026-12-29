"""Conservative routing-only ECO diff; no automatic PCB editing or rollback."""
from .board import nm,digest
from .audit import audit,loc

def compare(before,after,profile,scope):
    if scope.get('schema')!='routing-eco-scope-3.3' or scope.get('reviewed') is not True or not scope.get('reviewer') or not scope.get('reason'):
        raise ValueError('Reviewed routing-only ECO scope required')
    if scope.get('baseline_sha256')!=before['sha256'] or scope.get('profile_sha256')!=digest(profile):raise ValueError('Scope not bound to exact baseline/profile')
    ids=scope.get('editable_ids'); nets=scope.get('allowed_nets'); layers=scope.get('allowed_layers'); bounds=scope.get('region_mm')
    if not isinstance(ids,list) or len(ids)!=len(set(ids)) or not set(ids)<=set(before['objects']):raise ValueError('Invalid editable baseline IDs')
    if not isinstance(nets,list) or not nets or not all(isinstance(n,str) and n for n in nets):raise ValueError('Explicit allowed nets required')
    if not isinstance(layers,list) or not layers or not set(layers)<=set(before['layers']):raise ValueError('Explicit allowed layers required')
    if not isinstance(bounds,list) or len(bounds)!=4:raise ValueError('Rectangular region required')
    x1,y1,x2,y2=map(nm,bounds)
    if x1>=x2 or y1>=y2:raise ValueError('Invalid ECO region')
    a,b=before['objects'],after['objects']; errors=[]
    def err(rule,ids,detail):errors.append({'rule_id':rule,'object_ids':list(ids),'detail':detail})
    if before['layers']!=after['layers'] or before['fixed_sha256']!=after['fixed_sha256']:
        err('RQ-37',[],'Non-routing board content changed (footprint, zone definition, outline, net table, stackup or metadata). Routing-only ECO cannot accept it.')
    changed=sorted(k for k in set(a)|set(b) if k not in a or k not in b or a[k]['fingerprint']!=b[k]['fingerprint'])
    def allowed(o):
        if o['net'] not in nets:return False
        if o['kind']=='arc' or o.get('complex'):return False # arc extents not modeled
        if o['kind']=='via':
            i,j=sorted(before['layers'].index(l) for l in o['span']); ls=before['layers'][i:j+1]; points=[o['at']]; width=o['diameter']
        else:ls=[o['layer']];points=[o['start'],o['end']];width=o['width']
        if not set(ls)<=set(layers):return False
        # Include copper stroke radius, not merely endpoint center.
        return all(2*x-width>=2*x1 and 2*x+width<=2*x2 and 2*y-width>=2*y1 and 2*y+width<=2*y2 for x,y in points)
    for k in changed:
        if k in a and (k not in ids or a[k]['locked']):err('RQ-37',[k],'Protected/locked baseline object modified or deleted')
        for d in (a,b):
            if k in d and not allowed(d[k]):err('RQ-36',[k],'Changed copper outside explicit net/layer/region or geometry unsupported')
        if k in a and k in b and (a[k]['net']!=b[k]['net'] or a[k]['kind']!=b[k]['kind']):err('RQ-37',[k],'Existing object repurposed to different net or kind')
    if a and not(set(a)&set(b)) :err('RQ-41',[],'All baseline routing IDs removed; full rip-up forbidden for local ECO')
    if a and len(changed)>=len(a) and all(k in changed for k in a):err('RQ-41',[],'All baseline routing objects changed; not a local ECO')
    ra=audit(before,profile);rb=audit(after,profile)
    keys={f['finding_key'] for f in ra['findings'] if f['status'] in ('FAIL','UNKNOWN','REVIEW')}
    new=[f for f in rb['findings'] if f['status'] in ('FAIL','UNKNOWN','REVIEW') and f['finding_key'] not in keys]
    remaining=[f for f in rb['findings'] if f['status'] in ('FAIL','UNKNOWN')]
    # An old violation outside the ECO may survive, but it is not a full quality pass.
    blocking=[f for f in remaining if f['finding_key'] not in keys or set(f['object_ids'])&set(changed) or set(f['object_ids'])&set(ids)]
    status='BLOCKED' if errors or blocking or not b else 'LOCAL_GEOMETRY_NO_NEW_HARD_FINDINGS'
    if status!='BLOCKED' and (remaining or new):status='LOCAL_GEOMETRY_REVIEW_REQUIRED'
    metrics=[]
    for n in sorted(set(ra['net_metrics'])|set(rb['net_metrics'])):
        x=ra['net_metrics'].get(n,{});y=rb['net_metrics'].get(n,{})
        metrics.append({'net':n,'length_delta_mm':round(y.get('straight_length_mm',0)-x.get('straight_length_mm',0),6),'via_delta':y.get('vias',0)-x.get('vias',0),'bend_delta':rb['bend_counts_by_net'].get(n,0)-ra['bend_counts_by_net'].get(n,0)})
    worsened=[m for m in metrics if m['length_delta_mm']>0.000001 or m['via_delta']>0 or m['bend_delta']>0]
    fill_changed=before['zone_fill_sha256']!=after['zone_fill_sha256']
    if status!='BLOCKED' and (worsened or fill_changed or rb['counts'].get('REVIEWED_EXCEPTION',0) or rb['counts'].get('MANUALLY_REVIEWED',0)):status='LOCAL_GEOMETRY_REVIEW_REQUIRED'
    return {'schema':'routing-regression-report-3.3','status':status,'baseline_sha256':before['sha256'],'candidate_sha256':after['sha256'],
            'profile_sha256':digest(profile),'scope_sha256':digest(scope),'changed_ids':changed,
            'added_ids':sorted(set(b)-set(a)),'deleted_ids':sorted(set(a)-set(b)),'scope_violations':errors,
            'new_findings':new,'blocking_findings':blocking,'remaining_hard_or_unknown':remaining,'metrics_by_net':metrics,'worsened_metrics_requiring_review':worsened,'zone_fill_changed':fill_changed,
            'before':ra,'after':rb,'candidate_release_ready':False,
            'required_next':['Verify entire project schematic/rules hashes and native KiCad ERC/DRC/parity on same candidate.','Inspect filled-zone changes and return paths, bus and differential timing, metrics and skipped geometry.','Reject blocked candidate; retain baseline unchanged. Human reviews and signs existing workflow evidence.']}
