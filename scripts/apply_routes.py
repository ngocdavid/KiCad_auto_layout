#!/usr/bin/env python3
"""V2.6 native KiCad candidate import, trace-only and gated by source hash + DRC.

Uses the internal trace-only importer with a verified candidate-manifest mapping.
THIS IS NOT safe for via candidates, complex nets or unverified engineering designs.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse,json,sys,tempfile
from pathlib import Path
from candidate_import_core import apply

def apply_routing(source,destination,board,candidates,cli='kicad-cli',execute=False):
    doc=json.loads(Path(candidates).read_text(encoding='utf-8'))
    if doc.get('schema')!='kicad-routing-candidates-v2.6':raise ValueError('Wrong v2.6 schema')
    if doc.get('status') not in ('CANDIDATE_ONLY','ALL_PROTECTED','EMPTY'):
        raise ValueError('Incomplete v2.6 routing; refuse importer')
    if doc.get('unrouted',0):raise ValueError('Unrouted candidate cannot be imported')
    if not doc.get('source_sha256'):raise ValueError('Source board hash required')
    for r in doc['routes']:
        if r['status'] not in ('CANDIDATE_ONLY','PROTECTED_SKIPPED'):raise ValueError('Unapproved route status')
        if r.get('vias'):raise ValueError('Via candidate requires native drill/stackup validated importer')
    core_manifest={'schema':'kicad-routing-candidates-v2.6',
        'all_routed':True,'source_sha256':doc['source_sha256'],'routes':doc['routes']}
    with tempfile.TemporaryDirectory(prefix='kicad-routing-') as directory:
        path=Path(directory)/'bridge.json';path.write_text(json.dumps(core_manifest), encoding='utf-8')
        return apply(source,destination,board,str(path),cli,execute)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project',required=True);ap.add_argument('--destination',required=True)
    ap.add_argument('--board',required=True,help='Path relative to project directory')
    ap.add_argument('--candidates',required=True);ap.add_argument('--kicad-cli',default='kicad-cli')
    ap.add_argument('--apply',action='store_true',help='Without flag: dry-run, no changes')
    a=ap.parse_args()
    try:print(json.dumps(apply_routing(a.project,a.destination,a.board,a.candidates,a.kicad_cli,a.apply),indent=2))
    except Exception as e:print('REJECTED:',e,file=sys.stderr);sys.exit(2)
if __name__=='__main__':main()
