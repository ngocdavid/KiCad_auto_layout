import sys,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from native_check import make_report
class NativeReportTests(unittest.TestCase):
 def test_erc_valid(self):
  self.assertEqual(make_report('ERC','9.0',0,{'violations':[]})['status'],'PASS')
 def test_erc_violation_blocks(self):
  with self.assertRaises(ValueError):make_report('ERC','9.0',5,{'violations':[{'type':'wrong'}]})
 def test_strict_drc_unconnected_blocks(self):
  with self.assertRaises(ValueError):make_report('DRC','9.0',5,{'violations':[],'unconnected_items':[{'type':'unconnected'}]})
 def test_reviewed_baseline(self):
  un={'type':'unconnected','description':'HSE handled manually'}
  b={'violations':[],'unconnected_items':[un]}
  review={'reviewed':True,'reviewer':'engineer','remaining_unconnected':[json.dumps(un,sort_keys=True)]}
  self.assertEqual(make_report('DRC','9.0',5,b,b,review)['status'],'BASELINE_ACCEPTED')
 def test_baseline_unreviewed_blocked(self):
  b={'violations':[],'unconnected_items':[]}
  with self.assertRaises(ValueError):make_report('DRC','9.0',0,b,b,{})
if __name__=='__main__':unittest.main()
