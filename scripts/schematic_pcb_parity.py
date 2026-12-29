#!/usr/bin/env python3
"""Compare KiCad generic XML netlist refs/pads/nets to placement_geometry_export export.
Power symbols and intentionally excluded symbols are treated as warnings, not new nets.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse,json,sys
from pathlib import Path
from netlist_audit import parse_xml

def compare(xml,board_json,ignore_refs=()):
 comps,nets,issues=parse_xml(xml);board=json.loads(Path(board_json).read_text(encoding='utf-8'));skip=set(ignore_refs)
 expected={(ref,pin):name for name,pairs in nets.items() for ref,pin in pairs if ref not in skip}
 actual={}
 for f in board['footprints']:
  for pad in f.get('pads',[]):
   if pad.get('net'):actual[(f['ref'],str(pad['number']))]=pad['net']
 errors=[]
 # KiCad's generated names can be unequal across imports; compare connectivity by grouping all pairs.
 exp_groups={frozenset(p for p in pairs if p[0] not in skip) for pairs in nets.values() if len([p for p in pairs if p[0] not in skip])>=2}
 actual_groups={frozenset((r,str(n)) for r,n in items) for items in
                ([tuple(x) for x in net.get('pins',[])] for net in board.get('nets',[])) if len(items)>=2}
 missing=exp_groups-actual_groups;extra=actual_groups-exp_groups
 for group in sorted(missing,key=str):errors.append({'code':'SCHEMATIC_NET_NOT_MATCHED','pins':sorted([list(x) for x in group])})
 for group in sorted(extra,key=str):errors.append({'code':'BOARD_NET_NOT_MATCHED','pins':sorted([list(x) for x in group])})
 schematic_refs={ref for ref,entry in comps.items() if entry.get('footprint') and ref not in skip}
 board_refs={f['ref'] for f in board['footprints'] if f['ref'] not in skip}
 for ref in sorted(schematic_refs-board_refs):errors.append({'code':'BOARD_FOOTPRINT_MISSING','ref':ref})
 for ref in sorted(board_refs-schematic_refs):errors.append({'code':'BOARD_REF_NOT_IN_SCHEMATIC','ref':ref})
 return {'schema':'kicad-auto-layout-v2.6-parity-1','passed':not errors,'errors':errors,'warnings':[i for i in issues if i['level']=='warning'],'caution':'Uses raw pin groups; net-ties, alternate pin mappings and excluded components require engineer review.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('netlist_xml');p.add_argument('board_json');p.add_argument('--ignore-ref',action='append',default=[]);p.add_argument('-o','--output',required=True);a=p.parse_args()
 r=compare(a.netlist_xml,a.board_json,a.ignore_ref);Path(a.output).write_text(json.dumps(r,indent=2)+'\n', encoding='utf-8');print('PARITY', 'PASS' if r['passed'] else 'FAIL',len(r['errors']));sys.exit(0 if r['passed'] else 2)
if __name__=='__main__':main()
