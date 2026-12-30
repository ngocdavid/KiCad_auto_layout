#!/usr/bin/env python3
"""KiCad 9/10 manufacturing export with mandatory ERC/DRC, Design Variants, Jobsets, and approval gates.
Dry-run is default, --execute produces files without altering source project.
"""
import argparse, json, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]
import workflow
from common.path_utils import canonical_files, relative_name, resolve_path


def run(cmd):
    r = subprocess.run(cmd, text=True, encoding='utf-8', errors='replace', capture_output=True, timeout=300)
    if r.returncode:
        raise RuntimeError(f'Command failed {r.returncode}: {cmd}\n{r.stdout}\n{r.stderr}')
    return {'command': cmd, 'stdout': r.stdout[-3000:]}


def validate_variant(variant):
    if variant is None:
        return None
    if not isinstance(variant, str) or not variant.strip() or any(c in variant for c in ('/', '\\', '\x00', '\n', '\r')):
        raise ValueError('Invalid KiCad Design Variant name')
    return variant.strip()


def prepare(project, out):
    project = resolve_path(project)
    out = resolve_path(out)
    pros = sorted(project.glob('*.kicad_pro'))
    if len(pros) != 1:
        raise ValueError('Exactly one root .kicad_pro required')
    stem = pros[0].stem
    sch = project / (stem + '.kicad_sch')
    board = project / (stem + '.kicad_pcb')
    if not sch.is_file() or not board.is_file():
        raise ValueError('Root schematic and PCB must match .kicad_pro stem; hierarchical sub-sheets are allowed')
    if out.is_relative_to(project) and out != project / 'release' and not out.is_relative_to(project / 'release'):
        raise ValueError('Inside project, output must be under release/ directory')
    return sch, board


def build_commands(sch, board, out, *, cli='kicad-cli', variant=None, jobset=None, jobset_output=None, with_renders=False):
    variant = validate_variant(variant)
    var_args = ['--variant', variant] if variant else []
    cmds = [
        [cli, 'sch', 'erc', '--severity-all', '--exit-code-violations', '-o', str(out / 'reports' / 'erc.txt'), str(sch)],
        [cli, 'pcb', 'drc', '--severity-all', '--schematic-parity', '--exit-code-violations', '-o', str(out / 'reports' / 'drc.txt'), str(board)],
    ]
    if jobset is not None:
        js = resolve_path(jobset)
        if not js.is_file() or js.suffix.lower() != '.kicad_jobset':
            raise ValueError('Existing .kicad_jobset file required')
        pro = board.with_suffix('.kicad_pro')
        if not pro.is_file():
            raise ValueError('Matching root .kicad_pro required for jobset run')
        jcmd = [cli, 'jobset', 'run', '--stop-on-error', '-f', str(js)]
        if jobset_output:
            jcmd.extend(['--output', jobset_output])
        jcmd.append(str(pro))
        cmds.append(jcmd)
    else:
        cmds.extend([
            [cli, 'sch', 'export', 'bom', *var_args, '-o', str(out / 'assembly' / 'bom.csv'), str(sch)],
            [cli, 'pcb', 'export', 'gerbers', *var_args, '-o', str(out / 'fabrication' / 'gerbers'), str(board)],
            [cli, 'pcb', 'export', 'drill', '-o', str(out / 'fabrication' / 'gerbers'), str(board)],
            [cli, 'pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'both', *var_args, '-o', str(out / 'assembly' / 'positions.csv'), str(board)],
            [cli, 'pcb', 'export', 'step', *var_args, '-o', str(out / 'mechanical' / 'board.step'), str(board)],
            [cli, 'sch', 'export', 'pdf', *var_args, '-o', str(out / 'documentation' / 'schematic.pdf'), str(sch)],
        ])
    if with_renders:
        for side, fname in (('top', 'pcb_top.png'), ('bottom', 'pcb_bottom.png')):
            cmds.append([cli, 'pcb', 'render', '--side', side, '--width', '1600', '--height', '900', '--background', 'opaque', '--quality', 'high', *var_args, '-o', str(out / 'documentation' / fname), str(board)])
    return cmds


def zip_package(out, name, folders):
    target = out / name
    with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for folder in folders:
            folder_path = out / folder
            if not folder_path.exists():
                continue
            for file in sorted(folder_path.rglob('*')):
                if file.is_file():
                    z.write(file, relative_name(out, file))
    if not zipfile.is_zipfile(target):
        raise RuntimeError('Archive verification failed')
    return target


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project', required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--execute', action='store_true')
    p.add_argument('--variant', help='Optional KiCad 10 Design Variant name for BOM/Gerber/POS/STEP/PDF/render exports')
    p.add_argument('--jobset', help='Optional KiCad 9/10 .kicad_jobset file executed after mandatory ERC/DRC gates')
    p.add_argument('--jobset-output', help='Optional specific output name inside --jobset')
    p.add_argument('--with-renders', action='store_true', help='Also export top/bottom 3D PNG renders to documentation/')
    p.add_argument('--kicad-cli', default='kicad-cli')
    p.add_argument('--force-with-warnings', action='store_true', help='Not supported: review KiCad reports manually')
    a = p.parse_args()
    if a.force_with_warnings:
        raise ValueError('--force-with-warnings is not supported; resolve or manually review KiCad reports')
    if a.jobset_output and not a.jobset:
        raise ValueError('--jobset-output requires --jobset')
    proj = resolve_path(a.project)
    out = resolve_path(a.output)
    sch, board = prepare(proj, out)
    data = workflow.read(proj)
    for n in range(1, 5):
        ok, why = workflow.approved(proj, data, n)
        if not ok:
            raise ValueError(f'Stage {n} not approved/fresh: {why}')
    # Critical provenance check: the LIVE source must match the approved immutable
    # design snapshots. Otherwise a different PCB could be fabricated after approval.
    for stage, kind, live in [('1', 'schematic', sch), ('4', 'board', board)]:
        expected = data['stages'][stage]['evidence'][kind]['sha256']
        if workflow.sha(live) != expected:
            raise ValueError(f'Live {kind} does not match approved stage-{stage} snapshot: {live}')
    variant = validate_variant(a.variant)
    jobset_path = resolve_path(a.jobset) if a.jobset else None
    cmd = build_commands(
        sch, board, out, cli=a.kicad_cli, variant=variant,
        jobset=jobset_path, jobset_output=a.jobset_output, with_renders=a.with_renders,
    )
    if not a.execute:
        summary = {
            'dry_run': True,
            'variant': variant,
            'jobset': str(jobset_path) if jobset_path else None,
            'with_renders': a.with_renders,
            'commands': cmd,
            'warning': 'Release requires user review of supplier requirements, centroid rotations, BOM MPN and stackup.',
        }
        print(json.dumps(summary, indent=2))
        return
    exe = shutil.which(a.kicad_cli)
    if not exe:
        raise RuntimeError('kicad-cli not installed')
    ver = subprocess.run([exe, 'version'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
    if ver.returncode or not ver.stdout.strip():
        raise RuntimeError('Cannot attest KiCad CLI version')
    if out.exists() and any(out.iterdir()):
        raise ValueError('Output directory must be empty; prevent accidental overwrite/stale manufacturing data')
    for folder in ('reports', 'fabrication/gerbers', 'assembly', 'mechanical', 'documentation'):
        (out / folder).mkdir(parents=True, exist_ok=True)
    cmd = [[exe, *c[1:]] for c in cmd]
    logs = []
    for c in cmd:
        logs.append(run(c))
    files = canonical_files(out, (f for f in sorted(out.rglob('*')) if f.is_file()), workflow.sha)
    if not any(k.endswith('.gbr') or k.endswith('.gtl') or k.endswith('.gbl') for k in files):
        raise RuntimeError('No Gerber files found; release incomplete')
    if not any('drl' in k.lower() for k in files):
        raise RuntimeError('No drill files found; release incomplete')
    fab = zip_package(out, 'fab_package.zip', ['fabrication'])
    assembly = zip_package(out, 'assembly_package.zip', ['assembly', 'mechanical', 'documentation', 'reports'])
    files[fab.name] = workflow.sha(fab)
    files[assembly.name] = workflow.sha(assembly)
    manifest = {
        'schema': 'kicad-pcba-release-v2.7',
        'source_schematic_sha256': workflow.sha(sch),
        'source_pcb_sha256': workflow.sha(board),
        'kicad_cli_version': ver.stdout.strip(),
        'variant': variant,
        'jobset': str(jobset_path) if jobset_path else None,
        'jobset_sha256': workflow.sha(jobset_path) if jobset_path else None,
        'with_renders': a.with_renders,
        'files_sha256': files,
        'commands': [log['command'] for log in logs],
        'requires_manual_review': [
            'Manufacturer stackup/copper/drill/mask capability',
            'BOM manufacturer part numbers, sourcing and DNP variants',
            'Component rotations and pick-and-place origin verified with assembler',
            'Stencil/paste, panelization, polarity and pin-1 orientation',
            'Design sign-off and assembly drawings',
        ],
    }
    (out / 'release_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print('Exported', len(files), 'files to', out, '; record release_manifest.json, fab_package.zip and assembly_package.zip for stage 5; MANUAL SIGNOFF REQUIRED')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        print('ERROR:', exc, file=sys.stderr)
        sys.exit(2)
