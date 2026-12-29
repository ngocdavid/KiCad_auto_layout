"""V3.4 signed-review bundle validation. Evidence integrity, not truth attestation.
The human signature authenticates the exact bundle and its recorded decisions.
"""
import json,hashlib,re
from pathlib import Path,PurePosixPath
from routing_quality.board import load_board
from engineering.core import has_unresolved,validate_profile_keys
from routing_quality.audit import audit,read_catalog,validate_profile
ROOT=Path(__file__).resolve().parents[1]
SCHEMA='kicad-auto-layout-v3.4-gates-1'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def catalog_hashes():
    return {'engineering':sha(ROOT/'expert_rules/engineering_audit_catalog.json'),'routing':sha(ROOT/'routing_quality/catalog.json')}

def catalog_ids(stage):
    rules=json.loads((ROOT/'expert_rules/engineering_audit_catalog.json').read_text(encoding='utf-8'))['rules']
    out={r['id'] for r in rules if int(stage) in r['stages']}
    if int(stage)>=3:out.update(r['id'] for r in read_catalog())
    return out

def member(base,name):
    if not isinstance(name,str) or not name or '\\' in name or '\x00' in name or ':' in name:raise ValueError('Unsafe evidence member')
    rel=PurePosixPath(name)
    if rel.is_absolute() or rel.as_posix()!=name or any(x in ('..','.') for x in name.split('/')) or name.endswith('/'):raise ValueError('Unsafe evidence member')
    p=(base/rel).resolve()
    if not p.is_relative_to(base.resolve()) or not p.is_file():raise ValueError('Missing/escaping engineering evidence: '+name)
    return p

def bundle_members(path):
    path=Path(path); d=json.loads(path.read_text(encoding='utf-8')); files=d.get('files_sha256')
    if d.get('schema')!='engineering-gate-3.4' or not isinstance(files,dict) or not files:raise ValueError('Invalid engineering gate bundle')
    result={}
    for n,h in files.items():
        p=member(path.parent,n)
        if p==path.resolve() or not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h) or sha(p)!=h:raise ValueError('Engineering evidence hash mismatch: '+n)
        result[n]=p
    return d,result

def template(stage,input_path):
    return {'schema':'engineering-gate-3.4','stage':str(stage),'catalog_sha256':catalog_hashes(),'input_sha256':sha(input_path),'reviewer':'','check_decisions':[],'decisions':[{'id':i,'decision':'UNKNOWN','rationale':'','evidence':[]} for i in sorted(catalog_ids(stage))],'files_sha256':{},'routing_profile':None,'engineering_profile':None,'netlist':None,'netlist_export':None,'no_model_reason':'','routing_only_eco':False,'eco_baseline':None,'eco_scope':None}

def validate(path,stage=None,design=None):
    d,files=bundle_members(path); n=str(d.get('stage'))
    if n not in ('1','2','3','4','5') or (stage is not None and str(stage)!=n):raise ValueError('Wrong engineering gate stage')
    if not isinstance(d.get('input_sha256'),str) or not re.fullmatch('[a-f0-9]{64}',d['input_sha256']) or not str(d.get('reviewer','')).strip():raise ValueError('Gate requires input hash and reviewer')
    if d.get('catalog_sha256')!=catalog_hashes():raise ValueError('Catalog revision mismatch; regenerate review')
    rows=d.get('decisions')
    if not isinstance(rows,list) or len(rows)!=len(catalog_ids(n)) or {r.get('id') for r in rows}!=catalog_ids(n):raise ValueError('Incomplete/duplicate engineering rule coverage')
    for r in rows:
        if r.get('decision') not in ('ACCEPTED','NOT_APPLICABLE') or not str(r.get('rationale','')).strip() or not isinstance(r.get('evidence'),list) or not r['evidence'] or any(x not in files for x in r['evidence']):raise ValueError('Unresolved or unsupported rule: '+r['id'])
    if design is None:return d
    if sha(design)!=d['input_sha256']:raise ValueError('Engineering gate belongs to different design snapshot')
    if int(n)>=2:
        if d.get('routing_profile') not in files:raise ValueError('Reviewed routing profile required')
        profile=json.loads(files[d['routing_profile']].read_text(encoding='utf-8')); b=load_board(design);validate_profile(profile,b['layers'])
    if int(n)>=3:
        result=audit(b,profile)
        if result['geometry_gate'].startswith('BLOCKED'):raise ValueError('Measured routing quality blocked')
        if d.get('routing_only_eco') is True:
            from routing_quality.regression import compare
            if d.get('eco_baseline') not in files or d.get('eco_scope') not in files:raise ValueError('ECO baseline/scope required')
            comp=compare(load_board(files[d['eco_baseline']]),b,profile,json.loads(files[d['eco_scope']].read_text(encoding='utf-8')))
            if comp['status']=='BLOCKED':raise ValueError('Routing ECO regression blocked')
    if d.get('engineering_profile') not in files:raise ValueError('Reviewed engineering profile required')
    ep=files[d['engineering_profile']]; p=json.loads(ep.read_text(encoding='utf-8'))
    validate_profile_keys(p)
    if p.get('reviewed') is not True or not str(p.get('source','')).strip() or not str(p.get('reviewer','')).strip():raise ValueError('Engineering profile needs project-specific review and source')
    for field in ('rails','paths','timing_groups','topology','bga','decoupling','stackup','via_span','via_cluster','edge','stitching'):
        specs=p.get(field,[])
        if not isinstance(specs,list) or any(not isinstance(s,dict) or not str(s.get('source','')).strip() for s in specs):raise ValueError('Every declared engineering check needs source: '+field)
    for field in ('return_transition','plane_screen'):
        if field in p and (not isinstance(p[field],dict) or not str(p[field].get('source','')).strip()):raise ValueError('Declared screen needs source: '+field)
    xml=d.get('netlist')
    if xml is not None and xml not in files:raise ValueError('Missing topology netlist evidence')
    if p.get('topology'):
        if xml not in files or d.get('netlist_export') not in files:raise ValueError('Topology requires native netlist export evidence')
        export=json.loads(files[d['netlist_export']].read_text(encoding='utf-8'))
        if export.get('schema')!='native-netlist-export-3.4' or export.get('status')!='EXPORTED' or export.get('exit_code')!=0 or not export.get('kicad_cli_version') or not export.get('command') or export.get('netlist_sha256')!=sha(files[xml]):raise ValueError('Native netlist export evidence mismatch')
        if n=='1' and export.get('schematic_sha256')!=d['input_sha256']:raise ValueError('Netlist export belongs to different schematic')
    if int(n)>=2:
        from scripts.engineering_audit import run
        report=run(design,ep,files[xml] if xml else None)
        checks=[c for c in report['checks'] if not(c['id']=='coverage' and c['status']=='UNKNOWN' and str(d.get('no_model_reason','')).strip())]
    else:
        from engineering.core import netlist,topology,pdn
        if any(p.get(k) for k in ('paths','timing_groups','bga','decoupling','stackup','via_span','via_cluster','edge','stitching','return_transition','plane_screen')):raise ValueError('Stage 1 profile may contain topology and rail models only')
        checks=[{'id':r['id'],**pdn(r)} for r in p.get('rails',[])]
        if p.get('topology'):checks+=topology(netlist(files[xml]),p['topology'])
        if not checks and not str(d.get('no_model_reason','')).strip():raise ValueError('Stage 1 needs explicit model or reviewed no-model rationale')
    for c in checks:
        if has_unresolved(c):raise ValueError('Unresolved measured engineering check: '+c['id'])
    decisions=d.get('check_decisions',[]); ids=[c['id'] for c in checks]
    if len(ids)!=len(set(ids)) or not isinstance(decisions,list) or len(decisions)!=len(checks) or {r.get('id') for r in decisions}!=set(ids):raise ValueError('Explicit review of each measured check required')
    for r in decisions:
        if r.get('decision')!='ACCEPTED' or not str(r.get('rationale','')).strip() or not isinstance(r.get('evidence'),list) or not r['evidence'] or any(x not in files for x in r['evidence']):raise ValueError('Measured check lacks disposition/evidence: '+r['id'])
    return d
