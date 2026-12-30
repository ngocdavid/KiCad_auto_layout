#!/usr/bin/env python3
"""Read-only orchestration and draft generation; signing remains workflow.py only."""
import argparse,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
import workflow
from evidence_engine import lifecycle
from peripheral_interfaces import gate,peripheral
from rule_engine.registry import ids,conflicts,registry
from board_model import read,metrics,geometry
from board_model.compare import compare as board_compare
from evidence_engine.review import draft as full_draft,dependency_manifest,dependency_status
from common.path_utils import resolve_path

LAYOUT_V38_CMDS={'geometry','review-template','prepare','plan','verify','fanout','stage','audit-external','freerouting','benchmark'}
LAYOUT_RC3_CMDS={'optimize','quality','tree','native-tree','auto-fanout','prefix-template','signed-plan','signed-verify','signed-quality','signed-optimize','signed-stage'}
IPC_CMDS={'probe','inspect','audit-mcp-edit'}

def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def stage_policy():
    doc=load(ROOT/'policy/stage_policy.json')['stages']
    if set(doc)!=set(workflow.STAGES):raise ValueError('Stage policy coverage mismatch')
    for n,r in doc.items():
        if r['name']!=workflow.STAGES[n][0] or r['required_evidence']!=workflow.required_kinds({'schema':lifecycle.SCHEMA},n) or r['requires_approval']!=list(range(1,int(n))):raise ValueError('Stage policy drift')
        for folder,files in [('playbooks',[r['playbook']]),('agents',[r['agent']]),('scripts',r['scripts']),('references',r['references'])]:
            if any(not (ROOT/folder/f).is_file() for f in files):raise ValueError('Missing stage resource')
    return doc

def status(root):
    d=workflow.read(root); rows=[]
    for n,r in stage_policy().items():
        ok,why=workflow.approved(root,d,n);required=workflow.required_kinds(d,n)
        rows.append({'stage':int(n),'name':r['name'],'approved':ok,'reason':why,'missing_evidence':[k for k in required if k not in d['stages'][n]['evidence']]})
    return {'schema':d['schema'],'stages':rows,'next_open':next((r['stage'] for r in rows if not r['approved']),None),'release_approved':all(r['approved'] for r in rows)}

def preflight(root,stage):
    s=status(root);missing=[r for r in s['stages'] if r['stage']<int(stage) and not r['approved']]
    return {'stage':int(stage),'status':'BLOCKED' if missing else 'ENTRY_CHECKS_ONLY_PASS','prior_blockers':missing,'current_missing':s['stages'][int(stage)-1]['missing_evidence'],'caveat':'Not approval; run all stage/native checks.'}

def context(root,stage,inventory=None,mode='DESIGN',group=None,include_rules=False):
    r=stage_policy()[str(stage)];rows=[];st=None
    if (root/'.pcb-agent-gates.json').exists():st=status(root)
    if inventory:
        p=load(inventory);report=gate.project_check(p)
        modern=st is not None and st['schema']==lifecycle.SCHEMA
        rows=lifecycle.template(p,stage) if modern else gate.decision_template(p)
    result=['# Agent context — Stage '+str(stage)+' / '+mode,'', (ROOT/'policy/CURRENT_POLICY.md').read_text(encoding='utf-8'),(ROOT/'playbooks'/r['playbook']).read_text(encoding='utf-8')]
    if mode!='DESIGN':result.append((ROOT/'playbooks'/('DESIGN_REVIEW.md' if mode=='REVIEW' else 'DESIGN_REPAIR.md')).read_text(encoding='utf-8'))
    result+=['## Required rule IDs (load actual criteria by ID)', ', '.join(sorted(ids(stage))), 'Conflict groups (review all applicable): '+', '.join(x['id'] for x in conflicts())]
    result+=['## Technical references', '\n'.join('- references/'+x for x in r['references']), '## Stage tools', '\n'.join('- scripts/'+x for x in r['scripts'])]
    if include_rules:
        reg=registry();result+=['## Inherited criteria', '\n'.join('- '+i+': '+json.dumps(reg[i]['original'],ensure_ascii=False) for i in sorted(ids(stage)))]
        if inventory:result+=['## Interface requirements', '\n'.join('- '+x['interface']+' / '+x['rule']+': '+x['requirement'] for x in report['checklist'])]
    if inventory:result+=['## Peripheral decisions for declared instances (review inventory completeness; no automatic N/A)', '\n'.join(f"- {x['interface']} / {x['rule']} / {x.get('phase','VERIFY')}" for x in rows)]
    else:result+=['## Inventory missing','Identify all device interfaces before finalizing scope. No IF rule exclusion authorized.']
    if group:
        data=workflow.read(root);ok,why=workflow.approved(root,data,2)
        if not ok:raise ValueError('Signed Stage 2 plan required for group context: '+why)
        e=data['stages']['2']['evidence'];d,files=gate.bundle_members(root/e['engineering_gate']['path']);plan=load(files[d['strategy_v35']['plan']]);matches=[g for g in plan['groups'] if g['id']==group]
        if len(matches)!=1:raise ValueError('Unknown routing group')
        result+=['## Focus group (other constraints and locks remain mandatory)',json.dumps(matches[0],indent=2)]
    if st:result+=['## Workflow status',json.dumps(st,indent=2)]
    else:result+=['## Workflow status','Not initialized; REVIEW is read-only; DESIGN requires explicit initialization.']
    return '\n\n'.join(result)+'\n'

def ledger(root,stage,inventory,carry=False):
    p=load(inventory);d=workflow.read(root);n=int(stage)
    if d['schema']!=lifecycle.SCHEMA:
        if carry:raise ValueError('Carry-forward requires V3.7 schema')
        return {'schema':'legacy-draft','decisions':gate.decision_template(p),'status':'DRAFT'}
    rows=lifecycle.template(p,n); carried=0
    if carry:
        if n!=5:raise ValueError('Carry-forward limited to Stage 5')
        ok,why=workflow.approved(root,d,1)
        if not ok:raise ValueError('Stage 1 invalid: '+why)
        se=d['stages']['1']['evidence'];origin=root/se['engineering_gate']['path'];od,files=gate.bundle_members(origin);s=od['peripheral_v36'];op=load(files[s['project']]);token=gate.digest(p)
        if token!=gate.digest(op):raise ValueError('Interface intent changed; reapprove Stage 1')
        old={lifecycle.origin_key(r):r for r in s['decisions']}
        for i,r in enumerate(rows):
            prev=old.get(lifecycle.origin_key(r));
            if prev and r['interface']!='CONSTRAINT' and lifecycle.policy()[r['rule']]['carry_forward'] and prev['decision']=='ACCEPTED':
                rows[i]=lifecycle.carry_row(prev,origin,d['source_tree']['sha256'],token);carried+=1
    return {'schema':'v37-ledger-draft','status':'DRAFT_REVIEW_REQUIRED','policy_identity':lifecycle.policy_stamp(),'stage':n,'decisions':rows,'carried':carried,'remaining':len(rows)-carried,'caveat':'Transfer only rows to template; still requires native and signed gates.'}

def impact(root,inventory):
    d=workflow.read(root);p=load(inventory);gate.project_check(p);ok,why=workflow.approved(root,d,1)
    if not ok:return {'status':'STALE_OR_UNVERIFIED','affected_from_stage':1,'reason':why}
    se=d['stages']['1']['evidence'];od,files=gate.bundle_members(root/se['engineering_gate']['path']);old=load(files[od['peripheral_v36']['project']]);same=gate.digest(p)==gate.digest(old)
    return {'status':'INTENT_UNCHANGED_PHYSICAL_REVIEW_REQUIRED' if same else 'STALE','affected_from_stage':2 if same else 1,'intent_sha256':gate.digest(p),'previous_intent_sha256':gate.digest(old),'caveat':'Conservative impact screen; inspect actual ECO, dependencies and native checks before reuse.'}

def emit(obj,out,root,inputs=()):
    text=obj if isinstance(obj,str) else json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
    if out:
        root=resolve_path(root); path=resolve_path(out)
        if path in {resolve_path(x) for x in inputs if x}:raise ValueError('Output aliases input')
        # Reports outside project, or dedicated review/evidence folder, new files only.
        if path.is_relative_to(root) and not any(path.is_relative_to(root/d) for d in ('review','evidence')):raise ValueError('Output must be outside project or within review/evidence; never overwrite snapshots')
        if path.is_relative_to(root/'.pcb-agent-evidence') or path.suffix.lower() not in ('.json','.md','.txt'):raise ValueError('Unsafe report path')
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('x',encoding='utf-8') as f:f.write(text)
    else:print(text)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',default='.');sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('doctor');i=sub.add_parser('init');i.add_argument('--v37',action='store_true');sub.add_parser('status')
    for name in ('inspect','review'):
        q=sub.add_parser(name);q.add_argument('board');q.add_argument('-o','--output')
        if name=='review':
            q.add_argument('--routing-profile');q.add_argument('--engineering-profile');q.add_argument('--netlist');q.add_argument('--native-drc',action='store_true');q.add_argument('--kicad-cli',default='kicad-cli')
    q=sub.add_parser('preflight');q.add_argument('--stage',choices=list('12345'),required=True)
    q=sub.add_parser('context');q.add_argument('--stage',choices=list('12345'),required=True);q.add_argument('--inventory');q.add_argument('--group');q.add_argument('--include-rules',action='store_true');q.add_argument('--mode',choices=['DESIGN','REVIEW','REPAIR'],default='DESIGN');q.add_argument('-o','--output')
    q=sub.add_parser('ledger');q.add_argument('--stage',choices=list('12345'),required=True);q.add_argument('--inventory',required=True);q.add_argument('--carry-stage1',action='store_true');q.add_argument('--full',action='store_true');q.add_argument('--artifacts');q.add_argument('--mapping');q.add_argument('-o','--output')
    for name in ('plan','repair'):
        q=sub.add_parser(name);q.add_argument('--inventory',required=True);q.add_argument('--before');q.add_argument('--after');q.add_argument('-o','--output')
    q=sub.add_parser('compare');q.add_argument('before');q.add_argument('after');q.add_argument('-o','--output')
    q=sub.add_parser('dependencies');q.add_argument('mapping');q.add_argument('--check',action='store_true');q.add_argument('-o','--output')
    q=sub.add_parser('verify');q.add_argument('--stage',choices=list('12345'),required=True)
    q=sub.add_parser('release');q.add_argument('--output',required=True);q.add_argument('--execute',action='store_true');q.add_argument('--variant');q.add_argument('--jobset');q.add_argument('--jobset-output');q.add_argument('--with-renders',action='store_true');q.add_argument('--kicad-cli',default='kicad-cli')
    q=sub.add_parser('visual-review');q.add_argument('board');q.add_argument('--out-dir','-o',required=True);q.add_argument('--schematic');q.add_argument('--variant');q.add_argument('--width',type=int,default=1600);q.add_argument('--height',type=int,default=900);q.add_argument('--quality',choices=['basic','high'],default='basic');q.add_argument('--iso',action='store_true');q.add_argument('--skip-render',action='store_true');q.add_argument('--kicad-cli',default='kicad-cli');q.add_argument('--dry-run',action='store_true')
    q=sub.add_parser('layout',help='Unified proxy for quarantined V3.8 layout commands (layout_v38.py + layout_rc3.py)');q.add_argument('subcommand',choices=sorted(LAYOUT_V38_CMDS|LAYOUT_RC3_CMDS));q.add_argument('layout_args',nargs=argparse.REMAINDER)
    q=sub.add_parser('ipc',help='KiCad 9/10/11 IPC API (kipy) inspection and MCP post-edit governance audit');q.add_argument('ipc_subcommand',choices=sorted(IPC_CMDS));q.add_argument('ipc_args',nargs=argparse.REMAINDER)
    q=sub.add_parser('install-skill',help='Install or uninstall this skill for Claude Code and OpenAI Codex');q.add_argument('--target',choices=['claude','codex','all'],default='all');q.add_argument('--scope',choices=['user','project'],default='user');q.add_argument('--project-dir');q.add_argument('--home');q.add_argument('--mode',choices=['auto','symlink','copy'],default='auto');q.add_argument('--force',action='store_true');q.add_argument('--uninstall',action='store_true');q.add_argument('--dry-run',action='store_true');q.add_argument('--print-rules',action='store_true')
    a=p.parse_args();root=resolve_path(a.project);cmd=a.cmd
    if cmd in ('doctor','init','verify','release','visual-review','layout','ipc','install-skill'):
        if cmd=='doctor':script='doctor.py';args=[]
        elif cmd=='init':script='workflow.py';args=['--project',str(root),'init']+(['--v37'] if a.v37 else [])
        elif cmd=='verify':script='workflow.py';args=['--project',str(root),'check',a.stage]
        elif cmd=='visual-review':
            script='visual_review.py';args=[a.board,'--out-dir',a.out_dir,'--project',str(root),'--width',str(a.width),'--height',str(a.height),'--quality',a.quality,'--kicad-cli',a.kicad_cli]
            if a.schematic:args+=['--schematic',a.schematic]
            if a.variant:args+=['--variant',a.variant]
            if a.iso:args.append('--iso')
            if a.skip_render:args.append('--skip-render')
            if a.dry_run:args.append('--dry-run')
        elif cmd=='layout':
            script='layout_v38.py' if a.subcommand in LAYOUT_V38_CMDS else 'layout_rc3.py'
            args=[a.subcommand,*a.layout_args]
        elif cmd=='ipc':
            script='ipc_bridge.py'
            args=[a.ipc_subcommand,*a.ipc_args]
            if a.ipc_subcommand in ('inspect','audit-mcp-edit') and '--project' not in a.ipc_args and '-h' not in a.ipc_args and '--help' not in a.ipc_args:
                args+=['--project',str(root)]
        elif cmd=='install-skill':
            script='install_agent_skill.py'
            args=['--target',a.target,'--scope',a.scope,'--mode',a.mode]
            if a.project_dir:args+=['--project-dir',a.project_dir]
            if a.home:args+=['--home',a.home]
            if a.force:args.append('--force')
            if a.uninstall:args.append('--uninstall')
            if a.dry_run:args.append('--dry-run')
            if a.print_rules:args.append('--print-rules')
        else:
            script='pcba_release.py';args=['--project',str(root),'--output',a.output,'--kicad-cli',a.kicad_cli]+(['--execute'] if a.execute else [])
            if a.variant:args+=['--variant',a.variant]
            if a.jobset:args+=['--jobset',a.jobset]
            if a.jobset_output:args+=['--jobset-output',a.jobset_output]
            if a.with_renders:args.append('--with-renders')
        return subprocess.run([sys.executable,str(ROOT/'scripts'/script),*args],timeout=1800).returncode
    if cmd=='status':obj=status(root)
    elif cmd=='preflight':obj=preflight(root,a.stage)
    elif cmd in ('inspect','review'):
        b=read(a.board);obj={'geometry':geometry(b),'metrics':metrics(b),'mode':'READ_ONLY','status':'REVIEW_REQUIRED','native_drc':'NOT_RUN'}
        if cmd=='review':
            if a.routing_profile:
                from routing_quality.audit import audit
                obj['routing_audit']=audit(b,load(a.routing_profile))
                if obj['routing_audit']['geometry_gate'].startswith('BLOCKED'):obj['status']='BLOCKED'
            if a.engineering_profile:
                from engineering_audit import run as engineering_run
                obj['engineering_audit']=engineering_run(a.board,a.engineering_profile,a.netlist)
                if obj['engineering_audit']['status']=='BLOCKED':obj['status']='BLOCKED'
            if a.native_drc:
                from native_smoke_v37 import run as native_run
                obj['native_drc']=native_run(a.board,a.kicad_cli)['native_drc']
                if not obj['native_drc'].get('zero_reported_issues'):obj['status']='BLOCKED'
            if read(a.board)['sha256']!=b['sha256']:raise ValueError('Source changed during review')
    elif cmd=='context':obj=context(root,a.stage,a.inventory,a.mode,a.group,a.include_rules)
    elif cmd=='ledger':
        obj=ledger(root,a.stage,a.inventory,a.carry_stage1)
        if (a.artifacts or a.mapping) and not a.full:raise ValueError('Artifact mapping requires --full')
        if a.full:
            obj['full_review']=full_draft(load(a.inventory),a.stage,load(a.artifacts) if a.artifacts else None,load(a.mapping) if a.mapping else None)
            obj['full_review']['peripheral']=obj['decisions']
    elif cmd=='compare':obj=board_compare(a.before,a.after)
    elif cmd=='dependencies':obj=dependency_status(load(a.mapping)) if a.check else dependency_manifest(load(a.mapping))
    else:
        obj=impact(root,a.inventory)
        if bool(a.before)!=bool(a.after):raise ValueError('Both --before and --after required')
        if a.before:
            obj['board_impact']=board_compare(a.before,a.after)
            if obj['board_impact']['status']=='BLOCKED_LOCKED_CHANGE':obj['status']='BLOCKED_LOCKED_CHANGE'
    emit(obj,getattr(a,'output',None),root,(getattr(a,'board',None),getattr(a,'inventory',None),getattr(a,'before',None),getattr(a,'after',None),getattr(a,'mapping',None),getattr(a,'routing_profile',None),getattr(a,'engineering_profile',None),getattr(a,'netlist',None),getattr(a,'artifacts',None)))
    return 2 if isinstance(obj,dict) and obj.get('status') in ('BLOCKED','BLOCKED_LOCKED_CHANGE','STALE','STALE_OR_UNVERIFIED') else 0
if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired) as exc:print('ERROR:',exc,file=sys.stderr);raise SystemExit(2)
