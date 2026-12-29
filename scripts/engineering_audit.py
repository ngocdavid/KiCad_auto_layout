#!/usr/bin/env python3
"""V3.4 explicit engineering screening; read-only, never a release certificate."""
import argparse,json,sys,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engineering.core import pdn,netlist,topology,path_delay,transfer_screen,has_unresolved,validate_profile_keys
from engineering.model import model,bga_screen,plane_screen
from engineering.checks import decoupling_screen,stackup_screen,via_span_screen,via_cluster_screen,edge_screen,stitching_screen
from routing_quality.audit import audit

def run(board,profile,xml=None):
    b=model(board); raw=Path(profile).read_bytes(); p=json.loads(raw); checks=[]
    validate_profile_keys(p)
    for r in p.get('rails',[]):checks.append({'id':r['id'],'kind':'pdn',**pdn(r)})
    for r in p.get('paths',[]):checks.append({'id':r['id'],'kind':'delay',**path_delay(b,r)})
    delays={r['id']:r for r in checks if r['kind']=='delay'}
    for g in p.get('timing_groups',[]):
        from engineering.core import positive
        items=[delays.get(i,{}) for i in g['paths']]; limit=positive(g['max_skew_ps'],True)
        if len(items)<2 or any(x.get('status')!='ESTIMATE_ONLY' for x in items):res={'status':'UNKNOWN'}
        else:
            skew=max(x['delay_ps'] for x in items)-min(x['delay_ps'] for x in items);kind=g.get('limit_kind','screening')
            if kind not in ('screening','hard'):raise ValueError('Unknown timing limit kind')
            res={'status':('FAIL' if kind=='hard' else 'REVIEW') if skew>limit else 'MODEL_SKEW_WITHIN_LIMIT','skew_ps':skew,'limit_ps':limit}
        checks.append({'id':g['id'],'kind':'timing_group',**res})
    if p.get('topology'):
        checks.extend({'kind':'topology',**r} for r in (topology(netlist(xml),p['topology']) if xml else [{'id':c['id'],'status':'UNKNOWN','reason':'No netlist'} for c in p['topology']]))
    if 'return_transition' in p:checks.append({'kind':'return_transition','id':'return_transition','status':'REVIEW','measurements':transfer_screen(b,p['return_transition'])})
    for r in p.get('bga',[]):checks.append({'id':r['id'],'kind':'bga',**bga_screen(b,r)})
    if 'plane_screen' in p:checks.append({'id':'plane_screen','kind':'plane_screen',**plane_screen(b,p['plane_screen'])})
    for field,fn in [('decoupling',decoupling_screen),('stackup',stackup_screen),('via_span',via_span_screen),('via_cluster',via_cluster_screen),('edge',edge_screen),('stitching',stitching_screen)]:
        specs=p.get(field,[])
        if not isinstance(specs,list):raise ValueError(field+' must be a list')
        for r in specs:checks.append({'id':r['id'],'kind':field,**fn(b,r)})
    if not checks:checks.append({'id':'coverage','kind':'coverage','status':'UNKNOWN','reason':'No engineering inputs'})
    ids=[c['id'] for c in checks]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate check ID')
    return {'schema':'engineering-audit-3.4','board_sha256':b['sha256'],'profile_sha256':hashlib.sha256(raw).hexdigest(),'netlist_sha256':hashlib.sha256(Path(xml).read_bytes()).hexdigest() if xml else None,'checks':checks,'status':'BLOCKED' if has_unresolved(checks) else 'REVIEW_REQUIRED','native_drc':'NOT_RUN','limitations':['No full SI/PI/EMC simulation','Explicit netlist assertions do not verify component values or source provenance','No filled copper connectivity proof','Unlisted checks are not assessed']}

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('board');a.add_argument('--profile',required=True);a.add_argument('--netlist');a.add_argument('-o','--output',required=True);z=a.parse_args();r=run(z.board,z.profile,z.netlist)
    p=Path(z.output);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x', encoding='utf-8') as f:json.dump(r,f,indent=2);f.write('\n')
    print(r['status']);return 2 if has_unresolved(r['checks']) else 0
if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,KeyError,TypeError,OSError,ArithmeticError,ET.ParseError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
