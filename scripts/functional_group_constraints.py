#!/usr/bin/env python3
"""Create REVIEW-ONLY placement constraints from explicitly tagged functional groups.
Optional inferred memberships are only suggestions and never silently authoritative.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse, json, re
from pathlib import Path
from netlist_audit import parse_xml

GROUPS=('power_input','power_regulation','processor','clock','reset_boot','program_debug','memory','analog','rf','sensor','external_interfaces','protection')

def build(xml_path, manifest_path, base_constraints=None):
    comps,nets,issues=parse_xml(xml_path)
    manifest=json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    cfg=json.loads(Path(base_constraints).read_text(encoding='utf-8')) if base_constraints else {}
    groups={};unassigned=[];conflicts=[];pairs=[];locked=[]
    bygroup={}
    for name,details in manifest.get('blocks',{}).items():
        for ref in details.get('refs',[]):
            if ref not in comps:continue
            if ref in groups and groups[ref]!=name:
                conflicts.append({'ref':ref,'groups':[groups[ref],name]});continue
            groups[ref]=name;bygroup.setdefault(name,[]).append(ref)
    unassigned=sorted(set(comps)-set(groups))
    for relation in manifest.get('placement_relations',[]):
        a,b=relation.get('a'),relation.get('b')
        if a not in comps or b not in comps:
            issues.append({'level':'error','code':'PLACEMENT_UNKNOWN_REF','relation':relation});continue
        d=relation.get('target_max_mm')
        if not isinstance(d,(int,float)) or d<=0:
            issues.append({'level':'error','code':'PLACEMENT_DISTANCE_INVALID','relation':relation});continue
        if not relation.get('evidence'):
            issues.append({'level':'error','code':'PLACEMENT_EVIDENCE_REQUIRED','relation':relation});continue
        pairs.append([a,b,float(d)])
    for ref in manifest.get('mechanically_locked_refs',[]):
        if ref not in comps:issues.append({'level':'error','code':'LOCKED_UNKNOWN_REF','ref':ref})
        else:locked.append(ref)
    cfg['groups']=groups;cfg['proximity_pairs']=pairs
    cfg['locked_refs']=sorted(set(cfg.get('locked_refs',[]))|set(locked))
    # These are requirements for reviewers, not features promised by the existing SA engine.
    review={'unassigned_refs':unassigned,'conflicting_group_memberships':conflicts,
            'critical_block_refs':bygroup,'issues':issues,
            'restrictions':['Distances in proximity_pairs are soft score penalties in placement.py, NOT strict constraints.',
                            'Group coherence is a soft score; pad direction, copper return, thermal and RF require engineering review.',
                            'Existing footprint geometry must pass native KiCad courtyard/DRC review.',
                            'Never place from this file without reviewing memberships and mechanical anchors.']}
    return {'schema':'functional-placement-review-1','constraints':cfg,'review':review,'ready_for_review':not conflicts and not any(i.get('level')=='error' for i in issues)}

def main():
    p=argparse.ArgumentParser();p.add_argument('netlist_xml');p.add_argument('manifest_json');p.add_argument('--base-constraints');p.add_argument('-o','--output',required=True)
    a=p.parse_args();out=build(a.netlist_xml,a.manifest_json,a.base_constraints)
    Path(a.output).write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('Groups:',len(set(out['constraints']['groups'].values())),'unassigned:',len(out['review']['unassigned_refs']))
    return 0 if out['ready_for_review'] else 2
if __name__=='__main__':raise SystemExit(main())
