"""Explicit-side simple QFP/QFN dogbone preview; no BGA, pad inference or edits."""
import math
from .router import Model,nm,mm


def fanout(doc,request):
    model=Model(doc)
    if request.get('package') not in ('QFP','QFN') or request.get('reviewed') is not True or not request.get('reviewer') or not request.get('rationale'):raise ValueError('Explicit QFP/QFN engineering review required')
    ref=request['ref'];body=tuple(nm(v) for v in request['body_rect_mm']);x0,y0,x1,y1=body
    if x0>=x1 or y0>=y1:raise ValueError('Invalid package body')
    selected=request['pins'];directions={'E':(1,0),'W':(-1,0),'N':(0,-1),'S':(0,1)}
    if not selected or len({p['pin'] for p in selected})!=len(selected):raise ValueError('Explicit distinct pins required')
    occupied=[];out=[]
    for p in selected:
        name=p['net'];side=p['side'];layer=p['layer'];r=model.net_reviews.get(name,{})
        if name not in model.allowed or name in model.protected or r.get('classification')!='LOW_SPEED' or side not in directions or layer not in model.via_layers:raise ValueError('Fanout net/side/layer not approved')
        match=[o for o in model.obstacles if o.get('source')=='pad_bbox' and o.get('ref')==ref and o.get('pin')==p['pin'] and o.get('net')==name and o['layers']==[layer]]
        if len(match)!=1:raise ValueError('Only a unique simple SMD pad is supported')
        pad=match[0];a=tuple(nm(v) for v in pad['center_mm']);dx,dy=directions[side];lo=nm(p['min_escape_mm']);hi=nm(p['max_escape_mm']);step=model.grid
        if not 0<lo<=hi<=10000000 or (hi-lo)//step>10000:raise ValueError('Invalid escape range/budget')
        if (dx and not y0<=a[1]<=y1) or (dy and not x0<=a[0]<=x1):raise ValueError('Declared side/pad inconsistent with body')
        # Signed inward depth: protruding gull-wing pads are outside the body.
        dist={'W':a[0]-x0,'E':x1-a[0],'N':a[1]-y0,'S':y1-a[1]}
        if dist[side]!=min(dist.values()) or list(dist.values()).count(dist[side])!=1:raise ValueError('Pad is not on unambiguous declared package side')
        # An interior thermal pad must not be accepted merely because one edge is nearest.
        # Conservative envelope must reach the declared edge or the center must be outside.
        reaches={'W':nm(pad['x1'])<=x0,'E':nm(pad['x2'])>=x1,'N':nm(pad['y1'])<=y0,'S':nm(pad['y2'])>=y1}
        if not reaches[side]:raise ValueError('Interior pad does not reach declared package edge')
        other=[o for o in model.obstacles if o is not pad]+occupied;chosen=None
        # Exact axial escape from native pad center; via center need not be on design lattice.
        for d in range(lo,hi+1,step):
            q=(a[0]+dx*d,a[1]+dy*d);radius=(model.dia+1)//2+model.clear
            outside=(q[0]-radius>=x1 if dx>0 else q[0]+radius<=x0 if dx<0 else q[1]-radius>=y1 if dy>0 else q[1]+radius<=y0)
            if outside and model.valid(a,q,layer,other) and all(model.valid(q,q,l,other+[pad],True) for l in model.stack):chosen=q;break
        if chosen is None:out.append({'pin':p['pin'],'net':name,'status':'UNROUTABLE'});continue
        s={'x1':mm(a[0]),'y1':mm(a[1]),'x2':mm(chosen[0]),'y2':mm(chosen[1]),'width':mm(model.width),'layer':layer};v={'x':mm(chosen[0]),'y':mm(chosen[1]),'type':'through','span_layers':model.stack,'diameter_mm':mm(model.dia),'drill_mm':mm(model.drill)}
        occupied.extend([{'type':'segment',**s,'layers':[layer]},{'type':'circle','x':v['x'],'y':v['y'],'radius':mm((model.dia+1)//2),'layers':model.stack}]);out.append({'pin':p['pin'],'net':name,'status':'ESCAPE_PREVIEW','segment':s,'via':v})
    return {'schema':'kicad-v38-fanout-preview-1','status':'FANOUT_PREVIEW_ONLY','ref':ref,'results':out,'routed_to_destination':False,'import_allowed':False}
