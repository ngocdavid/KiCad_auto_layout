import json,sys,tempfile,unittest,subprocess,os
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
import compiler_advanced_v37 as advanced
import native_release_v37 as release
import native_qualification_v37 as qualification
from board_model import read,metrics
from constraint_compiler.compiler import compile_profile

class NativeRelease(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
    def generate(self):
        p=self.root/'fixtures';m=advanced.generate(p);return p,m
    def test_complete_pairs(self):
        p,m=self.generate();self.assertEqual(len(m['cases']),26);self.assertEqual(len(qualification.fixtures(p/'manifest.json')),26)
        for c,files in qualification.fixtures(p/'manifest.json'):
            self.assertEqual(metrics(read(files['board']))['status'],'READ_VALIDATED')
            if c['feature'] in advanced.FEATURES:self.assertGreaterEqual(len(read(files['board'])['pad_records']),2)
    def test_pair_project_and_profile_identity(self):
        p,m=self.generate()
        for f in qualification.REQUIRED:
            a,b=(p/(f+'_'+k) for k in ('positive','negative'))
            for name in ('fixture.kicad_pro','profile.json','candidate.kicad_dru'):self.assertEqual((a/name).read_bytes(),(b/name).read_bytes())
            self.assertNotEqual((a/'fixture.kicad_pcb').read_bytes(),(b/'fixture.kicad_pcb').read_bytes())
    def test_length_and_via_geometry(self):
        p,m=self.generate()
        def metric(f,k):return metrics(read(p/(f+'_'+k)/'fixture.kicad_pcb'))
        self.assertEqual(metric('length','positive')['track_length_mm'],8)
        self.assertEqual(metric('length','negative')['track_length_mm'],18)
        self.assertEqual(metric('via_count','positive')['vias'],1)
        self.assertEqual(metric('via_count','negative')['vias'],2)
    def test_scope_witness(self):
        p,m=self.generate()
        for f in ('netclass_scope','layer_scope'):
            r=read(p/(f+'_positive')/'fixture.kicad_pcb');tracks=[v for v in r['objects'].values() if v['kind']=='segment'];self.assertEqual(len(tracks),2)
            self.assertIn("A.hasNetclass('TEST')",(p/(f+'_positive')/'candidate.kicad_dru').read_text(encoding='utf-8'))
            if f=='layer_scope':self.assertIn("A.Layer == 'F.Cu'",(p/(f+'_positive')/'candidate.kicad_dru').read_text(encoding='utf-8'))
    def test_all_generated_rules_use_compiler(self):
        p,m=self.generate()
        for c,paths in qualification.fixtures(p/'manifest.json'):
            text,_=compile_profile(qualification.load(paths['profile']));self.assertIn(c['rule_marker'],text)
            self.assertEqual(text,(paths['board'].parent/'candidate.kicad_dru').read_text(encoding='utf-8'))
    def test_strict_marker_only_in_diagnostic(self):
        case={'feature':'length','polarity':'negative','violation_type':'length_out_of_range','rule_marker':'PROJECT_000_length'}
        row={'status':'CONTROL_MATCH','exit':5,'raw_drc':{'violations':[{'type':case['violation_type'],'description':'unrelated','severity':'error','items':[{'description':case['rule_marker']}]}],'unconnected_items':[]}}
        self.assertFalse(release.strict_control(row,case)[0]);row['raw_drc']['violations'][0]['description']='rule '+case['rule_marker'];self.assertTrue(release.strict_control(row,case)[0]);row['raw_drc']['violations'][0]['excluded']=True;self.assertFalse(release.strict_control(row,case)[0])
    def test_strict_connectivity(self):
        case={'feature':'length','polarity':'positive','violation_type':'length_out_of_range','rule_marker':'PROJECT_000_length'}
        row={'status':'CONTROL_MATCH','exit':0,'raw_drc':{'violations':[],'unconnected_items':[{}]}};self.assertFalse(release.strict_control(row,case)[0]);row['raw_drc']['unconnected_items']=[];self.assertTrue(release.strict_control(row,case)[0])
    def test_missing_cli_blocks(self):
        r=release.qualify(str(self.root/'missing-cli'));self.assertEqual(r['status'],'NOT_TESTED');self.assertEqual(len(r['read_checks']),26);self.assertEqual(r['controls_matched'],0);self.assertTrue(r['input_integrity'])
    def fake_native(self,manifest,cli,partial=False):
        rows=[];m=qualification.load(manifest)
        for c,p in qualification.fixtures(manifest):
            neg=c['polarity']=='negative';raw={'violations':[{'type':c['violation_type'],'description':c['rule_marker'],'severity':'error'}] if neg else [],'unconnected_items':[]}
            rows.append({'feature':c['feature'],'polarity':c['polarity'],'status':'CONTROL_MATCH','exit':5 if neg else 0,'raw_drc':raw,'source_sha256':{k:release.sha(v) for k,v in p.items()},'candidate_dru_sha256':release.sha(p['board'].parent/'candidate.kicad_dru')})
        return {'status':'CONTROLS_MATCH_REVIEW_REQUIRED','version':'10.0.8 MOCK','cli_sha256':release.sha(sys.executable),'manifest_sha256':release.sha(manifest),'checks':rows}
    def test_complete_mock_requires_human_review(self):
        with patch.object(release.qualification,'run',side_effect=self.fake_native):r=release.qualify(sys.executable)
        self.assertEqual(r['status'],'READY_FOR_HUMAN_NATIVE_REVIEW');self.assertEqual(r['controls_matched'],26);self.assertEqual(r['compiler_10'],'CANDIDATE_ENABLED_NATIVE_PROJECT_VALIDATION_REQUIRED')
    def test_tampered_mock_hash_blocks(self):
        def fake(*args,**kwargs):
            r=self.fake_native(*args,**kwargs);r['checks'][0]['candidate_dru_sha256']='0'*64;return r
        with patch.object(release.qualification,'run',side_effect=fake):r=release.qualify(sys.executable)
        self.assertEqual(r['status'],'BLOCKED');self.assertEqual(r['controls_matched'],25)
    def test_partial_mock_blocks(self):
        def fake(*args,**kwargs):
            r=self.fake_native(*args,**kwargs);r['checks'].pop();return r
        with patch.object(release.qualification,'run',side_effect=fake):r=release.qualify(sys.executable)
        self.assertEqual(r['status'],'BLOCKED')
    def test_qualified_compiler_syntax_identical(self):
        _,_,profile=advanced.make('skew',False);old,_=compile_profile(profile);profile['kicad_major']=10
        new,report=compile_profile(profile);self.assertEqual(old,new);self.assertEqual(report['status'],'CANDIDATE_UNVALIDATED')
    def test_safe_path_report_no_overwrite(self):
        out=self.root/'new'/'report.json';cmd=[sys.executable,*(['-P'] if sys.version_info>=(3,11) else []),str(ROOT/'scripts/native_release_v37.py'),'--kicad-cli',str(self.root/'missing'),'-o',str(out)]
        env=dict(os.environ,PYTHONSAFEPATH='1');env.pop('PYTHONPATH',None)
        p=subprocess.run(cmd,cwd=self.root,env=env,capture_output=True,timeout=30);self.assertEqual(p.returncode,2,p.stderr);raw=out.read_bytes();self.assertEqual(json.loads(raw)['status'],'NOT_TESTED');self.assertTrue(raw.endswith(b'\n'))
        p=subprocess.run(cmd,cwd=self.root,env=env,capture_output=True,timeout=30);self.assertNotEqual(p.returncode,0);self.assertEqual(out.read_bytes(),raw)
