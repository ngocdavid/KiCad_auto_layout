#!/usr/bin/env python3
"""Build an isolated KiCad 8/9 board-setup proposal, not a live project initializer."""
import argparse,json,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.routing_width_compile import compile_widths
from constraint_compiler.compiler import compile_profile
from routing_quality.board import load_board

def build(profile,out_dir,style=None,board=None):
    doc=json.loads(Path(profile).read_text(encoding='utf-8')); layers=doc['stackup']['layers']; raw=Path(profile).read_bytes()
    st=json.loads(Path(style).read_text(encoding='utf-8')) if style else None
    if board and load_board(board)['layers']!=layers:raise ValueError('Candidate stackup layers differ from existing board; formal redesign required')
    text,report=compile_widths(st,doc) if st else compile_profile(doc)
    p=Path(out_dir);p.mkdir(parents=True,exist_ok=False)
    (p/'candidate.kicad_dru').write_text(text, encoding='utf-8')
    (p/'constraint_report.json').write_text(json.dumps(report,indent=2)+'\n', encoding='utf-8')
    proposal={'schema':'board-setup-proposal-3.4','status':'CANDIDATE_UNVALIDATED','constraint_profile_sha256':hashlib.sha256(raw).hexdigest(),'layers':layers,'manufacturer_minimums':doc['manufacturer']['minimums'],'net_classes':st['classes'] if st else {},'net_mapping':st['net_classes'] if st else {},'board_sha256':load_board(board)['sha256'] if board else None,'required_next':['Confirm physical layer materials and geometry from supplier','Apply project setup only on a separate design copy','Verify actual effective netclasses and native Custom DRC syntax/test fixtures','Obtain approval before replacing any existing rules'],'no_project_files_modified':True}
    (p/'board_setup_proposal.json').write_text(json.dumps(proposal,indent=2)+'\n', encoding='utf-8');return proposal
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--constraint-profile',required=True);a.add_argument('--style');a.add_argument('--board');a.add_argument('--out-dir',required=True);z=a.parse_args()
    try:print(build(z.constraint_profile,z.out_dir,z.style,z.board)['status'])
    except (ValueError,KeyError,TypeError,OSError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
