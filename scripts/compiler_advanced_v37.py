#!/usr/bin/env python3
"""Build complete 26-case native qualification candidate suite. Synthetic only."""
import argparse, json, sys, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from compiler_fixtures_v37 import generate as generate_base
from constraint_compiler.compiler import compile_profile

FEATURES={
 'diff_pair_gap':('diff_pair_gap','diff_pair_gap_out_of_range',{'min':.35,'max':.6}),
 'diff_pair_uncoupled':('diff_pair_uncoupled','diff_pair_uncoupled_length_too_long',{'max':2}),
 'length':('length','length_out_of_range',{'max':12}),
 'skew':('skew','skew_out_of_range',{'max':1}),
 'via_count':('via_count','too_many_vias',{'max':1}),
 'netclass_scope':('track_width','track_width',{'min':.6}),
 'layer_scope':('track_width','track_width',{'min':.6}),
}
SOURCE='SYNTHETIC NATIVE QUALIFICATION ONLY; NOT PRODUCTION LIMITS'

def make(feature,negative):
    counter=0; body=[]; nets={1:'N',2:'M'}
    def uid():
        nonlocal counter;counter+=1;return f'00000000-0000-4000-8000-{counter:012d}'
    def segment(a,b,n,layer='F.Cu',w=.4):
        body.append(f'(segment (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (width {w}) (layer "{layer}") (net {n}) (uuid "{uid()}"))')
    def pad(a,n,layer='F.Cu'):
        ref=f'TP{counter+1}';u=uid();v=uid();size=.4 if feature.startswith('diff_pair') or feature=='skew' else 1.0
        body.append(f'(footprint "Fixture:Endpoint" (layer "{layer}") (at {a[0]} {a[1]}) (uuid "{u}") (property "Reference" "{ref}" (at 0 1) (layer "{layer[0]}.Fab") (effects (font (size 1 1) (thickness .15)))) (attr smd) (pad "1" smd circle (at 0 0) (size {size} {size}) (layers "{layer}" "{layer[0]}.Mask") (net {n} "{nets[n]}") (uuid "{v}")))')
    def path(points,n,layer='F.Cu',w=.4):
        pad(points[0],n,layer);pad(points[-1],n,layer)
        for a,b in zip(points,points[1:]):segment(a,b,n,layer,w)
    def via(a,n):
        body.append(f'(via (at {a[0]} {a[1]}) (size .9) (drill .4) (layers "F.Cu" "B.Cu") (net {n}) (uuid "{uid()}"))')
    if feature in ('diff_pair_gap','diff_pair_uncoupled','skew'):
        nets={1:'PAIR_P',2:'PAIR_N'}
        path([(4,8),(24,8)],1)
        if feature=='diff_pair_gap':
            y=8.65 if negative else 8.8
            path([(4,y),(24,y)],2)
        elif feature=='diff_pair_uncoupled' and negative:
            path([(4,8.8),(8,8.8),(12,12.8),(16,12.8),(20,8.8),(24,8.8)],2)
        elif feature=='skew' and negative:
            path([(4,8.8),(29,8.8)],2)
        else:path([(4,8.8),(24,8.8)],2)
    elif feature=='length':path([(4,8),(22 if negative else 12,8)],1)
    elif feature=='via_count':
        pad((4,8),1);pad((24,8),1,'F.Cu' if negative else 'B.Cu')
        segment((4,8),(10,8),1);via((10,8),1)
        if negative:
            segment((10,8),(18,8),1,'B.Cu');via((18,8),1);segment((18,8),(24,8),1)
        else:segment((10,8),(24,8),1,'B.Cu')
    elif feature=='netclass_scope':
        # Positive includes an out-of-class narrow witness; negative swaps widths.
        path([(4,8),(24,8)],1,w=.4 if negative else .8)
        path([(4,16),(24,16)],2,w=.8 if negative else .4)
    elif feature=='layer_scope':
        # Both nets in TEST. Only F.Cu is constrained; B.Cu is a witness.
        path([(4,8),(24,8)],1,w=.4 if negative else .8)
        path([(4,16),(24,16)],2,'B.Cu',w=.8 if negative else .4)
    else:raise ValueError(feature)
    nettext=' '.join(f'(net {n} "{name}")' for n,name in nets.items())
    board=f'(kicad_pcb (version 20240108) (generator pcbnew) (general (thickness 1.6)) (paper "A4") (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (48 "B.Fab" user) (49 "F.Fab" user)) (net 0 "") {nettext} (gr_rect (start 0 0) (end 35 25) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{uid()}")) '+ ' '.join(body)+')\n'
    members={name:['TEST'] if n==1 or feature!='netclass_scope' else ['Default'] for n,name in nets.items()}
    defaults={'bus_width':12,'clearance':.2,'diff_pair_gap':.4,'diff_pair_via_gap':.25,'diff_pair_width':.4,'line_style':0,'microvia_diameter':.3,'microvia_drill':.1,'pcb_color':'rgba(0, 0, 0, 0.000)','schematic_color':'rgba(0, 0, 0, 0.000)','track_width':.4,'via_diameter':.9,'via_drill':.4,'wire_width':6}
    project={'meta':{'filename':'fixture.kicad_pro','version':3},'net_settings':{'meta':{'version':4},'classes':[dict(defaults,name='Default',priority=-1),dict(defaults,name='TEST',priority=0)],'net_colors':None,'netclass_assignments':None,'netclass_patterns':[{'netclass':c[0],'pattern':n} for n,c in members.items()]},'board':{'design_settings':{'rule_severities':{v[1]:'error' for v in FEATURES.values()},'drc_exclusions':[]}}}
    field,kind,limits=FEATURES[feature]
    rule={'source':SOURCE,'reviewed':True,'netclass':'TEST','constraint':field,'limits':limits}
    if feature=='skew':rule['within_diff_pairs']=True
    if feature=='layer_scope':rule['layer']='F.Cu'
    profile={'kicad_major':9,'stackup':{'layers':['F.Cu','B.Cu'],'source':SOURCE,'reviewed':True},'manufacturer':{'source':SOURCE,'reviewed':True,'minimums':{'track_width':.3,'clearance':.2,'hole_size':.25,'via_diameter':.6,'annular_width':.15,'edge_clearance':.5}},'rules':[rule],'net_memberships':members}
    if feature=='diff_pair_uncoupled':profile['rules'].append({'source':SOURCE,'reviewed':True,'netclass':'TEST','constraint':'diff_pair_gap','limits':{'min':.2,'max':.6}})
    return board,project,profile

def generate(output):
    out=Path(output);manifest=generate_base(out)
    for feature,(field,kind,limits) in FEATURES.items():
        for polarity in ('positive','negative'):
            name=f'{feature}_{polarity}';folder=out/name;folder.mkdir()
            board,project,profile=make(feature,polarity=='negative')
            rules,_=compile_profile(profile)
            (folder/'fixture.kicad_pcb').write_text(board,encoding='utf-8')
            (folder/'fixture.kicad_pro').write_text(json.dumps(project,indent=2)+'\n',encoding='utf-8')
            (folder/'profile.json').write_text(json.dumps(profile,indent=2)+'\n',encoding='utf-8')
            (folder/'candidate.kicad_dru').write_text(rules,encoding='utf-8')
            manifest['cases'].append({'feature':feature,'polarity':polarity,'board':name+'/fixture.kicad_pcb','project':name+'/fixture.kicad_pro','profile':name+'/profile.json','violation_type':kind,'rule_marker':f'PROJECT_000_{field}'})
    manifest['note']='Complete synthetic 26-case CANDIDATE suite; native execution and human review required. Scope positives contain out-of-scope witnesses. No compiler unlock.'
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output');a=p.parse_args();generate(a.output)
