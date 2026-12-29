#!/usr/bin/env python3
"""Dependency-free multi-start rectangle placement heuristic, NOT a PCB DRC engine."""
import argparse, copy, json, math, random
from pathlib import Path

def load(p): return json.loads(Path(p).read_text(encoding='utf8'))
def orientation_size(f):
    if int(round(f.get('rotation',0)/90))%2: return f['height'], f['width']
    return f['width'],f['height']
def box(f):
    w,h=orientation_size(f); x,y=f['x'],f['y']
    return (x-w/2,y-h/2,x+w/2,y+h/2)
def intersect(a,b,gap):
    return a[0]<b[2]+gap and b[0]<a[2]+gap and a[1]<b[3]+gap and b[1]<a[3]+gap
def inside(f,board,margin):
    a=box(f); return a[0]>=board[0]+margin and a[1]>=board[1]+margin and a[2]<=board[2]-margin and a[3]<=board[3]-margin
def legal(fs,board,cfg):
    if any(not inside(f,board,cfg.get('board_margin_mm',0.8)) for f in fs): return False
    for i,a in enumerate(fs):
        for b in fs[i+1:]:
            if intersect(box(a),box(b),cfg.get('component_gap_mm',0.5)):return False
    return True
def hpwl(fs,nets):
    by={f['ref']:f for f in fs};total=0
    for net in nets:
        refs=[by[r] for r in set(net['refs']) if r in by]
        if len(refs)>1:
            total+=max(f['x'] for f in refs)-min(f['x'] for f in refs)+max(f['y'] for f in refs)-min(f['y'] for f in refs)
    return total
def evaluate(fs,data,cfg):
    board=data['board']; nets=data.get('nets',[])
    wl=hpwl(fs,nets); by={f['ref']:f for f in fs}; groups={}
    for f in fs:
        group=cfg.get('groups',{}).get(f['ref'],f.get('group',''))
        if group:groups.setdefault(group,[]).append(f)
    spread=sum((max(f['x'] for f in gg)-min(f['x'] for f in gg)+max(f['y'] for f in gg)-min(f['y'] for f in gg)) for gg in groups.values() if len(gg)>1)
    align=0
    for gg in groups.values():
        for i,a in enumerate(gg):
            for b in gg[i+1:]:align+=min(abs(a['x']-b['x']),abs(a['y']-b['y']))
    # Congestion proxy: crossings of net bounding boxes (NOT routed congestion).
    rects=[]
    for net in nets:
        gg=[by[r] for r in set(net['refs']) if r in by]
        if len(gg)>1:rects.append((min(f['x'] for f in gg),min(f['y'] for f in gg),max(f['x'] for f in gg),max(f['y'] for f in gg)))
    crowd=0
    for i,a in enumerate(rects):
        for b in rects[i+1:]:
            if max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3]):crowd+=1
    margin=cfg.get('board_margin_mm',0.8)
    edge=sum(1/(max(0.1,min(box(f)[0]-board[0],box(f)[1]-board[1],board[2]-box(f)[2],board[3]-box(f)[3]))) for f in fs)
    prox=0
    for item in cfg.get('proximity_pairs',[]):
        if len(item)==3 and item[0] in by and item[1] in by:
            a,b=by[item[0]],by[item[1]]; prox+=max(0,math.hypot(a['x']-b['x'],a['y']-b['y'])-float(item[2]))*10
    w=cfg.get('weights',{}); terms={'wirelength':round(wl,3),'group_spread':round(spread,3),'alignment':round(align,3),'congestion_proxy':crowd,'edge':round(edge,3),'proximity_penalty':round(prox,3)}
    # normalized average scales for reproducibility, not calibrated electrical cost
    score=wl*w.get('wirelength',1)+spread*w.get('group_spread',0.25)+align*w.get('alignment',0.12)+crowd*w.get('congestion',0.35)+edge*w.get('edge',0.5)+prox
    return score,terms

def optimize(data,cfg,starts,iterations):
    if data.get('geometry_status')=='REVIEW_ONLY' or any(f.get('geometry_status')=='UNVERIFIED_FALLBACK' for f in data['footprints']):raise ValueError('Unverified courtyard export is review-only')
    base=copy.deepcopy(data['footprints']); board=data['board'];seed=int(cfg.get('seed',42)); locked=set(cfg.get('locked_refs',[]))|{f['ref'] for f in base if f.get('locked')}
    if len({f['ref'] for f in base})!=len(base):raise ValueError('Duplicate footprint refs')
    if not legal(base,board,cfg):raise ValueError('Initial placement fails conservative bbox/board legality; manually repair or tune gap/margin; no changes made')
    best=(evaluate(base,data,cfg)[0],copy.deepcopy(base),seed);results=[]
    for restart in range(starts):
        rng=random.Random(seed+restart); cur=copy.deepcopy(base); initial=evaluate(cur,data,cfg)[0];current=initial
        movable=[i for i,f in enumerate(cur) if f['ref'] not in locked]
        if not movable:break
        for step in range(iterations):
            i=rng.choice(movable); before=copy.deepcopy(cur[i]); f=cur[i]
            if rng.random()<0.13 and cfg.get('allow_rotation',True):f['rotation']=(f.get('rotation',0)+rng.choice([90,180,270]))%360
            else:
                maxmove=float(cfg.get('max_move_mm',15)); delta=min(maxmove,0.5+maxmove*(1-step/max(1,iterations)))
                f['x']+=rng.uniform(-delta,delta);f['y']+=rng.uniform(-delta,delta)
            if not legal(cur,board,cfg):cur[i]=before;continue
            candidate=evaluate(cur,data,cfg)[0];temperature=max(0.015,8.0*(1-step/max(1,iterations))**2)
            if candidate<=current or rng.random()<math.exp(max(-700,(current-candidate)/temperature)):current=candidate
            else:cur[i]=before
            if best is None or current<best[0]:best=(current,copy.deepcopy(cur),seed+restart)
        results.append({'restart':restart,'initial':round(initial,3),'final':round(current,3)})
    if best is None: best=(evaluate(base,data,cfg)[0],base,seed)
    score,fs,usedseed=best
    return {'schema':'kicad-auto-layout-v2-placement-1','source_board':data.get('source_board'), 'board':board,'footprints':fs,'objective':round(score,3),'terms':evaluate(fs,data,cfg)[1], 'seed':usedseed,'locked_refs':sorted(locked),'runs':results,'warnings':['Bounding-box geometry and HPWL estimates are NOT KiCad DRC, courtyard or SI/PI validation.','Apply only to board without existing routes and run KiCad DRC.']}

def main():
    ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='command',required=True)
    for name in ('optimize','score'):
        p=sub.add_parser(name);p.add_argument('board_json');p.add_argument('-c','--constraints',default=str(Path(__file__).resolve().parent.parent/'config/constraints.json'))
        if name=='optimize':p.add_argument('-o','--output',required=True);p.add_argument('--starts',type=int,default=20);p.add_argument('--iterations',type=int,default=2000)
    a=ap.parse_args();data=load(a.board_json);cfg=load(a.constraints)
    if a.command=='score':
        print(json.dumps({'legal':legal(data['footprints'],data['board'],cfg),'score':evaluate(data['footprints'],data,cfg)[0],'terms':evaluate(data['footprints'],data,cfg)[1]},indent=2))
    else:
        if a.starts<1 or a.iterations<1:ap.error('starts and iterations must be positive')
        result=optimize(data,cfg,a.starts,a.iterations);Path(a.output).write_text(json.dumps(result,indent=2), encoding='utf-8');print('Saved',a.output,'objective',result['objective'])
if __name__=='__main__':main()
