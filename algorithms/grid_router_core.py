"""Deterministic conservative octilinear 2D/3D grid router for candidate-only nets.

Not a substitute for KiCad's exact copper/clearance or DRC engine.
Coordinates in mm, tracks are centerlines, layers are named copper layers.
"""
from __future__ import annotations
import heapq, math
from dataclasses import dataclass

MOVES=((1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1))
EPS=1e-9

@dataclass(frozen=True)
class Rule:
    grid: float=0.25
    track_width: float=0.20
    clearance: float=0.20
    via_diameter: float=0.60
    via_penalty_mm: float=12.0
    bend_penalty_mm: float=0.35
    near_obstacle_penalty_mm: float=0.0
    max_expansions: int=250000


def validate_rule(r):
    if not (0 < r.grid <= 2 and 0 < r.track_width <= 5 and 0 <= r.clearance <= 5 and r.via_diameter >= r.track_width and r.via_penalty_mm >= 0 and r.bend_penalty_mm >= 0 and r.max_expansions > 0):
        raise ValueError('Invalid routing rule dimensions or budget')


def segment_intersects_rect(a,b,rect):
    """Exact clipped segment/axis-aligned rectangular overlap (Liang-Barsky)."""
    ax,ay=a; bx,by=b; xmin,ymin,xmax,ymax=rect
    if not (xmin<=xmax and ymin<=ymax): raise ValueError('Invalid rectangle')
    dx=bx-ax;dy=by-ay;t0=0.;t1=1.
    for p,q in ((-dx,ax-xmin),(dx,xmax-ax),(-dy,ay-ymin),(dy,ymax-ay)):
        if abs(p)<EPS:
            if q < -EPS:return False
        else:
            t=q/p
            if p<0:t0=max(t0,t)
            else:t1=min(t1,t)
            if t0>t1+EPS:return False
    return True


def point_segment_distance(p,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];sq=dx*dx+dy*dy
    t=max(0.,min(1.,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/sq)) if sq>EPS else 0
    return math.hypot(p[0]-(a[0]+t*dx),p[1]-(a[1]+t*dy))


def segment_segment_distance(a,b,c,d):
    """Exact Euclidean distance of two 2D segments."""
    def orient(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    oa,ob,oc,od=orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)
    if (oa*ob<=0 and oc*od<=0 and
        max(min(a[0],b[0]),min(c[0],d[0]))<=min(max(a[0],b[0]),max(c[0],d[0]))+EPS and
        max(min(a[1],b[1]),min(c[1],d[1]))<=min(max(a[1],b[1]),max(c[1],d[1]))+EPS):return 0.
    return min(point_segment_distance(a,c,d),point_segment_distance(b,c,d),point_segment_distance(c,a,b),point_segment_distance(d,a,b))


def collide(a,b,layer,obstacles,r,as_via=False):
    radius=(r.via_diameter if as_via else r.track_width)/2+r.clearance
    for o in obstacles:
        if layer not in o.get('layers',[layer]):continue
        typ=o.get('type')
        if typ=='rect':
            pad=[o['x1']-radius,o['y1']-radius,o['x2']+radius,o['y2']+radius]
            if segment_intersects_rect(a,b,pad):return True
        elif typ=='circle':
            if point_segment_distance((o['x'],o['y']),a,b) <=o['radius']+radius-EPS:return True
        elif typ=='segment':
            c=(o['x1'],o['y1']);d=(o['x2'],o['y2'])
            if segment_segment_distance(a,b,c,d) <=o.get('width',0)/2+radius-EPS:return True
        else:raise ValueError('Obstacle type must be rect/circle/segment')
    return False


def route(board,net,rule:Rule=Rule(),collision_fn=None):
    """A* on an 8-connected grid with layer transitions. Returns route candidate or error.

    The endpoints are actual pad centers within grid tolerance; they must snap
    precisely (<= 0.05*grid) to avoid fabricating a non-connected route.
    Pad copper and same-net geometry should be excluded from obstacles only
    after an external net-aware extractor has checked that exclusion.
    """
    validate_rule(rule)
    collision_fn=collision_fn or collide
    x0,y0,x1,y1=board['bounds']
    layers=list(board['layers']); obstacles=board.get('obstacles',[])
    if len(layers)<1 or len(set(layers))!=len(layers):raise ValueError('Invalid layers')
    if not (x0<x1 and y0<y1):raise ValueError('Invalid board bounds')
    if x1-x0>600 or y1-y0>600:raise ValueError('Grid scope too large')
    s=net['start'];t=net['end']
    if s['layer'] not in layers or t['layer'] not in layers:raise ValueError('Endpoint layer unavailable')
    def xy2grid(p):
        ix=round((p['x']-x0)/rule.grid);iy=round((p['y']-y0)/rule.grid)
        if math.hypot(x0+ix*rule.grid-p['x'],y0+iy*rule.grid-p['y'])>0.05*rule.grid:
            raise ValueError('Pad endpoint off grid: reduce grid or supply exact grid-aligned anchors')
        return ix,iy
    sx,sy=xy2grid(s);tx,ty=xy2grid(t)
    nx=int(math.floor((x1-x0)/rule.grid+EPS));ny=int(math.floor((y1-y0)/rule.grid+EPS))
    if not (0<=sx<=nx and 0<=sy<=ny and 0<=tx<=nx and 0<=ty<=ny):raise ValueError('Endpoint outside board')
    start=(sx,sy,layers.index(s['layer']),-1)
    target=(tx,ty,layers.index(t['layer']))
    def point(x,y):return (x0+x*rule.grid,y0+y*rule.grid)
    def h(x,y,l):
        dx=abs(tx-x);dy=abs(ty-y)
        return rule.grid*(max(dx,dy)+(math.sqrt(2)-1)*min(dx,dy))+(0 if l==target[2] else rule.via_penalty_mm)
    pq=[(h(sx,sy,start[2]),0,0,start)];seen={start:0.};prev={};n=0;expanded=0
    while pq:
        f,g,_,st=heapq.heappop(pq)
        if g>seen.get(st,float('inf'))+EPS:continue
        x,y,l,d=st
        if (x,y,l)==target:
            path=[st]
            while path[-1] in prev:path.append(prev[path[-1]])
            path.reverse()
            points=[];vias=[]
            for k,cur in enumerate(path):
                cx,cy,cl,_=cur; px,py=point(cx,cy)
                if k>0:
                    old=path[k-1]
                    if old[2]!=cl:
                        # Only through-vias supported (must traverse all involved layers).
                        vias.append({'x':round(px,6),'y':round(py,6),'from_layer':layers[old[2]],'to_layer':layers[cl],'diameter':rule.via_diameter})
                points.append((px,py,layers[cl]))
            compact=[points[0]]
            for p in points[1:]:
                if p!=compact[-1]:compact.append(p)
            # remove intermediate collinear same-layer points (but never layer transition nodes)
            i=1
            while i+1<len(compact):
                a,b,c=compact[i-1:i+2]
                cross=(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])
                dot=(b[0]-a[0])*(c[0]-b[0])+(b[1]-a[1])*(c[1]-b[1])
                if a[2]==b[2]==c[2] and abs(cross)<EPS and dot>0:compact.pop(i)
                else:i+=1
            seg=[]
            for a,b in zip(compact,compact[1:]):
                if a[2]==b[2] and (a[0],a[1])!=(b[0],b[1]):seg.append({'x1':round(a[0],6),'y1':round(a[1],6),'x2':round(b[0],6),'y2':round(b[1],6),'layer':a[2],'width':rule.track_width})
            length=sum(math.hypot(z['x2']-z['x1'],z['y2']-z['y1']) for z in seg)
            return {'net':net['name'],'status':'CANDIDATE_ONLY','segments':seg,'vias':vias,'metrics':{'length_mm':round(length,6),'vias':len(vias),'bends':max(0,len(seg)-1-len(vias)),'expanded':expanded},'warnings':['Conservative grid search, not a native KiCad DRC clearance proof','Only through-via, point-to-point normal nets; not differential pairs, RF, HV, length-matching or multi-terminal topology','No finished PCB is produced by route planning']}
        expanded+=1
        if expanded>rule.max_expansions:raise RuntimeError('A* expansion budget exceeded')
        a=point(x,y)
        for nd,(dx,dy) in enumerate(MOVES):
            xx=x+dx;yy=y+dy
            if xx<0 or yy<0 or xx>nx or yy>ny:continue
            b=point(xx,yy)
            if collision_fn(a,b,layers[l],obstacles,rule):continue
            cost=rule.grid*(math.sqrt(2) if dx and dy else 1)+(rule.bend_penalty_mm if d>=0 and d!=nd else 0)
            ns=(xx,yy,l,nd);ng=g+cost
            if ng+EPS<seen.get(ns,float('inf')):
                seen[ns]=ng;prev[ns]=st;n+=1;heapq.heappush(pq,(ng+h(xx,yy,l),ng,n,ns))
        if len(layers)>1:
            for ll in range(len(layers)):
                if ll==l:continue
                # Same XY via must be clear on EVERY copper layer it physically traverses.
                if any(collision_fn(a,a,L,obstacles,rule,True) for L in layers):continue
                ns=(x,y,ll,-1);ng=g+rule.via_penalty_mm
                if ng+EPS<seen.get(ns,float('inf')):
                    seen[ns]=ng;prev[ns]=st;n+=1;heapq.heappush(pq,(ng+h(x,y,ll),ng,n,ns))
    return {'net':net['name'],'status':'UNROUTABLE','segments':[],'vias':[],'reason':'No grid path under constraints'}
