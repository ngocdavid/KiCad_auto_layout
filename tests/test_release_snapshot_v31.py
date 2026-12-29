"""Regression: Stage 5 release manifest must snapshot every nested artifact."""
import json
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import workflow


class ReleaseSnapshotV31(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.release = self.root / 'release'
        self.release.mkdir()
        self.files = {
            'assembly/BOM_JLCPCB.csv': b'Ref,MPN\nU1,TEST\n',
            'fabrication/copper/F_Cu.gbr': b'G04 sample gerber*\n',
            'fab_package.zip': self.zip_bytes(),
        }
        for name, content in self.files.items():
            p = self.release / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(content)
        self.manifest = self.release / 'release_manifest.json'
        self.write_manifest()

    @staticmethod
    def zip_bytes():
        from io import BytesIO
        import zipfile
        buf = BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            z.writestr('drill.drl', 'dummy')
        return buf.getvalue()

    def write_manifest(self, files=None):
        files = self.files if files is None else files
        digests = {name: workflow.sha(self.release / name) for name in files}
        self.manifest.write_text(json.dumps({
            'files_sha256': digests,
            'source_schematic_sha256': 'a' * 64,
            'source_pcb_sha256': 'b' * 64,
            'kicad_cli_version': '9.0',
        }), encoding='utf-8')

    def test_nested_artifacts_snapshotted_with_original_paths(self):
        ev = workflow.snapshot(self.root, '5', 'release_manifest', self.manifest)
        snap_manifest = self.root / ev['path']
        workflow.validate_report('release_manifest', snap_manifest)
        for name in self.files:
            self.assertEqual(workflow.sha(snap_manifest.parent / name), workflow.sha(self.release / name))
        self.assertTrue(workflow.evidence_fresh(self.root, {'evidence': {'release_manifest': ev}})[0])

    def test_snapshot_survives_modification_of_source_release(self):
        ev = workflow.snapshot(self.root, '5', 'release_manifest', self.manifest)
        (self.release / 'assembly/BOM_JLCPCB.csv').write_text('source changed', encoding='utf-8')
        self.assertTrue(workflow.evidence_fresh(self.root, {'evidence': {'release_manifest': ev}})[0])

    def test_snapshot_tampered_member_is_rejected(self):
        ev = workflow.snapshot(self.root, '5', 'release_manifest', self.manifest)
        snap_dir = (self.root / ev['path']).parent
        (snap_dir / 'assembly/BOM_JLCPCB.csv').write_text('tampered', encoding='utf-8')
        ok, why = workflow.evidence_fresh(self.root, {'evidence': {'release_manifest': ev}})
        self.assertFalse(ok)
        self.assertIn('release_manifest', why)

    def test_snapshot_rejects_missing_member(self):
        (self.release / 'assembly/BOM_JLCPCB.csv').unlink()
        with self.assertRaisesRegex(ValueError, 'Release artifact missing'):
            workflow.snapshot(self.root, '5', 'release_manifest', self.manifest)

    def test_snapshot_rejects_traversal_and_absolute_members(self):
        for member in ('../outside', 'assembly/../../outside', '/tmp/outside', 'assembly//x', 'assembly\\x'):
            with self.subTest(member=member):
                doc = json.loads(self.manifest.read_text(encoding='utf-8'))
                doc['files_sha256'] = {member: 'f' * 64}
                self.manifest.write_text(json.dumps(doc), encoding='utf-8')
                with self.assertRaises(ValueError):
                    workflow.snapshot(self.root, '5', 'release_manifest', self.manifest)
                self.write_manifest()

    def test_corrupt_existing_snapshot_member_is_not_silently_overwritten(self):
        ev = workflow.snapshot(self.root, '5', 'release_manifest', self.manifest)
        snap_dir = (self.root / ev['path']).parent
        (snap_dir / 'assembly/BOM_JLCPCB.csv').write_text('corrupt', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Release companion snapshot mismatch'):
            workflow.snapshot(self.root, '5', 'release_manifest', self.manifest)


if __name__ == '__main__':
    unittest.main()
