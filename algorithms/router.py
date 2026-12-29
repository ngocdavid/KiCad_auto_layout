"""V2.6 polygon-aware A* wrapper with strict geometry provenance.

Supports polygon obstacles by a conservative segment-edge distance test, with
existing core shapes retained. Board outlines MUST be approved rectangles:
irregular/unknown outlines are rejected, not silently approximated.
"""
from __future__ import annotations
import grid_router_core as base
from polygon import polygon_obstacle_collision

Rule=base.Rule
_ORIGINAL_COLLIDE=base.collide

def _collide(a,b,layer,obs,r,as_via=False):
    rad=(r.via_diameter if as_via else r.track_width)/2+r.clearance
    for o in obs:
        if layer not in o.get('layers',[layer]):continue
        if o['type']=='polygon' and polygon_obstacle_collision(a,b,o,rad):return True
    return _ORIGINAL_COLLIDE(a,b,layer,[o for o in obs if o['type']!='polygon'],r,as_via)

def route(board,net,rule=Rule()):
    if board.get('outline_kind')!='RECTANGLE_VERIFIED':
        raise ValueError('Unverified/nonrectangular board outline; refuse rectangular route envelope')
    if board.get('geometry_status')!='REVIEWED_CONSERVATIVE':
        raise ValueError('Geometry must be marked REVIEWED_CONSERVATIVE after independent engineer review')
    if board.get('has_unmodeled_zones') or board.get('has_unmodeled_keepouts'):
        raise ValueError('Unmodeled copper zones/keepouts present; do not route')
    return base.route(board,net,rule,collision_fn=_collide)
