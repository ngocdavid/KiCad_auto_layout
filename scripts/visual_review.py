#!/usr/bin/env python3
"""KiCad 10 multimodal visual review generator (3D PNG renders + 2D SVG overlays).

Read-only on design sources: verifies source SHA-256 before and after export.
Visual artifacts aid human and AI inspection; they never replace native ERC/DRC
or signed stage approval.
"""
import argparse, hashlib, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]
from common.path_utils import resolve_path

SCHEMA = 'kicad-visual-review-v39-1'
VISUAL_CHECKLIST = [
    'Verify silkscreen legibility, no text over pads/vias, and clear pin-1/polarity markers.',
    'Check connector, mounting-hole, and mechanical keepout clearances on top and bottom views.',
    'Check high-density IC/BGA/QFP fanout symmetry, component orientation, and thermal pad clearance.',
    'Confirm DNP/Design Variant population matches intended assembly configuration.',
    'Confirm visual findings are reconciled with native ERC/DRC; visual review is not DRC proof.',
]


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as fp:
        for chunk in iter(lambda: fp.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def validate_variant(variant):
    if variant is None:
        return None
    if not isinstance(variant, str) or not variant.strip() or any(c in variant for c in ('/', '\\', '\x00', '\n', '\r')):
        raise ValueError('Invalid KiCad variant name')
    return variant.strip()


def validate_out_dir(out_dir, project=None, inputs=()):
    out = resolve_path(out_dir)
    if any(part in ('.pcb-agent-evidence', 'release') for part in out.parts):
        raise ValueError('Visual review output cannot be inside .pcb-agent-evidence or release')
    for inp in inputs:
        if inp:
            p = resolve_path(inp)
            if out == p or p.is_relative_to(out) or out.is_relative_to(p):
                raise ValueError('Output directory conflicts with input file path')
    if project is not None:
        root = resolve_path(project)
        if out.is_relative_to(root) and not any(out.is_relative_to(root / d) for d in ('review', 'evidence')):
            raise ValueError('Inside project, visual review output must be under review/ or evidence/')
    return out


def build_plan(board, out_dir, *, schematic=None, cli='kicad-cli', variant=None, width=1600, height=900, quality='basic', iso=False, skip_render=False):
    board = resolve_path(board)
    if not board.is_file() or board.suffix.lower() != '.kicad_pcb':
        raise ValueError('Existing .kicad_pcb file required')
    sch = None
    if schematic is not None:
        sch = resolve_path(schematic)
        if not sch.is_file() or sch.suffix.lower() != '.kicad_sch':
            raise ValueError('Existing .kicad_sch file required')
    variant = validate_variant(variant)
    if quality not in ('basic', 'high'):
        raise ValueError('Quality must be basic or high')
    if not (256 <= int(width) <= 8192 and 256 <= int(height) <= 8192):
        raise ValueError('Image dimensions must be between 256 and 8192 px')
    out = resolve_path(out_dir)
    var_args = ['--variant', variant] if variant else []
    jobs = []
    if not skip_render:
        for side, fname in (('top', 'pcb_top.png'), ('bottom', 'pcb_bottom.png')):
            jobs.append({
                'kind': f'pcb_render_{side}',
                'path': out / fname,
                'command': [cli, 'pcb', 'render', '--side', side, '--width', str(int(width)), '--height', str(int(height)), '--background', 'opaque', '--quality', quality, *var_args, '-o', str(out / fname), str(board)],
            })
        if iso:
            jobs.append({
                'kind': 'pcb_render_iso',
                'path': out / 'pcb_iso.png',
                'command': [cli, 'pcb', 'render', '--side', 'top', '--rotate', '-45,0,45', '--perspective', '--width', str(int(width)), '--height', str(int(height)), '--background', 'opaque', '--quality', quality, *var_args, '-o', str(out / 'pcb_iso.png'), str(board)],
            })
    jobs.append({
        'kind': 'pcb_svg_front',
        'path': out / 'pcb_front.svg',
        'command': [cli, 'pcb', 'export', 'svg', '--layers', 'F.Cu,F.SilkS,F.CrtYd,Edge.Cuts', '--mode-single', '--exclude-drawing-sheet', '--page-size-mode', '2', *var_args, '-o', str(out / 'pcb_front.svg'), str(board)],
    })
    jobs.append({
        'kind': 'pcb_svg_back',
        'path': out / 'pcb_back.svg',
        'command': [cli, 'pcb', 'export', 'svg', '--layers', 'B.Cu,B.SilkS,B.CrtYd,Edge.Cuts', '--mode-single', '--mirror', '--exclude-drawing-sheet', '--page-size-mode', '2', *var_args, '-o', str(out / 'pcb_back.svg'), str(board)],
    })
    if sch is not None:
        sch_dir = out / 'schematic_svg'
        jobs.append({
            'kind': 'schematic_svg',
            'path': sch_dir,
            'is_dir': True,
            'command': [cli, 'sch', 'export', 'svg', '--exclude-drawing-sheet', *var_args, '-o', str(sch_dir), str(sch)],
        })
    return board, sch, out, variant, jobs


def run_visual_review(board, out_dir, *, project=None, schematic=None, cli='kicad-cli', variant=None, width=1600, height=900, quality='basic', iso=False, skip_render=False, dry_run=False):
    out = validate_out_dir(out_dir, project=project, inputs=(board, schematic))
    board, sch, out, variant, jobs = build_plan(
        board, out, schematic=schematic, cli=cli, variant=variant,
        width=width, height=height, quality=quality, iso=iso, skip_render=skip_render,
    )
    board_sha_before = sha(board)
    sch_sha_before = sha(sch) if sch else None
    if dry_run:
        return {
            'schema': SCHEMA,
            'status': 'DRY_RUN',
            'source_pcb': str(board),
            'source_pcb_sha256': board_sha_before,
            'source_schematic': str(sch) if sch else None,
            'source_schematic_sha256': sch_sha_before,
            'output_dir': str(out),
            'variant': variant,
            'commands': [j['command'] for j in jobs],
            'visual_checklist': VISUAL_CHECKLIST,
            'approval': False,
        }
    exe = shutil.which(cli)
    if not exe:
        return {
            'schema': SCHEMA,
            'status': 'NOT_TESTED',
            'reason': f'kicad-cli not found: {cli}',
            'source_pcb': str(board),
            'source_pcb_sha256': board_sha_before,
            'source_schematic': str(sch) if sch else None,
            'source_schematic_sha256': sch_sha_before,
            'variant': variant,
            'artifacts': [],
            'approval': False,
        }
    ver = subprocess.run([exe, 'version'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
    if ver.returncode != 0 or not ver.stdout.strip():
        raise RuntimeError('Unable to determine kicad-cli version')
    if out.exists() and any(out.iterdir()):
        raise ValueError('Output directory must be empty; refusing to overwrite existing visual artifacts')
    out.mkdir(parents=True, exist_ok=True)
    prl = board.with_suffix('.kicad_prl')
    had_prl = prl.exists()
    artifacts = []
    errors = []
    try:
        for job in jobs:
            cmd = [exe, *job['command'][1:]]
            if job.get('is_dir'):
                job['path'].mkdir(parents=True, exist_ok=True)
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=240)
            if proc.returncode != 0:
                errors.append({'kind': job['kind'], 'exit_code': proc.returncode, 'stderr': (proc.stderr or proc.stdout)[-1000:]})
                continue
            if job.get('is_dir'):
                svgs = sorted(p for p in job['path'].glob('*.svg') if p.is_file())
                if not svgs:
                    errors.append({'kind': job['kind'], 'exit_code': proc.returncode, 'stderr': 'No schematic SVG files generated'})
                for s in svgs:
                    artifacts.append({'kind': job['kind'], 'path': s.relative_to(out).as_posix(), 'bytes': s.stat().st_size, 'sha256': sha(s)})
            else:
                target = job['path']
                if not target.is_file() or not target.stat().st_size:
                    errors.append({'kind': job['kind'], 'exit_code': proc.returncode, 'stderr': 'Artifact missing or empty'})
                else:
                    artifacts.append({'kind': job['kind'], 'path': target.relative_to(out).as_posix(), 'bytes': target.stat().st_size, 'sha256': sha(target)})
    finally:
        # KiCad 10 CLI may auto-create a .kicad_prl sidecar next to the source board; keep source tree clean.
        if not had_prl and prl.exists():
            try:
                prl.unlink()
            except OSError:
                pass
    if sha(board) != board_sha_before or (sch and sha(sch) != sch_sha_before):
        raise RuntimeError('Source design changed during read-only visual review')
    status = 'VISUAL_ARTIFACTS_READY_REVIEW_REQUIRED' if artifacts and not errors else 'PARTIAL_VISUAL_ARTIFACTS_REVIEW_REQUIRED' if artifacts else 'FAILED'
    report = {
        'schema': SCHEMA,
        'status': status,
        'kicad_cli': str(exe),
        'kicad_cli_version': ver.stdout.strip(),
        'source_pcb': str(board),
        'source_pcb_sha256': board_sha_before,
        'source_schematic': str(sch) if sch else None,
        'source_schematic_sha256': sch_sha_before,
        'source_unchanged': True,
        'output_dir': str(out),
        'variant': variant,
        'artifacts': artifacts,
        'errors': errors,
        'visual_checklist': VISUAL_CHECKLIST,
        'approval': False,
        'note': 'Visual artifacts augment human and AI multimodal inspection; never replace native ERC/DRC or signed engineering approval.',
    }
    manifest_path = out / 'visual_review.json'
    with manifest_path.open('x', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write('\n')
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('board', help='Path to .kicad_pcb file')
    p.add_argument('--out-dir', '-o', required=True, help='New/empty output directory for visual artifacts and visual_review.json')
    p.add_argument('--project', help='Optional project root directory to enforce review/ or evidence/ output containment')
    p.add_argument('--schematic', help='Optional .kicad_sch file to also export schematic SVGs')
    p.add_argument('--variant', help='Optional KiCad 10 Design Variant name')
    p.add_argument('--width', type=int, default=1600)
    p.add_argument('--height', type=int, default=900)
    p.add_argument('--quality', choices=['basic', 'high'], default='basic')
    p.add_argument('--iso', action='store_true', help='Also render isometric 3D PCB view')
    p.add_argument('--skip-render', action='store_true', help='Skip 3D PNG renders and export 2D SVGs only')
    p.add_argument('--kicad-cli', default='kicad-cli')
    p.add_argument('--dry-run', action='store_true', help='Print exact command plan without running kicad-cli')
    a = p.parse_args()
    try:
        report = run_visual_review(
            a.board, a.out_dir, project=a.project, schematic=a.schematic,
            cli=a.kicad_cli, variant=a.variant, width=a.width, height=a.height,
            quality=a.quality, iso=a.iso, skip_render=a.skip_render, dry_run=a.dry_run,
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report['status'] in ('DRY_RUN', 'VISUAL_ARTIFACTS_READY_REVIEW_REQUIRED') else 2
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        print('ERROR:', exc, file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
