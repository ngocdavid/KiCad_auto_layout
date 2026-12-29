#!/usr/bin/env python3
"""Probe installed tools; availability is not a compatibility certification."""
import argparse,importlib.util,json,shutil,subprocess

def probe(cli='kicad-cli'):
    p=shutil.which(cli); result={'sexpr':'AVAILABLE','pcbnew_module':importlib.util.find_spec('pcbnew') is not None,'kipy_module':importlib.util.find_spec('kipy') is not None,'native_cli':'NOT_FOUND','native_validation':'NOT_RUN','ipc_connection':'NOT_TESTED','features':{}}
    if p:
        try:
            r=subprocess.run([p,'version'],capture_output=True,text=True,timeout=10);result['native_cli']='AVAILABLE' if r.returncode==0 and r.stdout.strip() else 'ERROR';result['version']=r.stdout.strip();result['path']=p
            for name,args in [('drc_json',['pcb','drc','--help']),('bom_variant',['sch','export','bom','--help'])]:
                h=subprocess.run([p,*args],capture_output=True,text=True,timeout=10);result['features'][name]={'help_ok':h.returncode==0,'json_token':'json' in h.stdout,'variant_token':'--variant' in h.stdout,'parity_token':'--schematic-parity' in h.stdout}
        except (OSError,subprocess.TimeoutExpired):result['native_cli']='ERROR'
    return result
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--kicad-cli',default='kicad-cli');z=a.parse_args();print(json.dumps(probe(z.kicad_cli),indent=2))
