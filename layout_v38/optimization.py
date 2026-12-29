"""Bounded routing order search, multi-terminal pair-tree and fanout previews.
All outputs are deliberately distinct from importable RC1/2 candidates.
"""
import copy,math,time
from collections import defaultdict
from .router import Model,plan,verify,digest,xy,nm,mm,direction
from .fanout import fanout


def quality(candidate):
    length=0;vias=0;bends=0;short=0; widths=defaultdict(set);occupied=defaultdict(int)
    for r in candidate['routes']:
        prev=None
        for s in r['segments']:
            a=(nm(s['x1']),nm(s['y1']));b=(nm(s['x2']),nm(s['y2']));v=math.dist(a,b)/1e6;length+=v;short+=v<0.1
            widths[r['net']].add(s['width']);d=direction(a,b)
            if prev and prev[:2]==(a,s['layer']) and prev[2]!=d:bends+=1
            prev=(b,s['layer'],d)
            # coarse 2 mm congestion bins, sampled along the segment
            count=max(1,math.ceil(v/2))
            for i in range(count+1):
                p=tuple((x+(y-x)*i/count)/2e6 for x,y in zip(a,b));occupied[(s['layer'],math.floor(p[0]),math.floor(p[1]))]+=1
        vias+=len(r['vias'])
    return {'complete_nets':sum(r['status']=='CANDIDATE_ONLY' for r in candidate['routes']),'length_mm':round(length,6),'vias':vias,'bends':bends,'short_segments':short,'nonuniform_nets':sorted(k for k,v in widths.items() if len(v)>1),'peak_bin_samples':max(occupied.values(),default=0)}


def optimization_models(doc):
    """Only these deterministic derivations may be used to review optimized output."""
    nets=doc['nets'];order=lambda n:math.dist(xy(n['start']),xy(n['end']))
    orders=[nets,sorted(nets,key=lambda n:(-order(n),n['name'])),sorted(nets,key=lambda n:(order(n),n['name'])),list(reversed(nets))]
    for i,ns in enumerate(orders):
        d=copy.deepcopy(doc);d['nets']=copy.deepcopy(ns)
        if i:d['rules']['congestion_penalty_mm']=d['rules'].get('congestion_penalty_mm',0.25)
        yield d


def quality_report(doc,artifact):
    """Reconstruct permissible models; never trust a report's embedded screen/model."""
    if artifact.get('schema')=='v38-order-optimization-preview-1':
        if artifact.get('status')!='OPTIMIZED_PREVIEW' or not isinstance(artifact.get('best'),dict):raise ValueError('Complete optimization preview required')
        embedded=artifact['best']['model'];candidate=artifact['best']['candidate']
        if digest(embedded)!=candidate.get('input_sha256'):raise ValueError('Optimization model/candidate mismatch')
    else:embedded=None;candidate=artifact
    for model in optimization_models(doc):
        if digest(model)==candidate.get('input_sha256'):
            if embedded is not None and digest(embedded)!=digest(model):raise ValueError('Unexpected optimized model')
            screen=verify(model,candidate)
            return {'status':'QUALITY_SCREEN_ONLY','metrics':quality(candidate),'screen':screen,'input_sha256':digest(model),'approval':False,'import_allowed':False}
    raise ValueError('Candidate does not match original or permitted optimization model')


def optimize(doc,max_attempts=4):
    if type(max_attempts)!=int or not 1<=max_attempts<=4:raise ValueError('Attempt budget 1..4')
    results=[];best=None
    for i,d in enumerate(optimization_models(doc)):
        if i>=max_attempts:break
        ns=d['nets']
        t=time.monotonic();c=plan(d);q=quality(c);screen=None
        if c['status']=='CANDIDATE_ONLY':
            try:screen=verify(d,c)
            except ValueError:pass
        results.append({'order':[n['name'] for n in ns],'metrics':q,'screen_pass':screen is not None,'seconds':time.monotonic()-t})
        if screen:
            score=(q['vias'],q['bends'],q['peak_bin_samples'],q['length_mm'],q['short_segments'])
            if best is None or score<best[0]:best=(score,d,c,screen)
    return {'schema':'v38-order-optimization-preview-1','status':'OPTIMIZED_PREVIEW' if best else 'BLOCKED','attempts':results,'best':{'model':best[1],'candidate':best[2],'screen':best[3]} if best else None,'approval':False,'import_allowed':False}


def terminal_tree(doc,request):
    """MST on terminal centers, route each edge independently; no direct import.
    Same-net branch intersections allowed in preview; actual union/native DRC pending.
    """
    Model(doc);name=request['net'];pins=request['pins'];obs=doc['board']['obstacles']
    if name not in doc['allowed_nets'] or name in doc['protected_nets'] or not 3<=len(pins)<=16:raise ValueError('Reviewed net and 3..16 terminals required')
    if doc.get('mode')!='SYNTHETIC_FIXTURE':raise ValueError('Multi-terminal preview currently synthetic only')
    actual=[o for o in obs if o.get('source')=='pad_bbox' and o.get('net')==name]
    if len(actual)!=len(pins) or {(o['ref'],o['pin']) for o in actual}!={(p['ref'],p['pin']) for p in pins}:raise ValueError('Exact terminal coverage required')
    pts=[]
    for p in pins:
        a=[o for o in actual if (o['ref'],o['pin'])==(p['ref'],p['pin'])]
        if len(a)!=1 or len(a[0]['layers'])!=1:raise ValueError('Unique single-layer terminal required')
        x,y=a[0]['center_mm'];pts.append({'x':x,'y':y,'layer':a[0]['layers'][0]})
    seen={0};branches=[];vias=[]
    while len(seen)<len(pts):
        _,i,j=min((math.dist(xy(pts[i]),xy(pts[j])),i,j) for i in seen for j in range(len(pts)) if j not in seen)
        d=copy.deepcopy(doc);d['allowed_nets']=[name];d['protected_nets']=sorted(set(doc['protected_nets'])|(set(doc['allowed_nets'])-{name}));d['nets']=[{'name':name,'pins':[pins[i],pins[j]],'start':pts[i],'end':pts[j]}]
        c=plan(d)
        if c['status']!='CANDIDATE_ONLY':return {'status':'BLOCKED','branches':branches,'import_allowed':False}
        verify(d,c);r=c['routes'][0]
        for v in r['vias']:
            if any(math.dist(xy(v),xy(u))<nm(d['rules']['via_diameter_mm'])+nm(d['rules']['clearance_mm']) for u in vias):return {'status':'BLOCKED','reason':'Branch via spacing','import_allowed':False}
            vias.append(v)
        branches.append({'terminals':[i,j],'route':r});seen.add(j)
    return {'schema':'v38-terminal-tree-preview-1','status':'TREE_PREVIEW_ONLY','net':name,'terminal_count':len(pts),'branches':branches,'import_allowed':False,'native_connectivity_verified':False}


def auto_fanout(doc,request):
    """Infer unique edge only from explicit reviewed rectangular body and pad envelopes."""
    model=Model(doc)
    req=copy.deepcopy(request);x0,y0,x1,y1=map(nm,req['body_rect_mm']);pins=[];skipped=[];reasons=[]
    if req.get('package') not in ('QFP','QFN') or req.get('reviewed') is not True or not req.get('reviewer') or not req.get('rationale') or x0>=x1 or y0>=y1:raise ValueError('Explicit valid QFP/QFN engineering review required')
    for o in doc['board']['obstacles']:
        if o.get('source')!='pad_bbox' or o.get('ref')!=req['ref']:continue
        name=o.get('net');x,y=map(nm,o['center_mm']);dist={'W':x-x0,'E':x1-x,'N':y-y0,'S':y1-y}; side=min(dist,key=dist.get)
        reaches={'W':nm(o['x1'])<=x0,'E':nm(o['x2'])>=x1,'N':nm(o['y1'])<=y0,'S':nm(o['y2'])>=y1}
        reason=None
        if name not in model.allowed or name in model.protected:reason='NET_OUTSIDE_SCOPE'
        elif model.net_reviews.get(name,{}).get('classification')!='LOW_SPEED':reason='NET_NOT_LOW_SPEED'
        elif len(o['layers'])!=1:reason='NOT_SINGLE_LAYER_PAD'
        elif o['layers'][0] not in model.via_layers or len(model.via_layers)<2:reason='VIA_TRANSITION_NOT_ALLOWED'
        elif list(dist.values()).count(dist[side])!=1 or not reaches[side] or (side in ('W','E') and not y0<=y<=y1) or (side in ('N','S') and not x0<=x<=x1):reason='PACKAGE_EDGE_UNSUPPORTED'
        if reason:
            skipped.append(o['pin']);reasons.append({'pin':o['pin'],'net':name,'reason':reason});continue
        pins.append({'pin':o['pin'],'net':name,'side':side,'layer':o['layers'][0],'min_escape_mm':req['min_escape_mm'],'max_escape_mm':req['max_escape_mm']})
    if not pins:return {'schema':'kicad-v38-fanout-preview-1','status':'NO_ELIGIBLE_PINS','ref':req['ref'],'results':[],'skipped_pins':skipped,'skipped_details':reasons,'routed_to_destination':False,'import_allowed':False}
    req['pins']=sorted(pins,key=lambda p:(p['side'],p['pin']));result=fanout(doc,req);result['skipped_pins']=skipped;result['skipped_details']=reasons;return result


def native_tree(native,review,request):
    from .review import prepare
    from .transaction import sha
    if native.get('unsupported')!=[] or sha(native['source_board'])!=native['source_sha256'] or review.get('geometry_sha256')!=digest(native):raise ValueError('Current complete native report and review required')
    name=request['net'];pads=[p for p in native['pads'] if p['net']==name]
    if review.get('selected_nets')!=[name] or name in native['existing_nets'] or not 3<=len(pads)<=16 or any(not p['eligible_endpoint'] for p in pads):raise ValueError('Exact reviewed unrouted native multi-terminal net required')
    # Prepare each branch using the ordinary review pipeline with only its two endpoints
    # in pad inventory. All other pad obstacles are retained unchanged. Never stage.
    seen={0};branches=[];vias=[]
    while len(seen)<len(pads):
        _,i,j=min((math.dist(pads[i]['center_mm'],pads[j]['center_mm']),i,j) for i in seen for j in range(len(pads)) if j not in seen)
        n=copy.deepcopy(native);n['pads']=[p for k,p in enumerate(pads) if k in (i,j)]+[p for p in native['pads'] if p['net']!=name]
        r=copy.deepcopy(review);r['geometry_sha256']=digest(n)
        d=prepare(n,r);c=plan(d)
        if c['status']!='CANDIDATE_ONLY':return {'status':'BLOCKED','branches':branches,'import_allowed':False}
        verify(d,c);route=c['routes'][0]
        for v in route['vias']:
            if any(math.dist(xy(v),xy(u))<nm(d['rules']['via_diameter_mm'])+nm(d['rules']['clearance_mm']) for u in vias):return {'status':'BLOCKED','reason':'Branch via spacing','import_allowed':False}
            vias.append(v)
        branches.append({'pins':[{k:pads[t][k] for k in ('ref','pin')} for t in (i,j)],'route':route});seen.add(j)
    return {'schema':'v38-terminal-tree-preview-1','status':'TREE_PREVIEW_ONLY','net':name,'terminal_count':len(pads),'branches':branches,'source_sha256':native['source_sha256'],'native_geometry_sha256':digest(native),'import_allowed':False,'native_connectivity_verified':False}
