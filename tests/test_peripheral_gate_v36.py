"""Synthetic integration tests; never substitute for native KiCad or real evidence."""
import copy,json,os,sys,subprocess,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from peripheral_interfaces import gate
from rule_engine.registry import registry
from rule_engine.constraints import resolve_with_style
import test_strategy_v35 as old35
read=old35.read
import workflow

def fixture():
    p=read(ROOT/'examples/peripheral_v36/project.json');a=p['interfaces'][0];a['pins']={'1':'SDA','2':'SCL'};a['pin_nets']={'1':'/BUS_A','2':'/KEEP'};p['devices']['U1']['pins']={'1':['SDA'],'2':['SCL']};a['constraints']=[{'net':'/BUS_A','metric':'track_width_mm','unit':'mm','min':.15,'source':'demo'}];return p

class Gate36(unittest.TestCase):
    def setUp(self):
        old35.Gate35.setUp(self);self.data['schema']=gate.SCHEMA;workflow.write(self.root,self.data);self.p=fixture()
    rec=old35.Gate35.rec;native=old35.Gate35.native;stage=old35.Gate35.stage
    def make_bundle(self,n,design=None):
        p=old35.Gate35.make_bundle(self,n,design);d=read(p);gate.extend(d);s=d['peripheral_v36'];project=p.parent/'peripheral.json';project.write_text(json.dumps(self.p), encoding='utf-8');d['files_sha256'][project.name]=gate.sha(project)
        s.update(project=project.name,coverage_rationale='Synthetic inventory only',coverage_evidence=['notes.txt'],decisions=gate.decision_template(self.p))
        for r in s['decisions']:r.update(decision='ACCEPTED',rationale='Synthetic review only',evidence=['notes.txt'])
        p.write_text(json.dumps(d), encoding='utf-8');return p
    def test_full_signed_v36(self):
        for n in range(1,6):self.stage(n);self.assertTrue(workflow.approved(self.root,self.data,n)[0],workflow.approved(self.root,self.data,n))
        self.assertEqual(self.data['stages']['5']['approval']['policy'],gate.SCHEMA)
    def test_missing_extension(self):
        p=old35.Gate35.make_bundle(self,1);self.assertRaisesRegex(ValueError,'Missing/stale',gate.validate,p,1,self.sch)
    def test_unresolved_rule(self):
        p=self.make_bundle(1);d=read(p);d['peripheral_v36']['decisions'][0]['decision']='UNKNOWN';p.write_text(json.dumps(d), encoding='utf-8');self.assertRaisesRegex(ValueError,'Unresolved',gate.validate,p,1,self.sch)
    def test_missing_rule(self):
        p=self.make_bundle(1);d=read(p);d['peripheral_v36']['decisions'].pop();p.write_text(json.dumps(d), encoding='utf-8');self.assertRaisesRegex(ValueError,'Incomplete',gate.validate,p,1,self.sch)
    def test_pin_net_mismatch(self):
        self.p['interfaces'][0]['pin_nets']['2']='/WRONG';p=self.make_bundle(1);self.assertRaisesRegex(ValueError,'pin/net mismatch',gate.validate,p,1,self.sch)
    def test_cross_stage_changed(self):
        self.stage(1);self.p['interfaces'][0]['topology']='changed';self.stage(2,approve=False);self.assertRaisesRegex(ValueError,'changed since Stage 1',workflow.approve_stage,self.root,self.data,'2','fixture','fixture',self.priv)
    def test_inherited_width_conflict(self):
        self.p['interfaces'][0]['constraints'][0]['min']=.25;p=self.make_bundle(2);self.assertRaisesRegex(ValueError,'conflicts with V3.5',gate.validate,p,2,self.board)
    def test_stale_member(self):
        p=self.make_bundle(1);(p.parent/'peripheral.json').write_text('{}', encoding='utf-8');self.assertRaisesRegex(ValueError,'hash mismatch',gate.validate,p,1,self.sch)
    def test_unknown_unit(self):
        self.p['interfaces'][0]['constraints'][0]['unit']='mil';self.assertRaisesRegex(ValueError,'canonical unit',gate.project_check,self.p)
    def test_unresolved_device_source(self):
        self.p['sources']={};self.assertRaisesRegex(ValueError,'Unresolved peripheral',gate.project_check,self.p)
    def test_empty_inventory(self):
        self.assertRaises(ValueError,gate.project_check,{'interfaces':[]});self.assertEqual(gate.project_check({'interfaces':[],'no_interfaces_reason':'Fixture passive only'})['checklist'],[])
    def test_external_policy(self):
        self.data['schema']='kicad-auto-layout-v3.5-gates-1';workflow.write(self.root,self.data)
        with patch.dict(os.environ,{'PCB_AGENT_REQUIRE_V36':'1'}),self.assertRaises(ValueError):workflow.read(self.root)
    def test_migration(self):
        self.data['schema']='kicad-auto-layout-v3.5-gates-1';workflow.write(self.root,self.data);old=(self.root/'.pcb-agent-gates.json').read_bytes()
        r=subprocess.run([sys.executable,str(ROOT/'scripts/workflow.py'),'--project',str(self.root),'upgrade-v36'],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual((self.root/'.pcb-agent-evidence/pre-v36-manifest.json').read_bytes(),old);self.assertEqual(workflow.read(self.root)['schema'],gate.SCHEMA)
    def test_catalog_ids_disjoint(self):
        from peripheral_interfaces.peripheral import registry as preg,load,ROOT as PR
        ids=[r['id'] for x in preg().values() for r in load(PR/'interfaces'/x['file'])['rules']];self.assertEqual(len(ids),136);self.assertFalse(set(ids)&registry().keys())
