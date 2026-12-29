#!/usr/bin/env python3
"""Evidence-based review checklist from KiCad XML netlist + design manifest.
NOT a replacement for datasheets, pinmux validation, ERC or electrical simulation.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse, json, sys
from pathlib import Path
from netlist_audit import parse_xml

REQUIRED_BLOCKS = ('power_input','power_regulation','power_domains','processor','clock','reset_boot','program_debug','decoupling','external_interfaces','protection')
EXTRA_SOC = ('dram','nonvolatile_storage','power_sequencing','high_speed_interfaces','thermal')
LEVELS = ('info','warning','error')

def audit(xml_path, manifest_path):
    comps, nets, parsing = parse_xml(xml_path)
    m=json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    issues=list(parsing)
    family=m.get('processor',{}).get('family','').lower()
    if family not in ('arm-mcu','arm-soc'):
        issues.append({'level':'error','code':'PROCESSOR_FAMILY_REQUIRED','detail':'processor.family must be arm-mcu or arm-soc'})
    part=m.get('processor',{}).get('mpn','').strip()
    if not part or part.upper() in ('TBD','UNKNOWN','PLACEHOLDER'):
        issues.append({'level':'error','code':'PROCESSOR_MPN_REQUIRED'})
    if not m.get('processor',{}).get('datasheet_revision'):
        issues.append({'level':'error','code':'DATASHEET_REVISION_REQUIRED'})
    blocks=m.get('blocks',{})
    required=REQUIRED_BLOCKS+(EXTRA_SOC if family=='arm-soc' else ())
    for name in required:
        b=blocks.get(name)
        if not isinstance(b,dict):
            issues.append({'level':'error','code':'BLOCK_MISSING','block':name});continue
        if b.get('status') not in ('verified','not_applicable','pending'):
            issues.append({'level':'error','code':'BLOCK_STATUS_INVALID','block':name});continue
        if b.get('status')=='not_applicable' and not b.get('justification'):
            issues.append({'level':'error','code':'N_A_UNJUSTIFIED','block':name})
        if b.get('status')=='pending':
            issues.append({'level':'warning','code':'BLOCK_PENDING','block':name})
        if b.get('status')=='verified' and not b.get('evidence'):
            issues.append({'level':'error','code':'BLOCK_EVIDENCE_REQUIRED','block':name})
        for ref in b.get('refs',[]):
            if ref not in comps:issues.append({'level':'error','code':'BLOCK_UNKNOWN_REF','block':name,'ref':ref})
    for domain in m.get('power_domains',[]):
        for key in ('name','nominal_v','max_current_ma','source','evidence'):
            if not domain.get(key) and domain.get(key)!=0:
                issues.append({'level':'error','code':'POWER_FIELD_REQUIRED','domain':domain.get('name','?'),'field':key})
        if any(not isinstance(domain.get(k), (int,float)) or domain.get(k)<=0 for k in ('nominal_v','max_current_ma')):
            issues.append({'level':'error','code':'POWER_VALUE_INVALID','domain':domain.get('name','?')})
    if not m.get('power_domains'):
        issues.append({'level':'error','code':'POWER_DOMAINS_REQUIRED'})
    for pin in m.get('critical_pin_assignments',[]):
        for key in ('ref','pin','signal','peripheral','evidence'):
            if not pin.get(key):issues.append({'level':'error','code':'PINMUX_FIELD_REQUIRED','field':key,'assignment':pin})
        ref,number=pin.get('ref'),str(pin.get('pin',''))
        if ref and number:
            actual=[name for name, nodes in nets.items() if (ref,number) in nodes]
            if not actual: issues.append({'level':'error','code':'PIN_NOT_IN_NETLIST','ref':ref,'pin':number})
            elif pin.get('net') and pin['net'] not in actual:
                issues.append({'level':'error','code':'PIN_NET_MISMATCH','ref':ref,'pin':number,'expected':pin['net'],'actual':actual})
    if not m.get('critical_pin_assignments'):
        issues.append({'level':'warning','code':'PINMUX_ASSIGNMENTS_EMPTY'})
    for x in m.get('open_decisions',[]):
        if x.get('blocking',True):issues.append({'level':'error','code':'UNRESOLVED_BLOCKING_DECISION','item':x.get('id','?')})
    passed=not any(i['level']=='error' for i in issues)
    return {'schema':'embedded-review-1','processor_family':family,'processor_mpn':part,
            'components':len(comps),'nets':len(nets),'issues':issues,'passed':passed,
            'limitations':['Manifest evidence is human-provided; this audit does not verify source authenticity.',
                           'No automatic guarantee of pin electrical compatibility, power integrity, clock or PCB manufacturability.',
                           'Pending warning blocks must be explicitly reviewed before stage approval.']}

def main():
    p=argparse.ArgumentParser();p.add_argument('netlist_xml');p.add_argument('manifest_json');p.add_argument('-o','--output',required=True)
    a=p.parse_args();result=audit(a.netlist_xml,a.manifest_json)
    Path(a.output).write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('Embedded schematic audit:', 'PASS (no errors)' if result['passed'] else 'FAIL',len(result['issues']),'issues')
    return 0 if result['passed'] else 2
if __name__=='__main__':sys.exit(main())
