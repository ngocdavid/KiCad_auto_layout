import argparse,json,math,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parent
def load(p): return json.loads(pathlib.Path(p).read_text(encoding='utf-8'))
def registry(): return load(ROOT/'interfaces/registry.json')
def lint():
    ids=set(); n=0; reg=registry()
    for f,r in reg.items():
        d=load(ROOT/'interfaces'/r['file']); assert d['family']==f and d['variants']==r['variants']
        assert len(set(d['variants']))==len(d['variants'])
        for x in d['rules']:
            assert x['id'] not in ids and x['requirement'] and x['verification']=='manual'; ids.add(x['id']); n+=1
    return {'families':len(reg),'variant_entries':sum(len(r['variants']) for r in reg.values()),'manual_rules':n}
def numeric(x): return isinstance(x,(float,int)) and not isinstance(x,bool) and math.isfinite(x)
def review(p):
    reg=registry(); findings=[]; owners={}; bounds={}; checklist=[]; seen=set()
    def issue(status,where,message): findings.append(dict(status=status,where=where,message=message))
    sources=p.get('sources',{}); devices=p.get('devices',{})
    def source_ok(s):
        d=sources.get(s,{}) if isinstance(s,str) else {}; return all(d.get(k) for k in ('document','revision','section','location'))
    for a in p.get('interfaces',[]):
        ident=a['id']; f=a['family']; v=a['variant']; dev=a.get('device')
        if ident in seen: issue('BLOCKER',ident,'Duplicate interface ID')
        seen.add(ident)
        if f not in reg or v not in reg[f]['variants']: issue('UNKNOWN',ident,'Unknown family or variant'); continue
        d=devices.get(dev,{})
        if not all(d.get(k) for k in ('part','package','revision')) or not source_ok(d.get('source')): issue('UNKNOWN',ident,'Exact device and traceable pin source required')
        if not a.get('topology') or not source_ok(a.get('source')): issue('UNKNOWN',ident,'Topology or interface source missing')
        for pin,func in a.get('pins',{}).items():
            key=(dev,pin)
            if key in owners: issue('BLOCKER',ident,f'Pin {pin} already owned by {owners[key]}')
            owners[key]=ident
            allowed=d.get('pins',{}).get(pin)
            if allowed is None: issue('UNKNOWN',ident,f'Pin {pin} not documented')
            elif func not in allowed: issue('BLOCKER',ident,f'Function {func} unavailable on {pin}')
        if not a.get('pins'): issue('UNKNOWN',ident,'No pin assignments')
        for r in load(ROOT/'interfaces'/reg[f]['file'])['rules']:
            checklist.append({'interface':ident,'rule':r['id'],'requirement':r['requirement'],'status':'REQUIRES_EXPERT_REVIEW'})
        for c in a.get('constraints',[]):
            if not source_ok(c.get('source')): issue('UNKNOWN',ident,'Constraint lacks traceable source'); continue
            key=(c['net'],c['metric'],c['unit']); lo=c.get('min'); hi=c.get('max')
            if (lo is None and hi is None) or any(x is not None and not numeric(x) for x in (lo,hi)): issue('BLOCKER',ident,'Invalid numeric bound'); continue
            b=bounds.setdefault(key,{'min':None,'max':None,'sources':[]})
            if lo is not None: b['min']=lo if b['min'] is None else max(lo,b['min'])
            if hi is not None: b['max']=hi if b['max'] is None else min(hi,b['max'])
            b['sources'].append(c['source'])
    if not seen: issue('UNKNOWN','project','No interfaces supplied')
    constraints=[]
    for (net,metric,unit),b in sorted(bounds.items()):
        if b['min'] is not None and b['max'] is not None and b['min']>b['max']: issue('BLOCKER',net,f'Infeasible {metric} bounds')
        constraints.append(dict(net=net,metric=metric,unit=unit,**b))
    units={}
    for c in constraints:
        k=(c['net'],c['metric']); units.setdefault(k,set()).add(c['unit'])
    for k,u in units.items():
        if len(u)>1: issue('BLOCKER',k[0],f'Mixed units for {k[1]}: {sorted(u)}')
    return {'status':'BLOCKER' if any(x['status']=='BLOCKER' for x in findings) else 'REQUIRES_EXPERT_REVIEW','findings':findings,'constraints':constraints,'checklist':checklist,'limitations':'No physical connectivity, SI/PI, native DRC or source authenticity verification.'}
def main():
    a=argparse.ArgumentParser(); sub=a.add_subparsers(dest='cmd',required=True); sub.add_parser('lint'); r=sub.add_parser('review'); r.add_argument('project'); r.add_argument('-o'); x=a.parse_args()
    try: result=lint() if x.cmd=='lint' else review(load(x.project))
    except (ValueError,TypeError,KeyError,AssertionError,OSError) as e: print(f'Invalid input: {e}',file=sys.stderr); return 2
    s=json.dumps(result,indent=2,allow_nan=False)
    if getattr(x,'o',None): pathlib.Path(x.o).write_text(s+'\n', encoding='utf-8')
    else: print(s)
    return 2 if result.get('status')=='BLOCKER' else 0
if __name__=='__main__': sys.exit(main())
