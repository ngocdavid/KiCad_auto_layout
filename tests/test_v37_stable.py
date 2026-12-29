import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
import compiler_advanced_v37 as advanced
from constraint_compiler.compiler import compile_profile
import workflow, bom_audit, doctor

class Stable37(unittest.TestCase):
    def test_all_26_candidate_bytes_identical(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'fixtures';m=advanced.generate(out)
            for c in m['cases']:
                with self.subTest(case=c['profile']):
                    p=json.loads((out/c['profile']).read_text(encoding='utf-8'))
                    p['kicad_major']=9;old,_=compile_profile(p)
                    p['kicad_major']=10;new,report=compile_profile(p)
                    self.assertEqual(old,new);self.assertEqual(new,(out/c['board']).with_name('candidate.kicad_dru').read_text(encoding='utf-8'))
                    self.assertEqual(report['target_kicad_major'],10);self.assertEqual(report['status'],'CANDIDATE_UNVALIDATED')
    def test_bom_refs(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bom.csv';p.write_text('Refs,Value,Footprint,Qty,DNP,MPN\nR1,10k,R_0603,1,,ABC\n',encoding='utf-8')
            workflow.validate_report('bom',p);self.assertTrue(bom_audit.audit(p)['pass'])
    def test_bom_missing_or_empty(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bom.csv'
            for data in ('Value,Footprint\n10k,R_0603\n','Refs,Value,Footprint\n'):
                p.write_text(data,encoding='utf-8')
                with self.assertRaises(ValueError):workflow.validate_report('bom',p)
    def test_safe_path_legacy_cli(self):
        env=dict(os.environ,PYTHONSAFEPATH='1');env.pop('PYTHONPATH',None)
        for name in ('apply_routes','embedded_schematic_audit','functional_group_constraints','native_smoke_v361','native_smoke_v362','route_core','routing_regression_check','routing_style_extract','schematic_pcb_parity','doctor','native_worker'):
            with self.subTest(name=name):
                r=subprocess.run([sys.executable,*(['-P'] if sys.version_info>=(3,11) else []),str(ROOT/'scripts'/f'{name}.py'),'--help'],env=env,capture_output=True,timeout=15)
                self.assertEqual(r.returncode,0,r.stderr.decode(errors='replace'))
    def test_doctor_explicit_interpreter_no_fallback(self):
        with patch.object(doctor,'invoke',side_effect=RuntimeError('no binding')) as call,patch.object(doctor,'probe',return_value={'native_cli':'NOT_FOUND'}):
            result=doctor.diagnose(interpreter='/explicit/python')
            self.assertEqual(call.call_count,1);self.assertEqual(result['native_interpreter'],'/explicit/python');self.assertFalse(result['native_discovered'])
    def test_doctor_suggestion_not_selected(self):
        with patch.dict(os.environ,{'PCB_AGENT_KICAD_PYTHON':''}),patch.object(doctor.sys,'prefix','/venv'),patch.object(doctor.sys,'base_prefix','/base'),patch.object(doctor.sys,'platform','linux'),patch.object(doctor.Path,'is_file',return_value=True),patch.object(doctor,'probe',return_value={'native_cli':'AVAILABLE'}),patch.object(doctor,'invoke',side_effect=[RuntimeError('no binding'),{'status':'AVAILABLE','load_board_api':True}]):
            r=doctor.diagnose();self.assertEqual(r['native_interpreter_suggestion']['path'],'/usr/bin/python3');self.assertFalse(r['native_discovered'])
