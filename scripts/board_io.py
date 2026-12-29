#!/usr/bin/env python3
"""KiCad pcbnew (SWIG) board adapter for KiCad 9/10 Python environment."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]

def pcb():
    try:import pcbnew;return pcbnew
    except ImportError:raise RuntimeError('pcbnew missing. Use /usr/bin/python3 with python3-kicad installed or KiCad Python scripting environment.')
def _export_native(boardpath,out):
    p=pcb();b=p.LoadBoard(str(boardpath));rs=b.GetBoardEdgesBoundingBox();
    if rs.GetWidth()<=0 or rs.GetHeight()<=0:raise RuntimeError('Missing/invalid Edge.Cuts outline')
    board=[p.ToMM(rs.GetX()),p.ToMM(rs.GetY()),p.ToMM(rs.GetRight()),p.ToMM(rs.GetBottom())]
    footprints=[];nets={}
    for f in b.GetFootprints():
        r=f.GetReference();bb=f.GetBoundingBox(False,False);pos=f.GetPosition();ang=f.GetOrientationDegrees()
        # box center may differ from footprint anchor. approximate size with orientation correction.
        w,h=p.ToMM(bb.GetWidth()),p.ToMM(bb.GetHeight())
        if round(ang/90)%2:w,h=h,w
        footprints.append({'ref':r,'x':p.ToMM(pos.x),'y':p.ToMM(pos.y),'width':max(0.1,w),'height':max(0.1,h),'rotation':float(ang),'locked':bool(f.IsLocked())})
        for pad in f.Pads():
            name=pad.GetNetname()
            if name:nets.setdefault(name,set()).add(r)
    data={'source_board':str(Path(boardpath).resolve()),'board':board,'footprints':footprints,'nets':[{'name':k,'refs':sorted(v)} for k,v in sorted(nets.items()) if len(v)>1], 'warnings':['Footprint bounding boxes approximate silkscreen/pads, not authoritative courtyard/clearance; run KiCad DRC.']}
    Path(out).write_text(json.dumps(data,indent=2),encoding='utf8');print('Exported',len(footprints),'footprints',len(nets),'nets to',out)
def _apply_native(boardpath,candidate,out):
    if Path(boardpath).resolve()==Path(out).resolve():raise RuntimeError('Refusing to overwrite source board')
    p=pcb();b=p.LoadBoard(str(boardpath))
    if any(True for _ in b.GetTracks()):raise RuntimeError('Existing copper tracks/vias detected: refusing to move footprints on routed board')
    data=json.loads(Path(candidate).read_text(encoding='utf-8'))
    if data.get('schema')!='kicad-auto-layout-v2-placement-1':raise ValueError('Invalid placement candidate schema')
    actual={f.GetReference():f for f in b.GetFootprints()};requested={f['ref']:f for f in data['footprints']}
    if set(requested)!=set(actual):raise RuntimeError('Footprint reference mismatch')
    for ref,f in actual.items():
        target=requested[ref];current=f.GetPosition();new=p.VECTOR2I(p.FromMM(target['x']),p.FromMM(target['y']))
        newangle=float(target.get('rotation',0)); oldangle=float(f.GetOrientationDegrees())
        if (f.IsLocked() or ref in data.get('locked_refs',[])) and (new!=current or abs(newangle-oldangle)>0.01):raise RuntimeError('Locked footprint moved: '+ref)
    for ref,f in actual.items():
        t=requested[ref];f.SetPosition(p.VECTOR2I(p.FromMM(t['x']),p.FromMM(t['y'])));f.SetOrientationDegrees(float(t.get('rotation',0)))
    p.SaveBoard(str(out),b);print('Saved candidate',out,'-- RUN DRC BEFORE ACCEPTANCE')
def export(boardpath,out):
    from native_worker import output_call
    if Path(boardpath).resolve()==Path(out).resolve():raise RuntimeError('Refusing to overwrite source board')
    output_call('board_io','_export_native',(boardpath,),out)
    print('Exported geometry to',out,'-- native review required')
def apply(boardpath,candidate,out):
    from native_worker import output_call
    if Path(boardpath).resolve()==Path(out).resolve():raise RuntimeError('Refusing to overwrite source board')
    if Path(candidate).resolve()==Path(out).resolve():raise RuntimeError('Refusing to overwrite candidate input')
    output_call('board_io','_apply_native',(boardpath,candidate),out)
    print('Saved candidate',out,'-- RUN DRC BEFORE ACCEPTANCE')
def main():
    ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='cmd',required=True)
    e=sub.add_parser('export');e.add_argument('board');e.add_argument('-o','--output',required=True)
    a=sub.add_parser('apply');a.add_argument('board');a.add_argument('candidate');a.add_argument('-o','--output',required=True)
    z=ap.parse_args()
    try:
        if z.cmd=='export':export(z.board,z.output)
        else:apply(z.board,z.candidate,z.output)
    except Exception as exc:print('ERROR:',exc,file=sys.stderr);sys.exit(2)
if __name__=='__main__':main()
