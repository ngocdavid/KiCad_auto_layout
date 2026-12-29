"""Parse once per read; preserve uncertainty and original UUIDs. No board writes."""
import math
from pathlib import Path
from routing_quality.board import parse, load_board, children, child, scalar, point, netname, nm, sha_bytes, digest

def read(path):
    path=Path(path).resolve(); raw=path.read_bytes(); root=parse(raw.decode('utf-8-sig'))
    b=load_board(path, _snapshot=(raw,root))
    nets={n[1]:n[2] for n in children(root,'net')}
    footprints=[]; pads=[]; outlines=[]; unsupported=[]; zones=[]; via_raw={}; stackup=child(child(root,"setup",False) or [],"stackup",False)
    for f in children(root,'footprint'):
        ref=next((p[2] for p in children(f,'property') if len(p)>2 and p[1]=='Reference'),None)
        if ref is None:ref=next((p[2] for p in children(f,'fp_text') if len(p)>2 and p[1]=='reference'),None)
        at=child(f,'at'); x,y=point(f,'at'); layer=scalar(f,'layer'); a=math.radians(float(at[3]) if len(at)>3 else 0)
        footprints.append({'ref':ref,'position_nm':[x,y],'layer':layer,'angle_deg':math.degrees(a),'courtyard_status':'NATIVE_REVIEW_REQUIRED','uuid':scalar(f,'uuid',False) or scalar(f,'tstamp',False),'courtyard_raw':[q for q in f[1:] if isinstance(q,list) and q and q[0].startswith('fp_') and scalar(q,'layer',False) in ('F.CrtYd','B.CrtYd')]})
        for p in children(f,'pad'):
            px,py=point(p,'at'); size=point(p,'size'); pn=child(p,'net',False)
            net='' if not pn else netname(p,nets) if len(pn)==2 else str(pn[2])
            if pn and len(pn)==3 and str(pn[1]) in nets and nets[str(pn[1])]!=net:raise ValueError('Pad net name/table mismatch')
            raw_layers=child(p,'layers')[1:]; layers=b['layers'] if '*.Cu' in raw_layers else [l for l in b['layers'] if l in raw_layers or ('F&B.Cu' in raw_layers and l in ('F.Cu','B.Cu'))]
            center=None if layer!='F.Cu' else [round(x+px*math.cos(a)+py*math.sin(a)),round(y-px*math.sin(a)+py*math.cos(a))]
            flags=[]
            if center is None:flags.append('BACKSIDE_TRANSFORM_UNVERIFIED')
            if p[3]=='custom' or children(p,'padstack') or children(p,'offset') or children(p,'primitives'):flags.append('PAD_GEOMETRY_UNSUPPORTED')
            if any(k<=0 for k in size):flags.append('INVALID_SIZE')
            pads.append({'ref':ref,'pin':p[1],'net':net,'layers':layers,'center_nm':center,'local_at_nm':[px,py],'size_nm':list(size),'shape':p[3],'type':p[2],'flags':flags,'uuid':scalar(p,'uuid',False) or scalar(p,'tstamp',False),'raw_layers':raw_layers,'drill_raw':child(p,'drill',False),'padstack_raw':child(p,'padstack',False),'geometry_raw':p})
            unsupported.extend(flags)
    for q in root[1:]:
        if isinstance(q,list) and q:
            if q[0].startswith('gr_') and scalar(q,'layer',False)=='Edge.Cuts':outlines.append(q)
            elif q[0]=='zone':zones.append({'definition_sha256':digest([x for x in q if not (isinstance(x,list) and x and x[0] in ('filled_polygon','fill_segments'))]),'raw':q,'fill_freshness':'UNKNOWN'})
            elif q[0]=='via':via_raw[scalar(q,'uuid',False) or scalar(q,'tstamp',False)]=q
    if sha_bytes(path.read_bytes())!=b['sha256']:raise ValueError('Board changed during read')
    b.update(footprints=footprints,pad_records=pads,outline=outlines,unsupported=sorted(set(unsupported)),backend='sexpr',zone_records=zones,via_raw=via_raw,stackup_raw=stackup,capabilities={'track_inventory':True,'native_connectivity':False,'courtyard':False,'exact_pad_geometry':False,'zone_connectivity':False,'routing_input':False})
    return b

def arc_length(a,m,b):
    # Coordinates in nm. Translate to origin before circumcenter computation.
    ux,uy=m[0]-a[0],m[1]-a[1]; vx,vy=b[0]-a[0],b[1]-a[1]
    cross=ux*vy-uy*vx
    if not cross:raise ValueError('Degenerate arc')
    u2=ux*ux+uy*uy; v2=vx*vx+vy*vy
    cx=(u2*vy-v2*uy)/(2*cross); cy=(ux*v2-vx*u2)/(2*cross)
    start=math.atan2(-cy,-cx); mid=math.atan2(uy-cy,ux-cx); end=math.atan2(vy-cy,vx-cx)
    sweep=(end-start)%math.tau; via=(mid-start)%math.tau
    if via>sweep:sweep=math.tau-sweep
    length=math.hypot(cx,cy)*sweep
    if not math.isfinite(length) or length<=0:raise ValueError('Invalid arc length')
    return length

def metrics(b):
    total=0; counts={'segment':0,'arc':0,'via':0}; unknown=[]
    for o in b['objects'].values():
        k=o['kind'];counts[k]+=1
        if k=='via':continue
        try:total+=math.dist(o['start'],o['end']) if k=='segment' else arc_length(o['start'],o['mid'],o['end'])
        except ValueError:unknown.append(o['id'])
    return {'board':b['source'],'source_sha256':b['sha256'],'backend':'sexpr','status':'UNKNOWN' if unknown else 'READ_VALIDATED','track_length_mm':None if unknown else round(total/1e6,3),'track_segments':counts['segment']+counts['arc'],'straight_tracks':counts['segment'],'arcs':counts['arc'],'vias':counts['via'],'unknown_arcs':unknown,'caveat':'Inventory and centerline length only; native parity and DRC required.'}

def geometry(b):
    rows=[]; unknown=list(b['unsupported'])
    for o in b['objects'].values():
        r=dict(o)
        if o['kind']=='via':
            i,j=sorted(b['layers'].index(l) for l in o['span']);r['span_layers']=b['layers'][i:j+1]
            r['raw']=b['via_raw'][o['id']]
            if o['complex']:unknown.append('VIA_PADSTACK_UNSUPPORTED')
        rows.append(r)
    return {'schema':'kicad-headless-inventory-v37-preview','source_board':b['source'],'source_sha256':b['sha256'],'backend':'sexpr','status':'READ_PARTIAL' if unknown else 'READ_VALIDATED','layers':b['layers'],'footprints':b['footprints'],'pads':b['pad_records'],'routing_objects':rows,'outline_raw':b['outline'],'zone_count':b['zones'],'zone_records':b['zone_records'],'stackup_raw':b['stackup_raw'],'fixed_sha256':b['fixed_sha256'],'zone_fill_sha256':b['zone_fill_sha256'],'unsupported':sorted(set(unknown)),'capabilities':b['capabilities'],'routing_input_allowed':False,'limitations':['No exact pad or courtyard geometry','No copper connectivity or zone fill freshness','No native DRC replacement','Never use as route.py input']}
