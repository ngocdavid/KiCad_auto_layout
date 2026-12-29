#!/usr/bin/env python3
"""Read-only native smoke check with real user-provided PCB; no full qualification."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse,hashlib,json,shutil,subprocess,tempfile
from pathlib import Path
from placement_geometry_export import export
from extract_board import inspect
from native_worker import invoke

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('board');a.add_argument('--kicad-cli',default='kicad-cli');a.add_argument('--exceptions');a.add_argument('-o','--output',required=True);z=a.parse_args()
    board=Path(z.board).resolve();out=Path(z.output).resolve()
    if out==board or (z.exceptions and out==Path(z.exceptions).resolve()):raise ValueError('Output aliases input')
    digest=sha(board);report={'board':str(board),'board_sha256':digest,'checks':{},'qualification':'SMOKE_ONLY_NOT_RELEASE'}
    with tempfile.TemporaryDirectory() as td:
        for name,fn in [('courtyard',lambda:export(board,Path(td)/'geometry.json',False,z.exceptions)),('routing_geometry',lambda:inspect(board)),('track_metrics',lambda:invoke('quality','_metrics_native',(board,)))]:
            try:
                data=fn();report['checks'][name]={'status':'EXECUTED','details':{'geometry_status':data.get('geometry_status'),'unverified_refs':data.get('unverified_refs',[]),'footprints':len(data.get('footprints',[]))} if name=='courtyard' else {'parsed':True}}
            except Exception as exc:report['checks'][name]={'status':'FAIL','error':str(exc)}
        cli=shutil.which(z.kicad_cli)
        if cli:
            try:
                dest=Path(td)/'drc.json';r=subprocess.run([cli,'pcb','drc','--format','json','--severity-all','--exit-code-violations','-o',str(dest),str(board)],capture_output=True,timeout=240)
                raw=json.loads(dest.read_text(encoding='utf-8'));valid=r.returncode in (0,5) and isinstance(raw.get('violations'),list) and isinstance(raw.get('unconnected_items'),list)
                report['checks']['native_drc']={'status':'EXECUTED' if valid else 'FAIL','exit_code':r.returncode,'violations':len(raw.get('violations',[])),'unconnected':len(raw.get('unconnected_items',[])),'note':'Execution only; no schematic parity or release claim'}
            except Exception as exc:report['checks']['native_drc']={'status':'FAIL','error':str(exc)}
        else:report['checks']['native_drc']={'status':'NOT_TESTED','reason':'kicad-cli unavailable'}
    report['source_unchanged']=sha(board)==digest
    out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2));return 0 if report['source_unchanged'] and all(c['status']=='EXECUTED' for c in report['checks'].values()) else 2
if __name__=='__main__':raise SystemExit(main())
