"""V3.6.1 regression: mocked native API and genuine child process isolation."""
import copy,hashlib,json,os,sys,tempfile,unittest,subprocess
from pathlib import Path
from unittest.mock import patch,Mock
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts'),str(ROOT/'algorithms')]
import workflow
from common.path_utils import relative_name,validate_relative,canonical_files
from rule_engine import registry as reg
from placement_geometry_export import courtyard,exception_box,special_hint,export
from placement_geometry import legal
from placement_courtyard import evaluate_candidate
from native_worker import invoke,timeout_seconds
from board_io import export as board_export
from candidate_import_core import apply
from doctor import diagnose

class Paths(unittest.TestCase):
 def test_posix_utf8_source(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p=root/'thư viện'/'socket.kicad_mod';p.parent.mkdir();p.write_text('điện trở',encoding='utf-8')
   expected={'thư viện/socket.kicad_mod':hashlib.sha256('điện trở'.encode()).hexdigest()}
   self.assertEqual(workflow.source_tree(root),expected)
   self.assertEqual(workflow.tree_digest(expected),workflow.tree_digest(workflow.source_tree(root)))
 def test_reject_unsafe(self):
  for name in ('../a','/a','C:/x','a\\b','a//b','a/./b','a/../b','a/','','CON.txt','a/aux','a./x','a /x','a?b'):
   with self.subTest(name=name),self.assertRaises(ValueError):validate_relative(name)
 def test_escape(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'a').mkdir();(p/'b').touch()
   with self.assertRaises(ValueError):relative_name(p/'a',p/'b')
 @unittest.skipIf(os.name=='nt','POSIX symlink root test')
 def test_symlinked_root_relative_name(self):
  with tempfile.TemporaryDirectory() as td:
   base=Path(td);real=base/'real';real.mkdir();(real/'sub').mkdir();(real/'sub'/'a.kicad_sch').write_text('x',encoding='utf-8')
   link=base/'link';link.symlink_to(real,target_is_directory=True)
   self.assertEqual(relative_name(link,link/'sub'/'a.kicad_sch'),'sub/a.kicad_sch')
   self.assertEqual(relative_name(link,real/'sub'/'a.kicad_sch'),'sub/a.kicad_sch')
   outside=base/'out.kicad_sch';outside.write_text('y',encoding='utf-8');(real/'escape.kicad_sch').symlink_to(outside)
   with self.assertRaises(ValueError):relative_name(link,link/'escape.kicad_sch')
 def test_case_collision(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);a=root/'A.kicad_sch';b=root/'a.kicad_sch'
   with self.assertRaises(ValueError):canonical_files(root,[a,b],lambda _: 'hash')
 def test_directory_case_collision(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)
   with self.assertRaises(ValueError):canonical_files(root,[root/'A'/'a.kicad_sch',root/'a'/'b.kicad_sch'],lambda _: 'hash')
 def test_snapshot_posix(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p=root/'sub'/'design.kicad_sch';p.parent.mkdir();p.write_text('x',encoding='utf-8')
   e=workflow.snapshot(root,'1','schematic',p)
   self.assertEqual(e['source_path'],'sub/design.kicad_sch');self.assertNotIn('\\',e['path'])
 def test_migration_archives_exact_bytes(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);d=workflow.new_manifest('mock',v34=True);d['schema']=workflow.peripheral_gate.SCHEMA
   d['source_tree']={'files':{'a\\b':'hash'},'sha256':'old'};d['stages']['1']['approval']={'policy':d['schema']};d['stages']['1']['evidence']={'schematic':{'path':'a\\b'}}
   workflow.write(root,d);original=(root/'.pcb-agent-gates.json').read_bytes()
   archive=workflow.reapprove_v361(root);self.assertEqual(archive.read_bytes(),original)
   new=workflow.read(root);self.assertIsNone(new['source_tree']);self.assertTrue(all(not x['evidence'] and x['approval'] is None for x in new['stages'].values()))
   with self.assertRaises(ValueError):workflow.reapprove_v361(root)
 def test_quarantine(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);(root/'REJECTED_CANDIDATE.txt').touch()
   with self.assertRaisesRegex(ValueError,'Rejected'):workflow.read(root)
   self.assertFalse(workflow.approved(root,{},1)[0])

class Registry(unittest.TestCase):
 def test_copy_protects_cache(self):
  a=reg.registry();key=next(iter(a));a[key]['original'].clear();self.assertTrue(reg.registry()[key]['original'])
 def test_conflicts_one_registry_call(self):
  with patch.object(reg,'_registry_internal',wraps=reg._registry_internal) as fn, patch.object(reg,'registry',side_effect=AssertionError('unnecessary copy')):
   self.assertEqual(len(reg.conflicts()),25);self.assertEqual(fn.call_count,1)
 def test_content_cache_and_fresh_hash(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p=root/'catalog.json';q=root/'rule_engine/conflicts.json';q.parent.mkdir();q.write_text('{"groups":[]}',encoding='utf-8')
   p.write_text('{"rules":[{"id":"TEST-A","stages":[1]}]}',encoding='utf-8');old=p.stat()
   with patch.object(reg,'ROOT',root),patch.object(reg,'CATALOGS',['catalog.json']):
    a=reg.registry();h=reg.hashes();p.write_text('{"rules":[{"id":"TEST-B","stages":[1]}]}',encoding='utf-8');os.utime(p,ns=(old.st_atime_ns,old.st_mtime_ns))
    self.assertEqual(set(a),{'TEST-A'});self.assertEqual(set(reg.registry()),{'TEST-B'});self.assertNotEqual(h,reg.hashes())

class Courtyard(unittest.TestCase):
 def test_build_empty_cache(self):
  fp=Mock();a=Mock();a.OutlineCount.return_value=0;b=Mock();b.OutlineCount.return_value=1;b.BBox.return_value.GetWidth.return_value=20;b.BBox.return_value.GetHeight.return_value=30
  fp.GetCachedCourtyard.side_effect=[a,b];self.assertIs(courtyard(fp,1),b.BBox.return_value);fp.BuildCourtyardCaches.assert_called_once()
 def test_already_built(self):
  fp=Mock();c=fp.GetCachedCourtyard.return_value;c.OutlineCount.return_value=1;c.BBox.return_value.GetWidth.return_value=10;c.BBox.return_value.GetHeight.return_value=10
  self.assertIsNotNone(courtyard(fp,1));fp.BuildCourtyardCaches.assert_not_called()
 def test_empty_after_build(self):
  fp=Mock();fp.GetCachedCourtyard.return_value.OutlineCount.return_value=0;self.assertIsNone(courtyard(fp,1))
 def test_missing_api(self):
  class F:
   def GetCachedCourtyard(self,l):return self
   def OutlineCount(self):return 0
  self.assertIsNone(courtyard(F(),1))
 def test_exception_requires_real_envelope(self):
  e={'category':'mounting_hole','source':'mechanical drawing','rationale':'head clearance','local_envelope_mm':[-3,-3,3,3]}
  self.assertEqual(exception_box(e,[-2,-2,2,2]),[-3,-3,3,3]);e['local_envelope_mm']=[-1,-1,1,1]
  with self.assertRaises(ValueError):exception_box(e,[-2,-2,2,2])
 def test_cross_side_obstacle_and_unverified(self):
  a={'ref':'H1','x':5,'y':5,'side':'F','local_courtyard':[-2,-2,2,2],'occupies_both_sides':True,'locked':True}
  b={'ref':'U1','x':5,'y':5,'side':'B','local_courtyard':[-1,-1,1,1]}
  self.assertIn('courtyard_overlap:H1:U1',legal([a,b],[0,0,20,20],{}))
  b['geometry_status']='UNVERIFIED_FALLBACK';self.assertIn('unverified_courtyard:U1',legal([b],[0,0,20,20],{}))
 def test_special_locked(self):
  data={'footprints':[{'ref':'H1','x':5,'y':5,'rotation':0,'locked':True,'local_courtyard':[-1,-1,1,1]}]}
  with self.assertRaisesRegex(ValueError,'Locked footprint'):evaluate_candidate(data,{'footprints':[{'ref':'H1','x':6}]},{})
 def test_unverified_export_blocks_optimizer(self):
  from placement import optimize
  with self.assertRaisesRegex(ValueError,'review-only'):optimize({'geometry_status':'REVIEW_ONLY','footprints':[]},{},1,1)

class Worker(unittest.TestCase):
 def fake(self,td,body):
  p=Path(td);(p/'pcbnew.py').write_text(body,encoding='utf-8')
  return patch.dict(os.environ,{'PYTHONPATH':str(p)+os.pathsep+os.environ.get('PYTHONPATH',''),'PCB_AGENT_KICAD_PYTHON':sys.executable,'PCB_AGENT_NATIVE_TIMEOUT':'0.8'})
 def test_timeout_child_preserves_input_and_output(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);src=p/'m.kicad_pcb';src.write_bytes(b'unchanged');out=p/'out.json';out.write_bytes(b'old output')
   with self.fake(td,'import time\ndef LoadBoard(p): time.sleep(20)\n'):
    with self.assertRaisesRegex(RuntimeError,'NATIVE_TIMEOUT'):export(src,out)
   self.assertEqual(src.read_bytes(),b'unchanged');self.assertEqual(out.read_bytes(),b'old output')
   self.assertFalse(list(p.glob('.pcb-native-*')))
 def test_worker_failure(self):
  with tempfile.TemporaryDirectory() as td:
   with self.fake(td,'def LoadBoard(p): raise ValueError("fixture failure")\n'):
    with self.assertRaisesRegex(RuntimeError,'fixture failure'):invoke('extract_board','_inspect_native',('fake',),timeout=5)
 def test_worker_success(self):
  with tempfile.TemporaryDirectory() as td:
   with self.fake(td,'def GetBuildVersion(): return "fixture"\ndef LoadBoard(p): return None\n'):
    r=invoke('doctor','_pcbnew_probe_native',timeout=5);self.assertEqual(r['version'],'fixture');self.assertEqual(r['native_validation'],'NOT_RUN')
 def test_reject_unlisted_operation(self):
  with self.assertRaises(ValueError):invoke('os','system',('bad',))
 def test_invalid_timeout(self):
  with patch.dict(os.environ,{'PCB_AGENT_NATIVE_TIMEOUT':'nan'}),self.assertRaises(ValueError):timeout_seconds()
 def test_dry_run_no_worker(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);src=p/'source';src.mkdir();(src/'a.kicad_pcb').write_bytes(b'x');candidate=p/'c.json'
   candidate.write_text(json.dumps({'schema':'kicad-routing-candidates-v2.6','source_sha256':hashlib.sha256(b'x').hexdigest(),'all_routed':True,'routes':[]}),encoding='utf-8')
   with patch('native_worker.invoke',side_effect=AssertionError('must not start worker')):self.assertEqual(apply(src,p/'new','a.kicad_pcb',candidate)['status'],'DRY_RUN')
 def test_timeout_quarantines_candidate(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);src=p/'source';src.mkdir();(src/'a.kicad_pcb').write_bytes(b'x');candidate=p/'c.json';dest=p/'new'
   candidate.write_text(json.dumps({'schema':'kicad-routing-candidates-v2.6','source_sha256':hashlib.sha256(b'x').hexdigest(),'all_routed':True,'routes':[]}),encoding='utf-8')
   def fail(*a,**k):dest.mkdir();raise RuntimeError('NATIVE_TIMEOUT')
   with patch('native_worker.invoke',side_effect=fail),self.assertRaisesRegex(RuntimeError,'NATIVE_TIMEOUT'):apply(src,dest,'a.kicad_pcb',candidate,execute=True)
   self.assertTrue((dest/'REJECTED_CANDIDATE.txt').exists());self.assertEqual((src/'a.kicad_pcb').read_bytes(),b'x')

if __name__=='__main__':unittest.main()
