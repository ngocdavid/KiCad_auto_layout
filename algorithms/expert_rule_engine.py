"""Expert layout review v3.0: deterministic *advisory* checks, never PCB mutations.

Input is geometry exported by placement_geometry_export.py and routing metrics
supplied separately. No heuristic is an EMI, signal-integrity, or KiCad DRC signoff.
"""
from __future__ import annotations
from collections import defaultdict
from math import hypot, isfinite
import hashlib
import json
from pathlib import Path

SCORED = {'group_spread','pair_distance','alignment','routing_detour',
          'routing_bends','routing_vias','courtyard_overlap','board_edge'}


def load_catalog(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    rules = data.get('rules')
    if not isinstance(rules,list) or len({r.get('id') for r in rules}) != len(rules):
        raise ValueError('rules must be list with unique rule IDs')
    for rule in rules:
        if rule.get('mode') not in ('auto','manual'): raise ValueError('invalid mode '+repr(rule))
        if rule.get('mode') == 'auto' and rule.get('metric') not in SCORED:
            raise ValueError('unsupported auto metric '+str(rule.get('metric')))
        if rule.get('priority') not in ('hard','electrical','quality'):
            raise ValueError('priority required for '+rule['id'])
        if not rule.get('why') or not rule.get('action') or not rule.get('verification'):
            raise ValueError('incomplete expert rule '+rule['id'])
    return data


def distance(a,b): return hypot(a[0]-b[0],a[1]-b[1])


def _find_pads(board):
    result={}
    for f in board.get('footprints',[]):
        for p in f.get('pads',[]):
            result[(f['ref'],str(p['number']))] = (float(f['x'])+float(p['dx']),float(f['y'])+float(p['dy']))
    return result


def _boxes(board):
    out={}
    for f in board.get('footprints',[]):
        if f.get('geometry_status')=='UNVERIFIED_FALLBACK':continue
        c=f.get('local_courtyard')
        if not isinstance(c,list) or len(c)!=4:continue
        x,y=float(f['x']),float(f['y'])
        out[f['ref']]=(x+c[0],y+c[1],x+c[2],y+c[3],f.get('side','F'))
    return out


def _assess(rule,board,metadata,routing):
    """Return (status, findings). Missing required data is UNKNOWN, not PASS."""
    metric=rule.get('metric'); fs={f['ref']:f for f in board.get('footprints',[])}
    findings=[]
    if metric=='group_spread':
        groups=metadata.get('groups')
        if not isinstance(groups,dict) or not groups:return 'UNKNOWN',[{'reason':'No reviewed functional group assignments'}]
        rated=0
        for group in sorted(set(groups.values())):
            items=[fs[ref] for ref,g in groups.items() if g==group and ref in fs]
            if len(items)<2:continue
            center=(sum(f['x'] for f in items)/len(items),sum(f['y'] for f in items)/len(items))
            radius=max(distance((f['x'],f['y']),center) for f in items)
            limit=metadata.get('group_limits_mm',{}).get(group)
            if limit is None:
                findings.append({'group':group,'radius_mm':round(radius,3),'status':'UNRATED','reason':'No reviewed group limit'})
            else:
                rated+=1
                if radius<=float(limit):continue
                findings.append({'group':group,'radius_mm':round(radius,3),'limit_mm':limit,'refs':[f['ref'] for f in items]})
        return ('REVIEW' if any('limit_mm' in a for a in findings) else ('PASS' if rated and not findings else 'UNKNOWN')),findings
    if metric=='pair_distance':
        pairs=metadata.get('critical_pairs')
        if not isinstance(pairs,list) or not pairs:return 'UNKNOWN',[{'reason':'No datasheet-reviewed critical pad pair constraints'}]
        pads=_find_pads(board)
        for pair in pairs:
            a=tuple(map(str,pair['a'])); b=tuple(map(str,pair['b']))
            if a not in pads or b not in pads:
                findings.append({'a':list(a),'b':list(b),'reason':'Pad not found','status':'UNKNOWN'});continue
            dist=distance(pads[a],pads[b]);lim=pair.get('max_mm')
            if lim is None or not isinstance(lim,(int,float)) or lim<=0:
                findings.append({'a':list(a),'b':list(b),'reason':'No reviewed max_mm','status':'UNKNOWN'});continue
            if dist>lim:
                findings.append({'a':list(a),'b':list(b),'distance_mm':round(dist,4),'max_mm':lim})
        return ('REVIEW' if any('distance_mm' in a for a in findings) else ('UNKNOWN' if findings else 'PASS')),findings
    if metric=='alignment':
        lines=metadata.get('alignment_groups')
        if not isinstance(lines,list) or not lines:return 'UNKNOWN',[{'reason':'No declared visual alignment groups'}]
        for group in lines:
            items=[fs[x] for x in group.get('refs',[]) if x in fs]
            if len(items)<2:continue
            axis=group.get('axis');tolerance=group.get('tolerance_mm')
            if axis not in ('x','y') or not isinstance(tolerance,(int,float)) or tolerance<0:
                findings.append({'reason':'invalid alignment group','group':group,'status':'UNKNOWN'});continue
            delta=max(f[axis] for f in items)-min(f[axis] for f in items)
            if delta>tolerance:
                findings.append({'refs':[x['ref'] for x in items],'axis':axis,'delta_mm':round(delta,3),'limit_mm':tolerance})
        return ('REVIEW' if any('delta_mm' in x for x in findings) else ('UNKNOWN' if findings else 'PASS')),findings
    if metric=='courtyard_overlap':
        if not board.get('footprints'):return 'UNKNOWN',[{'reason':'No footprints supplied'}]
        boxes=_boxes(board)
        if len(boxes)!=len(board.get('footprints',[])):return 'UNKNOWN',[{'reason':'Missing courtyard for at least one footprint'}]
        refs=sorted(boxes)
        for i,a in enumerate(refs):
            ax,ay,axx,ayy,side=boxes[a]
            for b in refs[i+1:]:
                bx,by,bxx,byy,side2=boxes[b]
                if side!=side2 and not (fs[a].get('occupies_both_sides') or fs[b].get('occupies_both_sides')):continue
                if max(ax,bx)<min(axx,bxx)-1e-9 and max(ay,by)<min(ayy,byy)-1e-9:
                    findings.append({'refs':[a,b],'reason':'Courtyard AABB overlap; confirm true polygon in KiCad'})
        return ('REVIEW' if findings else 'PASS'),findings
    if metric=='board_edge':
        if not board.get('footprints'):return 'UNKNOWN',[{'reason':'No footprints supplied'}]
        bounds=board.get('board');boxes=_boxes(board)
        if not isinstance(bounds,list) or len(bounds)!=4 or len(boxes)!=len(fs):
            return 'UNKNOWN',[{'reason':'Board envelope or courtyards missing'}]
        for ref,(x,y,x2,y2,_) in boxes.items():
            if x<bounds[0] or y<bounds[1] or x2>bounds[2] or y2>bounds[3]:
                findings.append({'ref':ref,'reason':'Courtyard crosses rectangular board envelope'})
        return ('REVIEW' if findings else 'PASS'),findings
    if metric in ('routing_detour','routing_bends','routing_vias'):
        if routing is None or not isinstance(routing.get('nets'),list) or not routing['nets']:
            return 'UNKNOWN',[{'reason':'Missing per-net routing metrics'}]
        if metric=='routing_detour':
            nets=routing.get('nets',[])
            if not nets:return 'UNKNOWN',[{'reason':'Routing nets with trace_length_mm and minimum_mm required'}]
            lim=metadata.get('max_detour_ratio',1.3)
            for net in nets:
                measured=net.get('trace_length_mm');ideal=net.get('minimum_mm')
                if not isinstance(measured,(int,float)) or not isinstance(ideal,(int,float)) or ideal<=0:
                    findings.append({'net':net.get('name'),'status':'UNKNOWN','reason':'Missing valid route lower bound'});continue
                if measured/ideal>lim:
                    findings.append({'net':net.get('name'),'ratio':round(measured/ideal,3),'limit':lim})
        elif metric=='routing_bends':
            lim=metadata.get('max_bends_per_net')
            if lim is None:return 'UNKNOWN',[{'reason':'Reviewer must set max_bends_per_net'}]
            for n in routing.get('nets',[]):
                if n.get('bends') is None:findings.append({'net':n.get('name'),'status':'UNKNOWN'});continue
                if n['bends']>lim:findings.append({'net':n.get('name'),'bends':n['bends'],'limit':lim})
        else:
            lim=metadata.get('max_vias_per_net')
            if lim is None:return 'UNKNOWN',[{'reason':'Reviewer must set max_vias_per_net'}]
            for n in routing.get('nets',[]):
                if n.get('vias') is None:findings.append({'net':n.get('name'),'status':'UNKNOWN'});continue
                if n['vias']>lim:findings.append({'net':n.get('name'),'vias':n['vias'],'limit':lim})
        return ('REVIEW' if any('status' not in x for x in findings) else ('UNKNOWN' if findings else 'PASS')),findings
    return 'UNKNOWN',[{'reason':'Unsupported metric'}]


def evaluate(board,catalog,metadata=None,routing=None,source_path=None):
    metadata=metadata or {}
    if not isinstance(board,dict) or not isinstance(board.get('footprints'),list):
        raise ValueError('Board JSON must contain footprints list')
    if not isinstance(metadata,dict):raise ValueError('metadata must be object')
    findings=[]
    for rule in catalog['rules']:
        if rule['mode']=='manual':
            status,items='REQUIRES_EXPERT_REVIEW',[{'reason':rule['verification']}]
        else:status,items=_assess(rule,board,metadata,routing)
        # A measured PASS is limited to precisely this measurement, never equivalent to electrical approval.
        findings.append({'id':rule['id'],'category':rule['category'],'priority':rule['priority'],
                         'mode':rule['mode'],'metric':rule.get('metric'),'status':status,
                         'findings':items,'action':rule['action'],'verification':rule['verification']})
    counts={s:sum(f['status']==s for f in findings) for s in ('PASS','REVIEW','UNKNOWN','REQUIRES_EXPERT_REVIEW')}
    source_hash=hashlib.sha256(Path(source_path).read_bytes()).hexdigest() if source_path else None
    return {'schema':'expert-layout-review-3.0','source_sha256':source_hash,
            'counts':counts,'findings':findings,
            'release_approved':False,
            'limitations':['Geometry is advisory; PCB shape/clearance must be checked by KiCad DRC.',
                           'Copper return paths, EMI/EMC, SI/PI and thermal are never certified by this tool.',
                           'Do not change signed workflow evidence or source PCB as a side effect.']}
