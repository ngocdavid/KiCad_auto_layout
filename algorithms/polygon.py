"""Conservative closed-polygon proximity checks in millimeters (stdlib only).

This is geometric prefiltering, not a substitute for KiCad DRC, holes, copper-zone
refill, or native polygon boolean and impedance rules.
"""
from __future__ import annotations
import math
from grid_router_core import segment_segment_distance, point_segment_distance, EPS

def point_in_polygon(p, vertices):
    if len(vertices)<3: raise ValueError('polygon requires >=3 vertices')
    x,y=p; inside=False
    for a,b in zip(vertices,vertices[1:]+vertices[:1]):
        if point_segment_distance(p,a,b)<EPS: return True
        if (a[1]>y)!=(b[1]>y):
            xcross=a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1])
            if x<xcross:inside=not inside
    return inside

def segment_polygon_distance(a,b,vertices):
    if len(vertices)<3:raise ValueError('polygon requires >=3 vertices')
    poly=[tuple(map(float,v)) for v in vertices]
    if point_in_polygon(a,poly) or point_in_polygon(b,poly):return 0.0
    return min(segment_segment_distance(a,b,c,d) for c,d in zip(poly,poly[1:]+poly[:1]))

def polygon_obstacle_collision(a,b,obstacle,radius):
    return segment_polygon_distance(a,b,obstacle['points']) <= radius+EPS
