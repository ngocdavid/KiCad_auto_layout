import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'algorithms'))
from routing_geometry import Segment,direct_merge,plan_merges,metrics

def s(id,a,b,net=1,layer=0,width=200000,locked=False):return Segment(str(id),net,layer,width,a,b,locked)
class GeometryTest(unittest.TestCase):
 def test_straight(self):
  a=s(1,(0,0),(10,0));b=s(2,(10,0),(20,0));r=direct_merge(a,b)
  self.assertEqual((r[0].a,r[0].b),((0,0),(20,0)))
 def test_no_turn(self):self.assertIsNone(direct_merge(s(1,(0,0),(10,0)),s(2,(10,0),(10,10))))
 def test_no_backtrack(self):self.assertIsNone(direct_merge(s(1,(0,0),(10,0)),s(2,(10,0),(5,0))))
 def test_no_net_mix(self):self.assertIsNone(direct_merge(s(1,(0,0),(10,0)),s(2,(10,0),(20,0),net=2)))
 def test_no_layer_mix(self):self.assertIsNone(direct_merge(s(1,(0,0),(10,0)),s(2,(10,0),(20,0),layer=1)))
 def test_no_width_mix(self):self.assertIsNone(direct_merge(s(1,(0,0),(10,0)),s(2,(10,0),(20,0),width=100000)))
 def test_locked(self):self.assertIsNone(direct_merge(s(1,(0,0),(10,0),locked=True),s(2,(10,0),(20,0))))
 def test_pad_or_via(self):self.assertEqual(plan_merges([s(1,(0,0),(10,0)),s(2,(10,0),(20,0))],[(10,0)]),[])
 def test_branch(self):self.assertEqual(plan_merges([s(1,(0,0),(10,0)),s(2,(10,0),(20,0)),s(3,(10,0),(10,10))]),[])
 def test_bend(self):self.assertEqual(metrics([s(1,(0,0),(10,0)),s(2,(10,0),(10,10))])['bends'],1)
 def test_straight_no_bend(self):self.assertEqual(metrics([s(1,(0,0),(10,0)),s(2,(10,0),(20,0))])['bends'],0)
 def test_multiple_disjoint(self):
  z=[s(1,(0,0),(10,0)),s(2,(10,0),(20,0)),s(3,(30,0),(40,0)),s(4,(40,0),(50,0))]
  self.assertEqual(len(plan_merges(z)),2)
if __name__=='__main__':unittest.main()
