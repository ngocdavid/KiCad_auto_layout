"""Conservative draft assistance. No disposition or approval is manufactured."""
import hashlib,json
from pathlib import Path
from rule_engine.registry import registry,ids,conflicts
from peripheral_interfaces import gate
from . import lifecycle


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def draft(project,stage,artifacts=None,mapping=None):
    """Full review queue, with untrusted evidence suggestions explicitly marked."""
    n=int(stage)
    if n not in range(1,6):raise ValueError('Invalid stage')
    artifacts=artifacts or {}
    if not isinstance(artifacts,dict):raise ValueError('Expected artifact mapping')
    sources={}
    for key,path in artifacts.items():
        p=Path(path).resolve(strict=True)
        if not p.is_file():raise ValueError('Artifact must be a file')
        sources[key]={'path':str(p),'sha256':sha(p)}
    mapping=mapping or {}
    if not isinstance(mapping,dict):raise ValueError('Expected explicit rule-to-artifact mapping')
    expected_ids=ids(n)
    if set(mapping)-expected_ids or any(not isinstance(v,list) or not v or len(set(v))!=len(v) or set(v)-sources.keys() for v in mapping.values()):raise ValueError('Unknown rule or artifact in explicit mapping')
    reg=registry()
    rows=[]
    for i in sorted(ids(n)):
        r=reg[i]
        # Catalog origin is a reading reference, not evidence of compliance.
        rows.append({'id':i,'decision':'UNKNOWN','rationale':'','evidence':[], 'catalog':r['source'],'priority_hint':r['priority_hint'],'requirement':r['original'],'suggested_artifacts':[{'id':k,**sources[k]} for k in mapping.get(i,[])]})
    return {'schema':'v37-full-review-draft-1','stage':n,'status':'DRAFT_REVIEW_REQUIRED','unified_rules':rows,'conflicts':[{'id':r['id'],'decision':'UNKNOWN','rationale':'','evidence':[],'related_rules':r['rules']} for r in conflicts()], 'peripheral':lifecycle.template(project,n),'artifact_inventory':sources,'mapping_status':'EXPLICIT_SUGGESTIONS_ONLY','caveat':'Artifact inventory is not a rule-to-evidence proof. Reviewer must establish relevance, scope, provenance and disposition; signed gate unchanged.'}


def dependency_manifest(paths):
    """Hash explicit input documents/tools. Missing or changed inputs never imply freshness."""
    if not isinstance(paths,dict) or not paths:raise ValueError('Explicit nonempty dependencies required')
    result={}
    for name,path in sorted(paths.items()):
        if not isinstance(name,str) or not name.strip():raise ValueError('Invalid dependency name')
        p=Path(path).resolve(strict=True)
        if not p.is_file():raise ValueError('Dependency must be a file')
        result[name]={'path':str(p),'sha256':sha(p)}
    return {'schema':'v37-dependency-manifest-1','members':result,'fingerprint':gate.digest(result)}


def dependency_status(manifest):
    if manifest.get('schema')!='v37-dependency-manifest-1' or not manifest.get('members') or manifest.get('fingerprint')!=gate.digest(manifest['members']):raise ValueError('Invalid dependency manifest')
    stale=[]
    for name,item in manifest['members'].items():
        try:
            if sha(item['path'])!=item['sha256']:stale.append(name)
        except OSError:stale.append(name)
    return {'status':'STALE' if stale else 'DECLARED_BYTES_UNCHANGED','changed':stale,'caveat':'Only explicit dependencies checked. Not proof of completeness, signed evidence or eligibility for carry-forward.'}
