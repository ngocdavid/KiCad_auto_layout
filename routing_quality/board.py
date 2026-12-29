"""Read-only KiCad S-expression routing inventory (mm converted to exact integer nm).
Not a KiCad connectivity engine. Preserves raw object fingerprints for ECO comparison.
"""
import hashlib, json, re, math
from decimal import Decimal, InvalidOperation
from pathlib import Path
from collections import defaultdict
class Quoted(str):
    pass

TOKEN = re.compile(r'\s+|\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+')
COPPER = re.compile(r'^(?:F|B|In[1-9][0-9]*)\.Cu$')

def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def digest(obj): return sha_bytes(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
def nm(x):
    if isinstance(x,bool): raise ValueError('Invalid dimension')
    try: n=Decimal(str(x))*1000000
    except InvalidOperation as e: raise ValueError('Invalid dimension') from e
    if not n.is_finite() or n!=n.to_integral_value() or abs(n)>10**12: raise ValueError('Dimension not valid KiCad nanometres: '+str(x))
    return int(n)
def pos(x):
    n=nm(x)
    if n<=0: raise ValueError('Expected positive dimension')
    return n

def parse(text):
    stack=[]; roots=[]; cursor=0
    for m in TOKEN.finditer(text):
        if m.start()!=cursor: raise ValueError('Malformed S-expression at '+str(cursor))
        cursor=m.end(); t=m.group()
        if t.isspace(): continue
        if t=='(':
            node=[]; (stack[-1] if stack else roots).append(node); stack.append(node)
            if len(stack)>200: raise ValueError('Unexpected nesting')
        elif t==')':
            if not stack: raise ValueError('Unmatched closing bracket')
            stack.pop()
        else:
            if not stack: raise ValueError('Atom outside S-expression')
            if t.startswith('"'):
                # KiCad quotes and backslashes; refuse unrecognized escapes rather than silently alter names.
                try: t=Quoted(json.loads(t))
                except ValueError as e: raise ValueError('Unsupported string escape') from e
            stack[-1].append(t)
    if cursor!=len(text) or stack or len(roots)!=1 or not roots[0] or roots[0][0]!='kicad_pcb': raise ValueError('Expected complete kicad_pcb expression')
    return roots[0]

def children(node,key): return [v for v in node[1:] if isinstance(v,list) and v and v[0]==key]
def child(node,key,required=True):
    xs=children(node,key)
    if len(xs)>1 or (required and not xs): raise ValueError('Missing/duplicate '+key)
    return xs[0] if xs else None
def scalar(node,key,required=True):
    c=child(node,key,required)
    if c is None: return None
    if len(c)!=2 or not isinstance(c[1],str): raise ValueError('Invalid '+key)
    return c[1]
def point(node,key):
    c=child(node,key)
    if len(c)<3: raise ValueError('Invalid point '+key)
    return (nm(c[1]),nm(c[2]))
def locked(node):
    return 'locked' in [x for x in node[1:] if isinstance(x,str)] or any(len(x)==1 or x[1]!='no' for x in children(node,'locked'))
def netname(node,nets):
    raw=scalar(node,'net',False)
    if raw is None or raw=='': return ''
    if isinstance(raw,Quoted): return str(raw)
    if raw=='0': return ''
    if raw in nets: return nets[raw]
    if raw.isdecimal(): raise ValueError('Unknown numeric net '+raw)
    return raw

def load_board(path, *, _snapshot=None):
    path=Path(path)
    if _snapshot is None:
        raw=path.read_bytes(); root=parse(raw.decode('utf-8-sig'))
    else:
        raw,root=_snapshot
    nets={}
    for n in children(root,'net'):
        if len(n)!=3 or n[1] in nets: raise ValueError('Invalid/duplicate net table entry')
        nets[n[1]]=n[2]
    layer_table=child(root,'layers'); layers=[]
    for l in layer_table[1:]:
        if isinstance(l,list) and len(l)>=3 and isinstance(l[1],str) and COPPER.fullmatch(l[1]): layers.append(l[1])
    if len(layers)<2 or len(set(layers))!=len(layers): raise ValueError('Missing or invalid copper layer table')
    # canonical physical copper order, independent of KiCad numeric IDs
    layers=sorted(layers,key=lambda l:0 if l=='F.Cu' else 10000 if l=='B.Cu' else int(l[2:-3]))
    objects={}; fixed=[]; pads=defaultdict(list); pad_uncertain=set(); zone_count=0; zone_fills=[]
    for node in root[1:]:
        if not isinstance(node,list) or not node: continue
        kind=node[0]
        if kind not in ('segment','arc','via'):
            if kind=='zone':
                zone_count+=1
                zone_fills.append(digest([digest([v for v in node if not(isinstance(v,list) and v and v[0] in ('filled_polygon','fill_segments'))]),[v for v in node if isinstance(v,list) and v and v[0] in ('filled_polygon','fill_segments')]]))
                # Filled polygons may change during refill. Zone definition must stay fixed.
                fixed.append([v for v in node if not(isinstance(v,list) and v and v[0] in ('filled_polygon','fill_segments'))])
            elif kind not in ('net',): fixed.append(node)
            if kind=='footprint':
                # Conservative circular pad bounds around transformed centers; not exact copper.
                anchor=point(node,'at'); at=child(node,'at'); angle=math.radians(float(at[3]) if len(at)>3 else 0.0)
                back=scalar(node,'layer')=='B.Cu'
                for pad in children(node,'pad'):
                    pn=child(pad,'net',False)
                    if not pn: continue
                    name=str(pn[1]) if isinstance(pn[1],Quoted) else nets.get(pn[1],pn[2] if len(pn)>2 else pn[1]);
                    if not name or name=='0': continue
                    pa=point(pad,'at'); size=point(pad,'size')
                    if min(size)<=0: raise ValueError('Invalid pad size')
                    # For backside ambiguity, consider both x/y mirror possibilities. Custom pads need manual review.
                    pad_layers=child(pad,'layers')[1:]
                    pl=set(layers) if '*.Cu' in pad_layers else ({'F.Cu','B.Cu'} if 'F&B.Cu' in pad_layers else set(layers)&set(pad_layers))
                    if not pl: continue
                    if len(pad)>3 and pad[3]=='custom': pad_uncertain.update((name,l) for l in pl)
                    radius=math.hypot(*size)/2+2
                    for x,y in ({pa,(-pa[0],pa[1]),(pa[0],-pa[1])} if back else {pa}):
                        center=(anchor[0]+x*math.cos(angle)+y*math.sin(angle),anchor[1]-x*math.sin(angle)+y*math.cos(angle))
                        pads[name].append((center,radius,pl))
            continue
        uid=scalar(node,'uuid',False) or scalar(node,'tstamp',False)
        if not uid or uid in objects: raise ValueError('Missing or duplicate routing UUID/tstamp')
        obj={'id':uid,'kind':kind,'net':netname(node,nets),'locked':locked(node),'fingerprint':digest([node,netname(node,nets)])}
        if kind=='via':
            ls=child(node,'layers')[1:]
            if len(ls)!=2 or any(l not in layers for l in ls) or ls[0]==ls[1]: raise ValueError('Unsupported via layer span')
            obj.update(at=point(node,'at'),diameter=pos(scalar(node,'size')),drill=pos(scalar(node,'drill')),span=ls,
                       via_type='micro' if 'micro' in node[1:] else 'blind' if 'blind' in node[1:] else 'through',
                       complex=bool(children(node,'padstack') or children(node,'drill_start') or children(node,'drill_end')))
            if obj['drill']>=obj['diameter']: raise ValueError('Invalid via drill/diameter')
        else:
            layer=scalar(node,'layer')
            if layer not in layers: raise ValueError('Routing item on unsupported layer')
            obj.update(start=point(node,'start'),end=point(node,'end'),layer=layer,width=pos(scalar(node,'width')))
            if kind=='arc': obj['mid']=point(node,'mid')
        objects[uid]=obj
    return {'source':str(path.resolve()),'sha256':sha_bytes(raw),'layers':layers,'objects':objects,
            'fixed_sha256':digest([sorted(nets.items()),sorted(digest(n) for n in fixed)]),
            'pads':dict(pads),'pad_uncertain':pad_uncertain,'zones':zone_count,'zone_fill_sha256':digest(sorted(zone_fills))}
