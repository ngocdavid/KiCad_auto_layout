#!/usr/bin/env python3
"""Reproducible headless review timing and context-size screen. No Codex token claim."""
import argparse,json,sys,time,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from board_model import read,metrics,geometry
from skillctl import context

def run(boards,project,inventory=None,repeats=3):
    if type(repeats)!=int or not 1<=repeats<=20:raise ValueError('repeats 1..20')
    samples=[]
    for p in boards:
        times=[];last=None;failure=None
        for i in range(repeats):
            t=time.perf_counter()
            try:
                b=read(p);g=geometry(b);m=metrics(b);last={'source_sha256':b['sha256'],'metrics':m,'inventory_status':g['status'],'pads':len(g['pads']),'unsupported':g['unsupported']};times.append(time.perf_counter()-t)
            except (ValueError,OSError,KeyError,TypeError,ArithmeticError) as e:failure=str(e);break
        samples.append({'board':str(p),'status':'FAIL' if failure else 'MEASURED_READ_ONLY','median_seconds':statistics.median(times) if times else None,'samples_seconds':times,'result':last,'error':failure})
    contexts=[]
    for stage in range(1,6):
        compact=context(Path(project).resolve(),stage,inventory);full=context(Path(project).resolve(),stage,inventory,include_rules=True)
        contexts.append({'stage':stage,'compact_utf8_bytes':len(compact.encode('utf-8')),'expanded_utf8_bytes':len(full.encode('utf-8')),'compact_words':len(compact.split()),'expanded_words':len(full.split())})
    return {'schema':'v37-benchmark-1','boards':samples,'contexts':contexts,'limitations':['Read-only performance on supplied boards, not native parity.','Words and UTF-8 bytes are not Codex tokens. Expanded and compact modes contain different detail; no design quality comparison.','Actual Agent token use, ledger labor and output quality require controlled external experiment.']}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('boards',nargs='+');p.add_argument('--project',default='.');p.add_argument('--inventory');p.add_argument('--repeats',type=int,default=3);p.add_argument('-o',required=True);a=p.parse_args();r=run(a.boards,a.project,a.inventory,a.repeats)
    out=Path(a.o);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2);f.write('\n')
    print('BENCHMARK_WRITTEN');raise SystemExit(2 if any(b['status']=='FAIL' for b in r['boards']) else 0)
