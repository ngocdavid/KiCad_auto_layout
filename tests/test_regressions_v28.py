"""V2.8 regression tests exercise real producers and approval trust boundaries."""
import os,json,sys,hashlib,hmac,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'algorithms'))
import workflow,native_check
from drc_diff import compare
from route import run as route_run
from embedded_schematic_audit import audit
from test_embedded_workflow import XML,BLOCKS

class TestV28(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
  (self.root/'device.kicad_sch').write_text('(root)', encoding='utf-8')
  (self.root/'device.kicad_pcb').write_text('board', encoding='utf-8')
  (self.root/'device.kicad_pro').write_text('{}', encoding='utf-8')
  self.d=workflow.new_manifest('device')
  self.private=self.root.parent/(self.root.name+'-private.pem');self.public=self.root.parent/(self.root.name+'-public.pem')
  workflow.generate_keypair(self.private,self.public)
  self.addCleanup(lambda:self.private.unlink(missing_ok=True));self.addCleanup(lambda:self.public.unlink(missing_ok=True))
  env=patch.dict(os.environ,{'PCB_AGENT_PUBLIC_KEY_FILE':str(self.public)});env.start();self.addCleanup(env.stop)
 def audit_output(self):
  xml=self.root/'n.xml';xml.write_text(XML, encoding='utf-8')
  manifest=self.root/'manifest.json'
  manifest.write_text(json.dumps({'processor':{'family':'arm-mcu','mpn':'MOCK123','datasheet_revision':'revA'},
   'blocks':{b:{'status':'verified','evidence':'fixture', 'refs':[]} for b in BLOCKS},
   'power_domains':[{'name':'VDD','nominal_v':3.3,'max_current_ma':100,'source':'REG','evidence':'fixture'}],
   'critical_pin_assignments':[{'ref':'U1','pin':'2','signal':'SWDIO','peripheral':'SWD','net':'SWD','evidence':'fixture'}]}), encoding='utf-8')
  output=self.root/'audit.json';output.write_text(json.dumps(audit(xml,manifest)), encoding='utf-8')
  return output
 def test_real_schematic_audit_passes_workflow_validation(self):
  workflow.validate_report('schematic_audit',self.audit_output())
 def test_schematic_audit_failed_rejected(self):
  p=self.audit_output();doc=json.loads(p.read_text(encoding='utf-8'));doc['passed']=False;p.write_text(json.dumps(doc), encoding='utf-8')
  with self.assertRaises(ValueError):workflow.validate_report('schematic_audit',p)
 def test_project_config_not_pinned_by_stage1(self):
  before=workflow.tree_digest(workflow.source_tree(self.root))
  (self.root/'device.kicad_pro').write_text('{"net_classes":true}', encoding='utf-8')
  self.assertEqual(before,workflow.tree_digest(workflow.source_tree(self.root)))
 def test_nested_build_footprints_pinned(self):
  directory=self.root/'custom'/'build'/'module.pretty';directory.mkdir(parents=True)
  (directory/'socket.kicad_mod').write_text('(footprint)', encoding='utf-8')
  self.assertIn('custom/build/module.pretty/socket.kicad_mod',workflow.source_tree(self.root))
 def test_erc_nested_sheet_violation(self):
  raw={'sheets':[{'path':'/','violations':[]},{'path':'/Power','violations':[{'type':'pin_not_connected'}]}]}
  with self.assertRaises(ValueError):native_check.make_report('ERC','9.0',5,raw)
 def test_erc_nested_sheets_clean(self):
  self.assertEqual(native_check.make_report('ERC','9.0',0,{'sheets':[{'violations':[]}]})['status'],'PASS')
 def test_drc_parity_added_rejected(self):
  before={'violations':[],'unconnected_items':[],'schematic_parity':[]}
  after={**before,'schematic_parity':[{'type':'footprint_mismatch','description':'changed'}]}
  self.assertEqual(compare(before,after)['status'],'REJECTED')
 def test_review_template(self):
  raw={'violations':[],'unconnected_items':[{'type':'unconnected','description':'A'}],'schematic_parity':[]}
  self.assertEqual(native_check.review_template(raw)['remaining_unconnected'][0]['reason'],'')
 def test_evidence_needs_matching_board_sha(self):
  workflow.snapshot(self.root,'3','board','device.kicad_pcb')
  self.d['stages']['3']['evidence']['board']=workflow.snapshot(self.root,'3','board','device.kicad_pcb')
  report=self.root/'drc.json';report.write_text(json.dumps({'kind':'DRC','status':'PASS','exit_code':0,'kicad_cli_version':'9.0',
  'violations':0,'input_sha256':'0'*64,'native_report_sha256':'1'*64,'command':['kicad-cli']}), encoding='utf-8')
  with patch.object(workflow,'approved',return_value=(True,'')):
   with self.assertRaisesRegex(ValueError,'different board'):
    workflow.record(self.root,self.d,'3','drc_report',report)
 def test_drc_summary_checks_input_sha(self):
  path=self.root/'drc.json';path.write_text(json.dumps({'kind':'DRC','status':'PASS','exit_code':0,'kicad_cli_version':'9.0','violations':0}), encoding='utf-8')
  with self.assertRaisesRegex(ValueError,'input_sha256'):
   workflow.validate_report('drc_report',path)
 def test_hmac_reverification_catches_tamper(self):
  for kind in workflow.STAGES['1'][1]:
   path=self.root/(kind+'.json')
   if kind=='schematic':path=self.root/'device.kicad_sch'
   elif kind=='schematic_audit':path=self.audit_output()
   elif kind=='erc_report':
    raw_file=self.root/'erc_report.native.json';raw_file.write_text(json.dumps({'sheets':[{'violations':[]}]}), encoding='utf-8')
    path.write_text(json.dumps({'kind':'ERC','status':'PASS','exit_code':0,'kicad_cli_version':'9.0','violations':0,
     'input_sha256':workflow.sha(self.root/'device.kicad_sch'),'native_report_sha256':workflow.sha(raw_file),'native_report':raw_file.name,'command':['kicad-cli']}), encoding='utf-8')
   elif kind in ('pinmux','power_budget'):
    path.write_text(json.dumps({'schema':{'pinmux':'pinmux-review-1','power_budget':'power-budget-review-1'}[kind],
      'status':'REVIEWED','reviewer':'human','source':'datasheet','items':[{'id':'test','decision':'ACCEPTED','evidence':{'path':str(self.root/'device.kicad_sch'),'sha256':workflow.sha(self.root/'device.kicad_sch')}}]}), encoding='utf-8')
   elif kind=='bom':path.write_text('Reference,Value,Footprint,MPN\nU1,Test,Package:QFP,TEST123\n', encoding='utf-8')
   elif kind=='component_review':path.write_text(json.dumps({'schema':'component_review-1','status':'REVIEWED','reviewer':'Human','source':'fixture',
     'findings':[{'id':'C1','decision':'ACCEPTED','evidence':{'path':str(self.root/'device.kicad_sch'),'sha256':workflow.sha(self.root/'device.kicad_sch')}}]}), encoding='utf-8')
   else:path.write_text('source', encoding='utf-8')
   workflow.record(self.root,self.d,'1',kind,path)
  workflow.approve_stage(self.root,self.d,'1','trusted human','reviewed',self.private)
  self.assertTrue(workflow.approved(self.root,self.d,1)[0])
  self.d['stages']['1']['approval']['reviewer']='Mallory'
  self.assertFalse(workflow.approved(self.root,self.d,1)[0])
  self.d['stages']['1']['approval']['signature']='forged'
  self.assertFalse(workflow.approved(self.root,self.d,1)[0])
  self.d['stages']['1']['approval']['signature']=''
  self.assertFalse(workflow.approved(self.root,self.d,1)[0])
  with patch.dict(os.environ,{},clear=True):self.assertFalse(workflow.approved(self.root,self.d,1)[0])
 def test_generic_sensitive_net_protected(self):
  doc={'schema':'kicad-routing-input-v2.6','target':'GENERIC_LOW_RISK','generic_risk_reviewed':True,
   'board':{},'nets':[{'name':'USB_DP'}]}
  result=route_run(doc)
  self.assertEqual(result['routes'][0]['status'],'PROTECTED_SKIPPED')
 def test_review_schema_cannot_be_bare_status(self):
  p=self.root/'placement.json';p.write_text('{"status":"REVIEWED"}', encoding='utf-8')
  with self.assertRaises(ValueError):workflow.validate_report('placement_report',p)

if __name__=='__main__':unittest.main()

class NativeArtifactBinding(unittest.TestCase):
 def test_fake_summary_without_native_raw_rejected(self):
  with tempfile.TemporaryDirectory() as directory:
   p=Path(directory)/'erc.json'
   p.write_text(json.dumps({'kind':'ERC','status':'PASS','exit_code':0,'kicad_cli_version':'9.0',
    'input_sha256':'a'*64,'native_report_sha256':'b'*64,'native_report':'missing.native.json',
    'command':['kicad-cli'],'violations':0}), encoding='utf-8')
   with self.assertRaisesRegex(ValueError,'Native KiCad report missing'):
    workflow.validate_report('erc_report',p)
 def test_false_summary_with_violations_rejected(self):
  with tempfile.TemporaryDirectory() as directory:
   d=Path(directory);raw=d/'erc.native.json'
   raw.write_text(json.dumps({'sheets':[{'violations':[{'type':'unconnected'}]}]}), encoding='utf-8')
   p=d/'erc.json';p.write_text(json.dumps({'kind':'ERC','status':'PASS','exit_code':0,
    'kicad_cli_version':'9.0','input_sha256':'a'*64,
    'native_report_sha256':workflow.sha(raw),'native_report':raw.name,
    'command':['kicad-cli'],'violations':0}), encoding='utf-8')
   with self.assertRaisesRegex(ValueError,'Native violation count mismatch'):
    workflow.validate_report('erc_report',p)
