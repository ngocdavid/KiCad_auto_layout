#!/usr/bin/env python3
"""Convert engineer-reviewed CSV rows into typed workflow evidence.

This tool does NOT approve or verify design physics. A reviewer must supply
non-empty rationale and source for every row; all decisions remain human claims.
"""
import argparse,csv,json,sys,hashlib
from pathlib import Path
SCHEMAS={'pinmux':'pinmux-review-1','power_budget':'power-budget-review-1',
         'placement_report':'placement-review-1','return_path_review':'return-path-review-1',
         **{k:k+'-1' for k in ('component_review','footprint_review','mechanical_review','routing_report','comparison_report')}}
REVIEW_LIST_KINDS={'component_review','footprint_review','mechanical_review','routing_report','comparison_report'}

def create(kind,reviewer,source,rows,input_sha256=None):
 if kind not in SCHEMAS:raise ValueError('Unknown review kind')
 if not reviewer.strip() or not source.strip():raise ValueError('Reviewer and source required')
 if not rows:raise ValueError('Empty review evidence')
 out=[]
 for row in rows:
  ident=(row.get('id') or '').strip();decision=(row.get('decision') or '').strip()
  evidence=(row.get('evidence') or '').strip()
  if not ident or decision not in ('ACCEPTED','NOT_APPLICABLE') or not evidence:
   raise ValueError('Every item needs id, ACCEPTED/NOT_APPLICABLE, and evidence')
  ep=Path(evidence).resolve()
  if not ep.is_file() or ep.stat().st_size==0:raise ValueError('Evidence must name an existing nonempty source file: '+evidence)
  out.append({'id':ident,'decision':decision,'evidence':{'path':str(ep),'sha256':hashlib.sha256(ep.read_bytes()).hexdigest()}})
 if len({x['id'] for x in out})!=len(out):raise ValueError('Duplicate review item IDs')
 if kind in ('placement_report','return_path_review') and (not input_sha256 or len(input_sha256)!=64):
  raise ValueError('Board-bound review requires input_sha256')
 doc={'schema':SCHEMAS[kind],'status':'REVIEWED','reviewer':reviewer,'source':source,
         'limitation':'Human attestations only; not proof of datasheet or layout compliance'}
 if kind in REVIEW_LIST_KINDS:doc['findings']=out
 else:doc.update({'items':out,'input_sha256':input_sha256})
 return doc

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('kind',choices=SCHEMAS);p.add_argument('--input-csv',type=Path,required=True)
 p.add_argument('--reviewer',required=True);p.add_argument('--source',required=True)
 p.add_argument('--board',type=Path,help='Required for placement and return-path review')
 p.add_argument('-o','--output',type=Path,required=True);args=p.parse_args()
 with args.input_csv.open(newline='',encoding='utf-8-sig') as f:
  reader=csv.DictReader(f)
  if not {'id','decision','evidence'} <= set(reader.fieldnames or []):raise ValueError('CSV needs id, decision, evidence columns')
  board_hash=hashlib.sha256(args.board.read_bytes()).hexdigest() if args.board else None
 result=create(args.kind,args.reviewer,args.source,list(reader),board_hash)
 args.output.parent.mkdir(parents=True,exist_ok=True)
 args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n', encoding='utf-8')
 print(args.output)
if __name__=='__main__':
 try:main()
 except (OSError,ValueError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
