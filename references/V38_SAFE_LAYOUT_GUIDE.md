# V3.8 RC1 — isolated Safe Layout Automation

V3.8 RC1 is an additive experimental subsystem, not a new signed production workflow. V3.7.0 production approval, catalogs, native verification, routing limits, and lifecycle remain authoritative. The new modules are not part of the V3.7 validator stamp and cannot be substituted for its evidence. No automatic promotion, no reset of approvals merely to install, no signing by the agent.

## Quick synthetic demonstration

From the skill root, using its Core Python environment:

```bash
python -P scripts/layout_v38.py plan examples/layout_v38_demo/reviewed_model.json -o /tmp/v38-demo.json
python -P scripts/layout_v38.py verify examples/layout_v38_demo/reviewed_model.json /tmp/v38-demo.json -o /tmp/v38-verify.json
python -P scripts/layout_v38.py benchmark examples/layout_v38_demo/reviewed_model.json --repeats 5 -o /tmp/v38-benchmark.json
python -m unittest discover -s tests -p test_layout_v38.py -v
```
Use new output paths every time. Synthetic dimensions are not manufacturing requirements. `CANDIDATE_GEOMETRY_SCREEN_PASS` is not native DRC or connectivity proof.

## Real-board experiment

Use a backed-up project, review signed Stage 1/2, scope, and constraints with the existing production tools. This subsystem does not verify all signed group dependencies or optimize protected copper. Use only for explicitly approved experiments, not to mark a stage complete.

1. Set `PCB_AGENT_KICAD_PYTHON` to the actual KiCad interpreter. Run `doctor.py --require-native`; rerun `native_release_v37.py` on the installed KiCad CLI. RC1 has not itself been native-qualified.
2. Extract `python -P scripts/layout_v38.py geometry PROJECT/board.kicad_pcb -o work/native.json`. The worker reads native pad positions and conservative pad envelopes on the actual stack; exact centerline rectangles come from S-expression, ignoring Edge.Cuts stroke. A single `gr_rect` or four axis-aligned connected `gr_line` edges only. No irregular outline, cutout, slot, zones/keepouts, arc tracks, copper graphics, custom/offset padstack, or partial-span vias. Simple existing tracks and full-stack vias are obstacles. Only two-terminal unrouted SMD outer-layer endpoints are eligible. Native extraction must be qualified locally; no exact polygon or backside headless geometry claim.
3. `python -P scripts/layout_v38.py review-template work/native.json -o work/review.json`. The template has no inferred fabrication dimensions, no selected nets, and `geometry_reviewed: false`. A human reviews exact geometry, allowed nets, routing layers, via transition layers, and actual rules source. Fill `reviewer`, `rationale`, `rules_source`, `geometry_reviewed`, `selected_nets`, `routing_layers`, `via_allowed_layers`, `net_reviews`, and all `rules`. Each selected net needs `classification: LOW_SPEED`, reviewer and rationale. Use signed Stage 2 style/routing plan, actual manufacturer stackup and constraints; do not choose values from fixture. `extra_obstacles` only adds obstacles; include reserved corridors/return-path keepouts; never remove native obstacles. Do not authorize specialized RF, memory, high speed, HV, power, or shared nets. Review complete net/geometry scope independently. This template is not signed approval.
4. `python -P scripts/layout_v38.py prepare work/native.json work/review.json -o work/model.json`. This binds the geometry report digest and source PCB hash, checks two distinct eligible pads and no existing copper on selected nets.
5. `python -P scripts/layout_v38.py plan work/model.json -o work/candidate.json`; `python -P scripts/layout_v38.py verify work/model.json work/candidate.json -o work/check.json`. A* uses absolute integer nm lattice, checked octilinear stubs, direction-aware turns, and positive via/bend costs. Through-via collision checks use all physical layers, even if a layer is not a track routing layer; dimensions must meet declared palette, drill floor, annular width, and board thickness/aspect ratio. It does not prove electromagnetic performance or native DRC. No rip-up of existing tracks. Sequential net routing in declared order, bounded search; partial routes are not importable. No full negotiated congestion or multilayer signed-plan integration yet.
6. Dry run: `python -P scripts/layout_v38.py stage PROJECT PROJECT_EXPERIMENT work/model.json work/candidate.json -o work/dry-run.json`. An independent non-nested destination and external report path are required. Execution only on explicit `--execute --kicad-cli /path/to/kicad-cli`. It reruns native geometry and verifies exact source/review identity; copies recognized project design members (not signatures, private keys, release data), runs baseline DRC on the copy, appends segments/through-vias, checks original UUID/fingerprint and fixed-content preservation, runs candidate DRC including schematic parity, then checks source and candidate member hashes. S-expression writer supports only file versions 20240108/20241229 with numeric net tables and 20260206 with named nets; validate actual syntax on installed KiCad. No source modification; no auto promotion. The copy contains **permanent** `REJECTED_CANDIDATE.txt` even if DRC is clean. Never remove it to bypass the workflow. Incomplete or regressing candidates stay quarantined. Use results as research evidence only; use the separately signed production process to accept a verified design change.

## Fanout preview

`python -P scripts/layout_v38.py fanout work/model.json work/fanout-request.json -o work/fanout.json` proposes an axial escape and through-via for explicitly reviewed QFP/QFN pins. Request schema: `package` QFP/QFN, `reviewed: true`, `reviewer`, `rationale`, `ref`, `body_rect_mm`, `pins` list of `pin`, `net`, `side` N/E/S/W, `layer`, `min_escape_mm`, `max_escape_mm`. Declared side checked against body and exact pad. Full-stack via clearance and pad avoidance. No BGA, via-in-pad, thermal pad fanout, complete net routing, import or automatic pin assignment. For synthetic demonstration see `examples/layout_v38_demo/fanout_request.json`.

## Freerouting experiment

`python -P scripts/layout_v38.py freerouting design.dsn freerouting.jar EXPECTED_JAR_SHA256 result.ses --timeout 600 -o work/external.json` uses Java in a temporary working directory, with a user-provided trusted JAR and pinned expected hash. Produces a new SES only, not a board, no automatic import. DSN/JAR copied and checked; no process sandbox is claimed. Use only trusted binaries. Manually import SES in an isolated project copy after reviewing backend settings. `python -P scripts/layout_v38.py audit-external baseline.kicad_pcb imported.kicad_pcb scope.json -o work/scope-screen.json` checks add-only scope, existing routing fingerprints, fixed objects and zone fills; `scope.json` supplies `allowed_nets` and `allowed_layers` (full physical span for a through-via). No native or engineering approval from this screen. Actual Freerouting JAR/SES execution was not tested in RC1.

## Native acceptance before future production integration

- Native extraction parity for rotated F.Cu and B.Cu pads, NPTH/THT holes, four-layer stack and Edge.Cuts strokes. Test unsupported geometry fails closed.
- Real two/four-layer route fixtures, including off-grid endpoint, blocked inner-layer via, and crossing two nets. Compare actual imported route geometry/UUIDs; native DRC with schematic parity and full connectivity. Positive and negative clearance/drill/annular controls. Test rollback and quarantine after timeout, parse failure, or new violation.
- Validate real QFP/QFN fanout, BGA/complex padstack and zone geometry separately; BGA not implemented.
- Qualify Freerouting DSN export, scope-aware SES import, constraints and return path on real PCB; integration not implemented.
- Enforce signed Stage 2 group plans, predecessor locks and group scopes in production, ensure signed Stage 3/4 checks and evidence are not weakened. Expand constraint resolver and exact geometry only after native evidence. Keep current V3.7 gates until the new workflow is explicitly qualified and versioned.
