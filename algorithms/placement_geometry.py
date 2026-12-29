"""Conservative 2D courtyard-box checks and pad-aware routing proxies.

Courtyard boxes are conservative 2D approximations. Irregular geometry, arcs,
keepout polygons, plated holes, mechanical height and interlayer constraints
MUST be checked in native KiCad DRC and mechanical review.
"""
import math

def rotate(x,y,delta_deg):
 rad=math.radians(delta_deg);c,s=math.cos(rad),math.sin(rad)
 return x*c-y*s,x*s+y*c

def rect(f):
 """Get AABB of courtyard rectangle stored in LOCAL coordinates (relative to footprint anchor).

 local_courtyard is [left,top,right,bottom] defined at exported baseline orientation.
 Coordinates transform by (target rotation - exported baseline rotation).
 """
 bb=f.get('local_courtyard')
 if not bb:raise ValueError('Missing courtyard for '+f['ref'])
 if not (len(bb)==4 and bb[0]<bb[2] and bb[1]<bb[3]):raise ValueError('Invalid courtyard '+f['ref'])
 delta=float(f.get('rotation',0))-float(f.get('reference_rotation',f.get('rotation',0)))
 pts=[rotate(x,y,delta) for x,y in [(bb[0],bb[1]),(bb[0],bb[3]),(bb[2],bb[1]),(bb[2],bb[3])]]
 return [f['x']+min(p[0] for p in pts), f['y']+min(p[1] for p in pts),f['x']+max(p[0] for p in pts),f['y']+max(p[1] for p in pts)]

def overlap(a,b,gap=0):
 return a[0]<b[2]+gap and b[0]<a[2]+gap and a[1]<b[3]+gap and b[1]<a[3]+gap

def point_in_poly(x,y,pts):
 inside=False;j=len(pts)-1
 for i in range(len(pts)):
  xi,yi=pts[i];xj,yj=pts[j]
  if ((yi>y)!=(yj>y)) and x < (xj-xi)*(y-yi)/(yj-yi)+xi:inside=not inside
  j=i
 return inside

def legal(footprints, board, cfg):
 """2D conservative legalizer: side-aware courtyard, margin, keepout boxes.

 Polygon board edge is accepted as a prefilter only; holes/concavity and edge segment
 crossing require KiCad mechanical inspection.
 """
 margin=float(cfg.get('board_margin_mm',0.8));gap=float(cfg.get('component_gap_mm',0.4))
 by={f['ref']:f for f in footprints};problems=[]
 if len(by)!=len(footprints):problems.append('duplicate refs')
 for f in footprints:
  if f.get('geometry_status')=='UNVERIFIED_FALLBACK':problems.append('unverified_courtyard:'+f['ref'])
  try:r=rect(f)
  except ValueError as e:problems.append(str(e));continue
  if r[0]<board[0]+margin or r[1]<board[1]+margin or r[2]>board[2]-margin or r[3]>board[3]-margin:problems.append('board_edge:'+f['ref'])
  for keepout in cfg.get('placement_keepout_rects',[]):
   if overlap(r,keepout,0):problems.append('keepout:'+f['ref'])
  if 'board_outline_polygon' in cfg:
   for x,y in [(r[0],r[1]),(r[0],r[3]),(r[2],r[1]),(r[2],r[3])]:
    if not point_in_poly(x,y,cfg['board_outline_polygon']):problems.append('outside_polygon:'+f['ref']);break
 for i,a in enumerate(footprints):
  if not a.get('local_courtyard'):continue
  for b in footprints[i+1:]:
   if not b.get('local_courtyard') or (a.get('side','F')!=b.get('side','F') and not (a.get('occupies_both_sides') or b.get('occupies_both_sides'))):continue
   if overlap(rect(a),rect(b),gap):problems.append('courtyard_overlap:'+a['ref']+':'+b['ref'])
 return sorted(set(problems))

def pad_positions(f):
 delta=float(f.get('rotation',0))-float(f.get('reference_rotation',f.get('rotation',0)))
 return {p['number']:(f['x']+rotate(p['dx'],p['dy'],delta)[0],f['y']+rotate(p['dx'],p['dy'],delta)[1]) for p in f.get('pads',[])}

def pad_hpwl(fs,nets):
 by={f['ref']:f for f in fs};pos={r:pad_positions(f) for r,f in by.items()};total=0
 for net in nets:
  pts=[pos[ref][num] for ref,num in net.get('pins',[]) if ref in pos and num in pos[ref]]
  if len(pts)>=2:total+=max(x for x,y in pts)-min(x for x,y in pts)+max(y for x,y in pts)-min(y for x,y in pts)
 return round(total,5)
