"""Full-operation synthetic pcbnew success paths through real JSON subprocesses."""
import hashlib,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT)]
from native_worker import invoke
from placement_geometry_export import export
from extract_board import inspect
from native_smoke_v362 import placement_details,routing_details,metrics_details,run
from common.kicad_compat import via_geometry
from static_quality_v362 import unresolved
from rule_engine import registry as reg

FAKE='''
F_Cu=0; In1_Cu=2; In2_Cu=4; B_Cu=31; F_CrtYd=40; B_CrtYd=41

def GetBuildVersion(): return '10.0.8'
def ToMM(x):return x/1000000
class P:
 def __init__(self,x,y):self.x=x;self.y=y
class Box:
 def GetLeft(self):return 0
 def GetTop(self):return 0
 def GetX(self):return 0
 def GetY(self):return 0
 def GetRight(self):return 20000000
 def GetBottom(self):return 20000000
 def GetWidth(self):return 20000000
 def GetHeight(self):return 20000000
class Court:
 def OutlineCount(self):return 1
 def BBox(self):return Box()
class Pad:
 def __init__(self,n):self.n=n
 def GetBoundingBox(self):return Box()
 def GetNetname(self):return 'SDA'
 def GetNumber(self):return self.n
 def GetPosition(self):return P(1000000,1000000)
 def IsOnLayer(self,l):return True
class FP:
 def __init__(self,ref,back=False):self.ref=ref;self.back=back
 def GetReference(self):return self.ref
 def GetPosition(self):return P(1000000,1000000)
 def IsFlipped(self):return self.back
 def GetCachedCourtyard(self,l):return Court()
 def GetOrientationDegrees(self):return 0
 def IsLocked(self):return False
 def Pads(self):return [Pad('1'),Pad('2')] if self.ref=='U1' else [Pad('1')]
class PCB_TRACK:
 def GetNetname(self):return 'SDA'
 def GetStart(self):return P(1000000,1000000)
 def GetEnd(self):return P(2000000,1000000)
 def GetWidth(self):return 200000
 def GetLayer(self):return F_Cu
 def GetLength(self):return 1000000
class PCB_ARC(PCB_TRACK):pass
class PCB_VIA:
 def GetNetname(self):return 'SDA'
 def GetPosition(self):return P(2000000,1000000)
 def TopLayer(self):return F_Cu
 def BottomLayer(self):return B_Cu
 def GetWidth(self,layer):return 800000 if layer==In1_Cu else 600000
class Board:
 def GetCopperLayerCount(self):return 4
 def GetLayerName(self,l):return {0:'F.Cu',2:'In1.Cu',4:'In2.Cu',31:'B.Cu'}[l]
 def GetLayerID(self,l):return {'F.Cu':0,'B.Cu':31}[l]
 def GetBoardEdgesBoundingBox(self):return Box()
 def GetFootprints(self):return [FP('U1'),FP('U2',True)]
 def GetTracks(self):return [PCB_VIA(),PCB_TRACK()]
 def Zones(self):return []
def LoadBoard(path):return Board()
'''
class Native(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  (self.root/'pcbnew.py').write_text(FAKE,encoding='utf-8');self.board=self.root/'mạch.kicad_pcb';self.board.write_bytes(b'fixture')
  self.env=patch.dict(os.environ,{'PYTHONPATH':str(self.root)+os.pathsep+os.environ.get('PYTHONPATH',''),'PCB_AGENT_KICAD_PYTHON':sys.executable,'PCB_AGENT_NATIVE_TIMEOUT':'5','PCB_AGENT_NATIVE_DISABLE_ASSERTS':'0','PCB_AGENT_NATIVE_LOG_DIR':str(self.root/'logs')});self.env.start();self.addCleanup(self.env.stop)
 def test_export_real_subprocess(self):
  d=export(self.board,self.root/'out.json');self.assertEqual(d['nets'],[{'name':'SDA','refs':['U1','U2'],'pins':[['U1','1'],['U1','2'],['U2','1']]}]);self.assertEqual(placement_details(d)['pads'],3);self.assertEqual(d['footprints'][1]['side'],'B');self.assertEqual(json.loads((self.root/'out.json').read_text(encoding='utf-8')),d)
 def test_extract_real_subprocess(self):
  d=inspect(self.board);r=routing_details(d,hashlib.sha256(b'fixture').hexdigest());self.assertEqual(r['vias'],1);self.assertEqual(r['straight_tracks'],1);v=next(x for x in d['board']['obstacles'] if x['source']=='existing_via');self.assertEqual(v['diameter_mm'],.8);self.assertEqual(len(v['diameter_by_layer_mm']),4)
 def test_smoke_without_cli(self):
  d=run(self.board,'missing-kicad-cli-362',interpreter=sys.executable);self.assertTrue(d['source_unchanged']);self.assertFalse(d['validated']);self.assertEqual(d['checks']['native_drc']['status'],'NOT_TESTED');self.assertEqual([d['checks'][n]['status'] for n in ('courtyard','routing_geometry','track_metrics')],['VALIDATED']*3)
 def test_error_log(self):
  (self.root/'pcbnew.py').write_text('def LoadBoard(path):\n print("diagnostic fixture",flush=True)\n raise ValueError("bad board")\n',encoding='utf-8')
  with self.assertRaisesRegex(RuntimeError,'bad board'):inspect(self.board)
  d=json.loads(next((self.root/'logs').glob('*.json')).read_text(encoding='utf-8'));self.assertIn('diagnostic fixture',d['log_tail']);self.assertIn('Traceback',d['error'])
 def test_timeout_log(self):
  (self.root/'pcbnew.py').write_text('import time\ndef LoadBoard(path):\n print("waiting",flush=True)\n time.sleep(20)\n',encoding='utf-8')
  with self.assertRaisesRegex(RuntimeError,'NATIVE_TIMEOUT'):invoke('extract_board','_inspect_native',(self.board,),timeout=1)
  d=json.loads(next((self.root/'logs').glob('*.json')).read_text(encoding='utf-8'));self.assertEqual(d['status'],'TIMEOUT');self.assertEqual(d['source_sha256'],hashlib.sha256(b'fixture').hexdigest());self.assertEqual(self.board.read_bytes(),b'fixture')
 def test_assert_optin_cannot_publish(self):
  (self.root/'wx.py').write_text('def DisableAsserts():pass\n',encoding='utf-8');out=self.root/'out.json'
  with patch.dict(os.environ,{'PCB_AGENT_NATIVE_DISABLE_ASSERTS':'1'}),self.assertRaisesRegex(RuntimeError,'DIAGNOSTIC_ONLY'):export(self.board,out)
  self.assertFalse(out.exists())
 def test_no_nets(self):
  (self.root/'pcbnew.py').write_text(FAKE+'\nPad.GetNetname=lambda self: ""\n',encoding='utf-8');d=export(self.board,self.root/'out.json');self.assertEqual(d['nets'],[]);self.assertEqual(placement_details(d)['nets'],0)
 def test_missing_courtyard_full_export(self):
  (self.root/'pcbnew.py').write_text(FAKE+'\nFP.GetCachedCourtyard=lambda self,layer: type("Empty",(),{"OutlineCount":lambda self:0})()\nFP.GetBoundingBox=lambda self,*args: Box()\n',encoding='utf-8')
  with self.assertRaisesRegex(RuntimeError,'missing/invalid'):export(self.board,self.root/'strict.json')
  d=export(self.board,self.root/'review.json',False);self.assertEqual(d['geometry_status'],'REVIEW_ONLY');self.assertEqual(set(d['unverified_refs']),{'U1','U2'})
 def test_complete_smoke_with_mock_cli(self):
  import subprocess
  def cli(args,**kwargs):
   if args[1]=='version':return subprocess.CompletedProcess(args,0,b'10.0.8 fixture',b'')
   dest=Path(args[args.index('-o')+1]);dest.write_text(json.dumps({'violations':[{}],'unconnected_items':[]}),encoding='utf-8');return subprocess.CompletedProcess(args,5,b'',b'')
  with patch('native_smoke_v362.shutil.which',return_value='fixture-cli'),patch('native_smoke_v362.subprocess.run',side_effect=cli):
   d=run(self.board,interpreter=sys.executable)
  self.assertTrue(d['validated']);self.assertEqual(d['checks']['native_drc']['violations'],1);self.assertEqual(d['qualification'],'SMOKE_ONLY_NOT_RELEASE')
 def test_bad_inventory(self):
  d=export(self.board,self.root/'out.json');d['nets'][0]['refs']=[]
  with self.assertRaisesRegex(ValueError,'inventory mismatch'):placement_details(d)
 def test_bad_metrics(self):
  with self.assertRaises(ValueError):metrics_details({'vias':1,'track_segments':0,'track_length_mm':float('nan')})

class Compat(unittest.TestCase):
 def fake(self):
  import types
  p=types.ModuleType('fake');exec(FAKE,p.__dict__);return p
 def test_partial_span(self):
  p=self.fake();v=p.PCB_VIA();v.BottomLayer=lambda:p.In1_Cu;g=via_geometry(p,p.Board(),v);self.assertFalse(g['full_span']);self.assertEqual(g['span_layers'],['F.Cu','In1.Cu'])
 def test_old_api(self):
  p=self.fake();p.GetBuildVersion=lambda:'9.0.1';v=p.PCB_VIA();v.GetWidth=lambda:500000;self.assertEqual(via_geometry(p,p.Board(),v)['diameter_mm'],.5)
 def test_no_unsafe_fallback(self):
  p=self.fake();v=p.PCB_VIA();v.GetWidth=lambda:500000
  with self.assertRaisesRegex(ValueError,'Unverified'):via_geometry(p,p.Board(),v)
 def test_invalid_span(self):
  p=self.fake();v=p.PCB_VIA();v.BottomLayer=lambda:999
  with self.assertRaises(ValueError):via_geometry(p,p.Board(),v)
 def test_static_finds_typo(self):
  self.assertEqual(unresolved('def f(nets_):\n return [r for r,n in pins]\n')[0]['name'],'pins')
 def test_registry_readonly(self):
  with patch.object(reg,'registry',side_effect=AssertionError('unnecessary copy')):
   self.assertEqual(len(reg.ids(5)),321);self.assertEqual(len(reg.conflicts()),25)
