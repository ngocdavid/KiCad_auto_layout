---
name: kicad-auto-layout
description: >-
  Use for governed embedded PCB design, multimodal visual inspection, routing,
  review, ECO repair, and PCBA release with KiCad 8/9/10 (.kicad_sch, .kicad_pcb,
  .kicad_pro, .kicad_jobset). Covers MCU/SoC/STM32/Zynq, 457 design criteria,
  25 conflict groups, native ERC/DRC, Design Variants, Jobsets, and five-stage
  human Ed25519 approval gates.
---

# KiCad Auto Layout (V3.9.0)

Governed five-stage KiCad engineering workflow with native KiCad 10 automation
(`kicad-cli` ERC/DRC, 3D/SVG visual review, Jobsets, Design Variants) and
external Ed25519 human approval gates.

## 1. Mandatory Startup Sequence

1. Read [policy/CURRENT_POLICY.md](./policy/CURRENT_POLICY.md) before modifying anything.
2. Check environment readiness and current workflow state:
   ```bash
   python scripts/skillctl.py --project PROJECT doctor
   python scripts/skillctl.py --project PROJECT status
   ```
3. Choose the exact operating mode and load its playbook from [references/STAGE_INDEX.md](./references/STAGE_INDEX.md):

| Mode | Scope | Entry Command |
|---|---|---|
| **DESIGN** (Stages 1–5) | New/copy project initialized with `--v37` | `python scripts/skillctl.py --project PROJECT context --stage N` |
| **REVIEW** (Read-only) | Audit board/schematic without source edits | `python scripts/skillctl.py --project PROJECT review BOARD` |
| **REPAIR** (Scoped ECO) | Approved ECO scope on a project copy | `python scripts/skillctl.py --project PROJECT repair --inventory INV` |
| **QUARANTINE LAYOUT** | Opt-in V3.8 bounded candidate experiments | `python scripts/skillctl.py layout <subcommand> ...` |

## 2. Unified CLI (`scripts/skillctl.py`)

Use absolute script paths and new report paths outside `.pcb-agent-evidence/` and `release/`:

- **Workflow & Context**: `init --v37`, `status`, `preflight --stage N`, `context --stage N [--include-rules]`, `ledger --stage N --inventory INV [--full]`, `verify --stage N`
- **Read-Only Analysis**: `inspect BOARD`, `review BOARD [--native-drc]`, `compare BEFORE AFTER`, `dependencies MAP [--check]`
- **Multimodal Visual Review (KiCad 10)**:
  ```bash
  python scripts/skillctl.py --project PROJECT visual-review BOARD --out-dir review/visual [--schematic SCH] [--variant VAR] [--iso]
  ```
  Generates Top/Bottom 3D PNG renders (`kicad-cli pcb render`) and 2D copper/silk/courtyard SVGs for visual AI + human inspection.
- **Quarantined Candidate Layout**:
  ```bash
  python scripts/skillctl.py layout <geometry|review-template|prepare|plan|verify|fanout|stage|optimize|quality|signed-plan|signed-verify|signed-quality|signed-stage> ...
  ```
  Legacy `scripts/layout_v38.py` and `scripts/layout_rc3.py` remain supported.
- **Governed PCBA Release (Stage 5)**:
  ```bash
  python scripts/skillctl.py --project PROJECT release --output release/pkg [--variant VAR] [--jobset FILE.kicad_jobset] [--with-renders] [--execute]
  ```

## 3. Hard Safety Invariants

- **Stop at every human gate (Stage 1 → 5).** Signing happens exclusively outside the agent via `scripts/workflow.py` and an external Ed25519 key (`PCB_AGENT_PUBLIC_KEY_FILE`). Keep `PCB_AGENT_REQUIRE_V37=1` in trusted launchers for V3.7+ projects.
- **Never trust headless inventory for routing.** Exact pad/courtyard geometry requires verified native extraction; native ERC/DRC with schematic parity remains mandatory.
- **Never promote quarantined candidates.** Experimental layout copies permanently carry `REJECTED_CANDIDATE.txt`; accept design changes only through the signed production workflow.
- **Never treat visual renders or screens as approval.** Visual PNG/SVG artifacts augment—never replace—native DRC, SI/PI verification, and human sign-off.

## 4. Deep References (Load On Demand)

- Current stage playbooks & agents: [references/STAGE_INDEX.md](./references/STAGE_INDEX.md)
- Technical guides & rule catalogs: [references/TECHNICAL_INDEX.md](./references/TECHNICAL_INDEX.md)
- V3.8+ candidate layout & quarantine guide: [references/V38_STABLE_GUIDE.md](./references/V38_STABLE_GUIDE.md) ([Vietnamese](./references/HUONG_DAN_V3.8_VI.md))
- KiCad 10 compiler qualification & migration: [references/V37_STABLE_RELEASE.md](./references/V37_STABLE_RELEASE.md) ([Vietnamese](./references/HUONG_DAN_V3.7_VI.md))
- Legacy V3.6 schema migration: [references/LEGACY_SCHEMAS.md](./references/LEGACY_SCHEMAS.md)
