"""Synthetic geometry, topology, provenance and Ed25519 regressions; no native KiCad claims."""
import copy,json,math,os,shutil,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from engineering.core import pdn,netlist,topology,path_delay,transfer_screen,has_unresolved
from engineering.model import model,bga_screen,plane_screen
from engineering.checks import decoupling_screen,stackup_screen,via_span_screen,via_cluster_screen,edge_screen,stitching_screen
from engineering.gate import template,validate,sha,SCHEMA,catalog_ids
from scripts.engineering_audit import run
from scripts.project_bootstrap import build
from scripts.engineering_pipeline import run as pipeline
import workflow
from scripts import native_netlist_export
DEMO=ROOT/'examples/routing_quality_demo'

def seg(uid,a,b,net=1,layer='F.Cu',width='.2'):
    return f'(segment (start {a}) (end {b}) (width {width}) (layer "{layer}") (net {net}) (uuid "{uid}"))'
def via(uid,at,net=1,span=('F.Cu','B.Cu'),extra=''):
    return f'(via {extra} (at {at}) (size .6) (drill .3) (layers "{span[0]}" "{span[1]}") (net {net}) (uuid "{uid}"))'
def fp(ref,at,pads,kind='BGA',layer='F.Cu'):
    return f'(footprint "Synthetic:{kind}" (layer "{layer}") (at {at}) (property "Reference" "{ref}") '+''.join(f'(pad "{pin}" smd rect (at {xy}) (size .4 .4) (layers "{layer}" "F.Mask") (net {net} "{ {1:"/A",2:"/GND",3:"/B"}[net]}"))' for pin,xy,net in pads)+')'
def zone(layer='In1.Cu',pts='(xy 0 0)(xy 20 0)(xy 20 20)(xy 0 20)'):
    return f'(zone (net 2) (net_name "/GND") (layer "{layer}") (filled_polygon (layer "{layer}") (pts {pts})))'
def pcb(*objects,extra=''):
    return '(kicad_pcb (version 20240108) (generator pcbnew) (layers (0 "F.Cu" signal) (1 "In1.Cu" power) (2 "In2.Cu" power) (31 "B.Cu" signal) (44 "Edge.Cuts" user)) (net 0 "") (net 1 "/A") (net 2 "/GND") (net 3 "/B") (gr_rect (start 0 0) (end 20 20) (layer "Edge.Cuts"))'+''.join(objects)+extra+')'
def endpoint(x,y,l='F.Cu'):return {'x_mm':x,'y_mm':y,'layer':l}
def pathspec(a,b,**kwargs):return {'net':'/A','start':a,'end':b,'ps_per_mm':{'F.Cu':5,'B.Cu':7},'package_delay_ps':0,**kwargs}
def put(path,obj):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,indent=2), encoding='utf-8');return path

def reviewed_profile(**extra):return {'schema':'engineering-profile-3.4','reviewed':True,'source':'SYNTHETIC FIXTURE ONLY','reviewer':'fixture',**extra}

class EngineeringV34(unittest.TestCase):
    def setUp(self):self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=Path(self.t.name)
    def board(self,text):p=self.root/'board.kicad_pcb';p.write_text(text, encoding='utf-8');return model(p)
    def xml(self):
        p=self.root/'net.xml';p.write_text('<export><nets><net name="CC1"><node ref="J1" pin="A5"/><node ref="R1" pin="1"/></net><net name="GND"><node ref="R1" pin="2"/><node ref="J1" pin="G"/></net><net name="OTHER"><node ref="R2" pin="1"/></net></nets></export>', encoding='utf-8');return p
    def test_catalog_count(self):self.assertEqual(len(json.loads((ROOT/'expert_rules/engineering_audit_catalog.json').read_text(encoding='utf-8'))['rules']),49)
    def test_pdn_target(self):self.assertAlmostEqual(pdn({'allowable_droop_v':.036,'step_a':2,'hold_s':1e-7})['target_ohm'],.018)
    def test_pdn_model_peak_review(self):self.assertEqual(pdn({'allowable_droop_v':.01,'step_a':1,'branches':[{'r_ohm':.02,'l_h':0}],'frequencies_hz':[1e6]})['status'],'REVIEW')
    def test_pdn_model_samples_not_pass(self):self.assertEqual(pdn({'allowable_droop_v':.1,'step_a':1,'branches':[{'r_ohm':.02,'l_h':0}],'frequencies_hz':[1e6]})['status'],'MODEL_SAMPLES_BELOW_TARGET')
    def test_pdn_verified_hard_limit_fails(self):self.assertEqual(pdn({'allowable_droop_v':.01,'step_a':1,'limit_kind':'hard','branches':[{'r_ohm':.02,'l_h':0}],'frequencies_hz':[1e6]})['status'],'FAIL')
    def test_pdn_invalid(self):
        for x in (0,-1,float('nan'),True):
            with self.subTest(x=x),self.assertRaises(ValueError):pdn({'allowable_droop_v':.03,'step_a':x})
    def test_topology_good(self):self.assertEqual(topology(netlist(self.xml()),[{'id':'cc','pin_a':['J1','A5'],'pin_b':['R1','1'],'relation':'same_net'}])[0]['status'],'PASS')
    def test_topology_wrong_resistor(self):self.assertEqual(topology(netlist(self.xml()),[{'id':'cc','pin_a':['J1','A5'],'pin_b':['R2','1'],'relation':'same_net'}])[0]['status'],'FAIL')
    def test_topology_missing(self):self.assertEqual(topology(netlist(self.xml()),[{'id':'cc','pin_a':['J1','NO'],'net':'GND','relation':'net_equals'}])[0]['status'],'UNKNOWN')
    def test_topology_net_equals(self):self.assertEqual(topology(netlist(self.xml()),[{'id':'cc','pin_a':['R1','2'],'net':'GND','relation':'net_equals'}])[0]['status'],'PASS')
    def test_delay_unique_branch(self):
        b=self.board(pcb(seg('a','1 1','4 1'),seg('b','4 1','7 1'),seg('branch','4 1','4 6')));r=path_delay(b,pathspec(endpoint(1,1),endpoint(7,1)))
        self.assertEqual(r['path_uuids'],['a','b']);self.assertAlmostEqual(r['delay_ps'],30)
    def test_delay_via_rates(self):
        b=self.board(pcb(seg('a','1 1','4 1'),via('v','4 1'),seg('b','4 1','7 1',layer='B.Cu')));r=path_delay(b,pathspec(endpoint(1,1),endpoint(7,1,'B.Cu'),via_ps={'B.Cu|F.Cu':9}))
        self.assertAlmostEqual(r['delay_ps'],45);self.assertEqual(r['path_uuids'],['a','v','b'])
    def test_delay_no_via_model_unknown(self):
        b=self.board(pcb(seg('a','1 1','4 1'),via('v','4 1'),seg('b','4 1','7 1',layer='B.Cu')));self.assertEqual(path_delay(b,pathspec(endpoint(1,1),endpoint(7,1,'B.Cu')))['status'],'UNKNOWN')
    def test_delay_missing_package(self):
        b=self.board(pcb(seg('a','1 1','4 1')));p=pathspec(endpoint(1,1),endpoint(4,1));del p['package_delay_ps'];self.assertEqual(path_delay(b,p)['status'],'UNKNOWN')
    def test_delay_cycle_unknown(self):
        b=self.board(pcb(seg('a','1 1','4 1'),seg('b','4 1','4 4'),seg('c','4 4','1 1')));self.assertEqual(path_delay(b,pathspec(endpoint(1,1),endpoint(4,1)))['status'],'UNKNOWN')
    def test_delay_interior_junction(self):
        b=self.board(pcb(seg('a','1 1','7 1'),seg('b','4 1','4 4')));self.assertEqual(path_delay(b,pathspec(endpoint(1,1),endpoint(7,1)))['status'],'UNKNOWN')
    def test_delay_disconnected(self):self.assertEqual(path_delay(self.board(pcb(seg('a','1 1','4 1'))),pathspec(endpoint(1,1),endpoint(9,9)))['status'],'UNKNOWN')
    def test_return_via_span(self):
        b=self.board(pcb(seg('a','1 1','4 1'),via('v','4 1'),seg('b','4 1','7 1',layer='B.Cu'),via('g','4 1.5',net=2,span=('F.Cu','In1.Cu'),extra='blind')))
        s={'max_distance_mm':1,'reference_layers':{'F.Cu':'In1.Cu','B.Cu':'In2.Cu'},'ground_net':'/GND','signal_nets':['/A']}
        self.assertEqual(transfer_screen(b,s)[0]['status'],'REVIEW')
        b=self.board(pcb(seg('a','1 1','4 1'),via('v','4 1'),seg('b','4 1','7 1',layer='B.Cu'),via('g','4 1.5',net=2)));self.assertEqual(transfer_screen(b,s)[0]['status'],'PROXIMITY_OK')
    def test_plane_gap(self):
        b=self.board(pcb(seg('a','1 1','10 1'),zone(pts='(xy 0 0)(xy 5 0)(xy 5 20)(xy 0 20)')));r=plane_screen(b,{'sample_step_mm':.5,'reference_layers':{'F.Cu':'In1.Cu'},'reference_net':'/GND','signal_nets':['/A']});self.assertGreater(r['segments'][0]['gap_sample_count'],0)
    def test_plane_no_fill_unknown(self):
        r=plane_screen(self.board(pcb(seg('a','1 1','10 1'))),{'sample_step_mm':.5,'reference_layers':{'F.Cu':'In1.Cu'},'reference_net':'/GND','signal_nets':['/A']});self.assertTrue(has_unresolved(r))
    def test_plane_clear_not_electrical_pass(self):
        r=plane_screen(self.board(pcb(seg('a','1 1','10 1'),zone())),{'sample_step_mm':.5,'reference_layers':{'F.Cu':'In1.Cu'},'reference_net':'/GND','signal_nets':['/A']});self.assertEqual(r['segments'][0]['status'],'CENTERLINE_SAMPLES_COVERED');self.assertEqual(r['status'],'REVIEW')
    def test_bga_explicit_package(self):
        b=self.board(pcb(fp('U1','4 4',[('A1','0 0',1),('A2','1 0',2)]),seg('a','4 4','7 4')))
        r=bga_screen(b,{'ref':'U1','source':'fixture','package_type':'BGA','required_pins':{'A1':'/A','A2':'/GND'}});self.assertEqual(r['pins'][0]['status'],'CENTER_CONTACT_OBSERVED');self.assertEqual(r['pins'][1]['status'],'REVIEW')
        with self.assertRaises(ValueError):bga_screen(b,{'ref':'U1','source':'fixture','package_type':'QFN','required_pins':{'A1':'/A'}})
    def test_bga_undeclared_pins_unknown(self):
        b=self.board(pcb(fp('U1','4 4',[('A1','0 0',1),('A2','1 0',2)])));r=bga_screen(b,{'ref':'U1','source':'fixture','package_type':'BGA','required_pins':{'A1':'/A'}});self.assertEqual(r['status'],'UNKNOWN')
    def test_decoupling_wrong_rail(self):
        b=self.board(pcb(fp('U1','4 4',[('1','0 0',1),('2','1 0',2)]),fp('C1','4 5',[('1','0 0',3),('2','1 0',2)])))
        r=decoupling_screen(b,{'ic_power':['U1','1'],'ic_return':['U1','2'],'cap_power':['C1','1'],'cap_return':['C1','2'],'max_pad_distance_mm':2});self.assertEqual(r['status'],'FAIL')
    def test_decoupling_proximity_not_loop_pass(self):
        b=self.board(pcb(fp('U1','4 4',[('1','0 0',1),('2','1 0',2)]),fp('C1','4 5',[('1','0 0',1),('2','1 0',2)])))
        r=decoupling_screen(b,{'ic_power':['U1','1'],'ic_return':['U1','2'],'cap_power':['C1','1'],'cap_return':['C1','2'],'max_pad_distance_mm':2,'max_via_distance_mm':.5});self.assertEqual(r['status'],'REVIEW')
    def test_stackup_missing(self):
        b=self.board(pcb());self.assertEqual(stackup_screen(b,{'source':'fixture','copper_layers':b['layers']})['status'],'UNKNOWN')
    def test_stackup_thickness(self):
        stack='(setup (stackup (layer "F.Cu" (type "copper") (thickness .035))(layer "dielectric 1" (type "prepreg") (thickness .1)(epsilon_r 4.1))(layer "In1.Cu" (type "copper") (thickness .035))(layer "dielectric 2" (type "core") (thickness 1.26))(layer "In2.Cu" (type "copper") (thickness .035))(layer "dielectric 3" (type "prepreg") (thickness .1))(layer "B.Cu" (type "copper") (thickness .035))))'
        b=self.board(pcb(extra=stack));self.assertEqual(stackup_screen(b,{'source':'fixture','copper_layers':b['layers'],'copper_dielectric_total_mm':1.6,'thickness_tolerance_mm':.01})['status'],'THICKNESS_WITHIN_TARGET')
    def test_via_stub(self):
        b=self.board(pcb(seg('a','1 1','4 1'),via('v','4 1'),seg('b','4 1','7 1',layer='In1.Cu')));r=via_span_screen(b,{'layer_z_mm':{'F.Cu':0,'In1.Cu':.1,'In2.Cu':1.4,'B.Cu':1.5},'er_eff':4,'signal_nets':['/A']});self.assertAlmostEqual(r['vias'][0]['max_stub_mm'],1.4)
    def test_via_cluster_never_error_from_proximity(self):
        b=self.board(pcb(via('a','4 4'),via('b','4.5 4',net=3)));r=via_cluster_screen(b,{'distance_mm':.7,'reference_layers':['In1.Cu'],'ground_net':'/GND'});self.assertEqual(r['close_pairs'][0]['status'],'REVIEW')
    def test_edge_measured(self):
        b=self.board(pcb(seg('a','1 1','10 1')));r=edge_screen(b,{'target_mm':1,'signal_nets':['/A']});self.assertAlmostEqual(r['tracks'][0]['distance_mm'],.9);self.assertEqual(r['tracks'][0]['status'],'REVIEW')
    def test_edge_unsupported_cutout(self):
        b=self.board(pcb(seg('a','1 1','10 1'),extra='(gr_rect (start 3 3)(end 4 4)(layer "Edge.Cuts"))'));self.assertEqual(edge_screen(b,{'target_mm':1,'signal_nets':['/A']})['status'],'UNKNOWN')
    def test_stitching_only_filled_region(self):
        b=self.board(pcb(zone(pts='(xy 0 0)(xy 5 0)(xy 5 5)(xy 0 5)'),zone('In2.Cu',pts='(xy 0 0)(xy 5 0)(xy 5 5)(xy 0 5)'),via('g','2 2',net=2)));r=stitching_screen(b,{'region_mm':[0,0,20,20],'sample_step_mm':1,'nearest_via_target_mm':2,'reference_layers':['In1.Cu','In2.Cu'],'ground_net':'/GND'});self.assertEqual(r['samples_inside_declared_fills'],16)
    def test_audit_nested_unknown_blocked(self):
        b=self.board(pcb(seg('a','1 1','10 1')));p=put(self.root/'p.json',reviewed_profile(plane_screen={'source':'fixture','sample_step_mm':.5,'reference_layers':{'F.Cu':'In1.Cu'},'reference_net':'/GND','signal_nets':['/A']}));self.assertEqual(run(b['source'],p)['status'],'BLOCKED')
    def test_audit_empty_not_pass(self):
        b=self.board(pcb());p=put(self.root/'p.json',reviewed_profile());self.assertEqual(run(b['source'],p)['status'],'BLOCKED')
    def test_bootstrap_candidate_only(self):
        p=put(self.root/'constraint.json',{'kicad_major':9,'stackup':{'layers':['F.Cu','B.Cu'],'reviewed':True,'source':'fixture'},'manufacturer':{'reviewed':True,'source':'fixture','minimums':{'track_width':.15,'clearance':.15,'hole_size':.2,'via_diameter':.45,'annular_width':.1,'edge_clearance':.3}},'rules':[]});r=build(p,self.root/'candidate',DEMO/'style.json',DEMO/'candidate.kicad_pcb');self.assertTrue(r['no_project_files_modified']);self.assertIn('(max 0.2mm)',(self.root/'candidate/candidate.kicad_dru').read_text(encoding='utf-8'))
    def test_pipeline_reports(self):
        p=put(self.root/'p.json',reviewed_profile(rails=[{'id':'rail','source':'fixture','allowable_droop_v':.1,'step_a':1}]));r=pipeline(DEMO/'candidate.kicad_pcb',DEMO/'style.json',p,self.root/'run');self.assertEqual(r['status'],'REVIEW_REQUIRED');self.assertEqual(len((self.root/'run/telemetry.jsonl').read_text(encoding='utf-8').splitlines()),2)
    def test_pipeline_bad_geometry_blocked(self):
        p=put(self.root/'p.json',reviewed_profile(rails=[{'id':'rail','source':'fixture','allowable_droop_v':.1,'step_a':1}]));r=pipeline(DEMO/'baseline.kicad_pcb',DEMO/'style.json',p,self.root/'run');self.assertEqual(r['status'],'BLOCKED')

class GateV34(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=Path(self.t.name)/'project';self.root.mkdir();self.trust=Path(self.t.name)/'trust';self.trust.mkdir();self.priv=self.trust/'private.pem';self.pub=self.trust/'public.pem';workflow.generate_keypair(self.priv,self.pub)
        keep={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP','COMSPEC')}
        self.env=patch.dict(os.environ,{**keep,'PCB_AGENT_PUBLIC_KEY_FILE':str(self.pub)},clear=True);self.env.start();self.addCleanup(self.env.stop)
        self.sch=self.root/'project.kicad_sch';self.sch.write_text('(kicad_sch)', encoding='utf-8');self.board=self.root/'project.kicad_pcb';shutil.copyfile(DEMO/'candidate.kicad_pcb',self.board);(self.root/'project.kicad_pro').write_text('{}', encoding='utf-8');self.data=workflow.new_manifest('test',v34=True);workflow.write(self.root,self.data)
    def make_bundle(self,n,design=None,bad_geometry=False):
        n=str(n);design=design or (self.sch if n=='1' else self.board); folder=self.root/('gate'+n);folder.mkdir(exist_ok=True)
        note=folder/'notes.txt';note.write_text('SYNTHETIC TEST REVIEW ONLY, not real engineering evidence', encoding='utf-8')
        profile=put(folder/'engineering.json',reviewed_profile(rails=[{'id':'rail','source':'fixture','allowable_droop_v':.1,'step_a':1}]))
        d=template(n,design);d['reviewer']='fixture';d['engineering_profile']=profile.name
        d['check_decisions']=[{'id':'rail','decision':'ACCEPTED','rationale':'Synthetic model check reviewed','evidence':['notes.txt']}]
        for r in d['decisions']:r.update(decision='ACCEPTED',rationale='Synthetic test only',evidence=['notes.txt'])
        files=['notes.txt','engineering.json']
        if int(n)>=2:shutil.copyfile(DEMO/'style.json',folder/'style.json');d['routing_profile']='style.json';files+=['style.json']
        d['files_sha256']={name:sha(folder/name) for name in files};return put(folder/'bundle.json',d)
    def rec(self,n,k,p):workflow.record(self.root,self.data,str(n),k,Path(p))
    def native(self,n,design,kind):
        raw=put(self.root/f'{n}-{kind}.native.json',{'sheets':[{'violations':[]}]} if kind=='ERC' else {'violations':[],'unconnected_items':[],'schematic_parity':[]})
        d={'kind':kind,'kicad_cli_version':'9.0 SYNTHETIC FIXTURE','exit_code':0,'violations':0,'status':'PASS','input_sha256':sha(design),'native_report':raw.name,'native_report_sha256':sha(raw),'command':['synthetic-fixture','--severity-all','--exit-code-violations','--format','json'],'source_tree_sha256':workflow.tree_digest(workflow.source_tree(self.root)),'project_rules_hashes':{x.name:sha(x) for x in self.root.glob('*.kicad_pro')}}
        if kind=='DRC':d['remaining_unconnected']=[];d['command'].append('--schematic-parity')
        return put(self.root/f'{n}-{kind}.json',d)
    def stage(self,n,approve=True):
        n=str(n); design=self.sch if n=='1' else self.board
        for k in workflow.STAGES[n][1]:
            p=self.root/f'{n}-{k}.json'
            if k in ('schematic','board'):p=design
            elif k in ('erc_report','drc_report'):p=self.native(n,design,'ERC' if k=='erc_report' else 'DRC')
            elif k=='bom':p=self.root/'bom.csv';p.write_text('Reference,Value,Footprint\nU1,Test,Fixture\n', encoding='utf-8')
            elif k=='schematic_audit':put(p,{'passed':True,'issues':[]})
            elif k=='electrical_review':put(p,{'status':'PASS'})
            elif k=='project_rules':
                from scripts.project_rules import create
                p=self.root/'project_rules.json';put(p,create(self.root))
            elif k=='release_manifest':
                rel=self.root/'release';rel.mkdir(exist_ok=True)
                for name in ('fab_package','assembly_package'):
                    with zipfile.ZipFile(rel/(name+'.zip'),'w') as z:z.writestr('fixture.txt','Synthetic archive')
                p=put(rel/'release_manifest.json',{'files_sha256':{x.name:sha(x) for x in rel.glob('*.zip')},'source_schematic_sha256':sha(self.sch),'source_pcb_sha256':sha(self.board),'kicad_cli_version':'9.0 SYNTHETIC FIXTURE'})
            elif k in ('fab_package','assembly_package'):p=self.root/'release'/(k+'.zip')
            else:
                schema={'pinmux':'pinmux-review-1','power_budget':'power-budget-review-1','placement_report':'placement-review-1','return_path_review':'return-path-review-1'}.get(k,k+'-1'); field='items' if k in ('pinmux','power_budget','placement_report','return_path_review') else 'findings';note=self.root/'fixture.txt';note.write_text('Synthetic review', encoding='utf-8')
                put(p,{'schema':schema,'status':'REVIEWED','reviewer':'fixture','source':'fixture','input_sha256':sha(design),field:[{'id':'fixture','decision':'ACCEPTED','evidence':{'path':str(note),'sha256':sha(note)}}]})
            self.rec(n,k,p)
        self.rec(n,'engineering_gate',self.make_bundle(n,design))
        if approve:workflow.approve_stage(self.root,self.data,n,'Human fixture','Synthetic fixture only',self.priv)
    def test_full_five_stage_signed_fixture(self):
        for n in range(1,6):self.stage(n);self.assertTrue(workflow.approved(self.root,self.data,n)[0],workflow.approved(self.root,self.data,n))
        self.assertEqual(self.data['stages']['5']['approval']['policy'],SCHEMA)
    def test_gate_missing_required(self):self.assertIn('engineering_gate',workflow.required_kinds(self.data,'1'))
    def test_bundle_stale_board(self):
        p=self.make_bundle(3);self.board.write_text(self.board.read_text(encoding='utf-8')+'\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'different design'):validate(p,'3',self.board)
    def test_bundle_geometry_fail(self):
        shutil.copyfile(DEMO/'baseline.kicad_pcb',self.board);p=self.make_bundle(3)
        with self.assertRaisesRegex(ValueError,'routing quality blocked'):validate(p,'3',self.board)
    def test_bundle_unknown_decision(self):
        p=self.make_bundle(3);d=json.loads(p.read_text(encoding='utf-8'));d['decisions'][0]['decision']='UNKNOWN';put(p,d)
        with self.assertRaisesRegex(ValueError,'Unresolved'):validate(p,'3',self.board)
    def test_bundle_missing_coverage(self):
        p=self.make_bundle(3);d=json.loads(p.read_text(encoding='utf-8'));d['decisions'].pop();put(p,d)
        with self.assertRaisesRegex(ValueError,'coverage'):validate(p,'3',self.board)
    def test_bundle_missing_check_review(self):
        p=self.make_bundle(3);d=json.loads(p.read_text(encoding='utf-8'));d['check_decisions']=[];put(p,d)
        with self.assertRaisesRegex(ValueError,'Explicit review'):validate(p,'3',self.board)
    def test_bundle_unreviewed_profile(self):
        p=self.make_bundle(3);d=json.loads(p.read_text(encoding='utf-8'));e=p.parent/'engineering.json';v=json.loads(e.read_text(encoding='utf-8'));v['reviewed']=False;put(e,v);d['files_sha256'][e.name]=sha(e);put(p,d)
        with self.assertRaisesRegex(ValueError,'project-specific review'):validate(p,'3',self.board)
    def test_bundle_catalog_hash(self):
        p=self.make_bundle(3);d=json.loads(p.read_text(encoding='utf-8'));d['catalog_sha256']['engineering']='0'*64;put(p,d)
        with self.assertRaisesRegex(ValueError,'Catalog revision'):validate(p,'3',self.board)
    def test_bundle_snapshot_companions(self):
        p=self.make_bundle(3);e=workflow.snapshot(self.root,'3','engineering_gate',p);sp=self.root/e['path'];shutil.rmtree(p.parent);self.assertTrue(workflow.evidence_fresh(self.root,{'evidence':{'engineering_gate':e}})[0]);(sp.parent/'notes.txt').write_text('tampered', encoding='utf-8');self.assertFalse(workflow.evidence_fresh(self.root,{'evidence':{'engineering_gate':e}})[0])
    def test_bundle_path_traversal(self):
        p=self.make_bundle(3);d=json.loads(p.read_text(encoding='utf-8'));d['files_sha256']['../outside']='0'*64;put(p,d)
        with self.assertRaises(ValueError):validate(p)
    def test_downgrade_policy_rejected(self):
        self.stage(1);self.data['schema']='kicad-auto-layout-v2.9-gates-4';self.assertFalse(workflow.approved(self.root,self.data,1)[0])
    def test_v34_signature_policy_tamper(self):
        self.stage(1);del self.data['stages']['1']['approval']['policy'];self.assertFalse(workflow.approved(self.root,self.data,1)[0])
    def test_migrate_archive_preserves_legacy_bytes(self):
        old=workflow.new_manifest('old');workflow.write(self.root,old);raw=(self.root/'.pcb-agent-gates.json').read_bytes();workflow.upgrade_v34(self.root,old);self.assertEqual((self.root/'.pcb-agent-evidence/pre-v34-manifest.json').read_bytes(),raw);self.assertEqual(workflow.read(self.root)['schema'],SCHEMA)
    def test_external_enforcement_rejects_legacy(self):
        workflow.write(self.root,workflow.new_manifest('old'))
        with patch.dict(os.environ,{'PCB_AGENT_REQUIRE_V34':'1'}),self.assertRaises(ValueError):workflow.read(self.root)
    def test_style_changed_after_placement_rejected(self):
        self.stage(1);self.stage(2);self.stage(3,False);p=self.root/'gate3/bundle.json';d=json.loads(p.read_text(encoding='utf-8'));style=p.parent/'style.json';s=json.loads(style.read_text(encoding='utf-8'));s['source']='Changed style provenance';put(style,s);d['files_sha256'][style.name]=sha(style);put(p,d);self.rec(3,'engineering_gate',p)
        with self.assertRaisesRegex(ValueError,'differs from approved Stage 2'):workflow.approve_stage(self.root,self.data,'3','Human','fixture',self.priv)
    def test_drc_settings_hash_mismatch(self):
        for n in (1,2):self.stage(n)
        self.stage(3,False);p=self.root/'3-DRC.json';d=json.loads(p.read_text(encoding='utf-8'));d['project_rules_hashes']={'project.kicad_pro':'0'*64};put(p,d);self.rec(3,'drc_report',p)
        with self.assertRaisesRegex(ValueError,'different project rules'):workflow.approve_stage(self.root,self.data,'3','Human','fixture',self.priv)
    def test_drc_missing_parity_flag(self):
        for n in (1,2):self.stage(n)
        self.stage(3,False);p=self.root/'3-DRC.json';d=json.loads(p.read_text(encoding='utf-8'));d['command'].remove('--schematic-parity');put(p,d);self.rec(3,'drc_report',p)
        with self.assertRaisesRegex(ValueError,'parity flag'):workflow.approve_stage(self.root,self.data,'3','Human','fixture',self.priv)
    def test_stage4_native_report_stale(self):
        for n in (1,2,3):self.stage(n)
        self.stage(4,False);e=self.data['stages']['4']['evidence'];e['drc_report']['sha256']='0'*64
        with self.assertRaises(ValueError):workflow.approve_stage(self.root,self.data,'4','Human','fixture',self.priv)

if __name__=='__main__':unittest.main()
