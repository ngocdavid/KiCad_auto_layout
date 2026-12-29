"""Professional routing audit: exact widths, standard directions and conservative corner checks.
No routing mutation, no native DRC/SI/PI claim. Missing evidence stays unknown.
"""
import math, json
from collections import Counter, defaultdict
from pathlib import Path
from .board import nm, pos, digest

CATALOG=Path(__file__).with_name('catalog.json')

def read_catalog(): return json.loads(CATALOG.read_text(encoding='utf-8'))['rules']

def validate_profile(p, layers):
    if p.get('schema')!='routing-style-profile-3.3': raise ValueError('Unexpected routing profile schema')
    if p.get('reviewed') is not True or not str(p.get('reviewer','')).strip() or not str(p.get('source','')).strip():
        raise ValueError('Reviewed project-specific profile with reviewer and source required (assertion, not signature)')
    if p.get('layers')!=layers: raise ValueError('Profile copper layers do not match board')
    groups=p.get('classes'); mapping=p.get('net_classes')
    if not isinstance(groups,dict) or not groups or not isinstance(mapping,dict): raise ValueError('Explicit classes and net_classes mapping required')
    if any(not isinstance(n,str) or not n or c not in groups for n,c in mapping.items()): raise ValueError('Invalid explicit net/class mapping')
    for name,g in groups.items():
        widths=g.get('width_mm_by_layer')
        if not isinstance(widths,dict) or not widths or set(widths)-set(layers): raise ValueError('Invalid width layers for '+name)
        for w in widths.values(): pos(w)
        if 'clearance_mm' not in g: raise ValueError('Reviewed clearance required for '+name)
        pos(g['clearance_mm'])
        vias=g.get('via_palette',[])
        if not isinstance(vias,list): raise ValueError('Invalid via palette')
        seen=set()
        for v in vias:
            span=v['span']; typ=v['type']; d,h=pos(v['diameter_mm']),pos(v['drill_mm'])
            if not isinstance(span,list) or len(span)!=2 or any(l not in layers for l in span) or layers.index(span[0])>=layers.index(span[1]): raise ValueError('Invalid via span/order')
            if typ not in ('through','blind','micro') or d<=h: raise ValueError('Invalid via geometry/type')
            if typ=='through' and span!=[layers[0],layers[-1]]: raise ValueError('Through via must span full stack')
            if typ=='micro' and layers.index(span[1])-layers.index(span[0])!=1: raise ValueError('Microvia must connect adjacent layers')
            k=(typ,tuple(span))
            if k in seen: raise ValueError('Multiple nominal via sizes in same class/type/span; use scoped exceptions')
            seen.add(k)
    corridors=p.get('bus_corridors',[])
    if not isinstance(corridors,list):raise ValueError('Invalid bus corridors')
    corridor_names=set()
    for c in corridors:
        name=c.get('name'); ns=c.get('ordered_nets'); ls=c.get('layers'); rect=c.get('region_mm')
        if not isinstance(name,str) or not name.strip() or name in corridor_names or not isinstance(c.get('source'),str) or not c['source'].strip():raise ValueError('Bus corridor name/source required')
        corridor_names.add(name)
        if not isinstance(ns,list) or len(ns)<2 or len(set(ns))!=len(ns) or not set(ns)<=set(mapping):raise ValueError('Bus corridor needs explicit ordered mapped nets')
        if not isinstance(ls,list) or not ls or not set(ls)<=set(layers):raise ValueError('Bus corridor layer mismatch')
        if not isinstance(rect,list) or len(rect)!=4:raise ValueError('Bus corridor rectangle required')
        x1,y1,x2,y2=map(nm,rect)
        if x1>=x2 or y1>=y2:raise ValueError('Invalid bus corridor rectangle')
        pos(c['target_gap_mm']);pos(c['min_parallel_overlap_mm']);pos(c['tolerance_mm'])
        if pos(c['tolerance_mm'])>=pos(c['target_gap_mm']):raise ValueError('Bus gap tolerance must be smaller than target')
    exceptions=p.get('exceptions',[])
    if not isinstance(exceptions,list): raise ValueError('Invalid exceptions')
    seen=set()
    for e in exceptions:
        key=e.get('finding_key','')
        if not isinstance(key,str) or len(key)!=64 or any(c not in '0123456789abcdef' for c in key) or key in seen: raise ValueError('Invalid/duplicate exception finding_key')
        if e.get('kind','exception') not in ('exception','manual_evidence'):raise ValueError('Invalid exception kind')
        if not all(isinstance(e.get(x),str) and e[x].strip() for x in ('reason','source','reviewer')): raise ValueError('Exception requires reason/source/reviewer')
        seen.add(key)
    return {e['finding_key']:e for e in exceptions}

def mm(v): return round(v/1000000,6)
def loc(p): return [mm(v) for v in p]
def angle(v): return math.degrees(math.atan2(v[1],v[0]))
def sub(a,b): return (a[0]-b[0],a[1]-b[1])
def distance(a,b): return math.hypot(*sub(a,b))
def cross(a,b): return a[0]*b[1]-a[1]*b[0]
def dot(a,b): return a[0]*b[0]+a[1]*b[1]
def point_inside_segment(p,a,b):
    return p!=a and p!=b and cross(sub(p,a),sub(b,a))==0 and dot(sub(p,a),sub(p,b))<0

def inventory(b):
    widths=defaultdict(Counter); vias=defaultdict(Counter); metrics=defaultdict(lambda:{'segments':0,'arcs':0,'vias':0,'straight_length_mm':0.0})
    for o in b['objects'].values():
        net=o['net']; m=metrics[net]
        if o['kind']=='via':
            vias[net][(o['via_type'],*o['span'],mm(o['diameter']),mm(o['drill']))]+=1;m['vias']+=1
        else:
            widths[(net,o['layer'])][mm(o['width'])]+=1
            if o['kind']=='segment':m['segments']+=1;m['straight_length_mm']+=distance(o['start'],o['end'])/1000000
            else:m['arcs']+=1
    objects=[]
    for o in sorted(b['objects'].values(),key=lambda x:x['id']):
        row={k:o[k] for k in ('id','kind','net','locked','fingerprint')}
        if o['kind']=='via':row.update(at_mm=loc(o['at']),diameter_mm=mm(o['diameter']),drill_mm=mm(o['drill']),span=o['span'],via_type=o['via_type'])
        else:
            row.update(layer=o['layer'],start_mm=loc(o['start']),end_mm=loc(o['end']),width_mm=mm(o['width']))
            if o['kind']=='arc':row['mid_mm']=loc(o['mid'])
        objects.append(row)
    return {'schema':'routing-style-inventory-3.3','board_sha256':b['sha256'],'source':b['source'],'layers':b['layers'],
            'routing_objects':objects, 'width_histograms':[{'net':n,'layer':l,'observed_widths_mm':[{'width_mm':w,'count':c} for w,c in sorted(h.items())]} for (n,l),h in sorted(widths.items())],
            'via_histograms':[{'net':n,'observed_vias':[{'type':k[0],'span':list(k[1:3]),'diameter_mm':k[3],'drill_mm':k[4],'count':c} for k,c in sorted(h.items())]} for n,h in sorted(vias.items())],
            'net_metrics':{n:{**v,'straight_length_mm':round(v['straight_length_mm'],6)} for n,v in sorted(metrics.items())},
            'note':'Observations only. Do not infer the approved width from the most frequent value. Arcs omitted from straight length.'}

def audit(b,p):
    ex=validate_profile(p,b['layers']); objs=b['objects']; findings=[]; tested=Counter(); exclusions=Counter(); unknown=Counter(); used=set(); skipped=[]
    def add(rule,status,objects,at,measurement,detail):
        ordered=sorted(objects,key=lambda o:o['id']); ids=[o['id'] for o in ordered]
        key=digest([rule,[(o['id'],o['fingerprint']) for o in ordered],at,measurement,detail])
        f={'rule_id':rule,'status':status,'finding_key':key,'object_ids':ids,'nets':sorted(set(o['net'] for o in ordered)),
           'layers':sorted(set(l for o in ordered for l in (o['span'] if o['kind']=='via' else [o['layer']]))),
           'at_mm':loc(at) if at is not None else None,'measurement':measurement,'detail':detail}
        if key in ex:
            e=ex[key]; kind=e.get('kind','exception')
            if kind=='exception' and status in ('FAIL','REVIEW') and rule!='RQ-07' and measurement.get('length_mm')!=0:
                f['original_status']=status;f['status']='REVIEWED_EXCEPTION';f['exception']=e;used.add(key)
            elif kind=='manual_evidence' and status=='UNKNOWN' and (rule=='RQ-02' or (rule=='RQ-13' and detail.startswith('Complex via'))):
                f['original_status']=status;f['status']='MANUALLY_REVIEWED';f['manual_evidence']=e;used.add(key)
        findings.append(f)
        if status=='UNKNOWN':unknown[rule]+=1
    graph=defaultdict(list); by_netlayer=defaultdict(list); arc_points=set(); via_points=defaultdict(set); duplicates=defaultdict(list)
    for o in objs.values():
        net=o['net']; group=p['classes'].get(p['net_classes'].get(net,'')); kind=o['kind']
        at=o['at'] if kind=='via' else o['start']
        if group is None:
            add('RQ-07','UNKNOWN',[o],at,{},'No reviewed explicit net class mapping; do not guess from net name')
        else:tested['RQ-07']+=1
        if kind=='via':
            i,j=sorted(b['layers'].index(l) for l in o['span']); span=b['layers'][i:j+1]
            for l in span: via_points[(net,l)].add(o['at'])
            if o['complex']:
                add('RQ-13','UNKNOWN',[o],at,{},'Complex via padstack/drill not fully modeled')
            elif group is None:
                add('RQ-13','UNKNOWN',[o],at,{},'No approved via class')
            else:
                nom=[v for v in group.get('via_palette',[]) if v['type']==o['via_type'] and v['span']==[span[0],span[-1]]]
                if not nom: add('RQ-13','UNKNOWN',[o],at,{},'No reviewed nominal via for this type/span')
                else:
                    tested['RQ-13']+=1; v=nom[0]
                    if (o['diameter'],o['drill'])!=(pos(v['diameter_mm']),pos(v['drill_mm'])):
                        add('RQ-13','FAIL',[o],at,{'actual_mm':[mm(o['diameter']),mm(o['drill'])],'expected_mm':[v['diameter_mm'],v['drill_mm']]},'Via dimensions differ from reviewed palette')
            continue
        layer=o['layer']; a,z=o['start'],o['end']; w=o['width']; expected=group.get('width_mm_by_layer',{}).get(layer) if group else None
        if expected is None: add('RQ-06','UNKNOWN',[o],a,{},'No approved width for this net class/layer')
        else:
            tested['RQ-06']+=1
            if w!=pos(expected): add('RQ-06','FAIL',[o],a,{'actual_mm':mm(w),'expected_mm':expected},'Track/arc width differs from exact class/layer target')
        if kind=='arc':
            arc_points.update(((net,layer,a),(net,layer,z)))
            add('RQ-02','UNKNOWN',[o],a,{},'Arc tangent/radius/connection requires review; straight corner test does not cover arc')
            exclusions['arc_direction']+=1;continue
        if a==z:
            add('RQ-01','FAIL',[o],a,{'length_mm':0},'Zero-length segment');continue
        tested['RQ-01']+=1
        heading=angle(sub(z,a));err=abs(heading-round(heading/45)*45)
        if err>0.5+1e-9: add('RQ-01','FAIL',[o],a,{'heading_deg':round(heading,6),'deviation_deg':round(err,6),'tolerance_deg':0.5},'Nonstandard straight-track direction')
        for q,r in ((a,z),(z,a)):graph[(net,layer,q)].append((o,r))
        by_netlayer[(net,layer)].append(o)
        duplicates[(net,layer,tuple(sorted((a,z))),w)].append(o)
    for ds in duplicates.values():
        tested['RQ-20']+=1
        if len(ds)>1: add('RQ-20','REVIEW',ds,ds[0]['start'],{'copies':len(ds)},'Exact overlapping duplicate; confirm no design purpose')
    turns={}; bends=Counter()
    for (net,layer,q),neighbors in graph.items():
        if len(neighbors)!=2:
            exclusions['non_degree_two_vertices']+=1;continue
        if q in via_points[(net,layer)] or (net,layer,q) in arc_points:
            exclusions['via_or_arc_junction']+=1;skipped.append({'reason':'via_or_arc_junction','net':net,'layer':layer,'at_mm':loc(q),'object_ids':sorted(n[0]['id'] for n in neighbors)});continue
        if (net,layer) in b['pad_uncertain']:
            # Custom pad topology may extend outside nominal pad bounds. Do not certify bend coverage on affected net.
            add('RQ-02','UNKNOWN',[n[0] for n in neighbors],q,{},'Custom pad geometry on this net; ordinary corner classification needs review');continue
        if any(layer in pl and distance(q,c)<=r for c,r,pl in b['pads'].get(net,[])):
            exclusions['possible_pad_contact']+=1;skipped.append({'reason':'possible_pad_contact','net':net,'layer':layer,'at_mm':loc(q),'object_ids':sorted(n[0]['id'] for n in neighbors)});continue
        (a,x),(z,y)=sorted(neighbors,key=lambda n:n[0]['id']); u=sub(q,x); v=sub(y,q)
        if any(t['id'] not in (a['id'],z['id']) and point_inside_segment(q,t['start'],t['end']) for t in by_netlayer[(net,layer)]):
            exclusions['interior_branch']+=1;continue
        turn=math.degrees(math.atan2(cross(u,v),dot(u,v))); mag=abs(turn); tested['RQ-02']+=1
        if mag>0.5: bends[net]+=1
        if mag>45.5: add('RQ-02','FAIL',[a,z],q,{'turn_deg':round(mag,6),'maximum_deg':45,'tolerance_deg':0.5},'Direct right-angle, sharp bend or reversal at ordinary corner')
        turns[(net,layer,q)]=(a,z,mag)
        if a['width']!=z['width']:
            add('RQ-08','REVIEW',[a,z],q,{'widths_mm':[mm(a['width']),mm(z['width'])]},'Width transition: verify local electrical/fanout reason')
        if mag<1e-9 and cross(u,v)==0 and dot(u,v)>0 and a['width']==z['width'] and not(a['locked'] or z['locked']):
            add('RQ-05','REVIEW',[a,z],q,{},'Collinear unlocked segments; inspect topology before merging')
    # Local chamfer/jog heuristics; do not call these violations of SI.
    for o in objs.values():
        if o['kind']!='segment' or o['start']==o['end']:continue
        n,l,a,z=o['net'],o['layer'],o['start'],o['end'];t1=turns.get((n,l,a));t2=turns.get((n,l,z))
        if not t1 or not t2 or abs(t1[2]-45)>0.5 or abs(t2[2]-45)>0.5:continue
        left=next((x for x in t1[:2] if x['id']!=o['id']),None);right=next((x for x in t2[:2] if x['id']!=o['id']),None)
        if not left or not right or left['id']==right['id']:continue
        x=left['end'] if left['start']==a else left['start'];y=right['end'] if right['start']==z else right['start']
        u=sub(a,x);v=sub(z,a);w=sub(y,z); length=distance(a,z); ratio=length/o['width']
        if cross(u,v)*cross(v,w)>0 and abs(dot(u,w))/(math.hypot(*u)*math.hypot(*w))<0.02:
            tested['RQ-03']+=1
            if ratio<1.5: add('RQ-03','REVIEW',[left,o,right],a,{'chamfer_length_mm':mm(length),'length_over_width':round(ratio,4),'target_min_ratio':1.5},'Small chamfer candidate; fanout/impedance may justify it')
        elif cross(u,v)*cross(v,w)<0 and ratio<3:
            tested['RQ-04']+=1
            add('RQ-04','REVIEW',[left,o,right],a,{'jog_length_mm':mm(length),'length_over_width':round(ratio,4)},'Short opposite-turn jog; verify obstacle/tuning purpose')
    # Explicit bus corridor: only adjacent ordered nets and parallel, fully contained straight segments.
    # No extrapolation to bends, arcs, fanout or full channel clearance.
    bus_checks=[]
    for c in p.get('bus_corridors',[]):
        x1,y1,x2,y2=map(nm,c['region_mm']); target=pos(c['target_gap_mm']); tol=pos(c['tolerance_mm']); min_overlap=pos(c['min_parallel_overlap_mm'])
        for net1,net2 in zip(c['ordered_nets'],c['ordered_nets'][1:]):
            checked=0
            for layer in c['layers']:
                def contained(o):return all(x1<=x<=x2 and y1<=y<=y2 for x,y in (o['start'],o['end']))
                for a in by_netlayer[(net1,layer)]:
                    if not contained(a):continue
                    u=sub(a['end'],a['start']); ln=math.hypot(*u)
                    for z in by_netlayer[(net2,layer)]:
                        if not contained(z):continue
                        v=sub(z['end'],z['start'])
                        if cross(u,v)!=0:continue
                        t=[dot(sub(q,a['start']),u)/ln for q in (z['start'],z['end'])]
                        overlap=min(ln,max(t))-max(0,min(t))
                        if overlap<min_overlap:continue
                        gap=abs(cross(u,sub(z['start'],a['start'])))/ln-(a['width']+z['width'])/2
                        checked+=1;tested['RQ-10']+=1
                        if abs(gap-target)>tol+1e-6:
                            add('RQ-10','REVIEW',[a,z],a['start'],{'corridor':c['name'],'gap_mm':mm(gap),'target_mm':mm(target),'tolerance_mm':mm(tol),'parallel_overlap_mm':mm(overlap)},'Adjacent parallel bus spacing outside reviewed corridor target')
            bus_checks.append({'corridor':c['name'],'adjacent_nets':[net1,net2],'measured_pairs':checked,'status':'MEASURED_SUBSET' if checked else 'UNKNOWN_NO_PARALLEL_COVERAGE'})
    findings.sort(key=lambda f:(f['rule_id'],f['nets'],f['object_ids'],f['finding_key']))
    counts=Counter(f['status'] for f in findings); by_rule=defaultdict(list)
    for f in findings:by_rule[f['rule_id']].append(f['status'])
    auto_rules={'RQ-01','RQ-02','RQ-06','RQ-07','RQ-13'}
    coverage=[]
    for r in read_catalog():
        rid=r['id']; sts=by_rule[rid]
        if 'FAIL' in sts:state='FAIL'
        elif 'UNKNOWN' in sts:state='UNKNOWN'
        elif 'REVIEWED_EXCEPTION' in sts:state='REVIEWED_EXCEPTION'
        elif 'MANUALLY_REVIEWED' in sts:state='MANUALLY_REVIEWED'
        elif 'REVIEW' in sts:state='REVIEW'
        elif rid in auto_rules and tested[rid]:state='MEASURED_PASS' if rid!='RQ-07' else 'MAPPING_CHECKED'
        elif rid=='RQ-13' and not any(o['kind']=='via' for o in objs.values()):state='NOT_APPLICABLE'
        else:state='REQUIRES_EXPERT_REVIEW'
        coverage.append({'rule_id':rid,'status':state,'method':r['implementation'],'checks':tested[rid],'findings':len(sts)})
    if not objs:gate='BLOCKED_EMPTY_BOARD'
    elif counts['FAIL'] or counts['UNKNOWN']:gate='BLOCKED'
    elif counts['REVIEWED_EXCEPTION'] or counts['MANUALLY_REVIEWED']:gate='MEASURED_CHECKS_PASS_WITH_EXCEPTIONS'
    else:gate='MEASURED_CHECKS_PASS'
    return {'schema':'routing-quality-report-3.3','board_sha256':b['sha256'],'source':b['source'],'profile_sha256':digest(p),'object_count':len(objs),
            'geometry_gate':gate,'engineering_signoff':'REQUIRES_NATIVE_DRC_AND_HUMAN_REVIEW','counts':dict(counts),'coverage':coverage,
            'findings':findings,'excluded_vertices':dict(exclusions),'skipped_corner_details':skipped,'bus_corridor_checks':bus_checks,'unused_exception_keys':sorted(set(ex)-used),
            'net_metrics':inventory(b)['net_metrics'],'bend_counts_by_net':dict(bends),
            'limitations':['Exact serialized segments, via sizes and mapped widths only. Not native DRC, copper connectivity, impedance or SI/PI/EMC.',
                           'Ordinary turns use exact endpoint graph; potential pad contact, vias, arcs, interior branches and non-degree-two junctions are excluded or require review.',
                           'Pad contact uses conservative approximate bounds; manually inspect near-pad escape corners, arbitrary pad shapes and skipped vertices.',
                           'Clearance, bus/differential timing, layer reference, zone fill, thermal, and any manual rules need separate evidence.',
                           'An exception is a profile review assertion, not an Ed25519 signature. Do not use this report to bypass approval.']}
