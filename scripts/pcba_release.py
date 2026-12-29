#!/usr/bin/env python3
"""KiCad 9/10 manufacturing export with mandatory ERC/DRC and approval gates.
Dry-run is default, --execute produces files without altering source project.
"""
import argparse,hashlib,json,subprocess,shutil,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import workflow
from common.path_utils import canonical_files, relative_name

def run(cmd):
 r=subprocess.run(cmd,text=True,capture_output=True,timeout=300)
 if r.returncode:raise RuntimeError(f'Command failed {r.returncode}: {cmd}\n{r.stdout}\n{r.stderr}')
 return {'command':cmd,'stdout':r.stdout[-3000:]}

def prepare(project,out):
 project=Path(project).resolve();out=Path(out).resolve()
 pros=sorted(project.glob('*.kicad_pro'))
 if len(pros)!=1:raise ValueError('Exactly one root .kicad_pro required')
 stem=pros[0].stem;sch=project/(stem+'.kicad_sch');board=project/(stem+'.kicad_pcb')
 if not sch.is_file() or not board.is_file():
  raise ValueError('Root schematic and PCB must match .kicad_pro stem; hierarchical sub-sheets are allowed')
 if out.is_relative_to(project) and out!=project/'release' and not out.is_relative_to(project/'release'):
  raise ValueError('Inside project, output must be under release/ directory')
 return sch,board

def zip_package(out,name,folders):
 target=out/name
 with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for folder in folders:
   for file in sorted((out/folder).rglob('*')):
    if file.is_file():z.write(file,relative_name(out,file))
 if not zipfile.is_zipfile(target):raise RuntimeError('Archive verification failed')
 return target

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',required=True);p.add_argument('--output',required=True)
 p.add_argument('--execute',action='store_true');p.add_argument('--force-with-warnings',action='store_true',help='Not supported: review KiCad reports manually')
 a=p.parse_args();proj=Path(a.project).resolve();out=Path(a.output).resolve()
 sch,board=prepare(proj,out)
 data=workflow.read(proj)
 for n in range(1,5):
  ok,why=workflow.approved(proj,data,n)
  if not ok:raise ValueError(f'Stage {n} not approved/fresh: {why}')
 # Critical provenance check: the LIVE source must match the approved immutable
 # design snapshots. Otherwise a different PCB could be fabricated after approval.
 for stage,kind,live in [('1','schematic',sch),('4','board',board)]:
  expected=data['stages'][stage]['evidence'][kind]['sha256']
  if workflow.sha(live)!=expected:
   raise ValueError(f'Live {kind} does not match approved stage-{stage} snapshot: {live}')
 cmd=[['kicad-cli','sch','erc','--severity-all','--exit-code-violations','-o',str(out/'reports'/'erc.txt'),str(sch)],
      ['kicad-cli','pcb','drc','--severity-all','--schematic-parity','--exit-code-violations','-o',str(out/'reports'/'drc.txt'),str(board)],
      ['kicad-cli','sch','export','bom','-o',str(out/'assembly'/'bom.csv'),str(sch)],
      ['kicad-cli','pcb','export','gerbers','-o',str(out/'fabrication'/'gerbers'),str(board)],
      ['kicad-cli','pcb','export','drill','-o',str(out/'fabrication'/'gerbers'),str(board)],
      ['kicad-cli','pcb','export','pos','--format','csv','--units','mm','--side','both','-o',str(out/'assembly'/'positions.csv'),str(board)],
      ['kicad-cli','pcb','export','step','-o',str(out/'mechanical'/'board.step'),str(board)],
      ['kicad-cli','sch','export','pdf','-o',str(out/'documentation'/'schematic.pdf'),str(sch)]]
 if not a.execute:
  print(json.dumps({'dry_run':True,'commands':cmd,'warning':'Release requires user review of supplier requirements, centroid rotations, BOM MPN and stackup.'},indent=2));return
 if not shutil.which('kicad-cli'):raise RuntimeError('kicad-cli not installed')
 ver=subprocess.run(['kicad-cli','version'],capture_output=True,text=True,timeout=30)
 if ver.returncode or not ver.stdout.strip():raise RuntimeError('Cannot attest KiCad CLI version')
 if out.exists() and any(out.iterdir()):raise ValueError('Output directory must be empty; prevent accidental overwrite/stale manufacturing data')
 for folder in ('reports','fabrication/gerbers','assembly','mechanical','documentation'): (out/folder).mkdir(parents=True,exist_ok=True)
 logs=[]
 for c in cmd: logs.append(run(c))
 files=canonical_files(out,(f for f in sorted(out.rglob('*')) if f.is_file()),workflow.sha)
 if not any(k.endswith('.gbr') or k.endswith('.gtl') or k.endswith('.gbl') for k in files):
  raise RuntimeError('No Gerber files found; release incomplete')
 if not any('drl' in k.lower() for k in files):raise RuntimeError('No drill files found; release incomplete')
 fab=zip_package(out,'fab_package.zip',['fabrication'])
 assembly=zip_package(out,'assembly_package.zip',['assembly','mechanical','documentation','reports'])
 files[fab.name]=workflow.sha(fab);files[assembly.name]=workflow.sha(assembly)
 manifest={'schema':'kicad-pcba-release-v2.7','source_schematic_sha256':workflow.sha(sch),'source_pcb_sha256':workflow.sha(board),
  'kicad_cli_version':ver.stdout.strip(),'files_sha256':files,'commands':[log['command'] for log in logs],
  'requires_manual_review':['Manufacturer stackup/copper/drill/mask capability','BOM manufacturer part numbers, sourcing and DNP variants','Component rotations and pick-and-place origin verified with assembler','Stencil/paste, panelization, polarity and pin-1 orientation','Design sign-off and assembly drawings']}
 (out/'release_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n', encoding='utf-8')
 print('Exported',len(files),'files to',out,'; record release_manifest.json, fab_package.zip and assembly_package.zip for stage 5; MANUAL SIGNOFF REQUIRED')

if __name__=='__main__':
 try:main()
 except (ValueError,RuntimeError,OSError,subprocess.TimeoutExpired) as exc:print('ERROR:',exc,file=sys.stderr);sys.exit(2)
