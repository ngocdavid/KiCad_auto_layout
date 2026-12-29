import importlib.util,json,tempfile,unittest,os,base64
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def module(name,script):
 spec=importlib.util.spec_from_file_location(name,ROOT/'scripts'/script);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
w=module('workflow_test','workflow.py');bom=module('bom_test','bom_audit.py');route=module('route_test','routing_proposals.py')

class TestV22(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  self.data=w.new_manifest('test')
  self.private=Path(self.tmp.name).parent/(Path(self.tmp.name).name+'-sk.pem')
  self.public=Path(self.tmp.name).parent/(Path(self.tmp.name).name+'-pk.pem')
  w.generate_keypair(self.private,self.public)
  self.addCleanup(lambda:self.private.unlink(missing_ok=True));self.addCleanup(lambda:self.public.unlink(missing_ok=True))
  self._old_public=os.environ.get('PCB_AGENT_PUBLIC_KEY_FILE');os.environ['PCB_AGENT_PUBLIC_KEY_FILE']=str(self.public)
  self.addCleanup(lambda:os.environ.pop('PCB_AGENT_PUBLIC_KEY_FILE',None) if self._old_public is None else os.environ.__setitem__('PCB_AGENT_PUBLIC_KEY_FILE',self._old_public))
 def evidence(self,n):
  st=self.data['stages'][str(n)]
  for k in w.STAGES[str(n)][1]:
   f=self.root/f'{n}-{k}.txt';f.write_text(f'{n} {k}', encoding='utf-8')
   if k in ('component_review','footprint_review','mechanical_review','routing_report','comparison_report'):
    source=self.root/'source-reference.txt';source.write_text('fixed fixture', encoding='utf-8')
    f.write_text(json.dumps({'schema':k+'-1','status':'REVIEWED','reviewer':'Human','source':'fixture',
      'findings':[{'id':'review1','decision':'ACCEPTED','evidence':{'path':str(source),'sha256':w.sha(source)}}]}), encoding='utf-8')
   if k in ('pinmux','power_budget','placement_report','return_path_review'):
    doc={'schema':{'pinmux':'pinmux-review-1','power_budget':'power-budget-review-1',
     'placement_report':'placement-review-1','return_path_review':'return-path-review-1'}[k],
     'status':'REVIEWED','reviewer':'Human','source':'fixture','items':[{'id':'test',
     'decision':'ACCEPTED','evidence':{'path':str(self.root/f'{n}-schematic.txt'),
     'sha256':w.sha(self.root/f'{n}-schematic.txt') if (self.root/f'{n}-schematic.txt').is_file() else 'a'*64}}]}
    if k in ('placement_report','return_path_review'):
     board=self.root/f'{n}-board.txt'
     doc['input_sha256']=w.sha(board) if board.is_file() else 'a'*64
    source=self.root/'source-reference.txt';source.write_text('fixed fixture', encoding='utf-8')
    doc['items'][0]['evidence']={'path':str(source),'sha256':w.sha(source)}
    f.write_text(json.dumps(doc), encoding='utf-8')
   if k=='release_manifest':
    source=self.root/'release-data.txt';source.write_text('release', encoding='utf-8')
    f.write_text(json.dumps({'source_schematic_sha256':'a'*64,'source_pcb_sha256':'b'*64,'kicad_cli_version':'9.0',
      'files_sha256':{source.name:w.sha(source)}}), encoding='utf-8')
   if k in ('fab_package','assembly_package'):
    import zipfile
    f=self.root/(k+'.zip')
    with zipfile.ZipFile(f,'w') as z:z.writestr('file.txt','content')
   if k=='project_rules':
    pro=self.root/'test.kicad_pro';pro.write_text('{}', encoding='utf-8')
    f=self.root/'project_rules.json'
    f.write_text(json.dumps({'schema':'kicad-project-rules-1','files':[{'path':pro.name,'sha256':w.sha(pro)}]}), encoding='utf-8')
   if k in ('erc_report','drc_report'):
    raw={'sheets':[{'violations':[]}]} if k=='erc_report' else {'violations':[],'unconnected_items':[],'schematic_parity':[]}
    raw_path=self.root/f'{n}-{k}.native.json';raw_path.write_text(json.dumps(raw), encoding='utf-8')
    f.write_text(json.dumps({'kind':'ERC' if k=='erc_report' else 'DRC','status':'PASS',
     'exit_code':0,'kicad_cli_version':'9.0','violations':0,'native_report':raw_path.name,
     'native_report_sha256':w.sha(raw_path),'input_sha256':'a'*64,'command':['kicad-cli'],'remaining_unconnected':[]}), encoding='utf-8')
   if k=='project_rules':
    st['evidence'][k]=w.snapshot(self.root,n,k,f)
   else:
    path,h=w.relative_path(self.root,f.name);st['evidence'][k]={'path':path,'sha256':h}
  digest=w.fingerprint(st['evidence']);tree_hash=(self.data.get('source_tree') or {}).get('sha256','')
  from cryptography.hazmat.primitives import serialization
  private=serialization.load_pem_private_key(self.private.read_bytes(),password=None)
  proof=base64.b64encode(private.sign(w.approval_message(n,digest,tree_hash,'test reviewer','tested','fixture-utc').encode())).decode()
  st['approval']={'reviewer':'test reviewer','note':'tested','digest':digest,'method':'ed25519','signature':proof,'utc':'fixture-utc'}
 def test_approval_requires_existing(self):
  ok,_=w.approved(self.root,self.data,1);self.assertFalse(ok)
 def test_approval_after_evidence(self):
  self.evidence(1);self.assertTrue(w.approved(self.root,self.data,1)[0])
 def test_hash_tamper_invalidates(self):
  self.evidence(1);(self.root/'1-bom.txt').write_text('modified', encoding='utf-8')
  ok,why=w.approved(self.root,self.data,1);self.assertFalse(ok);self.assertIn('changed',why)
 def test_missing_evidence(self):
  self.evidence(1);self.data['stages']['1']['evidence'].pop('bom')
  self.assertFalse(w.approved(self.root,self.data,1)[0])
 def test_path_traversal(self):
  with self.assertRaises(ValueError):w.relative_path(self.root,'../not-here')
 def test_approval_fingerprint(self):
  self.evidence(1);self.data['stages']['1']['evidence']['bom']['sha256']='bad'
  self.assertFalse(w.approved(self.root,self.data,1)[0])
 def test_stage_chain(self):
  for i in range(1,6):
   self.evidence(i);self.assertTrue(w.approved(self.root,self.data,i)[0])
 def test_bom_audit(self):
  f=self.root/'bom.csv';f.write_text('Reference,Value,Footprint,MPN\nR1,10k,Resistor_SMD:R_0603,RC0603\nC1,100n,,\n', encoding='utf-8')
  result=bom.audit(f);self.assertEqual(result['rows'],2);self.assertEqual(len(result['findings']),2)
 def test_bom_good(self):
  f=self.root/'bom.csv';f.write_text('Reference,Value,Footprint,MPN\nR1,10k,R_0603,RC0603\n', encoding='utf-8')
  self.assertTrue(bom.audit(f)['pass'])
 def test_shortcut_only_45(self):
  r=route.candidate([[0,0],[2,0],[2,2]]);self.assertEqual(len(r['candidate_shortcuts']),1)
 def test_shortcut_no_shortening(self):
  r=route.candidate([[0,0],[1,0],[2,0]]);self.assertEqual(len(r['candidate_shortcuts']),0)
 def test_shortcut_not_legal(self):
  r=route.candidate([[0,0],[2,0],[2,1]]);self.assertEqual(len(r['candidate_shortcuts']),0)

if __name__=='__main__':unittest.main()
