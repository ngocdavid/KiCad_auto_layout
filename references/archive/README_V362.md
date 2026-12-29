# KiCad Auto Layout Skill V3.6.2 — Native Runtime Reliability

## V3.6.2 native runtime reliability (current maintenance policy)

Read `references/NATIVE_RUNTIME_V362_GUIDE.md` and retain V3.6.1 stability policy. Corrected native placement net inventory, JSON Path conversion and via diameter by copper layer. Run `scripts/doctor.py --probe-board BOARD` or `scripts/native_smoke_v362.py BOARD -o REPORT` on a project copy. VALIDATED is report-structure and execution validation only, not electrical or release PASS. Assertion suppression is off by default; opt-in diagnostic execution cannot publish accepted worker output. Catalogs, V3.6 schema, external human approval, locked groups and single-layer generic routing scope are unchanged. No compiler support for KiCad 10 is claimed. Native integration remains to be verified in the target installation.

## V3.6.1 maintenance policy

Read `references/STABILITY_V361_GUIDE.md` first. Run `scripts/doctor.py` for environment readiness. Use bounded native workers and explicit board-bound courtyard exceptions; unverified fallback is review-only. Preserve all V3.6 approvals and rules; schema remains V3.6, use `--v36` and `PCB_AGENT_REQUIRE_V36=1`. For legacy incompatible Windows hashes, never edit signed JSON: on an authorized copy use `workflow.py --project PROJECT reapprove-v361` and regenerate evidence. Compiler targets 8/9 only; KiCad 10 native compatibility is unverified. No expanded autorouter scope.

Standalone replacement for V3.4; the folder name and frontmatter name remain `kicad-auto-layout`. The original 5-stage structure, prior catalogs, routing algorithms and PCBA release are retained. V3.4 extends the signed workflow and native report provenance; new projects use V3.6 gates, legacy projects require explicit migration.

## V3.6 quick start

Single integrated skill; install the `kicad-auto-layout` directory in `.agents/skills/`. New init uses V3.6. For an existing V3.5 workspace, make a copy, obtain human authorization, run `workflow.py --project PROJECT upgrade-v36`, then re-review and re-sign all stages. `PCB_AGENT_REQUIRE_V36=1` in the trusted environment prevents using an older policy. Read `references/PERIPHERAL_V36_GUIDE.md` for commands and scope. The 25 family files contain 450 variant entries and 136 manual checklist criteria; 321 inherited IDs are preserved. These are not 457 unique standards or proven hardware designs. No native KiCad or hardware qualification is claimed.

## V3.5 quick start (historical and inherited)

321 catalog entries (285 inherited + 36 RS), 25 conditional conflict groups. Read `references/ROUTING_STRATEGY_V35_GUIDE.md` for exact schemas, migration and CLI. Historical V3.5 `init` used V3.5, `upgrade-v35` requires human authorization on a copy. `PCB_AGENT_REQUIRE_V35=1` enforces the schema. All V3.4 evidence checks retained. Use `engineering_gate.py template --v35` and keep signatures external. Signed Stage 1 classification; Stage 2 plan/constraint/style lock; Stage 3–5 group snapshot, ledger and conflict dispositions. Stage 5 covers all 321 IDs. `routing_strategy.py` is read-only scheduling/validation; it does not auto-route specialized signals. Optional `route.py` adapter only for approved generic single-layer GPIO. Native area neck-down compilation still requires manual reconciliation, native verification. 338 Python tests on synthetic fixtures; no native KiCad in build environment.

## V3.4 inherited quick start (historical policy only)

Read `references/ENGINEERING_V34_GUIDE.md` (field definitions and signed evidence contract) and `references/HUONG_DAN_V3.4_VI.md`. 49 new curated EA catalog entries + 8 physics principles, 285 catalog entries total with overlaps. New model checks are read-only screens and estimates, not physical verification. Original supplied source reference retained with hashes. `native_check.py` now records exact input, source tree and project-rule hashes and requires fresh output paths. `workflow.py` requires `engineering_gate` for V3.4 and V3.5 projects. `pcba_release.py` is unchanged and inherits the stricter approval checks.

```bash
python3 "$SKILL/scripts/kicad_capabilities.py"
python3 "$SKILL/scripts/engineering_pipeline.py" "$SKILL/examples/routing_quality_demo/candidate.kicad_pcb" --style "$SKILL/examples/routing_quality_demo/style.json" --engineering "$SKILL/examples/engineering_profile_v34.json" --out-dir /tmp/pcb-v34-example
```

A successful pipeline is `REVIEW_REQUIRED`, not release approval. For a legacy project: read-only review needs no migration; to enforce V3.5 on a copy, run `workflow.py --project PROJECT upgrade-v35` with explicit human authorization, archive old manifest, re-review/sign stages. Set `PCB_AGENT_REQUIRE_V35=1` in trusted environment. Do not rerun init on an existing project. Use `engineering_gate.py template --v35`, prepare actual human-reviewed evidence, `seal`, `verify`, and `workflow.py record N engineering_gate ...` before normal human approval. All 297 Python tests passed on synthetic fixtures at release; native KiCad/IPC/field validation not tested. See the separate validation report.

## V3.3 inherited routing checks — 44 RQ rules

Retains all V3.2 functionality (52 expert rules and 140 multilayer review criteria). Adds 44 Professional Routing Quality rules, 236 catalog entries total with possible overlaps, not 236 automated checks. Read `references/PROFESSIONAL_ROUTING_GUIDE.md` and `LEGACY_ROUTING_REPAIR.md` for the required Stage 2–5 procedure. The standalone checker is read-only, standard-library Python, operates on actual KiCad S-expressions, reports exact rule/object/net/layer/coordinate, and rejects measured hard violations through `--gate`.

```bash
python3 "$SKILL/scripts/routing_quality_check.py" inventory board.kicad_pcb -o review/inventory.json
# Human engineer supplies reviewed project-specific profile (see examples/).
python3 "$SKILL/scripts/routing_quality_check.py" audit board.kicad_pcb --profile review/style.json -o review/audit.json --gate
python3 "$SKILL/scripts/routing_quality_check.py" compare baseline.kicad_pcb candidate.kicad_pcb --profile review/style.json --scope review/scope.json -o review/compare.json --gate
```

The V3.3 standalone checker does not automatically repair geometry or certify native DRC/SI/PI. V3.4 adds signed evidence on top of this checker. The tool's `MEASURED_CHECKS_PASS` refers only to the measured subset. Nonrouting ECO changes need the original five-stage workflow. The exact-width DRC candidate is optional, not automatically installed. Existing V3.2 profiles and V3.1 manifest fix are preserved. See `references/PROMPTS_V3.3_VI.md` (9 prompts plus legacy repair prompt) and `examples/routing_quality_demo/`.

## Expert layout use (read-only)

Install in `.agents/skills/kicad-auto-layout/`. Always operate on a **copy** of the KiCad project. Set `SKILL=/absolute/path/to/.agents/skills/kicad-auto-layout`.

```bash
# Requires Python that can import KiCad pcbnew (typically /usr/bin/python3)
/usr/bin/python3 "$SKILL/scripts/placement_geometry_export.py" project.kicad_pcb -o placement.json

# Edit example metadata to map real groups, pad pairs and reviewed limits.
python3 "$SKILL/scripts/expert_review.py" placement.json \
  -m "$SKILL/examples/expert_metadata.json" \
  -r "$SKILL/examples/expert_route_metrics.json" \
  -o expert-review.json

# Compare before/after candidate review reports; doesn't modify PCB
python3 "$SKILL/scripts/expert_compare.py" before.json after.json -o comparison.json

# Rank candidate placement JSONs; doesn't commit placement changes
python3 "$SKILL/scripts/expert_rank.py" baseline.json candidate1.json candidate2.json \
  -m approved-metadata.json -o ranking.json
```

**Caution:** `examples/expert_metadata.json` contains illustrative design limits only, not STM32/SoC datasheet values. The agent must replace values with documented, human-reviewed thresholds; never treat examples as real electrical rules. To use these expert results in production, first confirm actual footprint courtyard, Edge.Cuts, stackup, zone fill and KiCad DRC. AABBs and pad center distance do not prove return-path integrity or effective decoupling.

## Rule semantics

`auto` checks = conservative geometry metrics (9 of 52). `manual` checks (43) require documentation, visual copper review or specialist simulation. `PASS` is scoped to individual measured criterion; `UNKNOWN` and `REQUIRES_EXPERT_REVIEW` are not success. No new tool auto-approves workflow gates, changes KiCad files, signs release or claims completed EMI/SI/PI validation.

## Legacy stages and tests

See `references/STAGE_INDEX.md` for stage-specific instructions. Human approval through `scripts/workflow.py` is Ed25519 signed; keep private key inaccessible to agent and pin public key read-only. Release through `scripts/pcba_release.py` only after all native ERC/DRC and signed gates are satisfied.

```bash
cd "$SKILL"
python3 -m unittest discover -s tests -q
```

Test suite validates pure-Python logic. Native KiCad / Freerouting end-to-end integration remains untested in this environment. Run it on an actual, noncritical board before production use.

## V3.1 fix: Stage 5 signing with nested release files

Previous V3.0 could record a release manifest successfully but could not approve Stage 5: `snapshot()` copied the manifest JSON without its `files_sha256` members. The immutable snapshot then failed validation (`Release artifact missing/hash mismatch: assembly/BOM_JLCPCB.csv`). V3.1 copies all referenced files into the same snapshot directory, preserving their relative subfolders. Each member is checked against the manifest's SHA-256 before and after copying. Absolute paths, traversal, noncanonical and escaping symlink members are rejected.

**Recover an existing Stage 5 release** (Stage 1–4 approvals remain intact):

```bash
export SKILL=/absolute/path/to/.agents/skills/kicad-auto-layout
export PROJECT=/absolute/path/to/your/project
export PCB_AGENT_PUBLIC_KEY_FILE=/trusted/external/public.pem

# Original release directory and all manifest members must still exist.
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" \
  record 5 release_manifest "$PROJECT/release/release_manifest.json"

# Optional: re-record manufacturing ZIPs if necessary (do not regenerate silently).
# Human reviewer signs from a trusted interactive terminal with the private key.
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" \
  approve 5 --reviewer "Manufacturing Reviewer" --note "PCBA package verified" \
  --private-key /secure/external/private.pem

python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" check 5
```

For the legacy schema, recovery requires all three Stage 5 evidence kinds (`release_manifest`, `fab_package`, `assembly_package`) to be recorded. Re-recording `release_manifest` invalidates any earlier Stage 5 approval but **does not** invalidate approved Stages 1–4. Do not manually copy files into `.pcb-agent-evidence` or edit gate JSON.

Tests: `python3 -m unittest discover -s tests -q` includes Stage 5 approval and nested companion snapshot regressions. **No KiCad CLI end-to-end test** has been performed in this environment.

## V3.2 multi-layer engineering workflow

Read `references/MULTILAYER_V32.md` before each applicable stage. Generate the stage-specific checklist with `scripts/multilayer_review.py`; consult `expert_rules/multilayer_catalog.json` and the reference-only knowledge profiles. Use `scripts/highspeed_classifier.py` for preliminary screening, and `scripts/constraint_compile.py` for isolated project-specific rule candidates. Do not activate unverified example values or raw source templates. Resolve critical unknowns and obtain human review before recommending approval. Native validation and all V3.1 signed gates remain mandatory. See the guide for commands and limitations.
