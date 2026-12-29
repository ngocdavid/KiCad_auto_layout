# V3.6.1 — Stability & Compatibility Edition

This maintenance release preserves V3.6's 5-stage approval schema, all catalog IDs and catalog bytes, routing scope, evidence requirements, and signed human approvals. No new specialized router, through-via import, or KiCad 10 compiler qualification. Full instructional refactoring and stage-specific peripheral ledger are deferred to V3.7.

## Environment

Use core Python 3.10+ in an isolated venv with `cryptography` (requirements.txt). Use the KiCad Python interpreter with working `pcbnew` bindings separately. Do not install third-party libraries into KiCad's bundled environment unless required and approved. Use absolute paths. In a trusted environment set `PCB_AGENT_REQUIRE_V36=1`; this is still the V3.6 evidence schema. Keep the private signing key outside the project and Agent access. Set the external public trust anchor as in the inherited approval guide.

Linux/macOS shell (substitute actual interpreter path):

```sh
sh scripts/bootstrap.sh
export PCB_AGENT_KICAD_PYTHON=/usr/bin/python3
export PCB_AGENT_NATIVE_TIMEOUT=900
export PCB_AGENT_REQUIRE_V36=1
.venv/bin/python scripts/doctor.py --require-native
.venv/bin/python -m unittest discover -s tests -q
```

Windows PowerShell (substitute actual KiCad Python path; location depends on installation):

```powershell
.\scripts\bootstrap.ps1
$env:PCB_AGENT_KICAD_PYTHON = 'C:\path\to\KiCad\python.exe'
$env:PCB_AGENT_NATIVE_TIMEOUT = '900'
$env:PCB_AGENT_REQUIRE_V36 = '1'
.\.venv\Scripts\python.exe scripts\doctor.py --require-native
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

`doctor.py` checks core availability, ephemeral Ed25519 self-test, bounded native import and CLI feature discovery. `--require-native` fails if either CLI or SWIG is unavailable. Discovery does not establish compatibility; `native_validation` remains `NOT_RUN`. Compiler remains limited to 8/9. Do not add version 10 by string substitution.

## Existing V3.6 projects

Make a backup and a project copy. Run `workflow.py --project PROJECT status` with the same trusted public key. Portable existing manifests that still verify need no reset. A legacy Windows manifest may contain `\\` in keys or paths and fail digest verification on new code or another OS. Do not edit signed JSON or replace backslashes in it. On an authorized copy only, run:

```sh
python scripts/workflow.py --project PROJECT reapprove-v361
```

This archives exact original manifest bytes in `.pcb-agent-evidence/pre-v361-manifest.json`, clears the active source tree, all stage evidence references and approvals, preserves source files and old snapshots, and requires fresh evidence and human signatures from Stage 1. It refuses to overwrite an existing archive. Older schemas require their existing explicit upgrade path first. Same relative path names AND identical file bytes are needed for equal digests; this patch does not rewrite CRLF/LF or Unicode filename normalization. Escaping paths and case-insensitive collisions are rejected for portable source manifests.

## Courtyard workflow

```sh
python scripts/placement_geometry_export.py PROJECT/board.kicad_pcb -o review/geometry.json
```

Worker checks OutlineCount, builds empty courtyard cache when the API permits, rechecks nonempty valid bounds. Missing actual polygon is not a pass. Default strict mode rejects unclassified missing courtyard. For initial review only:

```sh
python scripts/placement_geometry_export.py PROJECT/board.kicad_pcb --allow-fallback -o review/geometry-diagnostic.json
```

`UNVERIFIED_FALLBACK` and `REVIEW_ONLY` cannot be used in the placement optimizers. Name/attribute hints are not automatic exclusions. Logos, fiducials, test points, holes, solder jumpers need actual mechanical/assembly review. Repair footprint library where appropriate; for a genuine nonstandard object, a human reviews the physical envelope and creates an explicit board-bound exception file:

```json
{
  "schema": "kicad-courtyard-exceptions-v361",
  "board_sha256": "REPLACE_WITH_ACTUAL_BOARD_SHA256",
  "footprints": {
    "H1": {
      "category": "mounting_hole",
      "source": "Mechanical drawing revision A, reviewed by engineer",
      "rationale": "Include screw head and tool access",
      "local_envelope_mm": [-3.0, -3.0, 3.0, 3.0]
    }
  }
}
```

Example only; the values are not default clearances. Envelope is relative to the footprint anchor at the exported baseline orientation. It must encompass observed bounding box; every exception is locked and treated as an obstacle on both sides. Unused/stale entries reject export. A declared envelope is not a genuine native courtyard or DRC waiver. Keep exception source and mechanical sign-off in Stage 2 evidence. `--exceptions reviewed.json` uses that file. Native DRC and real mechanical review remain mandatory.

## Bounded native operations

`native_worker.py` runs all existing LoadBoard paths in a subprocess and validates its JSON result. Environment variable `PCB_AGENT_KICAD_PYTHON` selects the child interpreter (default current interpreter). `PCB_AGENT_NATIVE_TIMEOUT` is the overall worker limit in seconds (default 900, range >0 to 3600). Linux/macOS kill the worker process group; Windows attempts `taskkill /T /F` with direct worker termination fallback. Descendant termination on Windows is best effort, not a Job Object sandbox. No successful result is returned on error, timeout, or crash. File-producing geometry/board_io workers publish staged output only on success; if an older output already exists it is retained but is NOT evidence for the failed invocation. Always check exit code and hashes. Failed candidate import creates `REJECTED_CANDIDATE.txt`; workflow refuses such copies. Do not remove marker to bypass a gate; use a fresh copy and re-run. Native worker does not replace OS access controls; its private entry points are internal, not approved bypasses.

## Native smoke test on real board

Use a COPY of StickHub, RoyalBlue54L-Feather, video or your own board. This is an execution check, not release qualification:

```sh
python scripts/native_smoke_v361.py PROJECT/board.kicad_pcb -o review/native-smoke.json
```

It records courtyard diagnostics, routing geometry, track metrics and actual CLI DRC JSON if installed, verifies PCB bytes unchanged, and reports `EXECUTED`, `FAIL`, or `NOT_TESTED`. DRC execution can succeed with violations; strict stage gates are independent. No schematic parity in this smoke check. Test the actual 8/9/10 toolchain before using on a production PCB. Run native positive/negative rule fixtures before extending compiler support. Python CI matrix is included but not executed in the release build.
