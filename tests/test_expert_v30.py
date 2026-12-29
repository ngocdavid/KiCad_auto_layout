import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'algorithms'))
sys.path.insert(0,str(ROOT/'scripts'))
from expert_rule_engine import load_catalog,evaluate
from expert_rank import rank
from expert_compare import compare

class ExpertV30(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=load_catalog(ROOT/'expert_rules/catalog.json')
        cls.base=json.loads((ROOT/'examples/placement_courtyard_sample.json').read_text(encoding='utf-8'))
        cls.meta=json.loads((ROOT/'examples/expert_metadata.json').read_text(encoding='utf-8'))
    def find(self,r,k):return next(f for f in r['findings'] if f['id']==k)
    def test_catalog(self):
        self.assertGreaterEqual(len(self.catalog['rules']),50)
        self.assertEqual(len(set(r['id'] for r in self.catalog['rules'])),len(self.catalog['rules']))
    def test_no_fake_electrical_pass(self):
        r=evaluate(self.base,self.catalog,self.meta)
        self.assertEqual(self.find(r,'EMI_01')['status'],'REQUIRES_EXPERT_REVIEW')
        self.assertFalse(r['release_approved'])
    def test_unknown_without_reviewed_metadata(self):
        r=evaluate(self.base,self.catalog)
        self.assertEqual(self.find(r,'DECOUPLE_02')['status'],'UNKNOWN')
        self.assertEqual(self.find(r,'FUNCTION_01')['status'],'UNKNOWN')
    def test_overlap(self):
        b=copy.deepcopy(self.base)
        b['footprints'][1]['x']=16;b['footprints'][1]['y']=18
        r=evaluate(b,self.catalog,self.meta)
        self.assertEqual(self.find(r,'DFM_01')['status'],'REVIEW')
        self.assertTrue(self.find(r,'DFM_01')['findings'])
    def test_edge(self):
        b=copy.deepcopy(self.base);b['footprints'][1]['x']=61
        r=evaluate(b,self.catalog,self.meta)
        self.assertEqual(self.find(r,'DFM_02')['status'],'REVIEW')
    def test_pad_distance(self):
        b=copy.deepcopy(self.base)
        r=evaluate(b,self.catalog,self.meta)
        self.assertEqual(self.find(r,'DECOUPLE_02')['status'],'PASS')
        meta=copy.deepcopy(self.meta);meta['critical_pairs'][0]['max_mm']=1
        r=evaluate(b,self.catalog,meta)
        self.assertEqual(self.find(r,'DECOUPLE_02')['status'],'REVIEW')
    def test_empty_geometry_does_not_pass(self):
        r=evaluate({'footprints':[]},self.catalog)
        self.assertEqual(self.find(r,'DFM_01')['status'],'UNKNOWN')
        self.assertEqual(self.find(r,'DFM_02')['status'],'UNKNOWN')
    def test_empty_routing_does_not_pass(self):
        r=evaluate(self.base,self.catalog,self.meta,{'nets':[]})
        self.assertEqual(self.find(r,'ROUTE_02')['status'],'UNKNOWN')
        self.assertEqual(self.find(r,'ROUTE_03')['status'],'UNKNOWN')
    def test_no_data_routing_unknown(self):
        r=evaluate(self.base,self.catalog,self.meta)
        self.assertEqual(self.find(r,'ROUTE_01')['status'],'UNKNOWN')
    def test_routing_quality(self):
        routing=json.loads((ROOT/'examples/expert_route_metrics.json').read_text(encoding='utf-8'))
        r=evaluate(self.base,self.catalog,self.meta,routing)
        self.assertEqual(self.find(r,'ROUTE_01')['status'],'REVIEW')
        self.assertEqual(self.find(r,'ROUTE_02')['status'],'REVIEW')
        self.assertEqual(self.find(r,'ROUTE_03')['status'],'REVIEW')
    def test_routing_no_fake_bounds(self):
        r=evaluate(self.base,self.catalog,self.meta,{'nets':[{'name':'N','trace_length_mm':5}]})
        self.assertEqual(self.find(r,'ROUTE_01')['status'],'UNKNOWN')
    def test_baseline_hard_regression(self):
        c=copy.deepcopy(self.base);c['footprints'][1]['x']=16;c['footprints'][1]['y']=18
        r=rank(self.base,[('overlap',c)],self.catalog,self.meta)
        self.assertIn('DFM_01',r['ranked'][0]['regressed_hard_rules'])
        self.assertIsNone(r['selected_for_automatic_application'])
    def test_compare_regression(self):
        b=evaluate(self.base,self.catalog,self.meta)
        broken=copy.deepcopy(self.base);broken['footprints'][1]['x']=16;broken['footprints'][1]['y']=18
        a=evaluate(broken,self.catalog,self.meta)
        result=compare(b,a)
        self.assertIn('DFM_01',result['regressed_rules'])
        self.assertFalse(result['auto_accept'])
    def test_source_hash(self):
        src=ROOT/'examples/placement_courtyard_sample.json'
        r=evaluate(self.base,self.catalog,self.meta,source_path=src)
        self.assertEqual(len(r['source_sha256']),64)
    def test_bad_rule_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'bad.json'
            f.write_text(json.dumps({'rules':[{'id':'x','mode':'auto','metric':'magic','priority':'hard','why':'x','action':'x','verification':'x'}]}), encoding='utf-8')
            with self.assertRaises(ValueError):load_catalog(f)
    def test_does_not_mutate_board(self):
        orig=copy.deepcopy(self.base)
        evaluate(self.base,self.catalog,self.meta)
        self.assertEqual(orig,self.base)

if __name__=='__main__':unittest.main()
