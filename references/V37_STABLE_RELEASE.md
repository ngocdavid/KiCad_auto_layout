# V3.7.0 Stable — Native compatibility and migration

## Evidence boundary
The supplied 2026-12-07 RC4 native report is archived in `references/archive/VALIDATION_REPORT_V37_RC4_NATIVE.md`. Its RC4 ZIP SHA-256 was checked against the actual input archive: `9a62566293513f94782c9e8e9215e0d088f88bc5c5a420485f04c6cf2108989c`. The report states 476/476 Python tests, 26/26 native controls on Ubuntu 24.04 + KiCad 10.0.8, and a signed 5-stage native fixture with 24 manufacturing artifacts. Raw files mentioned by the report were not supplied. These are external RC4 results, not independent native tests of Stable.

## Compiler and project verification
`kicad_major: 10` is now supported for **CANDIDATE_UNVALIDATED** generation. Target 10 uses the same syntax branch as target 9, including `within_diff_pairs`. Existing overlap, floors, layer/whole-route and review guards remain. On all 26 controls target 9 and 10 must emit identical DRU bytes. Do not treat compatibility as manufacturing approval. For any installed KiCad version rerun native controls and project-specific DRC; other 10.x builds are not certified by the RC4 report.

```
python scripts/doctor.py --require-native
python -P scripts/native_release_v37.py --kicad-cli kicad-cli -o review/native-stable.json
python -m unittest discover -s tests -v
```
`READY_FOR_HUMAN_NATIVE_REVIEW` means controls matched, not that a project passed. `NOT_TESTED`/`BLOCKED` must not be reported as qualification.

## Migration of signed projects
The lifecycle policy JSON is unchanged but the validator fingerprint changes because the compiler and workflow are changed. First verify the original project using its trusted RC version, keys and snapshots; preserve a complete backup. On a project copy, with explicit human authorization, run:

```
python scripts/workflow.py --project PROJECT reapprove-v37
```
This archives exact manifest bytes to `.pcb-agent-evidence/pre-v37-stable-manifest.json`, refuses overwrite, and resets active V3.7 gates. Rebuild evidence and obtain approvals from Stage 1. No old signature is transferred. Keep old toolchain for historical verification. V3.6 projects need not migrate just to install Stable; check their approvals with the appropriate trusted toolchain.

## BOM and interpreter
`Refs` is accepted alongside Reference, References, Ref and Designator. The BOM still requires Value, Footprint and a data row; purchasing completeness (including MPN) is separate. On Linux a venv may not see distro pcbnew. Doctor tests `/usr/bin/python3` as a suggestion when no explicit interpreter is configured; it never silently switches. If the suggestion is valid, set:

```
export PCB_AGENT_KICAD_PYTHON=/usr/bin/python3
```
On Windows/macOS locate the installed KiCad Python and set the environment variable explicitly. Check versions with doctor. Native worker still uses timeouts and diagnostics.

## Deferred limitations
Grid origin offset caused by Edge.Cuts stroke, off-grid pad stubs, exact backside geometry, custom padstack routing, multilayer A*, via import and IPC remain deferred. Do not bypass off-grid checks or feed headless inventory into the router. No claim of exact Stable native requalification until run on a real toolchain.
