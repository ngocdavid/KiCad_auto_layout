import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'algorithms'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from grid_router_core import Rule,route,segment_intersects_rect,segment_segment_distance,collide
from route_core import run

def input_doc(board,nets,**kw):
 return {'schema':'kicad-routing-input-v2.6','target':'GENERIC_LOW_RISK',
         'generic_risk_reviewed':True,'board':{**board,'outline_kind':'RECTANGLE_VERIFIED',
         'geometry_status':'REVIEWED_CONSERVATIVE','has_unmodeled_zones':False,
         'has_unmodeled_keepouts':False},'nets':nets,**kw}


class RouterTests(unittest.TestCase):
 def setUp(self):
  self.b={'bounds':[0,0,10,10],'layers':['F.Cu'],'obstacles':[]}
  self.n={'name':'N1','start':{'x':1,'y':1,'layer':'F.Cu'},'end':{'x':7,'y':7,'layer':'F.Cu'}}
 def test_empty_diagonal(self):
  d=route(self.b,self.n,Rule(grid=1))
  self.assertEqual(d['status'],'CANDIDATE_ONLY');self.assertEqual(len(d['segments']),1)
  self.assertAlmostEqual(d['metrics']['length_mm'],6*2**.5,places=5)
 def test_horizontal(self):
  self.n['end']['y']=1
  d=route(self.b,self.n,Rule(grid=1));self.assertEqual(len(d['segments']),1)
 def test_blocked_start(self):
  self.b['obstacles']=[{'type':'rect','x1':0,'y1':0,'x2':2,'y2':2}]
  d=route(self.b,self.n,Rule(grid=1));self.assertEqual(d['status'],'UNROUTABLE')
 def test_detour(self):
  self.n['end']['y']=1
  self.b['obstacles']=[{'type':'rect','x1':3,'y1':0,'x2':5,'y2':3,'layers':['F.Cu']}]
  d=route(self.b,self.n,Rule(grid=1))
  self.assertEqual(d['status'],'CANDIDATE_ONLY')
  self.assertGreater(d['metrics']['length_mm'],6)
  for s in d['segments']:
   self.assertFalse(collide((s['x1'],s['y1']),(s['x2'],s['y2']),'F.Cu',self.b['obstacles'],Rule(grid=1)))
 def test_two_layer_via(self):
  self.b['layers']=['F.Cu','B.Cu'];self.b['obstacles']=[{'type':'rect','x1':2,'y1':0,'x2':5,'y2':10,'layers':['F.Cu']}]
  self.n['end']['layer']='B.Cu'
  d=route(self.b,self.n,Rule(grid=1,via_penalty_mm=1))
  self.assertEqual(d['status'],'CANDIDATE_ONLY');self.assertGreaterEqual(len(d['vias']),1)
 def test_via_blocked_through(self):
  self.b['layers']=['F.Cu','B.Cu'];self.b['obstacles']=[{'type':'rect','x1':0,'y1':0,'x2':10,'y2':10,'layers':['B.Cu']}]
  self.n['end']['layer']='B.Cu'
  self.assertEqual(route(self.b,self.n,Rule(grid=1))['status'],'UNROUTABLE')
 def test_offgrid_reject(self):
  self.n['start']['x']=1.25
  with self.assertRaises(ValueError):route(self.b,self.n,Rule(grid=1))
 def test_congestion_sequential(self):
  n2={'name':'N2','start':{'x':1,'y':3,'layer':'F.Cu'},'end':{'x':7,'y':3,'layer':'F.Cu'}}
  d=run(input_doc(self.b,[self.n,n2],rules={'grid':1}))
  self.assertEqual(len(d['routes']),2)
 def test_protected(self):
  d=run(input_doc(self.b,[self.n],protected_nets=['N1']))
  self.assertEqual(d['routes'][0]['status'],'PROTECTED_SKIPPED')
 def test_budget(self):
  with self.assertRaises(RuntimeError):route(self.b,self.n,Rule(grid=1,max_expansions=1))
 def test_rect_intersection(self):
  self.assertTrue(segment_intersects_rect((0,0),(10,10),(3,3,5,5)))
  self.assertFalse(segment_intersects_rect((0,0),(1,1),(3,3,5,5)))
 def test_segment_intersection(self):
  self.assertEqual(segment_segment_distance((0,0),(4,4),(0,4),(4,0)),0)
 def test_unknown_rule_reject(self):
  with self.assertRaises(ValueError):run(input_doc(self.b,[self.n],rules={'not_a_rule':2}))

if __name__=='__main__':unittest.main()
