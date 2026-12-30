"""V2.9 user-reported security/provenance regressions using real producers."""
import hashlib,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
sys.path.insert(0,str(ROOT/'algorithms'))
import workflow,native_check,project_rules
from route import run as route_run

class V29(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
  self.root=Path(self.t.name)/'project';self.root.mkdir()
  self.external=Path(self.t.name)/'trust';self.external.mkdir()
  self.private=self.external/'private.pem';self.public=self.external/'public.pem'
  workflow.generate_keypair(self.private,self.public)
  keep={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP','COMSPEC')}
  self.env=patch.dict(os.environ,{**keep,'PCB_AGENT_PUBLIC_KEY_FILE':str(self.public)},clear=True)
  self.env.start();self.addCleanup(self.env.stop)
  (self.root/'project.kicad_sch').write_text('(kicad_sch)', encoding='utf-8')
  (self.root/'project.kicad_pcb').write_text('(kicad_pcb)', encoding='utf-8')
  (self.root/'project.kicad_pro').write_text('{}', encoding='utf-8')
  self.manifest=workflow.new_manifest('project')
 def stage(self,n):return self.manifest['stages'][str(n)]
 def complete_stage1(self):
  for k in workflow.STAGES['1'][1]:
   p=self.root/(k+'.txt')
   if k=='schematic':p=self.root/'project.kicad_sch'
   elif k=='erc_report':
    raw=self.root/'erc.native.json';raw.write_text(json.dumps({'sheets':[{'violations':[]}]}), encoding='utf-8')
    p.write_text(json.dumps({'kind':'ERC','kicad_cli_version':'9.0','exit_code':0,'violations':0,
     'status':'PASS','input_sha256':workflow.sha(self.root/'project.kicad_sch'),
     'native_report':raw.name,'native_report_sha256':workflow.sha(raw),'command':['kicad-cli']}), encoding='utf-8')
   elif k=='bom':p.write_text('Reference,Value,Footprint,MPN\nU1,ARM MCU,Package_QFP:LQFP48,TEST123\n', encoding='utf-8')
   elif k=='component_review':p.write_text(json.dumps({'schema':'component_review-1','status':'REVIEWED','reviewer':'Human','source':'fixture',
    'findings':[{'id':'U1','decision':'ACCEPTED','evidence':{'path':str(self.root/'project.kicad_sch'),'sha256':workflow.sha(self.root/'project.kicad_sch')}}]}), encoding='utf-8')
   elif k=='schematic_audit':p.write_text(json.dumps({'passed':True,'issues':[]}), encoding='utf-8')
   elif k in ('pinmux','power_budget'):
    source=self.root/'project.kicad_sch'
    p.write_text(json.dumps({'schema':{'pinmux':'pinmux-review-1','power_budget':'power-budget-review-1'}[k],
     'status':'REVIEWED','reviewer':'human','source':'fixture','items':[{'id':'U1','decision':'ACCEPTED',
       'evidence':{'path':str(source),'sha256':workflow.sha(source)}}]}), encoding='utf-8')
   else:p.write_text('reviewed '+k, encoding='utf-8')
   workflow.record(self.root,self.manifest,'1',k,str(p))
  workflow.approve_stage(self.root,self.manifest,'1','Human','reviewed',self.private)
 def test_agent_without_private_key_can_validate_and_record_stage2(self):
  self.complete_stage1()
  self.assertTrue(workflow.approved(self.root,self.manifest,1)[0])
  board=self.root/'project.kicad_pcb'
  workflow.record(self.root,self.manifest,'2','board',board)
  self.assertEqual(workflow.sha(board),self.stage(2)['evidence']['board']['sha256'])
  self.assertNotIn('PCB_AGENT_APPROVAL_TOKEN',os.environ)
 def test_agent_cannot_forge_approval_signature(self):
  self.complete_stage1()
  app=self.stage(1)['approval'];app['reviewer']='Fake'
  self.assertFalse(workflow.approved(self.root,self.manifest,1)[0])
 def test_missing_external_trust_anchor_fails_closed(self):
  self.complete_stage1()
  with patch.dict(os.environ,{},clear=True):
   self.assertFalse(workflow.approved(self.root,self.manifest,1)[0])
 def test_wrong_signer_rejected(self):
  self.complete_stage1()
  other_priv=self.external/'other_sk.pem';other_pub=self.external/'other_pk.pem'
  workflow.generate_keypair(other_priv,other_pub)
  with self.assertRaisesRegex(ValueError,'does not match'):
   workflow.approve_stage(self.root,self.manifest,'1','Other','another signature',other_priv)
 def test_drc_raw_unconnected_cannot_be_hidden(self):
  raw=self.root/'drc.native.json';raw.write_text(json.dumps({'violations':[],
   'schematic_parity':[],'unconnected_items':[{'type':'unconnected_items','description':'unconnected A'}]}), encoding='utf-8')
  report=self.root/'drc.json';report.write_text(json.dumps({'kind':'DRC','kicad_cli_version':'9.0',
   'exit_code':0,'violations':0,'status':'PASS','remaining_unconnected':[],
   'input_sha256':workflow.sha(self.root/'project.kicad_pcb'),
   'native_report':raw.name,'native_report_sha256':workflow.sha(raw),'command':['kicad-cli']}), encoding='utf-8')
  with self.assertRaisesRegex(ValueError,'remaining_unconnected mismatch'):
   workflow.validate_report('drc_report',report)
 def test_drc_baseline_summary_new_counts_cannot_be_forged(self):
  baseline={'violations':[],'schematic_parity':[],'unconnected_items':[]}
  after={'violations':[],'schematic_parity':[],'unconnected_items':[{'type':'unconnected_items','description':'new'}]}
  bp=self.root/'drc.baseline.json';bp.write_text(json.dumps(baseline), encoding='utf-8')
  rp=self.root/'drc.native.json';rp.write_text(json.dumps(after), encoding='utf-8')
  report=self.root/'drc.json';report.write_text(json.dumps({'kind':'DRC','status':'BASELINE_ACCEPTED','exit_code':5,'violations':0,
   'remaining_unconnected':[], 'new_violations':0,'new_unconnected':0,
   'baseline_sha256':hashlib.sha256(json.dumps(baseline,sort_keys=True).encode()).hexdigest(),
   'baseline_report':bp.name,'baseline_report_sha256':workflow.sha(bp),'kicad_cli_version':'9.0',
   'input_sha256':workflow.sha(self.root/'project.kicad_pcb'),
   'native_report':rp.name,'native_report_sha256':workflow.sha(rp),'command':['kicad-cli']}), encoding='utf-8')
  with self.assertRaises(ValueError):workflow.validate_report('drc_report',report)
 def test_rules_pro_and_dru_snapshot_together(self):
  self.complete_stage1()
  dru=self.root/'project.kicad_dru';dru.write_text('(rule foo)', encoding='utf-8')
  r=self.root/'project_rules.json';r.write_text(json.dumps(project_rules.create(self.root)), encoding='utf-8')
  self.stage(3)['evidence']['project_rules']=workflow.snapshot(self.root,'3','project_rules',r)
  ev=self.stage(3)['evidence']['project_rules']
  copied=Path(self.root/ev['path']).parent
  self.assertTrue((copied/'project.kicad_pro').exists())
  self.assertTrue((copied/'project.kicad_dru').exists())
  self.assertTrue(workflow.evidence_fresh(self.root,self.stage(3))[0])
  dru.write_text('(rule changed)', encoding='utf-8')
  self.assertFalse(workflow.evidence_fresh(self.root,self.stage(3))[0])
 def test_generic_low_risk_requires_explicit_allowlist(self):
  doc={'schema':'kicad-routing-input-v2.6','target':'GENERIC_LOW_RISK','generic_risk_reviewed':True,
       'board':{},'nets':[{'name':name} for name in ['SD_CK','SDMMC_D0','I2S_MCK','CAN_H','LVDS_P','HDMI_TX','PCIE_RX','MIPI_D0','ULPI_D1']]}
  result=route_run(doc)
  self.assertTrue(all(route['status']=='PROTECTED_SKIPPED' for route in result['routes']))
 def test_invalid_board_bound_evidence_rejected(self):
  p=self.root/'place.json'
  p.write_text(json.dumps({'schema':'placement-review-1','status':'REVIEWED','reviewer':'Human',
    'source':'datasheet','input_sha256':workflow.sha(self.root/'project.kicad_pcb'),
    'items':[{'id':'U1','decision':'ACCEPTED','evidence':'x'}]}), encoding='utf-8')
  with self.assertRaisesRegex(ValueError,'evidence'):workflow.validate_report('placement_report',p)

if __name__=='__main__':unittest.main()

class EvidenceHardening(unittest.TestCase):
 def test_empty_bom_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'bom.csv';p.write_text('Reference,Value,Footprint\n', encoding='utf-8')
   with self.assertRaisesRegex(ValueError,'BOM'):workflow.validate_report('bom',p)
 def test_arbitrary_zip_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'fab.zip';p.write_text('not a zip', encoding='utf-8')
   with self.assertRaises(ValueError):workflow.validate_report('fab_package',p)
 def test_empty_review_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'review.json'
   p.write_text(json.dumps({'schema':'routing_report-1','status':'REVIEWED','reviewer':'human',
    'source':'test','findings':[]}), encoding='utf-8')
   with self.assertRaisesRegex(ValueError,'findings'):workflow.validate_report('routing_report',p)
 def test_generator_emits_bound_evidence(self):
  from review_evidence import create
  with tempfile.TemporaryDirectory() as d:
   reference=Path(d)/'datasheet.txt';reference.write_text('verified', encoding='utf-8')
   doc=create('component_review','human','datasheet',[{'id':'U1','decision':'ACCEPTED','evidence':str(reference)}])
   self.assertEqual('component_review-1',doc['schema'])
   p=Path(d)/'review.json';p.write_text(json.dumps(doc), encoding='utf-8')
   workflow.validate_report('component_review',p)
   reference.write_text('changed', encoding='utf-8')
   with self.assertRaises(ValueError):workflow.validate_report('component_review',p)
 def test_unlisted_dru_invalidates_rule_manifest(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'board.kicad_pro').write_text('{}', encoding='utf-8')
   manifest=root/'rules.json';manifest.write_text(json.dumps(project_rules.create(root)), encoding='utf-8')
   workflow.validate_report('project_rules',manifest)
   (root/'board.kicad_dru').write_text('(rule)', encoding='utf-8')
   with self.assertRaisesRegex(ValueError,'all KiCad'):workflow.validate_report('project_rules',manifest)
 def test_new_signature_public_key_does_not_sign(self):
  with tempfile.TemporaryDirectory() as d:
   pr=Path(d)/'k';pu=Path(d)/'p'
   workflow.generate_keypair(pr,pu)
   with self.assertRaises(ValueError):workflow.generate_keypair(pr,pu)
   self.assertTrue(pr.read_text(encoding='utf-8').startswith('-----BEGIN PRIVATE KEY'))
   self.assertIn('PUBLIC KEY',pu.read_text(encoding='utf-8'))
