import copy,json,sys,tempfile,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
import test_layout_v38 as base
import test_v37 as gate37
from layout_v38.router import plan,verify,digest
from layout_v38.optimization import optimize,quality,terminal_tree,auto_fanout,native_tree
from layout_v38.signed_scope import constrain,scope
from evidence_engine.lifecycle import policy_stamp
from layout_v38.transaction import stage

def setup_scope():
    d=base.fixture();r=d['rules'];ns=d['allowed_nets'];layers=d['board']['physical_layers'];p={'groups':[{'id':'G','type':'GENERAL_GPIO','generic_router':True,'nets':ns,'layers':layers}], 'classification':{n:{'generic_router_approved':True} for n in ns}}
    c={'nets':{n:['D'] for n in ns},'layers':layers,'regions':['NORMAL'],'rules':[{'id':'W','field':'track_width_mm','limits':{'min':r['track_width_mm']},'source':'test','reviewed':True}]}
    s={'source':'test','classes':{'D':{'width_mm_by_layer':{l:r['track_width_mm'] for l in layers},'clearance_mm':r['clearance_mm'],'via_palette':[{'type':'through','span':['F.Cu','B.Cu'],'diameter_mm':r['via_diameter_mm'],'drill_mm':r['via_drill_mm']}]}},'net_classes':{n:'D' for n in ns}}
    return d,p,c,s
class RC3(unittest.TestCase):
    def test_signed_constraints(self):
        d,p,c,s=setup_scope();x=constrain(d,p,c,s,'G');self.assertEqual(verify(x,plan(x))['net_count'],2)
    def test_width_rejected(self):
        d,p,c,s=setup_scope();d['rules']['track_width_mm']*=2
        with self.assertRaises(ValueError):constrain(d,p,c,s,'G')
    def test_clearance_rejected(self):
        d,p,c,s=setup_scope();d['rules']['clearance_mm']/=2
        with self.assertRaises(ValueError):constrain(d,p,c,s,'G')
    def test_physical_constraint_coverage(self):
        d,p,c,s=setup_scope();c['layers'].remove('In1.Cu')
        with self.assertRaises(ValueError):constrain(d,p,c,s,'G')
    def test_specialized_rejected(self):
        d,p,c,s=setup_scope();p['groups'][0]['type']='DIFF_HS'
        with self.assertRaises(ValueError):constrain(d,p,c,s,'G')
    def test_reserved_corridor(self):
        d,p,c,s=setup_scope();p['groups'].append({'id':'other','corridors':[{'layer':'In1.Cu','rect_mm':[1,1,2,2]}]});x=constrain(d,p,c,s,'G');self.assertEqual(x['board']['obstacles'][-1]['source'],'signed_reserved_corridor')
    def test_own_corridor_rejected(self):
        d,p,c,s=setup_scope();p['groups'][0]['corridors']=[{'layer':'F.Cu','rect_mm':[1,1,2,2]}]
        with self.assertRaises(ValueError):constrain(d,p,c,s,'G')
    def test_optimize(self):
        r=optimize(base.fixture());self.assertEqual(r['status'],'OPTIMIZED_PREVIEW');self.assertEqual(len(r['attempts']),4);self.assertFalse(r['import_allowed']);self.assertEqual(verify(r['best']['model'],r['best']['candidate'])['net_count'],2)
    def test_budget(self):
        with self.assertRaises(ValueError):optimize(base.fixture(),5)
    def test_quality(self):
        r=quality(plan(base.fixture()));self.assertEqual(r['complete_nets'],2);self.assertEqual(r['nonuniform_nets'],[])
    def test_tree(self):
        d=base.one();p=copy.deepcopy(d['board']['obstacles'][0]);p.update(ref='J3',pin='1',center_mm=[4,5],x1=3.75,x2=4.25,y1=4.75,y2=5.25);d['board']['obstacles'].append(p)
        r=terminal_tree(d,{'net':'GPIO_A','pins':d['nets'][0]['pins']+[{'ref':'J3','pin':'1'}]});self.assertEqual(r['status'],'TREE_PREVIEW_ONLY');self.assertEqual(len(r['branches']),2);self.assertFalse(r['import_allowed'])
    def test_auto_fanout(self):
        q=json.loads((ROOT/'examples/layout_v38_demo/fanout_request.json').read_text());q.update(min_escape_mm=.9,max_escape_mm=3);r=auto_fanout(base.fixture(),q);self.assertEqual(r['status'],'FANOUT_PREVIEW_ONLY');self.assertEqual(r['results'][0]['status'],'ESCAPE_PREVIEW')
    def test_cli_safe_path(self):
        r=subprocess.run([sys.executable,*(['-P'] if sys.version_info>=(3,11) else []),str(ROOT/'scripts/layout_rc3.py'),'--help'],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
    def test_stamp(self):
        self.assertEqual(policy_stamp()['validator_sha256'],'5d195730a64be2b5ef1808225f275395b9fb0af97e05a096133742cd9cd00d52')
    def test_unsigned_project(self):
        with tempfile.TemporaryDirectory() as t,self.assertRaises(ValueError):scope(t,base.fixture(),'G')
class SignedRC3(unittest.TestCase):
    setUp=gate37.Gate37.setUp
    rec=gate37.Gate37.rec;native=gate37.Gate37.native;stage=gate37.Gate37.stage;make_bundle=gate37.Gate37.make_bundle
    def test_actual_signed_stage2_rejects_synthetic_model(self):
        self.stage(1);self.stage(2)
        with self.assertRaisesRegex(ValueError,'native reviewed model'):scope(self.root,base.fixture(),'KEEP')
