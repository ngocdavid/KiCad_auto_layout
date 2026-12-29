import unittest,json,tempfile,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from candidate_import_core import apply

class ApplyGuards(unittest.TestCase):
 def setup_files(self,root):
  source=root/'project';source.mkdir();(source/'board.kicad_pcb').write_text('dummy synthetic board', encoding='utf-8')
  sha=hashlib.sha256((source/'board.kicad_pcb').read_bytes()).hexdigest()
  doc={'schema':'kicad-routing-candidates-v2.6','all_routed':True,'source_sha256':sha,'routes':[{'net':'N1','status':'CANDIDATE_ONLY','segments':[],'vias':[]}]}
  fp=root/'candidates.json';fp.write_text(json.dumps(doc), encoding='utf-8');return source,fp,doc
 def test_non_destructive_dry_run(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);src,fp,doc=self.setup_files(root)
   ans=apply(src,root/'staging','board.kicad_pcb',fp)
   self.assertEqual(ans['status'],'DRY_RUN');self.assertFalse((root/'staging').exists())
 def test_stale_hash_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);src,fp,doc=self.setup_files(root);doc['source_sha256']='0'*64;fp.write_text(json.dumps(doc), encoding='utf-8')
   with self.assertRaises(ValueError):apply(src,root/'staging','board.kicad_pcb',fp)
 def test_via_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);src,fp,doc=self.setup_files(root);doc['routes'][0]['vias']=[{'x':1,'y':1}];fp.write_text(json.dumps(doc), encoding='utf-8')
   with self.assertRaises(ValueError):apply(src,root/'staging','board.kicad_pcb',fp)
 def test_overwrite_source_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);src,fp,doc=self.setup_files(root)
   with self.assertRaises(ValueError):apply(src,src,'board.kicad_pcb',fp)
 def test_path_traversal_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);src,fp,doc=self.setup_files(root)
   with self.assertRaises(ValueError):apply(src,root/'staging','../board.kicad_pcb',fp)

if __name__=='__main__':unittest.main()
