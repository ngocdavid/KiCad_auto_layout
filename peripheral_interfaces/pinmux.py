"""Bounded assignment of explicitly documented pin alternatives, not vendor inference.
Each request is one exclusive signal. Shared/remap/clock/DMA constraints require human review.
"""
import json,argparse

def solve(doc,max_nodes=100000):
    if not isinstance(max_nodes,int) or isinstance(max_nodes,bool) or max_nodes<1:raise ValueError('Positive integer search budget required')
    if not all(isinstance(doc.get(k),str) and doc[k].strip() for k in ('part','package','revision','source')):raise ValueError('Exact device and source required')
    pins=doc['pins']; req=doc['requests']; reserved=doc.get('reserved',[])
    if not isinstance(pins,dict) or not pins or any(not isinstance(k,str) or not k or not isinstance(v,list) or not v or any(not isinstance(f,str) or not f for f in v) for k,v in pins.items()):raise ValueError('Invalid documented pin table')
    if not isinstance(reserved,list) or any(p not in pins for p in reserved):raise ValueError('Unknown reserved pin')
    if not isinstance(req,list) or not req:raise ValueError('No signal requests')
    options={}
    for r in req:
        i=r['id']; f=r['function']; allowed=r.get('allowed_pins',list(pins))
        if not isinstance(i,str) or not i or i in options or not isinstance(f,str) or not f:raise ValueError('Duplicate/invalid signal')
        if not isinstance(allowed,list) or any(p not in pins for p in allowed):raise ValueError('Unknown requested pin')
        options[i]=sorted({p for p in allowed if p not in reserved and f in pins[p]})
    order=sorted(options,key=lambda i:(len(options[i]),i)); nodes=0; result={}; used=set(); exhausted=False
    def visit(k):
        nonlocal nodes,exhausted
        if k==len(order):return True
        for p in options[order[k]]:
            if p in used:continue
            if nodes>=max_nodes:exhausted=True;return False
            nodes+=1; used.add(p);result[order[k]]=p
            if visit(k+1):return True
            used.remove(p);del result[order[k]]
            if exhausted:return False
        return False
    found=visit(0)
    return {'status':'CANDIDATE_REVIEW_REQUIRED' if found else 'SEARCH_LIMIT' if exhausted else 'NO_ASSIGNMENT_IN_DECLARED_MODEL','assignment':result if found else {},'nodes':nodes,'options':options,'limitations':'Exclusive documented alternatives only; verify bank voltage, AF/remap, shared PHY, clock, DMA and simultaneous mode constraints.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input');p.add_argument('--max-nodes',type=int,default=100000);a=p.parse_args()
    try:r=solve(json.load(open(a.input, encoding='utf-8')),a.max_nodes)
    except (ValueError,KeyError,TypeError,OSError) as e:p.error(str(e))
    print(json.dumps(r,indent=2));return 0 if r['status']=='CANDIDATE_REVIEW_REQUIRED' else 2
if __name__=='__main__':raise SystemExit(main())
