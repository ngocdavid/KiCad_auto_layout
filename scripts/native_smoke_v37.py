#!/usr/bin/env python3
"""Separate headless read, native execution, and design violations. Never an approval gate."""
import argparse, hashlib, json, shutil, subprocess, tempfile, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from board_model import read,metrics,geometry

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def run(board,cli='kicad-cli',compare_native=False,exceptions=None,interpreter=None):
    started=time.perf_counter();board=Path(board).resolve();digest=sha(board);r={'source_sha256':digest,'board':str(board),'headless':{},'native_drc':{'status':'NOT_TESTED'},'native_parity':{'status':'NOT_TESTED'},'engineering_gate':'NOT_EVALUATED'}
    try:
        b=read(board);m=metrics(b);g=geometry(b);r['headless']={'status':g['status'],'metrics':m,'footprints':len(g['footprints']),'pads':len(g['pads']),'named_nets_with_pads':len({p['net'] for p in g['pads'] if p['net']}),'outer_copper_pads':sum(bool(set(p['layers'])&{'F.Cu','B.Cu'}) for p in g['pads']),'unsupported':g['unsupported'],'capabilities':g['capabilities']}
    except (ValueError,OSError,KeyError,TypeError,ArithmeticError) as exc:r['headless']={'status':'FAIL','error':str(exc)}
    exe=shutil.which(cli)
    if exe:
        with tempfile.TemporaryDirectory(prefix='pcb-v37-drc-') as td:
            out=Path(td)/'drc.json'
            try:
                p=subprocess.run([exe,'pcb','drc','--severity-all','--format','json','--exit-code-violations','-o',str(out),str(board)],capture_output=True,encoding='utf-8',errors='replace',timeout=180)
                d=json.loads(out.read_text(encoding='utf-8'));v=d['violations'];u=d['unconnected_items']
                if p.returncode not in (0,5) or not isinstance(v,list) or not isinstance(u,list):raise ValueError('Invalid native DRC execution/report')
                r['native_drc']={'status':'NATIVE_CHECK_EXECUTED','exit':p.returncode,'violations':len(v),'unconnected':len(u),'report_sha256':sha(out),'zero_reported_issues':not v and not u and p.returncode==0,'caveat':'No schematic parity; not approval or engineering qualification'}
            except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as exc:r['native_drc']={'status':'FAIL_OR_TIMEOUT','error':str(exc)}
    if compare_native:
        from native_smoke_v362 import run as old_run
        try:
            nr=old_run(board,cli,exceptions,interpreter);r['native_parity']={'status':'REVIEW_REQUIRED','native_checks':nr}
            h=r['headless'].get('metrics',{});n=nr['checks'].get('track_metrics',{})
            if h.get('status')=='READ_VALIDATED' and n.get('status')=='VALIDATED':
                nd=n['details']; pairs={'vias':h['vias']==nd['vias'],'segments':h['track_segments']==nd['track_segments']};length=nd.get('track_length_mm')
                if isinstance(length,(int,float)):pairs['length_within_0.01_mm']=abs(h['track_length_mm']-length)<=.01
                r['native_parity']['metrics_comparison']=pairs;r['native_parity']['status']='METRICS_MATCH' if all(pairs.values()) and 'length_within_0.01_mm' in pairs else 'MISMATCH_OR_INCOMPLETE'
            head=r['headless'];placement=nr['checks'].get('courtyard',{});routing=nr['checks'].get('routing_geometry',{});counts={}
            if placement.get('status')=='VALIDATED':
                detail=placement['details'];counts.update(footprints=head.get('footprints')==detail['footprints'],pads=head.get('pads')==detail['pads'],named_nets=head.get('named_nets_with_pads')==detail['nets'])
            if routing.get('status')=='VALIDATED':
                detail=routing['details'];counts.update(outer_copper_pads=head.get('outer_copper_pads')==detail['pads'],vias=h.get('vias')==detail['vias'],straight_tracks=h.get('straight_tracks')==detail['straight_tracks'])
            r['native_parity']['inventory_comparison']=counts
            r['native_parity']['inventory_status']='COUNT_MISMATCH' if any(not v for v in counts.values()) else 'COUNTS_MATCH_ONLY' if counts else 'NOT_TESTED'
            if any(not v for v in counts.values()):r['native_parity']['status']='MISMATCH_OR_INCOMPLETE'
        except Exception as exc:r['native_parity']={'status':'FAIL','error':str(exc)}
    r['source_unchanged']=sha(board)==digest;r['elapsed_seconds']=round(time.perf_counter()-started,3)
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('board');p.add_argument('--kicad-cli',default='kicad-cli');p.add_argument('--compare-native',action='store_true');p.add_argument('--exceptions');p.add_argument('--kicad-python');p.add_argument('-o',required=True);a=p.parse_args()
    out=Path(a.o).resolve();board=Path(a.board).resolve()
    if out==board or (a.exceptions and out==Path(a.exceptions).resolve()):p.error('Output aliases input')
    r=run(board,a.kicad_cli,a.compare_native,a.exceptions,a.kicad_python)
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2);f.write('\n')
    print(json.dumps(r,indent=2));raise SystemExit(0 if r['source_unchanged'] and r['headless']['status'] in ('READ_VALIDATED','READ_PARTIAL') and r['headless']['metrics']['status']=='READ_VALIDATED' and r['native_drc']['status']=='NATIVE_CHECK_EXECUTED' and (not a.compare_native or r['native_parity']['status']=='METRICS_MATCH') else 2)
