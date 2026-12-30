#!/usr/bin/env python3
"""V3.8 isolated candidate planner and quarantine transaction. Not a release path."""
import argparse,json,sys,time,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT))
from layout_v38.router import plan,verify,digest
from layout_v38.review import prepare,review_template
from layout_v38.fanout import fanout
from layout_v38.transaction import stage,audit_external,sha
from layout_v38.external import freerouting,audit_external_engine,SUPPORTED_EXTERNAL_ENGINES
from layout_native_v38 import inspect
from common.path_utils import resolve_path

def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def emit(value,path):
    p=Path(path)
    if p.suffix.lower()!='.json':raise ValueError('New .json report required')
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
    print(json.dumps({'status':value.get('status','REPORT'),'report':str(p)},ensure_ascii=False))

def checked_doc(path):
    d=load(path)
    if d.get('mode')=='NATIVE_EXPERIMENT':
        if sha(d['source_board'])!=d['source_sha256']:raise ValueError('Source PCB changed')
    elif d.get('mode')!='SYNTHETIC_FIXTURE':raise ValueError('Explicit native experiment or synthetic fixture mode required')
    return d

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command',required=True)
    def cmd(name,*args):
        q=s.add_parser(name)
        for arg in args:q.add_argument(arg)
        q.add_argument('-o','--output',required=True);return q
    cmd('geometry','board');cmd('review-template','native');cmd('prepare','native','review');cmd('plan','model');cmd('verify','model','candidate');cmd('fanout','model','request')
    a=cmd('stage','project','destination','model','candidate');a.add_argument('--kicad-cli',default='kicad-cli');a.add_argument('--execute',action='store_true')
    a=cmd('audit-external','before','after','scope');a.add_argument('--engine',choices=list(SUPPORTED_EXTERNAL_ENGINES));a.add_argument('--native-drc',action='store_true');a.add_argument('--visual-dir');a.add_argument('--project');a.add_argument('--schematic');a.add_argument('--kicad-cli',default='kicad-cli')
    a=cmd('freerouting','dsn','jar','jar_sha256','session');a.add_argument('--timeout',type=int,default=600);a.add_argument('--mode',choices=['auto','native','jar'],default='auto');a.add_argument('--max-passes',type=int)
    a=cmd('benchmark','model');a.add_argument('--repeats',type=int,default=3)
    args=p.parse_args();c=args.command
    try:
        out=resolve_path(args.output)
        if out.exists() or out.suffix.lower()!='.json':raise ValueError('New .json output required')
        if any(part in ('.pcb-agent-evidence','release') for part in out.parts):raise ValueError('Do not write into signed evidence or manufacturing package')
        if c=='geometry':r=inspect(Path(args.board))
        elif c=='review-template':r=review_template(load(args.native))
        elif c=='prepare':r=prepare(load(args.native),load(args.review))
        elif c=='plan':
            d=checked_doc(args.model);r=plan(d)
            if r['status']=='CANDIDATE_ONLY':r['screen']=verify(d,r)
        elif c=='verify':r=verify(checked_doc(args.model),load(args.candidate))
        elif c=='fanout':r=fanout(checked_doc(args.model),load(args.request))
        elif c=='stage':
            project=resolve_path(args.project);destination=resolve_path(args.destination)
            if out.is_relative_to(project) or out.is_relative_to(destination):raise ValueError('Transaction report must be external to both project trees')
            r=stage(project,destination,checked_doc(args.model),load(args.candidate),args.kicad_cli,args.execute,inspect)
        elif c=='audit-external':
            scope=load(args.scope)
            if args.engine or args.native_drc or args.visual_dir:
                r=audit_external_engine(args.before,args.after,scope,engine=args.engine or 'external',native_drc=args.native_drc,visual_dir=args.visual_dir,project=args.project,schematic=args.schematic,kicad_cli=args.kicad_cli)
            else:
                r=audit_external(args.before,args.after,scope['allowed_nets'],scope['allowed_layers'])
        elif c=='freerouting':r=freerouting(args.dsn,args.jar,args.jar_sha256,args.session,args.timeout,max_passes=args.max_passes,engine_mode=args.mode)
        else:
            if not 1<=args.repeats<=10:raise ValueError('repeats must be 1..10')
            d=checked_doc(args.model);times=[];results=[]
            for _ in range(args.repeats):
                t=time.perf_counter();v=plan(d)
                if v['status']=='CANDIDATE_ONLY':verify(d,v)
                times.append(time.perf_counter()-t);results.append(digest(v))
            r={'status':'BENCHMARK_PREVIEW_ONLY','repeats':args.repeats,'median_seconds':statistics.median(times),'times_seconds':times,'deterministic':len(set(results))==1,'candidate_status':v['status'],'routes':v['routes'],'native_tested':False}
        emit(r,args.output)
        return 3 if r.get('status') in ('PARTIAL_CANDIDATE','BLOCKED_SCOPE','BLOCKED_LOCKED_CHANGE','BLOCKED_NATIVE_DRC','BLOCKED','BLOCKED_UNMODELED_GEOMETRY','QUARANTINED_DRC_REGRESSION') else 0
    except (ValueError,RuntimeError,OSError,KeyError,TypeError,ArithmeticError) as exc:
        print('BLOCKED: '+str(exc),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
