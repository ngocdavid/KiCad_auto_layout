> V3.6.2 maintenance: read [Native Runtime Reliability](NATIVE_RUNTIME_V362_GUIDE.md) before native placement/routing; keep V3.6 workflow flags and human approval. Use `doctor.py --probe-board` for target-board runtime checks; missing/failed native checks never become release evidence.

# Stage → agent → reference → script (use absolute script paths)

V3.6.1: read `STABILITY_V361_GUIDE.md` and run `scripts/doctor.py` before native work. Stage 2 uses cache-aware `placement_geometry_export.py`; missing courtyard requires a reviewed envelope or repair. All native board operations use bounded workers. V3.6 evidence policy remains unchanged.

| Stage | Agent | Read when needed | Entrypoints |
|---|---|---|---|
| 1 Schematic | `agents/embedded_schematic_agent.md` | `ARM_EMBEDDED_SCHEMATIC_GUIDE.md`, `REPORT_SCHEMAS.md` | `embedded_schematic_audit.py`, `native_check.py`, `review_evidence.py`, `workflow.py` |
| 2 Placement | `agents/functional_placement_agent.md` | `FUNCTIONAL_PLACEMENT.md`, `REPORT_SCHEMAS.md` | `placement_courtyard.py`, `review_evidence.py`, `workflow.py` |
| 3 Routing | `agents/routing_agent.md` | `ARM_ROUTING_RULES.md`, `APPROVAL_AND_EVIDENCE.md` | `extract_board.py`, `geometry_review.py`, `electrical_review.py`, `project_rules.py`, `route.py`, `apply_routes.py`, `native_check.py`, `workflow.py` |
| 4 Optimization | `agents/review_agent.md` | `NATIVE_GEOMETRY_AND_RIPUP.md`, `REPORT_SCHEMAS.md` | `routing_compare.py`, `native_check.py`, `review_evidence.py`, `workflow.py` |
| 5 PCBA | `agents/manufacturing_agent.md` | `REPORT_SCHEMAS.md`, `COMMAND_REFERENCE.md` | `pcba_release.py`, `workflow.py` |

All `workflow.py record` arguments refer to files inside the copied project. Approval uses only the human-held private key. Agent verifies approval using the externally pinned **public** key, so stage-2 onward does not require a secret.

## V3.0 optional expert quality loop (does not replace gates)

| Stage | Agent | Reference | Entry points |
|---|---|---|---|
| 2 Placement expert review | `agents/layout_expert_agent.md` | `EXPERT_LAYOUT_GUIDE.md`; `expert_rules/catalog.json` | `placement_geometry_export.py`, `expert_review.py`, `expert_rank.py` |
| 3/4 Routing review | `agents/layout_expert_agent.md` | `EXPERT_LAYOUT_GUIDE.md`; `expert_rules/catalog.json` | `expert_review.py`, `expert_compare.py`, `native_check.py` |

Rule catalog is advisory and loads by task. Human electrical evidence and native KiCad DRC are still mandatory.

## V3.1 Stage 5 evidence

`record 5 release_manifest` snapshots the manifest and every file listed under `files_sha256` into its content-addressed directory, maintaining subfolders. Review and sign `approve 5` only after full evidence validation. If the manifest was recorded by V3.0, re-record it using the intact original `release/` directory.

## V3.2 all stages
Read `MULTILAYER_V32.md`; generate `multilayer_review.py --stage N -o REPORT` for each stage. Stage 1 uses highspeed_classifier; stage 2/3 use constraint_compile only on isolated candidates. Stage 4/5 review routing and sign-off items. Existing mandatory evidence is unchanged.

## V3.3 Professional Routing Quality (mandatory Agent procedure)

| Stage | Requirements | Tool |
|---|---|---|
| 1 | Classify actual nets and interface/bus/pair groups | Existing schematic audit |
| 2 | Freeze project-specific style profile, via palette, corridors and exceptions | `routing_style_extract.py`, optional `routing_width_compile.py` |
| 3 | Audit each candidate; reject measured violations and unknown profile inputs; review all applicable 44 rules | `routing_quality_check.py audit ... --gate` |
| 4 | Compare same-profile baseline and routing-only ECO candidate; protect unchanged objects; retain actual reports | `routing_quality_check.py compare ... --gate` |
| 5 | Re-run complete audit on exact Stage 4 approved board; native checks and manual sign-off | `routing_quality_check.py audit ... --gate` |

Read `PROFESSIONAL_ROUTING_GUIDE.md`, `ROUTING_QUALITY_STANDARD.md` and `LEGACY_ROUTING_REPAIR.md`. Do not treat the measured gate as engineering approval. Existing mandatory signed evidence remains unchanged.

## V3.4 mandatory signed engineering evidence

Read `ENGINEERING_V34_GUIDE.md`. For V3.4 schema record `engineering_gate` at every Stage after normal design/evidence; template → human engineering decisions → seal → verify → record → human sign. Stage 1: topology/PDN, native ERC with source-tree hash. Stage 2: reviewed exact routing style and stackup/placement. Stage 3: RQ and engineering screens, native DRC with signed project rules. Stage 4: strict native DRC, regression and engineering checks. Stage 5: exact Stage 4 board, package and manifest binding. Existing legacy schemas keep historical behavior until explicitly upgraded. Never treat a screen as simulation or native PASS.

## V3.5 mandatory signed planning and unified coverage
Read `ROUTING_STRATEGY_V35_GUIDE.md`. Stage 1 native XML classification; Stage 2 reviewed `routing_plan.json`, constraints, style, dependency order and corridors; Stage 3/4 group snapshots, locks, native/geometry/engineering review; Stage 5 all 321 IDs and 25 conflict dispositions. `routing_strategy.py registry/resolve/plan/corridors/locks/rank`. All new projects use V3.5 schema; `engineering_gate.py template --v35`; `upgrade-v35` only with explicit authorization on a copy.

## V3.6 interface review (all stages)
Read `PERIPHERAL_V36_GUIDE.md`; invoke `scripts/peripheral.py`, `scripts/peripheral_pinmux.py`, `scripts/peripheral_calculators.py`; use `engineering_gate.py template --v36` and `workflow.py upgrade-v36` for approved migration. All original stage evidence still required.
