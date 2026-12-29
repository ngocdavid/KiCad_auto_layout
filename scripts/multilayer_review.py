#!/usr/bin/env python3
"""Create stage-specific evidence checklist, never auto-pass a rule."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=int,choices=range(1,6),required=True);p.add_argument('-o',type=Path,required=True);a=p.parse_args()
cat=json.loads((Path(__file__).resolve().parents[1]/'expert_rules/multilayer_catalog.json').read_text(encoding='utf-8'))
rows=[dict(r,status='UNKNOWN',evidence=[],applicability_decision=None) for r in cat['rules'] if r['stage']==a.stage or a.stage in r['review_stages']]
with a.o.open('x', encoding='utf-8') as f:json.dump({'schema':'multilayer-review-3.2','stage':a.stage,'status':'REVIEW_REQUIRED','findings':rows},f,indent=2,ensure_ascii=False)
