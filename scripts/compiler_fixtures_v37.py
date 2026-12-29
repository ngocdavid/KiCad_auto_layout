#!/usr/bin/env python3
"""Generate isolated synthetic controls for manufacturing floor constraints.
Native results must be reviewed; these are not production limits or full qualification.
"""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from constraint_compiler.compiler import BASE,compile_profile

# Each pair changes only one target geometry. Other DRC violations are not a passing design.
def board(feature,negative):
    uid=lambda n:f'00000000-0000-0000-0000-{n:012d}'
    track=lambda x,y,x2,y2,w,net,n:f'(segment (start {x} {y}) (end {x2} {y2}) (width {w}) (layer "F.Cu") (net {net}) (uuid "{uid(n)}"))'
    via=lambda d,h:f'(via (at 10 10) (size {d}) (drill {h}) (layers "F.Cu" "B.Cu") (net 1) (uuid "{uid(3)}"))'
    if feature=='track_width':body=track(3,3,12,3,.1 if negative else .4,1,1)
    elif feature=='clearance':body=track(3,3,12,3,.4,1,1)+track(3,3.5 if negative else 5,12,3.5 if negative else 5,.4,2,2)
    elif feature=='hole_size':body=via(.9,.15 if negative else .4)
    elif feature=='via_diameter':body=via(.5 if negative else .9,.3)
    elif feature=='annular_width':body=via(.65 if negative else 1.0,.5)
    elif feature=='edge_clearance':body=track(3,.3 if negative else 3,12,.3 if negative else 3,.4,1,1)
    else:raise ValueError('Unsupported fixture')
    return f'(kicad_pcb (version 20240108) (generator pcbnew) (general (thickness 1.6)) (paper "A4") (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (44 "Edge.Cuts" user)) (net 0 "") (net 1 "N") (net 2 "M") (gr_rect (start 0 0) (end 20 20) (stroke (width 0.05) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{uid(100)}")) {body})\n'

def generate(output):
    out=Path(output);out.mkdir(parents=True,exist_ok=False);cases=[]
    profile={'kicad_major':9,'stackup':{'layers':['F.Cu','B.Cu'],'source':'SYNTHETIC FIXTURE ONLY','reviewed':True},'manufacturer':{'source':'SYNTHETIC FIXTURE ONLY','reviewed':True,'minimums':{'track_width':.3,'clearance':.2,'hole_size':.25,'via_diameter':.6,'annular_width':.15,'edge_clearance':.5}},'rules':[]}
    text,_=compile_profile(profile)
    types={'track_width':'track_width','clearance':'clearance','hole_size':'drill_out_of_range','via_diameter':'via_diameter','annular_width':'annular_width','edge_clearance':'copper_edge_clearance'}
    for feature in sorted(BASE):
        for polarity in ('positive','negative'):
            name=feature+'_'+polarity;folder=out/name;folder.mkdir();(folder/'fixture.kicad_pcb').write_text(board(feature,polarity=='negative'),encoding='utf-8');(folder/'fixture.kicad_pro').write_text('{}\n',encoding='utf-8');(folder/'profile.json').write_text(json.dumps(profile,indent=2),encoding='utf-8');(folder/'candidate.kicad_dru').write_text(text,encoding='utf-8')
            cases.append({'feature':feature,'polarity':polarity,'board':name+'/fixture.kicad_pcb','project':name+'/fixture.kicad_pro','profile':name+'/profile.json','violation_type':types[feature],'rule_marker':'FAB_'+feature})
    manifest={'schema':'v37-native-qualification-1','cases':cases,'note':'Partial synthetic base-floor controls; verify native violation types and geometry on installed KiCad before interpreting results. Add reviewed scoped and timing fixtures for full qualification.'}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output');a=p.parse_args();generate(a.output)
