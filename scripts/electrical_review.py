#!/usr/bin/env python3
"""Review electrical/stackup profile against candidate net names; never edits PCB."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'algorithms'))
from electrical_rules import review

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('input',help='routing input JSON with nets and electrical object')
    a.add_argument('-o','--output',required=True)
    x=a.parse_args();data=json.loads(Path(x.input).read_text(encoding='utf-8'))
    r=review(data.get('electrical'),[n['name'] for n in data.get('nets',[])])
    out=Path(x.output);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(r,indent=2)+'\n', encoding='utf-8')
    print(r['status']);sys.exit(0 if not r['errors'] else 2)
if __name__=='__main__':main()
