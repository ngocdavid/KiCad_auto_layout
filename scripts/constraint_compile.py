#!/usr/bin/env python3
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from constraint_compiler.compiler import compile_profile

def main():
 p=argparse.ArgumentParser(description='Generate isolated Custom DRC candidate; never installs into project')
 p.add_argument('profile',type=Path);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args()
 try:
  text,report=compile_profile(json.loads(a.profile.read_text(encoding='utf-8')))
  a.out_dir.mkdir(parents=True,exist_ok=False)
  (a.out_dir/'candidate.kicad_dru').write_text(text, encoding='utf-8');(a.out_dir/'constraint_report.json').write_text(json.dumps(report,indent=2)+'\n', encoding='utf-8')
 except (ValueError,KeyError,TypeError,OSError) as e:p.exit(2,f'ERROR: {e}\n')
if __name__=='__main__':main()
