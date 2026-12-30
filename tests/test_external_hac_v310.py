"""Package 4 regressions: Freerouting 2.x native binary & JAR modes, external autorouter quarantine audit, HaC playbooks."""
import hashlib, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]

from common.path_utils import resolve_path
from layout_v38 import external

SAMPLE_BOARD = '''(kicad_pcb (version 20260206) (generator pcbnew)
  (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (44 "Edge.Cuts" user))
  (net 0 "") (net 1 "NET_A") (net 2 "NET_B")
  (gr_rect (start 0 0) (end 20 20) (layer "Edge.Cuts"))
  (footprint "X" (layer "F.Cu") (at 5 6 90) (property "Reference" "U1")
    (pad "1" smd rect (at 0 0) (size 1 1) (layers "F.Cu") (net 1 "NET_A")))
  (segment (start 1 1) (end 4 5) (width 0.2) (layer "F.Cu") (net 1) (uuid "seg-1"))
)
'''


def _py_cmd(script, *args):
    safe = ['-P'] if sys.version_info >= (3, 11) else []
    return [sys.executable, *safe, str(ROOT / 'scripts' / script), *map(str, args)]


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class FreeroutingV2Tests(unittest.TestCase):
    def test_native_binary_mode_without_java_and_max_passes(self):
        with tempfile.TemporaryDirectory() as td:
            root = resolve_path(td)
            dsn = root / 'design.dsn'
            dsn.write_text('(pcb design)\n', encoding='utf-8')
            router_bin = root / 'freerouting-cli'
            router_bin.write_bytes(b'FAKE_NATIVE_BINARY_2X')
            expected_hash = _sha(router_bin)
            out_ses = root / 'routed.ses'
            captured = {}

            def fake_run(cmd, **kwargs):
                captured['cmd'] = cmd
                out_idx = cmd.index('-do') + 1
                Path(cmd[out_idx]).write_text('(session "design.ses")\n', encoding='utf-8')
                return subprocess.CompletedProcess(cmd, 0, 'ok', '')

            with patch.object(external.shutil, 'which', return_value=None), patch.object(external.subprocess, 'run', side_effect=fake_run):
                rep = external.freerouting(dsn, router_bin, expected_hash, out_ses, max_passes=25)

            self.assertEqual(rep['status'], 'SES_PREVIEW_ONLY')
            self.assertEqual(rep['engine_mode'], 'native')
            self.assertEqual(rep['max_passes'], 25)
            self.assertFalse(rep['import_allowed'])
            self.assertEqual(captured['cmd'][0], str(router_bin))
            self.assertIn('-mp', captured['cmd'])
            self.assertIn('25', captured['cmd'])
            self.assertTrue(out_ses.is_file())

    def test_jar_mode_auto_detected_and_requires_java(self):
        with tempfile.TemporaryDirectory() as td:
            root = resolve_path(td)
            dsn = root / 'design.dsn'
            jar = root / 'freerouting.jar'
            dsn.write_text('(pcb design)\n', encoding='utf-8')
            jar.write_bytes(b'FAKE_JAR_BYTES')
            with patch.object(external.shutil, 'which', return_value=None):
                with self.assertRaisesRegex(RuntimeError, 'Java unavailable'):
                    external.freerouting(dsn, jar, _sha(jar), root / 'out.ses')

    def test_hash_mismatch_and_invalid_max_passes_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            root = resolve_path(td)
            dsn = root / 'design.dsn'
            router_bin = root / 'freerouting-cli'
            dsn.write_text('(pcb design)\n', encoding='utf-8')
            router_bin.write_bytes(b'BINARY')
            with self.assertRaisesRegex(ValueError, 'Unverified'):
                external.freerouting(dsn, router_bin, '0' * 64, root / 'out.ses')
            with self.assertRaisesRegex(ValueError, 'max_passes'):
                external.freerouting(dsn, router_bin, _sha(router_bin), root / 'out.ses', max_passes=0)


class ExternalEngineAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = resolve_path(self.tmp.name)
        self.before = self.root / 'before.kicad_pcb'
        self.before.write_text(SAMPLE_BOARD, encoding='utf-8')
        self.scope = {'allowed_nets': ['NET_A'], 'allowed_layers': ['F.Cu', 'B.Cu']}
        self.scope_file = self.root / 'scope.json'
        self.scope_file.write_text(json.dumps(self.scope), encoding='utf-8')

    def test_orthoroute_deeppcb_quilter_clean_additive_screen(self):
        after = self.root / 'after.kicad_pcb'
        after.write_text(SAMPLE_BOARD.rstrip()[:-1] + '\n  (segment (start 4 5) (end 8 5) (width 0.2) (layer "F.Cu") (net 1) (uuid "seg-2"))\n)\n', encoding='utf-8')
        for eng in ('freerouting', 'orthoroute', 'deeppcb', 'quilter'):
            with self.subTest(engine=eng):
                rep = external.audit_external_engine(self.before, after, self.scope, engine=eng)
                self.assertEqual(rep['status'], 'EXTERNAL_CANDIDATE_SCREEN_REVIEW_REQUIRED')
                self.assertEqual(rep['engine'], eng)
                self.assertEqual(rep['blockers'], [])
                self.assertFalse(rep['approval'])
                self.assertFalse(rep['release_allowed'])

    def test_external_audit_blocks_scope_and_locked_changes(self):
        bad_scope = self.root / 'bad_scope.kicad_pcb'
        bad_scope.write_text(SAMPLE_BOARD.rstrip()[:-1] + '\n  (segment (start 4 5) (end 8 5) (width 0.2) (layer "F.Cu") (net 2) (uuid "seg-bad"))\n)\n', encoding='utf-8')
        r1 = external.audit_external_engine(self.before, bad_scope, self.scope, engine='deeppcb')
        self.assertEqual(r1['status'], 'BLOCKED_SCOPE')

        locked_before = self.root / 'locked_before.kicad_pcb'
        locked_after = self.root / 'locked_after.kicad_pcb'
        raw = SAMPLE_BOARD.replace('(segment ', '(segment locked ')
        locked_before.write_text(raw, encoding='utf-8')
        locked_after.write_text(raw.replace('(width 0.2)', '(width 0.4)'), encoding='utf-8')
        r2 = external.audit_external_engine(locked_before, locked_after, self.scope, engine='quilter')
        self.assertEqual(r2['status'], 'BLOCKED_LOCKED_CHANGE')

    def test_skillctl_layout_audit_external_cli_and_playbooks(self):
        after = self.root / 'after.kicad_pcb'
        after.write_text(SAMPLE_BOARD.rstrip()[:-1] + '\n  (segment (start 4 5) (end 8 5) (width 0.2) (layer "F.Cu") (net 1) (uuid "seg-2"))\n)\n', encoding='utf-8')
        out = self.root / 'audit.json'
        env = dict(os.environ, PYTHONSAFEPATH='1')
        env.pop('PYTHONPATH', None)
        r = subprocess.run(
            _py_cmd('skillctl.py', 'layout', 'audit-external', self.before, after, self.scope_file, '--engine', 'orthoroute', '-o', out),
            env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        doc = json.loads(out.read_text(encoding='utf-8'))
        self.assertEqual(doc['status'], 'EXTERNAL_CANDIDATE_SCREEN_REVIEW_REQUIRED')
        self.assertEqual(doc['engine'], 'orthoroute')
        # Verify playbooks & capabilities updated
        self.assertTrue((ROOT / 'playbooks/EXTERNAL_AUTOROUTERS.md').is_file())
        self.assertTrue((ROOT / 'playbooks/HARDWARE_AS_CODE_BRIDGE.md').is_file())
        caps = json.loads((ROOT / 'policy/kicad_capabilities_v37.json').read_text(encoding='utf-8'))
        self.assertIn('external_autorouters', caps)
        self.assertIn('hardware_as_code_bridge', caps)


if __name__ == '__main__':
    unittest.main()
