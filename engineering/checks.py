"""Additional conservative geometry screens. All limits are project-specific.
A clear screen is not a native connectivity, electromagnetic or thermal proof.
"""
import math
from collections import defaultdict
from engineering.core import positive
from engineering.model import point_inside
from routing_quality.board import children,child,scalar,point,nm


def pad(b, refpin):
    if len(refpin)!=2:raise ValueError('Expected [reference, pin]')
    ps=[p for p in b['pad_records'] if (p['ref'],p['pin'])==tuple(refpin)]
    return ps[0] if len(ps)==1 else None


def decoupling_screen(b,spec):
    """Explicit rail/return pin pairs, no global nearest-cap assignment."""
    pins=[pad(b,spec[k]) for k in ('ic_power','ic_return','cap_power','cap_return')]
    if any(p is None or p['center_nm'] is None or p['shape']=='custom' for p in pins):return {'status':'UNKNOWN','reason':'Missing or unsupported pad center'}
    ip,ig,cp,cg=pins
    if not ip['net'] or not ig['net'] or ip['net']!=cp['net'] or ig['net']!=cg['net'] or ip['net']==ig['net']:
        return {'status':'FAIL','reason':'Declared capacitor not connected across actual IC rail and return nets','nets':[p['net'] for p in pins]}
    d1=math.dist(ip['center_nm'],cp['center_nm'])/1e6; d2=math.dist(ig['center_nm'],cg['center_nm'])/1e6
    lim=positive(spec['max_pad_distance_mm']);
    out={'status':'REVIEW' if max(d1,d2)>lim else 'PAD_PROXIMITY_WITHIN_TARGET','power_pad_distance_mm':d1,'return_pad_distance_mm':d2,'target_mm':lim,'rail':ip['net'],'return_net':ig['net']}
    if 'max_via_distance_mm' in spec:
        vlim=positive(spec['max_via_distance_mm']); via_results=[]
        for p in (cp,cg):
            distances=[math.dist(p['center_nm'],v['at'])/1e6 for v in b['objects'].values() if v['kind']=='via' and v['net']==p['net'] and 'F.Cu' in v['span']]
            via_results.append({'pin':[p['ref'],p['pin']],'nearest_mm':min(distances) if distances else None,'status':'REVIEW' if not distances or min(distances)>vlim else 'PROXIMITY_OK'})
        out['via_proximity']=via_results
        if any(x['status']=='REVIEW' for x in via_results):out['status']='REVIEW'
    out['limitations']='Distances do not establish copper path, loop inductance or capacitor effectiveness; verify actual power/ground topology and PDN.'
    return out


def stackup_screen(b,spec):
    """Validate declared copper order and serialized thickness; explicit targets only."""
    if not spec.get('source'):raise ValueError('Fabrication stackup source required')
    expected=spec['copper_layers']
    if expected!=b['layers']:return {'status':'FAIL','reason':'Physical layer table differs from reviewed order','actual':b['layers'],'expected':expected}
    if b['stackup_raw'] is None:return {'status':'UNKNOWN','reason':'No serialized physical stackup'}
    stack=children(b['stackup_raw'],'layer'); rows=[]; copper=[]; sum_t=0; missing=[]
    for l in stack:
        if len(l)<2:raise ValueError('Invalid stackup layer')
        name=l[1]; typ=scalar(l,'type',False); thickness=children(l,'thickness'); vals=[positive(float(x[1])) for x in thickness if len(x)==2]
        if typ=='copper' or name in b['layers']:copper.append(name); physical=True
        else:physical=name.lower().startswith('dielectric') or typ in ('core','prepreg')
        if physical:
            if not vals:missing.append(name)
            sum_t+=sum(vals)
        rows.append({'name':name,'type':typ,'thickness_mm':sum(vals) if vals else None,'epsilon_r':[float(x[1]) for x in children(l,'epsilon_r') if len(x)==2]})
    if copper!=expected:return {'status':'FAIL','reason':'Serialized copper order differs','actual':copper,'expected':expected}
    if missing:return {'status':'UNKNOWN','reason':'Physical layer thickness missing','layers':missing,'rows':rows}
    out={'status':'STACKUP_GEOMETRY_REVIEW','layers':rows,'copper_dielectric_total_mm':sum_t}
    if 'copper_dielectric_total_mm' in spec:
        t=positive(spec['copper_dielectric_total_mm']); tol=positive(spec['thickness_tolerance_mm'],True)
        out.update(target_mm=t,tolerance_mm=tol,status='FAIL' if abs(sum_t-t)>tol+1e-9 else 'THICKNESS_WITHIN_TARGET')
    out['limitations']='Serialized dimensions only; material, Dk/Df, impedance, plating and fabrication tolerances still require supplier evidence.'
    return out


def via_span_screen(b,spec):
    """Explicit vertical stack coordinates; geometry and quarter-wave stub estimate."""
    z=spec['layer_z_mm']; layers=b['layers']
    if set(z)!=set(layers):raise ValueError('Layer z positions required for every copper layer')
    zs=[positive(z[l],True) for l in layers]
    if any(x>=y for x,y in zip(zs,zs[1:])):raise ValueError('Layer z positions must increase in physical order')
    er=positive(spec['er_eff']) if 'er_eff' in spec else None
    limit=positive(spec['max_microvia_aspect_ratio']) if 'max_microvia_aspect_ratio' in spec else None
    wanted=spec.get('signal_nets',[]); data=[]
    if not isinstance(wanted,list) or not set(wanted)<={o['net'] for o in b['objects'].values()}:return {'status':'UNKNOWN','reason':'Declared signal nets missing from inventory'}
    for v in b['objects'].values():
        if v['kind']!='via' or (v['net'] not in wanted and v['via_type']!='micro'):continue
        if v.get('complex'):data.append({'uuid':v['id'],'status':'UNKNOWN','reason':'Complex padstack'});continue
        lo,hi=sorted(layers.index(l) for l in v['span']); span=layers[lo:hi+1]; out={'uuid':v['id'],'net':v['net'],'barrel_length_mm':zs[hi]-zs[lo],'status':'ESTIMATE_ONLY'}
        if v['via_type']=='micro' and limit is not None:
            ratio=(zs[hi]-zs[lo])/(v['drill']/1e6);out.update(aspect_ratio=ratio,aspect_ratio_limit=limit)
            if ratio>limit:out['status']='FAIL'
        if v['net'] in wanted:
            used={s['layer'] for s in b['objects'].values() if s['kind'] in ('segment','arc') and s['net']==v['net'] and s['layer'] in span and v['at'] in (s['start'],s['end'])}
            if len(used)<2:out.update(status='UNKNOWN',reason='Cannot infer barrel use from exact track endpoints; pad/plane contact needs native connectivity')
            else:
                u=sorted(z[l] for l in used); stubs=[u[0]-zs[lo],zs[hi]-u[-1]]; long=max(stubs)
                out.update(used_layers=sorted(used),unused_barrel_mm=stubs,max_stub_mm=long)
                if long>0 and er:out['quarter_wave_estimate_ghz']=299.792458/(4*long*math.sqrt(er))
        data.append(out)
    return {'status':'REVIEW','vias':data,'limitations':'Explicit layer z model; barrel attachment inferred only from exact endpoints. Padstack, launch discontinuities and actual stub response need native/field analysis.'}


def via_cluster_screen(b,spec):
    """Proximity clusters only, not proof of a cut plane."""
    lim=positive(spec['distance_mm'])*1e6; refs=spec['reference_layers']; gnd=spec['ground_net']; layers=b['layers']
    if not refs or not set(refs)<=set(layers):raise ValueError('Explicit reference planes required')
    vias=[v for v in b['objects'].values() if v['kind']=='via' and v['net'] and v['net']!=gnd]
    # Spatial buckets avoid quadratic all-board comparisons.
    results=[]
    for layer in refs:
        li=layers.index(layer); cells=defaultdict(list)
        for v in vias:
            lo,hi=sorted(layers.index(l) for l in v['span'])
            if not lo<=li<=hi:continue
            x,y=v['at']; key=(math.floor(x/lim),math.floor(y/lim))
            for dx in (-1,0,1):
                for dy in (-1,0,1):
                    for w in cells[(key[0]+dx,key[1]+dy)]:
                        d=math.dist(v['at'],w['at'])
                        if d<=lim:
                            if len(results)>=100000:raise ValueError('Via cluster result budget exceeded')
                            results.append({'layer':layer,'vias':[v['id'],w['id']],'center_distance_mm':d/1e6,'status':'REVIEW'})
            cells[key].append(v)
    return {'status':'REVIEW','close_pairs':results,'limitations':'No actual anti-pad shape/clearance or plane connectivity proof. Verify serialized fills and native clearance; proximity alone is not an error.'}


def outline_polygon(b):
    """Single closed simple outline (rect, polygon or exact connected line loop).
    Multiple loops/cutouts/arcs are unsupported, not replaced by bounding box.
    """
    o=b['outline']
    if len(o)==1:
        q=o[0]['raw']
        if o[0]['kind']=='gr_rect':
            a,c=point(q,'start'),point(q,'end');x1,x2=sorted((a[0],c[0]));y1,y2=sorted((a[1],c[1]));return [(x1,y1),(x2,y1),(x2,y2),(x1,y2)] if x1<x2 and y1<y2 else None
        if o[0]['kind']=='gr_poly':return [(nm(x[1]),nm(x[2])) for x in children(child(q,'pts'),'xy')]
    if not o or any(x['kind']!='gr_line' for x in o):return None
    graph=defaultdict(list)
    for x in o:
        a,c=point(x['raw'],'start'),point(x['raw'],'end')
        if a==c or c in graph[a]:return None
        graph[a].append(c);graph[c].append(a)
    if any(len(v)!=2 for v in graph.values()) or len(graph)<3:return None
    a=next(iter(graph)); poly=[a]; p=a; n=graph[a][0]
    while n!=a:
        if n in poly:return None
        poly.append(n);p,n=n,next(q for q in graph[n] if q!=p)
    return poly if len(poly)==len(graph) else None


def point_segment_distance(p,a,b):
    vx,vy=b[0]-a[0],b[1]-a[1];length=vx*vx+vy*vy
    if not length:return math.dist(p,a)
    t=min(1,max(0,((p[0]-a[0])*vx+(p[1]-a[1])*vy)/length));return math.dist(p,(a[0]+t*vx,a[1]+t*vy))


def orientation(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def on_segment(a,b,p):return orientation(a,b,p)==0 and all(min(a[i],b[i])<=p[i]<=max(a[i],b[i]) for i in (0,1))
def intersects(a,b,c,d):
    x,y,z,w=orientation(a,b,c),orientation(a,b,d),orientation(c,d,a),orientation(c,d,b)
    return ((x>0>y or y>0>x) and (z>0>w or w>0>z)) or any((on_segment(a,b,c),on_segment(a,b,d),on_segment(c,d,a),on_segment(c,d,b)))

def segment_distance(a,b,c,d):
    if intersects(a,b,c,d):return 0
    return min(point_segment_distance(a,c,d),point_segment_distance(b,c,d),point_segment_distance(c,a,b),point_segment_distance(d,a,b))


def simple_outline(b):
    p=outline_polygon(b)
    if p and p[0]==p[-1]:p=p[:-1]
    if not p or len(p)<3 or len(p)!=len(set(p)):return None
    edges=list(zip(p,p[1:]+p[:1]))
    if any(intersects(a,c,d,e) for i,(a,c) in enumerate(edges) for j,(d,e) in enumerate(edges) if j>i and j not in (i+1,) and not(i==0 and j==len(edges)-1)):return None
    return p


def edge_screen(b,spec):
    poly=simple_outline(b)
    if not poly:return {'status':'UNKNOWN','reason':'Outline contains unsupported arcs/multiple loops or invalid polygon; do not use bounding box'}
    lim=positive(spec['target_mm']); wanted=set(spec['signal_nets']); out=[]
    if not wanted or not wanted<={o['net'] for o in b['objects'].values() if o['kind']!='via'}:return {'status':'UNKNOWN','reason':'Declared signal nets missing from track inventory'}
    for o in b['objects'].values():
        if o['net'] not in wanted or o['kind']=='via':continue
        if o['kind']!='segment':out.append({'uuid':o['id'],'status':'UNKNOWN','reason':'Arc geometry unsupported'});continue
        a,c=o['start'],o['end']; gap=min(segment_distance(a,c,d,e) for d,e in zip(poly,poly[1:]+poly[:1]))/1e6-o['width']/2e6
        inside=point_inside(a,poly) and point_inside(c,poly)
        out.append({'uuid':o['id'],'status':'REVIEW' if gap<lim or not inside else 'EDGE_DISTANCE_WITHIN_TARGET','distance_mm':gap,'target_mm':lim})
    return {'status':'REVIEW' if out else 'UNKNOWN','tracks':out,'limitations':'Only straight centerline and nominal copper width against simple outline; native DRC handles actual edge constraints. EMC target is not universal.'}


def stitching_screen(b,spec):
    poly=simple_outline(b)
    if not poly:return {'status':'UNKNOWN','reason':'Unsupported board outline'}
    bounds=spec['region_mm']; x1,y1,x2,y2=map(nm,bounds); step=positive(spec['sample_step_mm'])*1e6; limit=positive(spec['nearest_via_target_mm'])*1e6
    if x1>=x2 or y1>=y2:raise ValueError('Invalid stitching region')
    nx,ny=math.floor((x2-x1)/step)+1,math.floor((y2-y1)/step)+1
    if nx*ny>10000:raise ValueError('Stitching sample budget exceeded')
    layers=spec['reference_layers']; ground=spec['ground_net']; order=b['layers']
    if len(set(layers))<2 or not set(layers)<=set(order):raise ValueError('Two or more explicit ground reference layers required')
    fills={l:[x['polygon_nm'] for x in b['filled_polygons'] if x['net']==ground and x['layer']==l] for l in layers}
    if any(not x for x in fills.values()):return {'status':'UNKNOWN','reason':'Missing serialized filled ground zones'}
    vias=[]
    for v in b['objects'].values():
        if v['kind']!='via' or v['net']!=ground or v.get('complex'):continue
        lo,hi=sorted(order.index(l) for l in v['span'])
        if all(lo<=order.index(l)<=hi for l in layers):vias.append(v['at'])
    if nx*ny*len(vias)>10_000_000:raise ValueError('Stitching distance computation budget exceeded')
    checked=0; gaps=0; examples=[]
    for i in range(nx):
        for j in range(ny):
            p=(x1+i*step,y1+j*step)
            if not point_inside(p,poly) or not all(any(point_inside(p,q) for q in fs) for fs in fills.values()):continue
            checked+=1; d=min((math.dist(p,v) for v in vias),default=math.inf)
            if d>limit:
                gaps+=1
                if len(examples)<20:examples.append({'at_mm':[p[0]/1e6,p[1]/1e6],'nearest_mm':d/1e6 if math.isfinite(d) else None})
    return {'status':'REVIEW' if checked else 'UNKNOWN','samples_inside_declared_fills':checked,'samples_beyond_target':gaps,'first_gap_samples':examples,'limitations':'Finite samples within simple outline and serialized overlapping ground fills; no hole/zone freshness/electrical continuity proof.'}
