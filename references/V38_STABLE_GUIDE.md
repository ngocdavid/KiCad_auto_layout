# V3.8.0 Stable — Signed-scope and optimization guide

Production authority remains the V3.7 signed schema with RC4 validator identity. V3.8 layout is an opt-in candidate subsystem; all PCB writes are confined to permanent quarantine copies. Never remove the marker or substitute these outputs for signed engineering evidence. RC2 runtime and fanout fixes are included.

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

Use a backed-up project, review signed Stage 1/2, scope, and constraints with the existing production tools. The unsigned commands below do not verify signed group dependencies or optimize protected copper. Use signed commands below for signed scope. Use only for explicitly approved experiments, not to mark a stage complete.

1. Set `PCB_AGENT_KICAD_PYTHON` to the actual KiCad interpreter. Run `doctor.py --require-native`; rerun `native_release_v37.py` on the installed KiCad CLI. RC4 native qualification was reported on KiCad 10.0.8; rerun for your toolchain.
2. Extract `python -P scripts/layout_v38.py geometry PROJECT/board.kicad_pcb -o work/native.json`. The worker reads native pad positions and conservative pad envelopes on the actual stack; exact centerline rectangles come from S-expression, ignoring Edge.Cuts stroke. A single `gr_rect` or four axis-aligned connected `gr_line` edges only. No irregular outline, cutout, slot, zones/keepouts, arc tracks, copper graphics, custom/offset padstack, or partial-span vias. Simple existing tracks and full-stack vias are obstacles. Only two-terminal unrouted SMD outer-layer endpoints are eligible. Native extraction must be qualified locally; no exact polygon or backside headless geometry claim.
3. `python -P scripts/layout_v38.py review-template work/native.json -o work/review.json`. The template has no inferred fabrication dimensions, no selected nets, and `geometry_reviewed: false`. A human reviews exact geometry, allowed nets, routing layers, via transition layers, and actual rules source. Fill `reviewer`, `rationale`, `rules_source`, `geometry_reviewed`, `selected_nets`, `routing_layers`, `via_allowed_layers`, `net_reviews`, and all `rules`. Each selected net needs `classification: LOW_SPEED`, reviewer and rationale. Use signed Stage 2 style/routing plan, actual manufacturer stackup and constraints; do not choose values from fixture. `extra_obstacles` only adds obstacles; include reserved corridors/return-path keepouts; never remove native obstacles. Do not authorize specialized RF, memory, high speed, HV, power, or shared nets. Review complete net/geometry scope independently. This template is not signed approval.
4. `python -P scripts/layout_v38.py prepare work/native.json work/review.json -o work/model.json`. This binds the geometry report digest and source PCB hash, checks two distinct eligible pads and no existing copper on selected nets.
5. `python -P scripts/layout_v38.py plan work/model.json -o work/candidate.json`; `python -P scripts/layout_v38.py verify work/model.json work/candidate.json -o work/check.json`. A* uses absolute integer nm lattice, checked octilinear stubs, direction-aware turns, and positive via/bend costs. Through-via collision checks use all physical layers, even if a layer is not a track routing layer; dimensions must meet declared palette, drill floor, annular width, and board thickness/aspect ratio. It does not prove electromagnetic performance or native DRC. No rip-up of existing tracks. Sequential net routing in declared order, bounded search; partial routes are not importable. No full negotiated congestion. Signed group candidate integration is described below.
6. Dry run: `python -P scripts/layout_v38.py stage PROJECT PROJECT_EXPERIMENT work/model.json work/candidate.json -o work/dry-run.json`. An independent non-nested destination and external report path are required. Execution only on explicit `--execute --kicad-cli /path/to/kicad-cli`. It reruns native geometry and verifies exact source/review identity; copies recognized project design members (not signatures, private keys, release data), runs baseline DRC on the copy, appends segments/through-vias, checks original UUID/fingerprint and fixed-content preservation, runs candidate DRC including schematic parity, then checks source and candidate member hashes. S-expression writer supports only file versions 20240108/20241229 with numeric net tables and 20260206 with named nets; validate actual syntax on installed KiCad. No source modification; no auto promotion. The copy contains **permanent** `REJECTED_CANDIDATE.txt` even if DRC is clean. Never remove it to bypass the workflow. Incomplete or regressing candidates stay quarantined. Use results as research evidence only; use the separately signed production process to accept a verified design change.

## Fanout preview

`python -P scripts/layout_v38.py fanout work/model.json work/fanout-request.json -o work/fanout.json` proposes an axial escape and through-via for explicitly reviewed QFP/QFN pins. Request schema: `package` QFP/QFN, `reviewed: true`, `reviewer`, `rationale`, `ref`, `body_rect_mm`, `pins` list of `pin`, `net`, `side` N/E/S/W, `layer`, `min_escape_mm`, `max_escape_mm`. Declared side checked against body and exact pad. Full-stack via clearance and pad avoidance. No BGA, via-in-pad, thermal pad fanout, complete net routing, import or automatic pin assignment. For synthetic demonstration see `examples/layout_v38_demo/fanout_request.json`.

## Freerouting experiment

`python -P scripts/layout_v38.py freerouting design.dsn freerouting.jar EXPECTED_JAR_SHA256 result.ses --timeout 600 -o work/external.json` uses Java in a temporary working directory, with a user-provided trusted JAR and pinned expected hash. Produces a new SES only, not a board, no automatic import. DSN/JAR copied and checked; no process sandbox is claimed. Use only trusted binaries. Manually import SES in an isolated project copy after reviewing backend settings. `python -P scripts/layout_v38.py audit-external baseline.kicad_pcb imported.kicad_pcb scope.json -o work/scope-screen.json` checks add-only scope, existing routing fingerprints, fixed objects and zone fills; `scope.json` supplies `allowed_nets` and `allowed_layers` (full physical span for a through-via). No native or engineering approval from this screen. Actual Freerouting JAR/SES execution was not tested in RC1.


## Signed commands
Run from the skill root, using Python 3.10+ and cryptography. Use new output paths outside evidence/release trees. Set `PCB_AGENT_KICAD_PYTHON` to the actual KiCad Python interpreter and `PCB_AGENT_PUBLIC_KEY_FILE` to the external trusted public key for signed scope. Start from an independently reviewed native model produced by `layout_v38.py geometry`, `review-template`, `prepare` (see the workflow above).

```bash
python -P scripts/layout_rc3.py optimize examples/layout_v38_demo/reviewed_model.json --attempts 4 -o work/optimize.json
python -P scripts/layout_rc3.py signed-plan PROJECT GROUP work/model.json -o work/signed-candidate.json
python -P scripts/layout_rc3.py signed-verify PROJECT GROUP work/model.json work/signed-candidate.json -o work/screen.json
python -P scripts/layout_rc3.py signed-stage PROJECT GROUP work/model.json work/signed-candidate.json QUARANTINE -o work/dry-run.json
```
The last command defaults to dry-run. Add `--execute --kicad-cli /usr/bin/kicad-cli` to actually stage a quarantined copy; place the output report outside both project trees. Never use the legacy stage command on a signed-scope model. Native geometry is re-extracted and compared before planning and execution. Only signed GENERAL_GPIO groups marked generic-router-approved are admitted. Exact group net coverage, approved layers, nominal style widths and via palette, numerical constraint intersection, full-stack clearance, original fixed geometry and original copper fingerprints are checked. Unsupported electrical/spatial constraints, own corridor containment, special exceptions and incomplete full-stack coverage block the operation. Other groups' reserved corridors are obstacles. Only two-terminal LOW_SPEED nets without existing copper are importable candidates.

## Prefix receipt (experimental human attestation, not an approval)
For the first scheduled group use the exact signed Stage 2 PCB. For later groups the current board must preserve all Stage 2 copper and fixed/zone contents; additions must belong only to predecessor groups. A trusted human must independently review connectivity, DRC, engineering constraints and locks of all preceding groups. Generate a draft with:

```bash
python -P scripts/layout_rc3.py prefix-template PROJECT GROUP work/model.json -o work/prefix-draft.json
```
Fill reviewer and rationale, then sign externally with the authorized Ed25519 key. Receipt JSON: `{"payload": <filled draft>, "signature": "<base64 Ed25519 signature>"}`. Sign ASCII bytes of the SHA-256 hex digest of canonical JSON (`json.dumps(payload,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')`). Pass `--receipt work/receipt.json` to signed commands. The script never accesses a private key. Receipt authenticates a human declaration and exact current snapshot, not an independent proof of predecessor connectivity. There is no automatic promotion from quarantine or automated signing. A separate reviewed production operation is necessary to advance the current board. Candidate promotion remains prohibited.

## P1 previews
- `optimize MODEL --attempts 4 -o OUT`: original, long-first, short-first and reverse order; bounded congestion penalty from already planned routes; only independently screened complete candidates ranked. Lexicographic score via count, bends, peak coarse-bin samples, length, short segments. Report is preview only. `signed-optimize PROJECT GROUP MODEL` provides the same preview under signed scope, not directly stageable with signed-stage because order/model may differ.
- `quality MODEL CANDIDATE -o OUT`: independent geometry screen plus length, via count, bends, segments shorter than 0.1 mm (heuristic), width uniformity, coarse congestion sample counts. Not SI/PI or manufacturing signoff.
- `tree MODEL REQUEST -o OUT`: synthetic preview only, request `{"net":"GPIO_A","pins":[{"ref":"U1","pin":"1"},...]}` with exact 3–16 terminals. MST of terminal centers, independently checked branch paths, branch via spacing screen. `native-tree NATIVE REVIEW REQUEST -o OUT` uses fresh native geometry and a review with exact selected net, request `{"net":"NET"}`. No branch-union topology proof or native DRC; not importable. 
- `auto-fanout MODEL REQUEST -o OUT`: reviewed axis-aligned QFP/QFN body rectangle, explicit reviewed net set, package/ref/reviewer/rationale, min/max escape lengths. Infers unambiguous edges only, skips ineligible pads, checks escapes sequentially. Not whole-package optimization or BGA support. Review missed pins. Example request can be derived from `examples/layout_v38_demo/fanout_request.json` by adding `min_escape_mm` and `max_escape_mm` at top level.

## RC4 quality and operational fixes


```
python -P scripts/layout_rc3.py quality work/model.json work/optimize.json -o work/quality.json
python -P scripts/layout_rc3.py signed-quality PROJECT GROUP work/model.json work/signed-candidate.json -o work/signed-quality.json
python -P scripts/layout_rc3.py signed-quality PROJECT GROUP work/model.json work/signed-optimize.json --receipt receipt.json -o work/signed-opt-quality.json
```

Dùng model review gốc; candidate riêng hoặc báo cáo optimize đều được hỗ trợ. Signed-quality tái trích xuất native và xác minh scope/receipt. Công cụ dựng lại tối đa bốn model hợp lệ, không tin screen/metrics nhúng. Quality chỉ screen, không cấp quyền import; signed-stage vẫn theo hợp đồng cũ. Fanout bỏ qua pin không LOW_SPEED hoặc không có ít nhất hai lớp via được phép; trả NO_ELIGIBLE_PINS và skipped_details nếu không còn pin, không có nghĩa đã routing xong.


## Acceptance on actual KiCad
Repeat RC2 geometry/execution and negative DRC controls on KiCad 8/10 format boards; exercise actual signed group first/later receipt with wrong signature, stale PCB, altered rules and protected predecessor tracks; verify original project byte hashes and permanent quarantine. Run the full native DRC suite V3.7. Compare baseline and optimization previews on identical fixture, then larger real boards with documented rules; measure completion, width, length, via count, bends, congestion, wall time and DRC. Do not claim production acceptance from synthetic tests. Freerouting integration, BGA, exact complex geometry and promotion remain deferred.

## Release and migration
RC4 native qualification is reported as PASS on KiCad 10.0.8. V3.8.0 preserves all executable Python/JSON and the RC4 validator identity. Existing valid RC4 approvals need no reset solely for this promotion. Earlier V3.7/RC1–RC3 approvals require verification with the original toolchain, backup and explicit reapproval on a copy. See the RC4 maintenance guide for archive collision handling.

Run `python3 -P examples/native_v38_rc4_qualification.py` on an interactive terminal with pcbnew and cryptography. For disposable test fixtures only, Linux CI may use `script -qec "python3 -P examples/native_v38_rc4_qualification.py" /dev/null`; never use pseudo-TTY to bypass real project human approval. Duplicate physical pads with the same pin remain unsupported.
