import copy,json,sys,tempfile,unittest,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from routing_quality.board import load_board,parse,digest
from routing_quality.audit import audit,inventory,read_catalog
from routing_quality.regression import compare
from routing_width_compile import compile_widths

def segment(i,a,b,w='.2',net='1',layer='F.Cu',lock=''):
    return f'(segment (start {a}) (end {b}) (width {w}) (layer "{layer}") (net {net}) (uuid "{i}") {lock})'
def via(i,at='8 8',d='.6',h='.3',net='1'):
    return f'(via (at {at}) (size {d}) (drill {h}) (layers "F.Cu" "B.Cu") (net {net}) (uuid "{i}"))'
def board(*objects,extra=''):
    return '(kicad_pcb (version 20240108) (generator pcbnew) (layers (0 "F.Cu" signal) (31 "B.Cu" signal)) (net 0 "") (net 1 "/A") (net 2 "/B") '+extra+' '+' '.join(objects)+')'

def profile():
    return {'schema':'routing-style-profile-3.3','reviewed':True,'reviewer':'fixture only','source':'synthetic test fixture','layers':['F.Cu','B.Cu'],'classes':{'DIGITAL_STD':{'width_mm_by_layer':{'F.Cu':.2,'B.Cu':.25},'clearance_mm':.2,'via_palette':[{'type':'through','span':['F.Cu','B.Cu'],'diameter_mm':.6,'drill_mm':.3}]}},'net_classes':{'/A':'DIGITAL_STD','/B':'DIGITAL_STD'},'exceptions':[]}
class RoutingQualityTests(unittest.TestCase):
    def setUp(self):self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.idx=0;self.p=profile()
    def tearDown(self):self.temp.cleanup()
    def load(self,content):
        self.idx+=1;p=self.root/f'b{self.idx}.kicad_pcb';p.write_text(content, encoding='utf-8');return load_board(p)
    def audit(self,*objects,extra=''):return audit(self.load(board(*objects,extra=extra)),self.p)
    def scope(self,b,ids,region=[0,0,20,20]):return {'schema':'routing-eco-scope-3.3','reviewed':True,'reviewer':'fixture','reason':'fixture','baseline_sha256':b['sha256'],'profile_sha256':digest(self.p),'editable_ids':ids,'allowed_nets':['/A'],'allowed_layers':['F.Cu','B.Cu'],'region_mm':region}
    def failed(self,r,rule):return [f for f in r['findings'] if f['rule_id']==rule and f['status']=='FAIL']
    def test_catalog_all_44(self):self.assertEqual([x['id'] for x in read_catalog()],[f'RQ-{i:02}' for i in range(1,45)])
    def test_right_angle(self):
        r=self.audit(segment('s1','1 1','4 1'),segment('s2','4 1','4 4'));self.assertEqual(len(self.failed(r,'RQ-02')),1);self.assertEqual(r['geometry_gate'],'BLOCKED')
    def test_45_bends(self):
        r=self.audit(segment('s1','1 1','3 1'),segment('s2','3 1','5 3'),segment('s3','5 3','5 6'));self.assertFalse(self.failed(r,'RQ-02'));self.assertEqual(r['geometry_gate'],'MEASURED_CHECKS_PASS')
    def test_sharp_turn(self):
        r=self.audit(segment('s1','1 1','4 1'),segment('s2','4 1','2 3'));self.assertEqual(self.failed(r,'RQ-02')[0]['measurement']['turn_deg'],135)
    def test_off_angle(self):self.assertTrue(self.failed(self.audit(segment('s','1 1','5 3')),'RQ-01'))
    def test_zero_length(self):self.assertTrue(self.failed(self.audit(segment('s','1 1','1 1')),'RQ-01'))
    def test_width_class_mismatch(self):
        r=self.audit(segment('a','1 1','3 1','.15'),segment('b','1 4','3 4','.2',net='2'));self.assertEqual(len(self.failed(r,'RQ-06')),1)
    def test_width_per_layer(self):
        self.assertEqual(self.audit(segment('a','1 1','3 1','.25',layer='B.Cu'))['geometry_gate'],'MEASURED_CHECKS_PASS')
    def test_no_mapping_is_unknown(self):
        del self.p['net_classes']['/A'];r=self.audit(segment('a','1 1','3 1'));self.assertEqual(r['geometry_gate'],'BLOCKED');self.assertGreater(r['counts']['UNKNOWN'],0)
    def test_no_reviewed_profile(self):
        self.p['reviewed']=False
        with self.assertRaises(ValueError):self.audit(segment('a','1 1','3 1'))
    def test_via_width(self):
        r=self.audit(via('v',d='.55'));self.assertEqual(len(self.failed(r,'RQ-13')),1)
    def test_via_correct(self):self.assertEqual(self.audit(via('v'))['geometry_gate'],'MEASURED_CHECKS_PASS')
    def test_branch_not_corner(self):
        r=self.audit(segment('a','1 1','4 1'),segment('b','4 1','4 4'),segment('c','4 1','7 1'));self.assertFalse(self.failed(r,'RQ-02'))
    def test_midsegment_branch_not_corner(self):
        r=self.audit(segment('a','1 1','4 1'),segment('b','4 1','4 4'),segment('c','2 1','6 1'));self.assertFalse(self.failed(r,'RQ-02'));self.assertEqual(r['excluded_vertices']['interior_branch'],1)
    def test_via_junction_not_corner(self):
        r=self.audit(segment('a','1 1','4 1'),segment('b','4 1','4 4'),via('v','4 1'));self.assertFalse(self.failed(r,'RQ-02'))
    def test_pad_contact_not_corner(self):
        fp='(footprint "X" (layer "F.Cu") (at 4 1) (pad "1" smd rect (at 0 0) (size 1 1) (layers "F.Cu" "F.Mask") (net 1 "/A")))'
        r=self.audit(segment('a','1 1','4 1'),segment('b','4 1','4 4'),extra=fp);self.assertFalse(self.failed(r,'RQ-02'));self.assertEqual(r['excluded_vertices']['possible_pad_contact'],1)
    def test_arc_requires_review(self):
        r=self.audit('(arc (start 1 1) (mid 2 2) (end 3 1) (width .2) (layer "F.Cu") (net 1) (uuid "arc"))');self.assertEqual(r['geometry_gate'],'BLOCKED');self.assertTrue(any(f['status']=='UNKNOWN' for f in r['findings']))
    def test_chamfer_short(self):
        r=self.audit(segment('a','1 1','3 1'),segment('b','3 1','3.1 1.1'),segment('c','3.1 1.1','3.1 3'));self.assertTrue(any(f['rule_id']=='RQ-03' and f['status']=='REVIEW' for f in r['findings']))
    def test_zigzag_heuristic(self):
        r=self.audit(segment('a','1 1','3 1'),segment('b','3 1','3.1 1.1'),segment('c','3.1 1.1','5 1.1'));self.assertTrue(any(f['rule_id']=='RQ-04' for f in r['findings']))
    def test_collinear(self):
        r=self.audit(segment('a','1 1','3 1'),segment('b','3 1','5 1'));self.assertTrue(any(f['rule_id']=='RQ-05' for f in r['findings']))
    def test_duplicate(self):
        r=self.audit(segment('a','1 1','3 1'),segment('b','3 1','1 1'));self.assertTrue(any(f['rule_id']=='RQ-20' for f in r['findings']))
    def test_exception_bound_to_geometry(self):
        b=self.load(board(segment('a','1 1','3 1','.15')));r=audit(b,self.p);key=self.failed(r,'RQ-06')[0]['finding_key'];self.p['exceptions']=[{'finding_key':key,'reason':'escape','source':'fixture','reviewer':'fixture'}];self.assertEqual(audit(b,self.p)['geometry_gate'],'MEASURED_CHECKS_PASS_WITH_EXCEPTIONS');b2=self.load(board(segment('a','1 1','4 1','.15')));self.assertEqual(audit(b2,self.p)['geometry_gate'],'BLOCKED')
    def test_manual_rules_never_pass(self):
        r=self.audit(segment('a','1 1','3 1'));self.assertEqual(next(x['status'] for x in r['coverage'] if x['rule_id']=='RQ-32'),'REQUIRES_EXPERT_REVIEW')
    def test_empty_board_blocked(self):self.assertEqual(self.audit()['geometry_gate'],'BLOCKED_EMPTY_BOARD')
    def test_malformed_duplicate_uuid(self):
        with self.assertRaises(ValueError):self.load(board(segment('a','1 1','3 1'),segment('a','1 3','4 3')))
    def test_direct_named_net(self):
        r=self.audit(segment('a','1 1','3 1',net='"/A"'));self.assertEqual(r['geometry_gate'],'MEASURED_CHECKS_PASS')
    def test_inventory_observation(self):
        b=self.load(board(segment('a','1 1','3 1','.15'),segment('b','1 3','4 3')));r=inventory(b);self.assertEqual(len(r['width_histograms'][0]['observed_widths_mm']),2);self.assertEqual([x['id'] for x in r['routing_objects']],['a','b'])
    def test_local_repair_success(self):
        protect=segment('p','10 10','15 10',net='2');old=self.load(board(segment('a','1 1','4 1','.15'),protect));new=self.load(board(segment('a','1 1','4 1','.2'),protect));r=compare(old,new,self.p,self.scope(old,['a']));self.assertEqual(r['status'],'LOCAL_GEOMETRY_NO_NEW_HARD_FINDINGS');self.assertFalse(r['candidate_release_ready'])
    def test_protected_change(self):
        old=self.load(board(segment('a','1 1','4 1'),segment('p','10 10','15 10',net='2')));new=self.load(board(segment('a','1 1','4 1'),segment('p','10 10','16 10',net='2')));self.assertEqual(compare(old,new,self.p,self.scope(old,['a']))['status'],'BLOCKED')
    def test_locked_change(self):
        protect=segment('p','10 10','15 10',net='2');old=self.load(board(segment('a','1 1','4 1',lock='(locked yes)'),protect));new=self.load(board(segment('a','1 1','5 1'),protect));self.assertEqual(compare(old,new,self.p,self.scope(old,['a']))['status'],'BLOCKED')
    def test_new_segment_outside_region(self):
        old=self.load(board(segment('a','1 1','4 1'),segment('p','10 10','15 10',net='2')));new=self.load(board(segment('a','1 1','4 1'),segment('p','10 10','15 10',net='2'),segment('new','4 1','7 1')));self.assertEqual(compare(old,new,self.p,self.scope(old,['a'],[0,0,5,5]))['status'],'BLOCKED')
    def test_same_count_new_violation(self):
        protect=segment('p','10 10','15 10',net='2');old=self.load(board(segment('a','1 1','4 1','.15'),protect));new=self.load(board(segment('a','1 1','5 1','.15'),protect));r=compare(old,new,self.p,self.scope(old,['a']));self.assertEqual(r['status'],'BLOCKED');self.assertTrue(r['new_findings'])
    def test_board_metadata_change(self):
        a=segment('a','1 1','4 1');b=segment('p','10 10','15 10',net='2');old=self.load(board(a,b));new=self.load(board(a,b,extra='(gr_line (start 0 0) (end 10 0) (layer "Edge.Cuts") (width .1))'));self.assertEqual(compare(old,new,self.p,self.scope(old,['a']))['status'],'BLOCKED')
    def test_full_ripup(self):
        old=self.load(board(segment('a','1 1','4 1')));new=self.load(board(segment('b','1 1','4 1')));self.assertTrue(any(e['rule_id']=='RQ-41' for e in compare(old,new,self.p,self.scope(old,['a']))['scope_violations']))
    def test_scope_bound_hash(self):
        b=self.load(board(segment('a','1 1','4 1')));s=self.scope(b,['a']);s['profile_sha256']='0'*64
        with self.assertRaises(ValueError):compare(b,b,self.p,s)
    def test_compile_width_exact(self):
        e={'kicad_major':9,'stackup':{'layers':['F.Cu','B.Cu'],'reviewed':True,'source':'fixture'},'manufacturer':{'reviewed':True,'source':'fixture','minimums':{'track_width':.15,'clearance':.15,'hole_size':.2,'via_diameter':.45,'annular_width':.1,'edge_clearance':.3}},'rules':[]}
        t,r=compile_widths(self.p,e);self.assertIn('(min 0.2mm) (opt 0.2mm) (max 0.2mm)',t);self.assertIn('(min 0.25mm) (opt 0.25mm) (max 0.25mm)',t);self.assertEqual(r['status'],'CANDIDATE_UNVALIDATED')
    def test_cli_nonzero_gate(self):
        b=self.load(board(segment('a','1 1','4 1','.15')));p=self.root/'profile.json';p.write_text(json.dumps(self.p), encoding='utf-8');o=self.root/'report.json';result=subprocess.run([sys.executable,str(ROOT/'scripts/routing_quality_check.py'),'audit',b['source'],'--profile',str(p),'-o',str(o),'--gate'],capture_output=True,text=True);self.assertEqual(result.returncode,2);self.assertEqual(json.loads(o.read_text(encoding='utf-8'))['geometry_gate'],'BLOCKED')
    def test_parallel_bus_spacing(self):
        self.p['bus_corridors']=[{'name':'BUS','source':'fixture','ordered_nets':['/A','/B'],'layers':['F.Cu'],'region_mm':[0,0,20,20],'target_gap_mm':.2,'tolerance_mm':.02,'min_parallel_overlap_mm':1}]
        r=self.audit(segment('a','1 1','8 1'),segment('b','1 1.4','8 1.4',net='2'))
        self.assertFalse(any(f['rule_id']=='RQ-10' for f in r['findings']));self.assertEqual(r['bus_corridor_checks'][0]['measured_pairs'],1)
        r=self.audit(segment('a','1 1','8 1'),segment('b','1 1.8','8 1.8',net='2'));self.assertTrue(any(f['rule_id']=='RQ-10' for f in r['findings']))
    def test_arc_manual_review_exact_key(self):
        b=self.load(board('(arc (start 1 1) (mid 2 2) (end 3 1) (width .2) (layer "F.Cu") (net 1) (uuid "arc"))'));r=audit(b,self.p)
        self.p['exceptions']=[{'finding_key':r['findings'][0]['finding_key'],'kind':'manual_evidence','reason':'reviewed tangent','source':'fixture','reviewer':'fixture'}]
        r=audit(b,self.p);self.assertEqual(r['geometry_gate'],'MEASURED_CHECKS_PASS_WITH_EXCEPTIONS');self.assertEqual(r['findings'][0]['status'],'MANUALLY_REVIEWED')
    def test_missing_mapping_cannot_be_waived(self):
        del self.p['net_classes']['/A'];b=self.load(board(segment('a','1 1','3 1')));r=audit(b,self.p)
        self.p['exceptions']=[{'finding_key':f['finding_key'],'kind':'manual_evidence','reason':'fixture','source':'fixture','reviewer':'fixture'} for f in r['findings']]
        self.assertEqual(audit(b,self.p)['geometry_gate'],'BLOCKED')
    def test_longer_route_requires_review(self):
        protect=segment('p','10 10','15 10',net='2');old=self.load(board(segment('a','1 1','4 1'),protect));new=self.load(board(segment('a','1 1','5 1'),protect));r=compare(old,new,self.p,self.scope(old,['a']));self.assertEqual(r['status'],'LOCAL_GEOMETRY_REVIEW_REQUIRED');self.assertTrue(r['worsened_metrics_requiring_review'])
    def test_compile_conflicting_width_scope(self):
        e={'kicad_major':9,'stackup':{'layers':['F.Cu','B.Cu'],'reviewed':True,'source':'fixture'},'manufacturer':{'reviewed':True,'source':'fixture','minimums':{'track_width':.15,'clearance':.15,'hole_size':.2,'via_diameter':.45,'annular_width':.1,'edge_clearance':.3}},'rules':[{'netclass':'DIGITAL_STD','constraint':'track_width','limits':{'min':.15,'max':.3},'source':'fixture','reviewed':True}]}
        with self.assertRaises(ValueError):compile_widths(self.p,e)
    def test_compile_manufacturing_floor(self):
        e={'kicad_major':8,'stackup':{'layers':['F.Cu','B.Cu'],'reviewed':True,'source':'fixture'},'manufacturer':{'reviewed':True,'source':'fixture','minimums':{'track_width':.21,'clearance':.15,'hole_size':.2,'via_diameter':.45,'annular_width':.1,'edge_clearance':.3}},'rules':[]}
        with self.assertRaises(ValueError):compile_widths(self.p,e)
if __name__=='__main__':unittest.main()
