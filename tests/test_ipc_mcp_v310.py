"""V3.10 regressions: KiCad IPC API (kipy) read-only adapter and MCP post-edit governance audit."""
import json, math, os, subprocess, sys, tempfile, types, unittest
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]

from board_model import ipc_adapter
from common.path_utils import resolve_path
from evidence_engine.lifecycle import policy_stamp
import doctor
import ipc_bridge
import kicad_capabilities


def _py_cmd(script, *args):
    safe = ['-P'] if sys.version_info >= (3, 11) else []
    return [sys.executable, *safe, str(ROOT / 'scripts' / script), *map(str, args)]


def _make_fake_kipy(board_name='board.kicad_pcb', project_dir=None, *, raise_connect=False, no_board=False, extra_track=False):
    mod = types.ModuleType('kipy')
    units = types.ModuleType('kipy.util.units')
    units.to_mm = lambda v: float(v) / 1_000_000.0
    util = types.ModuleType('kipy.util')
    util.units = units

    class FakeBoard:
        name = board_name
        document = S(board_filename=board_name)

        def get_project(self):
            return S(path=str(project_dir)) if project_dir else S(path='')

        def get_layer_name(self, lay):
            return {0: 'F.Cu', 31: 'B.Cu'}.get(lay, str(lay))

        def get_stackup(self):
            return S(layers=[
                S(user_name='F.Cu', type='copper', thickness=35000),
                S(user_name='B.Cu', type='copper', thickness=35000),
            ])

        def get_footprints(self):
            return [
                S(
                    reference_field=S(text=S(value='U1')),
                    position=S(x=5_000_000, y=6_000_000),
                    layer=0,
                    orientation=S(degrees=90.0),
                    locked=False,
                    id=S(value='fp-1'),
                )
            ]

        def get_pads(self):
            return [
                S(number='1', net=S(name='NET_A'), position=S(x=5_000_000, y=6_000_000), locked=False, id=S(value='pad-1')),
            ]

        def get_tracks(self):
            items = [
                S(start=S(x=1_000_000, y=1_000_000), end=S(x=4_000_000, y=5_000_000), width=200_000, layer=0, net=S(name='NET_A'), locked=False, id=S(value='seg-1')),
                S(start=S(x=11_000_000, y=10_000_000), mid=S(x=10_000_000, y=11_000_000), end=S(x=9_000_000, y=10_000_000), width=200_000, layer=0, net=S(name='NET_A'), locked=False, id=S(value='arc-1')),
            ]
            if extra_track:
                items.append(S(start=S(x=0, y=0), end=S(x=2_000_000, y=0), width=200_000, layer=0, net=S(name='NET_A'), locked=False, id=S(value='seg-unsaved')))
            return items

        def get_vias(self):
            return [
                S(position=S(x=4_000_000, y=5_000_000), diameter=600_000, drill_diameter=300_000, net=S(name='NET_A'), locked=False, id=S(value='via-1')),
            ]

        def get_zones(self):
            return []

    class FakeKiCad:
        def __init__(self, socket_path=None, client_name=None, kicad_token=None, timeout_ms=2000):
            if raise_connect:
                raise ConnectionRefusedError('KiCad API socket not active')
            self.socket_path = socket_path
            self.timeout_ms = timeout_ms

        def get_version(self):
            return '10.0.9 MOCK-IPC'

        def get_api_version(self):
            return '0.5.0'

        def check_version(self):
            return None

        def get_board(self):
            return None if no_board else FakeBoard()

    mod.KiCad = FakeKiCad
    return {'kipy': mod, 'kipy.util': util, 'kipy.util.units': units}


SAMPLE_BOARD = '''(kicad_pcb (version 20260206) (generator pcbnew)
  (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (44 "Edge.Cuts" user))
  (net 0 "") (net 1 "NET_A") (net 2 "NET_B")
  (gr_rect (start 0 0) (end 20 20) (layer "Edge.Cuts"))
  (footprint "X" (layer "F.Cu") (at 5 6 90) (property "Reference" "U1")
    (pad "1" smd rect (at 0 0) (size 1 1) (layers "F.Cu") (net 1 "NET_A")))
  (segment (start 1 1) (end 4 5) (width 0.2) (layer "F.Cu") (net 1) (uuid "seg-1"))
  (arc (start 11 10) (mid 10 11) (end 9 10) (width 0.2) (layer "F.Cu") (net 1) (uuid "arc-1"))
  (via (at 4 5) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net 1) (uuid "via-1"))
)
'''


class IpcAdapterV310(unittest.TestCase):
    def test_probe_missing_kipy(self):
        with patch.object(ipc_adapter, 'is_available', return_value=False):
            r = ipc_adapter.probe_ipc()
        self.assertFalse(r['kipy_installed'])
        self.assertEqual(r['status'], 'KIPY_NOT_INSTALLED')

    def test_probe_not_running(self):
        fake = _make_fake_kipy(raise_connect=True)
        with patch.object(ipc_adapter, 'is_available', return_value=True), patch.dict(sys.modules, fake):
            r = ipc_adapter.probe_ipc()
        self.assertTrue(r['kipy_installed'])
        self.assertEqual(r['status'], 'NOT_RUNNING')

    def test_probe_connected_and_no_open_board(self):
        fake = _make_fake_kipy(board_name='demo.kicad_pcb')
        with patch.object(ipc_adapter, 'is_available', return_value=True), patch.dict(sys.modules, fake):
            r = ipc_adapter.probe_ipc()
        self.assertEqual(r['status'], 'CONNECTED')
        self.assertEqual(r['kicad_version'], '10.0.9 MOCK-IPC')
        self.assertTrue(r['version_compatible'])
        self.assertEqual(r['open_board']['name'], 'demo.kicad_pcb')

        fake_empty = _make_fake_kipy(no_board=True)
        with patch.object(ipc_adapter, 'is_available', return_value=True), patch.dict(sys.modules, fake_empty):
            r2 = ipc_adapter.probe_ipc()
        self.assertEqual(r2['status'], 'NO_OPEN_BOARD')

    def test_read_board_ipc_matches_disk_and_detects_unsaved(self):
        with tempfile.TemporaryDirectory() as td:
            root = resolve_path(td)
            board = root / 'board.kicad_pcb'
            board.write_text(SAMPLE_BOARD, encoding='utf-8')
            fake_synced = _make_fake_kipy(board_name='board.kicad_pcb', project_dir=root, extra_track=False)
            with patch.object(ipc_adapter, 'is_available', return_value=True), patch.dict(sys.modules, fake_synced):
                doc = ipc_adapter.read_board_ipc(expected_board=board)
                met = ipc_adapter.metrics_ipc(expected_board=board)
            self.assertEqual(doc['status'], 'IPC_READ_VALIDATED')
            self.assertFalse(doc['unsaved_changes_suspected'])
            self.assertFalse(doc['routing_input_allowed'])
            self.assertFalse(doc['approval'])
            self.assertEqual(doc['counts']['vias'], 1)
            self.assertEqual(doc['counts']['tracks'], 2)
            self.assertEqual(len(doc['stackup_layers']), 2)
            self.assertAlmostEqual(met['track_length_mm'], round(5.0 + math.pi, 3), places=3)

            # Live KiCad has an unsaved extra track not on disk
            fake_dirty = _make_fake_kipy(board_name='board.kicad_pcb', project_dir=root, extra_track=True)
            with patch.object(ipc_adapter, 'is_available', return_value=True), patch.dict(sys.modules, fake_dirty):
                dirty_doc = ipc_adapter.read_board_ipc(expected_board=board)
            self.assertTrue(dirty_doc['unsaved_changes_suspected'])

            # Mismatched open board name is rejected fail-closed
            fake_other = _make_fake_kipy(board_name='other.kicad_pcb', project_dir=root)
            with patch.object(ipc_adapter, 'is_available', return_value=True), patch.dict(sys.modules, fake_other):
                with self.assertRaisesRegex(ValueError, 'does not match expected'):
                    ipc_adapter.read_board_ipc(expected_board=board)

    def test_capabilities_and_doctor_surface_ipc_status(self):
        fake = _make_fake_kipy(board_name='board.kicad_pcb')
        with patch.object(ipc_adapter, 'is_available', return_value=True), patch.dict(sys.modules, fake), patch.object(kicad_capabilities.importlib.util, 'find_spec', side_effect=lambda name: object() if name == 'kipy' else None), patch.object(kicad_capabilities.shutil, 'which', return_value=None):
            cap = kicad_capabilities.probe()
        self.assertTrue(cap['kipy_module'])
        self.assertEqual(cap['ipc_connection'], 'CONNECTED')
        self.assertIsNone(cap['swig_deprecation_note'])

        with patch.object(doctor, 'probe', return_value={'native_cli': 'AVAILABLE'}), patch.object(doctor, 'invoke', side_effect=RuntimeError('no swig')), patch.object(doctor, 'probe_ipc', return_value={'kipy_installed': True, 'status': 'CONNECTED'}):
            diag = doctor.diagnose()
        self.assertEqual(diag['ipc']['status'], 'CONNECTED')
        self.assertTrue(diag['native_discovered'])

    def test_quality_and_extract_cli_ipc_backend_subprocess(self):
        with tempfile.TemporaryDirectory() as td:
            root = resolve_path(td)
            board = root / 'board.kicad_pcb'
            board.write_text(SAMPLE_BOARD, encoding='utf-8')
            (root / 'kipy.py').write_text(
                'from types import SimpleNamespace as S\n'
                'class Board:\n'
                '  name="board.kicad_pcb"\n'
                '  document=S(board_filename="board.kicad_pcb")\n'
                '  def get_layer_name(self,l): return {0:"F.Cu",31:"B.Cu"}.get(l,str(l))\n'
                '  def get_stackup(self): return S(layers=[])\n'
                '  def get_footprints(self): return [S(reference_field=S(text=S(value="U1")),position=S(x=5000000,y=6000000),layer=0,orientation=S(degrees=90),locked=False,id=S(value="fp1"))]\n'
                '  def get_pads(self): return []\n'
                '  def get_tracks(self): return [S(start=S(x=1000000,y=1000000),end=S(x=4000000,y=5000000),width=200000,layer=0,net=S(name="NET_A"),locked=False,id=S(value="s1")), S(start=S(x=11000000,y=10000000),mid=S(x=10000000,y=11000000),end=S(x=9000000,y=10000000),width=200000,layer=0,net=S(name="NET_A"),locked=False,id=S(value="a1"))]\n'
                '  def get_vias(self): return [S(position=S(x=4000000,y=5000000),diameter=600000,drill_diameter=300000,net=S(name="NET_A"),locked=False,id=S(value="v1"))]\n'
                '  def get_zones(self): return []\n'
                'class KiCad:\n'
                '  def __init__(self,*a,**kw): pass\n'
                '  def get_version(self): return "10.0.9 MOCK"\n'
                '  def get_board(self): return Board()\n',
                encoding='utf-8',
            )
            env = dict(os.environ, PYTHONPATH=str(root))
            env.pop('PYTHONSAFEPATH', None)
            q_out = root / 'metrics.json'
            e_out = root / 'extract.json'
            r1 = subprocess.run([sys.executable, str(ROOT / 'scripts/quality.py'), str(board), '--backend', 'ipc', '-o', str(q_out)], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertEqual(json.loads(q_out.read_text(encoding='utf-8'))['backend'], 'kicad-ipc')
            r2 = subprocess.run([sys.executable, str(ROOT / 'scripts/extract_board.py'), str(board), '--backend', 'ipc', '-o', str(e_out)], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
            self.assertEqual(r2.returncode, 0, r2.stderr)
            ext = json.loads(e_out.read_text(encoding='utf-8'))
            self.assertEqual(ext['backend'], 'kicad-ipc')
            self.assertFalse(ext['routing_input_allowed'])


class McpGovernanceV310(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = resolve_path(self.tmp.name)
        self.before = self.root / 'before.kicad_pcb'
        self.before.write_text(SAMPLE_BOARD, encoding='utf-8')
        self.scope = self.root / 'scope.json'
        self.scope.write_text(json.dumps({'allowed_nets': ['NET_A'], 'allowed_layers': ['F.Cu', 'B.Cu']}), encoding='utf-8')

    def test_clean_additive_mcp_edit_passes_screen(self):
        after = self.root / 'after.kicad_pcb'
        added = SAMPLE_BOARD.rstrip()[:-1] + '\n  (segment (start 4 5) (end 8 5) (width 0.2) (layer "F.Cu") (net 1) (uuid "seg-new"))\n)\n'
        after.write_text(added, encoding='utf-8')
        rep = ipc_bridge.audit_mcp_edit(self.before, after, scope_path=self.scope)
        self.assertEqual(rep['status'], 'MCP_EDIT_SCREEN_REVIEW_REQUIRED')
        self.assertEqual(rep['blockers'], [])
        self.assertFalse(rep['approval'])
        self.assertFalse(rep['release_allowed'])

    def test_out_of_scope_mcp_edit_blocked(self):
        after = self.root / 'after_bad_net.kicad_pcb'
        added = SAMPLE_BOARD.rstrip()[:-1] + '\n  (segment (start 4 5) (end 8 5) (width 0.2) (layer "F.Cu") (net 2) (uuid "seg-bad"))\n)\n'
        after.write_text(added, encoding='utf-8')
        rep = ipc_bridge.audit_mcp_edit(self.before, after, scope_path=self.scope)
        self.assertEqual(rep['status'], 'BLOCKED_SCOPE')
        self.assertIn('EXTERNAL_SCOPE_VIOLATION', rep['blockers'])

    def test_locked_copper_modification_blocked(self):
        locked_before = self.root / 'locked_before.kicad_pcb'
        locked_after = self.root / 'locked_after.kicad_pcb'
        raw = SAMPLE_BOARD.replace('(segment ', '(segment locked ')
        locked_before.write_text(raw, encoding='utf-8')
        locked_after.write_text(raw.replace('(width 0.2)', '(width 0.35)'), encoding='utf-8')
        rep = ipc_bridge.audit_mcp_edit(locked_before, locked_after)
        self.assertEqual(rep['status'], 'BLOCKED_LOCKED_CHANGE')
        self.assertIn('LOCKED_COPPER_OR_FIXED_PROTECTED_CHANGE', rep['blockers'])

    def test_skillctl_ipc_safe_path_and_audit_cli(self):
        env = dict(os.environ, PYTHONSAFEPATH='1')
        env.pop('PYTHONPATH', None)
        r_help = subprocess.run(_py_cmd('ipc_bridge.py', '--help'), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
        self.assertEqual(r_help.returncode, 0, r_help.stderr)

        after = self.root / 'after.kicad_pcb'
        added = SAMPLE_BOARD.rstrip()[:-1] + '\n  (segment (start 4 5) (end 8 5) (width 0.2) (layer "F.Cu") (net 1) (uuid "seg-new"))\n)\n'
        after.write_text(added, encoding='utf-8')
        out = self.root / 'review/mcp-audit.json'
        r = subprocess.run(
            _py_cmd('skillctl.py', '--project', self.root, 'ipc', 'audit-mcp-edit', '--baseline', self.before, '--after', after, '--scope', self.scope, '-o', out),
            env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(out.read_text(encoding='utf-8'))['status'], 'MCP_EDIT_SCREEN_REVIEW_REQUIRED')
        self.assertTrue((ROOT / 'playbooks/MCP_EXECUTION_BRIDGE.md').is_file())

    def test_validator_stamp_preserved_from_v39(self):
        self.assertEqual(policy_stamp(), {
            'policy_sha256': 'c1cf9237bedfcc7f011d188b6a82bce7abe5de4c791ba796d17fa19cfe8d6bdd',
            'validator_sha256': '5d195730a64be2b5ef1808225f275395b9fb0af97e05a096133742cd9cd00d52',
        })


if __name__ == '__main__':
    unittest.main()
