#!/usr/bin/env python3
"""Probe installed tools; availability is not a compatibility certification."""
import argparse, importlib.util, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def probe(cli='kicad-cli', check_ipc=True):
    p = shutil.which(cli)
    kipy_present = importlib.util.find_spec('kipy') is not None
    pcbnew_present = importlib.util.find_spec('pcbnew') is not None
    ipc_status = 'KIPY_NOT_INSTALLED' if not kipy_present else 'NOT_TESTED'
    ipc_detail = None
    if kipy_present and check_ipc:
        try:
            from board_model.ipc_adapter import probe_ipc
            ipc_detail = probe_ipc(timeout_ms=1500)
            ipc_status = ipc_detail['status']
        except Exception as exc:
            ipc_status = 'ERROR'
            ipc_detail = {'status': 'ERROR', 'reason': str(exc)}
    result = {
        'sexpr': 'AVAILABLE',
        'pcbnew_module': pcbnew_present,
        'kipy_module': kipy_present,
        'native_cli': 'NOT_FOUND',
        'native_validation': 'NOT_RUN',
        'ipc_connection': ipc_status,
        'ipc': ipc_detail,
        'swig_deprecation_note': 'Legacy SWIG pcbnew bindings are deprecated in KiCad 9/10 and removed in KiCad 11; prefer kicad-python (kipy) IPC API when live KiCad is running.' if (pcbnew_present and not kipy_present) else None,
        'features': {},
    }
    if p:
        try:
            r = subprocess.run([p, 'version'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=10)
            result['native_cli'] = 'AVAILABLE' if r.returncode == 0 and r.stdout.strip() else 'ERROR'
            result['version'] = r.stdout.strip()
            result['path'] = p
            probes = [
                ('drc_json', ['pcb', 'drc', '--help']),
                ('bom_variant', ['sch', 'export', 'bom', '--help']),
                ('pcb_render', ['pcb', 'render', '--help']),
                ('pcb_svg', ['pcb', 'export', 'svg', '--help']),
                ('jobset_run', ['jobset', 'run', '--help']),
            ]
            for name, args in probes:
                h = subprocess.run([p, *args], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=10)
                result['features'][name] = {
                    'help_ok': h.returncode == 0,
                    'json_token': 'json' in h.stdout,
                    'variant_token': '--variant' in h.stdout,
                    'parity_token': '--schematic-parity' in h.stdout,
                    'stop_on_error_token': '--stop-on-error' in h.stdout,
                }
        except (OSError, subprocess.TimeoutExpired):
            result['native_cli'] = 'ERROR'
    return result


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('--kicad-cli', default='kicad-cli')
    z = a.parse_args()
    print(json.dumps(probe(z.kicad_cli), indent=2))
