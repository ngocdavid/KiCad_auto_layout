#!/usr/bin/env python3
"""Export KiCad XML through installed native CLI; fail closed on unsupported format."""
import argparse,hashlib,json,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engineering.core import netlist

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def export(schematic,out,cli='kicad-cli'):
    schematic=Path(schematic).resolve();out=Path(out).resolve()
    ver=subprocess.run([cli,'version'],capture_output=True,text=True,timeout=30)
    if ver.returncode or not ver.stdout.strip():raise ValueError('Native CLI version unavailable')
    help_result=subprocess.run([cli,'sch','export','netlist','--help'],capture_output=True,text=True,timeout=30)
    if help_result.returncode or 'kicadxml' not in (help_result.stdout+help_result.stderr).lower():raise ValueError('Installed CLI did not advertise kicadxml; consult native help')
    from workflow import source_tree,tree_digest
    tree_before=tree_digest(source_tree(schematic.parent));before=sha(schematic);out.mkdir(parents=True,exist_ok=False); xml=out/'netlist.xml'
    cmd=[cli,'sch','export','netlist','--format','kicadxml','-o',str(xml),str(schematic)]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=300)
    if r.returncode or not xml.is_file() or before!=sha(schematic) or tree_before!=tree_digest(source_tree(schematic.parent)):raise ValueError('Native export failed or schematic changed: '+r.stderr[-1000:])
    pins=netlist(xml)
    report={'schema':'native-netlist-export-3.4','status':'EXPORTED','exit_code':r.returncode,'kicad_cli_version':ver.stdout.strip(),'command':cmd,'schematic_sha256':before,'source_tree_sha256':tree_before,'netlist_sha256':sha(xml),'pin_count':len(pins),'native_erc':'NOT_RUN'}
    (out/'netlist_export.json').write_text(json.dumps(report,indent=2)+'\n', encoding='utf-8');return report
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--schematic',required=True);a.add_argument('--out-dir',required=True);a.add_argument('--kicad-cli',default='kicad-cli');z=a.parse_args()
    try:print(export(z.schematic,z.out_dir,z.kicad_cli)['status'])
    except (OSError,ValueError,ET.ParseError,subprocess.TimeoutExpired) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
