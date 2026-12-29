#!/usr/bin/env python3
"""Review KiCad BOM for purchasing completeness (not datasheet pinout verification)."""
import argparse,csv,json
from pathlib import Path

def audit(path,mpn_field='MPN'):
 with Path(path).open(newline='',encoding='utf-8-sig') as f:
  reader=csv.DictReader(f);headers=reader.fieldnames or [];rows=list(reader)
 norm={h.lower().strip():h for h in headers}
 aliases={'reference':['reference','references','ref','refs','designator'],'value':['value'],
  'footprint':['footprint'],'mpn':[mpn_field.lower(),'manufacturer part number','mfr part number','mfg part number','manufacturer_part_number'],
  'manufacturer':['manufacturer','mfr','mfg']}
 keys={k:next((norm[a] for a in vals if a in norm),None) for k,vals in aliases.items()}
 findings=[]
 for i,row in enumerate(rows,2):
  ref=(row.get(keys['reference']) or '').strip() if keys['reference'] else 'row '+str(i)
  for field in ('reference','value','footprint','mpn'):
   if not keys[field] or not (row.get(keys[field]) or '').strip():findings.append({'row':i,'ref':ref,'type':'missing_'+field})
 return {'rows':len(rows),'columns':headers,'fields':keys,'findings':findings,'pass':len(findings)==0,
  'note':'Does not validate supplier stock, footprint dimensions, polarity, pinout or lifecycle; review manufacturer datasheets manually.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('bom');p.add_argument('-o','--output',required=True);a=p.parse_args()
 result=audit(a.bom);Path(a.output).write_text(json.dumps(result,indent=2)+'\n', encoding='utf-8');print('BOM audit', 'PASS' if result['pass'] else 'REVIEW REQUIRED',len(result['findings']),'findings')
