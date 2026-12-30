#!/usr/bin/env python3
"""Read-only KiCad board geometry extractor for candidate routing.

Uses the KiCad pcbnew Python shipped with KiCad (legacy SWIG). Emits a JSON
manifest for engineer review, NOT a trusted routed-ready geometry model.
Default is fail-closed for outline/zone/keepout and complex geometry.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]

def mm(p,v):return round(float(p.ToMM(v)),6)
def xy(p,v):return [mm(p,v.x),mm(p,v.y)]
def bb(p,r):
    return [mm(p,r.GetX()),mm(p,r.GetY()),mm(p,r.GetRight()),mm(p,r.GetBottom())]
def layer_names(board,p):
    return [board.GetLayerName(getattr(p,x)) for x in ('F_Cu','B_Cu')]

def _inspect_native(path):
    path=Path(path)
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from common.kicad_compat import via_geometry
    try:import pcbnew as p
    except ImportError as exc:raise RuntimeError('pcbnew bindings missing; use KiCad Python interpreter') from exc
    board=p.LoadBoard(str(path))
    if board is None:raise ValueError('KiCad failed loading PCB')
    layers=layer_names(board,p)
    limits=bb(p,board.GetBoardEdgesBoundingBox())
    if limits[0]>=limits[2] or limits[1]>=limits[3]:raise ValueError('Board Edge.Cuts missing or invalid')
    obstacles=[];pad_nets={};unsupported=[];pad_info=[]
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            b=bb(p,pad.GetBoundingBox());name=pad.GetNetname()
            pl=[lay for lay in layers if pad.IsOnLayer(board.GetLayerID(lay))]
            ref=fp.GetReference();num=pad.GetNumber()
            if not pl:continue
            # Conservative pad bounds. Exact rotated/shape geometry NOT available here.
            entry={'type':'rect','x1':b[0],'y1':b[1],'x2':b[2],'y2':b[3],
                   'layers':pl,'source':'pad_bbox','ref':ref,'pin':num,'net':name}
            obstacles.append(entry)
            if name:pad_nets.setdefault(name,[]).append({'x':xy(p,pad.GetPosition())[0],
                'y':xy(p,pad.GetPosition())[1],'layers':pl,'ref':ref,'pin':num})
            pad_info.append({'ref':ref,'pin':num,'net':name,'layers':pl,'bbox':b})
    tracks_by_net=set();via_count=0;track_count=0;arc_count=0
    for item in board.GetTracks():
        name=item.GetNetname();tracks_by_net.add(name)
        if isinstance(item,p.PCB_VIA):
            pos=xy(p,item.GetPosition());geom=via_geometry(p,board,item);diam=geom['diameter_mm'];via_count+=1
            if not geom['full_span']:unsupported.append('partial_span_via_review_required')
            obstacles.append({'type':'circle','x':pos[0],'y':pos[1],'radius':diam/2,
                              'layers':layers,'source':'existing_via','net':name,**geom})
        elif isinstance(item,p.PCB_TRACK) and not isinstance(item,p.PCB_ARC):
            track_count+=1
            a=xy(p,item.GetStart());b=xy(p,item.GetEnd())
            obstacles.append({'type':'segment','x1':a[0],'y1':a[1],
                              'x2':b[0],'y2':b[1],'width':mm(p,item.GetWidth()),
                              'layers':[board.GetLayerName(item.GetLayer())],
                              'source':'existing_track','net':name})
        else:
            arc_count+=1
            unsupported.append('arc_or_other_track')
    # Conservatively flag ANY zones: filled and unfilled copper/keepout must be
    # reviewed and modeled before routing. No fabricated approximation to polygon fills.
    zones=board.Zones()
    zone_count=len(zones)
    if zone_count:unsupported.append(f'{zone_count}_zones_or_keepouts_unmodeled')
    nets=[];skipped={}
    for name,pads in sorted(pad_nets.items()):
        if name in tracks_by_net:
            skipped[name]='existing_copper_or_partial_route'
        elif len(pads)!=2:
            skipped[name]=f'{len(pads)}_pad_multi_terminal_or_singleton'
        elif not(set(pads[0]['layers']) & set(pads[1]['layers'])):
            skipped[name]='no_common_layer_requires_via'
        else:
            layer=next((l for l in layers if l in pads[0]['layers'] and l in pads[1]['layers']),None)
            nets.append({'name':name,'start':{'x':pads[0]['x'],'y':pads[0]['y'],'layer':layer},
                         'end':{'x':pads[1]['x'],'y':pads[1]['y'],'layer':layer},
                         'pins':[{'ref':x['ref'],'pin':x['pin']} for x in pads]})
    return {'schema':'kicad-geometry-v2.6','source_board':str(path.resolve()),
       'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
       'board':{'bounds':limits,'layers':layers,'obstacles':obstacles,
                'outline_kind':'UNVERIFIED','geometry_status':'UNVERIFIED',
                'has_unmodeled_zones':bool(zone_count),'has_unmodeled_keepouts':bool(zone_count)},
       'nets':nets,'skipped_nets':skipped,'pad_count':len(pad_info),'via_count':via_count,'straight_track_count':track_count,'arc_or_other_count':arc_count,
       'unsupported':sorted(set(unsupported+['board_outline_not_verified','clearance_approximated','pad_shapes_bbox_not_exact'])),
       'review_required':['Verify board outline is exact rectangle; cuts/slots excluded',
           'Check zones, keepouts, arcs and all via layer spans',
           'Approve pad endpoint access and routing grid alignment',
           'Review clearance, netclasses, padstack, stackup and existing copper',
           'Never claim this extractor replaces native KiCad DRC']}

def inspect(path):
    from native_worker import invoke
    return invoke('extract_board','_inspect_native',(path,))
def main():
    pa=argparse.ArgumentParser(description=__doc__)
    pa.add_argument('board');pa.add_argument('-o','--output',required=True);pa.add_argument('--backend',choices=['native','headless','ipc'],default='native');pa.add_argument('--ipc-socket',help='Optional KiCad IPC socket URI for --backend ipc')
    args=pa.parse_args()
    board=Path(args.board).resolve()
    if not board.is_file() or board.suffix!='.kicad_pcb':pa.error('Need existing .kicad_pcb')
    try:
        if args.backend=='headless':
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
            from board_model import read,geometry
            report=geometry(read(board))
        elif args.backend=='ipc':
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
            from board_model.ipc_adapter import read_board_ipc
            report=read_board_ipc(expected_board=board,socket_path=args.ipc_socket)
        else:report=inspect(board)
    except Exception as e:pa.error(str(e))
    dest=Path(args.output)
    if dest.resolve()==board:pa.error("Refusing to overwrite input board")
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.suffix.lower()!='.json':pa.error('Output must be a new JSON report')
    with dest.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2);f.write('\n')
    if args.backend in ('headless','ipc'):
        print(json.dumps({'status':report['status'],'backend':report.get('backend',args.backend),'report':str(dest),'routing_input_allowed':False}));return
    print(json.dumps({'status':'EXTRACTED_UNVERIFIED','pads':report['pad_count'],
                      'candidate_nets':len(report['nets']),'report':str(dest)}))
if __name__=='__main__':main()
