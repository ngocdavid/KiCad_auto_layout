"""Inventory-level ECO impact; not geometric equivalence or connectivity verification."""
from .reader import read,metrics,geometry


def compare(before,after):
    a,b=read(before),read(after)
    ao,bo=a['objects'],b['objects'];common=ao.keys()&bo.keys()
    added=sorted(bo.keys()-ao.keys());removed=sorted(ao.keys()-bo.keys());modified=sorted(k for k in common if ao[k]['fingerprint']!=bo[k]['fingerprint'])
    nets=sorted({o[k]['net'] for o,ks in ((ao,removed+modified),(bo,added+modified)) for k in ks})
    locked=sorted(k for k in removed+modified if ao[k]['locked'])
    fixed=a['fixed_sha256']!=b['fixed_sha256'];fills=a['zone_fill_sha256']!=b['zone_fill_sha256']
    stage=2 if fixed else 3 if added or removed or modified or fills else None
    return {'schema':'v37-board-impact-1','status':'BLOCKED_LOCKED_CHANGE' if locked else 'REVIEW_REQUIRED','before_sha256':a['sha256'],'after_sha256':b['sha256'],'added':added,'removed':removed,'modified':modified,'changed_nets':nets,'changed_locked_objects':locked,'fixed_content_changed':fixed,'zone_fill_changed':fills,'earliest_possible_pcb_stage':stage,'before_metrics':metrics(a),'after_metrics':metrics(b),'caveat':'PCB-only screen; schematic, external sources, signed plan, group locks, native ERC/DRC and full regression must be checked separately. No approval.'}
