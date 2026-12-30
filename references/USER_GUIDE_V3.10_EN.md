# KiCad Auto Layout V3.10.0 — Complete User & Engineering Guide (English)

> **Version:** V3.10.0 (`policy_sha256` & `validator_sha256` preserved from V3.9.0 / RC4)  
> **Supported EDA:** KiCad 8, KiCad 9, KiCad 10 (native CLI + `pcbnew`), and KiCad 9/10/11 IPC API (`kipy`)  
> **Supported AI Agents:** Antigravity, Claude Code, and OpenAI Codex (CLI / App)  
> **Vietnamese edition:** [`HUONG_DAN_V3.10_VI.md`](./HUONG_DAN_V3.10_VI.md) · **Prompt library:** [`PROMPTS_V3.10_EN.md`](./PROMPTS_V3.10_EN.md)

---

## 1. What Is KiCad Auto Layout V3.10.0?

**KiCad Auto Layout** is a **fail-closed governance, verification, and automation toolkit** for AI-assisted embedded PCB engineering (MCU/SoC, STM32, Zynq, mixed-signal, high-speed, and multilayer boards).

Instead of allowing an AI agent to edit `.kicad_pcb` / `.kicad_sch` files blindly, V3.10.0 wraps the entire engineering workflow around five core guarantees:

1. **457 Embedded Design Criteria & 25 Conflict Groups** — Covering schematic/pinmux, PDN, stackup, impedance/return-path, EMC, DFM/DFA/DFT, and peripheral interfaces (`DDR`, `USB`, `Ethernet`, `PCIe`, `CAN`, `SPI/I2C/UART`, `RF`, `ADC/DAC`, `PoE`, etc.).
2. **Five-Stage Cryptographic Human Gates (Ed25519)** — Every transition from Stage 1 (Schematic) through Stage 5 (PCBA Release) requires external human Ed25519 signing via `scripts/workflow.py`. AI agents can inspect, analyze, render, and audit—never self-sign.
3. **KiCad 10 Native Multimodal Visual Review** — `skillctl visual-review` renders deterministic 3D raytraced Top/Bottom/Isometric PNGs (`kicad-cli pcb render`) and 2D copper/silkscreen/courtyard/schematic SVGs with SHA-256 provenance and automatic `.kicad_prl` cleanup.
4. **KiCad 9/10/11 IPC (`kipy`) & External MCP Governance Bridge** — Future-proofed read-only `kipy` adapter (ahead of KiCad 11 SWIG `pcbnew` removal) plus fail-closed post-edit auditing (`skillctl ipc audit-mcp-edit`) for external KiCad MCP servers.
5. **External Autorouter Quarantine & Hardware-as-Code Intake** — Supports Freerouting 2.x (native binary or JAR with pinned SHA-256), standardized quarantine auditing for OrthoRoute / DeepPCB / Quilter, and governed Stage-1 intake for `atopile` / `tscircuit`.

---

## 2. Prerequisites & Multi-Agent Installation

### 2.1 System Prerequisites
- **Python:** 3.10, 3.12, or 3.13 (cross-platform: Linux, macOS, Windows)
- **KiCad:** KiCad 8, 9, or 10 installed locally with `kicad-cli` on `PATH` (KiCad 10.0.8+ recommended for `pcb render`, Design Variants `--variant`, and `.kicad_jobset` execution)
- **Optional KiCad 9/10/11 Live IPC Client:** `pip install kicad-python` (enable `Preferences → Plugins → Enable KiCad API` inside KiCad GUI)

### 2.2 Bootstrap & Environment Health Check
From the skill repository root (`/ABS/SKILL`):

```bash
python3 scripts/bootstrap.py
python3 scripts/skillctl.py doctor
python3 -m unittest discover -s tests -q
```

Use the bootstrapped virtual environment Python (`.venv/bin/python` on Linux/macOS or `.venv\Scripts\python.exe` on Windows) and **absolute paths** to scripts whenever working on an external PCB project.

### 2.3 Install for Antigravity, Claude Code, and OpenAI Codex

| Agent Platform | Discovery / Manifest | Installation Command |
|---|---|---|
| **Antigravity** | `plugin.json`, `rules/AGENTS.md`, `skills/kicad-auto-layout/SKILL.md` | Enable/install repository directly as an Antigravity plugin bundle. |
| **Claude Code** | `.claude-plugin/plugin.json`, `~/.claude/skills/kicad-auto-layout`, `CLAUDE.md` | `python3 scripts/skillctl.py install-skill --target claude` (invoke via `/kicad-auto-layout`) |
| **OpenAI Codex** | `~/.agents/skills/kicad-auto-layout`, `.agents/skills/kicad-auto-layout`, `AGENTS.md` | `python3 scripts/skillctl.py install-skill --target codex` |

**One-command setup for both Claude Code and Codex:**

```bash
# 1. Preview target paths (no files touched)
python3 scripts/skillctl.py install-skill --target all --dry-run

# 2. Install globally via symlink (automatically falls back to clean copy if OS restricts symlinks)
python3 scripts/skillctl.py install-skill --target all

# 3. Optional: install scoped to one PCB project directory only
python3 scripts/skillctl.py install-skill --target all --scope project --project-dir /ABS/PCB_PROJECT

# 4. Print the always-on rules block to paste into your PCB project's CLAUDE.md or AGENTS.md
python3 scripts/skillctl.py install-skill --print-rules

# 5. Safely uninstall managed links/copies later
python3 scripts/skillctl.py install-skill --target all --uninstall
```

### 2.4 Recommended Environment Variables (Trusted Shell)

```bash
export PCB_AGENT_REQUIRE_V37=1                       # Enforce V3.7+ five-stage schema in launchers
export PCB_AGENT_PUBLIC_KEY_FILE=/ABS/keys/pub.pem   # External trusted Ed25519 public key (NEVER private key inside agent)
export PCB_AGENT_KICAD_PYTHON=/usr/bin/python3       # Interpreter with KiCad pcbnew bindings (if needed)
```

---

## 3. Operating Modes & Five-Stage Design Workflow

Always work on a **backed-up copy** of your KiCad project. Never place report outputs inside `.pcb-agent-evidence/` or `release/` (use `review/` or an external directory).

| Mode | Purpose | Starting Command |
|---|---|---|
| **DESIGN** | New or evolving board across Stages 1–5 | `skillctl --project PROJECT init --v37` → `context --stage N` |
| **REVIEW** | Strict read-only audit without mutating board/schematic | `skillctl --project PROJECT review BOARD --native-drc` |
| **REPAIR** | Scoped ECO fix after formal findings approval | `skillctl --project PROJECT repair --inventory INV` |
| **MCP BRIDGE** | Govern live edits executed by external KiCad MCP servers | `skillctl --project PROJECT ipc audit-mcp-edit ...` |
| **QUARANTINE** | Opt-in V3.8+ or external autorouter experiments | `skillctl layout <subcommand> ...` |

### Stage-by-Stage Execution Map

1. **Initialize & Check Status:**
   ```bash
   python3 scripts/skillctl.py --project /ABS/PROJECT init --v37
   python3 scripts/skillctl.py --project /ABS/PROJECT status
   python3 scripts/skillctl.py --project /ABS/PROJECT preflight --stage 1
   ```
   *(Note: `init` without `--v37` keeps legacy V3.6 schema for historical projects.)*

2. **Stage 1 — Schematic, Peripheral Intent & Native ERC (`playbooks/STAGE_01_SCHEMATIC.md`):**
   - Load context & criteria: `skillctl --project /ABS/PROJECT context --stage 1 --include-rules`
   - Export native XML netlist (`scripts/native_netlist_export.py`), verify exact MPN/package/pinmux against datasheets, run `scripts/native_check.py --kind ERC` and `scripts/bom_audit.py`.
   - Build Stage 1 ledger (`skillctl --project /ABS/PROJECT ledger --stage 1 --inventory INV --full`), record evidence, and **stop for external Stage 1 Ed25519 approval**.

3. **Stage 2 — Placement, Stackup, Corridors & Routing Plan (`playbooks/STAGE_02_PLACEMENT.md`):**
   - Verify Stage 1 approval (`preflight --stage 2`), inspect native footprint courtyards/mechanical clearances, define stackup, functional groups, style rules, and reserved corridors.
   - Run **Visual Review #1** (`skillctl visual-review ... --iso`) to verify component placement, pin-1 indicators, and connector orientation.
   - Record Stage 2 plan/evidence and **stop for external Stage 2 Ed25519 approval**.

4. **Stage 3 — Group-by-Group Routing & Locks (`playbooks/STAGE_03_ROUTING.md`):**
   - Load per-group context (`skillctl --project /ABS/PROJECT context --stage 3 --group GROUP_ID`).
   - Route group-by-group preserving locked copper and approved width/via palettes. If using external MCP servers or external autorouters, run mandatory `ipc audit-mcp-edit` or `layout audit-external`.
   - Run native DRC + schematic parity (`scripts/native_check.py --kind DRC`) and snapshot/lock completed groups; **stop for external Stage 3 Ed25519 approval**.

5. **Stage 4 — Optimization, Return-Path & Zero-Violation DRC (`playbooks/STAGE_04_OPTIMIZATION.md`):**
   - Compare before/after (`skillctl compare BEFORE AFTER`) to ensure protected groups remain untouched.
   - Recheck return paths, PDN, SI/PI budgets, run **Visual Review #2** (`skillctl visual-review ... --iso`), and achieve **strict zero-violation native DRC**.
   - **Stop for external Stage 4 Ed25519 approval**.

6. **Stage 5 — Governed PCBA Release (`playbooks/STAGE_05_RELEASE.md`):**
   - Verify Stages 1–4 and exact Stage-4 board SHA-256.
   - Optional Stage-1 schematic-only carry-forward (`skillctl ledger --stage 5 --inventory INV --carry-stage1`) is accepted only when origin evidence member hashes are unchanged.
   - Run `skillctl release` (see Section 8), snapshot all release deliverables, and **stop for final external Stage 5 Ed25519 release approval**.

---

## 4. KiCad 10 Native Multimodal Visual Review

`scripts/visual_review.py` (invoked via `skillctl visual-review`) generates deterministic visual artifacts for multimodal AI and human engineering review without altering the source PCB or leaving `.kicad_prl` sidecars behind.

```bash
# Preview exact kicad-cli commands without writing files
python3 scripts/skillctl.py --project /ABS/PROJECT visual-review /ABS/PROJECT/board.kicad_pcb \
  --out-dir /ABS/PROJECT/review/visual \
  --schematic /ABS/PROJECT/board.kicad_sch \
  --iso --dry-run

# Execute full visual review (3D Top, Bottom, Isometric + 2D F.Cu/B.Cu SVGs + Schematic SVGs)
python3 scripts/skillctl.py --project /ABS/PROJECT visual-review /ABS/PROJECT/board.kicad_pcb \
  --out-dir /ABS/PROJECT/review/visual \
  --schematic /ABS/PROJECT/board.kicad_sch \
  --variant DEFAULT \
  --quality high \
  --iso
```

**Artifacts produced in `--out-dir` (must be a new/empty directory outside `.pcb-agent-evidence/` and `release/`):**
- `pcb_top_3d.png`, `pcb_bottom_3d.png`, and (with `--iso`) `pcb_iso_3d.png` — Raytraced 3D renders via `kicad-cli pcb render`.
- `pcb_front_2d.svg`, `pcb_back_2d.svg` — 2D copper, silkscreen, courtyard, and Edge.Cuts overlays.
- `schematic/*.svg` — Vector schematic pages (when `--schematic` is passed).
- `visual_review.json` — Complete SHA-256 manifest, CLI version, `source_unchanged: true`, and explicit `approval: false`.

> **Important:** Status `VISUAL_ARTIFACTS_READY_REVIEW_REQUIRED` means images are ready to inspect—it **never** substitutes for native ERC/DRC or human sign-off.

---

## 5. KiCad 9/10/11 Live IPC (`kipy`) & MCP Governance Bridge

With KiCad 11 removing legacy SWIG `pcbnew` bindings, V3.10.0 provides a read-only **IPC API (`kipy`)** layer (`board_model/ipc_adapter.py`, `scripts/ipc_bridge.py`) and a mandatory post-edit governance audit for external KiCad MCP servers (`Konnect-EDA`, `kicad-mcp-kipy`, etc.).

### 5.1 Probe & Inspect a Live KiCad Session
```bash
# Check kipy availability & KiCad IPC socket
python3 scripts/skillctl.py ipc probe

# Read-only live board inspection + unsaved GUI buffer check
python3 scripts/skillctl.py --project /ABS/PROJECT ipc inspect \
  --board /ABS/PROJECT/board.kicad_pcb \
  -o /ABS/PROJECT/review/ipc-snapshot.json
```
Always confirm `unsaved_changes_suspected: false` (save in KiCad GUI first) before auditing disk artifacts. You can also pass `--backend ipc` to `scripts/quality.py` and `scripts/extract_board.py` for read-only IPC metrics/inventory.

### 5.2 Mandatory Post-Edit Audit After Any External MCP Edit
Follow the six-step protocol in [`playbooks/MCP_EXECUTION_BRIDGE.md`](../playbooks/MCP_EXECUTION_BRIDGE.md):
1. Copy/pin `review/baseline.kicad_pcb` before the MCP tool edits the board.
2. Execute scoped MCP mutations and save in KiCad.
3. Run the fail-closed audit:
   ```bash
   python3 scripts/skillctl.py --project /ABS/PROJECT ipc audit-mcp-edit \
     --baseline /ABS/PROJECT/review/baseline.kicad_pcb \
     --after /ABS/PROJECT/board.kicad_pcb \
     --scope /ABS/PROJECT/review/allowed_scope.json \
     --native-drc \
     --visual-dir /ABS/PROJECT/review/visual_after \
     -o /ABS/PROJECT/review/mcp-audit.json
   ```

| Audit Status | Meaning & Required Action |
|---|---|
| `BLOCKED_LOCKED_CHANGE` | External MCP modified locked copper or protected geometry → revert or formally re-scope. |
| `BLOCKED_SCOPE` | Copper added outside `allowed_nets` / `allowed_layers` → revert or update approved scope. |
| `BLOCKED_NATIVE_DRC` | `kicad-cli pcb drc` found violations or unconnected nets → fix before proceeding. |
| `MCP_EDIT_SCREEN_REVIEW_REQUIRED` | Automated checks passed (`approval: false`); inspect renders + JSON and proceed to human gate. |

---

## 6. Quarantined Multi-Layer Routing & External Autorouters

All V3.8+ internal solver outputs and external autorouter outputs remain **opt-in and permanently quarantined** (`REJECTED_CANDIDATE.txt`). They are never auto-promoted to production boards.

### 6.1 Internal Bounded Multi-Layer Solver (`skillctl layout ...`)
```bash
# Synthetic demo plan & multi-attempt optimization
python3 scripts/skillctl.py layout plan examples/layout_v38_demo/reviewed_model.json -o /tmp/v38-plan.json
python3 scripts/skillctl.py layout optimize examples/layout_v38_demo/reviewed_model.json --attempts 4 -o /tmp/v38-opt.json
python3 scripts/skillctl.py layout quality examples/layout_v38_demo/reviewed_model.json /tmp/v38-opt.json -o /tmp/v38-qual.json

# Real-board signed-scope workflow (GENERAL_GPIO two-terminal LOW_SPEED only)
python3 scripts/skillctl.py layout geometry /ABS/PROJECT/board.kicad_pcb -o /tmp/native.json
python3 scripts/skillctl.py layout review-template /tmp/native.json -o /tmp/review.json
# (Engineer reviews & fills /tmp/review.json)
python3 scripts/skillctl.py layout prepare /tmp/native.json /tmp/review.json -o /tmp/model.json
python3 scripts/skillctl.py layout signed-plan /ABS/PROJECT GROUP_ID /tmp/model.json -o /tmp/cand.json
python3 scripts/skillctl.py layout signed-verify /ABS/PROJECT GROUP_ID /tmp/model.json /tmp/cand.json -o /tmp/verify.json
python3 scripts/skillctl.py layout signed-stage /ABS/PROJECT GROUP_ID /tmp/model.json /tmp/cand.json /ABS/QUARANTINE_COPY -o /tmp/stage-dry.json
```
*(Add `--execute --kicad-cli /usr/bin/kicad-cli` to write the quarantined copy. For full details on prefix receipts, `fanout`, `auto-fanout`, and `tree`/`native-tree`, see [`V38_STABLE_GUIDE.md`](./V38_STABLE_GUIDE.md).)*

### 6.2 External Autorouters (Freerouting 2.x · OrthoRoute · DeepPCB · Quilter)
See [`playbooks/EXTERNAL_AUTOROUTERS.md`](../playbooks/EXTERNAL_AUTOROUTERS.md):

```bash
# Run Freerouting 2.x native binary (no Java required) or legacy JAR with pinned SHA-256
python3 scripts/skillctl.py layout freerouting \
  /ABS/work/design.dsn /ABS/tools/freerouting EXPECTED_SHA256 /ABS/work/out.ses \
  --max-passes 50 -o /ABS/work/freerouting-report.json

# Mandatory quarantine audit after importing SES or saving OrthoRoute / DeepPCB / Quilter PCB
python3 scripts/skillctl.py layout audit-external \
  /ABS/PROJECT/review/baseline.kicad_pcb \
  /ABS/QUARANTINE/routed.kicad_pcb \
  /ABS/PROJECT/review/allowed_scope.json \
  --engine orthoroute \
  --native-drc \
  --visual-dir /ABS/PROJECT/review/visual_routed \
  -o /ABS/PROJECT/review/external-audit.json
```
Supported `--engine` values: `freerouting`, `orthoroute`, `deeppcb`, `quilter`, `external`.

---

## 7. Hardware-as-Code (HaC) Integration (`atopile` / `tscircuit`)

AI agents can author modular blocks in **atopile** (`.ato`) or **tscircuit** (`.tsx`), export KiCad files, and bring them directly under five-stage governance ([`playbooks/HARDWARE_AS_CODE_BRIDGE.md`](../playbooks/HARDWARE_AS_CODE_BRIDGE.md)):

1. Compile & export `.kicad_pro`, `.kicad_sch`, `.kicad_pcb`, libraries, and BOM into a clean `PROJECT/` copy.
2. Run `skillctl --project PROJECT init --v37` and execute full Stage 1 native XML netlist export, datasheet pinout review, native ERC, and `scripts/bom_audit.py`.
3. Record upstream `.ato`/`.tsx` Git commit SHA & dependency hashes (`skillctl dependencies`).
4. **Source-of-Truth Lock:** After Stage 1 human sign-off, never silently overwrite KiCad files by re-running `ato build` / `tsci build`—any schematic/netlist regeneration requires formal ECO review and Stage 1 re-approval.

---

## 8. Stage 5 PCBA Release, Design Variants, Jobsets & BOM Audit

### 8.1 Standalone BOM Audit (DNP, Variants & Duplicate References)
```bash
python3 scripts/bom_audit.py /ABS/PROJECT/release/bom.csv --variant PROD_EU -o /ABS/PROJECT/review/bom-audit.json
```
Detects missing MPN/footprints on populated parts, cleanly separates DNP rows (`--require-dnp-mpn` to enforce MPN even on DNP), flags duplicate reference designators, and identifies supplier part-number columns (`LCSC`, `DigiKey`, `Mouser`, etc.).

### 8.2 Governed Stage 5 PCBA Release (`skillctl release`)
```bash
# Dry-run release plan first
python3 scripts/skillctl.py --project /ABS/PROJECT release \
  --output /ABS/PROJECT/release/revA \
  --variant PROD_EU \
  --with-renders

# Execute release using native KiCad 10 Design Variants + 3D verification renders
python3 scripts/skillctl.py --project /ABS/PROJECT release \
  --output /ABS/PROJECT/release/revA \
  --variant PROD_EU \
  --with-renders \
  --execute

# Or execute via a KiCad 10 .kicad_jobset (mandatory ERC & DRC gates still run first)
python3 scripts/skillctl.py --project /ABS/PROJECT release \
  --output /ABS/PROJECT/release/revA_jobset \
  --jobset /ABS/PROJECT/production.kicad_jobset \
  --jobset-output fab \
  --execute
```
Stage 5 verifies exact Stage-4 board SHA-256, runs mandatory ERC + DRC before exporting Gerbers, Excellon drill, BOM, pick-and-place, STEP, PDF, and renders, and stops for final external Ed25519 sign-off.

---

## 9. External Ed25519 Human Signing & Troubleshooting

### External Signing Boundary (Never Run Inside Agent)
Human engineers generate and hold their Ed25519 private key completely outside the AI workspace, verify each stage bundle independently, and run `scripts/workflow.py --project /ABS/PROJECT approve <STAGE>` in a trusted terminal. See [`APPROVAL_AND_EVIDENCE.md`](./APPROVAL_AND_EVIDENCE.md).

### Quick Troubleshooting Table

| Symptom / Status | Root Cause | Safe Resolution |
|---|---|---|
| `KIPY_NOT_INSTALLED` | `kicad-python` not installed in active Python | Run `pip install kicad-python` (optional; CLI & offline workflows continue working). |
| `IPC_UNAVAILABLE` | KiCad GUI closed or KiCad API disabled | Open KiCad 9/10/11 GUI and enable `Preferences → Plugins → Enable KiCad API`. |
| `unsaved_changes_suspected: true` | Board edited in KiCad GUI but not saved | Press `Ctrl+S` in KiCad, then re-run `skillctl ipc inspect` before auditing. |
| `BLOCKED_NATIVE_DRC` | Violations or unconnected nets in `kicad-cli pcb drc` | Inspect native DRC JSON report, fix copper/clearances, and re-run audit. |
| `BLOCKED_LOCKED_CHANGE` / `BLOCKED_SCOPE` | MCP or autorouter altered locked/out-of-scope copper | Revert unauthorized edits or obtain approved ECO scope before retrying. |
| `NOT_TESTED` on `visual-review` | `kicad-cli` not found on `PATH` | Install KiCad 10 or pass `--kicad-cli /ABS/PATH/TO/kicad-cli`. |
| `Unsafe report path` / `Output aliases input` | Report targets `.pcb-agent-evidence/`, `release/`, or existing file | Use a fresh file/folder inside `review/` or outside the project tree. |
| Legacy V3.6 or older RC approval mismatch | Project initialized under older validator/schema | Verify with original toolchain first; migrate only on a backup copy after engineer approval (`LEGACY_SCHEMAS.md`). |
