"""Regression suite for user-reported v2.6 gate and routing failures."""
import importlib.util,os,tempfile,unittest,json,sys,copy,hashlib
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'algorithms'))
import workflow,pcba_release
from route import run as route_run
from ripup import plan
from grid_router_core import Rule
from drc_diff import compare

class Fixes(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  self.root=Path(self.temp.name)
  (self.root/'device.kicad_pro').write_text('{}', encoding='utf-8')
  (self.root/'device.kicad_sch').write_text('(kicad_sch)', encoding='utf-8')
  (self.root/'device.kicad_pcb').write_text('board step 2', encoding='utf-8')
  (self.root/'sheets').mkdir();(self.root/'sheets'/'power.kicad_sch').write_text('power sheet', encoding='utf-8')
  (self.root/'sym-lib-table').write_text('symbol lib v1', encoding='utf-8')
  (self.root/'lib.pretty').mkdir();(self.root/'lib.pretty'/'p.kicad_mod').write_text('fp', encoding='utf-8')
  self.data=workflow.new_manifest('device')
  self.private=self.root.parent/(self.root.name+'-key.pem');self.public=self.root.parent/(self.root.name+'-pub.pem')
  workflow.generate_keypair(self.private,self.public)
  self.addCleanup(lambda:self.private.unlink(missing_ok=True));self.addCleanup(lambda:self.public.unlink(missing_ok=True))
  self.env=patch.dict(os.environ,{'PCB_AGENT_PUBLIC_KEY_FILE':str(self.public)});self.env.start();self.addCleanup(self.env.stop)
 def evidence_file(self,kind):
  p=self.root/(kind+'.txt')
  p.write_text('reviewed '+kind, encoding='utf-8')
  if kind in ('erc_report','drc_report'):
   inp=self.root/('device.kicad_sch' if kind=='erc_report' else 'device.kicad_pcb')
   raw={'sheets':[{'violations':[]}]} if kind=='erc_report' else {'violations':[],'unconnected_items':[],'schematic_parity':[]}
   raw_file=self.root/(kind+'.native.json');raw_file.write_text(json.dumps(raw), encoding='utf-8')
   p.write_text(json.dumps({'kind':'ERC' if kind=='erc_report' else 'DRC','status':'PASS','exit_code':0,
    'kicad_cli_version':'9.0','violations':0,'input_sha256':workflow.sha(inp),
    'native_report_sha256':workflow.sha(raw_file),'native_report':raw_file.name,'command':['kicad-cli'],'remaining_unconnected':[]}), encoding='utf-8')
  if kind=='bom':
   p=self.root/'bom.csv';p.write_text('Reference,Value,Footprint,MPN\nU1,Test,Package:QFP,TEST123\n', encoding='utf-8')
  if kind in ('component_review','footprint_review','mechanical_review','routing_report','comparison_report'):
   p.write_text(json.dumps({'schema':kind+'-1','status':'REVIEWED','reviewer':'human','source':'fixture',
     'findings':[{'id':'design-review','decision':'ACCEPTED','evidence':{'path':str(self.root/'device.kicad_sch'),'sha256':workflow.sha(self.root/'device.kicad_sch')}}]}), encoding='utf-8')
  if kind=='electrical_review':p.write_text(json.dumps({'status':'PASS'}), encoding='utf-8')
  if kind=='schematic_audit':p.write_text(json.dumps({'passed':True,'issues':[]}), encoding='utf-8')
  schemas={'placement_report':'placement-review-1','return_path_review':'return-path-review-1',
           'pinmux':'pinmux-review-1','power_budget':'power-budget-review-1'}
  if kind in schemas:p.write_text(json.dumps({'schema':schemas[kind],'status':'REVIEWED','reviewer':'human',
    'source':'datasheet','input_sha256':workflow.sha(self.root/'device.kicad_pcb'),
    'items':[{'id':'one','decision':'ACCEPTED','evidence':{'path':str(self.root/'device.kicad_sch'),'sha256':workflow.sha(self.root/'device.kicad_sch')}}]}), encoding='utf-8')
  if kind=='project_rules':
   import project_rules
   p=self.root/'project_rules.json';p.write_text(json.dumps(project_rules.create(self.root)), encoding='utf-8')
  return p
 def complete(self,n):
  for kind in workflow.STAGES[str(n)][1]:
   if kind=='board':p=self.root/'device.kicad_pcb'
   elif kind=='schematic':p=self.root/'device.kicad_sch'
   else:p=self.evidence_file(kind)
   workflow.record(self.root,self.data,str(n),kind,str(p))
  workflow.approve_stage(self.root,self.data,str(n),'human','checked',self.private)
 def test_stage_2_stays_approved_when_stage3_updates_same_board(self):
  self.complete(1);self.complete(2)
  (self.root/'device.kicad_pcb').write_text('board step 3', encoding='utf-8')
  self.assertTrue(workflow.approved(self.root,self.data,2)[0])
  self.complete(3)
  self.assertTrue(workflow.approved(self.root,self.data,3)[0])
 def test_stage_4_board_can_evolve(self):
  for n in (1,2,3):self.complete(n)
  (self.root/'device.kicad_pcb').write_text('board step 4', encoding='utf-8')
  self.complete(4)
  self.assertTrue(workflow.approved(self.root,self.data,4)[0])
 def test_hierarchical_sheet_tampering_invalidates(self):
  self.complete(1)
  (self.root/'sheets'/'power.kicad_sch').write_text('changed', encoding='utf-8')
  self.assertIn('tree changed',workflow.approved(self.root,self.data,1)[1])
 def test_project_or_custom_footprint_tampering_invalidates(self):
  self.complete(1)
  (self.root/'lib.pretty'/'p.kicad_mod').write_text('modified', encoding='utf-8')
  self.assertFalse(workflow.approved(self.root,self.data,1)[0])
 def test_project_file_tampering_invalidates(self):
  self.complete(1)
  (self.root/'device.kicad_pro').write_text('{"modified":true}', encoding='utf-8')
  self.assertTrue(workflow.approved(self.root,self.data,1)[0])
 def test_evidence_snapshot_immutable_after_source_edit(self):
  p=self.evidence_file('component_review')
  record=workflow.snapshot(self.root,'1','component_review',str(p))
  p.write_text('modified', encoding='utf-8')
  self.assertEqual(workflow.sha(self.root/record['path']),record['sha256'])
 def test_report_rejects_empty_fake(self):
  p=self.root/'erc.json';p.write_text('', encoding='utf-8')
  with self.assertRaisesRegex(ValueError,'machine-readable'):
   workflow.snapshot(self.root,1,'erc_report',str(p))
 def test_erc_bad_exit_rejected(self):
  p=self.root/'erc.json';p.write_text(json.dumps({'status':'PASS','exit_code':5,'violations':1,'kicad_cli_version':'9.0'}), encoding='utf-8')
  with self.assertRaises(ValueError):workflow.snapshot(self.root,1,'erc_report',str(p))
 def test_cli_approve_requires_user_token(self):
  self.complete(1)
  with self.assertRaises((ValueError,OSError)):
   workflow.approve_stage(self.root,self.data,'1','Agent','bad',self.root/'missing-private.pem')
 def test_short_secret_blocked(self):
  self.complete(1)
  with self.assertRaises((ValueError,OSError)):
   workflow.approve_stage(self.root,self.data,'1','Human','yes',self.root/'bad-key.pem')
 def test_external_release_allowed_or_workspace_release(self):
  self.assertEqual(pcba_release.prepare(self.root,self.root/'release')[0].name,'device.kicad_sch')
  self.assertEqual(pcba_release.prepare(self.root,self.root.parent/'another_release')[0].name,'device.kicad_sch')
 def test_stage5_zip_evidence(self):
  for n in (1,2,3,4):self.complete(n)
  out=self.root/'release';out.mkdir()
  (out/'fabrication').mkdir();(out/'fabrication'/'a.gbr').write_text('G', encoding='utf-8')
  (out/'assembly').mkdir();(out/'assembly'/'pnp.csv').write_text('P', encoding='utf-8')
  (out/'reports').mkdir();(out/'reports'/'drc.json').write_text('{}', encoding='utf-8')
  (out/'mechanical').mkdir();(out/'documentation').mkdir()
  fab=pcba_release.zip_package(out,'fab_package.zip',['fabrication'])
  ass=pcba_release.zip_package(out,'assembly_package.zip',['assembly','reports'])
  (out/'release_manifest.json').write_text(json.dumps({'source_schematic_sha256':workflow.sha(self.root/'device.kicad_sch'),
   'source_pcb_sha256':workflow.sha(self.root/'device.kicad_pcb'),'kicad_cli_version':'9.0',
   'files_sha256':{fab.name:workflow.sha(fab),ass.name:workflow.sha(ass)}}), encoding='utf-8')
  for kind,file in [('release_manifest','release_manifest.json'),('fab_package',fab.name),('assembly_package',ass.name)]:
   workflow.record(self.root,self.data,'5',kind,str(out/file))
  self.assertEqual(set(self.data['stages']['5']['evidence']),set(workflow.STAGES['5'][1]))
  # Stage 5 must be genuinely approvable with snapshotted companions.
  workflow.approve_stage(self.root,self.data,'5','manufacturing reviewer','release verified',self.private)
  self.assertTrue(workflow.approved(self.root,self.data,5)[0])
 def test_release_hierarchical_root(self):
  (self.root/'other.kicad_sch').write_text('irrelevant schematic', encoding='utf-8')
  self.assertEqual(pcba_release.prepare(self.root,self.root/'release')[0].name,'device.kicad_sch')
 def test_router_requires_explicit_target(self):
  d={'schema':'kicad-routing-input-v2.6','board':{},'nets':[]}
  with self.assertRaisesRegex(ValueError,'target'):route_run(d)
 def test_generic_requires_human_review(self):
  d={'schema':'kicad-routing-input-v2.6','target':'GENERIC_LOW_RISK','board':{},'nets':[]}
  with self.assertRaises(ValueError):route_run(d)
 def test_ripup_independent_errors(self):
  board={'bounds':[0,0,20,20],'layers':['F.Cu'],'obstacles':[],
         'outline_kind':'RECTANGLE_VERIFIED','geometry_status':'REVIEWED_CONSERVATIVE',
         'has_unmodeled_zones':False,'has_unmodeled_keepouts':False}
  nets=[{'name':'BAD','start':{'x':1.12,'y':5,'layer':'F.Cu'},'end':{'x':10,'y':5,'layer':'F.Cu'}},
        {'name':'GOOD','start':{'x':1,'y':10,'layer':'F.Cu'},'end':{'x':10,'y':10,'layer':'F.Cu'}}]
  result=plan(board,nets,Rule(grid=1),attempts=2)
  self.assertEqual(result['routes'][0]['status'],'UNROUTABLE')
  self.assertEqual(result['routes'][1]['status'],'CANDIDATE_ONLY')
 def test_drc_diff_detects_regression(self):
  before={'violations':[],'unconnected_items':[{'type':'unconnected','description':'protected A'}]}
  after={'violations':[{'type':'shorting_items','description':'new short'}],'unconnected_items':before['unconnected_items']}
  self.assertEqual(compare(before,after)['status'],'REJECTED')
 def test_drc_diff_no_new_unconnected(self):
  before={'violations':[],'unconnected_items':[{'type':'unconnected','description':'protected A'}]}
  after=copy.deepcopy(before)
  self.assertEqual(compare(before,after)['status'],'NO_REGRESSION')
 def test_drc_unknown_schema_fail_closed(self):
  with self.assertRaises(ValueError):compare({'violations':[]},{'violations':[]})

if __name__=='__main__':unittest.main()
