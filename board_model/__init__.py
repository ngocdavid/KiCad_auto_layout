"""Headless and KiCad IPC read-only models; never a routing authorization or native DRC."""
from .reader import read, metrics, geometry
from .ipc_adapter import is_available as ipc_available, probe_ipc, read_board_ipc, metrics_ipc
