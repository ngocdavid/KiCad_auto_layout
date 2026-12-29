import json,tempfile,unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'algorithms'));sys.path.insert(0,str(ROOT/'scripts'))
from placement_geometry import rect,legal,pad_hpwl,rotate
from placement_courtyard import optimize,evaluate_candidate
from netlist_audit import audit
from schematic_pcb_parity import compare

class TestPlacementCourtyard(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.data=json.loads((ROOT/'examples/placement_courtyard_sample.json').read_text(encoding='utf-8'));cls.cfg=json.loads((ROOT/'config/placement_courtyard.json').read_text(encoding='utf-8'))
 def test_offset_courtyard(self):
  f={'ref':'X','x':10,'y':20,'rotation':0,'reference_rotation':0,'local_courtyard':[-2,-1,4,3]};self.assertEqual(rect(f),[8,19,14,23])
 def test_courtyard_rotates(self):
  f={'ref':'X','x':10,'y':20,'rotation':90,'reference_rotation':0,'local_courtyard':[-2,-1,4,3]};self.assertEqual([round(q,5) for q in rect(f)],[7,18,11,24])
 def test_courtyard_collision(self):
  fs=[dict(self.data['footprints'][0]),dict(self.data['footprints'][1])];fs[1]['x']=18;fs[1]['y']=18;self.assertTrue(any(x.startswith('courtyard_overlap') for x in legal(fs,self.data['board'],self.cfg)))
 def test_board_edge(self):
  fs=[dict(self.data['footprints'][0])];fs[0]['x']=0;self.assertIn('board_edge:U1',legal(fs,self.data['board'],self.cfg))
 def test_keepout(self):
  cfg=dict(self.cfg);cfg['placement_keepout_rects']=[[37,18,42,24]];self.assertIn('keepout:R1',legal(self.data['footprints'],self.data['board'],cfg))
 def test_pad_hpwl(self):self.assertEqual(pad_hpwl(self.data['footprints'],self.data['nets']),26.5)
 def test_no_side_conflict(self):
  a=dict(self.data['footprints'][1]);b=dict(a);b['ref']='R2';b['side']='B';self.assertFalse(legal([a,b],self.data['board'],self.cfg))
 def test_lock_preserved(self):
  r=optimize(self.data,self.cfg,2,80);u=next(x for x in r['footprints'] if x['ref']=='U1');self.assertEqual((u['x'],u['y']),(16,18));self.assertGreaterEqual(r['selection']['valid_candidates'],1)
 def test_missing_courtyard_fails_closed(self):
  data=json.loads(json.dumps(self.data));del data['footprints'][0]['local_courtyard']
  with self.assertRaises(ValueError):optimize(data,self.cfg,1,5)
 def test_netlist_and_parity(self):
  xml='''<export><components><comp ref="U1"><value>IC</value><footprint>Pkg:IC</footprint></comp><comp ref="R1"><value>1k</value><footprint>Res:R</footprint></comp><comp ref="C1"><value>1u</value><footprint>Cap:C</footprint></comp></components><nets><net code="1" name="SIG"><node ref="U1" pin="1"/><node ref="R1" pin="1"/></net></nets></export>'''
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'x.xml').write_text(xml, encoding='utf-8');(root/'b.json').write_text(json.dumps(self.data), encoding='utf-8')
   a=audit(root/'x.xml');self.assertTrue(a['passed']);p=compare(root/'x.xml',root/'b.json');self.assertTrue(p['passed'])
   bad=json.loads(json.dumps(self.data));bad['nets'][0]['pins']=[['U1','1'],['C1','1']];(root/'b.json').write_text(json.dumps(bad), encoding='utf-8');self.assertFalse(compare(root/'x.xml',root/'b.json')['passed'])
 def test_netlist_missing_fp(self):
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'x.xml';f.write_text('<export><components><comp ref="U1"><value>IC</value></comp></components><nets/></export>', encoding='utf-8');a=audit(f);self.assertFalse(a['passed'])

if __name__=='__main__':unittest.main()
