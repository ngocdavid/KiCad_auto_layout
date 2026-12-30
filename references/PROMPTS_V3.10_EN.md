# KiCad Auto Layout V3.10.0 — Ready-to-Use Prompt Library (English)

> **Applies to:** Antigravity, Claude Code (`/kicad-auto-layout`), and OpenAI Codex  
> **Companion guide:** [`USER_GUIDE_V3.10_EN.md`](./USER_GUIDE_V3.10_EN.md) · **Vietnamese prompts:** [`PROMPTS_V3.10_VI.md`](./PROMPTS_V3.10_VI.md)

## How to Use These Prompts

1. Replace placeholders such as `<PROJECT_DIR>`, `<BOARD_FILE>`, `<SCHEMATIC_FILE>`, `<GROUP_ID>`, `<VARIANT>`, `<SCOPE_JSON>` with your actual absolute paths (always use a **backed-up project copy**).
2. In **Claude Code**, you may prefix any prompt with `/kicad-auto-layout`. In **Antigravity** and **OpenAI Codex**, paste the prompt directly once the skill is installed.
3. Every prompt enforces fail-closed governance: read `policy/CURRENT_POLICY.md`, run `scripts/skillctl.py` with absolute paths, save outputs outside `.pcb-agent-evidence/` and `release/`, and **stop before external human Ed25519 signing**.

---

## Group A — Initialization & Environment

### P01 — Environment Check & Project Initialization (`--v37`)
```text
Use the `kicad-auto-layout` V3.10.0 skill. Read `policy/CURRENT_POLICY.md` first.
Run `skillctl doctor`, `skillctl ipc probe`, and `skillctl --project <PROJECT_DIR> status`.
If `<PROJECT_DIR>` is not initialized yet, confirm whether to initialize with `--v37` (or legacy `--v36`) before running `init`. Do NOT auto-migrate or self-sign.
Report KiCad CLI capabilities (drc_json, bom_variant, pcb_render, pcb_svg, jobset_run), kipy IPC availability, current workflow status, and any unverified gaps.
```

### P02 — Resume Existing Project & Stage Preflight
```text
Use `kicad-auto-layout` V3.10.0 on `<PROJECT_DIR>`.
Read `policy/CURRENT_POLICY.md`, run `skillctl --project <PROJECT_DIR> status` and `skillctl --project <PROJECT_DIR> preflight --stage <STAGE_N>`.
Load the active playbook via `skillctl --project <PROJECT_DIR> context --stage <STAGE_N>` and summarize what is already approved, which evidence artifacts are missing, and what blockers remain before human sign-off. Do not modify board or schematic files.
```

---

## Group B — Five-Stage Governed Design Lifecycle (`DESIGN`)

### D01 — Stage 1: Schematic, Peripheral Inventory, Pinmux, Power & Native ERC
```text
Use `kicad-auto-layout` V3.10.0 in DESIGN mode (Stage 1) on backup copy `<PROJECT_DIR>`.
Read `policy/CURRENT_POLICY.md` and `playbooks/STAGE_01_SCHEMATIC.md`, and load criteria with `skillctl --project <PROJECT_DIR> context --stage 1 --include-rules`.
Perform full peripheral inventory, exact MPN/package/revision verification against datasheets, native XML netlist export, pinmux/voltage-domain/power-budget checks, native `kicad-cli` ERC, and `scripts/bom_audit.py`.
Generate the Stage 1 ledger (`skillctl ledger --stage 1 --inventory <INVENTORY_JSON> --full`), record evidence drafts under `review/`, and STOP before human Ed25519 Stage 1 signing. Clearly report findings and unverified items.
```

### D02 — Stage 2: Placement, Stackup, Corridors, Routing Plan & Visual Review #1
```text
Use `kicad-auto-layout` V3.10.0 in DESIGN mode (Stage 2) on `<PROJECT_DIR>`.
Verify Stage 1 approval (`preflight --stage 2`), load `playbooks/STAGE_02_PLACEMENT.md` and `skillctl context --stage 2 --include-rules`.
Audit native footprints, courtyards, mechanical keepouts, stackup, functional groups, routing style/via palette, reserved corridors, and interface constraints.
Run `skillctl --project <PROJECT_DIR> visual-review <BOARD_FILE> --out-dir <PROJECT_DIR>/review/visual_s2 --iso`, inspect every generated 3D PNG and 2D SVG for mechanical/silkscreen/orientation issues, prepare Stage 2 ledger drafts, and STOP before human Ed25519 Stage 2 signing.
```

### D03 — Stage 3: Group-by-Group Routing, Locks & Native DRC
```text
Use `kicad-auto-layout` V3.10.0 in DESIGN mode (Stage 3) on `<PROJECT_DIR>` for approved routing group `<GROUP_ID>`.
Verify signed Stage 1–2 approvals and load `skillctl --project <PROJECT_DIR> context --stage 3 --group <GROUP_ID>`.
Never use headless inventory as router input. Preserve all locked copper and predecessor groups, respect approved width/via rules and corridors, audit completed copper with native `kicad-cli` DRC (`--schematic-parity`), and prepare group lock/snapshot evidence.
STOP before human Ed25519 Stage 3 signing and report all violations, exceptions, and unverified constraints.
```

### D04 — Stage 4: Optimization, Return Path / SI-PI Recheck, Visual Review #2 & Zero-Violation DRC
```text
Use `kicad-auto-layout` V3.10.0 in DESIGN mode (Stage 4) on `<PROJECT_DIR>`.
Load `playbooks/STAGE_04_OPTIMIZATION.md` and `skillctl context --stage 4 --include-rules`.
Optimize strictly within approved scope; run `skillctl compare <BEFORE_BOARD> <BOARD_FILE>` to confirm zero mutation of protected groups.
Recheck return paths, PDN, timing/SI-PI budgets, run `skillctl visual-review <BOARD_FILE> --out-dir <PROJECT_DIR>/review/visual_s4 --schematic <SCHEMATIC_FILE> --iso` and inspect all renders, and verify STRICT zero-violation native DRC with schematic parity.
STOP before human Ed25519 Stage 4 signing.
```

### D05 — Stage 5: Governed PCBA Release (Variants, Jobsets, BOM DNP & 3D Renders)
```text
Use `kicad-auto-layout` V3.10.0 in DESIGN mode (Stage 5) on `<PROJECT_DIR>`.
Verify Stages 1–4 approvals and exact Stage 4 board SHA-256 (`preflight --stage 5`).
Check full coverage of all 457 criteria, 25 conflict groups, and declared peripheral constraints; use `--carry-stage1` only where Stage 1 source member hashes are unchanged.
Preview the release plan first (`skillctl --project <PROJECT_DIR> release --output <PROJECT_DIR>/release/<REV> --variant <VARIANT> --with-renders`), audit BOM DNP/MPN/duplicates with `scripts/bom_audit.py`, and execute release packaging only after checks pass.
Snapshot package hashes and STOP before final external Ed25519 Stage 5 release signing.
```

---

## Group C — Read-Only Engineering & Multimodal Visual Reviews (`REVIEW`)

### R01 — Multimodal Visual Review (KiCad 10 3D Iso/Top/Bottom + 2D SVGs)
```text
Use `kicad-auto-layout` V3.10.0 in strict READ-ONLY mode on `<BOARD_FILE>`.
Run `skillctl --project <PROJECT_DIR> visual-review <BOARD_FILE> --out-dir <PROJECT_DIR>/review/visual_check --schematic <SCHEMATIC_FILE> --iso` (confirm `source_unchanged: true` and no leftover `.kicad_prl`).
Inspect every rendered 3D PNG (Isometric, Top, Bottom) and 2D SVG directly. Report connector orientation, pin-1 markers, silkscreen overlaps/legibility, courtyard proximity, mounting-hole clearance, and mechanical risks. Do NOT edit any source files or claim DRC approval from visuals alone.
```

### R02 — Read-Only Schematic & Peripheral Review
```text
Use `kicad-auto-layout` V3.10.0 in strict READ-ONLY REVIEW mode on `<SCHEMATIC_FILE>` in `<PROJECT_DIR>`.
Read `playbooks/DESIGN_REVIEW.md` and `playbooks/STAGE_01_SCHEMATIC.md`.
Audit peripheral inventory, exact MPNs, pin/net connectivity, voltage domains, decoupling/power tree, reset/boot/debug circuits, BOM DNP states, and native `kicad-cli` ERC.
List findings with rule ID, severity, evidence, and engineering impact, plus any unverified datasheet items. Do not modify files.
```

### R03 — Read-Only Placement, Courtyard & Mechanical Review
```text
Use `kicad-auto-layout` V3.10.0 in strict READ-ONLY REVIEW mode on `<BOARD_FILE>`.
Audit footprints, courtyards, mounting/mechanical keepouts, thermal paths, stackup/corridor allocation, connector placement, and fanout feasibility.
Run `skillctl visual-review <BOARD_FILE> --out-dir <PROJECT_DIR>/review/visual_place --iso` and inspect the renders. Explicitly flag unsupported/unverified geometry. Do not modify files.
```

### R04 — Read-Only Routing & Native DRC Review
```text
Use `kicad-auto-layout` V3.10.0 in strict READ-ONLY REVIEW mode on `<BOARD_FILE>`.
Run `skillctl --project <PROJECT_DIR> review <BOARD_FILE> --native-drc` and `scripts/quality.py <BOARD_FILE> --backend headless`.
Audit trace widths, angles, via usage, differential pairs, length matching, copper-to-edge clearances, and native DRC violations/unconnected items. Clearly distinguish headless screens from native DRC evidence. Do not modify files.
```

### R05 — Read-Only PDN, SI/PI & Return-Path Engineering Review
```text
Use `kicad-auto-layout` V3.10.0 in strict READ-ONLY REVIEW mode on `<PROJECT_DIR>`.
Review PDN decoupling placement/vias, reference-plane continuity, split-plane crossings, high-speed return paths, impedance assumptions, and interface-specific timing/skew budgets.
Flag every assumption requiring SPICE/EM field solver simulation or lab measurement—never equate a rule screen with SI/PI/EMC certification.
```

### R06 — Comprehensive Full-Board Audit & ECO Proposal
```text
Use `kicad-auto-layout` V3.10.0 in strict READ-ONLY REVIEW mode on `<PROJECT_DIR>`.
Perform a complete audit covering schematic/ERC, placement/3D visual review (`skillctl visual-review ... --iso`), routing/native DRC, PDN/SI-PI, BOM (`scripts/bom_audit.py`), and DFM/DFA/DFT.
Produce a prioritized findings report (Blocker / Major / Minor), rule coverage summary, and a proposed scoped ECO plan without editing any design file or claiming release readiness.
```

---

## Group D — Scoped ECO Repair (`REPAIR`)

### F01 — Root-Cause Analysis & Scoped ECO Plan (Stop Before Editing)
```text
Use `kicad-auto-layout` V3.10.0 in REPAIR planning mode on `<PROJECT_DIR>`.
Read `playbooks/DESIGN_REPAIR.md`, analyze the reported defect `<DEFECT_DESCRIPTION>`, identify exact root cause, affected nets/components/UUIDs, protected/locked regions, and affected workflow stages using `skillctl --project <PROJECT_DIR> repair --inventory <INVENTORY_JSON>`.
Output a tightly bounded ECO scope (`allowed_nets`, `allowed_layers`, files touched) and STOP for human scope approval before making any edits.
```

### F02 — Execute Approved Scoped ECO (On Project Copy)
```text
Use `kicad-auto-layout` V3.10.0 in REPAIR mode on backup copy `<PROJECT_DIR>` strictly within approved ECO scope `<SCOPE_JSON>`.
Pin `<PROJECT_DIR>/review/baseline.kicad_pcb` before editing. Apply ONLY the authorized schematic/placement/routing fix without touching locked groups or unrelated nets.
Never route the whole board or silently remove quarantine/lock metadata. Report exact changes made and prepare for post-repair verification.
```

### F03 — Post-Repair Verification, Before/After Diff & Re-Approval Plan
```text
Use `kicad-auto-layout` V3.10.0 to verify the ECO changes on `<PROJECT_DIR>`.
Run `skillctl --project <PROJECT_DIR> compare <BASELINE_BOARD> <BOARD_FILE>`, native ERC/DRC (`--schematic-parity`), `skillctl visual-review <BOARD_FILE> --out-dir <PROJECT_DIR>/review/visual_eco --iso`, and check all affected stage evidence and signed locks.
Summarize zero regressions or remaining blockers and list exact stages requiring external human Ed25519 re-approval. Do NOT self-sign or run `reapprove-v37` without explicit authorization.
```

---

## Group E — V3.10.0 Bridges: KiCad IPC (`kipy`), MCP, External Autorouters & HaC

### M01 — Live KiCad 9/10/11 IPC (`kipy`) Inspection & GUI Sync Check
```text
Use `kicad-auto-layout` V3.10.0 to inspect the live KiCad session for `<BOARD_FILE>`.
Run `skillctl ipc probe` and `skillctl --project <PROJECT_DIR> ipc inspect --board <BOARD_FILE> -o <PROJECT_DIR>/review/ipc_live.json`.
Verify that the open KiCad board matches `<BOARD_FILE>` and check `unsaved_changes_suspected`. If unsaved changes are detected, pause and ask me to save in KiCad before running any disk-based DRC or diff. Never treat live IPC snapshots as routing authorization.
```

### M02 — Governed External MCP Edit + Mandatory Post-Edit Audit
```text
Use `kicad-auto-layout` V3.10.0 following `playbooks/MCP_EXECUTION_BRIDGE.md` on backup copy `<PROJECT_DIR>`.
1. Confirm baseline `<PROJECT_DIR>/review/baseline.kicad_pcb` is saved and pinned (and `ipc inspect` shows `unsaved_changes_suspected: false` if KiCad GUI is open).
2. Perform ONLY the scoped edit `<EDIT_DESCRIPTION>` via the connected KiCad MCP server within `<SCOPE_JSON>` without modifying locked objects.
3. After saving to disk, run:
   `skillctl --project <PROJECT_DIR> ipc audit-mcp-edit --baseline <PROJECT_DIR>/review/baseline.kicad_pcb --after <BOARD_FILE> --scope <SCOPE_JSON> --native-drc --visual-dir <PROJECT_DIR>/review/visual_mcp -o <PROJECT_DIR>/review/mcp_audit.json`
4. Inspect the rendered images and audit JSON. Stop immediately on `BLOCKED_LOCKED_CHANGE`, `BLOCKED_SCOPE`, or `BLOCKED_NATIVE_DRC`. Treat `MCP_EDIT_SCREEN_REVIEW_REQUIRED` as review-ready only (`approval: false`).
```

### E01 — Quarantined V3.8+ Signed-Scope Multi-Layer Plan & Optimization
```text
Use `kicad-auto-layout` V3.10.0 quarantined layout tools (`references/V38_STABLE_GUIDE.md`) on `<PROJECT_DIR>` for approved `GENERAL_GPIO` group `<GROUP_ID>`.
Verify Stage 1–2 signatures and trusted public key (`PCB_AGENT_PUBLIC_KEY_FILE`), extract fresh native geometry (`skillctl layout geometry`), prepare the engineer-reviewed model, and run `skillctl layout signed-plan`, `signed-verify`, `signed-optimize --attempts 4`, and `signed-quality`.
If predecessor groups exist, require a valid externally signed prefix receipt—never self-sign. If staging is requested, run `signed-stage` into an independent quarantine copy retaining `REJECTED_CANDIDATE.txt` and report native DRC + quality metrics vs baseline.
```

### E02 — Quarantined QFP/QFN Fanout & Multi-Terminal Tree Preview
```text
Use `kicad-auto-layout` V3.10.0 quarantined preview commands (`skillctl layout auto-fanout` or `skillctl layout native-tree`) on reviewed model `<MODEL_JSON>` and request `<REQUEST_JSON>`.
Report all terminals, skipped/ineligible pins (`skipped_details`), unrouted branches, escape lengths, via count, and full-stack clearance limits.
Do NOT import previews, infer BGA/DDR/differential fanout, or claim production routing completion.
```

### E03 — Freerouting 2.x (Native Binary / JAR) Run & Quarantine Audit
```text
Use `kicad-auto-layout` V3.10.0 following `playbooks/EXTERNAL_AUTOROUTERS.md`.
Run Freerouting 2.x using pinned binary/JAR hash verification:
`skillctl layout freerouting <DESIGN_DSN> <FREEROUTING_PATH> <EXPECTED_SHA256> <OUT_SES> --max-passes 50 -o <WORK_DIR>/fr_report.json`
Confirm `SES_PREVIEW_ONLY` (`import_allowed: false`). After manual SES import into an isolated quarantine copy `<QUARANTINE_BOARD>`, run `skillctl layout audit-external <BASELINE_BOARD> <QUARANTINE_BOARD> <SCOPE_JSON> --engine freerouting --native-drc --visual-dir <WORK_DIR>/vis_fr -o <WORK_DIR>/fr_audit.json`, inspect the renders, and keep `REJECTED_CANDIDATE.txt` intact.
```

### E04 — External Autorouter Quarantine Audit (`OrthoRoute` / `DeepPCB` / `Quilter`)
```text
Use `kicad-auto-layout` V3.10.0 following `playbooks/EXTERNAL_AUTOROUTERS.md` to audit an externally routed board `<QUARANTINE_BOARD>` produced by `<ENGINE: orthoroute|deeppcb|quilter>`.
Run:
`skillctl layout audit-external <BASELINE_BOARD> <QUARANTINE_BOARD> <SCOPE_JSON> --engine <ENGINE> --native-drc --visual-dir <PROJECT_DIR>/review/vis_ext -o <PROJECT_DIR>/review/ext_audit.json`
Inspect the generated 3D/2D renders and report fixed-object preservation, locked-copper diff, scope compliance, native DRC results, and remaining SI/PI/return-path review items. Never auto-promote quarantined output to production.
```

### H01 — Hardware-as-Code (`atopile` / `tscircuit`) Governed Stage-1 Intake
```text
Use `kicad-auto-layout` V3.10.0 following `playbooks/HARDWARE_AS_CODE_BRIDGE.md` for the KiCad project exported from `<HAC_TOOL: atopile|tscircuit>` into `<PROJECT_DIR>`.
Treat compiled output as UNVERIFIED input. Initialize with `skillctl --project <PROJECT_DIR> init --v37`, export native XML netlist, verify every IC pinout/MPN against official datasheets, run native `kicad-cli` ERC and `scripts/bom_audit.py`, and record upstream `.ato`/`.tsx` Git SHA via `skillctl dependencies`.
STOP before Stage 1 human Ed25519 sign-off and remind that future `ato build` / `tsci build` overwrites are forbidden after Stage 1 lock without formal ECO.
```

---

## Group F — Toolchain Qualification & Standalone BOM Audit

### Q01 — Local KiCad 10 Toolchain & Regression Qualification
```text
Use `kicad-auto-layout` V3.10.0 to qualify this machine's local toolchain without touching any production board.
Run `skillctl doctor`, `scripts/static_quality_v362.py`, full unit tests (`python -m unittest discover -s tests -q`), and (if KiCad 10 CLI is installed) `scripts/native_release_v37.py` into a new temporary review folder.
Report CLI version, all probe features, test counts, static findings, and clearly separate synthetic tests from native KiCad qualification. Never treat qualification as PCB approval.
```

### Q02 — Standalone BOM DNP, Variant & Duplicate Reference Audit
```text
Use `kicad-auto-layout` V3.10.0 to audit BOM file `<BOM_CSV>` for design variant `<VARIANT>`.
Run `python scripts/bom_audit.py <BOM_CSV> --variant <VARIANT> -o <PROJECT_DIR>/review/bom_audit.json`.
Report populated vs DNP row counts, missing MPN/footprint/value fields, duplicate reference designators, supplier PN columns detected (`LCSC`/`DigiKey`/`Mouser`), and exact remediation steps before Stage 5 PCBA release.
```
