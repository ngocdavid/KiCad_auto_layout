# V3.4 — Physics-aware engineering and signed quality gates

## Scope and source

This release extends the exact V3.3 archive. The 52 expert rules, 140 multilayer criteria, 44 routing quality rules, routing algorithms and V3.1 release snapshot fix remain. The supplied `kicad-pcb-expert-v4.2.0.zip` inspired 49 traceable EA criteria (15 SCH, 13 PLC, 15 RTG, 6 K10) and 8 corrected physics principles. Original reference text and hashes are stored under `knowledge_base/source_documents/`; it is **REFERENCE_ONLY**. Do not run its original scripts or activate raw source numeric limits/templates. Total catalog entries: 285, with overlaps; not 285 automatic checks. The earlier 90-rule goal is deferred rather than artificially duplicating criteria.

The core new reader uses the existing V3.3 S-expression inventory and adds front-pad centers, net IDs, serialized filled polygons, outline and stackup. It is a conservative read-only model, not KiCad's copper connectivity solver. The native CLI capability probe detects availability only; the SWIG and IPC backends are not implemented in this release. KiCad 10 custom-rule generation is not supported by the existing compiler. Do not promise native KiCad compatibility without actual testing.

## Agent sequence (mandatory for V3.4 projects)

1. Work on a project copy, load Stage-specific existing V3.3 references and the applicable EA catalog. Use `knowledge_base/physics_fundamentals/README.md` and interface checklists only when relevant.
2. Stage 1: derive exact pin topology assertions, rail load steps and allowable droop from device/system documents. Generate XML from native KiCad; do not infer device topology from component names or counts. Run native ERC and existing schematic reviews.
3. Stage 2: verify real physical stackup, pin/footprint mapping, decoupling loop geometry, BGA package metadata and escape feasibility. Lock the reviewed V3.3 style profile (including exceptions). No unreviewed manufacturing or impedance constants.
4. Stage 3: perform existing routing workflow. Audit every candidate with V3.3 routing gate and native DRC; model explicitly declared path timing, via spans, reference transitions, fill coverage and PDN where inputs exist. Reject hard violations, do not optimize away an engineering requirement.
5. Stage 4: compare baseline/candidate and run strict final native DRC (no baseline-accepted state). For routing-only ECO supply the original baseline and reviewed scope; never hide nonrouting changes inside a routing-only ECO. Review all engineering model assumptions and results.
6. Stage 5: verify exact signed Stage 4 board, updated manufacturing packages, and release manifest. Existing PCBA release performs native checks again. No force override of the signed workflow.
7. Every V3.4 stage requires `engineering_gate` evidence in addition to the existing evidence. Only the human reviewer may sign. Never fabricate evidence, convert UNKNOWN to PASS, or bypass a failed model with an empty profile. `NOT_APPLICABLE` requires a case-specific rationale and source; unknown applicable criteria must be resolved.

## Read-only commands

```bash
python3 "$SKILL/scripts/kicad_capabilities.py"
python3 "$SKILL/scripts/native_netlist_export.py" --schematic "$PROJECT/board.kicad_sch" --out-dir "$PROJECT/review_v34/netlist"
python3 "$SKILL/scripts/schematic_topology_audit.py" --schematic "$PROJECT/board.kicad_sch" --netlist "$PROJECT/review_v34/netlist/netlist.xml" --profile "$PROJECT/review_v34/stage1/profile.json" -o "$PROJECT/review_v34/stage1/topology_report.json"
python3 "$SKILL/scripts/engineering_audit.py" "$PROJECT/board.kicad_pcb" --profile "$PROJECT/review_v34/stage3/profile.json" -o "$PROJECT/review_v34/stage3/engineering_report.json"
python3 "$SKILL/scripts/engineering_pipeline.py" "$PROJECT/board.kicad_pcb" --style "$PROJECT/review_v34/style.json" --engineering "$PROJECT/review_v34/stage3/profile.json" --out-dir "$PROJECT/review_v34/run-001" --project-id PROJECT_A --candidate-id C001 --agent-id ROUTER --stage 3
```

For topology checks in board-stage profiles add `--netlist PATH`. Choose fresh output paths. `engineering_pipeline.py` invokes the read-only routing quality and engineering tools, logs hashes and durations, and returns BLOCKED on failed/unknown configured checks or measured geometry failure. `REVIEW_REQUIRED` means screening completed, not native validation or sign-off. No auto-routing, no automatic edits, no background work.

The existing native check command now captures input PCB/schematic SHA, source-tree SHA and root `.kicad_pro/.kicad_dru` hashes before/after native execution; existing output paths are rejected. Run from a complete project copy using root design files. Example:

```bash
python3 "$SKILL/scripts/native_check.py" --kind DRC --input "$PROJECT/board.kicad_pcb" --output "$PROJECT/review_v34/stage4/drc.json"
python3 "$SKILL/scripts/project_rules.py" --project "$PROJECT" -o "$PROJECT/project_rules.json"
```

Stage 3/4 DRC summary must match the recorded Stage 3 project rules and source tree. Stage 1 ERC must match the schematic source tree. If rule settings change, formally reapprove the affected stage and rerun native checks. Keep the existing native companion JSON files. Old native reports without new provenance must be regenerated for V3.4.

## Engineering profile fields (JSON, project-specific)

Use `schema: engineering-profile-3.4`, `source`, `reviewed`, `reviewer`. Each declared check has a unique `id` and `source`, except the two named singleton screens `return_transition` and `plane_screen`. The signed gate requires reviewed profiles and source references; example profiles are deliberately unreviewed. Add only relevant check groups; record the reason and separate evidence for unmodeled rules. Unknown/misspelled top-level keys are rejected. Distances are millimetres, delays picoseconds, frequency Hz, PDN values SI units.

| Profile key | Required input per entry | Measured output / limits |
|---|---|---|
| `rails` | `id`, `source`, `allowable_droop_v`, `step_a`; optional `hold_s`, `branches` (`r_ohm`,`l_h`, optional `c_f`), `frequencies_hz`, `limit_kind` | target Z, ideal C, parallel series-RLC sampled impedance; no real VRM/plane unless modeled; screening or explicit hard limit |
| `topology` | `id`, `source`, `pin_a:[ref,pin]`, `relation:same_net/different_net/net_equals`, `pin_b` or `net` | exact pin/net assertion; missing pin UNKNOWN, mismatch FAIL; component values and functionality still manual |
| `paths` | `id`, `source`, `net`, `start/end:{x_mm,y_mm,layer}`, `ps_per_mm:{layer:value}`, `package_delay_ps`; `via_ps` indexed by alphabetically sorted layer names joined by `|` | unique straight-track endpoint path delay and UUIDs; no total-net summing; arcs, interior junctions, missing delay model, disconnected or cyclic graph UNKNOWN |
| `timing_groups` | `id`, `source`, `paths:[path IDs]`, `max_skew_ps`, optional `limit_kind:screening/hard` | delay range; use separate DDR byte lanes / RGMII TX/RX; no default timing limits |
| `bga` | `id`, `source`, `ref`, `package_type:BGA`, `required_pins:{pin:net}`, optional `excluded_pins` | exact declared pad/net check and center contact observation; undeclared/missing pins flagged, no QFP inference, no fanout connectivity proof |
| `decoupling` | `id`, `source`, `ic_power`, `ic_return`, `cap_power`, `cap_return` as `[ref,pin]`, `max_pad_distance_mm`; optional `max_via_distance_mm` | topology and pad distances for both rail and return; proximity not loop inductance |
| `stackup` | `id`, `source`, `copper_layers`, optional `copper_dielectric_total_mm` and `thickness_tolerance_mm` | serialized copper order and layer thickness; actual material/fab Dk/Df and impedance still need independent evidence |
| `via_span` | `id`, `source`, `layer_z_mm` for all copper layers, `signal_nets`, optional `er_eff`, `max_microvia_aspect_ratio` | nominal barrel/unused segment and quarter-wave estimate, microvia geometry; no backdrill/padstack EM model |
| `via_cluster` | `id`, `source`, `distance_mm`, `reference_layers`, `ground_net` | spatially close via pairs that share a reference layer; REVIEW only, no false claim of cut plane |
| `edge` | `id`, `source`, `target_mm`, `signal_nets` | nominal straight track edge distance to single simple polygon; unsupported outlines/arcs UNKNOWN |
| `stitching` | `id`, `source`, `region_mm:[x1,y1,x2,y2]`, `sample_step_mm`, `nearest_via_target_mm`, `reference_layers`, `ground_net` | samples inside actual serialized overlapping ground fills and simple outline; via span considered; not electrical proof |
| `return_transition` | `source`, `signal_nets`, `reference_layers:{signal:reference}`, `ground_net`, `max_distance_mm` | proximity of GND via spanning both declared reference layers; same-reference transitions distinguished; not continuity proof |
| `plane_screen` | `source`, `signal_nets`, `reference_layers`, `reference_net`, `sample_step_mm` | centerline samples in serialized filled polygons, identifies uncovered samples; finite resolution and stale fills possible |

`limit_kind:hard` is only for a genuinely verified project-specific mandatory budget, not a heuristic. A model below target is an estimate, never a native hardware PASS. Stage 1 profile may contain topology and rail models only. At placement, do not configure path/fanout checks requiring tracks that do not yet exist; disposition those rules at the appropriate stage. Geometry unsupported by the reader (including some backside pad transforms, custom pads, arc paths, complex outlines) must be assessed with native tools or an alternative verified model. Do not invent zero delay or omit a required check just to get through a gate.

## Candidate project setup

`project_bootstrap.py --constraint-profile PROFILE --style STYLE --board BOARD --out-dir NEW_DIR` calls the existing 8/9 compiler and produces only `candidate.kicad_dru`, `constraint_report.json`, and `board_setup_proposal.json`. `--style` and `--board` are optional. It does not create a live `.kicad_pro/.kicad_sch/.kicad_pcb` or change existing rules; verify native syntax, precedence, local exceptions and fab constraints on a separate copy. The old example constraint profiles are unapproved.

## Signed engineering gate bundle

- `workflow.py init` now creates schema `kicad-auto-layout-v3.4-gates-1`. Previous projects retain their legacy schema and approvals unless explicitly upgraded. Use `workflow.py upgrade-v34` only on a copy after human decision. It archives the exact old manifest in `.pcb-agent-evidence/pre-v34-manifest.json`, retains snapshots/evidence and clears current approvals for re-review. Existing native evidence without source-tree/project-rule hashes must be regenerated. Never re-run init on an existing manifest.
- For enforced V3.4 operation set `PCB_AGENT_REQUIRE_V34=1` from the trusted launcher, especially to prevent replacement by an old legacy manifest. Keep the public trust anchor and human private key outside Agent control. A signed policy identifier is included in new signatures; old signature format remains compatible. This does not defend against a compromised signing key or a maliciously modified skill/toolchain.
- The `engineering_gate.py template` creates a draft ledger for the relevant EA IDs and (Stages 3–5) all RQ IDs. The 52+140 prior criteria still follow existing workflow reviews; the new ledger is not an automatic implementation of all criteria.
- Place the evidence bundle in its own project subdirectory. All evidence member paths are relative to the bundle folder, with exact SHA-256s and nested paths. Copy source data/reports, the reviewed engineering profile, routing style profile (Stages 2–5), optional netlist/export manifest, and routing-only ECO baseline/scope if required. Do not copy extra `.kicad_sch`/library files into arbitrary review folders; they may change the source tree. A draft begins UNKNOWN. After human engineering review, fill the reviewer, exact rule decisions (`ACCEPTED` or `NOT_APPLICABLE`), rationale and nonempty relative evidence member list for each row. Add `check_decisions` for each actually configured check ID (ACCEPTED + rationale + evidence) after reviewing the measured result and limitations. A failed/unknown configured check blocks even with an ACCEPTED decision. An empty profile can only be used with an explicit `no_model_reason` plus actual per-rule manual evidence; no model implies no automated PASS. Do not use this to avoid applicable machine checks.
- Populate `engineering_profile`, `routing_profile`, `netlist`, `netlist_export` and `routing_only_eco` fields as applicable. For topology the native export manifest must bind XML to schematic and source-tree hashes. For routing-only ECO set `routing_only_eco:true` and reference `eco_baseline` and `eco_scope`; scope is recomputed. Stage 2 locks the exact style profile (including exceptions). Any change to the profile needs Stage 2 reapproval. Subsequent stage engineering profiles may add stage-appropriate checks.

```bash
# N=1: root schematic; N=2..4: exact board to be recorded; N=5: exact Stage 4 board.
N=3
B="$PROJECT/review_v34/stage${N}/bundle"
mkdir -p "$B"
python3 "$SKILL/scripts/engineering_gate.py" template --stage "$N" --design "$PROJECT/board.kicad_pcb" -o "$B/draft.json"
# Human-reviewed evidence and referenced files must be prepared in B; edit draft with real decisions.
python3 "$SKILL/scripts/engineering_gate.py" seal "$B/draft.json" -o "$B/gate.json"
python3 "$SKILL/scripts/engineering_gate.py" verify "$B/gate.json" --stage "$N" --design "$PROJECT/board.kicad_pcb"
# First record normal Stage N evidence (board/schematic, native reports, rules, etc.).
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" record "$N" engineering_gate "$B/gate.json"
# Human in separate trusted interactive terminal only:
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" approve "$N" --reviewer "Reviewer" --note "Reviewed exact evidence" --private-key /secure/private.pem
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" check "$N"
```

`seal` hashes explicit evidence; it does not approve, decide applicability or validate completeness by itself. `verify` recomputes the supported engineering screens and routing gate from the exact design and stored profile; `workflow.py record/approve/check` enforce evidence binding, native provenance, profile continuity and snapshot companion integrity. Stage 5 binds both ZIP packages to the exact release manifest and Stage 1/4 design hashes. A gate is not a mathematical proof that a human's engineering judgement is correct. Native reports, datasheet limits and manual evidence must be real. Never provide the signing key to the Agent.

## Known limits

Native KiCad CLI, SWIG, IPC, full Freerouting, physical board validation, real SI/PI/EMC field simulation, complex polygon connectivity, accurate BGA padstack transforms and full BGA fanout generation were not validated/implemented here. All measurements and signatures were tested on synthetic data; native fixtures remain necessary before fabrication. No new placement/autorouting algorithm and no automatic ECO repair; use existing V3.3 algorithms and protected-scope workflow. Keep true hard constraints and production sign-off independent from visual quality or heuristic scores.
