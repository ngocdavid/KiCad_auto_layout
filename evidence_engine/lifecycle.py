"""V3.7 explicit stage policy. Never infer applicability or technical PASS."""
import json
from pathlib import Path
from peripheral_interfaces import gate,peripheral
ROOT=Path(__file__).resolve().parents[1]
POLICY=ROOT/'rule_engine/policy_v37/peripheral_lifecycle.json'
SCHEMA='kicad-auto-layout-v3.7-gates-1'

def policy():
    d=json.loads(POLICY.read_text(encoding='utf-8'))
    rules={r['id']:r['requirement'] for f in peripheral.registry().values() for r in peripheral.load(peripheral.ROOT/'interfaces'/f['file'])['rules']}
    if d['schema']!='peripheral-lifecycle-v37-1' or set(d['rules'])!=set(rules):raise ValueError('Invalid lifecycle coverage')
    for i,r in d['rules'].items():
        v=r['verification_stages']; p=r['planning_stage']
        if r['requirement']!=rules[i] or not v or len(set(v))!=len(v) or any(type(n)!=int or n not in (1,2,3,4) for n in v) or p not in (None,1) or r['release_required'] is not True or not r['depends_on'] or (r['carry_forward'] and (v!=[1] or p is not None)):raise ValueError('Invalid lifecycle policy '+i)
    return d['rules']

def policy_stamp():
    # Content identity of the policy and its local validators, not authentication of external tools.
    members=['scripts/workflow.py','scripts/engineering_audit.py','scripts/native_check.py','scripts/project_rules.py']
    for folder in ('evidence_engine','peripheral_interfaces','engineering','routing_strategy','routing_quality','rule_engine','common','algorithms','constraint_compiler'):
        members.extend(p.relative_to(ROOT).as_posix() for p in (ROOT/folder).rglob('*.py') if '__pycache__' not in p.parts)
    return {'policy_sha256':gate.sha(POLICY),'validator_sha256':gate.digest({name:gate.sha(ROOT/name) for name in members})}

def phase(rule,n):
    if n==5:return 'RELEASE'
    if n in rule['verification_stages']:return 'VERIFY'
    if n==rule['planning_stage']:return 'PLAN'
    return None

def expected(report,n):
    n=int(n); rules=policy(); out={}
    for r in report['checklist']:
        ph=phase(rules[r['rule']],n)
        if ph:out[(r['interface'],r['rule'])]=ph
    out.update({('CONSTRAINT',str(i)):'VERIFY' for i in range(len(report['constraints']))})
    return out

def template(project,n):
    report=gate.project_check(project)
    return [{'interface':a,'rule':b,'phase':ph,'decision':'UNKNOWN','rationale':'','evidence':[]} for (a,b),ph in sorted(expected(report,n).items())]

def extend(d,project,n):
    gate.extend(d);d['lifecycle_v37']=policy_stamp()
    d['peripheral_v36']['decisions']=template(project,n)
    return d

def origin_key(row):return (row['interface'],row['rule'])

def carry_row(row,origin_bundle,source_tree_hash,project_hash):
    """Build a reference only; caller must establish signed origin and current source tree."""
    if row.get('decision')!='ACCEPTED' or row.get('phase')!='VERIFY' or not policy()[row['rule']]['carry_forward']:raise ValueError('Rule is not eligible for carry-forward')
    _,origin_files=gate.bundle_members(origin_bundle)
    names=row.get('evidence')
    if not isinstance(names,list) or not names or any(n not in origin_files for n in names):raise ValueError('Missing origin source evidence')
    return {'interface':row['interface'],'rule':row['rule'],'phase':'RELEASE','decision':'CARRIED_FORWARD','rationale':'Reference to verified Stage 1 decision; current source bytes and human release review required.','evidence':list(names), 'origin':{'stage':1,'bundle_sha256':gate.sha(origin_bundle),'decision_sha256':gate.digest(row),'source_tree_sha256':source_tree_hash,'interface_intent_sha256':project_hash,'policy_identity':policy_stamp()}}

def validate(path,n,design,prior_project=None,*,origin_bundle=None,source_tree_hash=None):
    d,s,files,p,report,token=gate.validate_common(path,n,design,prior_project)
    n=int(n)
    if d.get('lifecycle_v37')!=policy_stamp():raise ValueError('Missing/stale V3.7 lifecycle policy')
    want=expected(report,n); rows=s.get('decisions')
    if not isinstance(rows,list) or len(rows)!=len(want) or {origin_key(r) for r in rows}!=set(want):raise ValueError('Incomplete V3.7 lifecycle ledger')
    origin_rows={};origin_files={}
    if origin_bundle is not None:
        od,of=gate.bundle_members(origin_bundle);origin_files=of
        os=od['peripheral_v36']; op=json.loads(of[os['project']].read_text(encoding='utf-8'))
        if od['stage']!='1' or od.get('lifecycle_v37')!=d['lifecycle_v37'] or gate.digest(op)!=token or not source_tree_hash:raise ValueError('Stale/mismatched Stage 1 origin')
        origin_rows={origin_key(r):r for r in os['decisions']}
    for row in rows:
        key=origin_key(row)
        if row.get('phase')!=want[key]:raise ValueError('Wrong rule lifecycle phase')
        if row.get('decision')=='CARRIED_FORWARD':
            if n!=5 or key not in origin_rows:raise ValueError('Carry-forward requires authenticated Stage 1 origin')
            if row!=carry_row(origin_rows[key],origin_bundle,source_tree_hash,token):raise ValueError('Stale/tampered carry-forward reference')
            if any(name not in files or gate.sha(files[name])!=gate.sha(origin_files[name]) for name in row['evidence']):raise ValueError('Carry-forward current source evidence missing or changed')
        else:gate.validate_decision(row,files)
    gate.validate_constraints(d,files,report,n)
    return token
