"""Read-only KiCad 9/10/11 IPC API (kicad-python / kipy) adapter.

Decouples live KiCad inspection from deprecated SWIG `pcbnew` bindings (removed
in KiCad 11). `kipy` is an optional dependency loaded lazily; missing `kipy` or
an inactive KiCad GUI fails closed with explicit machine-readable statuses.
"""
from __future__ import annotations

import hashlib
import importlib.util
import math
import os
from pathlib import Path

from common.path_utils import resolve_path
from .reader import arc_length, read as read_sexpr

IPC_SCHEMA = 'kicad-ipc-inventory-v310-1'
IPC_LIMITATIONS = [
    'Live IPC state may differ from saved disk files until the user saves in KiCad.',
    'Read-only inspection only; never modifies the open board or bypasses native ERC/DRC.',
    'Live IPC inventory is not a manufacturing sign-off or automatic routing authorization.',
]


def is_available():
    return importlib.util.find_spec('kipy') is not None


def _timeout_ms(override=None):
    raw = os.environ.get('PCB_AGENT_IPC_TIMEOUT_MS', '3000') if override is None else override
    val = int(raw)
    if not (100 <= val <= 60000):
        raise ValueError('IPC timeout_ms must be between 100 and 60000')
    return val


def _to_mm(val, kipy_units=None):
    if kipy_units is not None and hasattr(kipy_units, 'to_mm'):
        return float(kipy_units.to_mm(val))
    return float(val) / 1_000_000.0


def _vec_nm(pt):
    if pt is None:
        return None
    if hasattr(pt, 'x') and hasattr(pt, 'y'):
        return [int(round(pt.x)), int(round(pt.y))]
    if isinstance(pt, (list, tuple)) and len(pt) >= 2:
        return [int(round(pt[0])), int(round(pt[1]))]
    return None


def _net_name(obj):
    if hasattr(obj, 'net_name') and isinstance(obj.net_name, str):
        return obj.net_name
    net = getattr(obj, 'net', None)
    if net is not None:
        name = getattr(net, 'name', '')
        if isinstance(name, str):
            return name
    return ''


def _layer_label(board, layer):
    if isinstance(layer, str):
        return layer
    if hasattr(board, 'get_layer_name'):
        try:
            name = board.get_layer_name(layer)
            if isinstance(name, str) and name:
                return name
        except Exception:
            pass
    name = getattr(layer, 'name', None)
    return str(name if name is not None else layer)


def _fp_reference(fp):
    rf = getattr(fp, 'reference_field', None)
    if rf is not None:
        txt = getattr(rf, 'text', None)
        val = getattr(txt, 'value', None)
        if isinstance(val, str):
            return val
    ref = getattr(fp, 'reference', None)
    return str(ref) if ref is not None else ''


def _board_identity(board):
    name = getattr(board, 'name', None)
    doc = getattr(board, 'document', None)
    filename = getattr(doc, 'board_filename', None) if doc is not None else None
    project_path = None
    if hasattr(board, 'get_project'):
        try:
            proj = board.get_project()
            project_path = getattr(proj, 'path', None)
        except Exception:
            project_path = None
    board_name = str(filename or name or '')
    full_path = None
    if project_path and board_name:
        candidate = Path(str(project_path)) / board_name
        if candidate.is_file():
            full_path = str(resolve_path(candidate))
    elif board_name and Path(board_name).is_file():
        full_path = str(resolve_path(board_name))
    return {'name': Path(board_name).name if board_name else '', 'raw_name': board_name, 'path': full_path}


def _connect(socket_path=None, kicad_token=None, timeout_ms=None):
    import kipy
    kwargs = {'client_name': 'kicad-auto-layout', 'timeout_ms': _timeout_ms(timeout_ms)}
    sock = socket_path if socket_path is not None else os.environ.get('KICAD_API_SOCKET') or None
    tok = kicad_token if kicad_token is not None else os.environ.get('KICAD_API_TOKEN') or None
    if sock is not None:
        kwargs['socket_path'] = sock
    if tok is not None:
        kwargs['kicad_token'] = tok
    try:
        client = kipy.KiCad(**kwargs)
    except TypeError:
        # Compatibility with minimal mock or older kipy signatures
        client = kipy.KiCad(socket_path=sock) if sock else kipy.KiCad()
    return kipy, client, sock


def probe_ipc(socket_path=None, kicad_token=None, timeout_ms=2000):
    """Non-destructive connectivity probe for KiCad's IPC API."""
    if not is_available():
        return {
            'kipy_installed': False,
            'status': 'KIPY_NOT_INSTALLED',
            'kicad_version': None,
            'api_version': None,
            'version_compatible': None,
            'socket_path': socket_path or os.environ.get('KICAD_API_SOCKET') or 'auto',
            'open_board': None,
            'hint': 'Install optional kicad-python (`pip install kicad-python`) and enable KiCad Preferences -> Plugins -> Enable KiCad API.',
            'note': 'IPC availability is not project DRC or sign-off qualification.',
        }
    try:
        _, client, sock = _connect(socket_path=socket_path, kicad_token=kicad_token, timeout_ms=timeout_ms)
        version = str(client.get_version()) if hasattr(client, 'get_version') else 'UNKNOWN'
        api_version = str(client.get_api_version()) if hasattr(client, 'get_api_version') else None
        compatible = None
        if hasattr(client, 'check_version'):
            try:
                client.check_version()
                compatible = True
            except Exception:
                compatible = False
        open_board = None
        board_status = 'CONNECTED'
        try:
            board = client.get_board()
            if board is not None:
                open_board = _board_identity(board)
            else:
                board_status = 'NO_OPEN_BOARD'
        except Exception:
            board_status = 'NO_OPEN_BOARD'
        return {
            'kipy_installed': True,
            'status': board_status,
            'kicad_version': version,
            'api_version': api_version,
            'version_compatible': compatible,
            'socket_path': sock or 'auto',
            'open_board': open_board,
            'note': 'IPC availability is not project DRC or sign-off qualification.',
        }
    except (ConnectionError, TimeoutError, OSError) as exc:
        return {
            'kipy_installed': True,
            'status': 'NOT_RUNNING',
            'kicad_version': None,
            'api_version': None,
            'version_compatible': None,
            'socket_path': socket_path or os.environ.get('KICAD_API_SOCKET') or 'auto',
            'open_board': None,
            'reason': str(exc),
            'hint': 'Start KiCad 9/10+ with API server enabled or set KICAD_API_SOCKET.',
            'note': 'IPC availability is not project DRC or sign-off qualification.',
        }
    except Exception as exc:
        name = type(exc).__name__.lower()
        status = 'NOT_RUNNING' if any(tok in name for tok in ('connect', 'timeout', 'socket', 'nng')) else 'ERROR'
        return {
            'kipy_installed': True,
            'status': status,
            'kicad_version': None,
            'api_version': None,
            'version_compatible': None,
            'socket_path': socket_path or os.environ.get('KICAD_API_SOCKET') or 'auto',
            'open_board': None,
            'reason': f'{type(exc).__name__}: {exc}',
            'note': 'IPC availability is not project DRC or sign-off qualification.',
        }


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_board_ipc(expected_board=None, socket_path=None, kicad_token=None, timeout_ms=5000):
    """Read active KiCad board over IPC API with strict identity and unsaved-change checks."""
    if not is_available():
        raise RuntimeError('kicad-python (kipy) is not installed; install `pip install kicad-python` or use --backend headless/native')
    try:
        import kipy.util.units as kipy_units
    except Exception:
        kipy_units = None
    _, client, sock = _connect(socket_path=socket_path, kicad_token=kicad_token, timeout_ms=timeout_ms)
    kicad_version = str(client.get_version()) if hasattr(client, 'get_version') else 'UNKNOWN'
    board = client.get_board()
    if board is None:
        raise RuntimeError('No open PCB board in connected KiCad IPC session')
    identity = _board_identity(board)

    expected_path = None
    source_sha = None
    unsaved_suspected = None
    disk_counts = None
    if expected_board is not None:
        expected_path = resolve_path(expected_board)
        if not expected_path.is_file() or expected_path.suffix.lower() != '.kicad_pcb':
            raise ValueError('Expected board must be an existing .kicad_pcb file')
        if identity['name'] and identity['name'].casefold() != expected_path.name.casefold():
            raise ValueError(f"Open KiCad IPC board '{identity['name']}' does not match expected '{expected_path.name}'")
        if identity['path'] and resolve_path(identity['path']) != expected_path:
            raise ValueError(f"Open KiCad IPC board path '{identity['path']}' does not match expected '{expected_path}'")
        source_sha = _sha(expected_path)
        disk_doc = read_sexpr(expected_path)
        disk_tracks = sum(1 for o in disk_doc['objects'].values() if o['kind'] in ('segment', 'arc'))
        disk_vias = sum(1 for o in disk_doc['objects'].values() if o['kind'] == 'via')
        disk_counts = {'footprints': len(disk_doc['footprints']), 'tracks': disk_tracks, 'vias': disk_vias, 'zones': disk_doc['zones']}

    # Stackup / layers
    stackup_layers = []
    if hasattr(board, 'get_stackup'):
        try:
            su = board.get_stackup()
            for lay in getattr(su, 'layers', ()) or ():
                thickness = getattr(lay, 'thickness', 0)
                stackup_layers.append({
                    'name': str(getattr(lay, 'user_name', '') or getattr(lay, 'name', '')),
                    'type': str(getattr(lay, 'type', '')),
                    'thickness_mm': round(_to_mm(thickness, kipy_units), 6) if thickness else 0.0,
                })
        except Exception:
            pass

    # Footprints & pads
    footprints = []
    for fp in (board.get_footprints() if hasattr(board, 'get_footprints') else ()):
        pos = _vec_nm(getattr(fp, 'position', None))
        orient = getattr(fp, 'orientation', None)
        deg = float(getattr(orient, 'degrees', orient or 0.0)) if orient is not None else 0.0
        footprints.append({
            'ref': _fp_reference(fp),
            'position_nm': pos,
            'layer': _layer_label(board, getattr(fp, 'layer', '')),
            'angle_deg': round(deg, 4),
            'locked': bool(getattr(fp, 'locked', False)),
            'uuid': str(getattr(getattr(fp, 'id', None), 'value', getattr(fp, 'id', '')) or ''),
        })

    pads = []
    raw_pads = board.get_pads() if hasattr(board, 'get_pads') else []
    for pad in raw_pads:
        pads.append({
            'number': str(getattr(pad, 'number', getattr(pad, 'name', ''))),
            'net': _net_name(pad),
            'position_nm': _vec_nm(getattr(pad, 'position', None)),
            'locked': bool(getattr(pad, 'locked', False)),
            'uuid': str(getattr(getattr(pad, 'id', None), 'value', getattr(pad, 'id', '')) or ''),
        })

    # Tracks & arcs
    total_nm = 0.0
    straight_count = 0
    arc_count = 0
    unknown_arcs = []
    tracks_summary = []
    for tr in (board.get_tracks() if hasattr(board, 'get_tracks') else ()):
        is_arc = hasattr(tr, 'mid') and getattr(tr, 'mid') is not None
        uid = str(getattr(getattr(tr, 'id', None), 'value', getattr(tr, 'id', '')) or '')
        start = _vec_nm(getattr(tr, 'start', None))
        end = _vec_nm(getattr(tr, 'end', None))
        mid = _vec_nm(getattr(tr, 'mid', None)) if is_arc else None
        width_nm = getattr(tr, 'width', 0)
        length_nm = None
        if hasattr(tr, 'length') and callable(tr.length):
            try:
                length_nm = float(tr.length())
            except Exception:
                length_nm = None
        if length_nm is None:
            if is_arc and start and mid and end:
                try:
                    length_nm = arc_length(start, mid, end)
                except ValueError:
                    unknown_arcs.append(uid or f'arc_{arc_count}')
            elif start and end:
                length_nm = math.dist(start, end)
        if length_nm is not None and math.isfinite(length_nm) and length_nm >= 0:
            total_nm += length_nm
        if is_arc:
            arc_count += 1
        else:
            straight_count += 1
        tracks_summary.append({
            'kind': 'arc' if is_arc else 'segment',
            'net': _net_name(tr),
            'layer': _layer_label(board, getattr(tr, 'layer', '')),
            'width_mm': round(_to_mm(width_nm, kipy_units), 6) if width_nm else 0.0,
            'locked': bool(getattr(tr, 'locked', False)),
            'uuid': uid,
        })

    # Vias
    vias = []
    for via in (board.get_vias() if hasattr(board, 'get_vias') else ()):
        diam = getattr(via, 'diameter', getattr(via, 'size', 0))
        drill = getattr(via, 'drill_diameter', getattr(via, 'drill', 0))
        vias.append({
            'net': _net_name(via),
            'position_nm': _vec_nm(getattr(via, 'position', None)),
            'diameter_mm': round(_to_mm(diam, kipy_units), 6) if diam else 0.0,
            'drill_mm': round(_to_mm(drill, kipy_units), 6) if drill else 0.0,
            'locked': bool(getattr(via, 'locked', False)),
            'uuid': str(getattr(getattr(via, 'id', None), 'value', getattr(via, 'id', '')) or ''),
        })

    # Zones
    zones = []
    for z in (board.get_zones() if hasattr(board, 'get_zones') else ()):
        zones.append({
            'net': _net_name(z),
            'locked': bool(getattr(z, 'locked', False)),
            'uuid': str(getattr(getattr(z, 'id', None), 'value', getattr(z, 'id', '')) or ''),
        })

    live_counts = {'footprints': len(footprints), 'pads': len(pads), 'tracks': straight_count + arc_count, 'straight_tracks': straight_count, 'arcs': arc_count, 'vias': len(vias), 'zones': len(zones)}
    if disk_counts is not None:
        unsaved_suspected = any(live_counts[k] != disk_counts[k] for k in ('footprints', 'tracks', 'vias', 'zones'))

    status = 'UNKNOWN' if unknown_arcs else 'IPC_READ_VALIDATED'
    track_length_mm = None if unknown_arcs else round(total_nm / 1_000_000.0, 3)
    return {
        'schema': IPC_SCHEMA,
        'backend': 'kicad-ipc',
        'status': status,
        'kicad_version': kicad_version,
        'socket_path': sock or 'auto',
        'source_board': str(expected_path) if expected_path else (identity['path'] or identity['raw_name']),
        'open_board': identity,
        'source_sha256': source_sha,
        'unsaved_changes_suspected': unsaved_suspected,
        'disk_counts': disk_counts,
        'counts': live_counts,
        'metrics': {
            'track_length_mm': track_length_mm,
            'track_segments': straight_count + arc_count,
            'straight_tracks': straight_count,
            'arcs': arc_count,
            'vias': len(vias),
            'unknown_arcs': unknown_arcs,
        },
        'stackup_layers': stackup_layers,
        'footprints': footprints,
        'pads': pads,
        'tracks': tracks_summary,
        'vias': vias,
        'zones': zones,
        'routing_input_allowed': False,
        'approval': False,
        'limitations': IPC_LIMITATIONS,
    }


def metrics_ipc(expected_board=None, socket_path=None, kicad_token=None, timeout_ms=5000):
    """Return quality.py-compatible track metrics from a live KiCad IPC session."""
    doc = read_board_ipc(expected_board=expected_board, socket_path=socket_path, kicad_token=kicad_token, timeout_ms=timeout_ms)
    m = doc['metrics']
    return {
        'board': doc['source_board'],
        'source_sha256': doc['source_sha256'],
        'backend': 'kicad-ipc',
        'kicad_version': doc['kicad_version'],
        'status': doc['status'],
        'track_length_mm': m['track_length_mm'],
        'track_segments': m['track_segments'],
        'straight_tracks': m['straight_tracks'],
        'arcs': m['arcs'],
        'vias': m['vias'],
        'unknown_arcs': m['unknown_arcs'],
        'unsaved_changes_suspected': doc['unsaved_changes_suspected'],
        'caveat': 'Live IPC inventory and centerline length only; save board and run native DRC before approval.',
    }
