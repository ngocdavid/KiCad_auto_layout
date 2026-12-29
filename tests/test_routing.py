import sys,unittest,tempfile,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'algorithms'))
sys.path.insert(0,str(ROOT/'scripts'))
from polygon import point_in_polygon,segment_polygon_distance,polygon_obstacle_collision
from router import route,Rule
from ripup import plan,obstacles_from_candidate
from route import run
from geometry_review import review

class PolygonTests(unittest.TestCase):
    def setUp(self):self.p=[[3,3],[6,3],[6,6],[3,6]]
    def test_inside(self):self.assertTrue(point_in_polygon((4,4),self.p))
    def test_outside(self):self.assertFalse(point_in_polygon((7,4),self.p))
    def test_boundary(self):self.assertTrue(point_in_polygon((3,4),self.p))
    def test_crossing(self):self.assertEqual(0,segment_polygon_distance((2,4),(7,4),self.p))
    def test_clearance(self):self.assertTrue(polygon_obstacle_collision((2,4),(2.9,4),{'points':self.p},.2))
    def test_disjoint(self):self.assertGreater(segment_polygon_distance((0,1),(2,1),self.p),1)
    def test_invalid(self):
        with self.assertRaises(ValueError):point_in_polygon((0,0),[[1,1]])

class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.board={'bounds':[0,0,10,10],'layers':['F.Cu'],'obstacles':[],
                    'outline_kind':'RECTANGLE_VERIFIED','geometry_status':'REVIEWED_CONSERVATIVE',
                    'has_unmodeled_zones':False,'has_unmodeled_keepouts':False}
        self.n={'name':'N1','start':{'x':1,'y':5,'layer':'F.Cu'},
                'end':{'x':9,'y':5,'layer':'F.Cu'}}
        self.rule=Rule(grid=.5,max_expansions=40000)
    def test_basic(self):self.assertEqual('CANDIDATE_ONLY',route(self.board,self.n,self.rule)['status'])
    def test_polygon_detour(self):
        self.board['obstacles']=[{'type':'polygon','points':[[4,3],[6,3],[6,7],[4,7]],'layers':['F.Cu']}]
        c=route(self.board,self.n,self.rule)
        self.assertEqual('CANDIDATE_ONLY',c['status'])
        self.assertGreater(c['metrics']['length_mm'],8)
    def test_polygon_wall(self):
        self.board['obstacles']=[{'type':'polygon','points':[[4,0],[6,0],[6,10],[4,10]],'layers':['F.Cu']}]
        self.assertEqual('UNROUTABLE',route(self.board,self.n,self.rule)['status'])
    def test_unverified(self):
        self.board['geometry_status']='UNVERIFIED'
        with self.assertRaises(ValueError):route(self.board,self.n,self.rule)
    def test_zone_refused(self):
        self.board['has_unmodeled_zones']=True
        with self.assertRaises(ValueError):route(self.board,self.n,self.rule)
    def test_outline_refused(self):
        self.board['outline_kind']='UNVERIFIED'
        with self.assertRaises(ValueError):route(self.board,self.n,self.rule)
    def test_candidate_only(self):
        d=plan(self.board,[self.n],self.rule,attempts=3)
        self.assertEqual('CANDIDATE_ONLY',d['status'])
        self.assertGreaterEqual(d['attempts'],1)
    def test_duplicate_net(self):
        with self.assertRaises(ValueError):plan(self.board,[self.n,self.n],self.rule)
    def test_protected(self):
        d=plan(self.board,[self.n],self.rule,protected=['N1'])
        self.assertEqual('PROTECTED_SKIPPED',d['routes'][0]['status'])
    def test_retry_limit(self):
        with self.assertRaises(ValueError):plan(self.board,[self.n],self.rule,attempts=0)
    def test_pad_access(self):
        self.board['obstacles']=[{'type':'rect','x1':.75,'y1':4.75,'x2':1.25,'y2':5.25,'layers':['F.Cu'],'source':'pad_bbox','net':'N1'}]
        d=plan(self.board,[self.n],self.rule,attempts=2)
        self.assertEqual('CANDIDATE_ONLY',d['status'])
    def test_other_net_pad_blocked(self):
        self.board['obstacles']=[{'type':'rect','x1':.75,'y1':4.75,'x2':1.25,'y2':5.25,'layers':['F.Cu'],'source':'pad_bbox','net':'N_OTHER'}]
        d=plan(self.board,[self.n],self.rule,attempts=2)
        self.assertEqual('PARTIAL_CANDIDATE',d['status'])
    def test_source_sha(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.kicad_pcb';p.write_text('test', encoding='utf-8')
            doc={'schema':'kicad-routing-input-v2.6','board':self.board,'nets':[self.n],
                 'target':'GENERIC_LOW_RISK','generic_risk_reviewed':True,
                 'generic_allowed_nets':['N1'], 'generic_net_reviews':{'N1':{'classification':'LOW_SPEED','reviewer':'Human','rationale':'low speed test fixture'}},
                 'source_board':str(p),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
            self.assertEqual('CANDIDATE_ONLY',run(doc,1)['status'])
            p.write_text('changed', encoding='utf-8')
            with self.assertRaises(ValueError):run(doc,1)
    def test_review_reject_zone(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'t.kicad_pcb';p.write_text('fake', encoding='utf-8')
            doc={'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
                 'board':{**self.board,'has_unmodeled_zones':True},'unsupported':[]}
            with self.assertRaises(ValueError):review(doc,'Engineer',str(p),True)
    def test_review_record(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'t.kicad_pcb';p.write_text('fake', encoding='utf-8')
            doc={'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
                 'board':dict(self.board),'unsupported':[]}
            self.assertEqual('Engineer',review(doc,'Engineer',str(p),True)['geometry_review']['reviewer'])
if __name__=='__main__':unittest.main()
