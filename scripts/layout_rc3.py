#!/usr/bin/env python3
"""RC3 experimental signed group planning and optimization; no promotion."""
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from layout_v38.signed_scope import scope
from layout_v38.optimization import optimize,quality_report,terminal_tree,native_tree,auto_fanout
from layout_v38.router import plan,verify,digest
from layout_v38.review import prepare
from layout_v38.transaction import stage,sha
from layout_native_v38 import inspect
from common.path_utils import resolve_path


def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def emit(p,r):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def model(p):
    d=load(p)
    if d.get('mode')=='NATIVE_EXPERIMENT':
        if sha(d['source_board'])!=d['source_sha256']:raise ValueError('Stale source')
    elif d.get('mode')!='SYNTHETIC_FIXTURE':raise ValueError('Unsupported model mode')
    if d.get('signed_scope'):raise ValueError('Pass original reviewed model, not derived signed model')
    return d

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='cmd',required=True)
    for name in ('signed-plan','signed-verify','signed-quality','signed-stage','prefix-template','signed-optimize','optimize','quality','tree','native-tree','auto-fanout'):
        q=sp.add_parser(name)
        if name.startswith('signed-') or name=='prefix-template':
            q.add_argument('project');q.add_argument('group');q.add_argument('model');q.add_argument('--receipt')
            if name in ('signed-verify','signed-quality','signed-stage'):q.add_argument('candidate')
            if name=='signed-stage':q.add_argument('destination');q.add_argument('--execute',action='store_true');q.add_argument('--kicad-cli',default='kicad-cli')
        elif name=='native-tree':q.add_argument('native');q.add_argument('review');q.add_argument('request')
        elif name=='quality':q.add_argument('model');q.add_argument('candidate')
        else:
            q.add_argument('model')
            if name in ('tree','auto-fanout'):q.add_argument('request')
        if name in ('optimize','signed-optimize'):q.add_argument('--attempts',type=int,default=4)
        q.add_argument('-o','--output',required=True)
    a=p.parse_args()
    try:
        out=resolve_path(a.output)
        if out.exists() or out.suffix.lower()!='.json' or any(x in out.parts for x in ('.pcb-agent-evidence','release')):raise ValueError('New external JSON report required')
        if a.cmd.startswith('signed-') or a.cmd=='prefix-template':
            root=resolve_path(a.project);d=model(a.model);receipt=load(a.receipt) if a.receipt else None
            # Fresh actual extraction rather than trusting a user-edited reviewed model.
            if digest(prepare(inspect(Path(d['source_board'])),d['review_spec']))!=digest(d):raise ValueError('Model differs from current native extraction')
            if a.cmd=='prefix-template':r=scope(root,d,a.group,receipt,draft=True)
            else:
                def check(m):return scope(root,m,a.group,receipt)
                sd=check(d)
                if a.cmd=='signed-plan':
                    r=plan(sd)
                    if r['status']=='CANDIDATE_ONLY':r['screen']=verify(sd,r)
                elif a.cmd=='signed-verify':r=verify(sd,load(a.candidate))
                elif a.cmd=='signed-quality':r=quality_report(sd,load(a.candidate))
                elif a.cmd=='signed-optimize':r=optimize(sd,a.attempts)
                else:
                    dest=resolve_path(a.destination)
                    if out.is_relative_to(root) or out.is_relative_to(dest):raise ValueError('Transaction report must be external to project trees')
                    r=stage(root,dest,sd,load(a.candidate),a.kicad_cli,a.execute,inspect,check)
        elif a.cmd=='native-tree':
            n=load(a.native)
            if digest(inspect(Path(n['source_board'])))!=digest(n):raise ValueError('Native report changed')
            r=native_tree(n,load(a.review),load(a.request))
        else:
            d=model(a.model)
            if a.cmd=='optimize':r=optimize(d,a.attempts)
            elif a.cmd=='quality':
                r=quality_report(d,load(a.candidate))
            elif a.cmd=='tree':r=terminal_tree(d,load(a.request))
            else:r=auto_fanout(d,load(a.request))
        emit(out,r);print(r.get('status','DRAFT_REVIEW_REQUIRED'))
        return 3 if r.get('status') in ('BLOCKED','PARTIAL_CANDIDATE','QUARANTINED_DRC_REGRESSION') else 0
    except (ValueError,RuntimeError,OSError,KeyError,TypeError,ArithmeticError) as exc:print('BLOCKED: '+str(exc),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
