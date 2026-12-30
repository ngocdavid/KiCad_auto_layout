"""Isolated external autorouter launcher (Freerouting 2.x native binary or legacy JAR)
and standardized quarantine audit for Freerouting, OrthoRoute, DeepPCB, and Quilter.

No automatic SES import and no production promotion.
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from common.path_utils import resolve_path

SUPPORTED_EXTERNAL_ENGINES = ('freerouting', 'orthoroute', 'deeppcb', 'quilter', 'external')
EXTERNAL_AUDIT_SCHEMA = 'kicad-v38-external-audit-v310-1'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def freerouting(dsn, jar, expected_jar_sha256, output, timeout=600, *, max_passes=None, engine_mode='auto'):
    """Run Freerouting 2.x native binary or legacy Java JAR on an isolated DSN copy.

    Args:
        dsn: Existing Specctra .dsn path.
        jar: Path to a verified Freerouting native executable (2.x) or .jar file.
        expected_jar_sha256: Pinned SHA-256 hex digest of the binary/JAR.
        output: New .ses path to write on success (never overwrites).
        timeout: Bounded wall-clock timeout in seconds (1..3600).
        max_passes: Optional optimizer pass limit (1..500, passed via -mp).
        engine_mode: 'auto' (.jar -> jar, otherwise native), 'jar', or 'native'.
    """
    dsn = resolve_path(dsn)
    executable = resolve_path(jar)
    out = resolve_path(output)
    if dsn.suffix.lower() != '.dsn' or not dsn.is_file() or not executable.is_file() or out.suffix.lower() != '.ses' or out.exists() or out in (dsn, executable):
        raise ValueError('Existing DSN/executable and a new SES path required')
    if type(timeout) != int or not 1 <= timeout <= 3600:
        raise ValueError('Invalid external timeout')
    if max_passes is not None and (type(max_passes) != int or not 1 <= max_passes <= 500):
        raise ValueError('max_passes must be an integer between 1 and 500')
    if engine_mode not in ('auto', 'jar', 'native'):
        raise ValueError('engine_mode must be auto, jar, or native')

    resolved_mode = ('jar' if executable.suffix.lower() == '.jar' else 'native') if engine_mode == 'auto' else engine_mode
    before = sha(dsn)
    bin_hash = sha(executable)
    if bin_hash != expected_jar_sha256:
        raise ValueError('Unverified external router hash')

    java = None
    if resolved_mode == 'jar':
        java = shutil.which('java')
        if not java:
            raise RuntimeError('Java unavailable (for Freerouting 2.x native binary, use --mode native)')

    mp_args = ['-mp', str(max_passes)] if max_passes is not None else []
    with tempfile.TemporaryDirectory(prefix='pcb-v38-freerouting-') as td:
        work = Path(td)
        local = work / 'source.dsn'
        ses = work / 'result.ses'
        shutil.copy2(dsn, local)
        if sha(local) != before:
            raise ValueError('External input changed during copy')
        if resolved_mode == 'jar':
            j = work / 'router.jar'
            shutil.copy2(executable, j)
            if sha(j) != bin_hash:
                raise ValueError('External input changed during copy')
            cmd = [java, '-jar', str(j), '-de', str(local), '-do', str(ses), *mp_args]
        else:
            cmd = [str(executable), '-de', str(local), '-do', str(ses), *mp_args]
        r = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
        if r.returncode or not ses.is_file() or not ses.stat().st_size:
            raise RuntimeError('Freerouting did not generate SES: ' + (r.stderr or r.stdout)[-2000:])
        data = ses.read_bytes()
        if not data.lstrip().startswith(b'(session'):
            raise ValueError('Unexpected SES header')
        if sha(dsn) != before or sha(executable) != bin_hash or sha(local) != before:
            raise ValueError('Input changed')
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open('xb') as f:
            f.write(data)
    return {
        'status': 'SES_PREVIEW_ONLY',
        'engine': 'freerouting',
        'engine_mode': resolved_mode,
        'max_passes': max_passes,
        'dsn_sha256': before,
        'jar_sha256': bin_hash,
        'executable_sha256': bin_hash,
        'ses_sha256': sha(out),
        'session': str(out),
        'import_allowed': False,
        'note': 'Manual import to isolated quarantine copy, then run audit-external + native DRC + engineering review; not production autorouting.',
    }


def audit_external_engine(before, after, scope_doc, *, engine='external', native_drc=False, visual_dir=None, project=None, schematic=None, kicad_cli='kicad-cli'):
    """Standardized quarantine audit for any external autorouter (Freerouting 2.x, OrthoRoute, DeepPCB, Quilter)."""
    if engine not in SUPPORTED_EXTERNAL_ENGINES:
        raise ValueError(f'Unsupported external engine: {engine}')
    allowed_nets = scope_doc.get('allowed_nets')
    allowed_layers = scope_doc.get('allowed_layers')
    if not isinstance(allowed_nets, list) or not isinstance(allowed_layers, list):
        raise ValueError('Scope JSON must provide allowed_nets and allowed_layers lists')

    from board_model.compare import compare as board_compare
    from .transaction import audit_external

    before_p = resolve_path(before)
    after_p = resolve_path(after)
    scope_audit = audit_external(before_p, after_p, allowed_nets, allowed_layers)
    diff = board_compare(before_p, after_p)

    blockers = []
    if diff.get('status') == 'BLOCKED_LOCKED_CHANGE':
        blockers.append('LOCKED_COPPER_OR_FIXED_PROTECTED_CHANGE')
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
        status = 'EXTERNAL_CANDIDATE_SCREEN_REVIEW_REQUIRED'

    return {
        'schema': EXTERNAL_AUDIT_SCHEMA,
        'engine': engine,
        'status': status,
        'blockers': blockers,
        'source_sha256': scope_audit['source_sha256'],
        'candidate_sha256': scope_audit['candidate_sha256'],
        'scope_audit': scope_audit,
        'board_compare': diff,
        'native_drc': drc_report,
        'visual_review': visual_report,
        'native_drc_required': True,
        'approval': False,
        'release_allowed': False,
        'note': f'External {engine} output remains quarantined until reviewed against native DRC, SI/PI constraints, and signed production workflow.',
    }
