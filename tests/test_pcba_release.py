import importlib.util,tempfile,unittest
from pathlib import Path
path=Path(__file__).resolve().parents[1]/'scripts'/'pcba_release.py'
spec=importlib.util.spec_from_file_location('pcba_release',path);import sys
sys.path.insert(0,str(path.parent));mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class ReleaseTests(unittest.TestCase):
 def test_project_detection(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'a.kicad_pro').write_text('{}', encoding='utf-8');(root/'a.kicad_sch').write_text('dummy', encoding='utf-8');(root/'a.kicad_pcb').write_text('dummy', encoding='utf-8')
   s,b=mod.prepare(root,root.parent/'release-test');self.assertEqual(s.name,'a.kicad_sch');self.assertEqual(b.name,'a.kicad_pcb')
 def test_export_allowed_only_in_release_area(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'a.kicad_pro').write_text('{}', encoding='utf-8');(root/'a.kicad_sch').write_text('dummy', encoding='utf-8');(root/'a.kicad_pcb').write_text('dummy', encoding='utf-8')
   self.assertEqual(mod.prepare(root,root/'release')[0].name,'a.kicad_sch')
   with self.assertRaises(ValueError):mod.prepare(root,root/'untracked-output')
