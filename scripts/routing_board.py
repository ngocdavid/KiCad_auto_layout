#!/usr/bin/env python3
"""KiCad 9/10 pcbnew adapter: export routes and conservative merge on COPY.

No automatic reroute. Merge operations preserve copper geometry exactly.
Apply requires a clean-baseline and clean-candidate KiCad DRC run, unless
--review-only (default) is used. Never touches the input board.
"""
import argparse,json,sys,subprocess,shutil,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'algorithms'))
from routing_geometry import Segment,plan_merges,metrics


def load_pcbnew():
    try:import pcbnew as p;return p
    except ImportError:raise RuntimeError('pcbnew unavailable. Use KiCad 9/10 Python environment.')


def extract(p,board):
    tracks=[];mapping={};via_pts=set();vias=[];protect=set()
    for index,item in enumerate(board.GetTracks()):
        if isinstance(item,p.PCB_VIA):
            xy=(int(item.GetPosition().x),int(item.GetPosition().y));via_pts.add(xy)
            vias.append({'at':xy,'net':int(item.GetNetCode())});continue
        # Arc and special tracks: do not modify, protect endpoints.
        if not isinstance(item,p.PCB_TRACK) or type(item).__name__=='PCB_ARC':
            if hasattr(item,'GetStart') and hasattr(item,'GetEnd'):
                for pt in (item.GetStart(),item.GetEnd()):protect.add((int(pt.x),int(pt.y)))
            continue
        a=item.GetStart();b=item.GetEnd();id_=str(index)
        seg=Segment(id_,int(item.GetNetCode()),int(item.GetLayer()),int(item.GetWidth()),
                    (int(a.x),int(a.y)),(int(b.x),int(b.y)),bool(item.IsLocked()))
        tracks.append(seg);mapping[id_]=item
    # Do not merge over pad centers or vias, even when copper geometry would be unchanged.
    protect|=via_pts
    for f in board.GetFootprints():
        for pad in f.Pads():
            z=pad.GetPosition();protect.add((int(z.x),int(z.y)))
    return tracks,mapping,vias,protect


def run_drc(cli,board,report):
    cmd=[cli,'pcb','drc','--format','json','--severity-all','--exit-code-violations','-o',str(report),str(board)]
    result=subprocess.run(cmd,capture_output=True,text=True,timeout=300)
    if not report.is_file():raise RuntimeError('DRC did not produce report: '+result.stderr)
    data=json.loads(report.read_text(encoding='utf-8'))
    # Compare only completely clean boards; avoids accepting new violations.
    items=[(k,len(v)) for k,v in data.items() if isinstance(v,list) and k in ('violations','unconnected_items','schematic_parity')]
    if result.returncode!=0 or any(count for _,count in items):
        raise RuntimeError(f'DRC failed on {board} (exit {result.returncode}, sections={items}). Report: {report}')


def _prepare_native(src, staged=None):
    p=load_pcbnew();board=p.LoadBoard(str(src))
    if board is None:raise ValueError('Cannot load board')
    tracks,mapping,vias,protect=extract(p,board)
    ops=plan_merges(tracks,protect)
    if staged is not None:
        for op in ops:
            keep=mapping[op['keep_id']];removed=mapping[op['remove_id']]
            keep.SetStart(p.VECTOR2I(*op['start']));keep.SetEnd(p.VECTOR2I(*op['end']));board.Remove(removed)
        p.SaveBoard(str(staged),board)
    return {'metrics':metrics(tracks,len(vias)), 'ops':ops}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('board');ap.add_argument('-o','--output',required=True)
    ap.add_argument('--apply',action='store_true',help='Commit conservative geometric simplifications to output COPY after DRC')
    ap.add_argument('--report',help='Review JSON path (default <output>.route-review.json)')
    a=ap.parse_args();src=Path(a.board).resolve();dst=Path(a.output).resolve()
    if src==dst:ap.error('Never overwrite source board')
    if not src.is_file():ap.error('Missing input PCB')
    from native_worker import invoke
    pre=invoke('routing_board','_prepare_native',(src,));ops=pre['ops']
    report=Path(a.report).resolve() if a.report else dst.with_suffix('.route-review.json')
    data={'schema':'kicad-route-review-v2.6','source':str(src),'metrics':pre['metrics'],
          'safe_collinear_merge_candidates':ops,'applied':False,
          'notes':['No obstacle rerouting or trace beautification outside exact collinear merge.','Source board is never modified.']}
    if report in (src,dst):raise ValueError("Report must not overwrite board")
    report.parent.mkdir(parents=True,exist_ok=True)
    if a.apply:
        cli=shutil.which('kicad-cli')
        if not cli:raise RuntimeError('--apply requires kicad-cli for mandatory DRC')
        if dst.exists():raise RuntimeError('Refusing to overwrite existing candidate output')
        with tempfile.TemporaryDirectory(prefix='kicad-route-') as td:
            td=Path(td);run_drc(cli,src,td/'baseline.json')
            # Output path must belong to a copied KiCad project, to preserve .kicad_pro rules.
            if not dst.parent.is_dir():raise RuntimeError('Target directory missing: create copied KiCad project directory first')
            if not dst.with_suffix('.kicad_pro').is_file() and src.with_suffix('.kicad_pro').is_file():
                raise RuntimeError('Output project .kicad_pro missing; copy full project into target location before applying')
            candidate=td/src.name
            prepared=invoke('routing_board','_prepare_native',(src,candidate))
            if prepared['ops']!=ops:raise RuntimeError('Native merge plan changed; reject candidate')
            if not candidate.is_file():raise RuntimeError('Missing native candidate')
            # Validate in actual output project directory to load matching project rules.
            shutil.copy2(candidate,dst)
            try:run_drc(cli,dst,td/'candidate.json')
            except Exception:
                dst.unlink(missing_ok=True)
                raise
        data.update(applied=True,output_board=str(dst),merged_pairs=len(ops),drc_status='passed')
    report.write_text(json.dumps(data,indent=2), encoding='utf-8');print(json.dumps({'report':str(report),'merge_candidates':len(ops),'applied':a.apply},indent=2))

if __name__=='__main__':
    try:main()
    except Exception as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
