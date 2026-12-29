import unittest,sys,pathlib,copy
ROOT=pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'peripheral_interfaces'))
import peripheral as p, calculators as c
class Tests(unittest.TestCase):
    def sample(self): return p.load(ROOT/'examples/peripheral_v36/project.json')
    def test_registry(self): self.assertEqual(p.lint()['families'],25)
    def test_never_pass(self): self.assertEqual(p.review(self.sample())['status'],'REQUIRES_EXPERT_REVIEW')
    def test_pin_conflict(self):
        x=self.sample(); y=copy.deepcopy(x['interfaces'][0]); y['id']='BUS2'; x['interfaces'].append(y); self.assertEqual(p.review(x)['status'],'BLOCKER')
    def test_bad_function(self):
        x=self.sample(); x['interfaces'][0]['pins']['P1']='BAD'; self.assertEqual(p.review(x)['status'],'BLOCKER')
    def test_bounds(self):
        x=self.sample(); x['interfaces'][0]['constraints'].append(dict(net='SDA',metric='rise_time',unit='ns',min=301,source='demo')); self.assertEqual(p.review(x)['status'],'BLOCKER')
    def test_unknown(self):
        x=self.sample(); x['interfaces'][0]['variant']='unknown'; self.assertEqual(p.review(x)['findings'][0]['status'],'UNKNOWN')
    def test_no_source(self):
        x=self.sample(); x['sources']={}; self.assertFalse(p.review(x)['constraints'])
    def test_units(self):
        x=self.sample(); x['interfaces'][0]['constraints'].append(dict(net='SDA',metric='rise_time',unit='ps',max=300000,source='demo')); self.assertEqual(p.review(x)['status'],'BLOCKER')
    def test_i2c(self): self.assertAlmostEqual(c.i2c(3.3,.4,3,200,300)['max_ohm'],1770.33,places=1)
    def test_i2c_infeasible(self): self.assertFalse(c.i2c(3.3,.4,3,1000,120)['feasible'])
    def test_invalid(self):
        with self.assertRaises(ValueError): c.delay(-1,4)
    def test_delay_inverse(self): self.assertAlmostEqual(c.skew(c.delay(10,4)['delay_ps'],4)['max_delta_mm'],10)
    def test_pdn(self): self.assertAlmostEqual(c.pdn(.05,2)['target_ohm'],.025)
    def test_margin(self): self.assertEqual(c.margin(10,[4,7])['margin_ns'],-1)
if __name__=='__main__': unittest.main()
