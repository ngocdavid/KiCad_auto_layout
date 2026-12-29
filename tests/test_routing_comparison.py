import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from routing_compare import compare

class TestRoutingCompare(unittest.TestCase):
 def test_identical_not_improvement(self):
  a={'segments':[{'id':'1','net':1,'layer':0,'width':100,'start':[0,0],'end':[10,0]}], 'vias':[]}
  r=compare(a,a,{'vias':2});self.assertFalse(r['improved']);self.assertEqual(r['acceptance'],'REVIEW_ONLY')
 def test_shorter_improvement(self):
  a={'segments':[{'id':'1','net':1,'layer':0,'width':100,'start':[0,0],'end':[10,0]}], 'vias':[]}
  b={'segments':[{'id':'1','net':1,'layer':0,'width':100,'start':[0,0],'end':[8,0]}], 'vias':[]}
  self.assertTrue(compare(a,b,{'vias':2})['improved'])
if __name__=='__main__':unittest.main()
