"""V3.9 regressions: Plugin packaging, unified skillctl CLI, KiCad 10 visual review, Jobsets, Variants, BOM DNP."""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]

import bom_audit
import kicad_capabilities
import pcba_release
import visual_review
from common.path_utils import resolve_path


def _py_cmd(script, *args):
    safe = ['-P'] if sys.version_info >= (3, 11) else []
    return [sys.executable, *safe, str(ROOT / 'scripts' / script), *map(str, args)]


class PluginPackagingV39(unittest.TestCase):
    def test_plugin_manifest_and_skill_entrypoints(self):
        manifest = json.loads((ROOT / 'plugin.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['name'], 'kicad-auto-layout')
        self.assertTrue(manifest['version'].startswith('3.'))
        self.assertTrue((ROOT / 'rules/AGENTS.md').is_file())
        self.assertTrue((ROOT / 'SKILL.md').is_file())
        self.assertTrue((ROOT / 'skills/kicad-auto-layout/SKILL.md').is_file())
        for skill_path in (ROOT / 'SKILL.md', ROOT / 'skills/kicad-auto-layout/SKILL.md'):
            txt = skill_path.read_text(encoding='utf-8')
            self.assertTrue(txt.startswith('---\n'))
            self.assertIn('name: kicad-auto-layout', txt)
        mcp = json.loads((ROOT / 'mcp_config.example.json').read_text(encoding='utf-8'))
        self.assertIn('mcpServers', mcp)

    def test_safe_path_new_and_updated_clis(self):
        env = dict(os.environ, PYTHONSAFEPATH='1')
        env.pop('PYTHONPATH', None)
        for script in ('skillctl.py', 'visual_review.py', 'pcba_release.py', 'bom_audit.py', 'kicad_capabilities.py'):
            with self.subTest(script=script):
                r = subprocess.run(_py_cmd(script, '--help'), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
                self.assertEqual(r.returncode, 0, r.stderr)

    def test_skillctl_unified_layout_proxy(self):
        env = dict(os.environ, PYTHONSAFEPATH='1')
        env.pop('PYTHONPATH', None)
        with tempfile.TemporaryDirectory() as td:
            out_plan = Path(td) / 'plan.json'
            out_opt = Path(td) / 'opt.json'
            model = ROOT / 'examples/layout_v38_demo/reviewed_model.json'
            r1 = subprocess.run(_py_cmd('skillctl.py', 'layout', 'plan', model, '-o', out_plan), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertEqual(json.loads(out_plan.read_text(encoding='utf-8'))['status'], 'CANDIDATE_ONLY')
            r2 = subprocess.run(_py_cmd('skillctl.py', 'layout', 'optimize', model, '--attempts', '2', '-o', out_opt), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertEqual(json.loads(out_opt.read_text(encoding='utf-8'))['status'], 'OPTIMIZED_PREVIEW')


class VisualReviewV39(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = resolve_path(self.tmp.name)
        self.board = self.root / 'board.kicad_pcb'
        self.sch = self.root / 'board.kicad_sch'
        self.board.write_text('(kicad_pcb (version 20260206))\n', encoding='utf-8')
        self.sch.write_text('(kicad_sch (version 20250114))\n', encoding='utf-8')

    def test_dry_run_plan_includes_renders_svg_and_variant(self):
        rep = visual_review.run_visual_review(
            self.board, self.root / 'review/vis', project=self.root,
            schematic=self.sch, variant='PROD_A', iso=True, dry_run=True,
        )
        self.assertEqual(rep['status'], 'DRY_RUN')
        self.assertFalse(rep['approval'])
        self.assertEqual(rep['variant'], 'PROD_A')
        self.assertEqual(len(rep['commands']), 6)
        self.assertTrue(all('--variant' in c and 'PROD_A' in c for c in rep['commands']))
        self.assertFalse((self.root / 'review/vis').exists())

    def test_missing_cli_returns_not_tested(self):
        rep = visual_review.run_visual_review(
            self.board, self.root / 'review/vis', project=self.root,
            cli='definitely-missing-kicad-cli-v39',
        )
        self.assertEqual(rep['status'], 'NOT_TESTED')
        self.assertFalse(rep['approval'])
        self.assertFalse((self.root / 'review/vis').exists())

    def test_rejects_unsafe_output_locations(self):
        for bad in (self.root / 'outside-review', self.root / '.pcb-agent-evidence/vis', self.root / 'release/vis'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                visual_review.validate_out_dir(bad, project=self.root, inputs=(self.board,))

    def test_mock_execution_generates_hashed_artifacts_and_preserves_source(self):
        out = self.root / 'review/vis_run'

        def fake_run(cmd, **kwargs):
            if cmd[1] == 'version':
                return subprocess.CompletedProcess(cmd, 0, '10.0.9 MOCK\n', '')
            o_idx = cmd.index('-o') + 1
            target = Path(cmd[o_idx])
            if cmd[1] == 'sch' and cmd[2] == 'export':
                target.mkdir(parents=True, exist_ok=True)
                (target / 'board.svg').write_text('<svg/>', encoding='utf-8')
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b'PNG_OR_SVG_FIXTURE')
            return subprocess.CompletedProcess(cmd, 0, 'ok', '')

        with patch.object(visual_review.shutil, 'which', return_value='/mock/kicad-cli'), patch.object(visual_review.subprocess, 'run', side_effect=fake_run):
            rep = visual_review.run_visual_review(self.board, out, project=self.root, schematic=self.sch, iso=True)
        self.assertEqual(rep['status'], 'VISUAL_ARTIFACTS_READY_REVIEW_REQUIRED')
        self.assertTrue(rep['source_unchanged'])
        self.assertFalse(rep['approval'])
        self.assertEqual(len(rep['artifacts']), 6)
        self.assertTrue((out / 'visual_review.json').is_file())
        # Refuses overwrite on non-empty output dir
        with patch.object(visual_review.shutil, 'which', return_value='/mock/kicad-cli'), patch.object(visual_review.subprocess, 'run', side_effect=fake_run):
            with self.assertRaises(ValueError):
                visual_review.run_visual_review(self.board, out, project=self.root)

    def test_skillctl_visual_review_dry_run_cli(self):
        env = dict(os.environ, PYTHONSAFEPATH='1')
        env.pop('PYTHONPATH', None)
        r = subprocess.run(
            _py_cmd('skillctl.py', '--project', self.root, 'visual-review', self.board, '--out-dir', self.root / 'review/cli_vis', '--dry-run'),
            env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)['status'], 'DRY_RUN')


class ReleaseAndBomV39(unittest.TestCase):
    def test_pcba_release_variant_jobset_and_renders_commands(self):
        with tempfile.TemporaryDirectory() as td:
            proj = resolve_path(td)
            (proj / 'p.kicad_pro').write_text('{}', encoding='utf-8')
            sch = proj / 'p.kicad_sch'
            board = proj / 'p.kicad_pcb'
            js = proj / 'prod.kicad_jobset'
            sch.write_text('(kicad_sch)', encoding='utf-8')
            board.write_text('(kicad_pcb)', encoding='utf-8')
            js.write_text('{}', encoding='utf-8')
            out = proj / 'release/v1'
            # Variant + renders commands
            cmds = pcba_release.build_commands(sch, board, out, variant='EU', with_renders=True)
            self.assertEqual(cmds[0][:3], ['kicad-cli', 'sch', 'erc'])
            self.assertEqual(cmds[1][:3], ['kicad-cli', 'pcb', 'drc'])
            variant_cmds = [c for c in cmds if '--variant' in c]
            self.assertEqual(len(variant_cmds), 7)  # bom, gerbers, pos, step, pdf, top render, bottom render
            # Jobset commands preserve mandatory ERC/DRC gates first
            jcmds = pcba_release.build_commands(sch, board, out, jobset=js, jobset_output='fab')
            self.assertEqual(len(jcmds), 3)
            self.assertEqual(jcmds[2][:4], ['kicad-cli', 'jobset', 'run', '--stop-on-error'])
            self.assertIn('--output', jcmds[2])
            # Invalid variant rejected
            with self.assertRaises(ValueError):
                pcba_release.build_commands(sch, board, out, variant='../bad')

    def test_bom_audit_dnp_variant_and_duplicates(self):
        with tempfile.TemporaryDirectory() as td:
            bom = Path(td) / 'bom.csv'
            bom.write_text(
                'Refs,Value,Footprint,DNP,MPN,LCSC\n'
                'R1,10k,R_0603,,RC0603FR-0710KL,C25804\n'
                'R2,0R,R_0603,yes,,\n',
                encoding='utf-8',
            )
            res = bom_audit.audit(bom, variant='EU')
            self.assertTrue(res['pass'])
            self.assertEqual(res['populated_rows'], 1)
            self.assertEqual(res['dnp_rows'], 1)
            self.assertEqual(res['dnp_refs'], ['R2'])
            self.assertEqual(res['variant'], 'EU')
            self.assertEqual(res['fields']['supplier_pn'], 'LCSC')
            # Requiring MPN even on DNP flags R2
            strict = bom_audit.audit(bom, ignore_dnp_mpn=False)
            self.assertFalse(strict['pass'])
            self.assertTrue(any(f['type'] == 'missing_mpn' and f['ref'] == 'R2' for f in strict['findings']))
            # Duplicate reference detected
            bom.write_text(
                'Refs,Value,Footprint,MPN\n'
                'R1,10k,R_0603,ABC\n'
                'R1,10k,R_0603,ABC\n',
                encoding='utf-8',
            )
            dup = bom_audit.audit(bom)
            self.assertFalse(dup['pass'])
            self.assertTrue(any(f['type'] == 'duplicate_reference' and f['ref'] == 'R1' for f in dup['findings']))

    def test_kicad_capabilities_probes_kicad10_features(self):
        def fake_run(cmd, **kwargs):
            if cmd[1] == 'version':
                return subprocess.CompletedProcess(cmd, 0, '10.0.9\n', '')
            if 'jobset' in cmd:
                return subprocess.CompletedProcess(cmd, 0, 'Usage: jobset run --stop-on-error\n', '')
            return subprocess.CompletedProcess(cmd, 0, 'Usage: --variant --schematic-parity json\n', '')

        with patch.object(kicad_capabilities.shutil, 'which', return_value='/usr/bin/kicad-cli'), patch.object(kicad_capabilities.subprocess, 'run', side_effect=fake_run):
            info = kicad_capabilities.probe()
        self.assertEqual(info['native_cli'], 'AVAILABLE')
        for key in ('drc_json', 'bom_variant', 'pcb_render', 'pcb_svg', 'jobset_run'):
            self.assertIn(key, info['features'])
            self.assertTrue(info['features'][key]['help_ok'])
        self.assertTrue(info['features']['jobset_run']['stop_on_error_token'])

    def test_resolve_path_handles_missing_leaf(self):
        with tempfile.TemporaryDirectory() as td:
            p = resolve_path(Path(td) / 'new_dir' / 'nested' / 'file.json')
            self.assertTrue(p.is_relative_to(resolve_path(td)))


if __name__ == '__main__':
    unittest.main()
