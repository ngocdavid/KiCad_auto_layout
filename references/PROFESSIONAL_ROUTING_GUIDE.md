# V3.3 Professional Routing Quality — executable checks and review

## Mandatory policy for Agents

Read `ROUTING_QUALITY_STANDARD.md` and the applicable entries in `routing_quality/catalog.json` (RQ-01..44). Use the existing V3.2 engineering rules first: actual datasheets, impedance, current, thermal, clearance, stackup, return path and manufacturing limits outrank style. A straight 90-degree bend is prohibited by this project's default style, not a universal electrical failure. Do not rewrite RF, tuning, fine-pitch or power geometry just to make it pretty. Never relax rules to pass.

Stage 1: classify real nets by pin function and identify interfaces/bus/differential groups. Stage 2: freeze explicit effective routing class/net/layer widths, clearance, via palette and approved exceptions before routing. Stage 3: use H/V/45 straight routing and netclass/custom widths; run the new audit after each routing group and on the completed candidate. Stage 4: compare before/after using the same profile; inspect local ECO scope and all new findings. Stage 5: re-run audit on the exact PCB to be manufactured; verify source hash against approved Stage 4. At every stage applicable manual rules need evidence and human review. No Agent signs approvals.

## Installation / CLI

Pure Python 3.10+ standard library for the new modules; old tools retain their requirements (KiCad CLI/pcbnew and cryptography as applicable). No new dependency. Work on a full project copy and keep original schematic, board, .kicad_pro/.kicad_dru and evidence immutable. Set `SKILL` to installed skill absolute path.

```bash
# Inventory is read-only: actual widths and via sizes by net/layer, not approved settings.
python3 "$SKILL/scripts/routing_quality_check.py" inventory board.kicad_pcb -o review/inventory.json
# Or use routing_style_extract.py BOARD -o FILE.
# Copy a template and have the human engineer supply exact net mapping, values and source.
cp "$SKILL/examples/routing_style_profile_v33.json" review/style.json
# Edit review/style.json; reviewed:true is a human attestation, not a signature.
python3 "$SKILL/scripts/routing_quality_check.py" audit board.kicad_pcb --profile review/style.json -o review/audit.json --gate
# Optional candidate DRC using the already reviewed V3.2 engineering profile:
python3 "$SKILL/scripts/routing_width_compile.py" --profile review/style.json --engineering-profile review/engineering.json --out-dir review/width_candidate
# Existing native validator remains mandatory; run on the actual board in full project copy.
python3 "$SKILL/scripts/native_check.py" --kind DRC --input board.kicad_pcb --output review/drc.json
```

Each output must be a new JSON file (no overwrite). For a later attempt use a new output name. `--gate` returns 2 on measured FAIL or unresolved measurable UNKNOWN/empty routing, 0 on the measured subset when no such issues remain; it is NOT engineering signoff or a native DRC gate. Without `--gate` the audit generates a diagnostic report even with findings. A `REVIEW` or `MANUALLY_REVIEWED` result still requires genuine engineering evidence; any mandatory manual criterion unresolved blocks the Agent's recommendation. A failed parser/profile returns 2. Do not replace an error with a dummy report.

### Profile rules

`routing-style-profile-3.3` requires copper layers in physical order, `reviewed`, `reviewer`, `source` (specific project and technical sources), `classes` and `net_classes` mapping exact board net names to one reviewed effective routing class. Each class requires exact `width_mm_by_layer` for the layers used, reviewed `clearance_mm`, and an approved `via_palette` with one nominal diameter/drill per via type and layer span. For through vias the span is full stack; for blind/micro vias use actual reviewed endpoints. Use actual KiCad effective class assignments (including priority/multiple memberships). Do not guess from net names or the most common width. If a single class contains different electrical needs, formally split/clarify the classes. Widths checked exactly at integer-nanometre resolution. No hidden tolerance. Native rule candidate emits min=opt=max for each class/layer using the existing compiler; conflicting preexisting track_width scopes and manufacturing-floor conflicts are rejected. The candidate is not a merged project rule set. Never install over existing signed rules. Check actual NetClass membership/precedence and all other original rule constraints; native syntax and DRC positive/negative tests are required. Via size and angles use the independent audit. KiCad 9 supports track_angle in native custom rules, but this release does not generate it because native angle semantics/branch fixtures were not tested.

`bus_corridors` is optional: each entry names explicit ordered adjacent nets, copper layers, rectangular region, target edge gap, tolerance, minimum parallel overlap, source. It checks only parallel straight segments fully contained in the rectangle, not bends, transitions or all channel clearance. A missing measured pair or missing bus corridor is not proof of good spacing. Pair and bus rules require native/visual review. Never substitute a layout style target for an actual impedance gap or crosstalk/clearance limit.

### Exceptions, arcs, local neck-down

An exception must be exact and local: copy the report's `finding_key` (hash of rule, affected IDs/object fingerprints, point, measurement and detail) into `exceptions` with `kind:"exception"`, specific technical reason, source and human reviewer. For an arc/custom-pad corner or complex via that cannot be automatically measured, a human may provide `kind:"manual_evidence"` with genuine supporting evidence; the finding becomes `MANUALLY_REVIEWED`, not measured PASS. Missing class/width/via mapping cannot be waived by manual evidence. Zero-length tracks cannot be waived. Changed geometry invalidates old keys. No wildcard exceptions and no Agent-authored approvals. An allowed neck-down still needs documented area/length/transition/DFM/impedance review and matching native DRC exceptions. Compiler does not auto-generate local exceptions.

### What the audit measures and what it does not

- RQ-01: H/V/45 straight directions (±0.5°), zero-length track. RQ-02: turn <=45° at ordinary two-segment endpoint junctions. T-junctions, same-net interior branches, possible pad contact, via/arc junctions excluded and counted; near-pad escape geometry, arcs and unusual geometry require separate review. This is not full geometric connectivity. `skipped_corner_details` identifies potential pad/arc/via contact to inspect.
- RQ-06/07/13: exact widths, profile mapping, nominal via dimensions/span/type. Complex via padstacks require review. RQ-08: width-transition review. RQ-03/04/05/20: heuristic small chamfer (<1.5W), short opposite-turn jog (<3W), redundant collinear segments and exact duplicates. These are review candidates, never automatic deletions or electrical verdicts. RQ-10: partial explicit parallel-bus corridor gap measurement. RQ-15/17/18: via, straight-length and bend metrics (not optimum or proof of routing quality).
- RQ-35..44: inventory and conservative routing-only ECO comparison, object/scope and finding-identity checks, review changed fills and worsened metrics. Full board rip-up not allowed in local mode. Never rewrite board from the tool; discard failed candidate copy, not baseline.
- All 44 rules are catalogued; only the above subset has executable measurements. Remaining statuses are `REQUIRES_EXPERT_REVIEW` or `UNKNOWN`, not automatic passes. Even measured `MEASURED_PASS` describes the specific test subset only. No score can override electrical/native DRC, protected objects or human decisions. Do not claim calibrated 85/100 score, actual SI/PI, thermal or EMC validation.

See `LEGACY_ROUTING_REPAIR.md` for baseline/candidate flow and exact scope. Existing `workflow.py`/`pcba_release.py` kept unchanged to preserve V3.2 and old Ed25519 evidence. New gate is mandatory Agent procedure and independent CLI, not a new cryptographic workflow evidence kind. For Stage 3 and 4 use `review_evidence.py` with human-reviewed CSV rows and include the audit/compare JSON files as actual evidence in routing_report/comparison_report; existing validator hashes the referenced evidence. The final reviewer must verify the report board SHA and profile against live/approved PCB and native DRC. Do not mark rule findings accepted without evidence.

### Technical references (for syntax and parsing)

- KiCad 9 PCB Editor, Custom Design Rules and Net Classes: https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html
- KiCad 8 PCB Editor: https://docs.kicad.org/8.0/en/pcbnew/pcbnew.html
- KiCad board format: https://dev-docs.kicad.org/en/file-formats/sexpr-pcb/index.html
- KiCad common S-expression format: https://dev-docs.kicad.org/en/file-formats/sexpr-intro/index.html

V3.3 reader is a conservative subset parser, not KiCad parser. Unsupported complex geometry must be reviewed; native KiCad remains authoritative. Tested with synthetic fixtures, not actual KiCad 8/9 DRC in this build environment.
