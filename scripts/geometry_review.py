#!/usr/bin/env python3
"""Record engineer review of extracted geometry; does not bypass unsupported zones.

This script changes a JSON routing manifest, NEVER a PCB. The AI Agent MUST
not self-authorize the manual review. Treat signed/reviewed evidence as input
from the human designer, not as an automatic gate bypass.
"""
import argparse,hashlib,json,sys
from pathlib import Path

def review(data,reviewer,source,rectangle_verified=False):
    if not reviewer.strip():raise ValueError('Reviewer required')
    if not rectangle_verified:raise ValueError('Exact rectangular Edge.Cuts must be independently verified')
    board=data['board']
    if board.get('has_unmodeled_zones') or board.get('has_unmodeled_keepouts'):
        raise ValueError('Copper zone / keepout not modeled: cannot approve')
    if 'arc_or_other_track' in data.get('unsupported',[]):
        raise ValueError('Track arcs unsupported by extractor')
    if data['source_sha256']!=hashlib.sha256(Path(source).read_bytes()).hexdigest():
        raise ValueError('Board hash changed since extraction')
    board['outline_kind']='RECTANGLE_VERIFIED'
    board['geometry_status']='REVIEWED_CONSERVATIVE'
    data['geometry_review']={'reviewer':reviewer,'reviewed_source_sha256':data['source_sha256'],
        'scope':'candidate routing only; NOT a native DRC acceptance'}
    return data

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input');p.add_argument('--source-board',required=True)
    p.add_argument('--reviewer',required=True)
    p.add_argument('--verify-rectangular-outline',action='store_true')
    p.add_argument('-o','--output',required=True)
    a=p.parse_args()
    try:
        data=json.loads(Path(a.input).read_text(encoding='utf-8'))
        doc=review(data,a.reviewer,a.source_board,a.verify_rectangular_outline)
        Path(a.output).write_text(json.dumps(doc,indent=2)+'\n', encoding='utf-8')
        print('RECORDED geometry review; native DRC still mandatory')
    except Exception as e:print('REJECTED:',e,file=sys.stderr);sys.exit(2)
if __name__=='__main__':main()
