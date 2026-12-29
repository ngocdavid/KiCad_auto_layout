import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from placement import legal,evaluate,optimize
class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/'examples/sample_board.json').read_text(encoding='utf-8'))
        self.cfg=json.loads((ROOT/'config/constraints.json').read_text(encoding='utf-8'))
    def test_initial_legal(self):self.assertTrue(legal(self.data['footprints'],self.data['board'],self.cfg))
    def test_locked_not_moved(self):
        r=optimize(self.data,self.cfg,2,150)
        b={f['ref']:f for f in self.data['footprints']}
        for f in r['footprints']:
            if f.get('locked'):self.assertEqual((f['x'],f['y'],f['rotation']),(b[f['ref']]['x'],b[f['ref']]['y'],b[f['ref']]['rotation']))
    def test_candidate_legal(self):self.assertTrue(legal(optimize(self.data,self.cfg,2,150)['footprints'],self.data['board'],self.cfg))
    def test_score_nonworse(self):
        baseline=evaluate(self.data['footprints'],self.data,self.cfg)[0]
        self.assertLessEqual(optimize(self.data,self.cfg,2,150)['objective'],round(baseline,3)+.001)
    def test_reproducible(self):
        a=optimize(self.data,self.cfg,2,150);b=optimize(self.data,self.cfg,2,150)
        self.assertEqual(a['footprints'],b['footprints'])
if __name__=='__main__':unittest.main()
