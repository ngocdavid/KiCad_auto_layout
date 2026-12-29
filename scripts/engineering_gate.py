#!/usr/bin/env python3
"""Create a review template, hash explicitly selected adjacent evidence, or verify a bundle."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engineering.gate import template,validate,member,sha

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    t=s.add_parser('template');t.add_argument('--stage',choices=list('12345'),required=True);t.add_argument('--design',required=True);t.add_argument('-o',required=True);t.add_argument('--v35',action='store_true');t.add_argument('--v36',action='store_true');t.add_argument('--v37',action='store_true');t.add_argument('--peripheral-project')
    h=s.add_parser('seal');h.add_argument('draft');h.add_argument('-o',required=True)
    v=s.add_parser('verify');v.add_argument('bundle');v.add_argument('--design',required=True);v.add_argument('--stage',choices=list('12345'),required=True)
    a=p.parse_args()
    if a.cmd=='verify':
        d=validate(a.bundle,a.stage,a.design)
        if 'strategy_v35' in d:
            from routing_strategy.gate import validate as validate35
            validate35(a.bundle,a.stage,a.design)
        if 'lifecycle_v37' in d:
            from evidence_engine.lifecycle import validate as validate37
            validate37(a.bundle,a.stage,a.design)
        elif 'peripheral_v36' in d:
            from peripheral_interfaces.gate import validate as validate36
            validate36(a.bundle,a.stage,a.design)
        print('BUNDLE_VALID; cross-stage checks and human Ed25519 signature still required');return
    out=Path(a.o).resolve();out.parent.mkdir(parents=True,exist_ok=True)
    if a.cmd=='template':
        d=template(a.stage,a.design)
        if a.v35 or a.v36 or a.v37:
            from routing_strategy.gate import extend
            from rule_engine.registry import conflicts
            extend(d,a.stage);d['strategy_v35']['conflicts']=[{'id':r['id'],'decision':'UNKNOWN','rationale':'','evidence':[]} for r in conflicts()]
        if a.v36 or a.v37:
            from peripheral_interfaces.gate import extend as extend36,decision_template
            extend36(d)
            if a.peripheral_project:
                pp=Path(a.peripheral_project).resolve()
                if not pp.is_relative_to(out.parent):raise ValueError('Peripheral project must be adjacent evidence')
                d['peripheral_v36']['project']=pp.relative_to(out.parent).as_posix()
                project=json.loads(pp.read_text(encoding='utf-8'))
                if a.v37:
                    from evidence_engine.lifecycle import template as template37, policy_stamp
                    d['lifecycle_v37']=policy_stamp()
                    d['peripheral_v36']['decisions']=template37(project,a.stage)
                else:d['peripheral_v36']['decisions']=decision_template(project)
            elif a.v37:raise ValueError('--v37 requires --peripheral-project')
    else:
        draft=Path(a.draft).resolve();d=json.loads(draft.read_text(encoding='utf-8'))
        if draft.parent!=out.parent:raise ValueError('Seal beside draft and evidence')
        files=set(d.get('files_sha256',{}))
        for r in d['decisions']+d.get('check_decisions',[]):files.update(r.get('evidence',[]))
        for k in ('routing_profile','engineering_profile','netlist','netlist_export','eco_baseline','eco_scope'):
            if d.get(k):files.add(d[k])
        if 'strategy_v35' in d:
            st=d['strategy_v35']
            for r in st['ledger']+st['conflicts']:files.update(r.get('evidence',[]))
            for k in ('plan','constraints','group_status','classification'):
                if st.get(k):files.add(st[k])
            if st.get('group_status'):
                state=json.loads(member(out.parent,st['group_status']).read_text(encoding='utf-8'))
                for r in state['groups']+state.get('corridor_dispositions',[]):
                    files.update(r.get('evidence',[]))
                    if r.get('snapshot'):files.add(r['snapshot'])
        if 'peripheral_v36' in d:
            ps=d['peripheral_v36'];files.update(ps.get('coverage_evidence',[]))
            if ps.get('project'):files.add(ps['project'])
            for r in ps.get('decisions',[]):files.update(r.get('evidence',[]))
        d['files_sha256']={n:sha(member(out.parent,n)) for n in sorted(files)}
    with out.open('x', encoding='utf-8') as f:json.dump(d,f,indent=2);f.write('\n')
    print(out)
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,TypeError,OSError,ArithmeticError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
