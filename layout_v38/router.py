"""V3.8 bounded candidate planner. Reviewed geometry only, no PCB writes.
All dimensions mm; coordinates quantized to KiCad nanometres. Through-vias
occupy the complete physical stack, including layers forbidden to tracks.
"""
from __future__ import annotations
import heapq, math, json, hashlib
from decimal import Decimal, InvalidOperation
from dataclasses import dataclass
from algorithms.grid_router_core import MOVES, collide, segment_segment_distance, point_segment_distance

def polygon_obstacle_collision(a,b,o,radius):
    pts=[tuple(p) for p in o['points']]
    def inside(p):
        x,y=p;hit=False
        for u,v in zip(pts,pts[1:]+pts[:1]):
            if point_segment_distance(p,u,v)<=1e-9:return True
            if (u[1]>y)!=(v[1]>y) and x < u[0]+(y-u[1])*(v[0]-u[0])/(v[1]-u[1]):hit=not hit
        return hit
    return inside(a) or inside(b) or any(segment_segment_distance(a,b,u,v)<=radius+1e-9 for u,v in zip(pts,pts[1:]+pts[:1]))


def nm(value):
    if isinstance(value,bool): raise ValueError('Boolean dimension')
    try:x=Decimal(str(value))*1000000
    except (InvalidOperation,ValueError,TypeError) as exc:raise ValueError('Invalid dimension') from exc
    if not x.is_finite() or x!=x.to_integral_value() or abs(x)>10**9: raise ValueError('Invalid nm coordinate')
    return int(x)

def mm(x): return x/1000000

def xy(p): return nm(p['x']),nm(p['y'])

def octilinear(a,b):
    dx,dy=abs(b[0]-a[0]),abs(b[1]-a[1]);return not dx or not dy or dx==dy

def direction(a,b):
    if a==b:return -1
    if not octilinear(a,b):raise ValueError('Non-octilinear direction')
    return MOVES.index(((b[0]>a[0])-(b[0]<a[0]),(b[1]>a[1])-(b[1]<a[1])))

def turn_ok(a,b):return a<0 or b<0 or (b-a)%8 in (0,1,7)

def digest(doc):return hashlib.sha256(json.dumps(doc,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')).hexdigest()

def stubs(a,b):
    """Two exact octilinear approaches, not rounded endpoints."""
    dx,dy=b[0]-a[0],b[1]-a[1]; d=min(abs(dx),abs(dy));sx=1 if dx>=0 else -1;sy=1 if dy>=0 else -1
    for middle in ((a[0]+sx*d,a[1]+sy*d),(b[0]-sx*d,b[1]-sy*d)):
        yield [a]+([middle] if middle not in (a,b) else [])+([b] if a!=b else [])

@dataclass(frozen=True)
class Dimensions:
    track_width:float
    clearance:float
    via_diameter:float

class Model:
    def __init__(self,doc):
        if doc.get('schema')!='kicad-v38-reviewed-geometry-1':raise ValueError('V3.8 reviewed geometry required')
        b=doc['board'];r=doc['rules'];review=doc['review']
        if not all(isinstance(review.get(k),str) and review[k].strip() for k in ('reviewer','rationale')):raise ValueError('Explicit geometry review required')
        if b.get('outline_kind')!='RECTANGLE_VERIFIED' or b.get('geometry_status')!='REVIEWED_CONSERVATIVE' or b.get('has_unmodeled_zones') is not False or b.get('has_unmodeled_keepouts') is not False or b.get('has_unmodeled_geometry') is not False:raise ValueError('Incomplete geometry/outline')
        self.bounds=tuple(nm(x) for x in b['bounds']);x0,y0,x1,y1=self.bounds
        if not(0<x1-x0<=600000000 and 0<y1-y0<=600000000):raise ValueError('Invalid rectangle')
        self.stack=b['physical_layers'];self.layers=b['routing_layers'];self.via_layers=b['via_allowed_layers']
        if not isinstance(self.stack,list) or not 2<=len(self.stack)<=32 or self.stack!=['F.Cu']+[f'In{i}.Cu' for i in range(1,len(self.stack)-1)]+['B.Cu']:raise ValueError('Complete physical copper stack required')
        if not self.layers or len(set(self.layers))!=len(self.layers) or not set(self.layers)<=set(self.stack):raise ValueError('Invalid routing layers')
        if not isinstance(self.via_layers,list) or len(set(self.via_layers))!=len(self.via_layers) or not set(self.via_layers)<=set(self.layers):raise ValueError('Invalid via transition layers')
        self.grid=nm(r['grid_mm']);self.width=nm(r['track_width_mm']);self.clear=nm(r['clearance_mm']);self.edge=nm(r['edge_clearance_mm']);self.dia=nm(r['via_diameter_mm']);self.drill=nm(r['via_drill_mm']);self.annular=nm(r['min_annular_mm'])
        if not(0<self.grid<=2000000 and 0<self.width<=5000000 and 0<=self.clear<=5000000 and self.edge>=0 and 0<self.drill<self.dia<=10000000 and self.annular>0 and self.dia-self.drill>=2*self.annular):raise ValueError('Invalid dimensions/annular ring')
        thickness=nm(b['thickness_mm']);floor=nm(r['min_drill_mm']);aspect=r['max_via_aspect_ratio']
        if thickness<=0 or floor<=0 or self.drill<floor or type(aspect) not in (int,float) or not math.isfinite(aspect) or aspect<=0 or thickness/self.drill>aspect:raise ValueError('Via drill floor or aspect ratio failed')
        palette=r['approved_via_palette_mm']
        if [self.dia,self.drill] not in [[nm(v[0]),nm(v[1])] for v in palette]:raise ValueError('Via not in reviewed palette')
        self.via_cost=nm(r.get('via_penalty_mm',12));self.bend=nm(r.get('bend_penalty_mm',0.35));self.budget=r.get('max_expansions',100000)
        if self.via_cost<=0 or self.bend<0 or type(self.budget)!=int or not 1<=self.budget<=500000:raise ValueError('Invalid search budget')
        self.congestion=nm(r.get('congestion_penalty_mm',0));self.congestion_radius=nm(r.get('congestion_radius_mm',1))
        if not 0<=self.congestion<=10000000 or not 0<self.congestion_radius<=10000000:raise ValueError('Invalid congestion parameters')
        self.dim=Dimensions(mm(self.width),mm(self.clear),mm(self.dia));self.obstacles=b['obstacles']
        for o in self.obstacles:self.validate_obstacle(o)
        self.protected=set(doc['protected_nets']);self.allowed=set(doc['allowed_nets'])
        if self.protected & self.allowed:raise ValueError('Protected net in allowlist')
        self.net_reviews=doc['net_reviews']
        if len(self.allowed)>128 or not all(isinstance(n,str) and n.strip() for n in self.allowed):raise ValueError('Invalid/beyond 128-net candidate scope')
    def validate_obstacle(self,o):
        if not o.get('layers') or not set(o['layers'])<=set(self.stack):raise ValueError('Obstacle layer coverage required')
        k=o['type']
        if k=='rect':
            if nm(o['x1'])>=nm(o['x2']) or nm(o['y1'])>=nm(o['y2']):raise ValueError('Invalid rectangle obstacle')
        elif k=='circle':
            nm(o['x']);nm(o['y']);
            if nm(o['radius'])<=0:raise ValueError('Invalid radius')
        elif k=='segment':
            for k in ('x1','x2','y1','y2'):nm(o[k])
            if nm(o['width'])<=0:raise ValueError('Invalid segment width')
        elif k=='polygon':
            if len(o['points'])<3:raise ValueError('Invalid polygon')
            for x,y in o['points']:nm(x);nm(y)
        else:raise ValueError('Unsupported obstacle')
    def valid(self,a,b,l,obs,via=False):
        rad=(self.dia if via else self.width)/2+self.edge
        x0,y0,x1,y1=self.bounds
        if any(not(x0+rad<=x<=x1-rad and y0+rad<=y<=y1-rad) for x,y in (a,b)):return False
        a,b=tuple(map(mm,a)),tuple(map(mm,b)); rr=mm((self.dia if via else self.width)/2+self.clear)
        for o in obs:
            if l not in o['layers']:continue
            if o['type']=='polygon':
                if polygon_obstacle_collision(a,b,o,rr):return False
            elif collide(a,b,l,[o],self.dim,via):return False
        return True
    def options(self,p,l,obs):
        """Up to nine nearby lattice nodes with checked exact stubs."""
        g=self.grid; x,y=p; ix=x//g;iy=y//g
        for i in range(ix-1,ix+2):
            for j in range(iy-1,iy+2):
                q=(i*g,j*g)
                for stub in stubs(p,q):
                    if self.valid(p,p,l,obs) and all(self.valid(a,b,l,obs) for a,b in zip(stub,stub[1:])):yield q,stub
    def route(self,net,extra=()):
        name=net['name'];review=self.net_reviews.get(name,{})
        if name not in self.allowed or name in self.protected or review.get('classification')!='LOW_SPEED' or not review.get('reviewer') or not review.get('rationale'):raise ValueError('Only explicitly reviewed low-speed nets')
        s,t=net['start'],net['end'];a,b=xy(s),xy(t);sl,tl=s['layer'],t['layer']
        if sl not in self.layers or tl not in self.layers or (a==b and sl==tl):raise ValueError('Invalid endpoints')
        # Do not exclude a whole net: only uniquely identified reviewed endpoint pads.
        pins=net['pins'];
        if len(pins)!=2 or len({(p['ref'],p['pin']) for p in pins})!=2:raise ValueError('Two distinct endpoint pins required')
        obs=list(self.obstacles)+list(extra); selected=[]
        for p,pt,l in zip(pins,(a,b),(sl,tl)):
            match=[o for o in self.obstacles if o.get('source')=='pad_bbox' and o.get('net')==name and o.get('ref')==p['ref'] and o.get('pin')==p['pin'] and l in o['layers']]
            if len(match)!=1:raise ValueError('Endpoint pad identity ambiguous/missing')
            o=match[0];x,y=pt
            if not(nm(o['x1'])<=x<=nm(o['x2']) and nm(o['y1'])<=y<=nm(o['y2'])):raise ValueError('Endpoint outside pad envelope')
            if 'center_mm' not in o or tuple(nm(v) for v in o['center_mm'])!=pt:raise ValueError('Exact reviewed pad center required')
            selected.append(o)
        obs=[o for o in obs if all(o is not q for q in selected)]
        # Vias cannot be placed in endpoint pad envelopes (no via-in-pad).
        via_obs=obs+selected
        def length(path):return sum(math.hypot(y[0]-x[0],y[1]-x[1]) for x,y in zip(path,path[1:]))
        goals={}
        for q,path in self.options(b,tl,obs):
            back=list(reversed(path)); goals.setdefault(q,[]).append(back)
        def h(x,y,l):return math.hypot(x-b[0],y-b[1])+(0 if l==tl else self.via_cost)
        queue=[]; costs={}; prev={}; starts={}; serial=0
        for q,path in self.options(a,sl,obs):
            d=direction(path[-2],path[-1]) if len(path)>1 else -1
            st=(*q,sl,d); c=length(path)
            if c<costs.get(st,math.inf):
                costs[st]=c;starts[st]=path;serial+=1;heapq.heappush(queue,(c+h(*q,sl),serial,c,st))
        expanded=0; best=None
        while queue:
            f,_,cost,st=heapq.heappop(queue)
            if cost!=costs.get(st):continue
            x,y,l,d=st;q=(x,y)
            if best is not None and f>=best[0]:break
            if l==tl and q in goals:
                for goal in goals[q]:
                    gd=direction(goal[0],goal[1]) if len(goal)>1 else -1
                    if not turn_ok(d,gd):continue
                    total=cost+length(goal)+(self.bend if d>=0 and gd>=0 and d!=gd else 0)
                    if best is None or total<best[0]:best=(total,st,goal)
            expanded+=1
            if expanded>self.budget:return {'net':name,'status':'SEARCH_LIMIT','segments':[],'vias':[]}
            def penalty(v,l):
                if not self.congestion:return 0
                p=tuple(map(mm,v)); radius=mm(self.congestion_radius);cost=0
                for o in extra:
                    if l not in o['layers']:continue
                    if o['type']=='segment':dist=point_segment_distance(p,(o['x1'],o['y1']),(o['x2'],o['y2']))-o['width']/2
                    elif o['type']=='circle':dist=math.dist(p,(o['x'],o['y']))-o['radius']
                    else:continue
                    cost+=max(0,1-max(0,dist)/radius)
                return self.congestion*cost
            def push(ns,c):
                nonlocal serial
                new=cost+c+penalty(ns[:2],ns[2])
                if new<costs.get(ns,math.inf):
                    costs[ns]=new;prev[ns]=st;serial+=1;heapq.heappush(queue,(new+h(*ns[:3]),serial,new,ns))
            for nd,(dx,dy) in enumerate(MOVES):
                if not turn_ok(d,nd):continue
                v=(x+dx*self.grid,y+dy*self.grid)
                if self.valid(q,v,l,obs):push((*v,l,nd),math.hypot(dx,dy)*self.grid+(self.bend if d>=0 and d!=nd else 0))
            if l in self.via_layers and all(self.valid(q,q,L,via_obs,True) for L in self.stack):
                for L in self.via_layers:
                    if L!=l:push((x,y,L,-1),self.via_cost)
        if best is None:return {'net':name,'status':'UNROUTABLE','segments':[],'vias':[]}
        st=best[1];path=[st]
        while path[-1] in prev:path.append(prev[path[-1]])
        path.reverse(); segments=[];vias=[]
        def add(u,v,l):
            if u==v:return
            if not octilinear(u,v):raise AssertionError('Non-octilinear segment')
            if segments and segments[-1]['layer']==l and segments[-1]['end']==u:
                w=segments[-1]['start'];dx,dy=u[0]-w[0],u[1]-w[1];ex,ey=v[0]-u[0],v[1]-u[1]
                if dx*ey==dy*ex and dx*ex+dy*ey>0:segments[-1]['end']=v;return
            segments.append({'start':u,'end':v,'layer':l})
        start=starts[path[0]]
        for u,v in zip(start,start[1:]):add(u,v,sl)
        for u,v in zip(path,path[1:]):
            if u[2]==v[2]:add(u[:2],v[:2],u[2])
            else:vias.append({'x':mm(u[0]),'y':mm(u[1]),'from_layer':u[2],'to_layer':v[2],'span_layers':self.stack,'diameter_mm':mm(self.dia),'drill_mm':mm(self.drill),'type':'through'})
        end=best[2]
        for u,v in zip(end,end[1:]):add(u,v,tl)
        return {'net':name,'status':'CANDIDATE_ONLY','segments':[{'x1':mm(z['start'][0]),'y1':mm(z['start'][1]),'x2':mm(z['end'][0]),'y2':mm(z['end'][1]),'layer':z['layer'],'width':mm(self.width)} for z in segments],'vias':vias,'metrics':{'length_mm':round(sum(math.dist(z['start'],z['end']) for z in segments)/1e6,6),'vias':len(vias),'expanded':expanded}}

def plan(doc):
    model=Model(doc); nets=doc['nets'];names=[n['name'] for n in nets]
    if not names or len(set(names))!=len(names) or set(names)!=model.allowed:raise ValueError('Net allowlist must exactly match requested nets')
    occupied=[];routes=[]
    for net in nets:
        result=model.route(net,occupied);routes.append(result)
        for s in result['segments']:occupied.append({'type':'segment',**s,'layers':[s['layer']]})
        for v in result['vias']:occupied.append({'type':'circle','x':v['x'],'y':v['y'],'radius':mm((model.dia+1)//2),'layers':model.stack})
    return {'schema':'kicad-v38-routing-candidates-1','input_sha256':digest(doc),'source_sha256':doc.get('source_sha256'),'status':'CANDIDATE_ONLY' if all(r['status']=='CANDIDATE_ONLY' for r in routes) else 'PARTIAL_CANDIDATE','routes':routes,'routing_input_allowed':False,'acceptance':'QUARANTINE_STAGING_ONLY_NATIVE_DRC_REQUIRED'}


def verify(doc,candidate):
    """Independent graph/clearance screen of the complete proposed path set.
    Does not prove native electrical connectivity or authorize edits.
    """
    model=Model(doc)
    if candidate.get('schema')!='kicad-v38-routing-candidates-1' or candidate.get('input_sha256')!=digest(doc) or candidate.get('source_sha256')!=doc.get('source_sha256') or candidate.get('status')!='CANDIDATE_ONLY':raise ValueError('Complete current candidate required')
    routes=candidate['routes'];nets=doc['nets']
    if len(routes)!=len(nets) or [r['net'] for r in routes]!=[n['name'] for n in nets] or set(model.allowed)!={n['name'] for n in nets}:raise ValueError('Candidate scope/order mismatch')
    occupied=[]; total=0;via_total=0
    for n,r in zip(nets,routes):
        if r.get('status')!='CANDIDATE_ONLY' or not r['segments']:raise ValueError('Empty or incomplete route')
        name=n['name'];review=model.net_reviews.get(name,{})
        if name in model.protected or review.get('classification')!='LOW_SPEED' or not review.get('reviewer') or not review.get('rationale'):raise ValueError('Unreviewed candidate net')
        endpoints=[(*xy(p),p['layer']) for p in (n['start'],n['end'])]; selected=[]
        if len(n['pins'])!=2:raise ValueError('Endpoint scope mismatch')
        for pin,e in zip(n['pins'],endpoints):
            matches=[o for o in model.obstacles if o.get('source')=='pad_bbox' and o.get('net')==name and o.get('ref')==pin['ref'] and o.get('pin')==pin['pin'] and e[2] in o['layers'] and tuple(nm(v) for v in o.get('center_mm',[]))==e[:2]]
            if len(matches)!=1:raise ValueError('Endpoint mismatch')
            selected.append(matches[0])
        obs=[o for o in model.obstacles if all(o is not q for q in selected)]+occupied
        graph={};same_layer={};vpoints=set(); additions=[]
        def edge(a,b):graph.setdefault(a,set()).add(b);graph.setdefault(b,set()).add(a)
        for s in r['segments']:
            a=(nm(s['x1']),nm(s['y1']));b=(nm(s['x2']),nm(s['y2']));l=s['layer']
            if l not in model.layers or a==b or not octilinear(a,b) or nm(s['width'])!=model.width or not model.valid(a,b,l,obs):raise ValueError('Invalid candidate segment')
            aa=(*a,l);bb=(*b,l)
            if bb in graph.get(aa,set()):raise ValueError('Duplicate segment')
            edge(aa,bb);same_layer.setdefault(aa,[]).append(direction(a,b));same_layer.setdefault(bb,[]).append(direction(b,a));total+=math.dist(a,b)
            additions.append({'type':'segment',**s,'layers':[l]})
        for v in r['vias']:
            q=xy(v);a,b=v['from_layer'],v['to_layer']
            if q in vpoints or a==b or a not in model.via_layers or b not in model.via_layers or v['type']!='through' or v['span_layers']!=model.stack or nm(v['diameter_mm'])!=model.dia or nm(v['drill_mm'])!=model.drill:raise ValueError('Via palette/span/transition mismatch')
            if not all(model.valid(q,q,l,obs+selected,True) for l in model.stack):raise ValueError('Via collision on physical stack')
            # Different holes on one net must not overlap. Native DRC checks spacing too.
            if any(math.dist(q,p)<model.dia+model.clear for p in vpoints):raise ValueError('Via-to-via spacing screen failed')
            vpoints.add(q);via_total+=1;edge((*q,a),(*q,b))
            if (*q,a) not in same_layer or (*q,b) not in same_layer:raise ValueError('Via must join two track layers')
            additions.append({'type':'circle','x':v['x'],'y':v['y'],'radius':mm((model.dia+1)//2),'layers':model.stack})
        for p,ds in same_layer.items():
            if len(ds)>2:raise ValueError('Branched candidate path')
            if len(ds)==2 and not turn_ok((ds[0]+4)%8,ds[1]):raise ValueError('Nonprofessional bend in candidate')
        if any(p not in graph or len(graph[p])!=1 for p in endpoints):raise ValueError('Exact endpoint not connected')
        reached={endpoints[0]};todo=[endpoints[0]]
        while todo:
            for q in graph[todo.pop()]-reached:reached.add(q);todo.append(q)
        if reached!=set(graph) or endpoints[1] not in reached or any(len(neighbors)!=(1 if p in endpoints else 2) for p,neighbors in graph.items()):raise ValueError('Disconnected/branched/looped candidate')
        occupied+=additions
    return {'status':'CANDIDATE_GEOMETRY_SCREEN_PASS','net_count':len(nets),'length_mm':round(total/1000000,6),'via_count':via_total,'native_connectivity_verified':False,'approval':False}
