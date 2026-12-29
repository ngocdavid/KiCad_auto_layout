"""Pure Python, geometry-preserving PCB trace cleanup and quality analysis.

Only merges two straight segments when their union is exactly their geometric
path, with identical layer/net/width. It DOES NOT reroute around obstacles.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from math import hypot, acos, degrees
from typing import Iterable

Point = tuple[int, int]  # KiCad internal integer units (nm on modern KiCad)

@dataclass(frozen=True)
class Segment:
    id: str
    net: int
    layer: int
    width: int
    a: Point
    b: Point
    locked: bool = False

    def length(self) -> float:
        return hypot(self.b[0]-self.a[0],self.b[1]-self.a[1])


def cross(u:Point,v:Point) -> int:
    return u[0]*v[1]-u[1]*v[0]


def dot(u:Point,v:Point) -> int:
    return u[0]*v[0]+u[1]*v[1]


def direct_merge(s:Segment,t:Segment,protected:set[Point]|None=None):
    """Return (merged, common endpoint) only for *exact* straight union.

    Never merges two lines that double back/overlap or intersect at midpoints.
    A common endpoint must be unprotected and the outer points must be opposite
    directions from that point (dot < 0). Width/layer/net must be identical.
    """
    protected=protected or set()
    if s.id==t.id or s.locked or t.locked or (s.net,s.layer,s.width)!=(t.net,t.layer,t.width):return None
    common=set((s.a,s.b))&set((t.a,t.b))
    if len(common)!=1:return None
    p=next(iter(common))
    if p in protected:return None
    x=s.b if s.a==p else s.a
    y=t.b if t.a==p else t.a
    u=(x[0]-p[0],x[1]-p[1]);v=(y[0]-p[0],y[1]-p[1])
    if u==(0,0) or v==(0,0) or cross(u,v)!=0 or dot(u,v)>=0:return None
    return Segment(id=s.id,net=s.net,layer=s.layer,width=s.width,a=x,b=y),p


def plan_merges(segments:Iterable[Segment], protected:Iterable[Point]=()):
    """Deterministic, disjoint merge pairs; no assumptions about KiCad API.

    Junctions with >2 *segment endpoints* are skipped. Tracks sharing a corner
    with a via, pad, or non-straight trace are protected by the caller.
    """
    tracks=list(segments);by_vertex=defaultdict(list)
    for s in tracks:
        if s.a!=s.b:
            by_vertex[s.a].append(s)
            by_vertex[s.b].append(s)
    used=set();ops=[];guard=set(protected)
    for point in sorted(by_vertex):
        entries=by_vertex[point]
        if len(entries)!=2 or point in guard:continue
        a,b=entries
        if a.id in used or b.id in used:continue
        result=direct_merge(a,b,guard)
        if result:
            merged,_=result
            ops.append({'keep_id':a.id,'remove_id':b.id,'start':merged.a,'end':merged.b,'at':point})
            used.update((a.id,b.id))
    return ops


def metrics(segments:Iterable[Segment], vias:int=0) -> dict:
    segments=list(segments)
    connections=defaultdict(list)
    for s in segments:
        connections[(s.net,s.layer,s.a)].append((s,s.b))
        connections[(s.net,s.layer,s.b)].append((s,s.a))
    bends=[]
    for (net,layer,p),near in connections.items():
        if len(near)!=2:continue
        u=(near[0][1][0]-p[0],near[0][1][1]-p[1]);v=(near[1][1][0]-p[0],near[1][1][1]-p[1]);mag=hypot(*u)*hypot(*v)
        if not mag:continue
        turn=180-degrees(acos(max(-1,min(1,dot(u,v)/mag))))
        if turn>0.1:bends.append({'net':net,'layer':layer,'at':p,'turn_degrees':round(turn,2),'segments':[near[0][0].id,near[1][0].id]})
    return {'segments':len(segments),'length_internal_units':round(sum(s.length() for s in segments),3),
            'vias':vias,'bends':len(bends),'sharp_bends':sum(v['turn_degrees']>90.1 for v in bends),
            'bend_details':bends}


def from_json(obj:dict)->list[Segment]:
    return [Segment(id=str(s['id']),net=int(s['net']),layer=int(s['layer']),width=int(s['width']),
                    a=tuple(s['start']),b=tuple(s['end']),locked=bool(s.get('locked',False))) for s in obj['segments']]
