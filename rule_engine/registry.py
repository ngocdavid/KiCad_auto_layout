"""Unified source-preserving catalog and fail-closed human review ledger."""
import json,hashlib,copy
from functools import lru_cache
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CATALOGS=['expert_rules/catalog.json','expert_rules/multilayer_catalog.json','routing_quality/catalog.json','expert_rules/engineering_audit_catalog.json','routing_strategy/catalog.json']
def hashes():
    return {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in CATALOGS+['rule_engine/conflicts.json']}
PRIORITIES={'P0':'Safety, scope and integrity','P1':'Electrical connectivity, fabrication, mechanics','P2':'SI/PI/EMC, timing, thermal and current','P3':'Professional routing standard','P4':'Optimization','P5':'Visual presentation'}
def priority_hint(i,r):
    if i.startswith('RQ-'):
        n=int(i[3:]);return 'P0' if n in (36,37,41,42,43,44) else 'P2' if 27<=n<=34 else 'P4' if n in (4,5,15,17,18,19,20,21,23,24,25,26) else 'P3'
    if i.startswith('RS-'):return 'P0' if int(i[3:]) in (25,26,27,28,31,32,35,36) else 'P4'
    if i.startswith(('EMI_','POWER_','DECOUPLE_','CLOCK_','EA-RTG-')):return 'P2'
    if i.startswith(('ROUTE_','FUNCTION_')):return 'P4'
    if i.startswith(('DFM_','EA-K10-')):return 'P1'
    # A source rule may span multiple domains; no false authoritative assignment.
    return 'PROJECT_REVIEW'
def _registry_internal():
    # Fresh bytes are the cache key: same-size/mtime edits cannot hide changes.
    # Return a private copy, so callers cannot poison the cached catalog.
    return _parse_catalogs(tuple((p,(ROOT/p).read_bytes()) for p in CATALOGS))
def registry():
    return copy.deepcopy(_registry_internal())
@lru_cache(maxsize=2)
def _parse_catalogs(sources):
    out={}
    for p,raw in sources:
        for r in json.loads(raw.decode('utf-8'))['rules']:
            i=r['id']
            if i in out:raise ValueError('Duplicate rule '+i)
            if 'stages' in r: stages=r['stages']
            elif 'stage' in r: stages=[r['stage']]+r.get('review_stages',[])
            else:
                cat=r['category']; stages={'functional_placement':[2,4],'mcu_decoupling':[1,2,3,4],'clock_reset':[1,2,3,4],'power_layout':[1,2,3,4],'routing_style':[3,4],'emi_stackup':[2,3,4],'manufacturing':[2,4,5]}[cat]
            # All rules receive a final disposition; stage assignment is policy, not a source claim.
            out[i]={'source':p,'stages':sorted(set(stages+[5])),'original':r,'priority_hint':priority_hint(i,r),'priority_policy':'Hints do not override mandatory constraints; resolve applicability against project evidence.'}
    return out
def ids(stage):return {i for i,r in _registry_internal().items() if int(stage) in r['stages']}
def conflicts():
    rows=json.loads((ROOT/'rule_engine/conflicts.json').read_text(encoding='utf-8'))['groups']
    known=_registry_internal().keys()
    if any(not set(r['rules'])<=known for r in rows):raise ValueError('Unknown conflict rule')
    return rows
def validate_ledger(rows,stage,files):
    expected=ids(stage)
    if not isinstance(rows,list) or len(rows)!=len(expected) or {r['id'] for r in rows}!=expected:raise ValueError('Incomplete unified rule coverage')
    for r in rows:
        if r.get('decision') not in ('ACCEPTED','NOT_APPLICABLE') or not str(r.get('rationale','')).strip() or not isinstance(r.get('evidence'),list) or not r['evidence'] or not set(r['evidence'])<=files.keys():raise ValueError('Unresolved unified rule '+r['id'])
