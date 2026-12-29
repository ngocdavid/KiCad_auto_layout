import unittest,tempfile,json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from apply_routes import apply_routing
class ApplyTests(unittest.TestCase):
    def test_reject_vias(self):
        with tempfile.TemporaryDirectory() as t:
            x=Path(t)/'c.json';x.write_text(json.dumps({'schema':'kicad-routing-candidates-v2.6',
              'status':'CANDIDATE_ONLY','source_sha256':'abc','routes':[{'status':'CANDIDATE_ONLY',
              'vias':[{'x':1,'y':1}], 'segments':[]}]}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'Via candidate'):apply_routing(t,t+'/out','a.kicad_pcb',str(x))
    def test_dry_run_new_destination(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'project';source.mkdir();board=source/'a.kicad_pcb';board.write_text('sample', encoding='utf-8')
            sha=hashlib.sha256(board.read_bytes()).hexdigest()
            x=Path(d)/'c.json';x.write_text(json.dumps({'schema':'kicad-routing-candidates-v2.6',
              'status':'CANDIDATE_ONLY','source_sha256':sha,'routes':[{'status':'CANDIDATE_ONLY','net':'N',
              'segments':[{'x1':1,'y1':1,'x2':2,'y2':2,'layer':'F.Cu','width':.2}], 'vias':[]}]}), encoding='utf-8')
            self.assertEqual('DRY_RUN',apply_routing(str(source),str(Path(d)/'new'),'a.kicad_pcb',str(x))['status'])
            self.assertEqual('sample',board.read_text(encoding='utf-8'))
            self.assertFalse((Path(d)/'new').exists())
if __name__=='__main__':unittest.main()
