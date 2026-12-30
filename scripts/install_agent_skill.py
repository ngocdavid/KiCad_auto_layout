#!/usr/bin/env python3
"""Cross-platform installer for Claude Code and OpenAI Codex Agent Skills."""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common.path_utils import resolve_path

SKILL_NAME = 'kicad-auto-layout'
MARKER_FILE = '.kicad-auto-layout-install.json'
COPY_EXCLUDES = {
    '.git',
    '.venv',
    'venv',
    '__pycache__',
    '.pytest_cache',
    '.ruff_cache',
    '.mypy_cache',
    '.pcb-agent-evidence',
    'build',
    'dist',
}
COPY_EXCLUDE_SUFFIXES = ('.pyc', '.pyo', '.kicad_prl')


def _is_symlink_to_root(dest: Path) -> bool:
    if not dest.is_symlink():
        return False
    try:
        return resolve_path(dest) == resolve_path(ROOT)
    except OSError:
        return False


def _has_marker(dest: Path) -> bool:
    marker = dest / MARKER_FILE
    if not marker.is_file():
        return False
    try:
        data = json.loads(marker.read_text(encoding='utf-8'))
        return data.get('skill') == SKILL_NAME
    except (OSError, ValueError):
        return False


def _ignore_copy(_directory: str, names: list[str]) -> set[str]:
    ignored = set()
    for name in names:
        if name in COPY_EXCLUDES or any(name.endswith(sfx) for sfx in COPY_EXCLUDE_SUFFIXES):
            ignored.add(name)
    return ignored


def target_paths(
    target: str,
    scope: str,
    *,
    home_dir: Path | None = None,
    project_dir: Path | None = None,
) -> list[dict]:
    if scope == 'project':
        if project_dir is None:
            raise ValueError('--project-dir is required when --scope project')
        base = resolve_path(project_dir)
        if base == resolve_path(ROOT) or base.is_relative_to(resolve_path(ROOT)):
            raise ValueError('--project-dir must be outside the kicad-auto-layout skill repository')
    else:
        base = resolve_path(home_dir if home_dir is not None else Path.home())

    mapping = {
        'claude': base / '.claude' / 'skills' / SKILL_NAME,
        'codex': base / '.agents' / 'skills' / SKILL_NAME,
    }
    selected = ['claude', 'codex'] if target == 'all' else [target]
    return [{'target': name, 'destination': mapping[name]} for name in selected]


def _copy_skill(dest: Path) -> None:
    shutil.copytree(ROOT, dest, ignore=_ignore_copy, symlinks=False)
    marker = {
        'skill': SKILL_NAME,
        'source_root': str(resolve_path(ROOT)),
        'mode': 'copy',
    }
    (dest / MARKER_FILE).write_text(json.dumps(marker, indent=2) + '\n', encoding='utf-8')


def install_one(dest: Path, *, mode: str = 'auto', force: bool = False, dry_run: bool = False) -> dict:
    source = resolve_path(ROOT)
    dest_resolved_parent = resolve_path(dest.parent)
    if dest_resolved_parent == source or dest_resolved_parent.is_relative_to(source):
        raise ValueError(f'Refusing to install inside skill repository: {dest}')

    already_linked = _is_symlink_to_root(dest)
    exists = dest.exists() or dest.is_symlink()

    if already_linked and mode in ('auto', 'symlink'):
        return {
            'destination': str(dest),
            'action': 'unchanged',
            'resolved_mode': 'symlink',
            'source': str(source),
        }

    if exists and not force:
        raise ValueError(
            f'Destination already exists: {dest} (re-run with --force to replace, or --uninstall first)'
        )

    if dry_run:
        return {
            'destination': str(dest),
            'action': 'would_replace' if exists else 'would_install',
            'requested_mode': mode,
            'source': str(source),
        }

    if exists:
        if dest.is_symlink() or dest.is_file():
            dest.unlink()
        elif _has_marker(dest) or force:
            shutil.rmtree(dest)

    dest.parent.mkdir(parents=True, exist_ok=True)
    if mode in ('auto', 'symlink'):
        try:
            os.symlink(str(source), str(dest), target_is_directory=True)
            return {
                'destination': str(dest),
                'action': 'replaced' if exists else 'installed',
                'resolved_mode': 'symlink',
                'source': str(source),
            }
        except OSError as exc:
            if mode == 'symlink':
                raise OSError(
                    f'Failed to create symlink at {dest}: {exc}. Retry with --mode copy or --mode auto.'
                ) from exc
            _copy_skill(dest)
            return {
                'destination': str(dest),
                'action': 'replaced' if exists else 'installed',
                'resolved_mode': 'copy_fallback',
                'source': str(source),
                'symlink_fallback_reason': str(exc),
            }

    _copy_skill(dest)
    return {
        'destination': str(dest),
        'action': 'replaced' if exists else 'installed',
        'resolved_mode': 'copy',
        'source': str(source),
    }


def uninstall_one(dest: Path, *, dry_run: bool = False) -> dict:
    exists = dest.exists() or dest.is_symlink()
    if not exists:
        return {'destination': str(dest), 'action': 'not_found'}

    if dest.is_symlink():
        if not _is_symlink_to_root(dest):
            raise ValueError(f'Refusing to remove symlink pointing elsewhere: {dest}')
        if dry_run:
            return {'destination': str(dest), 'action': 'would_remove_symlink'}
        dest.unlink()
        return {'destination': str(dest), 'action': 'removed_symlink'}

    if dest.is_dir() and _has_marker(dest):
        if dry_run:
            return {'destination': str(dest), 'action': 'would_remove_copy'}
        shutil.rmtree(dest)
        return {'destination': str(dest), 'action': 'removed_copy'}

    raise ValueError(
        f'Refusing to remove unmanaged path (no {MARKER_FILE} marker or matching symlink): {dest}'
    )


def render_rules_snippet() -> str:
    root_posix = resolve_path(ROOT).as_posix()
    venv_py = (
        f'{root_posix}/.venv/Scripts/python.exe'
        if os.name == 'nt'
        else f'{root_posix}/.venv/bin/python'
    )
    rules_text = (ROOT / 'rules' / 'AGENTS.md').read_text(encoding='utf-8').strip()
    return (
        f'<!-- Paste into your PCB project CLAUDE.md (Claude Code) or AGENTS.md (Codex) -->\n'
        f'{rules_text}\n\n'
        f'- **Skill Repository Path**: `{root_posix}`\n'
        f'- **Skill Entrypoint**: `{root_posix}/SKILL.md`\n'
        f'- **Unified CLI**: `{venv_py} {root_posix}/scripts/skillctl.py --project <PCB_PROJECT> <command>`\n'
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', choices=['claude', 'codex', 'all'], default='all')
    parser.add_argument('--scope', choices=['user', 'project'], default='user')
    parser.add_argument('--project-dir', help='Target PCB project root (required when --scope project)')
    parser.add_argument('--home', help='Override user home directory for user-scope installation')
    parser.add_argument(
        '--mode',
        choices=['auto', 'symlink', 'copy'],
        default='auto',
        help='Install as directory symlink (auto falls back to copy if symlinks are disallowed)',
    )
    parser.add_argument('--force', action='store_true', help='Replace existing destination path')
    parser.add_argument('--uninstall', action='store_true', help='Remove previously installed skill links/copies')
    parser.add_argument('--dry-run', action='store_true', help='Report planned actions without changing files')
    parser.add_argument(
        '--print-rules',
        action='store_true',
        help='Print a ready-to-paste CLAUDE.md / AGENTS.md governance rules snippet and exit',
    )
    args = parser.parse_args(argv)

    if args.print_rules:
        print(render_rules_snippet())
        return 0

    targets = target_paths(
        args.target,
        args.scope,
        home_dir=Path(args.home) if args.home else None,
        project_dir=Path(args.project_dir) if args.project_dir else None,
    )
    results = []
    for entry in targets:
        dest = entry['destination']
        if args.uninstall:
            outcome = uninstall_one(dest, dry_run=args.dry_run)
        else:
            outcome = install_one(dest, mode=args.mode, force=args.force, dry_run=args.dry_run)
        outcome['target'] = entry['target']
        results.append(outcome)

    payload = {
        'skill': SKILL_NAME,
        'source_root': str(resolve_path(ROOT)),
        'scope': args.scope,
        'dry_run': args.dry_run,
        'operation': 'uninstall' if args.uninstall else 'install',
        'results': results,
        'next_step': (
            'Run `--print-rules` to get the always-on CLAUDE.md / AGENTS.md governance snippet '
            'for your PCB project.'
        ),
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        raise SystemExit(2)
