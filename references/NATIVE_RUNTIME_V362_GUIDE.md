# V3.6.2 — Native Runtime Reliability

Maintenance release based on V3.6.1. No change to the V3.6 workflow schema, signed approval policy, 457 criteria, 25 conflict groups, or router permissions. No automatic migration. Verify existing evidence with the trusted workflow; re-record invalid evidence and obtain human reapproval when required. Never edit signed JSON to force verification.

## Runtime changes

- `placement_geometry_export.py`: corrected net references from the actual per-net set; source SHA-256 added; courtyard exceptions unchanged, unverified fallback remains review-only.
- `extract_board.py`: normalize path from JSON and use `common/kicad_compat.py::via_geometry` to read per-layer diameter within declared via span. The maximum diameter and both outer layers are a conservative obstacle screen; partial span flagged for review. This is not a native padstack/clearance validation. Unsupported or invalid API results stop extraction. Legacy zero-argument fallback only for identified KiCad 8/9 after TypeError. No insertion of vias.
- `native_worker.py`: failures retain traceback, bounded log tail and board SHA-256 when first input is a PCB; optionally write JSON diagnostics to `PCB_AGENT_NATIVE_LOG_DIR` outside the signed project. Keep `PCB_AGENT_NATIVE_TIMEOUT` in (0,3600], default 900 seconds. `PCB_AGENT_NATIVE_DISABLE_ASSERTS=1` is opt-in diagnostic only: permitted read-only operations may execute but no accepted result is returned or staged output published. Do not use this flag for approval. No default assertion suppression. Native popup behavior has not been tested here.
- `registry.py`: internal read-only lookups avoid deep-copy, public registry returns a defensive copy. Fresh bytes and integrity hashes retained.
- `bootstrap.ps1`: supports `-Python`, `-Venv`, `PCB_AGENT_CORE_PYTHON`, working `python`, then `py -3`. Separate KiCad interpreter remains required where appropriate.

## Local checks

```
python scripts/static_quality_v362.py
python -m compileall -q scripts common
python -m unittest discover -s tests -v
python scripts/doctor.py --require-native
```

Full static gate in CI also runs `python -m ruff check --select F821,F822,F823 .` (install `requirements-dev.txt` first). The dependency-free symtable check screens unresolved globals, not all possible local-variable/dataflow errors.

## Native checks (real KiCad installation)

Run on a project copy with an actual `.kicad_pcb`. Configure `PCB_AGENT_KICAD_PYTHON` or use the explicit flag. Provide correct CLI path when not in PATH.

```
python scripts/native_smoke_v362.py BOARD.kicad_pcb --kicad-cli kicad-cli --kicad-python /path/to/kicad-python -o smoke-v362.json
python scripts/doctor.py --require-native --probe-board BOARD.kicad_pcb -o doctor-v362.json
```

Run again on StickHub, video, RoyalBlue54L-Feather. `VALIDATED` means execution + report consistency, not zero DRC violations. DRC return code 5 with valid report remains a successful execution, with violations explicitly counted. `FAIL`, `TIMEOUT`, `NOT_TESTED` are not successful. Source hash must remain unchanged. Courtyard `REVIEW_ONLY` and `UNVERIFIED` routing geometry still need human review; the smoke harness cannot authorize placement or release. Native schematic parity and signed evidence remain mandatory. The KiCad 10 constraint compiler is still blocked.

## Validation limitations

Local Linux Python 3.13.5: 414 tests passed including 17 additions. Full-operation mock tests run in real subprocesses with synthetic pcbnew, not native KiCad. Ruff unavailable in build environment; dependency-free symbol screen ran on 115 Python files. Windows PowerShell bootstrap and native KiCad API, GUI assertion behavior and three reference boards remain unverified in this release environment. Prior reviewer tested a separate three-line patch on two boards, not this complete ZIP. CI configuration not executed here.
