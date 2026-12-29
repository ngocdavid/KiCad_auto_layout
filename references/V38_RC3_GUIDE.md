# V3.8 RC3 — Signed-scope and optimization previews

Production authority remains V3.7.0. RC3 is an opt-in experimental subsystem; all PCB writes are confined to permanent quarantine copies. Never remove the marker or substitute these outputs for signed engineering evidence. RC2 runtime and fanout fixes are included.

## Commands
Run from the skill root, using Python 3.10+ and cryptography. Use new output paths outside evidence/release trees. Set `PCB_AGENT_KICAD_PYTHON` to the actual KiCad Python interpreter and `PCB_AGENT_PUBLIC_KEY_FILE` to the external trusted public key for signed scope. Start from an independently reviewed native model produced by `layout_v38.py geometry`, `review-template`, `prepare` (see the RC1 guide for the initial workflow).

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
Fill reviewer and rationale, then sign externally with the authorized Ed25519 key. Receipt JSON: `{"payload": <filled draft>, "signature": "<base64 Ed25519 signature>"}`. Sign ASCII bytes of the SHA-256 hex digest of canonical JSON (`json.dumps(payload,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')`). Pass `--receipt work/receipt.json` to signed commands. The script never accesses a private key. Receipt authenticates a human declaration and exact current snapshot, not an independent proof of predecessor connectivity. There is no automatic promotion from quarantine or automated signing. A separate reviewed production operation is necessary to advance the current board. RC3 remains experimental.

## P1 previews
- `optimize MODEL --attempts 4 -o OUT`: original, long-first, short-first and reverse order; bounded congestion penalty from already planned routes; only independently screened complete candidates ranked. Lexicographic score via count, bends, peak coarse-bin samples, length, short segments. Report is preview only. `signed-optimize PROJECT GROUP MODEL` provides the same preview under signed scope, not directly stageable with signed-stage because order/model may differ.
- `quality MODEL CANDIDATE -o OUT`: independent geometry screen plus length, via count, bends, segments shorter than 0.1 mm (heuristic), width uniformity, coarse congestion sample counts. Not SI/PI or manufacturing signoff.
- `tree MODEL REQUEST -o OUT`: synthetic preview only, request `{"net":"GPIO_A","pins":[{"ref":"U1","pin":"1"},...]}` with exact 3–16 terminals. MST of terminal centers, independently checked branch paths, branch via spacing screen. `native-tree NATIVE REVIEW REQUEST -o OUT` uses fresh native geometry and a review with exact selected net, request `{"net":"NET"}`. No branch-union topology proof or native DRC; not importable. 
- `auto-fanout MODEL REQUEST -o OUT`: reviewed axis-aligned QFP/QFN body rectangle, explicit reviewed net set, package/ref/reviewer/rationale, min/max escape lengths. Infers unambiguous edges only, skips ineligible pads, checks escapes sequentially. Not whole-package optimization or BGA support. Review missed pins. Example request can be derived from `examples/layout_v38_demo/fanout_request.json` by adding `min_escape_mm` and `max_escape_mm` at top level.

## Acceptance on actual KiCad
Repeat RC2 geometry/execution and negative DRC controls on KiCad 8/10 format boards; exercise actual signed group first/later receipt with wrong signature, stale PCB, altered rules and protected predecessor tracks; verify original project byte hashes and permanent quarantine. Run the full native DRC suite V3.7. Compare baseline and optimization previews on identical fixture, then larger real boards with documented rules; measure completion, width, length, via count, bends, congestion, wall time and DRC. Do not claim production acceptance from synthetic tests. Freerouting integration, BGA, exact complex geometry and promotion remain deferred.
