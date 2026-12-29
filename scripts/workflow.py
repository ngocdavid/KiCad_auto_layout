#!/usr/bin/env python3
"""Snapshot-backed five-stage gates with externally held Ed25519 signing keys."""
import argparse,hashlib,json,os,sys,shutil,re,base64,zipfile,csv
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from datetime import datetime,timezone
from pathlib import Path, PurePosixPath
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'algorithms'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common.path_utils import canonical_files, relative_name, validate_relative
from engineering import gate as engineering_gate
from routing_strategy import gate as strategy_gate
from peripheral_interfaces import gate as peripheral_gate
from evidence_engine import lifecycle
PERIPHERAL=(peripheral_gate.SCHEMA,lifecycle.SCHEMA)
STRATEGY=(strategy_gate.SCHEMA,*PERIPHERAL)
MODERN=(engineering_gate.SCHEMA,*STRATEGY)
STAGES={
 '1':('schematic',['schematic','bom','erc_report','component_review','schematic_audit','pinmux','power_budget']),
 '2':('footprint_mechanical',['board','footprint_review','mechanical_review','placement_report']),
 '3':('routing',['board','drc_report','routing_report','electrical_review','project_rules']),
 '4':('optimization',['board','drc_report','comparison_report','return_path_review']),
 '5':('pcba_release',['release_manifest','fab_package','assembly_package']),
}
# Schematics/libs/config may not silently change after stage 1. Board is allowed
# to evolve between stages; each approved board revision remains snapshotted.
DESIGN_SUFFIXES={'.kicad_sch','.kicad_sym','.kicad_mod','.kicad_wks'}
DESIGN_NAMES={'sym-lib-table','fp-lib-table'}
IGNORE_DIRS={'.pcb-agent-evidence','release','.git','__pycache__'}

def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as fp:
  for b in iter(lambda:fp.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def source_files(root):
 root=Path(root).resolve()
 files=[]
 for p in root.rglob('*'):
  if not p.is_file() or (p.relative_to(root).parts and p.relative_to(root).parts[0] in IGNORE_DIRS):continue
  if p.suffix in DESIGN_SUFFIXES or p.name in DESIGN_NAMES:files.append(p)
 return sorted(files)

def source_tree(root):
 return canonical_files(root, source_files(root), sha)

def tree_digest(tree):
 return hashlib.sha256(json.dumps(tree,sort_keys=True).encode()).hexdigest()

def relative_path(root,path):
 root=Path(root).resolve();p=(root/path).resolve()
 if not p.is_relative_to(root):raise ValueError('Evidence must be inside project workspace')
 if not p.is_file():raise ValueError('Evidence file missing: '+str(p))
 return relative_name(root,p),sha(p)

def fingerprint(evidence):
 return hashlib.sha256(json.dumps(evidence,sort_keys=True).encode()).hexdigest()

def new_manifest(project, v34=False):
 return {'schema':engineering_gate.SCHEMA if v34 else 'kicad-auto-layout-v2.9-gates-4','project':project,'source_tree':None,
         'stages':{n:{'name':name,'evidence':{},'approval':None} for n,(name,_) in STAGES.items()}}

def read(root):
 if (Path(root)/'REJECTED_CANDIDATE.txt').exists():raise ValueError('Rejected/incomplete native candidate; use a clean project copy')
 p=Path(root)/'.pcb-agent-gates.json'
 if not p.exists():raise ValueError('Missing gates: run init')
 d=json.loads(p.read_text(encoding='utf-8'));
 if d.get('schema') not in ('kicad-auto-layout-v2.9-gates-4',*MODERN):raise ValueError('Unsupported workflow schema')
 if os.environ.get('PCB_AGENT_REQUIRE_V34')=='1' and d.get('schema') not in MODERN:raise ValueError('External policy requires V3.4 engineering gates')
 if os.environ.get('PCB_AGENT_REQUIRE_V35')=='1' and d.get('schema') not in STRATEGY:raise ValueError('External policy requires V3.5')
 if (os.environ.get('PCB_AGENT_REQUIRE_V36')=='1' or any((x.get('approval') or {}).get('policy')==peripheral_gate.SCHEMA for x in d['stages'].values())) and d.get('schema') not in PERIPHERAL:raise ValueError('External policy requires V3.6 or later')
 if (os.environ.get('PCB_AGENT_REQUIRE_V37')=='1' or any((x.get('approval') or {}).get('policy')==lifecycle.SCHEMA for x in d['stages'].values())) and d.get('schema')!=lifecycle.SCHEMA:raise ValueError('External policy requires V3.7')
 return d

def write(root,data):
 p=Path(root)/'.pcb-agent-gates.json';tmp=p.with_suffix('.tmp')
 tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n', encoding='utf-8');os.replace(tmp,p)

def release_member_path(name):
 """Validate a release-manifest member path (relative POSIX, no traversal)."""
 if not isinstance(name,str) or not name or "\\" in name or "\x00" in name:
  raise ValueError('Invalid release member path')
 member=validate_relative(name)
 if member.is_absolute() or any(part in ('..','.') for part in name.split('/')) or not member.parts or name.endswith('/'):
  raise ValueError('Invalid release member path')
 # Reject equivalent aliases such as doubled separators, which can shadow files.
 if member.as_posix()!=name:
  raise ValueError('Noncanonical release member path')
 return member


def release_members(manifest_path):
 """Return all release artifact sources, safely confined to the manifest folder."""
 manifest_path=Path(manifest_path)
 doc=json.loads(manifest_path.read_text(encoding='utf-8'))
 base=manifest_path.parent.resolve()
 members=[]; folded=set()
 for name,digest in doc['files_sha256'].items():
  rel=release_member_path(name)
  if name.casefold() in folded:raise ValueError('Case-insensitive release member collision: '+name)
  folded.add(name.casefold())
  if not isinstance(digest,str) or not re.fullmatch(r'[a-f0-9]{64}',digest):
   raise ValueError('Invalid release file hash: '+name)
  source=(base/rel).resolve()
  if not source.is_relative_to(base) or not source.is_file() or sha(source)!=digest:
   raise ValueError('Release artifact missing/hash mismatch: '+name)
  members.append((rel,source,digest))
 return members


def validate_report(kind,path):
 """Validate artifacts via strict, documented machine-readable contracts.

 Reports are still generated within the agent's trust boundary; SHA provenance
 detects stale files, not a determined writer forging a JSON report.
 """
 if kind=='engineering_gate':
  engineering_gate.validate(path);return
 if kind in ('fab_package','assembly_package'):
  if Path(path).suffix.lower()!='.zip' or not zipfile.is_zipfile(path):raise ValueError(kind+' must be a valid ZIP archive')
  with zipfile.ZipFile(path) as z:
   if not z.namelist() or z.testzip() is not None:raise ValueError('Invalid or empty manufacturing ZIP')
  return
 if kind=='release_manifest':
  try:doc=json.loads(Path(path).read_text(encoding='utf-8'))
  except (OSError,ValueError) as exc:raise ValueError('Invalid release manifest JSON: '+str(exc))
  if not isinstance(doc,dict) or not isinstance(doc.get('files_sha256'),dict) or not doc['files_sha256']:
   raise ValueError('release_manifest requires files_sha256')
  release_members(path)
  for required in ('source_schematic_sha256','source_pcb_sha256','kicad_cli_version'):
   if not doc.get(required):raise ValueError('Release manifest missing '+required)
  return
 if kind=='bom':
  with Path(path).open(newline='',encoding='utf-8-sig') as file:
   r=csv.DictReader(file)
   fields={x.strip().lower() for x in (r.fieldnames or []) if x}
   if not {'value','footprint'} <= fields or not fields.intersection({'reference','references','ref','refs','designator'}) or not next(r,None):
    raise ValueError('BOM must be a nonempty CSV with Reference (or Refs),Value,Footprint')
  return
 if kind in ('component_review','footprint_review','mechanical_review','routing_report','comparison_report'):
  try:doc=json.loads(Path(path).read_text(encoding='utf-8'))
  except (OSError,ValueError) as exc:raise ValueError(kind+' requires structured JSON: '+str(exc))
  if doc.get('schema')!=kind+'-1' or doc.get('status') not in ('REVIEWED','PASS') or not doc.get('reviewer') or not doc.get('source') or not isinstance(doc.get('findings'),list) or not doc['findings']:
   raise ValueError(kind+' requires schema, reviewer, source, status and nonempty findings[]')
  for finding in doc['findings']:
   if not isinstance(finding,dict) or not finding.get('id') or finding.get('decision') not in ('ACCEPTED','NOT_APPLICABLE') or not isinstance(finding.get('evidence'),dict):
    raise ValueError(kind+' findings need id/decision/evidence')
   evidence=finding['evidence'];ep=Path(evidence.get('path',''))
   if not ep.is_absolute():ep=Path(path).parent/ep
   if not ep.is_file() or not re.fullmatch(r'[a-f0-9]{64}',evidence.get('sha256','')) or sha(ep)!=evidence['sha256']:
    raise ValueError(kind+' finding source missing or hash mismatch')
  return
 if kind not in ('erc_report','drc_report','schematic_audit','electrical_review',
                 'placement_report','return_path_review','pinmux','power_budget','project_rules'):
  if Path(path).stat().st_size==0:raise ValueError('Empty evidence: '+kind)
  return
 if kind=='project_rules':
  if Path(path).suffix!='.json':raise ValueError('project_rules must be a JSON manifest containing all .kicad_pro/.kicad_dru')
  doc=json.loads(Path(path).read_text(encoding='utf-8'))
  if doc.get('schema')!='kicad-project-rules-1' or not isinstance(doc.get('files'),list) or not doc['files']:
   raise ValueError('project_rules files missing')
  listed={e.get('path') for e in doc['files'] if isinstance(e,dict)}
  actual={p.name for p in Path(path).parent.iterdir() if p.is_file() and p.suffix in ('.kicad_pro','.kicad_dru')}
  if listed!=actual:raise ValueError('project_rules manifest must list all KiCad .pro/.dru files')
  for e in doc['files']:
   if not isinstance(e,dict) or Path(e.get('path','')).suffix not in ('.kicad_pro','.kicad_dru') or not re.fullmatch('[a-f0-9]{64}',e.get('sha256','')):
    raise ValueError('Invalid project rules member')
   path_ref=(Path(path).parent/e['path']).resolve()
   if not path_ref.is_file() or sha(path_ref)!=e['sha256']:
    raise ValueError('Project rules member missing or changed: '+e['path'])
  return
 try:doc=json.loads(Path(path).read_text(encoding='utf-8'))
 except (ValueError,UnicodeError):raise ValueError(kind+' must be machine-readable JSON')
 if not isinstance(doc,dict) or not doc:raise ValueError(kind+' requires nonempty JSON object')
 if kind in ('erc_report','drc_report'):
  if doc.get('kind')!=('ERC' if kind=='erc_report' else 'DRC'):
   raise ValueError('Invalid native-check report kind')
  if not isinstance(doc.get('exit_code'),int) or not doc.get('kicad_cli_version'):
   raise ValueError('Missing native-check exit code/version')
  if not isinstance(doc.get('input_sha256'),str) or not re.fullmatch(r'[a-f0-9]{64}',doc['input_sha256']):
   raise ValueError('Native-check input_sha256 missing')
  if not doc.get('native_report_sha256') or not doc.get('command'):
   raise ValueError('Native-check provenance absent')
  raw_name=doc.get('native_report')
  if not isinstance(raw_name,str) or Path(raw_name).name!=raw_name or not raw_name.endswith('.json'):
   raise ValueError('Missing adjacent native KiCad report')
  raw_file=Path(path).parent/raw_name
  if not raw_file.is_file() or sha(raw_file)!=doc['native_report_sha256']:
   raise ValueError('Native KiCad report missing or hash mismatch')
  try:
   from native_check import violations_for
   raw=json.loads(raw_file.read_text(encoding='utf-8'))
   issues=violations_for(doc['kind'],raw)
  except (ValueError,ImportError,KeyError) as exc:raise ValueError('Unparseable raw KiCad report: '+str(exc))
  if doc.get('violations')!=len(issues):raise ValueError('Native violation count mismatch')
  if kind=='drc_report':
   from native_check import review_template
   from drc_diff import compare
   unconnected=review_template(raw)['remaining_unconnected']
   canonical=sorted(x['key'] for x in unconnected)
   if doc.get('remaining_unconnected')!=canonical:
    raise ValueError('DRC remaining_unconnected mismatch with native JSON')
   if doc.get('status')=='BASELINE_ACCEPTED':
    base=doc.get('baseline_report')
    if not isinstance(base,str) or Path(base).name!=base:raise ValueError('Missing baseline source JSON')
    bp=Path(path).parent/base
    if not bp.is_file() or sha(bp)!=doc.get('baseline_report_sha256'):
     raise ValueError('Baseline JSON hash mismatch')
    baseline=json.loads(bp.read_text(encoding='utf-8'))
    result=compare(baseline,raw)
    if result['status']!='NO_REGRESSION' or result['baseline_sha256']!=doc.get('baseline_sha256'):
     raise ValueError('Baseline comparison mismatch')
    if doc.get('new_unconnected')!=result['new_unconnected'] or doc.get('new_violations')!=result['new_violations']:
     raise ValueError('New DRC violation/unconnected summary mismatch')

  if kind=='drc_report':
   has_errors=bool(issues or raw.get('unconnected_items',[]))
   if (doc['exit_code']==0) == has_errors:
    raise ValueError('DRC exit_code inconsistent with native JSON issues')
  if doc.get('status') not in ('PASS','BASELINE_ACCEPTED'):
   raise ValueError('DRC/ERC report not accepted')
  if kind=='erc_report' and (doc['status']!='PASS' or doc['exit_code']!=0 or doc.get('violations')!=0):
   raise ValueError('ERC must be zero violations')
  if kind=='drc_report' and doc['status']=='BASELINE_ACCEPTED':
   if not doc.get('baseline_sha256') or doc.get('new_violations')!=0 or doc.get('new_unconnected')!=0:
    raise ValueError('Baseline DRC must not regress')
   if not isinstance(doc.get('remaining_unconnected'),list) or not doc.get('protected_unconnected_reviewed'):
    raise ValueError('Missing protected-net review')
  elif kind=='drc_report' and (doc['exit_code']!=0 or doc.get('violations')!=0 or doc.get('remaining_unconnected')):
   raise ValueError('DRC final PASS must have no violations/unconnected')
 elif kind=='schematic_audit':
  if doc.get('passed') is not True or not isinstance(doc.get('issues'),list) or any(x.get('level')=='error' for x in doc['issues']):
   raise ValueError('Schematic audit did not pass')
 elif kind=='electrical_review':
  if doc.get('status')!='PASS':raise ValueError('Electrical review not PASS')
 else:
  # Strict schema for controlled design-review evidence. No bare status field.
  expected={'placement_report':'placement-review-1','return_path_review':'return-path-review-1',
            'pinmux':'pinmux-review-1','power_budget':'power-budget-review-1'}[kind]
  if doc.get('schema')!=expected or doc.get('status')!='REVIEWED':
   raise ValueError(kind+' requires schema '+expected+' and REVIEWED')
  if kind in ('placement_report','return_path_review') and not re.fullmatch(r'[a-f0-9]{64}',doc.get('input_sha256','')):
   raise ValueError(kind+' requires input_sha256')
  if not doc.get('reviewer') or not doc.get('source') or not isinstance(doc.get('items'),list) or not doc['items']:
   raise ValueError(kind+' requires reviewer, source and nonempty items')
  for item in doc['items']:
   if not isinstance(item,dict) or not item.get('id') or item.get('decision') not in ('ACCEPTED','NOT_APPLICABLE') or not isinstance(item.get('evidence'),dict) or not item['evidence'].get('path') or not re.fullmatch(r'[a-f0-9]{64}',item['evidence'].get('sha256','')):
    raise ValueError(kind+' item missing accepted decision/evidence')
   ep=Path(item['evidence']['path'])
   if not ep.is_absolute():ep=Path(path).parent/ep
   if not ep.is_file() or sha(ep)!=item['evidence']['sha256']:
    raise ValueError(kind+' evidence source missing or hash changed')


def snapshot(root,stage,kind,path):
 rel,digest=relative_path(root,path);source=(Path(root)/rel).resolve()
 validate_report(kind,source)
 folder=Path(root)/'.pcb-agent-evidence'/('stage'+str(stage))/digest
 folder.mkdir(parents=True,exist_ok=True)
 dest=folder/source.name
 if not dest.exists():shutil.copy2(source,dest)
 if sha(dest)!=digest:raise ValueError('Snapshot digest mismatch')
 if kind in ('erc_report','drc_report'):
  doc=json.loads(source.read_text(encoding='utf-8'));raw_file=source.parent/doc['native_report']
  raw_dst=folder/raw_file.name
  if not raw_dst.exists():shutil.copy2(raw_file,raw_dst)
  if sha(raw_dst)!=doc['native_report_sha256']:raise ValueError('Native report snapshot mismatch')
  if doc.get('baseline_report'):
   bp=source.parent/doc['baseline_report'];bd=folder/bp.name
   if not bd.exists():shutil.copy2(bp,bd)
   if sha(bd)!=doc['baseline_report_sha256']:raise ValueError('Baseline snapshot mismatch')
 if kind=='engineering_gate':
  _,members=engineering_gate.bundle_members(source)
  for name,original in members.items():
   companion=folder/name;companion.parent.mkdir(parents=True,exist_ok=True)
   if not companion.exists():shutil.copy2(original,companion)
   if sha(companion)!=sha(original):raise ValueError('Engineering companion snapshot mismatch')
  engineering_gate.validate(dest)
 if kind=='release_manifest':
  # Snapshot *all* release files, preserving paths from files_sha256.
  # The manifest is validated both before and after the copy so its evidence
  # remains self-contained when the original release directory is removed.
  for member_rel,original,expected in release_members(source):
   companion=folder.joinpath(*member_rel.parts)
   companion.parent.mkdir(parents=True,exist_ok=True)
   if not companion.exists():shutil.copy2(original,companion)
   if not companion.is_file() or sha(companion)!=expected:
    raise ValueError('Release companion snapshot mismatch: '+member_rel.as_posix())
  validate_report('release_manifest',dest)
 if kind=='project_rules':
  doc=json.loads(source.read_text(encoding='utf-8'))
  for member in doc['files']:
   original=(source.parent/member['path']).resolve()
   member_dst=folder/Path(member['path']).name
   if not member_dst.exists():shutil.copy2(original,member_dst)
   if sha(member_dst)!=member['sha256']:raise ValueError('Project rules snapshot mismatch')
 return {'path':relative_name(root,dest),'sha256':digest,'source_path':rel,'immutable':True}

def evidence_fresh(root,stage):
 for name,record in stage['evidence'].items():
  try:_,h=relative_path(root,record['path'])
  except ValueError:return False,'missing evidence: '+name
  if h!=record['sha256']:return False,'evidence changed: '+name
  if name in ('erc_report','drc_report','pinmux','power_budget','placement_report','return_path_review','release_manifest','fab_package','assembly_package','component_review','footprint_review','mechanical_review','routing_report','comparison_report','engineering_gate'):
   try:validate_report(name,Path(root)/record['path'])
   except (ValueError,OSError,KeyError,TypeError):return False,'native evidence companion invalid: '+name
  if name=='project_rules':
   try:
    validate_report(name,Path(root)/record['path'])
    validate_report(name,Path(root)/record['source_path'])
   except (ValueError,OSError):return False,'project rules changed or missing'
 return True,''

def approval_message(n,digest,tree_hash,reviewer,note,utc,policy=None):
 doc={'stage':str(n),'digest':digest,'tree':tree_hash,'reviewer':reviewer,'note':note,'utc':utc}
 if policy is not None:doc['policy']=policy
 return json.dumps(doc,sort_keys=True,separators=(',',':'))

def trusted_public_key():
 path=os.environ.get('PCB_AGENT_PUBLIC_KEY_FILE')
 if not path:raise ValueError('PCB_AGENT_PUBLIC_KEY_FILE required (read-only external public trust anchor)')
 p=Path(path).resolve()
 key=serialization.load_pem_public_key(p.read_bytes())
 if not isinstance(key,Ed25519PublicKey):raise ValueError('Expected Ed25519 public key')
 return key

def verify_signature(n,app,tree_hash):
 if app.get('method')!='ed25519' or not isinstance(app.get('signature'),str):
  return False,'Signed approval missing'
 try:
  signature=base64.b64decode(app['signature'],validate=True)
  message=approval_message(n,app['digest'],tree_hash,app.get('reviewer',''),app.get('note',''),app.get('utc',''),app.get('policy'))
  trusted_public_key().verify(signature,message.encode())
 except (ValueError,OSError,InvalidSignature) as exc:
  return False,'Approval signature invalid/unverifiable: '+str(exc)
 return True,''

def required_kinds(data,n):
 req=list(STAGES[str(n)][1])
 if data.get('schema') in MODERN:req.append('engineering_gate')
 return req

def verify_peripheral_stage(root,data,n,bundle,design):
 root=Path(root); n=str(n); prior_project=None
 if data['schema']==peripheral_gate.SCHEMA:
  if int(n)>=2:
   se=data['stages']['1']['evidence'];prior_project=peripheral_gate.validate(root/se['engineering_gate']['path'],1,root/se['schematic']['path'])
  return peripheral_gate.validate(bundle,n,design,prior_project)
 if data['schema']!=lifecycle.SCHEMA:raise ValueError('Unexpected peripheral schema')
 if n=='1':return lifecycle.validate(bundle,n,design)
 ok,why=approved(root,data,1)
 if not ok:raise ValueError('V3.7 requires signed Stage 1 origin: '+why)
 se=data['stages']['1']['evidence']; origin=root/se['engineering_gate']['path']
 prior_project=lifecycle.validate(origin,1,root/se['schematic']['path'])
 return lifecycle.validate(bundle,n,design,prior_project,origin_bundle=origin,source_tree_hash=data['source_tree']['sha256'])

def verify_v34_stage(root,data,n):
 if data.get('schema') not in MODERN:
  if os.environ.get('PCB_AGENT_REQUIRE_V35')=='1' or os.environ.get('PCB_AGENT_REQUIRE_V34')=='1' or any('engineering_gate' in x.get('evidence',{}) or (x.get('approval') or {}).get('policy')==engineering_gate.SCHEMA for x in data['stages'].values()):raise ValueError('V3.4 policy cannot be downgraded')
  return
 if data.get('schema') not in PERIPHERAL and any((x.get('approval') or {}).get('policy')==peripheral_gate.SCHEMA for x in data['stages'].values()):raise ValueError('V3.6 policy cannot be downgraded')
 if data.get('schema')!=lifecycle.SCHEMA and (os.environ.get('PCB_AGENT_REQUIRE_V37')=='1' or any((x.get('approval') or {}).get('policy')==lifecycle.SCHEMA for x in data['stages'].values())):raise ValueError('V3.7 policy cannot be downgraded')
 n=str(n); e=data['stages'][n]['evidence']; root=Path(root)
 target=data['stages']['4']['evidence']['board'] if n=='5' else e['schematic' if n=='1' else 'board']
 design=root/target['path']
 if sha(design)!=target['sha256']:raise ValueError('Engineering gate design snapshot changed')
 bundle=root/e['engineering_gate']['path']
 d=engineering_gate.validate(bundle,n,design)
 if data.get('schema') in STRATEGY:
  prior_token=None
  if int(n)>=3:
   prior=data['stages']['2']['evidence']; prior_token=strategy_gate.validate(root/prior['engineering_gate']['path'],2,root/prior['board']['path'])
  prior_class=None
  if int(n)>=2:
   se=data['stages']['1']['evidence']; prior_class=strategy_gate.validate(root/se['engineering_gate']['path'],1,root/se['schematic']['path'])
  strategy_gate.validate(bundle,n,design,prior_token,prior_class)
  if data.get('schema') in PERIPHERAL:
   verify_peripheral_stage(root,data,n,bundle,design)
 elif os.environ.get('PCB_AGENT_REQUIRE_V35')=='1' or any((x.get('approval') or {}).get('policy')==strategy_gate.SCHEMA for x in data['stages'].values()):raise ValueError('V3.5 policy cannot be downgraded')
 if d.get('netlist_export'):
  _,files=engineering_gate.bundle_members(bundle)
  if d['netlist_export'] not in files:raise ValueError('Missing netlist export evidence')
  exp=json.loads(files[d['netlist_export']].read_text(encoding='utf-8'))
  if exp.get('schematic_sha256')!=data['stages']['1']['evidence']['schematic']['sha256'] or exp.get('source_tree_sha256')!=tree_digest(source_tree(root)):raise ValueError('Topology XML is not bound to exact schematic/library source tree')
 if int(n)>=3:
  prior=data['stages']['2']['evidence']['engineering_gate']; p=root/prior['path']
  if sha(p)!=prior['sha256']:raise ValueError('Stage 2 routing profile evidence changed')
  pd,pfiles=engineering_gate.bundle_members(p); _,files=engineering_gate.bundle_members(bundle)
  from routing_quality.board import digest as style_digest
  if style_digest(json.loads(pfiles[pd['routing_profile']].read_text(encoding='utf-8')))!=style_digest(json.loads(files[d['routing_profile']].read_text(encoding='utf-8'))):raise ValueError('Routing style differs from approved Stage 2; reapprove from Stage 2')
 if n in ('1','3','4'):
  kind='erc_report' if n=='1' else 'drc_report'; doc=json.loads((root/e[kind]['path']).read_text(encoding='utf-8'))
  if doc.get('input_sha256')!=target['sha256'] or doc.get('source_tree_sha256')!=tree_digest(source_tree(root)):raise ValueError('Native evidence stale relative to design or schematic/library tree')
  command=doc.get('command',[])
  if not isinstance(command,list) or not {'--severity-all','--exit-code-violations','--format','json'}<=set(command):raise ValueError('Native evidence missing strict invocation flags')
  if n in ('3','4'):
   if '--schematic-parity' not in command:raise ValueError('Native DRC lacks schematic parity flag')
   rules=data['stages']['3']['evidence']['project_rules']; manifest=json.loads((root/rules['path']).read_text(encoding='utf-8')); expected={x['path']:x['sha256'] for x in manifest['files']}
   if doc.get('project_rules_hashes')!=expected:raise ValueError('Native DRC used different project rules; rerun with signed project settings')
  if n=='4' and doc.get('status')!='PASS':raise ValueError('Stage 4 requires strict zero-violation native DRC')
 if n=='5':
  release=json.loads((root/e['release_manifest']['path']).read_text(encoding='utf-8'))
  if release.get('source_pcb_sha256')!=target['sha256'] or release.get('source_schematic_sha256')!=data['stages']['1']['evidence']['schematic']['sha256']:raise ValueError('Release manifest does not match signed design')
  for kind in ('fab_package','assembly_package'):
   if release['files_sha256'].get(kind+'.zip')!=e[kind]['sha256']:raise ValueError('Release package not bound to manifest: '+kind)

def upgrade_v34(root,data):
 if data.get('schema') in MODERN:raise ValueError('Already V3.4')
 archive=Path(root)/'.pcb-agent-evidence'/'pre-v34-manifest.json';archive.parent.mkdir(parents=True,exist_ok=True)
 if archive.exists():raise ValueError('Historical manifest archive exists; refusing overwrite')
 shutil.copy2(Path(root)/'.pcb-agent-gates.json',archive)
 data['schema']=engineering_gate.SCHEMA
 for stage in data['stages'].values():stage['approval']=None
 write(root,data)

def upgrade_v37(root):
 root=Path(root).resolve(); manifest=root/'.pcb-agent-gates.json'
 d=json.loads(manifest.read_text(encoding='utf-8'))
 if d.get('schema')!=peripheral_gate.SCHEMA:raise ValueError('Expected V3.6 manifest')
 # Existing approvals must still verify with historical policy; never copy signatures.
 for n,stage in d['stages'].items():
  if stage.get('approval'):
   ok,why=approved(root,d,n)
   if not ok:raise ValueError('Legacy approval invalid: '+n+' '+why)
 archive=root/'.pcb-agent-evidence'/'pre-v37-manifest.json';archive.parent.mkdir(parents=True,exist_ok=True)
 with archive.open('xb') as f:f.write(manifest.read_bytes())
 new=new_manifest(d['project'],v34=True);new['schema']=lifecycle.SCHEMA
 write(root,new)

def reapprove_v37(root):
 """Archive the original V3.7 manifest and reset active gates; no signature transferred."""
 root=Path(root).resolve();data=read(root)
 if data.get('schema')!=lifecycle.SCHEMA:raise ValueError('Expected V3.7 manifest')
 archive=root/'.pcb-agent-evidence'/'pre-v37-stable-manifest.json';archive.parent.mkdir(parents=True,exist_ok=True)
 with archive.open('xb') as f:f.write((root/'.pcb-agent-gates.json').read_bytes())
 new=new_manifest(data['project'],v34=True);new['schema']=lifecycle.SCHEMA
 write(root,new)
 return archive

def reapprove_v361(root):
 """Explicit reset for nonportable legacy manifests; never rewrite signed data."""
 root=Path(root).resolve();data=read(root)
 if data.get('schema')!=peripheral_gate.SCHEMA:raise ValueError('Use upgrade-v36 for older schemas first')
 archive=root/'.pcb-agent-evidence'/'pre-v361-manifest.json';archive.parent.mkdir(parents=True,exist_ok=True)
 if archive.exists():raise ValueError('Historical archive exists; refusing overwrite')
 # Archive exact original bytes; preserve old snapshots and design files.
 with archive.open('xb') as f:f.write((root/'.pcb-agent-gates.json').read_bytes())
 data['source_tree']=None
 for stage in data['stages'].values():stage['approval']=None;stage['evidence']={}
 write(root,data)
 return archive

def approved(root,data,n):
 if (Path(root)/'REJECTED_CANDIDATE.txt').exists():return False,'Rejected/incomplete native candidate'
 stage=data['stages'][str(n)];app=stage['approval'];req=required_kinds(data,n)
 if not app:return False,'stage not approved'
 if data.get('schema') in MODERN and app.get('policy')!=data.get('schema'):return False,'V3.4 policy not signed'
 if any(k not in stage['evidence'] for k in req):return False,'required evidence missing'
 fresh,why=evidence_fresh(root,stage)
 if not fresh:return False,why
 try:verify_v34_stage(root,data,n)
 except (ValueError,OSError,KeyError,TypeError,ArithmeticError) as exc:return False,'V3.4 engineering gate: '+str(exc)
 if app.get('digest')!=fingerprint(stage['evidence']):return False,'approval does not match evidence'
 tree_hash=(data.get('source_tree') or {}).get('sha256','')
 ok,why=verify_signature(n,app,tree_hash)
 if not ok:return False,why
 if data.get('source_tree') and tree_digest(source_tree(root))!=tree_hash:
  return False,'schematic/library tree changed since stage 1'
 return True,''

def record(root,data,n,kind,path):
 if kind not in required_kinds(data,n):raise ValueError('Invalid evidence kind '+kind)
 for prior in range(1,int(n)):
  ok,why=approved(root,data,prior)
  if not ok:raise ValueError(f'Cannot record stage {n}: stage {prior} {why}')
 stage=data['stages'][n]
 if kind in ('erc_report','drc_report'):
  counterpart='schematic' if kind=='erc_report' else 'board'
  if counterpart not in stage['evidence']:raise ValueError('Record '+counterpart+' before '+kind)
  try:doc=json.loads(Path(path).read_text(encoding='utf-8'))
  except (ValueError,OSError) as exc:raise ValueError('Invalid native-check JSON: '+str(exc))
  if doc.get('input_sha256')!=stage['evidence'][counterpart]['sha256']:
   raise ValueError('Native report belongs to different '+counterpart)
 if kind in ('placement_report','return_path_review'):
  if 'board' not in stage['evidence']:raise ValueError('Record board before '+kind)
  try:review=json.loads(Path(path).read_text(encoding='utf-8'))
  except (OSError,ValueError) as exc:raise ValueError('Invalid review JSON: '+str(exc))
  if review.get('input_sha256')!=stage['evidence']['board']['sha256']:
   raise ValueError('Review input_sha256 does not match board')
 if kind=='engineering_gate':
  target=data['stages']['4']['evidence'].get('board') if n=='5' else stage['evidence'].get('schematic' if n=='1' else 'board')
  if not target:raise ValueError('Record design before engineering gate')
  engineering_gate.validate(path,n,Path(root)/target['path'])
  if data.get('schema') in STRATEGY:strategy_gate.validate(path,n,Path(root)/target['path'])
  if data.get('schema')==peripheral_gate.SCHEMA:peripheral_gate.validate(path,n,Path(root)/target['path'])
  if data.get('schema')==lifecycle.SCHEMA:verify_peripheral_stage(root,data,n,path,Path(root)/target['path'])
 stage['evidence'][kind]=snapshot(root,n,kind,path)
 stage['approval']=None
 for later in range(int(n)+1,6):data['stages'][str(later)]['approval']=None
 write(root,data)

def approve_stage(root,data,n,reviewer,note,private_key_file):
 if not reviewer.strip() or not note.strip():raise ValueError('Reviewer and note required')
 for prior in range(1,int(n)):
  ok,why=approved(root,data,prior)
  if not ok:raise ValueError(f'Stage {prior} invalid: {why}')
 stage=data['stages'][n]
 missing=[k for k in required_kinds(data,n) if k not in stage['evidence']]
 if missing:raise ValueError('Missing evidence: '+', '.join(missing))
 fresh,why=evidence_fresh(root,stage)
 if not fresh:raise ValueError(why)
 verify_v34_stage(root,data,n)
 digest=fingerprint(stage['evidence'])
 if n=='1':
  tree=source_tree(root)
  if not tree:raise ValueError('No schematic/library files to pin')
  data['source_tree']={'sha256':tree_digest(tree),'files':tree}
 utc=datetime.now(timezone.utc).isoformat()
 keyfile=Path(private_key_file).resolve()
 if keyfile.is_relative_to(Path(root).resolve()):
  raise ValueError('Private signing key must be outside the agent project workspace')
 key=serialization.load_pem_private_key(keyfile.read_bytes(),password=None)
 if not isinstance(key,Ed25519PrivateKey):raise ValueError('Expected Ed25519 private signing key')
 trusted=trusted_public_key()
 if key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)!=trusted.public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw):
  raise ValueError('Signing key does not match trusted external public key')
 policy=data.get('schema') if data.get('schema') in MODERN else None
 message=approval_message(n,digest,(data.get('source_tree') or {}).get('sha256',''),reviewer,note,utc,policy)
 signature=base64.b64encode(key.sign(message.encode())).decode()
 stage['approval']={'reviewer':reviewer,'note':note,'digest':digest,'signature':signature,'method':'ed25519','utc':utc}
 if policy is not None:stage['approval']['policy']=policy
 write(root,data)

def generate_keypair(private_path,public_path):
 private_path=Path(private_path).resolve();public_path=Path(public_path).resolve()
 for p in (private_path,public_path):
  if p.exists():raise ValueError('Refusing to overwrite signing key: '+str(p))
 private_path.parent.mkdir(parents=True,exist_ok=True);public_path.parent.mkdir(parents=True,exist_ok=True)
 key=Ed25519PrivateKey.generate()
 private_path.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
 os.chmod(private_path,0o600)
 public_path.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',default='.')
 sub=p.add_subparsers(dest='cmd',required=True)
 ip=sub.add_parser('init');ip.add_argument('--v37',action='store_true');sub.add_parser('upgrade-v37');sub.add_parser('status');sub.add_parser('upgrade-v34');sub.add_parser('upgrade-v35');sub.add_parser('upgrade-v36');sub.add_parser('reapprove-v361');sub.add_parser('reapprove-v37')
 keys=sub.add_parser('generate-keys');keys.add_argument('--private-key',required=True);keys.add_argument('--public-key',required=True)
 ev=sub.add_parser('record');ev.add_argument('stage',choices=STAGES);ev.add_argument('kind');ev.add_argument('path')
 ap=sub.add_parser('approve');ap.add_argument('stage',choices=STAGES);ap.add_argument('--reviewer',required=True);ap.add_argument('--note',required=True);ap.add_argument('--private-key',required=True)
 ck=sub.add_parser('check');ck.add_argument('stage',choices=STAGES);ck.add_argument('--entry',action='store_true')
 a=p.parse_args();root=Path(a.project).resolve()
 if a.cmd=='generate-keys':generate_keypair(a.private_key,a.public_key);print('Generated signing keys');return
 if a.cmd=='init':
  root.mkdir(parents=True,exist_ok=True)
  if (root/'.pcb-agent-gates.json').exists():raise ValueError('Already initialized')
  d=new_manifest(root.name,v34=True);d['schema']=lifecycle.SCHEMA if a.v37 else peripheral_gate.SCHEMA;write(root,d);print('Initialized',root);return
 # Migration reads legacy data explicitly even with external V3.4 enforcement enabled.
 if a.cmd=='reapprove-v37':
  reapprove_v37(root);print('Archived V3.7 manifest; regenerate evidence and reapprove from Stage 1');return
 if a.cmd=='upgrade-v37':
  upgrade_v37(root);print('Archived V3.6; regenerate evidence and reapprove from Stage 1');return
 if a.cmd=='upgrade-v34':
  upgrade_v34(root,json.loads((root/'.pcb-agent-gates.json').read_text(encoding='utf-8')));print('Archived prior manifest; V3.4 review/reapproval required');return
 if a.cmd=='upgrade-v35':
  d=json.loads((root/'.pcb-agent-gates.json').read_text(encoding='utf-8'))
  if d.get('schema') not in ('kicad-auto-layout-v2.9-gates-4',engineering_gate.SCHEMA):raise ValueError('Unsupported migration source')
  archive=root/'.pcb-agent-evidence'/'pre-v35-manifest.json';archive.parent.mkdir(parents=True,exist_ok=True)
  if archive.exists():raise ValueError('Historical archive exists')
  shutil.copy2(root/'.pcb-agent-gates.json',archive);d['schema']=strategy_gate.SCHEMA
  for stage in d['stages'].values():stage['approval']=None
  write(root,d);print('Archived prior manifest; V3.5 reapproval required');return
 if a.cmd=='upgrade-v36':
  d=json.loads((root/'.pcb-agent-gates.json').read_text(encoding='utf-8'))
  if d.get('schema')!=strategy_gate.SCHEMA:raise ValueError('Upgrade V3.5 first')
  archive=root/'.pcb-agent-evidence'/'pre-v36-manifest.json';archive.parent.mkdir(parents=True,exist_ok=True)
  if archive.exists():raise ValueError('Historical archive exists')
  shutil.copy2(root/'.pcb-agent-gates.json',archive);d['schema']=peripheral_gate.SCHEMA
  for stage in d['stages'].values():stage['approval']=None
  write(root,d);print('Archived prior manifest; V3.6 reapproval required');return
 if a.cmd=='reapprove-v361':
  reapprove_v361(root);print('Archived original manifest; regenerate all evidence and reapprove from Stage 1');return
 data=read(root)
 if a.cmd=='status':
  for n in STAGES:
   ok,why=approved(root,data,n);print(n,STAGES[n][0], 'APPROVED' if ok else 'OPEN',why)
  return
 n=a.stage
 if a.cmd=='record':record(root,data,n,a.kind,a.path);print('Recorded',n,a.kind);return
 if a.cmd=='approve':
  # Avoid command-line secret leaking into process table/history: input only via TTY.
  if not sys.stdin.isatty():raise ValueError('Interactive TTY required for user-controlled approval')
  approve_stage(root,data,n,a.reviewer,a.note,a.private_key)
  print('Approved',n);return
 if a.cmd=='check':
  target=int(n)-1 if a.entry else int(n)
  for prior in range(1,target+1):
   ok,why=approved(root,data,prior)
   if not ok:raise ValueError(f'Stage {prior}: {why}')
  print('PASS')

if __name__=='__main__':
 try:main()
 except (ValueError,OSError,KeyError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
