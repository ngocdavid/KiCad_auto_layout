"""Candidate-only bounded retry for net ordering and negotiated congestion.

Never removes or modifies EXISTING KiCad copper. A retry discards only
candidate routes generated in this function. Uses a deterministic beam over
rotation / reverse / priority sequences to avoid misleading success claims.
"""
from __future__ import annotations
import math
from router import route,Rule

def obstacles_from_candidate(candidate,layers):
    out=[]
    for s in candidate.get('segments',[]):
        out.append({'type':'segment',**s,'layers':[s['layer']],'source':'candidate'})
    for v in candidate.get('vias',[]):
        out.append({'type':'circle','x':v['x'],'y':v['y'],'radius':v['diameter']/2,'layers':layers,'source':'candidate'})
    return out

def plan(board,nets,rule=Rule(),protected=(),attempts=10):
    if not isinstance(attempts,int) or not 1<=attempts<=100:raise ValueError('attempts must be 1..100')
    names=[n['name'] for n in nets]
    if len(names)!=len(set(names)):raise ValueError('Duplicate net name')
    if not nets:return {'status':'EMPTY','routes':[],'attempts':0}
    protected=set(protected)
    active=[n for n in nets if n['name'] not in protected]
    # Ordered retries (no existing copper rip-up): rotate and reverse deterministic priorities.
    candidates=[]
    for i in range(attempts):
        if not active:break
        off=(i//2)%len(active)
        order=active[off:]+active[:off]
        if i%2:order=order[::-1]
        occupied=list(board.get('obstacles',[]));out={};fail=0;wire=0.;vias=0
        for net in order:
            # Endpoint-pad access: exclude ONLY the two pads of this net at
            # their exact endpoint centers. No other net's pad is excluded.
            # Copper geometry is still approximated and MUST pass native DRC.
            endpoints={(round(net['start']['x'],6),round(net['start']['y'],6)),
                       (round(net['end']['x'],6),round(net['end']['y'],6))}
            per_net=[]
            for o in occupied:
                if o.get('source')=='pad_bbox' and o.get('net')==net['name']:
                    cx=(o['x1']+o['x2'])/2;cy=(o['y1']+o['y2'])/2
                    if (round(cx,6),round(cy,6)) in endpoints:
                        continue
                per_net.append(o)
            try:
                result=route({**board,'obstacles':per_net},net,rule)
            except (ValueError,RuntimeError,OverflowError) as exc:
                result={'net':net['name'],'status':'UNROUTABLE','segments':[],
                        'vias':[],'reason':str(exc)[:240]}
            out[net['name']]=result
            if result['status']=='CANDIDATE_ONLY':
                occupied.extend(obstacles_from_candidate(result,board['layers']))
                wire+=result['metrics']['length_mm'];vias+=result['metrics']['vias']
            else:fail+=1
        # Genuine protected nets are SKIPPED, not counted as routed.
        for name in protected.intersection(names):out[name]={'net':name,'status':'PROTECTED_SKIPPED','segments':[],'vias':[]}
        ordered=[out[n] for n in names]
        candidates.append({'attempt':i+1,'routes':ordered,'routed':len(active)-fail,
            'unrouted':fail,'wire_mm':round(wire,6),'vias':vias,
            'score':(fail,vias,round(wire,6))})
        if fail==0 and vias==0 and i>=1:break
    if not candidates:
        return {'status':'ALL_PROTECTED','routes':[{'net':name,'status':'PROTECTED_SKIPPED','segments':[],'vias':[]} for name in names],'attempts':0}
    best=min(candidates,key=lambda c:(c['score'],c['attempt']))
    return {'status':'CANDIDATE_ONLY' if best['unrouted']==0 else 'PARTIAL_CANDIDATE',
            'routes':best['routes'],'attempts':len(candidates),'chosen_attempt':best['attempt'],
            'routed':best['routed'],'unrouted':best['unrouted'],'metrics':{'wire_mm':best['wire_mm'],'vias':best['vias']},
            'attempt_summary':[{k:c[k] for k in ('attempt','routed','unrouted','wire_mm','vias')} for c in candidates],
            'warnings':['Candidate-only rip-up: reroutes generated candidates, NEVER existing KiCad tracks',
                        'No confirmed physical connectivity, native clearance, via drill or electrical correctness']}
