"""Deterministic dependency-first group schedule; no copper generation or native validation."""
from collections import defaultdict
from routing_quality.board import nm,digest
TYPES=set('POWER_HOT_LOOP POWER_DISTRIBUTION PDN_DECOUPLING RF_CONTROLLED_Z CRYSTAL_OSC CLOCK_HS ANALOG_SENSITIVE ANALOG_FEEDBACK DIFF_HS MEMORY_DATA MEMORY_COMMAND ETHERNET_MDI ETHERNET_RGMII SYNCHRONOUS_BUS SERIAL_CONTROL DEBUG_BOOT_RESET GENERAL_GPIO CHASSIS_ESD BGA_ESCAPE'.split())
WEIGHTS=(30,25,20,15,10)

def board_nets(b):return (set(b['pads'])|{o['net'] for o in b['objects'].values()})-{''}
def rect(v):
    if not isinstance(v,list) or len(v)!=4:raise ValueError('Corridor needs rectangle')
    a,b,c,d=map(nm,v)
    if a>=c or b>=d:raise ValueError('Invalid corridor')
    return a,b,c,d

def validate_classification(classification,nets):
    if not isinstance(classification,dict) or set(classification)!=set(nets):raise ValueError("Classification coverage mismatch")
    for n,c in classification.items():
        if not c.get('source') or not c.get('function') or not c.get('topology') or not isinstance(c.get('classes'),list) or not c['classes'] or not c.get('effective_class'):raise ValueError('Incomplete classification '+n)
        if len(c['classes'])!=len(set(c['classes'])) or not all(isinstance(x,str) and x.strip() for x in c['classes']):raise ValueError('Invalid class membership '+n)
        if c.get('effective_class') not in c['classes']:raise ValueError('Effective class not in memberships '+n)

def schedule(plan,board):
    if plan.get('schema')!='routing-plan-3.5' or plan.get('reviewed') is not True or not plan.get('reviewer') or not plan.get('source'):raise ValueError('Reviewed plan required')
    groups=plan['groups']; classification=plan['classification']; layers=set(board['layers']); nets=board_nets(board)
    if set(classification)!=nets:raise ValueError('Classification must cover exact observed PCB nets')
    validate_classification(classification,nets)
    by={}; owners=defaultdict(list); corridors=[]
    for g in groups:
        i=g['id']; typ=g['type']; ns=g['nets']; ls=g['layers']; wave=g['wave']; factors=g['factors']
        if not isinstance(i,str) or not i or i in by or typ not in TYPES:raise ValueError('Invalid/duplicate group')
        if not isinstance(ns,list) or not ns or len(ns)!=len(set(ns)) or not set(ns)<=nets:raise ValueError('Invalid group nets '+i)
        if not isinstance(ls,list) or not ls or not set(ls)<=layers:raise ValueError('Invalid group layers '+i)
        if type(wave)!=int or not 1<=wave<=7 or len(factors)!=5 or any(type(v)!=int or not 0<=v<=10 for v in factors):raise ValueError('Invalid wave/priority '+i)
        if not g.get('source') or not g.get('reference_review'):raise ValueError('Group source/reference review required '+i)
        if typ in ('DIFF_HS','ETHERNET_MDI') and (len(ns)!=2 or g.get('pair')!=ns):raise ValueError('Indivisible declared pair required '+i)
        if typ=='MEMORY_DATA' and not g.get('timing_group'):raise ValueError('Memory byte lane timing group required '+i)
        if g.get('generic_router') is True and (typ!='GENERAL_GPIO' or any(classification[n].get('generic_router_approved') is not True for n in ns)):raise ValueError('Specialized/unreviewed net in generic router '+i)
        for n in ns:owners[n].append(i)
        for c in g.get('corridors',[]):
            if c['layer'] not in ls:raise ValueError('Corridor layer not assigned')
            corridors.append((i,c['layer'],rect(c['rect_mm'])))
        if typ not in ('GENERAL_GPIO','DEBUG_BOOT_RESET','SERIAL_CONTROL') and not g.get('corridors') and not g.get('corridor_na_reason'):raise ValueError('Critical corridor missing '+i)
        by[i]=g
    if set(owners)!=nets:raise ValueError('Unassigned net')
    # Shared electrical nets are allowed; ownership of their physical segments is manual.
    for n,gs in owners.items():
        if len(gs)>1 and not classification[n].get('shared_net_reason'):raise ValueError('Unreviewed shared net '+n)
        if len(gs)>1 and any(by[g].get('generic_router') is True or by[g]['type'] in ('DIFF_HS','ETHERNET_MDI') for g in gs):raise ValueError('Shared net would split an atomic/generic routing unit '+n)
    for j,(i,l,a) in enumerate(corridors):
        for k,m,b in corridors[j+1:]:
            if i!=k and l==m and max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3]):raise ValueError('Overlapping reserved corridors '+i+'/'+k)
    for i,g in by.items():
        deps=g['depends_on']
        if not isinstance(deps,list) or len(deps)!=len(set(deps)) or not set(deps)<=by.keys() or i in deps:raise ValueError('Invalid dependency '+i)
        if any(by[d]['wave']>g['wave'] for d in deps):raise ValueError('Dependency contradicts wave '+i)
    done=[]; pending=set(by)
    while pending:
        ready=[i for i in pending if set(by[i]['depends_on'])<=set(done)]
        if not ready:raise ValueError('Dependency cycle')
        i=min(ready,key=lambda i:(by[i]['wave'],-sum(a*b for a,b in zip(WEIGHTS,by[i]['factors'])),i));done.append(i);pending.remove(i)
    return {'status':'PLAN_VALID','plan_sha256':digest(plan),'order':done,'groups':len(done),'nets':len(nets),'shared_nets':{n:v for n,v in owners.items() if len(v)>1},'limitation':'Declared group plan only; corridor capacity, actual connectivity and timing require native/engineering review.'}

def verify_locks(before,after,ids):
    if not isinstance(ids,list) or len(ids)!=len(set(ids)) or not set(ids)<=before['objects'].keys():raise ValueError('Invalid lock IDs')
    changed=[i for i in ids if i not in after['objects'] or before['objects'][i]['fingerprint']!=after['objects'][i]['fingerprint']]
    return {'status':'BLOCKED' if changed else 'LOCKS_UNCHANGED','changed_ids':changed}

def corridor_audit(plan,board):
    # Conservative bbox for straight segments and via copper; arcs require manual review.
    groups=plan['groups']; owners=defaultdict(set); corridors=[]
    for g in groups:
        for n in g['nets']:owners[n].add(g['id'])
        for c in g.get('corridors',[]):corridors.append((g['id'],c['layer'],rect(c['rect_mm'])))
    findings=[]
    for o in board['objects'].values():
        if o['kind']=='arc':
            if any(l==o['layer'] and i not in owners[o['net']] for i,l,_ in corridors):findings.append({'id':o['id'],'status':'UNKNOWN','reason':'Arc requires corridor review'})
            continue
        if o['kind']=='via':
            i,j=sorted(board['layers'].index(l) for l in o['span']);ls=board['layers'][i:j+1];points=[o['at']];r=o['diameter']/2
        else:ls=[o['layer']];points=[o['start'],o['end']];r=o['width']/2
        a=(min(p[0] for p in points)-r,min(p[1] for p in points)-r,max(p[0] for p in points)+r,max(p[1] for p in points)+r)
        for i,l,b in corridors:
            if l in ls and i not in owners[o['net']] and max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3]):findings.append({'id':o['id'],'status':'REVIEW','group':i,'reason':'Copper bounding box intersects reserved corridor; confirm exact geometry'})
    return {'status':'REVIEW_REQUIRED' if findings else 'NO_SCREENED_OVERLAP','findings':findings}

def rank(candidates):
    valid=[]; seen=set(); required={'native_drc','connectivity','routing_quality','engineering','scope'}
    for c in candidates:
        if not isinstance(c.get('id'),str) or not c['id'] or c['id'] in seen:raise ValueError('Invalid/duplicate candidate ID')
        seen.add(c['id'])
        if isinstance(c.get('hard_checks'),dict) and required<=c['hard_checks'].keys() and all(v=='PASS' for v in c['hard_checks'].values()):
            metrics=c['metrics']; keys=('engineering_cost','congestion_cost','geometry_cost','length_mm','signal_vias')
            import math
            if any(type(metrics[k]) not in (int,float) or not math.isfinite(metrics[k]) or metrics[k]<0 for k in keys):raise ValueError('Invalid rank metric')
            valid.append((tuple(metrics[k] for k in keys),c['id']))
    return {'status':'RANKED_DECLARED_CANDIDATES' if valid else 'BLOCKED','order':[i for _,i in sorted(valid)],'limitation':'Input checks and metric completeness must be independently verified; not an approval.'}


def check_layers(plan,board):
    allowed=defaultdict(set)
    for g in plan['groups']:
        for n in g['nets']:allowed[n].update(g['layers'])
    for o in board['objects'].values():
        ls=o['span'] if o['kind']=='via' else [o['layer']]
        if not set(ls)<=allowed[o['net']]:raise ValueError('Routing outside assigned layers: '+o['id'])
