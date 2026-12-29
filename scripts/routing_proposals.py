#!/usr/bin/env python3
"""Offline waypoint-shortcut proposal generator. NEVER mutates KiCad copper.
Requires external verified clearance/DRC-aware router for actually applying a route.
"""
import argparse,json,math
from pathlib import Path

def length(points):return sum(math.dist(a,b) for a,b in zip(points,points[1:]))
def candidate(points):
 if len(points)<3:return None
 old=length(points); proposals=[]
 for i in range(len(points)-2):
  for j in range(i+2,len(points)):
   a,b=points[i],points[j]
   # only straight, horizontal, vertical or exactly 45 degree geometry
   dx=abs(a[0]-b[0]);dy=abs(a[1]-b[1]);
   if not (dx==0 or dy==0 or math.isclose(dx,dy,abs_tol=1e-8)):continue
   oldpart=length(points[i:j+1]);newpart=math.dist(a,b)
   if oldpart-newpart>1e-7:proposals.append({'replace_indices':[i,j],'reduction_mm':round(oldpart-newpart,4),'new_segment':[a,b]})
 return {'original_length_mm':round(old,4),'candidate_shortcuts':sorted(proposals,key=lambda x:-x['reduction_mm'])}

def main():
 p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('-o','--output',required=True);a=p.parse_args()
 data=json.loads(Path(a.input).read_text(encoding='utf-8'));res={}
 for route in data['routes']:
  if route.get('critical') or route.get('locked'):
   res[route['id']]={'skipped':'critical or locked'};continue
  res[route['id']]=candidate(route['points'])
 output={'schema':'kicad-v2.6-routing-proposals','applied':False,'routes':res,'warning':'Proposals ignore actual copper obstacles, pads, zones, widths, clearances, topology, impedance and DRC. Never auto-apply.'}
 Path(a.output).write_text(json.dumps(output,indent=2)+'\n', encoding='utf-8');print('Generated proposals',a.output)
if __name__=='__main__':main()
