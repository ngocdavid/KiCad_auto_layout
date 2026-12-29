#!/usr/bin/env python3
"""Runs native KiCad DRC and records raw report and exit status."""
import argparse, json, shutil, subprocess, sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('board');p.add_argument('-o','--output',required=True);args=p.parse_args()
board=Path(args.board).resolve();out=Path(args.output).resolve();out.parent.mkdir(parents=True,exist_ok=True)
report=out.with_suffix('.drc.txt');cli=shutil.which('kicad-cli')
result={'board':str(board),'report':str(report),'command':None,'exit_code':None,'status':'blocked'}
if not board.exists():result['error']='Board not found'
elif not cli:result['error']='kicad-cli not found'
else:
    cmd=[cli,'pcb','drc','--exit-code-violations','-o',str(report),str(board)];result['command']=cmd
    try:
        proc=subprocess.run(cmd,capture_output=True,text=True,timeout=240);result.update(exit_code=proc.returncode,stdout=proc.stdout,stderr=proc.stderr,status='passed' if proc.returncode==0 else 'failed')
    except subprocess.TimeoutExpired:result['error']='KiCad DRC timed out'
out.write_text(json.dumps(result,indent=2), encoding='utf-8');print(json.dumps(result,indent=2));sys.exit(0 if result['status']=='passed' else 2)
