#!/usr/bin/env python3
"""Cross-platform core environment setup; never changes OS security policies."""
import argparse,subprocess,sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--python',default=sys.executable);p.add_argument('--venv',default=str(ROOT/'.venv'));p.add_argument('--dev',action='store_true');p.add_argument('--no-install',action='store_true');a=p.parse_args()
    subprocess.run([a.python,'-c','import sys,venv; assert sys.version_info >= (3,10)'],check=True,timeout=20)
    v=Path(a.venv).resolve();subprocess.run([a.python,'-m','venv',str(v)],check=True,timeout=180)
    exe=v/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if not a.no_install:subprocess.run([str(exe),'-m','pip','install','-r',str(ROOT/('requirements-dev.txt' if a.dev else 'requirements.txt'))],check=True,timeout=600)
    return subprocess.run([str(exe),str(ROOT/'scripts/doctor.py')],timeout=180).returncode
if __name__=='__main__':raise SystemExit(main())
