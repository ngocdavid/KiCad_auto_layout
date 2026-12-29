import json,sys,tempfile,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from board_model import read,geometry
from board_model.compare import compare
from evidence_engine.review import draft,dependency_manifest,dependency_status
from scripts import skillctl,compiler_fixtures_v37 as fixtures,native_qualification_v37 as qualify
from rule_engine.registry import ids
from peripheral_interfaces import gate
import test_peripheral_gate_v36 as old
import test_v37 as rc

class Completion(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def board(self,name,text):
        p=self.root/name;p.write_text(text,encoding='utf-8');return p
    def raw(self):
        return fixtures.board('track_width',False)
    def test_compare_identical(self):
        a=self.board('a.kicad_pcb',self.raw());b=self.board('b.kicad_pcb',self.raw());r=compare(a,b);self.assertIsNone(r['earliest_possible_pcb_stage']);self.assertEqual(r['status'],'REVIEW_REQUIRED')
    def test_compare_track_modified(self):
        a=self.board('a.kicad_pcb',self.raw());b=self.board('b.kicad_pcb',self.raw().replace('(width 0.4)','(width 0.5)'));r=compare(a,b);self.assertEqual(r['earliest_possible_pcb_stage'],3);self.assertEqual(r['changed_nets'],['N']);self.assertEqual(len(r['modified']),1)
    def test_compare_locked(self):
        raw=self.raw().replace('(segment ','(segment locked ');a=self.board('a.kicad_pcb',raw);b=self.board('b.kicad_pcb',raw.replace('(width 0.4)','(width 0.5)'));self.assertEqual(compare(a,b)['status'],'BLOCKED_LOCKED_CHANGE')
    def test_compare_fixed(self):
        a=self.board('a.kicad_pcb',self.raw());b=self.board('b.kicad_pcb',self.raw().replace('(end 20 20)','(end 21 20)'));self.assertEqual(compare(a,b)['earliest_possible_pcb_stage'],2)
    def test_raw_zone(self):
        raw=self.raw().rstrip()[:-1]+' (zone (net 1) (layer "F.Cu") (polygon (pts (xy 0 0) (xy 1 0) (xy 1 1)))))';p=self.board('a.kicad_pcb',raw);g=geometry(read(p));self.assertEqual(g['zone_records'][0]['fill_freshness'],'UNKNOWN');self.assertFalse(g['routing_input_allowed'])
    def test_full_ledger(self):
        p=old.fixture();r=draft(p,5);self.assertEqual(len(r['unified_rules']),321);self.assertEqual(len(r['conflicts']),25);self.assertEqual(len(r['peripheral']),len(gate.decision_template(p)));self.assertTrue(all(x['decision']=='UNKNOWN' and not x['evidence'] for x in r['unified_rules']))
    def test_draft_artifact_not_accepted(self):
        f=self.board('report.json','{}');r=draft(old.fixture(),1,{'report':f});self.assertEqual(len(r['artifact_inventory']),1);self.assertTrue(all(not x['evidence'] for x in r['unified_rules']))
    def test_dependency_changes(self):
        f=self.board('datasheet.txt','v1');m=dependency_manifest({'datasheet':f});self.assertEqual(dependency_status(m)['status'],'DECLARED_BYTES_UNCHANGED');f.write_text('v2',encoding='utf-8');self.assertEqual(dependency_status(m)['changed'],['datasheet']);f.unlink();self.assertEqual(dependency_status(m)['status'],'STALE')
    def test_dependency_tamper(self):
        f=self.board('data.txt','v1');m=dependency_manifest({'x':f});m['members']['x']['sha256']='0'*64
        with self.assertRaises(ValueError):dependency_status(m)
    def test_context_full_rules(self):
        text=skillctl.context(self.root,1,include_rules=True);self.assertIn('Inherited criteria',text);self.assertIn('Technical references',text);self.assertTrue(all(i in text for i in ids(1)))
    def test_native_fixture_generation(self):
        out=self.root/'fixtures';m=fixtures.generate(out);self.assertEqual(len(m['cases']),12);self.assertEqual(len(qualify.fixtures(out/'manifest.json',True)),12)
        with self.assertRaises(ValueError):qualify.fixtures(out/'manifest.json')
        for r in m['cases']:self.assertEqual(read(out/r['board'])['backend'],'sexpr')
    def test_native_report_marker_required(self):
        c={'violation_type':'track_width','rule_marker':'FAB_track_width','polarity':'negative'};self.assertFalse(qualify.check_report({'violations':[{'type':'track_width','description':'other'}],'unconnected_items':[]},c)['control_matches']);self.assertTrue(qualify.check_report({'violations':[{'type':'track_width','description':'FAB_track_width'}],'unconnected_items':[]},c)['control_matches'])
    def test_qualification_missing_native(self):
        out=self.root/'fixtures';fixtures.generate(out)
        with patch.object(qualify.shutil,'which',return_value=None):self.assertEqual(qualify.run(out/'manifest.json',partial=True)['status'],'NOT_TESTED')
    def test_read_only_cli_compare(self):
        a=self.board('a.kicad_pcb',self.raw());b=self.board('b.kicad_pcb',self.raw());out=self.root/'review'/'compare.json';r=subprocess.run([sys.executable,str(ROOT/'scripts/skillctl.py'),'--project',str(self.root),'compare',str(a),str(b),'-o',str(out)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(out.read_text(encoding='utf-8'))['status'],'REVIEW_REQUIRED')
    def test_metrics_no_overwrite(self):
        a=self.board('a.kicad_pcb',self.raw());o=self.board('out.json','keep');r=subprocess.run([sys.executable,str(ROOT/'scripts/quality.py'),str(a),'-o',str(o)],capture_output=True,text=True);self.assertNotEqual(r.returncode,0);self.assertEqual(o.read_text(encoding='utf-8'),'keep')
    def test_explicit_evidence_mapping(self):
        f=self.board('report.json','{}');i=sorted(ids(1))[0];r=draft(old.fixture(),1,{'report':f},{i:['report']});row=next(x for x in r['unified_rules'] if x['id']==i);self.assertEqual(row['suggested_artifacts'][0]['id'],'report');self.assertEqual(row['decision'],'UNKNOWN');self.assertEqual(row['evidence'],[])
        with self.assertRaises(ValueError):draft(old.fixture(),1,{'report':f},{'MISSING':['report']})
    def test_mapping_missing_artifact(self):
        with self.assertRaises(ValueError):draft(old.fixture(),1,{}, {sorted(ids(1))[0]:['absent']})

class SignedCompletion(unittest.TestCase):
    def setUp(self):rc.Gate37.setUp(self)
    rec=rc.Gate37.rec;native=rc.Gate37.native;stage=rc.Gate37.stage;make_bundle=rc.Gate37.make_bundle
    def test_changed_current_carry_evidence(self):
        from scripts import workflow
        self.stage(1);p=self.make_bundle(5);d=old.read(p);f=p.parent/'notes.txt';f.write_text('different current evidence',encoding='utf-8');d['files_sha256']['notes.txt']=gate.sha(f);p.write_text(json.dumps(d),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'current source evidence'):workflow.verify_peripheral_stage(self.root,self.data,5,p,self.board)
    def test_reapprove_rc1_archive(self):
        import workflow
        self.stage(1);path=self.root/'.pcb-agent-gates.json';raw=path.read_bytes();archive=workflow.reapprove_v37(self.root);self.assertEqual(archive.read_bytes(),raw);self.assertTrue(all(x['approval'] is None for x in workflow.read(self.root)['stages'].values()));self.assertTrue(self.sch.exists())
        with self.assertRaises(FileExistsError):workflow.reapprove_v37(self.root)
if __name__=='__main__':unittest.main()
