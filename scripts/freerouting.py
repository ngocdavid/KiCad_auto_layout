#!/usr/bin/env python3
"""Call external Freerouting jar on existing DSN; does NOT import SES into KiCad."""
import argparse,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('dsn');p.add_argument('--jar',required=True);p.add_argument('-o','--output',required=True);p.add_argument('--timeout',type=int,default=3600);a=p.parse_args()
for path in (a.dsn,a.jar):
    if not Path(path).is_file():p.error('missing file: '+path)
if Path(a.output).resolve()==Path(a.dsn).resolve():p.error('output cannot overwrite DSN')
cmd=['java','-jar',str(Path(a.jar).resolve()),'-de',str(Path(a.dsn).resolve()),'-do',str(Path(a.output).resolve())]
print('Running',cmd,flush=True)
try:r=subprocess.run(cmd,timeout=a.timeout)
except subprocess.TimeoutExpired:print('Freerouting timeout',file=sys.stderr);sys.exit(3)
if r.returncode or not Path(a.output).exists():print('Routing failed/no SES generated',file=sys.stderr);sys.exit(2)
print('SES created:',a.output,'; import it using KiCad PCB Editor, then run DRC')
