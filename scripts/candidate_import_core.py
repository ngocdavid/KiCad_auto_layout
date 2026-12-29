#!/usr/bin/env python3
"""Apply internal grid-router candidate to a COPY of a complete project; hard-gated by native KiCad DRC.

For KiCad 9/10 legacy pcbnew SWIG only. This tool never writes to the original.
"""
import argparse,hashlib,json,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]


def _apply_native(source,destination,board_rel,candidates,cli='kicad-cli',execute=False):
    source=Path(source).resolve();destination=Path(destination).resolve()
    board_rel=Path(board_rel)
    if not source.is_dir() or board_rel.is_absolute() or '..' in board_rel.parts or board_rel.suffix!='.kicad_pcb':raise ValueError('Require source project directory and relative .kicad_pcb filename')
    if destination==source or source in destination.parents or destination in source.parents or destination.exists():raise ValueError('Destination must be new, separate, non-nested project copy')
    board_path=source/board_rel
    if not board_path.exists():raise FileNotFoundError(board_path)
    doc=json.loads(Path(candidates).read_text(encoding='utf-8'))
    if doc.get('schema')!='kicad-routing-candidates-v2.6':raise ValueError('Invalid candidate schema')
    if not doc.get('all_routed'):raise ValueError('Candidate contains unrouted nets')
    if any(r['status'] not in ('CANDIDATE_ONLY','PROTECTED_SKIPPED') for r in doc['routes']):raise ValueError('Unroutable candidate')
    if any(r.get('vias') for r in doc['routes']):
        raise ValueError('Through-via candidate needs drill/stackup review; internal importer safely refuses automatic via application')
    digest=hashlib.sha256(board_path.read_bytes()).hexdigest()
    # Require full source hash on candidate to prevent stale application.
    if doc.get('source_sha256')!=digest:raise ValueError('Candidate source_sha256 does not match board; refuse stale plan')
    if not execute:return {'status':'DRY_RUN','destination':str(destination),'source_sha256':digest,'segments':sum(len(r['segments']) for r in doc['routes'])}
    try:import pcbnew as p
    except ImportError as e:raise RuntimeError('KiCad 9/10 pcbnew SWIG bindings unavailable. Do not use generic Python to apply.') from e
    if not shutil.which(cli):raise RuntimeError('kicad-cli not installed; no safe apply possible')
    shutil.copytree(source,destination)
    marker=destination/'REJECTED_CANDIDATE.txt'
    marker.write_text('Native candidate validation incomplete. Do not fabricate.\n',encoding='utf-8')
    target=destination/board_rel
    try:
        board=p.LoadBoard(str(target))
        for entry in doc['routes']:
            if entry['status']!='CANDIDATE_ONLY':continue
            net=board.FindNet(entry['net'])
            if net is None:raise ValueError(f"Net absent from board: {entry['net']}")
            for s in entry['segments']:
                if not (s['width']>0):raise ValueError('Invalid trace width')
                layer=board.GetLayerID(s['layer'])
                if layer<0:raise ValueError('Invalid copper layer')
                tr=p.PCB_TRACK(board)
                tr.SetStart(p.VECTOR2I(p.FromMM(s['x1']),p.FromMM(s['y1'])))
                tr.SetEnd(p.VECTOR2I(p.FromMM(s['x2']),p.FromMM(s['y2'])))
                tr.SetLayer(layer);tr.SetWidth(p.FromMM(s['width']));tr.SetNet(net);board.Add(tr)
            for via in entry['vias']:
                v=p.PCB_VIA(board)
                v.SetPosition(p.VECTOR2I(p.FromMM(via['x']),p.FromMM(via['y'])))
                # ONLY full stack through vias supported by the engine.
                if via['from_layer']==via['to_layer']:raise ValueError('Degenerate via')
                v.SetViaType(p.VIATYPE_THROUGH)
                v.SetLayerPair(p.F_Cu,p.B_Cu)
                v.SetWidth(p.FromMM(via['diameter']))
                # drill from actual board rules is mandatory - never guess drill size.
                raise ValueError('Via drill diameter requires explicitly reviewed manufacturer/board setting; candidate importer is trace-only until reviewed via implementation')
        p.SaveBoard(str(target),board)
        report=destination/'reports'/'candidate_native_drc.json';report.parent.mkdir(exist_ok=True)
        from importlib.util import spec_from_file_location,module_from_spec
        spec=spec_from_file_location('drc_diff',str(Path(__file__).resolve().parents[1]/'algorithms'/'drc_diff.py'))
        checker=module_from_spec(spec);spec.loader.exec_module(checker)
        def native_drc(boardfile,outfile):
            args=[cli,'pcb','drc','--format','json','--severity-all','--schematic-parity',
                  '--exit-code-violations','-o',str(outfile),str(boardfile)]
            result=subprocess.run(args,capture_output=True,text=True,timeout=240)
            if result.returncode not in (0,5) or not outfile.is_file():
                raise RuntimeError(f'KiCad DRC could not execute (exit {result.returncode}): {result.stderr[-700:]}')
            return json.loads(outfile.read_text(encoding='utf-8'))
        basepath=report.with_name('baseline_native_drc.json')
        baseline=native_drc(board_path,basepath)
        candidate=native_drc(target,report)
        outcome=checker.compare(baseline,candidate)
        if outcome['status']!='NO_REGRESSION':
            raise RuntimeError('Candidate introduces DRC violations or new unrouted connections: '+json.dumps(outcome))
        version=subprocess.run([cli,'version'],capture_output=True,text=True,timeout=20)
        if version.returncode!=0:raise RuntimeError('Cannot attest KiCad CLI version')
        outcome['kicad_cli_version']=version.stdout.strip()
        (report.parent/'drc_comparison.json').write_text(json.dumps(outcome,indent=2)+'\n', encoding='utf-8')
        marker.unlink()
        return {'status':'DRC_BASELINE_NO_REGRESSION_NOT_RELEASE',
                'candidate_board':str(target),'drc_report':str(report),
                'drc_comparison':outcome,'source_sha256':digest}
    except Exception:
        # Leave evidence in copied folder for forensic inspection; never publish as accepted.
        (destination/'REJECTED_CANDIDATE.txt').write_text('Candidate not validated; do not fabricate this board.\n', encoding='utf-8')
        raise


def apply(source,destination,board_rel,candidates,cli='kicad-cli',execute=False):
    # Always validate in the caller before any worker or output creation.
    dry=_apply_native(source,destination,board_rel,candidates,cli,False)
    if not execute:return dry
    from native_worker import invoke
    destination=Path(destination).resolve()
    try:return invoke('candidate_import_core','_apply_native',(source,destination,board_rel,candidates,cli,True))
    except BaseException:
        if destination.is_dir():
            (destination/'REJECTED_CANDIDATE.txt').write_text('Native worker failed or timed out. Candidate not accepted; do not fabricate.\n',encoding='utf-8')
        raise

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',required=True);p.add_argument('--destination',required=True)
    p.add_argument('--board',required=True,help='Relative .kicad_pcb inside project')
    p.add_argument('--candidates',required=True);p.add_argument('--kicad-cli',default='kicad-cli')
    p.add_argument('--apply',action='store_true',help='Without this flag, dry run only')
    a=p.parse_args()
    try:print(json.dumps(apply(a.project,a.destination,a.board,a.candidates,a.kicad_cli,a.apply),indent=2))
    except Exception as e:print('REJECTED:',e,file=sys.stderr);sys.exit(2)
if __name__=='__main__':main()
