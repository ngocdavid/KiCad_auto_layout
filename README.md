<div align="center">

# KiCad Auto Layout

**Governed Five-Stage AI PCB Engineering Skill & Multi-Agent Plugin (Antigravity · Claude Code · Codex) for KiCad 8 / 9 / 10 / 11**

[![Python Regression CI](https://github.com/ngocdavid/KiCad_auto_layout/actions/workflows/python-regression.yml/badge.svg)](https://github.com/ngocdavid/KiCad_auto_layout/actions/workflows/python-regression.yml)
![Release](https://img.shields.io/badge/release-v3.10.0-1f6feb?style=flat)
![KiCad](https://img.shields.io/badge/KiCad-8%20%7C%209%20%7C%2010%20%7C%2011%20IPC-2ea043?style=flat)
![Agents](https://img.shields.io/badge/Agents-Antigravity%20%7C%20Claude%20Code%20%7C%20Codex-0969da?style=flat)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=flat)
![Tests](https://img.shields.io/badge/tests-593%20passing-238636?style=flat)
![Rules](https://img.shields.io/badge/criteria-457%20rules%20%C2%B7%2025%20conflicts-8957e5?style=flat)

*Fail-closed PCB design governance for AI agents: 457 embedded engineering criteria, KiCad 10 native 3D/SVG visual review, KiCad 9/10/11 IPC (`kipy`) & MCP edit auditing, quarantined multi-layer routing, Design Variants & Jobsets, and external Ed25519 human approval gates.*

[Visual Showcase](#visual-proof-what-this-skill-adds-to-pcb-design) ·
[Why Use This Skill](#why-kicad-auto-layout) ·
[5-Stage Governance](#five-stage-governance-pipeline) ·
[Quarantined Routing](#quarantined-multi-layer-routing--fanout-engine) ·
[Quick Start](#quick-start--cli-recipes) ·
[Multi-Agent Setup](#multi-agent-setup-antigravity--claude-code--openai-codex) ·
[Documentation](#documentation--playbooks)

</div>

---

## Visual Proof: What This Skill Adds to PCB Design

### 1. Headless Multimodal Visual Review (`skillctl visual-review`)

Standard text-based AI workflows operate blind on `.kicad_pcb` S-expressions—missing silkscreen collisions, inverted connectors, and mechanical clearances until fabrication. With KiCad 10 native automation, a single command generates **deterministic 3D raytraced Top, Bottom, and Isometric renders** alongside **2D copper/silkscreen/courtyard SVGs** and a SHA-256 review manifest—without mutating the board or leaking `.kicad_prl` sidecars.

<p align="center">
  <img src="docs/assets/kicad10_visual_review.png" alt="KiCad 10 Headless Multimodal Visual Review showing 3D Isometric, Top, and Bottom raytraced renders of a 4-layer ENIG STM32F4 reference PCB" width="100%">
</p>

> **Authentic KiCad 10.0.9 output:** Rendered directly from a real 4-layer ENIG STM32F4 reference PCB using `kicad-cli pcb render` via `scripts/visual_review.py` (`status: VISUAL_ARTIFACTS_READY_REVIEW_REQUIRED`, `source_unchanged: True`, `approval: false`). Visual artifacts accelerate multimodal AI and human inspection without ever substituting for native ERC/DRC.

---

## Why KiCad Auto Layout?

| Engineering Risk | Unguarded AI / Raw Script Workflow | With **KiCad Auto Layout V3.10.0** |
|---|---|---|
| **Blind PCB Edits & Geometry Hallucination** | Modifies S-expressions or coordinates without exact pad/courtyard geometry, risking shorts and overlaps. | Enforces native KiCad extraction, integer-nanometer geometry verification, and **never authorizes routing from headless inventory alone**. |
| **Unchecked MCP & Autorouter Mutations** | External MCP servers or autorouters can silently alter locked nets, break ground planes, or leave DRC errors. | Every external edit runs through **`ipc audit-mcp-edit`** or **`layout audit-external`**: baseline diff, locked-copper scope check, native KiCad DRC, and visual diff capture. |
| **No Visual Verification Loop** | Text-only reviews miss silkscreen legibility, 3D component clashes, and connector orientation. | **`skillctl visual-review`** produces 3D raytraced PNGs + 2D layer SVGs with SHA-256 provenance and zero `.kicad_prl` pollution. |
| **KiCad 11 SWIG `pcbnew` Deprecation** | Legacy Python `pcbnew` scripts break as KiCad transitions to the IPC API. | Includes a read-only **KiCad 9/10/11 IPC (`kipy`) adapter** with live GUI unsaved-buffer checks alongside `kicad-cli`. |
| **Risky Sign-Off & PCBA Fabrication Exports** | Ad-hoc Gerber/BOM exports can ship stale copper, wrong DNP states, or unapproved revisions. | **Five-stage external Ed25519 human gates** bind Stage 5 PCBA release (`--variant`, `--jobset`, BOM DNP audit, Gerbers/STEP) to the exact Stage-4 SHA-256 hash. |

---

## Five-Stage Governance Pipeline

Every design change progresses through five cryptographically gated stages. AI agents can analyze, propose, render, and audit—but **cannot self-sign**. Human sign-off happens strictly outside the agent with an external Ed25519 key (`PCB_AGENT_PUBLIC_KEY_FILE`).

<p align="center">
  <img src="docs/assets/governance_workflow.png" alt="Five-Stage Governed PCB Pipeline and Fail-Closed Security Gates covering Stage 1 through Stage 5, MCP/IPC Bridge, and External Autorouter Quarantine" width="100%">
</p>

### Ecosystem Integration Architecture

```mermaid
flowchart LR
    subgraph Inputs["AI Agents & External Design Tools"]
        AGENT["AI Coding Agent<br/>(Antigravity / IDE)"]
        MCP["External KiCad MCP Servers<br/>(Konnect-EDA, kicad-mcp-kipy)"]
        AUTO["External Autorouters<br/>(Freerouting 2.x, OrthoRoute,<br/>DeepPCB, Quilter)"]
        HAC["Hardware-as-Code<br/>(atopile, tscircuit)"]
    end

    subgraph Governance["KiCad Auto Layout V3.10.0 — Fail-Closed Governance Layer"]
        CTL["Unified CLI<br/>scripts/skillctl.py"]
        RULES["457 Engineering Criteria<br/>& 25 Conflict Groups"]
        AUDIT["Diff, Scope & Quarantine<br/>(ipc audit-mcp-edit /<br/>layout audit-external)"]
        NATIVE["KiCad 10/11 Native Verification<br/>(kicad-cli ERC/DRC/Render/Jobset<br/>+ kipy IPC Read-Only)"]
    end

    subgraph SignOff["External Human Approval"]
        GATE["Ed25519 Human Gates<br/>(Stages 1 -> 5, Outside Agent)"]
        REL["Signed Stage-5 PCBA Release<br/>(Gerber, Drill, BOM/DNP, STEP, Renders)"]
    end

    AGENT --> CTL
    MCP -->|"Post-edit audit"| AUDIT
    AUTO -->|"Permanent quarantine"| AUDIT
    HAC -->|"Stage-1 intake"| CTL
    CTL --> RULES
    CTL --> AUDIT
    AUDIT --> NATIVE
    NATIVE --> GATE
    GATE -->|"Verified Stage-4 SHA-256"| REL
```

---

## Quarantined Multi-Layer Routing & Fanout Engine

When evaluating placement or routing strategies before touching production copper, the opt-in V3.8+ layout engine runs strictly on **reviewed geometry** inside permanently quarantined workspaces (`REJECTED_CANDIDATE.txt`).

<p align="center">
  <img src="docs/assets/v38_routing_showcase.png" alt="Quarantined Candidate Routing and Fanout Geometry Engine real output plotted from examples/layout_v38_demo/reviewed_model.json" width="100%">
</p>

- **Panel A — Multi-Layer Bounded A\* (`skillctl layout plan`):** Real solver output from [`examples/layout_v38_demo/reviewed_model.json`](examples/layout_v38_demo/reviewed_model.json) on a 4-layer stack (`F.Cu`, `In1.Cu`, `In2.Cu`, `B.Cu`) routing `2/2 nets` (`21.147 mm`, `1 via`, `CANDIDATE_GEOMETRY_SCREEN_PASS`). Off-grid octilinear stubs preserve exact SMD pad centers without grid rounding, while through-vias are checked across all physical copper layers including inner-layer keepouts (`In1.Cu`).
- **Panel B — QFP/QFN Axial Fanout Preview (`skillctl layout fanout`):** Verified package-side escape (`0.90 mm`, `Status: ESCAPE_PREVIEW`) with full-stack via clearance envelope validation and explicit `import_allowed: False` safety locking.

---

## Core Capabilities (V3.10.0)

| Pillar | Capabilities & Key Modules |
|---|---|
| **Five-Stage Governance & Policy** | 457 embedded PCB criteria & 25 conflict groups across MCU/SoC/STM32/Zynq, power integrity, high-speed interfaces, EMC, and DFM; external Ed25519 human approval (`scripts/workflow.py`, `policy/CURRENT_POLICY.md`). |
| **KiCad 10 Multimodal Visual Review** | Headless 3D raytraced Top/Bottom/Isometric PNGs (`kicad-cli pcb render`), 2D copper/silk/courtyard SVGs, schematic SVGs, SHA-256 inventory, and automatic `.kicad_prl` cleanup (`scripts/visual_review.py`). |
| **KiCad 9/10/11 IPC (`kipy`) & MCP Bridge** | Read-only live KiCad IPC inspection with unsaved GUI buffer detection (`board_model/ipc_adapter.py`, `scripts/ipc_bridge.py`) and fail-closed post-edit governance for external MCP servers (`skillctl ipc audit-mcp-edit`). |
| **External Autorouter Quarantine** | Supports **Freerouting 2.x** native CLI binaries and legacy JARs with SHA-256 pinning, plus standardized quarantine & scope/DRC auditing for **OrthoRoute**, **DeepPCB**, and **Quilter** (`layout_v38/external.py`). |
| **Hardware-as-Code Bridge** | Governed intake workflow for code-first hardware tools (**atopile**, **tscircuit**) feeding generated KiCad schematics/PCBs into Stage 1–5 verification (`playbooks/HARDWARE_AS_CODE_BRIDGE.md`). |
| **Stage 5 PCBA Release & BOM Audit** | KiCad 10 **Design Variants** (`--variant`), native **`.kicad_jobset`** orchestration (`--jobset`), BOM DNP/duplicate/variant audit (`scripts/bom_audit.py`), Gerbers, Excellon drill, STEP, and optional 3D review renders (`scripts/pcba_release.py`). |
| **Cross-Agent Plugin & Skill** | Ready for **Antigravity** ([`plugin.json`](plugin.json)), **Claude Code** ([`.claude-plugin/plugin.json`](.claude-plugin/plugin.json), [`CLAUDE.md`](CLAUDE.md)), and **OpenAI Codex** ([`AGENTS.md`](AGENTS.md), `.agents/skills`), with one-command installer `skillctl install-skill` and optional [`mcp_config.example.json`](mcp_config.example.json). |

---

## Quick Start & CLI Recipes

All workflows are unified under [`scripts/skillctl.py`](scripts/skillctl.py). Use the bootstrapped virtual environment Python and absolute script paths.

### 1. Bootstrap & Verify Your Environment

```bash
python scripts/bootstrap.py
python scripts/skillctl.py doctor
python -m unittest discover -s tests -v
```

### 2. Initialize & Drive a Governed Project (Stages 1–5)

```bash
# Initialize V3.7+ five-stage Ed25519 manifest (use PCB_AGENT_REQUIRE_V37=1 in trusted launchers)
python scripts/skillctl.py --project /path/to/project init --v37
python scripts/skillctl.py --project /path/to/project status

# Load stage-specific context and engineering criteria
python scripts/skillctl.py --project /path/to/project context --stage 1
python scripts/skillctl.py --project /path/to/project preflight --stage 2
```

> **Security note:** `workflow.py init` without `--v37` retains legacy V3.6 compatibility. Never store private Ed25519 signing keys inside the project or sign from inside an agent session.

### 3. Headless & Multimodal Visual Review (KiCad 10)

```bash
# Read-only inspection and native KiCad ERC/DRC review
python scripts/skillctl.py --project /path/to/project inspect /path/to/project/board.kicad_pcb
python scripts/skillctl.py --project /path/to/project review /path/to/project/board.kicad_pcb --native-drc

# Generate 3D Isometric/Top/Bottom PNGs + 2D copper/silk/courtyard & schematic SVGs
python scripts/skillctl.py --project /path/to/project visual-review /path/to/project/board.kicad_pcb \
  --out-dir /path/to/review/visual \
  --schematic /path/to/project/board.kicad_sch \
  --iso
```

### 4. KiCad 9/10/11 Live IPC (`kipy`) & MCP Post-Edit Audit

```bash
# Optional: enable live KiCad 9/10/11 IPC API (future-proofed for KiCad 11 SWIG removal)
pip install kicad-python

python scripts/skillctl.py ipc probe
python scripts/skillctl.py --project /path/to/project ipc inspect \
  --board /path/to/project/board.kicad_pcb -o /path/to/review/ipc.json

# Audit any external MCP server edit against baseline copper, scope, native DRC, and visual diff
python scripts/skillctl.py --project /path/to/project ipc audit-mcp-edit \
  --baseline /path/to/before.kicad_pcb \
  --after /path/to/after.kicad_pcb \
  --native-drc \
  --visual-dir /path/to/review/vis \
  -o /path/to/review/mcp-audit.json
```

### 5. Quarantined Layout, Freerouting 2.x & External Autorouter Audit

```bash
# Bounded multi-layer A* routing plan & multi-attempt optimization (opt-in, quarantined)
python scripts/skillctl.py layout plan examples/layout_v38_demo/reviewed_model.json -o /tmp/v38-plan.json
python scripts/skillctl.py layout optimize examples/layout_v38_demo/reviewed_model.json --attempts 4 -o /tmp/v38-opt.json

# Run Freerouting 2.x (native binary or JAR) with pinned SHA-256 verification
python scripts/skillctl.py layout freerouting design.dsn /path/to/freerouting EXPECTED_SHA256 work/out.ses \
  --max-passes 50 -o work/fr.json

# Quarantine audit for OrthoRoute, DeepPCB, Quilter, or Freerouting outputs
python scripts/skillctl.py layout audit-external baseline.kicad_pcb routed.kicad_pcb scope.json \
  --engine orthoroute --native-drc --visual-dir work/vis -o work/ext-audit.json
```

### 6. Governed Stage 5 PCBA Release (Variants, Jobsets & 3D Renders)

```bash
python scripts/skillctl.py --project /path/to/project release \
  --output /path/to/release/pkg \
  --variant DEFAULT \
  --jobset /path/to/project/release.kicad_jobset \
  --with-renders \
  --execute
```

---

## Multi-Agent Setup (Antigravity · Claude Code · OpenAI Codex)

Because the core engine runs via standard Python CLI + `kicad-cli` and follows the open **Agent Skills** (`SKILL.md`) format, this repository works seamlessly across **Antigravity**, **Claude Code**, and **OpenAI Codex (CLI / App)**:

| Platform | Manifest / Discovery Path | Quick Installation |
|---|---|---|
| **Antigravity** | [`plugin.json`](plugin.json), [`rules/AGENTS.md`](rules/AGENTS.md), [`skills/kicad-auto-layout/SKILL.md`](skills/kicad-auto-layout/SKILL.md) | Install/enable repository directly as an Antigravity plugin bundle. |
| **Claude Code** | [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json), `~/.claude/skills/kicad-auto-layout`, [`CLAUDE.md`](CLAUDE.md) | `python scripts/skillctl.py install-skill --target claude` (or install as a local Claude Code plugin). Invoke with `/kicad-auto-layout`. |
| **OpenAI Codex** | `~/.agents/skills/kicad-auto-layout`, `.agents/skills/kicad-auto-layout`, [`AGENTS.md`](AGENTS.md) | `python scripts/skillctl.py install-skill --target codex` |

### One-Command Installer (`skillctl install-skill`)

```bash
# Preview installation paths without touching disk
python scripts/skillctl.py install-skill --target all --dry-run

# Install globally for both Claude Code (~/.claude/skills) and OpenAI Codex (~/.agents/skills)
# Uses directory symlinks by default (automatically falls back to clean copy if symlinks are restricted)
python scripts/skillctl.py install-skill --target all

# Or install scoped to a single PCB project (.claude/skills & .agents/skills inside that project)
python scripts/skillctl.py install-skill --target all --scope project --project-dir /path/to/my-pcb-project

# Print the always-on governance snippet to paste into your PCB project's CLAUDE.md or AGENTS.md
python scripts/skillctl.py install-skill --print-rules

# Safely uninstall managed links/copies later
python scripts/skillctl.py install-skill --target all --uninstall
```

### Optional External MCP Pairing

- [`mcp_config.example.json`](mcp_config.example.json) — Template for pairing external KiCad execution MCP servers (`Konnect-EDA`, `kicad-mcp-kipy`, etc.) governed underneath `skillctl ipc audit-mcp-edit`.

> **Design Philosophy:** External MCP tools provide fast GUI/board mutations; **KiCad Auto Layout** provides the deterministic engineering criteria, native ERC/DRC verification, visual inspection, and cryptographic human gates that make AI-driven hardware trustworthy across Antigravity, Claude Code, and Codex.

---

## Repository Structure

```text
KiCad_auto_layout/
├── SKILL.md & plugin.json      # Open Agent Skill entrypoint & Antigravity plugin manifest
├── .claude-plugin/plugin.json  # Claude Code plugin manifest
├── AGENTS.md & CLAUDE.md       # Standing instructions for Codex & Claude Code
├── rules/ & skills/            # Always-on agent guardrails & packaged plugin skill entrypoint
├── policy/                     # Normative policy & SHA-256 governance stamps
├── scripts/                    # Unified CLI (skillctl.py), install_agent_skill, workflow, visual_review, ipc_bridge, pcba_release
├── board_model/                # Native, headless, and KiCad 9/10/11 kipy IPC board adapters + diff engine
├── layout_v38/                 # Integer-nm geometry, bounded multi-layer A*, fanout & external autorouter quarantine
├── rule_engine/ & expert_rules/# 457 embedded engineering criteria, 25 conflict groups & evaluation engine
├── constraint_compiler/        # KiCad 8/9/10 DRC/rule compiler & qualification checks
├── playbooks/                  # Stage 1–5, Review, Repair, MCP Bridge, External Autorouters & HaC playbooks
├── references/                 # Deep engineering standards, command reference & EN/VI guides
├── examples/                   # Verified demo boards, routing models & review fixtures
├── docs/assets/                # Real KiCad 10 renders & solver visualizations used in documentation
└── tests/                      # 593 cross-platform regression tests (Linux, macOS, Windows)
```

---

## Documentation & Playbooks

| Category | Documents |
|---|---|
| **Start Here** | [SKILL.md](SKILL.md) · [policy/CURRENT_POLICY.md](policy/CURRENT_POLICY.md) · [references/STAGE_INDEX.md](references/STAGE_INDEX.md) · [references/COMMAND_REFERENCE.md](references/COMMAND_REFERENCE.md) |
| **Stage Playbooks** | [Stage 1 Schematic](playbooks/STAGE_01_SCHEMATIC.md) · [Stage 2 Placement](playbooks/STAGE_02_PLACEMENT.md) · [Stage 3 Routing](playbooks/STAGE_03_ROUTING.md) · [Stage 4 Optimization](playbooks/STAGE_04_OPTIMIZATION.md) · [Stage 5 Release](playbooks/STAGE_05_RELEASE.md) |
| **Audit & Bridge Playbooks** | [MCP & kipy IPC Bridge](playbooks/MCP_EXECUTION_BRIDGE.md) · [External Autorouters](playbooks/EXTERNAL_AUTOROUTERS.md) · [Hardware-as-Code Bridge](playbooks/HARDWARE_AS_CODE_BRIDGE.md) · [Design Review](playbooks/DESIGN_REVIEW.md) · [Design Repair](playbooks/DESIGN_REPAIR.md) |
| **V3.10.0 Guides & Prompts (EN)** | **[V3.10.0 User Guide (EN)](references/USER_GUIDE_V3.10_EN.md)** · **[V3.10.0 Prompt Library — 25 Prompts (EN)](references/PROMPTS_V3.10_EN.md)** · [Technical Index](references/TECHNICAL_INDEX.md) · [Approval & Evidence](references/APPROVAL_AND_EVIDENCE.md) |
| **Hướng dẫn & Prompt V3.10.0 (VI)** | **[Hướng dẫn V3.10.0 (VI)](references/HUONG_DAN_V3.10_VI.md)** · **[Bộ 25 Prompt Mẫu V3.10.0 (VI)](references/PROMPTS_V3.10_VI.md)** |
| **Historical V3.7 / V3.8 Reference** | [V3.8 Candidate Layout Guide (EN)](references/V38_STABLE_GUIDE.md) · [V3.7 Qualification (EN)](references/V37_STABLE_RELEASE.md) · [Hướng dẫn V3.8 (VI)](references/HUONG_DAN_V3.8_VI.md) · [Hướng dẫn V3.7 (VI)](references/HUONG_DAN_V3.7_VI.md) · [Prompt V3.8 (VI)](references/PROMPTS_V3.8_VI.md) · [Prompt V3.7 (VI)](references/PROMPTS_V3.7_VI.md) |
| **Release & Validation** | [CHANGELOG.md](CHANGELOG.md) · [VALIDATION_V310.txt](VALIDATION_V310.txt) |

---

## Verification & Hard Safety Invariants

- **Cross-Platform CI Matrix:** Verified on `ubuntu-latest`, `windows-latest`, and `macos-latest` across Python `3.10`, `3.12`, and `3.13` ([`.github/workflows/python-regression.yml`](.github/workflows/python-regression.yml)).
- **Regression & Static Quality:** `593/593` unit tests passing; `154` Python files checked with `0` findings (`scripts/static_quality_v362.py` + `ruff`).
- **Governance Immutability:** `policy_sha256` and `validator_sha256` verified and recorded in [`VALIDATION_V310.txt`](VALIDATION_V310.txt).

**Four Non-Negotiable Safety Rules:**
1. **External Human Gates Only** — Agents must stop at Stages 1–5; Ed25519 signing occurs strictly outside the agent.
2. **No Headless-Only Routing** — Headless parsers, live IPC snapshots, and visual renders never replace verified native KiCad extraction and native ERC/DRC with schematic parity.
3. **Permanent Candidate Quarantine** — Experimental V3.8+ and external autorouter outputs always retain `REJECTED_CANDIDATE.txt` and are never silently promoted to production boards.
4. **Honest Evidence Over Claims** — Visual PNG/SVG artifacts and quality screens explicitly carry `approval: false` until verified by native solvers and human engineering sign-off.
