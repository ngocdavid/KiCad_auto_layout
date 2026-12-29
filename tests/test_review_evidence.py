import unittest,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from review_evidence import create
class TestReviewEvidence(unittest.TestCase):
 def test_generates_typed_report(self):
  with tempfile.TemporaryDirectory() as d:
   evidence=Path(d)/'datasheet.pdf';evidence.write_bytes(b'datasheet fixture')
   r=create('pinmux','engineer','datasheet',[{'id':'BOOT0','decision':'ACCEPTED','evidence':str(evidence)}])
   self.assertEqual(r['schema'],'pinmux-review-1')
 def test_rejects_empty(self):
  with self.assertRaises(ValueError):create('power_budget','engineer','datasheet',[])
 def test_rejects_placeholder_row(self):
  with self.assertRaises(ValueError):create('placement_report','engineer','source',[{'id':'J1','decision':'ACCEPTED'}])
 def test_rejects_duplicate(self):
  with self.assertRaises(ValueError):create('return_path_review','engineer','source',[{'id':'x','decision':'ACCEPTED','evidence':'a'},{'id':'x','decision':'ACCEPTED','evidence':'b'}])
