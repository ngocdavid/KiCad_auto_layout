#!/usr/bin/env python3
"""Read-only runtime and report-structure verification, NOT PCB qualification."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse, hashlib, json, math, os, shutil, subprocess, tempfile
from pathlib import Path
from native_worker import invoke, output_call, timeout_seconds


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def count(v):
    return type(v) is int and v >= 0


def finite(v):
    return type(v) in (int,float) and math.isfinite(v)


def placement_details(d,digest=None):
    if digest is not None:require(d['source_sha256']==digest,'Placement source hash mismatch')
    refs={f['ref']:f for f in d['footprints']}
    require(len(refs)==len(d['footprints']), 'Duplicate footprint reference')
    pins={}
    for ref,f in refs.items():
        b=f['local_courtyard'];require(len(b)==4 and all(finite(x) for x in b) and b[0]<=b[2] and b[1]<=b[3], 'Invalid courtyard envelope')
        for p in f['pads']:
            if p['net']:pins.setdefault(p['net'],set()).add((ref,p['number']))
    nets={n['name']:n for n in d['nets']}
    require(len(nets)==len(d['nets']) and set(nets)==set(pins), 'Net inventory mismatch')
    for n,ps in pins.items():
        require({tuple(x) for x in nets[n]['pins']}==ps and set(nets[n]['refs'])=={r for r,_ in ps}, 'Pin/ref inventory mismatch')
    require(set(d['unverified_refs'])<=set(refs),'Unknown unverified reference')
    return {'footprints':len(refs),'pads':sum(len(f['pads']) for f in refs.values()),'nets':len(nets),'geometry_status':d['geometry_status'],'unverified_refs':d['unverified_refs']}


def routing_details(d,digest):
    require(d['source_sha256']==digest,'Source hash mismatch')
    obs=d['board']['obstacles'];vias=[x for x in obs if x['source']=='existing_via'];tracks=[x for x in obs if x['source']=='existing_track']
    require(d['via_count']==len(vias) and d['straight_track_count']==len(tracks),'Copper count mismatch')
    require(count(d['pad_count']) and count(d['arc_or_other_count']),'Invalid count')
    for v in vias:
        ds=v['diameter_by_layer_mm'];require(bool(ds) and all(finite(x) and x>0 for x in ds.values()) and v['diameter_mm']==max(ds.values()),'Invalid layer diameter')
    for t in tracks:require(finite(t['width']) and t['width']>0,'Invalid track width')
    return {'vias':len(vias),'straight_tracks':len(tracks),'arc_or_other_count':d['arc_or_other_count'],'pads':d['pad_count'],'geometry_status':d['board']['geometry_status']}


def metrics_details(d):
    require(count(d['vias']) and count(d['track_segments']) and finite(d['track_length_mm']) and d['track_length_mm']>=0,'Invalid metrics')
    return d


def run(board, cli='kicad-cli', exceptions=None, interpreter=None):
    board=Path(board).resolve();digest=sha(board)
    report={'board':str(board),'board_sha256':digest,'checks':{},'qualification':'SMOKE_ONLY_NOT_RELEASE','native_interpreter':interpreter or os.environ.get('PCB_AGENT_KICAD_PYTHON') or __import__('sys').executable}
    with tempfile.TemporaryDirectory() as td:
        for name,fn,validate in [('courtyard',lambda:output_call('placement_geometry_export','_export_native',(board,),Path(td)/'geometry.json',{'strict':False,'exceptions':exceptions},interpreter=interpreter),lambda d:placement_details(d,digest)),('routing_geometry',lambda:invoke('extract_board','_inspect_native',(board,),interpreter=interpreter),lambda d:routing_details(d,digest)),('track_metrics',lambda:invoke('quality','_metrics_native',(board,),interpreter=interpreter),metrics_details)]:
            try:report['checks'][name]={'status':'VALIDATED','details':validate(fn())}
            except Exception as exc:report['checks'][name]={'status':'TIMEOUT' if 'NATIVE_TIMEOUT' in str(exc) else 'FAIL','error':str(exc)}
        exe=shutil.which(cli)
        if exe:
            try:
                version=subprocess.run([exe,'version'],capture_output=True,timeout=20)
                report['cli_version']=version.stdout.decode('utf-8',errors='replace').strip()
                dest=Path(td)/'drc.json';r=subprocess.run([exe,'pcb','drc','--format','json','--severity-all','--exit-code-violations','-o',str(dest),str(board)],capture_output=True,timeout=min(240,timeout_seconds()))
                raw=json.loads(dest.read_text(encoding='utf-8'))
                require(r.returncode in (0,5) and isinstance(raw.get('violations'),list) and isinstance(raw.get('unconnected_items'),list),'Invalid DRC output')
                report['checks']['native_drc']={'status':'VALIDATED','exit_code':r.returncode,'violations':len(raw['violations']),'unconnected':len(raw['unconnected_items']),'note':'Execution and structure only, not DRC pass or parity'}
            except Exception as exc:report['checks']['native_drc']={'status':'TIMEOUT' if isinstance(exc,subprocess.TimeoutExpired) else 'FAIL','error':str(exc)}
        else:report['checks']['native_drc']={'status':'NOT_TESTED','reason':'kicad-cli unavailable'}
    report['source_unchanged']=sha(board)==digest
    if report['checks']['routing_geometry']['status']==report['checks']['track_metrics']['status']=='VALIDATED':
        r=report['checks']['routing_geometry']['details'];m=report['checks']['track_metrics']['details']
        if r['vias']!=m['vias'] or not r['straight_tracks']<=m['track_segments']<=r['straight_tracks']+r['arc_or_other_count']:
            report['checks']['track_metrics']['status']='FAIL';report['checks']['track_metrics']['error']='Cross-extractor count mismatch'
    report['validated']=report['source_unchanged'] and all(c['status']=='VALIDATED' for c in report['checks'].values()) and os.environ.get('PCB_AGENT_NATIVE_DISABLE_ASSERTS')!='1'
    return report


def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('board');a.add_argument('--kicad-cli',default='kicad-cli');a.add_argument('--kicad-python');a.add_argument('--exceptions');a.add_argument('-o','--output',required=True);z=a.parse_args()
    out=Path(z.output).resolve();board=Path(z.board).resolve()
    if out==board or (z.exceptions and out==Path(z.exceptions).resolve()):a.error('Output aliases input')
    report=run(board,z.kicad_cli,z.exceptions,z.kicad_python)
    out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,indent=2));return 0 if report['validated'] else 2
if __name__=='__main__':raise SystemExit(main())
