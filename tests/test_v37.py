"""Synthetic V3.7 regressions. Native qualification remains a separate obligation."""
import json,math,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from board_model import read,metrics,geometry
from board_model.reader import arc_length
from evidence_engine import lifecycle
from peripheral_interfaces import gate,peripheral
from scripts import skillctl
import workflow
import test_peripheral_gate_v36 as old

class Headless37(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=Path(self.t.name)
        self.board=self.root/'fixture.kicad_pcb'
        self.raw='''(kicad_pcb (version 20260206) (generator pcbnew)
        (layers (0 "F.Cu" signal) (4 "In1.Cu" signal) (6 "In2.Cu" signal) (2 "B.Cu" signal) (44 "Edge.Cuts" user))
        (net 0 "") (net 1 "N")
        (footprint "X" (layer "F.Cu") (at 5 6 90) (property "Reference" "U1")
          (pad "1" smd rect (at 1 0) (size 1 2) (layers "F.Cu") (net 1 "N"))
          (pad "" np_thru_hole circle (at 0 0) (size 1 1) (drill 1) (layers "*.Cu" "*.Mask")))
        (footprint "X" (layer "B.Cu") (at 9 9) (property "Reference" "U2")
          (pad "1" smd rect (at 1 0) (size 1 1) (layers "B.Cu") (net 1 "N")))
        (segment (start 1 1) (end 4 5) (width 0.2) (layer "F.Cu") (net 1) (uuid "seg"))
        (arc (start 11 10) (mid 10 11) (end 9 10) (width 0.2) (layer "F.Cu") (net 1) (uuid "arc"))
        (via (at 4 5) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net 1) (uuid "via"))
        (gr_rect (start 0 0) (end 20 20) (layer "Edge.Cuts")))'''
        self.board.write_text(self.raw,encoding='utf-8')
    def test_inventory_metrics(self):
        b=read(self.board);m=metrics(b);g=geometry(b)
        self.assertEqual(m['track_length_mm'],round(5+math.pi,3));self.assertEqual(m['track_segments'],2);self.assertEqual(m['vias'],1)
        self.assertEqual(g['layers'],['F.Cu','In1.Cu','In2.Cu','B.Cu']);self.assertEqual(len(g['pads']),3);self.assertEqual(g['pads'][0]['center_nm'],[5000000,5000000]);self.assertEqual(g['pads'][1]['net'],'');self.assertIsNone(g['pads'][2]['center_nm']);self.assertFalse(g['routing_input_allowed']);self.assertEqual(g['status'],'READ_PARTIAL');self.assertEqual(self.board.read_text(encoding='utf-8'),self.raw)
    def test_major_arc(self):self.assertAlmostEqual(arc_length((1,0),(-1,0),(0,1)),1.5*math.pi)
    def test_minor_arc(self):self.assertAlmostEqual(arc_length((1,0),(0,1),(-1,0)),math.pi)
    def test_collinear_arc_unknown(self):
        self.board.write_text(self.raw.replace('(mid 10 11)','(mid 10 10)'),encoding='utf-8');self.assertEqual(metrics(read(self.board))['status'],'UNKNOWN');self.assertIsNone(metrics(read(self.board))['track_length_mm'])
    def test_cli_headless_no_native(self):
        out=self.root/'result.json';r=subprocess.run([sys.executable,str(ROOT/'scripts/quality.py'),str(self.board),'--backend','headless','-o',str(out)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(out.read_text(encoding='utf-8'))['vias'],1)
    def test_extractor_schema_not_router_input(self):
        out=self.root/'geom.json';r=subprocess.run([sys.executable,str(ROOT/'scripts/extract_board.py'),str(self.board),'--backend','headless','-o',str(out)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertNotIn(json.loads(out.read_text(encoding='utf-8'))['schema'],('kicad-geometry-v2.6','kicad-routing-input-v2.6'))
    def test_report_no_overwrite(self):
        with self.assertRaises(ValueError):skillctl.emit({},self.board,self.root,(self.board,))
        p=self.root/'review'/'out.json';skillctl.emit({},p,self.root)
        with self.assertRaises(FileExistsError):skillctl.emit({},p,self.root)

class Policy37(unittest.TestCase):
    def test_rule_coverage(self):
        rules=lifecycle.policy();self.assertEqual(len(rules),136);self.assertTrue(all(lifecycle.phase(r,5)=='RELEASE' for r in rules.values()));self.assertTrue(all(lifecycle.phase(r,1) for r in rules.values()));self.assertTrue(all(r['verification_stages']==[1] for r in rules.values() if r['carry_forward']))
    def test_stage_reduction(self):
        p=old.fixture();self.assertLess(len(lifecycle.template(p,2)),len(gate.decision_template(p)));self.assertEqual(len(lifecycle.template(p,5)),len(gate.decision_template(p)))
    def test_stage_policy(self):self.assertEqual(len(skillctl.stage_policy()),5)
    def test_context_no_inventory(self):
        with tempfile.TemporaryDirectory() as td:
            txt=skillctl.context(Path(td),3);self.assertIn('Inventory missing',txt);self.assertIn('No IF rule exclusion',txt)
    def test_compiler_unknown_major_blocked(self):
        from constraint_compiler.compiler import compile_profile
        with self.assertRaisesRegex(ValueError,'8/9/10'):compile_profile({'kicad_major':11})
    def test_policy_tampering(self):
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'policy.json';d=json.loads(lifecycle.POLICY.read_text(encoding='utf-8'));d['rules'].pop(next(iter(d['rules'])));f.write_text(json.dumps(d),encoding='utf-8')
            with patch.object(lifecycle,'POLICY',f),self.assertRaises(ValueError):lifecycle.policy()

class Gate37(unittest.TestCase):
    def setUp(self):
        old.Gate36.setUp(self);self.data['schema']=lifecycle.SCHEMA;workflow.write(self.root,self.data)
        a=self.p['interfaces'][0];a['family']='spi';a['variant']=peripheral.registry()['spi']['variants'][0];a['pins']={'1':'SCK','2':'MOSI'};self.p['devices']['U1']['pins']={'1':['SCK'],'2':['MOSI']}
    rec=old.Gate36.rec;native=old.Gate36.native;stage=old.Gate36.stage
    def make_bundle(self,n,design=None):
        n=int(n);p=old.Gate36.make_bundle(self,n,design);d=old.read(p);d['lifecycle_v37']=lifecycle.policy_stamp()
        rows=lifecycle.template(self.p,n)
        for r in rows:r.update(decision='ACCEPTED',rationale='Synthetic fixture',evidence=['notes.txt'])
        if n==5:
            se=self.data['stages']['1']['evidence'];origin=self.root/se['engineering_gate']['path'];od=old.read(origin);prev={lifecycle.origin_key(r):r for r in od['peripheral_v36']['decisions']}
            for i,r in enumerate(rows):
                if r['interface']!='CONSTRAINT' and lifecycle.policy()[r['rule']]['carry_forward']:
                    rows[i]=lifecycle.carry_row(prev[lifecycle.origin_key(r)],origin,self.data['source_tree']['sha256'],gate.digest(self.p))
        d['peripheral_v36']['decisions']=rows;p.write_text(json.dumps(d),encoding='utf-8');return p
    def test_signed_five_stages_with_carry(self):
        for n in range(1,6):self.stage(n);self.assertTrue(workflow.approved(self.root,self.data,n)[0],workflow.approved(self.root,self.data,n))
        e=self.data['stages']['5']['evidence']['engineering_gate'];d=old.read(self.root/e['path']);self.assertTrue(any(r['decision']=='CARRIED_FORWARD' for r in d['peripheral_v36']['decisions']))
    def test_wrong_phase(self):
        p=self.make_bundle(1);d=old.read(p);d['peripheral_v36']['decisions'][0]['phase']='RELEASE';p.write_text(json.dumps(d),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'phase'):lifecycle.validate(p,1,self.sch)
    def test_missing_rule(self):
        p=self.make_bundle(1);d=old.read(p);d['peripheral_v36']['decisions'].pop();p.write_text(json.dumps(d),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'Incomplete'):lifecycle.validate(p,1,self.sch)
    def test_invalidated_origin(self):
        self.stage(1);self.sch.write_text('(kicad_sch changed)',encoding='utf-8');self.assertFalse(workflow.approved(self.root,self.data,1)[0])
        p=self.make_bundle(2)
        with self.assertRaisesRegex(ValueError,'signed Stage 1'):workflow.verify_peripheral_stage(self.root,self.data,2,p,self.board)
    def test_changed_intent(self):
        self.stage(1);self.p['interfaces'][0]['topology']='changed';p=self.make_bundle(2)
        with self.assertRaisesRegex(ValueError,'changed since Stage 1'):workflow.verify_peripheral_stage(self.root,self.data,2,p,self.board)
    def test_missing_origin_carry_rejected(self):
        self.stage(1);p=self.make_bundle(5)
        with self.assertRaisesRegex(ValueError,'authenticated'):lifecycle.validate(p,5,self.board)
    def test_tampered_origin_hash_rejected(self):
        self.stage(1);p=self.make_bundle(5);d=old.read(p);r=next(r for r in d['peripheral_v36']['decisions'] if r['decision']=='CARRIED_FORWARD');r['origin']['bundle_sha256']='0'*64;p.write_text(json.dumps(d),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'tampered'):workflow.verify_peripheral_stage(self.root,self.data,5,p,self.board)
    def test_policy_change_breaks_signature_gate(self):
        self.stage(1);f=self.root/'policy.json';f.write_bytes(lifecycle.POLICY.read_bytes()+b' ')
        with patch.object(lifecycle,'POLICY',f):self.assertFalse(workflow.approved(self.root,self.data,1)[0])
    def test_migration_no_copy_approval(self):
        self.data['schema']=gate.SCHEMA;workflow.write(self.root,self.data);raw=(self.root/'.pcb-agent-gates.json').read_bytes();workflow.upgrade_v37(self.root)
        self.assertEqual((self.root/'.pcb-agent-evidence/pre-v37-manifest.json').read_bytes(),raw);self.assertEqual(workflow.read(self.root)['schema'],lifecycle.SCHEMA);self.assertFalse(any(s['approval'] for s in workflow.read(self.root)['stages'].values()))
    def test_external_schema_guard(self):
        self.data['schema']=gate.SCHEMA;workflow.write(self.root,self.data)
        with patch.dict(os.environ,{'PCB_AGENT_REQUIRE_V37':'1'}),self.assertRaises(ValueError):workflow.read(self.root)
    def test_ledger_cli_draft(self):
        self.stage(1);f=self.root/'peripheral.json';f.write_text(json.dumps(self.p),encoding='utf-8');r=skillctl.ledger(self.root,5,f,True);self.assertGreater(r['carried'],0);self.assertTrue(r['status'].startswith('DRAFT'))

if __name__=='__main__':unittest.main()
