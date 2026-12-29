#!/usr/bin/env python3
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from constraint_compiler.compiler import classify,screen
p=argparse.ArgumentParser();p.add_argument('net');p.add_argument('--rise-ns',type=float);p.add_argument('--er-eff',type=float);p.add_argument('--length-mm',type=float);a=p.parse_args()
r={'net':a.net,'suggested_class':classify(a.net),'classification_status':'REQUIRES_EXPERT_REVIEW'}
try:r['screening']=screen(a.rise_ns,a.er_eff,a.length_mm) if None not in (a.rise_ns,a.er_eff,a.length_mm) else {'status':'UNKNOWN'}
except ValueError as e:p.error(str(e))
print(json.dumps(r,indent=2))
