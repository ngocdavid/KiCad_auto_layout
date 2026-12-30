#!/usr/bin/env python3
"""KiCad 9/10/11 IPC bridge & MCP post-edit governance audit CLI.

Provides read-only live KiCad IPC inspection (`probe`, `inspect`) and a strict
fail-closed governance gate (`audit-mcp-edit`) for verifying changes produced by
external KiCad MCP servers against pinned baselines, locked copper, authorized
scopes, native DRC, and visual review artifacts.
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]

from board_model.compare import compare as board_compare
from board_model.ipc_adapter import probe_ipc, read_board_ipc
from common.path_utils import resolve_path

MCP_AUDIT_SCHEMA = 'kicad-mcp-governance-audit-v310-1'


def emit_json(doc, out_path, project=None, inputs=()):
    text = json.dumps(doc, indent=2, ensure_ascii=False, allow_nan=False) + '\n'
    if not out_path:
        print(text, end='')
        return
    out = resolve_path(out_path)
    if out.suffix.lower() != '.json':
        raise ValueError('Output report must be a new .json file')
    if any(part in ('.pcb-agent-evidence', 'release') for part in out.parts):
        raise ValueError('Refusing to write into .pcb-agent-evidence or release')
    if out in {resolve_path(x) for x in inputs if x}:
        raise ValueError('Output path aliases input file')
    if project is not None:
        root = resolve_path(project)
        if out.is_relative_to(root) and not any(out.is_relative_to(root / d) for d in ('review', 'evidence')):
            raise ValueError('Inside project, report must be under review/ or evidence/')
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('x', encoding='utf-8') as f:
        f.write(text)


def audit_mcp_edit(baseline, after, *, scope_path=None, project=None, native_drc=False, visual_dir=None, schematic=None, kicad_cli='kicad-cli'):
    before_p = resolve_path(baseline)
    after_p = resolve_path(after)
    if not before_p.is_file() or before_p.suffix.lower() != '.kicad_pcb':
        raise ValueError('Existing baseline .kicad_pcb required')
    if not after_p.is_file() or after_p.suffix.lower() != '.kicad_pcb':
        raise ValueError('Existing candidate/after .kicad_pcb required')

    diff = board_compare(before_p, after_p)
    blockers = []
    if diff.get('status') == 'BLOCKED_LOCKED_CHANGE':
        blockers.append('LOCKED_COPPER_OR_FIXED_PROTECTED_CHANGE')

    scope_audit = None
    if scope_path is not None:
        from layout_v38.transaction import audit_external
        scope_doc = json.loads(resolve_path(scope_path).read_text(encoding='utf-8'))
        allowed_nets = scope_doc.get('allowed_nets')
        allowed_layers = scope_doc.get('allowed_layers')
        if not isinstance(allowed_nets, list) or not isinstance(allowed_layers, list):
            raise ValueError('Scope JSON must provide allowed_nets and allowed_layers lists')
        scope_audit = audit_external(before_p, after_p, allowed_nets, allowed_layers)
        if scope_audit.get('status') != 'ADDITIVE_SCOPE_SCREEN_ONLY':
            blockers.append('EXTERNAL_SCOPE_VIOLATION')

    drc_report = None
    if native_drc:
        from native_smoke_v37 import run as native_run
        drc_report = native_run(after_p, kicad_cli)['native_drc']
        if not drc_report.get('zero_reported_issues'):
            blockers.append('NATIVE_DRC_NOT_CLEAN')

    visual_report = None
    if visual_dir is not None:
        from visual_review import run_visual_review
        visual_report = run_visual_review(after_p, visual_dir, project=project, schematic=schematic, cli=kicad_cli)
        if visual_report.get('status') != 'VISUAL_ARTIFACTS_READY_REVIEW_REQUIRED':
            blockers.append('VISUAL_REVIEW_INCOMPLETE')

    if 'LOCKED_COPPER_OR_FIXED_PROTECTED_CHANGE' in blockers:
        status = 'BLOCKED_LOCKED_CHANGE'
    elif 'EXTERNAL_SCOPE_VIOLATION' in blockers:
        status = 'BLOCKED_SCOPE'
    elif 'NATIVE_DRC_NOT_CLEAN' in blockers:
        status = 'BLOCKED_NATIVE_DRC'
    elif blockers:
        status = 'BLOCKED'
    else:
        status = 'MCP_EDIT_SCREEN_REVIEW_REQUIRED'

    return {
        'schema': MCP_AUDIT_SCHEMA,
        'status': status,
        'blockers': blockers,
        'baseline_board': str(before_p),
        'after_board': str(after_p),
        'board_compare': diff,
        'scope_audit': scope_audit,
        'native_drc': drc_report,
        'visual_review': visual_report,
        'approval': False,
        'release_allowed': False,
        'next_action': 'Resolve all blockers before recording stage evidence.' if blockers else 'Review diff, native DRC, and visual renders; record evidence via workflow.py and obtain external human Ed25519 sign-off.',
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)

    q = sub.add_parser('probe', help='Check kipy availability and live KiCad IPC connectivity')
    q.add_argument('--socket', help='Explicit KiCad IPC socket URI (default: KICAD_API_SOCKET / auto)')
    q.add_argument('--timeout-ms', type=int, default=2000)
    q.add_argument('-o', '--output')

    q = sub.add_parser('inspect', help='Read-only live board inspection via KiCad IPC API')
    q.add_argument('--board', help='Expected .kicad_pcb path to verify open board identity and detect unsaved edits')
    q.add_argument('--socket', help='Explicit KiCad IPC socket URI')
    q.add_argument('--timeout-ms', type=int, default=5000)
    q.add_argument('--project', help='Optional project root for report containment check')
    q.add_argument('-o', '--output')

    q = sub.add_parser('audit-mcp-edit', help='Governance diff/scope/DRC/visual audit after external MCP edits')
    q.add_argument('--baseline', required=True, help='Baseline .kicad_pcb prior to MCP edits')
    q.add_argument('--after', required=True, help='Saved .kicad_pcb after MCP edits')
    q.add_argument('--scope', help='Optional scope JSON (allowed_nets, allowed_layers) for additive-only audit')
    q.add_argument('--project', help='Optional project root for report/visual containment check')
    q.add_argument('--native-drc', action='store_true', help='Run native kicad-cli DRC on --after')
    q.add_argument('--visual-dir', help='Optional new directory to generate visual-review PNG/SVG artifacts for --after')
    q.add_argument('--schematic', help='Optional .kicad_sch passed to visual-review when --visual-dir is set')
    q.add_argument('--kicad-cli', default='kicad-cli')
    q.add_argument('-o', '--output')

    a = p.parse_args()
    try:
        if a.cmd == 'probe':
            res = probe_ipc(socket_path=a.socket, timeout_ms=a.timeout_ms)
            emit_json(res, a.output)
            return 0 if res['status'] in ('CONNECTED', 'NO_OPEN_BOARD') else 2
        if a.cmd == 'inspect':
            res = read_board_ipc(expected_board=a.board, socket_path=a.socket, timeout_ms=a.timeout_ms)
            emit_json(res, a.output, project=a.project, inputs=(a.board,))
            return 0 if res['status'] == 'IPC_READ_VALIDATED' else 2
        res = audit_mcp_edit(
            a.baseline, a.after, scope_path=a.scope, project=a.project,
            native_drc=a.native_drc, visual_dir=a.visual_dir, schematic=a.schematic, kicad_cli=a.kicad_cli,
        )
        emit_json(res, a.output, project=a.project, inputs=(a.baseline, a.after, a.scope, a.schematic))
        return 0 if res['status'] == 'MCP_EDIT_SCREEN_REVIEW_REQUIRED' else 2
    except (ValueError, RuntimeError, OSError, KeyError, TypeError) as exc:
        print('ERROR:', exc, file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
