"""RC4 maintenance regressions; fake native tooling is not KiCad qualification."""
import copy,json,os,sys,tempfile,subprocess,unittest,hashlib
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from layout_v38.optimization import quality_report,optimization_models,optimize,auto_fanout
from layout_v38.router import plan,digest
from test_layout_v38 import fixture,native_review
from test_native_runtime_v362 import FAKE
from scripts import layout_rc3

class QualityRC4(unittest.TestCase):
    def test_every_permitted_order(self):
        d=fixture()
        for model in optimization_models(d):
            self.assertEqual(quality_report(d,plan(model))['metrics']['complete_nets'],2)
    def test_full_optimization_report(self):
        d=fixture();r=optimize(d);r['best']['screen']={'forged':True}
        self.assertFalse(quality_report(d,r)['import_allowed'])
    def test_unapproved_change_rejected(self):
        d=fixture();r=copy.deepcopy(d);r['rules']['clearance_mm']=0.01
        with self.assertRaises(ValueError):quality_report(d,plan(r))
    def test_forged_embedded_model_rejected(self):
        d=fixture();r=optimize(d);r['best']['model']['rules']['clearance_mm']=0.01
        with self.assertRaises(ValueError):quality_report(d,r)
    def test_signed_quality_revalidates_scope(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);native,review=native_review(p/'board.kicad_pcb')
            from layout_v38.review import prepare
            d=prepare(native,review);sd=copy.deepcopy(d);sd['signed_scope']={'group':'G'}
            (p/'model.json').write_text(json.dumps(d));(p/'cand.json').write_text(json.dumps(plan(sd)))
            argv=['layout_rc3.py','signed-quality',str(p),'G',str(p/'model.json'),str(p/'cand.json'),'-o',str(p/'out.json')]
            with patch.object(sys,'argv',argv),patch.object(layout_rc3,'inspect',return_value=native),patch.object(layout_rc3,'scope',return_value=sd) as sc:
                self.assertEqual(layout_rc3.main(),0);sc.assert_called_once()
            self.assertEqual(json.loads((p/'out.json').read_text())['metrics']['complete_nets'],1)
            argv[-1]=str(p/'bad.json')
            with patch.object(sys,'argv',argv),patch.object(layout_rc3,'inspect',return_value=native),patch.object(layout_rc3,'scope',side_effect=ValueError('Invalid prefix signature')):
                self.assertEqual(layout_rc3.main(),2);self.assertFalse((p/'bad.json').exists())
    def test_unsigned_quality_does_not_accept_signed_model(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);d=fixture();d['signed_scope']={'group':'G'};(p/'model.json').write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError,'original reviewed model'):layout_rc3.model(p/'model.json')

class FanoutRC4(unittest.TestCase):
    def req(self):
        q=json.loads((ROOT/'examples/layout_v38_demo/fanout_request.json').read_text());q.update(min_escape_mm=.9,max_escape_mm=3);return q
    def test_vias_disabled(self):
        d=fixture();d['board']['via_allowed_layers']=[];r=auto_fanout(d,self.req());self.assertEqual(r['status'],'NO_ELIGIBLE_PINS');self.assertEqual(r['skipped_details'][0]['reason'],'VIA_TRANSITION_NOT_ALLOWED');self.assertFalse(r['import_allowed'])
    def test_single_via_layer(self):
        d=fixture();d['board']['via_allowed_layers']=['F.Cu'];self.assertEqual(auto_fanout(d,self.req())['status'],'NO_ELIGIBLE_PINS')
    def test_non_low_speed(self):
        d=fixture();d['net_reviews']['GPIO_A']['classification']='HIGH_SPEED';r=auto_fanout(d,self.req());self.assertEqual(r['skipped_details'][0]['reason'],'NET_NOT_LOW_SPEED')
    def test_valid_preview(self):
        r=auto_fanout(fixture(),self.req());self.assertEqual(r['results'][0]['status'],'ESCAPE_PREVIEW')

class SafePathRuntimeRC4(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        self.env=dict(os.environ,PYTHONSAFEPATH='1',PCB_AGENT_KICAD_PYTHON=sys.executable,PCB_AGENT_NATIVE_TIMEOUT='10',PYTHONPATH=str(self.p))
        (self.p/'pcbnew.py').write_text(FAKE+'\nFP.GetBoundingBox=lambda self,*args: Box()\nPCB_TRACK.GetNetCode=lambda self: 1\nPCB_TRACK.IsLocked=lambda self: False\nPCB_VIA.GetNetCode=lambda self: 1\n',encoding='utf-8')
        self.b=self.p/'board.kicad_pcb';self.b.write_text('fixture');self.s=self.p/'board.kicad_sch';self.s.write_text('fixture')
    def cli(self,name,*args):
        r=subprocess.run([sys.executable,*(['-P'] if sys.version_info>=(3,11) else []),str(ROOT/'scripts'/name),*map(str,args)],cwd=self.p,env=self.env,capture_output=True,text=True,timeout=30)
        self.assertEqual(r.returncode,0,r.stderr);return r
    @unittest.skipIf(os.name=='nt','POSIX executable CLI fixture')
    def test_erc_and_xml_actual_cli_paths(self):
        f=self.p/'fake-kicad';f.write_text('#!'+sys.executable+'\nimport sys,json\nfrom pathlib import Path\na=sys.argv\nif "version" in a: print("10.0.8 mock")\nelif "--help" in a: print("kicadxml")\nelif "erc" in a: Path(a[a.index("-o")+1]).write_text(json.dumps({"sheets":[{"violations":[]}]}))\nelse: Path(a[a.index("-o")+1]).write_text(\'<export><nets><net name="N"><node ref="U1" pin="1"/></net></nets></export>\')\n');f.chmod(0o755)
        self.env.pop('PYTHONPATH',None)
        self.cli('native_check.py','--kind','ERC','--input',self.s,'--output',self.p/'erc.json','--kicad-cli',f)
        self.assertEqual(json.loads((self.p/'erc.json').read_text())['status'],'PASS')
        self.cli('native_netlist_export.py','--schematic',self.s,'--out-dir',self.p/'xml','--kicad-cli',f)
        self.assertEqual(json.loads((self.p/'xml/netlist_export.json').read_text())['pin_count'],1)
    def test_extract_runtime(self):self.cli('extract_board.py',self.b,'-o',self.p/'extract.json')
    def test_placement_runtime(self):self.cli('placement_geometry_export.py',self.b,'-o',self.p/'placement.json')
    def test_board_io_runtime(self):self.cli('board_io.py','export',self.b,'-o',self.p/'board.json')
    def test_routing_board_runtime(self):self.cli('routing_board.py',self.b,'-o',self.p/'candidate.kicad_pcb')
    def test_candidate_import_reaches_worker(self):
        # Deliberately missing CLI blocks after import/worker, before any source copy.
        c=self.p/'candidate.json';c.write_text(json.dumps({'schema':'kicad-routing-candidates-v2.6','all_routed':True,'source_sha256':hashlib.sha256(self.b.read_bytes()).hexdigest(),'routes':[]}))
        with tempfile.TemporaryDirectory() as td:
            dest=Path(td)/'copy';r=subprocess.run([sys.executable,*(['-P'] if sys.version_info>=(3,11) else []),str(ROOT/'scripts/candidate_import_core.py'),'--project',str(self.p),'--destination',str(dest),'--board',self.b.name,'--candidates',str(c),'--kicad-cli','definitely-missing-rc4-cli','--apply'],cwd=self.p,env=self.env,capture_output=True,text=True,timeout=30)
            self.assertNotEqual(r.returncode,0);self.assertIn('kicad-cli not installed',r.stderr);self.assertFalse(dest.exists())
