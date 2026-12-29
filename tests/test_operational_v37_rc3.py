import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / 'examples/routing_quality_demo/baseline.kicad_pcb'

class OperationalRC3(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = dict(os.environ, PYTHONSAFEPATH='1')
        self.env.pop('PYTHONPATH', None)
    def run_cli(self, script, *args):
        return subprocess.run([sys.executable, str(ROOT/'scripts'/script), *map(str,args)], cwd=self.root, env=self.env, capture_output=True, encoding='utf-8', timeout=30)
    def report(self, script, args, code):
        out=self.root/'new'/'nested'/'report.json'
        result=self.run_cli(script,*args,'-o',out)
        self.assertEqual(result.returncode,code,result.stderr)
        raw=out.read_bytes();self.assertTrue(raw.endswith(b'\n'));json.loads(raw)
        again=self.run_cli(script,*args,'-o',out)
        self.assertNotEqual(again.returncode,0);self.assertEqual(out.read_bytes(),raw)
    def test_quality_nested_safe_path(self):
        self.report('quality.py',[BOARD],0)
    def test_smoke_nested_safe_path(self):
        self.report('native_smoke_v37.py',[BOARD,'--kicad-cli',self.root/'missing-cli'],2)
    def test_benchmark_nested_safe_path(self):
        self.report('benchmark_v37.py',[BOARD,'--project',self.root,'--repeats','1'],0)
    def test_qualification_nested_safe_path(self):
        fixtures=self.root/'fixtures'
        result=self.run_cli('compiler_fixtures_v37.py',fixtures)
        self.assertEqual(result.returncode,0,result.stderr)
        self.report('native_qualification_v37.py',[fixtures/'manifest.json','--partial','--kicad-cli',self.root/'missing-cli'],2)
    def test_skillctl_safe_path(self):
        result=self.run_cli('skillctl.py','--help');self.assertEqual(result.returncode,0,result.stderr)
    def test_policy_identity(self):
        sys.path.insert(0,str(ROOT))
        from evidence_engine.lifecycle import policy_stamp
        self.assertEqual(policy_stamp(),{'policy_sha256':'c1cf9237bedfcc7f011d188b6a82bce7abe5de4c791ba796d17fa19cfe8d6bdd','validator_sha256':'7cc37fd4ba070ff0d126e37ac8ca06fbd00aeebbe5bceeb08329768e3ec8fb5c'})
