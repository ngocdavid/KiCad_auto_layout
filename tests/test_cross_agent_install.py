"""Cross-agent packaging & installer regressions (Antigravity, Claude Code, OpenAI Codex)."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]

import install_agent_skill
from common.path_utils import resolve_path


def _py_cmd(script, *args):
    safe = ['-P'] if sys.version_info >= (3, 11) else []
    return [sys.executable, *safe, str(ROOT / 'scripts' / script), *map(str, args)]


def _safe_env():
    env = dict(os.environ, PYTHONSAFEPATH='1')
    env.pop('PYTHONPATH', None)
    return env


class CrossAgentPackaging(unittest.TestCase):
    def test_cross_agent_manifests_and_entrypoints(self):
        agy = json.loads((ROOT / 'plugin.json').read_text(encoding='utf-8'))
        claude = json.loads((ROOT / '.claude-plugin/plugin.json').read_text(encoding='utf-8'))
        self.assertEqual(agy['name'], 'kicad-auto-layout')
        self.assertEqual(claude['name'], agy['name'])
        self.assertEqual(claude['version'], agy['version'])
        self.assertTrue((ROOT / claude['skills']).is_dir())
        for doc in ('AGENTS.md', 'CLAUDE.md', 'rules/AGENTS.md', 'SKILL.md', 'skills/kicad-auto-layout/SKILL.md'):
            self.assertTrue((ROOT / doc).is_file(), doc)
        self.assertIn('rules/AGENTS.md', (ROOT / 'AGENTS.md').read_text(encoding='utf-8'))
        self.assertIn('rules/AGENTS.md', (ROOT / 'CLAUDE.md').read_text(encoding='utf-8'))

    def test_safe_path_cli_help(self):
        for cmd in (
            _py_cmd('install_agent_skill.py', '--help'),
            _py_cmd('skillctl.py', 'install-skill', '--help'),
        ):
            r = subprocess.run(cmd, env=_safe_env(), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_dry_run_plans_claude_and_codex_without_writing(self):
        with tempfile.TemporaryDirectory() as td:
            home = resolve_path(td)
            r = subprocess.run(
                _py_cmd('install_agent_skill.py', '--target', 'all', '--home', home, '--dry-run'),
                env=_safe_env(), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30,
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            payload = json.loads(r.stdout)
            self.assertTrue(payload['dry_run'])
            self.assertEqual({x['target'] for x in payload['results']}, {'claude', 'codex'})
            self.assertTrue(all(x['action'] == 'would_install' for x in payload['results']))
            self.assertFalse((home / '.claude').exists())
            self.assertFalse((home / '.agents').exists())

    def test_install_and_uninstall_auto_mode_user_scope(self):
        with tempfile.TemporaryDirectory() as td:
            home = resolve_path(td)
            r_inst = subprocess.run(
                _py_cmd('install_agent_skill.py', '--target', 'all', '--home', home, '--mode', 'auto'),
                env=_safe_env(), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60,
            )
            self.assertEqual(r_inst.returncode, 0, r_inst.stderr)
            data = json.loads(r_inst.stdout)
            self.assertEqual(len(data['results']), 2)
            for rel in ('.claude/skills/kicad-auto-layout', '.agents/skills/kicad-auto-layout'):
                dest = home / rel
                self.assertTrue((dest / 'SKILL.md').is_file())
                self.assertTrue((dest / 'scripts/skillctl.py').is_file())

            r_un = subprocess.run(
                _py_cmd('install_agent_skill.py', '--target', 'all', '--home', home, '--uninstall'),
                env=_safe_env(), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60,
            )
            self.assertEqual(r_un.returncode, 0, r_un.stderr)
            self.assertFalse((home / '.claude/skills/kicad-auto-layout').exists())
            self.assertFalse((home / '.agents/skills/kicad-auto-layout').exists())

    def test_install_and_uninstall_copy_mode_project_scope(self):
        with tempfile.TemporaryDirectory() as td:
            proj = resolve_path(td)
            r1 = subprocess.run(
                _py_cmd('install_agent_skill.py', '--target', 'all', '--scope', 'project', '--project-dir', proj, '--mode', 'copy'),
                env=_safe_env(), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60,
            )
            self.assertEqual(r1.returncode, 0, r1.stderr)
            for rel in ('.claude/skills/kicad-auto-layout', '.agents/skills/kicad-auto-layout'):
                dest = proj / rel
                self.assertTrue((dest / 'SKILL.md').is_file())
                self.assertTrue((dest / 'policy/CURRENT_POLICY.md').is_file())
                self.assertTrue((dest / install_agent_skill.MARKER_FILE).is_file())
                self.assertFalse((dest / '.git').exists())
                self.assertFalse((dest / '.venv').exists())

            # Without --force, second copy fails cleanly
            r_dup = subprocess.run(
                _py_cmd('install_agent_skill.py', '--target', 'claude', '--scope', 'project', '--project-dir', proj, '--mode', 'copy'),
                env=_safe_env(), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60,
            )
            self.assertEqual(r_dup.returncode, 2)

            # With --force, replacement succeeds
            r_force = subprocess.run(
                _py_cmd('install_agent_skill.py', '--target', 'claude', '--scope', 'project', '--project-dir', proj, '--mode', 'copy', '--force'),
                env=_safe_env(), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60,
            )
            self.assertEqual(r_force.returncode, 0, r_force.stderr)
            self.assertEqual(json.loads(r_force.stdout)['results'][0]['action'], 'replaced')

            # Uninstall cleans both
            r_un = subprocess.run(
                _py_cmd('install_agent_skill.py', '--target', 'all', '--scope', 'project', '--project-dir', proj, '--uninstall'),
                env=_safe_env(), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60,
            )
            self.assertEqual(r_un.returncode, 0, r_un.stderr)
            self.assertFalse((proj / '.claude/skills/kicad-auto-layout').exists())
            self.assertFalse((proj / '.agents/skills/kicad-auto-layout').exists())

    @unittest.skipIf(os.name == 'nt', 'POSIX symlink privilege test')
    def test_symlink_mode_idempotency_and_safe_uninstall(self):
        with tempfile.TemporaryDirectory() as td:
            home = resolve_path(td)
            dest = home / '.claude/skills/kicad-auto-layout'
            res1 = install_agent_skill.install_one(dest, mode='symlink')
            self.assertEqual(res1['action'], 'installed')
            self.assertEqual(res1['resolved_mode'], 'symlink')
            self.assertTrue(dest.is_symlink())

            res2 = install_agent_skill.install_one(dest, mode='symlink')
            self.assertEqual(res2['action'], 'unchanged')

            # Refuse to uninstall symlink pointing elsewhere
            other_dir = home / 'other_skill'
            other_dir.mkdir()
            foreign = home / '.agents/skills/kicad-auto-layout'
            foreign.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(str(other_dir), str(foreign))
            with self.assertRaises(ValueError):
                install_agent_skill.uninstall_one(foreign)

            # Safe uninstall of valid link preserves source repository
            un = install_agent_skill.uninstall_one(dest)
            self.assertEqual(un['action'], 'removed_symlink')
            self.assertFalse(dest.is_symlink())
            self.assertTrue((ROOT / 'SKILL.md').is_file())

    def test_refuses_unmanaged_directory_overwrite_and_uninstall(self):
        with tempfile.TemporaryDirectory() as td:
            home = resolve_path(td)
            dest = home / '.claude/skills/kicad-auto-layout'
            dest.mkdir(parents=True)
            (dest / 'custom.txt').write_text('keep me', encoding='utf-8')
            with self.assertRaises(ValueError):
                install_agent_skill.install_one(dest, mode='copy', force=False)
            with self.assertRaises(ValueError):
                install_agent_skill.uninstall_one(dest)
            self.assertTrue((dest / 'custom.txt').is_file())

    def test_refuses_project_dir_inside_skill_repo(self):
        for bad in (ROOT, ROOT / 'examples'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                install_agent_skill.target_paths('all', 'project', project_dir=bad)

    def test_print_rules_snippet(self):
        r = subprocess.run(
            _py_cmd('install_agent_skill.py', '--print-rules'),
            env=_safe_env(), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('Always-On Governance Rules', r.stdout)
        self.assertIn('SKILL.md', r.stdout)
        self.assertIn('scripts/skillctl.py', r.stdout)

    def test_skillctl_install_skill_proxy(self):
        with tempfile.TemporaryDirectory() as td:
            home = resolve_path(td)
            r = subprocess.run(
                _py_cmd('skillctl.py', 'install-skill', '--target', 'codex', '--home', home, '--dry-run'),
                env=_safe_env(), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30,
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            payload = json.loads(r.stdout)
            self.assertEqual(len(payload['results']), 1)
            self.assertEqual(payload['results'][0]['target'], 'codex')
            self.assertEqual(payload['results'][0]['action'], 'would_install')

    def test_v310_bilingual_guides_and_prompts_present_and_linked(self):
        docs = (
            'references/USER_GUIDE_V3.10_EN.md',
            'references/HUONG_DAN_V3.10_VI.md',
            'references/PROMPTS_V3.10_EN.md',
            'references/PROMPTS_V3.10_VI.md',
        )
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        skill = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
        for rel in docs:
            self.assertTrue((ROOT / rel).is_file(), rel)
            self.assertIn(rel, readme)
            self.assertIn(rel, skill)
        en_ids = re.findall(r'^### ([A-Z]\d{2})\s+—', (ROOT / 'references/PROMPTS_V3.10_EN.md').read_text(encoding='utf-8'), re.M)
        vi_ids = re.findall(r'^### ([A-Z]\d{2})\s+—', (ROOT / 'references/PROMPTS_V3.10_VI.md').read_text(encoding='utf-8'), re.M)
        self.assertEqual(len(en_ids), 25)
        self.assertEqual(en_ids, vi_ids)


if __name__ == '__main__':
    unittest.main()
