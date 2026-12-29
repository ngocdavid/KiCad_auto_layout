#!/usr/bin/env python3
"""Freerouting CLI wrapper with configurable optimizer passes; no SES import."""
import argparse,subprocess,sys,json,shutil
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('dsn');p.add_argument('--jar',required=True);p.add_argument('-o','--output',required=True)
 p.add_argument('--max-passes',type=int,default=10);p.add_argument('--timeout',type=int,default=3600)
 p.add_argument('--report',required=True);a=p.parse_args()
 src=Path(a.dsn).resolve();jar=Path(a.jar).resolve();dst=Path(a.output).resolve();report=Path(a.report).resolve()
 if not src.is_file() or not jar.is_file():p.error('DSN/JAR not found')
 if dst==src or dst.exists():p.error('Output must be new and cannot overwrite source')
 if a.max_passes<0 or a.max_passes>500:p.error('max-passes must be 0..500')
 java=shutil.which('java')
 if not java:p.error('Java runtime not found')
 cmd=[java,'-jar',str(jar),'-de',str(src),'-do',str(dst),'-mp',str(a.max_passes)]
 try:
  done=subprocess.run(cmd,timeout=a.timeout,capture_output=True,text=True)
  result={'command':cmd,'exit_code':done.returncode,'stdout_tail':done.stdout[-4000:],'stderr_tail':done.stderr[-4000:],
          'ses_created':dst.is_file(),'note':'SES is not a KiCad PCB. Import in KiCad, then DRC and review.'}
 except subprocess.TimeoutExpired as e:
  result={'command':cmd,'error':'timeout','timeout_sec':a.timeout,'ses_created':False}
 report.parent.mkdir(parents=True,exist_ok=True);report.write_text(json.dumps(result,indent=2), encoding='utf-8');print(json.dumps(result,indent=2))
 if not result['ses_created'] or result.get('exit_code')!=0:sys.exit(2)
if __name__=='__main__':main()
