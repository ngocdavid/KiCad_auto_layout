import unittest, tempfile, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from embedded_schematic_audit import audit
from functional_group_constraints import build

XML='''<?xml version="1.0"?><export><components><comp ref="U1"><value>MCU</value><footprint>Test:QFP</footprint></comp><comp ref="C1"><value>100n</value><footprint>Test:C</footprint></comp><comp ref="J1"><value>DBG</value><footprint>Test:J</footprint></comp></components><nets><net name="VDD"><node ref="U1" pin="1"/><node ref="C1" pin="1"/></net><net name="SWD"><node ref="U1" pin="2"/><node ref="J1" pin="1"/></net></nets></export>'''
BLOCKS=['power_input','power_regulation','power_domains','processor','clock','reset_boot','program_debug','decoupling','external_interfaces','protection']
class EmbeddedTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name);self.xml=self.root/'net.xml';self.xml.write_text(XML, encoding='utf-8')
  self.m={'processor':{'family':'arm-mcu','mpn':'DEMO-ONLY','datasheet_revision':'demo'},'blocks':{x:{'status':'verified','evidence':'demo evidence','refs':[]} for x in BLOCKS},'power_domains':[{'name':'VDD','nominal_v':3.3,'max_current_ma':50,'source':'REG','evidence':'demo'}], 'critical_pin_assignments':[{'ref':'U1','pin':'2','signal':'SWDIO','peripheral':'SWD','net':'SWD','evidence':'demo'}]}
  self.path=self.root/'manifest.json'
 def save(self):self.path.write_text(json.dumps(self.m), encoding='utf-8')
 def test_valid_manifest_passes_structural_checks(self):
  self.save(); r=audit(self.xml,self.path);self.assertTrue(r['passed'],r['issues'])
 def test_missing_datasheet_fails(self):
  self.m['processor']['datasheet_revision']='';self.save();self.assertFalse(audit(self.xml,self.path)['passed'])
 def test_missing_power_domain_fails(self):
  self.m['power_domains']=[];self.save();self.assertIn('POWER_DOMAINS_REQUIRED',[x['code'] for x in audit(self.xml,self.path)['issues']])
 def test_none_power_values_do_not_crash(self):
  self.m['power_domains'][0]['nominal_v']=None;self.save();self.assertIn('POWER_VALUE_INVALID',[x['code'] for x in audit(self.xml,self.path)['issues']])
 def test_pin_mismatch_fails(self):
  self.m['critical_pin_assignments'][0]['net']='OTHER';self.save();self.assertIn('PIN_NET_MISMATCH',[x['code'] for x in audit(self.xml,self.path)['issues']])
 def test_soc_extra_blocks_required(self):
  self.m['processor']['family']='arm-soc';self.save();self.assertIn('BLOCK_MISSING',[x['code'] for x in audit(self.xml,self.path)['issues']])
 def test_block_unknown_ref_fails(self):
  self.m['blocks']['processor']['refs']=['U99'];self.save();self.assertIn('BLOCK_UNKNOWN_REF',[x['code'] for x in audit(self.xml,self.path)['issues']])
 def test_group_assignment_and_soft_pairs(self):
  self.m['blocks']['processor']['refs']=['U1','C1'];self.m['blocks']['program_debug']['refs']=['J1']
  self.m['placement_relations']=[{'a':'U1','b':'C1','target_max_mm':3,'evidence':'reviewed'}]
  self.m['mechanically_locked_refs']=['J1'];self.save()
  out=build(self.xml,self.path);self.assertTrue(out['ready_for_review'])
  self.assertEqual(out['constraints']['groups']['C1'],'processor');self.assertEqual(out['constraints']['locked_refs'],['J1'])
  self.assertEqual(out['constraints']['proximity_pairs'],[['U1','C1',3.0]])
 def test_unassigned_reported(self):
  self.m['blocks']['processor']['refs']=['U1'];self.save();self.assertEqual(build(self.xml,self.path)['review']['unassigned_refs'],['C1','J1'])
 def test_conflicting_group_reported(self):
  self.m['blocks']['processor']['refs']=['U1'];self.m['blocks']['clock']['refs']=['U1'];self.save();self.assertFalse(build(self.xml,self.path)['ready_for_review'])
 def test_bad_placement_relation_rejected(self):
  self.m['placement_relations']=[{'a':'U1','b':'C1','target_max_mm':-1,'evidence':'ok'}];self.save()
  self.assertFalse(build(self.xml,self.path)['ready_for_review'])
 def test_missing_relation_evidence_rejected(self):
  self.m['placement_relations']=[{'a':'U1','b':'C1','target_max_mm':3}];self.save()
  self.assertFalse(build(self.xml,self.path)['ready_for_review'])
if __name__=='__main__':unittest.main()
