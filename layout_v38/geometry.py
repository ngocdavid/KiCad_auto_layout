"""Exact axis-aligned rectangle centerline extraction, never trust stroke bbox.
Only restricted native geometry may become a reviewed V3.8 planning template.
"""
from routing_quality.board import children, child, scalar, point, nm

def mm(x):return x/1000000

def rectangle(root):
    """Reject cutouts, arcs, slots and footprint Edge.Cuts. Stroke ignored."""
    for f in children(root,'footprint'):
        if any(isinstance(x,list) and x and scalar(x,'layer',False)=='Edge.Cuts' for x in f[1:] if isinstance(x,list)):
            raise ValueError('Footprint Edge.Cuts unsupported')
    edges=[x for x in root[1:] if isinstance(x,list) and x and scalar(x,'layer',False)=='Edge.Cuts']
    if len(edges)==1 and edges[0][0]=='gr_rect':
        a,b=point(edges[0],'start'),point(edges[0],'end')
        x0,x1=sorted([a[0],b[0]]);y0,y1=sorted([a[1],b[1]])
    elif len(edges)==4 and all(e[0]=='gr_line' for e in edges):
        segments=[(point(e,'start'),point(e,'end')) for e in edges]
        pts={p for seg in segments for p in seg};xs=sorted({x for x,y in pts});ys=sorted({y for x,y in pts})
        if len(xs)!=2 or len(ys)!=2 or pts!={(x,y) for x in xs for y in ys}:raise ValueError('Not a four-corner rectangle')
        x0,x1=xs;y0,y1=ys
        corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        if {frozenset(s) for s in segments}!={frozenset((a,b)) for a,b in zip(corners,corners[1:]+corners[:1])}:raise ValueError('Open, duplicate, diagonal or invalid rectangle')
    else:raise ValueError('Only one gr_rect or four exact rectangular gr_line edges supported')
    if not (x0<x1 and y0<y1):raise ValueError('Degenerate board outline')
    return [mm(x0),mm(y0),mm(x1),mm(y1)]

def raw_preflight(root,layers):
    """Explicitly reject known unmodeled copper/holes; native export still reviewed."""
    bounds=rectangle(root);issues=[]
    for node in root[1:]:
        if not isinstance(node,list) or not node:continue
        k=node[0];ls=child(node,'layers',False);lay=scalar(node,'layer',False)
        if k in ('zone','arc'):issues.append(k)
        if k=='via' and (children(node,'padstack') or 'blind' in node[1:] or 'micro' in node[1:]):issues.append('complex_or_partial_via')
        if k.startswith('gr_') and lay in layers:issues.append('board_copper_graphic')
        if k=='footprint':
            for c in node[1:]:
                if not isinstance(c,list) or not c:continue
                if c[0]=='zone':issues.append('footprint_zone')
                if c[0].startswith('fp_') and scalar(c,'layer',False) in layers:issues.append('footprint_copper_graphic')
                if c[0]=='pad':
                    if len(c)<4 or c[3]=='custom' or children(c,'padstack') or children(c,'primitives') or children(c,'offset'):issues.append('complex_pad')
                    drill=child(c,'drill',False)
                    if drill and children(drill,'offset'):issues.append('offset_drill')
                    # Native bbox must be conservative; slotted/offset holes deferred.
                    if drill and 'oval' in drill[1:]:issues.append('slotted_drill')
    general=child(root,'general');thick=nm(scalar(general,'thickness'))
    if thick<=0:raise ValueError('Missing positive PCB thickness')
    return {'bounds':bounds,'thickness_mm':mm(thick),'unsupported':sorted(set(issues))}
