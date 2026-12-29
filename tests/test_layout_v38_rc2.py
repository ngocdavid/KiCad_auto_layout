"""RC2 regressions: actual child interpreter import, side geometry, net format."""
import hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from test_layout_v38 import one,write_board
from layout_v38.fanout import fanout
from layout_v38.router import plan
from layout_v38.transaction import append_copper,sha
from routing_quality.board import load_board
from evidence_engine.lifecycle import policy_stamp

class RC2(unittest.TestCase):
    def run_cli(self,script,*args,cwd,env=None,safe=True):
        e=os.environ.copy();e.pop('PCB_AGENT_NATIVE_DISABLE_ASSERTS',None);e['PCB_AGENT_KICAD_PYTHON']=sys.executable
        if safe:e['PYTHONSAFEPATH']='1'
        else:e.pop('PYTHONSAFEPATH',None)
        e.update(env or {})
        return subprocess.run([sys.executable,*(['-P'] if safe and sys.version_info>=(3,11) else []),str(ROOT/'scripts'/script),*map(str,args)],cwd=cwd,env=e,capture_output=True,text=True,timeout=30)
    def test_native_module_entrypoint(self):
        with tempfile.TemporaryDirectory() as td:
            for safe in (True,False):
                r=self.run_cli('layout_native_v38.py','--help',cwd=td,safe=safe)
                self.assertEqual(r.returncode,0,r.stderr)
    def test_actual_worker_request_unsupported_geometry(self):
        # Preflight returns before importing pcbnew: exercises actual allowlist/import/JSON.
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);board=p/'board.kicad_pcb';write_board(board,one());board.write_text(board.read_text().rstrip()[:-1]+' (zone))\n')
            req=p/'request.json';out=p/'result.json';req.write_text(json.dumps({'module':'layout_native_v38','operation':'_inspect_native_v38','args':[str(board)],'kwargs':{}}))
            for safe in (True,False):
                r=self.run_cli('native_worker.py',req,out,cwd=td,safe=safe)
                self.assertEqual(r.returncode,0,r.stderr);value=json.loads(out.read_text());self.assertEqual(value['status'],'OK',value)
                self.assertEqual(value['result']['status'],'BLOCKED_UNMODELED_GEOMETRY');self.assertIn('zone',value['result']['unsupported'])
    def test_geometry_cli_real_worker_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);board=p/'board.kicad_pcb';write_board(board,one());board.write_text(board.read_text().rstrip()[:-1]+' (zone))\n');h=sha(board)
            r=self.run_cli('layout_v38.py','geometry',board,'-o',p/'geometry.json',cwd=td)
            self.assertEqual(r.returncode,3,r.stderr);self.assertEqual(json.loads((p/'geometry.json').read_text())['status'],'BLOCKED_UNMODELED_GEOMETRY');self.assertEqual(sha(board),h)
    def test_geometry_cli_real_worker_mock_pcbnew(self):
        # Real parent/child process, simulated native API only. No native parity claim.
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);board=p/'board.kicad_pcb';d=one();write_board(board,d);h=sha(board)
            (p/'pcbnew.py').write_text('''from types import SimpleNamespace as S
F_Cu=0; In1_Cu=1; In2_Cu=2; B_Cu=31
class PCB_VIA: pass
class PCB_TRACK: pass
class PCB_ARC: pass
def ToMM(v):return v/1000000
def GetBuildVersion():return '10.0.8 MOCK'
class Pad:
 def __init__(self,x,y,l):self.x=x;self.y=y;self.l=l
 def GetNumber(self):return '1'
 def GetNetname(self):return 'GPIO_A'
 def GetPosition(self):return S(x=self.x,y=self.y)
 def GetBoundingBox(self):return S(GetX=lambda:self.x-250000,GetY=lambda:self.y-250000,GetRight=lambda:self.x+250000,GetBottom=lambda:self.y+250000)
 def GetDrillSize(self):return S(x=0,y=0)
 def IsOnLayer(self,l):return l==self.l
class Board:
 def GetCopperLayerCount(self):return 4
 def GetLayerName(self,l):return {0:'F.Cu',1:'In1.Cu',2:'In2.Cu',31:'B.Cu'}[l]
 def Zones(self):return []
 def GetFootprints(self):return [S(GetReference=lambda:'U1',Pads=lambda:[Pad(2130000,3270000,0)]),S(GetReference=lambda:'J1',Pads=lambda:[Pad(12170000,3420000,31)])]
 def GetTracks(self):return []
def LoadBoard(path):return Board()
''')
            r=self.run_cli('layout_v38.py','geometry',board,'-o',p/'geometry.json',cwd=td,env={'PYTHONPATH':str(p)})
            self.assertEqual(r.returncode,0,r.stderr);v=json.loads((p/'geometry.json').read_text());self.assertEqual(v['counts'],{'pads':2,'tracks':0,'vias':0});self.assertEqual(v['pads'][1]['center_mm'],[12.17,3.42]);self.assertEqual(v['pads'][1]['copper_layers'],['B.Cu']);self.assertEqual(v['source_sha256'],h);self.assertEqual(sha(board),h)
    def fanout_case(self,x,y,side):
        d=one();d['board']['bounds']=[0,0,30,30];d['board']['obstacles']=[{'type':'rect','x1':x-.25,'x2':x+.25,'y1':y-.25,'y2':y+.25,'center_mm':[x,y],'source':'pad_bbox','ref':'U1','pin':'1','net':'GPIO_A','layers':['F.Cu']}]
        req={'package':'QFP','reviewed':True,'reviewer':'test','rationale':'test','ref':'U1','body_rect_mm':[10,10,17,17],'pins':[{'pin':'1','net':'GPIO_A','side':side,'layer':'F.Cu','min_escape_mm':1,'max_escape_mm':3}]}
        return fanout(d,req)
    def test_all_eight_lqfp_corner_pins(self):
        for x,y,s in [(9,10.75,'W'),(9,16.25,'W'),(18,10.75,'E'),(18,16.25,'E'),(10.75,9,'N'),(16.25,9,'N'),(10.75,18,'S'),(16.25,18,'S')]:
            with self.subTest(x=x,y=y,side=s):
                result=self.fanout_case(x,y,s);self.assertEqual(result['results'][0]['status'],'ESCAPE_PREVIEW');self.assertFalse(result['import_allowed'])
    def test_wrong_declared_side_rejected(self):
        with self.assertRaises(ValueError):self.fanout_case(9,10.75,'N')
    def test_interior_pad_rejected_even_unique_nearest(self):
        with self.assertRaisesRegex(ValueError,'Interior pad'):self.fanout_case(12,13,'W')
    def test_ambiguous_corner_rejected(self):
        with self.assertRaises(ValueError):self.fanout_case(10,10,'W')
    def test_named_net_optional_zero(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'a.kicad_pcb';q=Path(td)/'b.kicad_pcb';d=one();write_board(p,d,20260206);p.write_text(p.read_text().replace('(generator pcbnew)','(generator pcbnew) (net 0 "")'));d['source_sha256']=sha(p);h=sha(p)
            append_copper(p,q,d,plan(d));self.assertEqual(sha(p),h);self.assertIn('(net "GPIO_A")',q.read_text());self.assertIn('(net 0 "")',q.read_text());self.assertTrue(all(v['net']=='GPIO_A' for v in load_board(q)['objects'].values()))
    def test_ambiguous_named_net_table_still_blocked(self):
        for entry in ['(net 1 "GPIO_A")','(net 0 "NOT_EMPTY")','(net "0" "")','(net 0 "") (net 1 "GPIO_A")']:
            with self.subTest(entry=entry),tempfile.TemporaryDirectory() as td:
                p=Path(td)/'a.kicad_pcb';q=Path(td)/'b.kicad_pcb';d=one();write_board(p,d,20260206);p.write_text(p.read_text().replace('(generator pcbnew)','(generator pcbnew) '+entry));d['source_sha256']=sha(p)
                with self.assertRaises(ValueError):append_copper(p,q,d,plan(d))
                self.assertFalse(q.exists())
    def test_production_stamp(self):
        self.assertEqual(policy_stamp(),{'policy_sha256':'c1cf9237bedfcc7f011d188b6a82bce7abe5de4c791ba796d17fa19cfe8d6bdd','validator_sha256':'76a44550ac2b72c14675e04b51a89b54ca3f5ac001487ca49ba52307290c2ee9'})
