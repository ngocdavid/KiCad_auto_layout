#!/usr/bin/env python3
"""Audit KiCad generic XML netlist with BOM; never invent missing sourcing evidence.

Generate netlist using `kicad-cli sch export netlist --format kicadxml -o ... file.kicad_sch`
(verify actual CLI --help as format tokens vary across versions).
"""
import argparse,csv,json,sys,xml.etree.ElementTree as ET
from pathlib import Path

def parse_xml(path):
 root=ET.parse(path).getroot(); comps={}; nodes={}; problems=[]
 for el in root.findall('./components/comp'):
  ref=el.attrib.get('ref','').strip(); val=(el.findtext('value') or '').strip()
  fp=(el.findtext('footprint') or '').strip();fields={}
  for f in el.findall('./fields/field'):
   fields[f.attrib.get('name','').strip().lower()]=(f.text or '').strip()
  lib=el.find('libsource'); part=lib.attrib.get('part','') if lib is not None else ''
  if not ref or ref in comps:problems.append({'level':'error','code':'REF_DUP_OR_EMPTY','ref':ref});continue
  comps[ref]={'value':val,'footprint':fp,'fields':fields,'symbol':part}
  if not fp:problems.append({'level':'error','code':'FOOTPRINT_MISSING','ref':ref})
  if not val:problems.append({'level':'warning','code':'VALUE_MISSING','ref':ref})
 for net in root.findall('./nets/net'):
  name=net.attrib.get('name',''); netnodes=[]
  for node in net.findall('node'):
   ref,pin=node.attrib.get('ref'),node.attrib.get('pin')
   if ref not in comps:problems.append({'level':'error','code':'NET_REF_UNKNOWN','ref':ref,'net':name})
   if ref and pin:netnodes.append((ref,pin))
  nodes[name]=sorted(netnodes)
 return comps,nodes,problems

def audit(xml, bom=None):
 comps,nets,issues=parse_xml(xml)
 if bom:
  with Path(bom).open(newline='',encoding='utf-8-sig') as f:
   reader=csv.DictReader(f);rows=list(reader);fields={s.lower().strip():s for s in (reader.fieldnames or [])}
  refs=set()
  refcol=next((fields[x] for x in ['references','reference','ref','designators'] if x in fields),None)
  mpncol=next((fields[x] for x in ['mpn','manufacturer part number','manufacturer_part_number'] if x in fields),None)
  for row in rows:
   if not refcol:break
   rr=[r.strip() for r in row[refcol].replace(';',',').split(',') if r.strip()]
   for r in rr:
    refs.add(r)
    if not mpncol or not row.get(mpncol,'').strip():issues.append({'level':'warning','code':'MPN_UNVERIFIED','ref':r})
  if not refcol:issues.append({'level':'error','code':'BOM_REF_COLUMN_MISSING'})
  for r in sorted(set(comps)-refs):issues.append({'level':'warning','code':'COMPONENT_NOT_IN_BOM','ref':r})
  for r in sorted(refs-set(comps)):issues.append({'level':'error','code':'BOM_REF_NOT_IN_SCHEMATIC','ref':r})
 return {'schema':'kicad-auto-layout-v2.6-netlist-audit-1','components':len(comps),'nets':len(nets),'netlist_components':comps,'net_pins':{k:[list(n) for n in v] for k,v in nets.items()},'issues':issues,'passed':not any(i['level']=='error' for i in issues),'limitations':['ERC is separate: a netlist audit is not a full electrical check.','MPN and datasheet correctness require independent evidence.']}

def main():
 p=argparse.ArgumentParser();p.add_argument('netlist_xml');p.add_argument('--bom');p.add_argument('-o','--output',required=True);args=p.parse_args()
 result=audit(args.netlist_xml,args.bom);Path(args.output).write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n', encoding='utf-8');print('Netlist components:',result['components'],'nets:',result['nets'],'issues:',len(result['issues']));sys.exit(0 if result['passed'] else 2)
if __name__=='__main__':main()
