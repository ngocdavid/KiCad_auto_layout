import copy,json,unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from constraint_compiler.compiler import compile_profile,screen,classify
class Multilayer(unittest.TestCase):
 def profile(self):
  d=json.loads((ROOT/'examples/constraint_profile_v32.json').read_text(encoding='utf-8'));d['stackup']['reviewed']=d['manufacturer']['reviewed']=True;d['rules'][0]['reviewed']=True;return d
 def test_candidate(self):
  t,r=compile_profile(self.profile());self.assertIn('A.hasNetclass',t);self.assertNotIn('(priority',t);self.assertEqual(r['status'],'CANDIDATE_UNVALIDATED')
 def test_8(self):
  d=self.profile();d['kicad_major']=8;self.assertIn('A.NetClass',compile_profile(d)[0])
 def test_unreviewed(self):
  d=self.profile();d['manufacturer']['reviewed']=False
  with self.assertRaises(ValueError):compile_profile(d)
 def test_floor(self):
  d=self.profile();d['rules'][0]['limits']['min']=.09
  with self.assertRaises(ValueError):compile_profile(d)
 def test_overlap(self):
  d=self.profile();r=copy.deepcopy(d['rules'][0]);r.pop('layer');d['rules'].append(r)
  with self.assertRaises(ValueError):compile_profile(d)
 def test_bad_layer(self):
  d=self.profile();d['rules'][0]['layer']='In5.Cu'
  with self.assertRaises(ValueError):compile_profile(d)
 def test_invalid_number(self):
  d=self.profile();d['manufacturer']['minimums']['clearance']=float('nan')
  with self.assertRaises(ValueError):compile_profile(d)
 def test_injection(self):
  d=self.profile();d['rules'][0]['netclass']='X\"'
  with self.assertRaises(ValueError):compile_profile(d)
 def test_skew(self):
  d=self.profile();r=d['rules'][0];r.pop('layer');r.update(constraint='skew',limits={'max':.1},within_diff_pairs=True);self.assertIn('(within_diff_pairs)',compile_profile(d)[0]);d['kicad_major']=8
  with self.assertRaises(ValueError):compile_profile(d)
 def test_screen(self):
  self.assertAlmostEqual(screen(1,4,50)['critical_length_mm'],24.9827048);self.assertEqual(classify('CLK_TEST'),'CLOCK_REVIEW')
 def test_catalog(self):
  d=json.loads((ROOT/'expert_rules/multilayer_catalog.json').read_text(encoding='utf-8'));self.assertEqual(len(d['groups']),28);self.assertEqual(len(d['rules']),140);self.assertEqual(len({r['id'] for r in d['rules']}),140);self.assertTrue(all(r['status_without_evidence']=='UNKNOWN' for r in d['rules']))
