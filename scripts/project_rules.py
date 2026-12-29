#!/usr/bin/env python3
"""Generate manifest hashing all root KiCad project and custom rule files."""
import argparse,json,hashlib
from pathlib import Path

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def create(project):
 root=Path(project).resolve();files=sorted(list(root.glob('*.kicad_pro'))+list(root.glob('*.kicad_dru')))
 if not files:raise ValueError('No root KiCad project/rules files found')
 return {'schema':'kicad-project-rules-1','files':[{'path':p.name,'sha256':digest(p)} for p in files]}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--project',required=True);p.add_argument('-o','--output',required=True)
 a=p.parse_args();out=Path(a.output).resolve();root=Path(a.project).resolve()
 if out.parent!=root:raise SystemExit('Save manifest at project root so relative members resolve')
 out.write_text(json.dumps(create(root),indent=2)+'\n', encoding='utf-8')
