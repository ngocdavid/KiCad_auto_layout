"""V3.6 additive signed bundle policy. No change to legacy catalog hashes.
Checks declared inventory and bounds; human decisions are not scientific proof.
"""
import copy,json,hashlib
from pathlib import Path
from engineering.gate import bundle_members,sha
from engineering.core import netlist
from rule_engine.constraints import resolve_with_style
from . import peripheral
SCHEMA='kicad-auto-layout-v3.6-gates-1'
ROOT=Path(__file__).resolve().parent
FIELDS={'track_width_mm':'mm','clearance_mm':'mm','via_diameter_mm':'mm','drill_mm':'mm','annular_ring_mm':'mm','delay_ps':'ps','skew_ps':'ps','impedance_ohm':'ohm'}

def hashes():
    return {p.name:sha(p) for p in sorted((ROOT/'interfaces').glob('*.json'))}

def digest(doc):return hashlib.sha256(json.dumps(doc,sort_keys=True,allow_nan=False).encode()).hexdigest()

def extend(d):
    d['peripheral_v36']={'catalog_sha256':hashes(),'project':None,'decisions':[],'coverage_rationale':'','coverage_evidence':[]}
    return d

def project_check(p):
    if not isinstance(p,dict):raise ValueError('Expected peripheral project object')
    if p.get('interfaces')==[]:
        if p.get('no_interfaces_reason') and not p.get('devices'):return {'findings':[],'checklist':[],'constraints':[],'status':'REQUIRES_EXPERT_REVIEW'}
        raise ValueError('No-interface declaration requires rationale and no controller devices')
    r=peripheral.review(p)
    if r['findings']:raise ValueError('Unresolved peripheral findings: '+str(r['findings']))
    for a in p['interfaces']:
        if not a.get('device') or not isinstance(a.get('pin_nets'),dict) or set(a['pin_nets'])!=set(a['pins']) or any(not isinstance(n,str) or not n for n in a['pin_nets'].values()):raise ValueError('Exact pin_nets required for '+a['id'])
        for c in a.get('constraints',[]):
            if c['metric'] in FIELDS and c['unit']!=FIELDS[c['metric']]:raise ValueError('Wrong canonical unit for '+c['metric'])
            if c['net'] not in a['pin_nets'].values():raise ValueError('Constraint net outside declared interface: '+c['net'])
    return r

def augment_constraints(base,report):
    out=copy.deepcopy(base)
    for i,c in enumerate(report['constraints']):
        if c['metric'] not in FIELDS:continue # must be manually dispositioned, not compiled
        if c['net'] not in out['nets']:raise ValueError('Peripheral net absent from routing plan: '+c['net'])
        limits={k:c[k] for k in ('min','max') if c[k] is not None}
        out['rules'].append({'id':'IF36_BOUND_'+str(i),'net':c['net'],'field':c['metric'],'limits':limits,'reviewed':True,'source':', '.join(c['sources'])})
    return out

def validate_common(path,stage,design,prior_project=None):
    d,files=bundle_members(path); s=d.get('peripheral_v36'); n=int(stage)
    if d.get('stage')!=str(stage) or d.get('input_sha256')!=sha(design):raise ValueError('Peripheral evidence design/stage mismatch')
    if not isinstance(s,dict) or s.get('catalog_sha256')!=hashes():raise ValueError('Missing/stale V3.6 peripheral catalog')
    def evidence(row,key):
        v=row.get(key);return isinstance(v,list) and bool(v) and all(isinstance(x,str) and x in files for x in v)
    if not str(s.get('coverage_rationale','')).strip() or not evidence(s,'coverage_evidence'):raise ValueError('Missing human-reviewed inventory completeness evidence')
    if s.get('project') not in files:raise ValueError('Missing peripheral project evidence')
    p=json.loads(files[s['project']].read_text(encoding='utf-8')); report=project_check(p); token=digest(p)
    if prior_project is not None and token!=prior_project:raise ValueError('Peripheral inventory/constraints changed since Stage 1; reapprove')
    if n==1 and p['interfaces']:
        if d.get('netlist') not in files:raise ValueError('Native XML required for peripheral connectivity')
        pins=netlist(files[d['netlist']])
        for a in p['interfaces']:
            for pin,net in a['pin_nets'].items():
                if pins.get((a['device'],pin))!=net:raise ValueError('Peripheral pin/net mismatch: '+a['id']+'/'+pin)
    return d,s,files,p,report,token

def validate_decision(r,files):
    v=r.get('evidence')
    if r.get('decision') not in ('ACCEPTED','NOT_APPLICABLE') or not str(r.get('rationale','')).strip() or not isinstance(v,list) or not v or not all(isinstance(x,str) and x in files for x in v):raise ValueError('Unresolved peripheral decision: '+str((r.get('interface'),r.get('rule'))))
    if r['interface']=='CONSTRAINT' and r['decision']!='ACCEPTED':raise ValueError('Declared constraint must be accepted or removed and reapproved')

def validate_constraints(d,files,report,n):
    if int(n)>=2:
        base=json.loads(files[d['strategy_v35']['constraints']].read_text(encoding='utf-8'));style=json.loads(files[d['routing_profile']].read_text(encoding='utf-8'))
        if resolve_with_style(augment_constraints(base,report),style)['status']=='BLOCKED':raise ValueError('V3.6 interface constraint conflicts with V3.5 routing/style bounds')

def validate(path,stage,design,prior_project=None):
    d,s,files,p,report,token=validate_common(path,stage,design,prior_project)
    expected={(r['interface'],r['rule']) for r in report['checklist']}|{('CONSTRAINT',str(i)) for i in range(len(report['constraints']))}
    rows=s.get('decisions');keys=lambda r:(r.get('interface'),r.get('rule'))
    if not isinstance(rows,list) or len(rows)!=len(expected) or {keys(r) for r in rows}!=expected:raise ValueError('Incomplete peripheral rule/constraint ledger')
    for r in rows:validate_decision(r,files)
    validate_constraints(d,files,report,stage)
    return token

def decision_template(p):
    report=project_check(p)
    return [{'interface':a,'rule':b,'decision':'UNKNOWN','rationale':'','evidence':[]} for a,b in sorted({(r['interface'],r['rule']) for r in report['checklist']}|{('CONSTRAINT',str(i)) for i in range(len(report['constraints']))})]
