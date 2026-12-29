#!/usr/bin/env python3
"""Bounded SWIG read-only geometry for the V3.8 experimental planner."""
import hashlib,sys,math
from pathlib import Path
# Package root must precede scripts/ (layout_v38 CLI shadows the package).
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from routing_quality.board import parse,load_board,children,child,scalar
from layout_v38.geometry import raw_preflight
from common.kicad_compat import via_geometry

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def _inspect_native_v38(path):
    path=Path(path).resolve();raw=path.read_bytes();source=hashlib.sha256(raw).hexdigest();root=parse(raw.decode('utf-8-sig'));parsed=load_board(path,_snapshot=(raw,root));layers=parsed['layers']
    pre=raw_preflight(root,layers)
    report={'schema':'kicad-v38-native-geometry-1','source_board':str(path),'source_sha256':source,'physical_layers':layers,'bounds':pre['bounds'],'thickness_mm':pre['thickness_mm'],'unsupported':pre['unsupported'],'obstacles':[],'pads':[],'existing_nets':sorted({x['net'] for x in parsed['objects'].values() if x['net']}),'status':'BLOCKED_UNMODELED_GEOMETRY' if pre['unsupported'] else 'UNREVIEWED_NATIVE_GEOMETRY'}
    if pre['unsupported']:return report
    import pcbnew as p
    board=p.LoadBoard(str(path))
    if board is None:raise ValueError('KiCad failed loading PCB')
    layer_ids=[p.F_Cu]+[getattr(p,f'In{i}_Cu') for i in range(1,int(board.GetCopperLayerCount())-1)]+[p.B_Cu]
    if [board.GetLayerName(x) for x in layer_ids]!=layers:raise ValueError('Native/parsed stack disagreement')
    def mm(v):return round(float(p.ToMM(v)),6)
    def xy(v):return [mm(v.x),mm(v.y)]
    def box(v):return [mm(v.GetX()),mm(v.GetY()),mm(v.GetRight()),mm(v.GetBottom())]
    if len(board.Zones()):raise ValueError('Unexpected native zones/keepouts')
    pad_keys=[];pad_count=0
    for fp in board.GetFootprints():
        ref=fp.GetReference()
        for pad in fp.Pads():
            pad_count+=1;num=pad.GetNumber();net=pad.GetNetname();center=xy(pad.GetPosition());bbox=box(pad.GetBoundingBox());drill=xy(pad.GetDrillSize());copper=[name for name,lid in zip(layers,layer_ids) if pad.IsOnLayer(lid)]
            if min(drill)<0:raise ValueError('Invalid pad drill')
            if max(drill)>0:
                if min(drill)<=0 or drill[0]!=drill[1]:raise ValueError('Unsupported slotted/offset drill')
                r=drill[0]/2;bx=[min(bbox[0],center[0]-r),min(bbox[1],center[1]-r),max(bbox[2],center[0]+r),max(bbox[3],center[1]+r)]
                bbox=[round(x,6) for x in bx]
            else:r=0
            row={'ref':ref,'pin':num,'net':net,'center_mm':center,'copper_layers':copper,'drill_mm':drill,'bbox':bbox,'eligible_endpoint':bool(copper and net and r==0 and len(copper)==1 and copper[0] in ('F.Cu','B.Cu'))}
            report['pads'].append(row);pad_keys.append((ref,num,net))
            if not copper and not r:continue
            if bbox[0]>=bbox[2] or bbox[1]>=bbox[3]:raise ValueError('Invalid native pad bounds')
            report['obstacles'].append({'type':'rect','x1':bbox[0],'y1':bbox[1],'x2':bbox[2],'y2':bbox[3],'center_mm':center,'layers':layers if r else copper,'source':'pad_bbox','ref':ref,'pin':num,'net':net})
    # Compare pad counts and named pad identities without relying on headless geometry.
    raw_keys=[]
    from routing_quality.board import netname
    nets={n[1]:n[2] for n in children(root,'net')}
    for f in children(root,'footprint'):
        ref=next((x[2] for x in children(f,'property') if len(x)>2 and x[1]=='Reference'),None)
        if ref is None:ref=next((x[2] for x in children(f,'fp_text') if len(x)>2 and x[1]=='reference'),None)
        for pad in children(f,'pad'):
            pn=child(pad,'net',False);name='' if pn is None else netname(pad,nets) if len(pn)==2 else str(pn[2]);raw_keys.append((ref,str(pad[1]),name))
    if sorted(pad_keys)!=sorted(raw_keys):raise ValueError('Native/parsed pad identity mismatch')
    tracks=0;vias=0
    for item in board.GetTracks():
        name=item.GetNetname()
        if isinstance(item,p.PCB_VIA):
            vias+=1;geom=via_geometry(p,board,item)
            if not geom['full_span']:raise ValueError('Partial span existing via requires special review')
            x,y=xy(item.GetPosition());report['obstacles'].append({'type':'circle','x':x,'y':y,'radius':math.ceil(geom['diameter_mm']*500000)/1000000,'layers':layers,'source':'existing_via','net':name})
        elif isinstance(item,p.PCB_TRACK) and not isinstance(item,p.PCB_ARC):
            tracks+=1;a,b=xy(item.GetStart()),xy(item.GetEnd());lay=board.GetLayerName(item.GetLayer());report['obstacles'].append({'type':'segment','x1':a[0],'y1':a[1],'x2':b[0],'y2':b[1],'width':mm(item.GetWidth()),'layers':[lay],'source':'existing_track','net':name})
        else:raise ValueError('Unexpected unsupported track')
    if tracks!=sum(o['kind']=='segment' for o in parsed['objects'].values()) or vias!=sum(o['kind']=='via' for o in parsed['objects'].values()):raise ValueError('Native/parsed object count mismatch')
    if sha(path)!=source:raise ValueError('Source changed during extraction')
    report['counts']={'pads':pad_count,'tracks':tracks,'vias':vias};report['native_version']=str(p.GetBuildVersion());report['limitations']=['Conservative native pad envelopes, not exact polygons','Only simple SMD endpoints, existing straight tracks and full-stack vias','No zones, keepouts, irregular outlines, slots, custom padstacks or arcs','Engineer must review geometry, stackup, constraints and net classification']
    return report

def inspect(path):
    from native_worker import invoke
    return invoke('layout_native_v38','_inspect_native_v38',(Path(path).resolve(),))

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    parser.exit(0, "Internal native geometry module; use layout_v38.py geometry.\n")
