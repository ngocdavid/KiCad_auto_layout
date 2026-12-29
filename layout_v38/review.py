"""Prepare a source-bound candidate from native geometry plus explicit engineering review."""
from .router import Model, digest, nm


def prepare(native, review):
    if native.get('schema')!='kicad-v38-native-geometry-1' or native.get('status')!='UNREVIEWED_NATIVE_GEOMETRY' or native.get('unsupported')!=[]:
        raise ValueError('Complete native geometry required; headless inventory is not routing input')
    if review.get('schema')!='kicad-v38-layout-review-1' or review.get('geometry_sha256')!=digest(native) or review.get('geometry_reviewed') is not True:
        raise ValueError('Review must pin exact native report and explicitly approve conservative geometry')
    if any(not isinstance(review.get(k),str) or not review[k].strip() for k in ('reviewer','rationale','rules_source')):
        raise ValueError('Reviewer, rationale and actual manufacturer/stackup/rules source required')
    names=review['selected_nets']; layers=review['routing_layers'];reviews=review['net_reviews']
    if not isinstance(names,list) or not names or len(set(names))!=len(names):raise ValueError('Explicit unique selected nets required')
    if set(names)&set(native['existing_nets']):raise ValueError('Existing/partially routed nets cannot enter add-only planner')
    all_nets={p['net'] for p in native['pads'] if p['net']}|set(native['existing_nets'])
    if not set(names)<=all_nets or set(reviews)!=set(names):raise ValueError('Incomplete reviewed net scope')
    nets=[]
    for name in names:
        p=[p for p in native['pads'] if p['net']==name]
        if len(p)!=2 or any(not q['eligible_endpoint'] or q['copper_layers'][0] not in layers for q in p):
            raise ValueError('Only unrouted two-terminal, simple outer-layer SMD nets: '+name)
        def endpoint(q):return {'x':q['center_mm'][0],'y':q['center_mm'][1],'layer':q['copper_layers'][0]}
        nets.append({'name':name,'pins':[{'ref':q['ref'],'pin':q['pin']} for q in p],'start':endpoint(p[0]),'end':endpoint(p[1])})
    # Reviewer may ADD keepouts/corridors, never replace native copper/holes.
    extra=review.get('extra_obstacles',[])
    if not isinstance(extra,list) or any(x.get('source') in ('pad_bbox','existing_track','existing_via') for x in extra):raise ValueError('Additional constraints must not impersonate native geometry')
    d={'schema':'kicad-v38-reviewed-geometry-1','mode':'NATIVE_EXPERIMENT','source_board':native['source_board'],'source_sha256':native['source_sha256'],'native_geometry_sha256':digest(native),'review_spec':review,
       'review':{k:review[k] for k in ('reviewer','rationale','rules_source')},'board':{'bounds':native['bounds'],'physical_layers':native['physical_layers'],'routing_layers':layers,'via_allowed_layers':review['via_allowed_layers'],'thickness_mm':native['thickness_mm'],'outline_kind':'RECTANGLE_VERIFIED','geometry_status':'REVIEWED_CONSERVATIVE','has_unmodeled_geometry':False,'has_unmodeled_zones':False,'has_unmodeled_keepouts':False,'obstacles':native['obstacles']+extra},
       'rules':review['rules'],'nets':nets,'allowed_nets':names,'protected_nets':sorted(all_nets-set(names)),'net_reviews':reviews}
    Model(d)
    return d


def review_template(native):
    """Draft only; no inferred electrical or fabrication dimensions."""
    if native.get('schema')!='kicad-v38-native-geometry-1' or native.get('status')!='UNREVIEWED_NATIVE_GEOMETRY' or native.get('unsupported')!=[]:raise ValueError('Complete native geometry required')
    eligible=[]
    for name in sorted({p['net'] for p in native['pads'] if p['net']}-set(native['existing_nets'])):
        pads=[p for p in native['pads'] if p['net']==name]
        if len(pads)==2 and all(p['eligible_endpoint'] for p in pads):eligible.append(name)
    return {'schema':'kicad-v38-layout-review-1','status':'DRAFT_REVIEW_REQUIRED','geometry_sha256':digest(native),'geometry_reviewed':False,'reviewer':'','rationale':'','rules_source':'','eligible_nets_inventory_only':eligible,'selected_nets':[],'routing_layers':[],'via_allowed_layers':[],'rules':{k:None for k in ('grid_mm','track_width_mm','clearance_mm','edge_clearance_mm','via_diameter_mm','via_drill_mm','min_annular_mm','min_drill_mm','max_via_aspect_ratio','approved_via_palette_mm')},'net_reviews':{},'extra_obstacles':[]}
