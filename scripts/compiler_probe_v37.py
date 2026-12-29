#!/usr/bin/env python3
"""Candidate-only KiCad 10 native syntax/width fixture; does not unlock compiler."""
import argparse, json, shutil, subprocess, tempfile, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from constraint_compiler.compiler import compile_profile

def run(cli):
    exe=shutil.which(cli)
    if not exe:return {'status':'NOT_TESTED','reason':'kicad-cli unavailable','compiler_10':'BLOCKED'}
    version=subprocess.run([exe,'version'],capture_output=True,text=True,timeout=15,encoding='utf-8',errors='replace')
    if version.returncode or not version.stdout.strip().startswith('10.'):return {'status':'NOT_TESTED','reason':'Requires KiCad 10 CLI','compiler_10':'BLOCKED','version':version.stdout.strip()}
    profile=json.loads((ROOT/'examples/constraint_profile_v32.json').read_text(encoding='utf-8'));profile['stackup']['reviewed']=profile['manufacturer']['reviewed']=True;profile['rules']=[];profile['stackup']['layers']=['F.Cu','B.Cu'];profile['manufacturer']['minimums']['track_width']=.30
    # Exercise target 10 directly; this is a width-only diagnostic.
    profile['kicad_major']=10
    text,_=compile_profile(profile);checks=[]
    with tempfile.TemporaryDirectory(prefix='pcb-v37-probe-') as td:
        for name,width in [('positive','.40'),('negative','.20')]:
            folder=Path(td)/name;folder.mkdir();board=folder/'fixture.kicad_pcb';rules=folder/'fixture.kicad_dru';out=folder/'drc.json'
            board.write_text('(kicad_pcb (version 20240108) (generator pcbnew) (general (thickness 1.6)) (paper "A4") (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (44 "Edge.Cuts" user)) (net 0 "") (net 1 "N") (gr_rect (start 0 0) (end 20 20) (stroke (width 0.05) (type default)) (fill none) (layer "Edge.Cuts") (uuid "00000000-0000-0000-0000-000000000100")) (segment (start 3 3) (end 10 3) (width '+width+') (layer "F.Cu") (net 1) (uuid "00000000-0000-0000-0000-000000000001")))',encoding='utf-8');rules.write_text(text,encoding='utf-8')
            r=subprocess.run([exe,'pcb','drc','--format','json','--severity-all','--exit-code-violations','-o',str(out),str(board)],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
            try:
                doc=json.loads(out.read_text(encoding='utf-8'));violations=doc['violations'];width_errors=[v for v in violations if v.get('type')=='track_width']
                good=r.returncode in (0,5) and (bool(width_errors)==(name=='negative'))
            except (OSError,ValueError,KeyError,TypeError):good=False;width_errors=[]
            checks.append({'fixture':name,'status':'PASS' if good else 'FAIL','exit':r.returncode,'width_violation_count':len(width_errors),'stdout':r.stdout[-1000:],'stderr':r.stderr[-1000:]})
    return {'status':'WIDTH_PROBE_PASS' if all(x['status']=='PASS' for x in checks) else 'FAIL','checks':checks,'version':version.stdout.strip(),'compiler_10':'CANDIDATE_ENABLED_NATIVE_PROJECT_VALIDATION_REQUIRED','limitations':'Width only; no claim for netclasses, skew, other rules, parity or manufacturing.'}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--kicad-cli',default='kicad-cli');a=p.parse_args()
    try:r=run(a.kicad_cli);print(json.dumps(r,indent=2));raise SystemExit(0 if r['status']=='WIDTH_PROBE_PASS' else 2)
    except (OSError,subprocess.TimeoutExpired,ValueError) as e:print('ERROR:',e,file=sys.stderr);raise SystemExit(2)
