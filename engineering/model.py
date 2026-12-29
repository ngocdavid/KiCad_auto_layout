"""Conservative shared board view, using the V3.3 exact routing parser.
No write backend; back-side/custom pad geometry and zone fill freshness are not inferred.
"""
from pathlib import Path
import math
from routing_quality.board import load_board,parse,children,child,scalar,point,nm,Quoted,netname

def model(path):
    path=Path(path); raw=path.read_bytes(); root=parse(raw.decode('utf-8-sig')); board=load_board(path,_snapshot=(raw,root))
    import hashlib
    if hashlib.sha256(path.read_bytes()).hexdigest()!=board['sha256']:raise ValueError('PCB changed while reading')
    nets={n[1]:n[2] for n in children(root,'net')}; pads=[]; zones=[]; outlines=[]
    for f in children(root,'footprint'):
        ref=next((p[2] for p in children(f,'property') if len(p)>2 and p[1]=='Reference'),None)
        if ref is None:ref=next((p[2] for p in children(f,'fp_text') if len(p)>2 and p[1]=='reference'),None)
        at=child(f,'at'); angle=math.radians(float(at[3]) if len(at)>3 else 0); x,y=point(f,'at'); layer=scalar(f,'layer')
        for p in children(f,'pad'):
            n=child(p,'net',False); net='' if n is None else (str(n[1]) if isinstance(n[1],Quoted) else nets.get(n[1],n[2] if len(n)>2 else ''))
            px,py=point(p,'at'); center=None if layer!='F.Cu' else (round(x+px*math.cos(angle)+py*math.sin(angle)),round(y-px*math.sin(angle)+py*math.cos(angle)))
            pads.append({'ref':ref,'pin':p[1],'net':net,'footprint':f[1],'layer':layer,'center_nm':center,'shape':p[3],'type':p[2],'layers':child(p,'layers')[1:]})
    for z in children(root,'zone'):
        name=scalar(z,'net_name',False) or netname(z,nets)
        for fp in children(z,'filled_polygon'):
            layer=scalar(fp,'layer',False); pts=child(fp,'pts',False)
            if pts is None or layer not in board['layers']:continue
            poly=[(nm(p[1]),nm(p[2])) for p in children(pts,'xy')]
            if len(poly)>=3:zones.append({'net':name,'layer':layer,'polygon_nm':poly})
    for q in root[1:]:
        if isinstance(q,list) and q and q[0].startswith('gr_') and scalar(q,'layer',False)=='Edge.Cuts':
            outlines.append({'kind':q[0],'raw':q})
    setup=child(root,'setup',False); stack=child(setup,'stackup',False) if setup else None
    board.update(pad_records=pads,filled_polygons=zones,outline=outlines,stackup_raw=stack,backend='sexpr',capabilities={'routing':True,'front_pad_centers':True,'serialized_fills':True,'fill_freshness':False,'native_connectivity':False,'back_pad_centers':False})
    return board

def bga_screen(b,spec):
    """Explicit BGA pin assignment; no guessing from pad count or footprint name."""
    if not spec.get('source') or spec.get('package_type')!='BGA':raise ValueError('Datasheet-confirmed BGA package required')
    if not isinstance(spec.get('required_pins'),dict) or not spec['required_pins'] or not all(isinstance(n,str) and n for n in spec['required_pins'].values()):raise ValueError('Explicit nonempty BGA required pin/net mapping required')
    if set(spec['required_pins'])&set(spec.get('excluded_pins',[])):raise ValueError('BGA required/excluded pins overlap')
    pads=[p for p in b['pad_records'] if p['ref']==spec['ref']]; out=[]
    for pin,net in spec['required_pins'].items():
        matches=[p for p in pads if p['pin']==pin]
        if len(matches)!=1 or matches[0]['center_nm'] is None or matches[0]['shape']=='custom':
            out.append({'pin':pin,'status':'UNKNOWN','reason':'Missing/ambiguous/unsupported pad'});continue
        p=matches[0]
        if p['net']!=net:out.append({'pin':pin,'status':'FAIL','reason':'Pad net differs from declared assignment'});continue
        c=tuple(p['center_nm']); ids=[]
        for o in b['objects'].values():
            if o['net']!=net:continue
            if o['kind']=='via' and c==o['at'] and 'F.Cu' in o['span']:ids.append(o['id'])
            elif o['kind']=='segment' and o['layer']=='F.Cu' and c in (o['start'],o['end']):ids.append(o['id'])
        out.append({'pin':pin,'status':'CENTER_CONTACT_OBSERVED' if ids else 'REVIEW','objects':ids})
    expected=set(spec['required_pins'])|set(spec.get('excluded_pins',[])); actual={p['pin'] for p in pads}
    return {'status':'FAIL' if any(p['status']=='FAIL' for p in out) or expected-actual else 'UNKNOWN' if actual-expected else 'REVIEW','pins':out,'undeclared_pins':sorted(actual-expected),'declared_missing_pins':sorted(expected-actual),'limitations':'Center contact only; pad edge, planes, NC, actual escape, pitch, and HDI reliability need independent review.'}

def point_inside(p,poly):
    # Boundary treated as uncertain/outside; winding parity for simple polygons only.
    x,y=p; inside=False
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if (b[0]-a[0])*(y-a[1])==(b[1]-a[1])*(x-a[0]) and min(a[0],b[0])<=x<=max(a[0],b[0]) and min(a[1],b[1])<=y<=max(a[1],b[1]):return False
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:inside=not inside
    return inside

def plane_screen(b,spec):
    """Sample actual serialized fills along trace centerline; never proof of coverage."""
    from engineering.core import positive
    step=positive(spec['sample_step_mm'])*1e6; mapping=spec['reference_layers']; gnd=spec['reference_net']; result=[]
    wanted=spec['signal_nets']
    if not isinstance(wanted,list) or not wanted or not set(wanted)<={o['net'] for o in b['objects'].values() if o['kind']!='via'}:return {'status':'UNKNOWN','reason':'Declared signal nets missing from track inventory','segments':[]}
    for o in b['objects'].values():
        if o['net'] not in spec['signal_nets'] or o['kind']=='via':continue
        l=mapping.get(o['layer']); polys=[p['polygon_nm'] for p in b['filled_polygons'] if p['net']==gnd and p['layer']==l]
        if not polys or o['kind']!='segment':result.append({'uuid':o['id'],'status':'UNKNOWN','reason':'Missing fill or unsupported arc'});continue
        a,c=o['start'],o['end']; n=max(1,math.ceil(math.dist(a,c)/step))
        if n>100000:raise ValueError('Plane sample budget exceeded')
        gaps=[]
        for i in range(n+1):
            p=(a[0]+(c[0]-a[0])*i/n,a[1]+(c[1]-a[1])*i/n)
            if not any(point_inside(p,poly) for poly in polys):gaps.append([p[0]/1e6,p[1]/1e6])
        result.append({'uuid':o['id'],'status':'REVIEW' if gaps else 'CENTERLINE_SAMPLES_COVERED','sample_count':n+1,'gap_sample_count':len(gaps),'first_gap_samples_mm':gaps[:20]})
    return {'status':'REVIEW' if result else 'UNKNOWN','segments':result,'limitations':'Serialized fill may be stale; finite centerline samples may miss gaps/holes; no corridor, return current, or electrical connectivity proof. Refill and validate natively.'}
