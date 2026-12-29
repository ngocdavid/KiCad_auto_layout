"""Intersect explicit per-net/layer/region reviewed bounds; never relax hard limits.
Regions are exact named scopes, not inferred spatial overlaps. Global '*' applies everywhere.
"""
from decimal import Decimal,InvalidOperation
from collections import defaultdict

def number(x):
    if isinstance(x,bool):raise ValueError('Boolean bound')
    try:v=Decimal(str(x))
    except InvalidOperation:raise ValueError('Invalid bound')
    if not v.is_finite() or v<0:raise ValueError('Invalid bound')
    return v

def resolve(doc):
    nets=doc['nets']; layers=doc['layers']; regions=doc['regions']; rules=doc['rules']
    if not all(isinstance(x,list) and x and len(x)==len(set(x)) and all(isinstance(v,str) and v and v!='*' for v in x) for x in (layers,regions)):raise ValueError('Explicit unique layer/region names required')
    if not isinstance(nets,dict) or not nets or any(not isinstance(k,str) or not k or not isinstance(v,list) or not v or len(v)!=len(set(v)) or not all(isinstance(c,str) and c and c!='*' for c in v) for k,v in nets.items()):raise ValueError('Explicit net class memberships required')
    if not isinstance(rules,list) or not rules:raise ValueError('No constraints')
    groups=defaultdict(list); seen=set()
    for r in rules:
        i=r['id']; field=r['field']; limits=r['limits']; cls=r.get('class','*'); net=r.get('net','*'); layer=r.get('layer','*'); region=r.get('region','*')
        if i in seen or not i or not r.get('source') or r.get('reviewed') is not True:raise ValueError('Unreviewed or duplicate constraint')
        seen.add(i)
        if field not in ('track_width_mm','clearance_mm','via_diameter_mm','drill_mm','annular_ring_mm','delay_ps','skew_ps','impedance_ohm'):raise ValueError('Unknown constraint field')
        if not limits or set(limits)-{'min','max','opt'}:raise ValueError('Invalid limits')
        v={k:number(x) for k,x in limits.items()}; order=[v[k] for k in ('min','opt','max') if k in v]
        if order!=sorted(order):raise ValueError('Contradictory individual constraint '+i)
        matches=[(n,l,g,field) for n,cs in nets.items() if net in ('*',n) and (cls=='*' or cls in cs) for l in layers if layer in ('*',l) for g in regions if region in ('*',g)]
        if not matches:raise ValueError('Empty constraint scope '+i)
        for k in matches:groups[k].append((i,v))
    result=[]; blocked=[]
    for k,items in sorted(groups.items()):
        lo=max((v['min'] for _,v in items if 'min' in v),default=None); hi=min((v['max'] for _,v in items if 'max' in v),default=None)
        opts=sorted({v['opt'] for _,v in items if 'opt' in v})
        row=dict(zip(('net','layer','region','field'),k),minimum=str(lo) if lo is not None else None,maximum=str(hi) if hi is not None else None,sources=[i for i,_ in items],preferred=[str(o) for o in opts])
        if lo is not None and hi is not None and lo>hi:row['status']='CONFLICT';blocked.append(row)
        elif len(opts)>1 or any((lo is not None and o<lo) or (hi is not None and o>hi) for o in opts):row['status']='REVIEW';blocked.append(row)
        else:row['status']='COMPATIBLE'
        result.append(row)
    return {'status':'BLOCKED' if blocked else 'COMPATIBLE_DECLARED_SCOPES','constraints':result,'unresolved':blocked,'limitation':'Only declared numerical scopes; native rule semantics, spatial overlap and electrical validity require independent review.'}


def resolve_with_style(doc,style):
    """Include actual nominal style and clearance in normal scope; special regions require reviewed separate bounds.
    Reject undeclared normal region rather than silently omit nominal widths.
    """
    import copy
    d=copy.deepcopy(doc)
    if 'NORMAL' not in d['regions']:raise ValueError('NORMAL routing region required')
    for net,cls in style['net_classes'].items():
        if net not in d['nets']:continue
        group=style['classes'][cls]
        for layer,w in group['width_mm_by_layer'].items():
            d['rules'].append({'id':'STYLE:'+net+':'+layer,'net':net,'layer':layer,'region':'NORMAL','field':'track_width_mm','limits':{'min':w,'max':w,'opt':w},'reviewed':True,'source':style['source']})
        d['rules'].append({'id':'STYLE_CLEARANCE:'+net,'net':net,'region':'NORMAL','field':'clearance_mm','limits':{'min':group['clearance_mm']},'reviewed':True,'source':style['source']})
    return resolve(d)
