"""Explicit-input engineering checks. No inferred numerical limits or fabricated PASS."""
import math, cmath, collections, xml.etree.ElementTree as ET
from routing_quality.board import load_board, nm

def has_unresolved(item):
    """Recursive: a nested unknown or failure must not be hidden by a parent REVIEW."""
    if isinstance(item,dict):return item.get('status') in ('FAIL','UNKNOWN','BLOCKED') or any(has_unresolved(v) for k,v in item.items() if k!='status')
    if isinstance(item,list):return any(has_unresolved(v) for v in item)
    return False

PROFILE_FIELDS={'schema','source','reviewed','reviewer','notes','rails','paths','timing_groups','topology','bga','decoupling','stackup','via_span','via_cluster','edge','stitching','return_transition','plane_screen'}
def validate_profile_keys(p):
    if not isinstance(p,dict) or p.get('schema')!='engineering-profile-3.4':raise ValueError('Wrong engineering profile schema')
    if set(p)-PROFILE_FIELDS:raise ValueError('Unsupported engineering profile fields: '+', '.join(sorted(set(p)-PROFILE_FIELDS)))

def positive(x, zero=False):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or x<0 or (not zero and x==0):
        raise ValueError('Expected finite positive number')
    return x

def pdn(rail):
    dv=positive(rail['allowable_droop_v']); di=positive(rail['step_a']); z=dv/di
    out={'target_ohm':z,'ideal_capacitance_f':di*positive(rail['hold_s'])/dv if 'hold_s' in rail else None,'status':'ESTIMATE_ONLY'}
    if 'branches' not in rail or 'frequencies_hz' not in rail: return out
    branches=rail['branches']; freqs=rail['frequencies_hz']
    if not branches or not freqs: raise ValueError('Empty PDN model')
    result=[]
    for f in freqs:
        w=2*math.pi*positive(f); y=0j
        for b in branches:
            r=positive(b['r_ohm']); l=positive(b['l_h'],True)
            x=w*l
            if 'c_f' in b: x-=1/(w*positive(b['c_f']))
            y+=1/complex(r,x)
        mag=abs(1/y); result.append({'hz':f,'ohm':mag,'above_target':mag>z})
    limit_kind=rail.get('limit_kind','screening')
    if limit_kind not in ('screening','hard'):raise ValueError('Unknown limit kind')
    out.update(samples=result,peak_sample_ohm=max(i['ohm'] for i in result),status=('FAIL' if limit_kind=='hard' else 'REVIEW') if any(i['above_target'] for i in result) else 'MODEL_SAMPLES_BELOW_TARGET',limitations='Parallel series RLC branches only; no distributed plane/package/VRM unless explicitly modeled; sampled frequencies do not prove broadband compliance.')
    return out

def netlist(path):
    root=ET.parse(path).getroot(); pins={}; seen_nets=set()
    if root.tag!='export' or root.find('nets') is None: raise ValueError('Expected KiCad XML export')
    for n in root.findall('./nets/net'):
        name=n.get('name')
        if not name or name in seen_nets: raise ValueError('Unnamed/duplicate net')
        seen_nets.add(name)
        for p in n.findall('node'):
            k=(p.get('ref'),p.get('pin'))
            if not all(k) or k in pins: raise ValueError('Invalid/duplicate pin')
            pins[k]=name
    return pins

def topology(pins, checks):
    results=[]
    for c in checks:
        a=tuple(c['pin_a']); relation=c['relation']
        if len(a)!=2 or relation not in ('same_net','different_net','net_equals'): raise ValueError('Invalid topology assertion')
        b=tuple(c['pin_b']) if relation!='net_equals' else None
        if b is not None and len(b)!=2:raise ValueError('Invalid pin_b')
        x,y=pins.get(a),pins.get(b) if b is not None else c['net']
        if relation=='net_equals' and (not isinstance(y,str) or not y):raise ValueError('Expected net name')
        status='UNKNOWN' if x is None or y is None else 'PASS' if (x==y)==(relation!='different_net') else 'FAIL'
        results.append({'id':c['id'],'status':status,'pin_a':a,'pin_b':b,'net_a':x,'net_b':y,'relation':relation})
    return results

def endpoint(x):
    return (nm(x['x_mm']),nm(x['y_mm']),x['layer'])

def path_delay(board, spec):
    """Exact endpoint graph of straight tracks; no implicit pad/zone connectivity.
    Branches allowed if unique simple route; cycles on relevant component rejected conservatively.
    Via transitions require explicit layer-pair delays; unsupported arcs/padstack => UNKNOWN.
    """
    graph=collections.defaultdict(list); net=spec['net']; rates=spec['ps_per_mm']; transitions=spec.get('via_ps',{})
    a,b=endpoint(spec['start']),endpoint(spec['end'])
    if a==b or a[2] not in board['layers'] or b[2] not in board['layers']: raise ValueError('Invalid endpoints')
    def edge(u,v,w,uid):
        graph[u].append((v,w,uid));graph[v].append((u,w,uid))
    objs=[o for o in board['objects'].values() if o['net']==net]
    # A centerline junction inside a track or overlapping tracks can change the
    # real topology. Refuse to assign a unique route instead of summing the net.
    from engineering.checks import intersects,on_segment
    segs=[o for o in objs if o['kind']=='segment']
    if len(segs)>2000:return {'status':'UNKNOWN','reason':'Endpoint intersection analysis budget exceeded'}
    for i,o in enumerate(segs):
        for q in segs[i+1:]:
            if q['layer']!=o['layer']:continue
            a0,b0=o['start'],o['end'];c0,d0=q['start'],q['end'];shared={a0,b0}&{c0,d0}
            if intersects(a0,b0,c0,d0) and (len(shared)!=1 or any(on_segment(a0,b0,v) for v in (c0,d0) if v not in shared) or any(on_segment(c0,d0,v) for v in (a0,b0) if v not in shared)):
                return {'status':'UNKNOWN','reason':'Overlapping/interior track junction not represented by endpoint graph'}
    for v in (q for q in objs if q['kind']=='via'):
        lo,hi=sorted(board['layers'].index(l) for l in v['span']); span=board['layers'][lo:hi+1]
        if any(s['layer'] in span and v['at'] not in (s['start'],s['end']) and on_segment(s['start'],s['end'],v['at']) for s in segs):return {'status':'UNKNOWN','reason':'Via contacts interior track junction'}
    for o in objs:
        if o['kind']=='arc' or o.get('complex'): return {'status':'UNKNOWN','reason':'Unsupported arc or complex via on net'}
        if o['kind']=='segment':
            layer=o['layer']; rate=rates.get(layer)
            w=None if rate is None else math.dist(o['start'],o['end'])/1e6*positive(rate)
            edge((*o['start'],layer),(*o['end'],layer),w,o['id'])
        elif o['kind']=='via':
            # One via node avoids artificial cycles from all-pairs layer edges. Only two used layers supported.
            lo,hi=sorted(board['layers'].index(l) for l in o['span']); span=board['layers'][lo:hi+1]
            used={s['layer'] for s in objs if s['kind']=='segment' and s['layer'] in span and o['at'] in (s['start'],s['end'])}
            used.update(q[2] for q in (a,b) if q[:2]==o['at'] and q[2] in span)
            if len(used)>2:return {'status':'UNKNOWN','reason':'Multi-branch via requires detailed model'}
            if len(used)==2:
                l1,l2=sorted(used); v=transitions.get('|'.join((l1,l2)))
                edge((*o['at'],l1),(*o['at'],l2),None if v is None else positive(v,True),o['id'])
    # Refuse ambiguous topology, including any cycles in connected component.
    seen={a:None}; parent_edge={}; queue=collections.deque([a]); cycle=False
    while queue:
        u=queue.popleft()
        for v,w,uid in graph[u]:
            if v==seen[u] and parent_edge.get(u)==uid:continue
            if v in seen:cycle=True;continue
            seen[v]=u;parent_edge[v]=uid;queue.append(v)
    if cycle or b not in seen:return {'status':'UNKNOWN','reason':'Cyclic or disconnected endpoint graph; pad/zone/branch geometry may need native connectivity'}
    path=[]; total=0; u=b
    while u!=a:
        v=seen[u]; uid=parent_edge[u]; w=next(w for q,w,i in graph[u] if q==v and i==uid)
        if w is None:return {'status':'UNKNOWN','reason':'Missing layer or via delay model'}
        total+=w;path.append(uid);u=v
    pkg=spec.get('package_delay_ps')
    if pkg is None:return {'status':'UNKNOWN','pcb_delay_ps':total,'reason':'Package delay not supplied (explicit zero permitted)'}
    return {'status':'ESTIMATE_ONLY','delay_ps':total+positive(pkg,True),'pcb_delay_ps':total,'path_uuids':path[::-1]}

def transfer_screen(board,spec):
    """Proximity only, not proof of filled copper/reference continuity."""
    maxd=positive(spec['max_distance_mm']); refs=spec['reference_layers']; ground=spec['ground_net']; results=[]
    objs=list(board['objects'].values()); layers=board['layers']
    wanted=spec['signal_nets']
    if not isinstance(wanted,list) or not wanted or not set(wanted)<={o['net'] for o in objs}:return [{'status':'UNKNOWN','reason':'Declared signal nets missing from routing inventory'}]
    for v in objs:
        if v['kind']!='via' or v['net'] not in spec['signal_nets']:continue
        if v.get('complex'):
            results.append({'via':v['id'],'status':'UNKNOWN','reason':'Complex padstack'});continue
        lo,hi=sorted(layers.index(l) for l in v['span']); used={s['layer'] for s in objs if s['kind'] in ('segment','arc') and s['net']==v['net'] and s['layer'] in layers[lo:hi+1] and v['at'] in (s['start'],s['end'])}
        if len(used)<2 or any(l not in refs or refs[l] not in layers for l in used):
            results.append({'via':v['id'],'status':'UNKNOWN','reason':'Missing actual transition/reference mapping'});continue
        planes={refs[l] for l in used}
        if len(planes)==1:
            results.append({'via':v['id'],'status':'SAME_DECLARED_REFERENCE','reference_layers':sorted(planes)});continue
        ds=[]
        for g in objs:
            if g['kind']!='via' or g['net']!=ground or g.get('complex'):continue
            gl,gh=sorted(layers.index(l) for l in g['span'])
            if all(gl<=layers.index(l)<=gh for l in planes):ds.append(math.dist(v['at'],g['at'])/1e6)
        results.append({'via':v['id'],'status':'REVIEW' if not ds or min(ds)>maxd else 'PROXIMITY_OK','nearest_mm':min(ds) if ds else None,'reference_layers':sorted(planes)})
    return results
