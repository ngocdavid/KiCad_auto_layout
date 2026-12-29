#!/usr/bin/env python3
"""Read-only exact-pin netlist assertions; does not replace native ERC or datasheet review."""
import argparse,sys,json,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engineering.core import netlist,topology,validate_profile_keys

def run(schematic,xml,profile):
    raw=Path(profile).read_bytes();p=json.loads(raw)
    validate_profile_keys(p)
    checks=topology(netlist(xml),p.get('topology',[]));ids=[c['id'] for c in checks]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate check ID')
    return {'schema':'schematic-topology-audit-3.4','schematic_sha256':hashlib.sha256(Path(schematic).read_bytes()).hexdigest(),'netlist_sha256':hashlib.sha256(Path(xml).read_bytes()).hexdigest(),'profile_sha256':hashlib.sha256(raw).hexdigest(),'checks':checks,'status':'UNKNOWN' if not checks else 'BLOCKED' if any(x['status']!='PASS' for x in checks) else 'ASSERTIONS_PASS_ONLY','native_erc':'NOT_RUN','limitations':['Pin equality/difference against supplied XML only; regenerate XML from exact schematic using installed native CLI, verify provenance and component values separately.']}

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--schematic',required=True);a.add_argument('--netlist',required=True);a.add_argument('--profile',required=True);a.add_argument('-o','--output',required=True);z=a.parse_args()
    try:
        r=run(z.schematic,z.netlist,z.profile);o=Path(z.output);o.parent.mkdir(parents=True,exist_ok=True)
        with o.open('x', encoding='utf-8') as f:json.dump(r,f,indent=2);f.write('\n')
        print(r['status']);sys.exit(0 if r['status']=='ASSERTIONS_PASS_ONLY' else 2)
    except (ValueError,KeyError,TypeError,OSError,ET.ParseError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
