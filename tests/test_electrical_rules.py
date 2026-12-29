import sys,unittest,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'algorithms'))
sys.path.insert(0,str(ROOT/'scripts'))
from electrical_rules import review
from route import run

class ElectricalRulesTest(unittest.TestCase):
 def setUp(self):
  self.e={
   'status':'ENGINEER_REVIEWED',
   'device':{'mpn':'STM32-EXAMPLE','datasheet':'reference.pdf/rev-X'},
   'stackup':{'layers':['F.Cu','B.Cu'],'fabricator_confirmed':True,
      'reference_planes_reviewed':True,'dielectric_document':'fab-approved-rev-A'},
   'checks':{k:'REVIEWED' for k in ('power_integrity','decoupling_loops','clock_separation','emi_return_paths','connector_esd')},
   'nets':{'GPIO_A':{'kind':'gpio','return_path':'VERIFIED_CONTINUOUS','width_clearance_source':'approved netclass'},
           'HSE_IN':{'kind':'crystal','specialist_review':True}}}
 def test_pass_and_protect(self):
  x=review(self.e,['GPIO_A','HSE_IN']);self.assertEqual('PASS',x['status']);self.assertEqual(['HSE_IN'],x['protected_nets'])
 def test_unclassified(self):
  self.assertIn('Unclassified nets',str(review(self.e,['GPIO_A','HSE_IN','CLK2'])['errors']))
 def test_stackup_not_approved(self):
  self.e['stackup']['fabricator_confirmed']=False
  self.assertEqual('BLOCKED',review(self.e,['GPIO_A','HSE_IN'])['status'])
 def test_return_path_unknown(self):
  self.e['nets']['GPIO_A']['return_path']='UNVERIFIED'
  self.assertEqual('BLOCKED',review(self.e,['GPIO_A','HSE_IN'])['status'])
 def test_critical_needs_review(self):
  self.e['nets']['HSE_IN']['specialist_review']=False
  self.assertEqual('BLOCKED',review(self.e,['GPIO_A','HSE_IN'])['status'])
 def test_speed_check(self):
  self.e['nets']['GPIO_A']['kind']='spi_low_speed'
  self.assertEqual('BLOCKED',review(self.e,['GPIO_A','HSE_IN'])['status'])
  self.e['nets']['GPIO_A']['speed_reviewed']=True
  self.assertEqual('PASS',review(self.e,['GPIO_A','HSE_IN'])['status'])
 def test_profile_missing_blocks_arm(self):
  d={'schema':'kicad-routing-input-v2.6','target':'ARM_EMBEDDED',
     'board':{'bounds':[0,0,10,10],'layers':['F.Cu'],'obstacles':[],
      'outline_kind':'RECTANGLE_VERIFIED','geometry_status':'REVIEWED_CONSERVATIVE',
      'has_unmodeled_zones':False,'has_unmodeled_keepouts':False},
     'nets':[{'name':'GPIO_A','start':{'x':1,'y':5,'layer':'F.Cu'},'end':{'x':9,'y':5,'layer':'F.Cu'}}]}
  with self.assertRaisesRegex(ValueError,'electrical'):run(d,1)
 def test_profile_integration(self):
  d={'schema':'kicad-routing-input-v2.6','target':'ARM_EMBEDDED',
     'board':{'bounds':[0,0,10,10],'layers':['F.Cu'],'obstacles':[],
      'outline_kind':'RECTANGLE_VERIFIED','geometry_status':'REVIEWED_CONSERVATIVE',
      'has_unmodeled_zones':False,'has_unmodeled_keepouts':False},
     'nets':[{'name':'GPIO_A','start':{'x':1,'y':5,'layer':'F.Cu'},'end':{'x':9,'y':5,'layer':'F.Cu'}}],
     'electrical':copy.deepcopy(self.e)}
  d['electrical']['nets'].pop('HSE_IN')
  self.assertEqual('PASS',run(d,1)['electrical_review'])
 def test_field_solver(self):
  self.e['requires_controlled_impedance']=True
  self.assertEqual('BLOCKED',review(self.e,['GPIO_A','HSE_IN'])['status'])
if __name__=='__main__':unittest.main()
