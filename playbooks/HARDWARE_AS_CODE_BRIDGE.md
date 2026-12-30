# Hardware-as-Code Bridge (`atopile` / `tscircuit` → KiCad) (V3.10.0)

Read `policy/CURRENT_POLICY.md` first. Modern AI agents often author modular circuits more reliably in code (**atopile** in Python-like `.ato` syntax, or **tscircuit** in React/TypeScript) than by editing raw `.kicad_sch` S-expressions directly. Use this optional front-end bridge to compile code-defined circuits into KiCad and bring them under this plugin's **five-stage Ed25519 governance and PCBA release controls**.

## Core Boundary
- Code compilation passing (`ato build` / `tsci build`) is **never** electrical sign-off, datasheet pinout proof, or KiCad ERC/DRC approval.
- Treat generated footprints, pin mappings, and netlists as **unverified inputs** until independently verified against exact component datasheets, native KiCad netlist export, and human review.

## 1. Stage 1 — Code Authoring & KiCad Export (Schematic / Netlist Governance)
1. Author modular circuit blocks in `atopile` or `tscircuit` under Git version control with explicit exact MPNs, voltage ratings, tolerances, and interface constraints.
2. Build and export the KiCad project (`.kicad_pro`, `.kicad_sch`, `.kicad_pcb`, libraries, BOM) into a clean project copy directory (`PROJECT/`).
3. Initialize governed tracking on the exported KiCad project:
   ```bash
   python scripts/skillctl.py --project PROJECT init --v37
   python scripts/skillctl.py --project PROJECT context --stage 1
   ```
4. Run mandatory native Stage 1 verification on the exported KiCad files (do not rely on upstream code-tool summaries alone):
   - Export native XML netlist via `scripts/native_netlist_export.py` and verify every IC pinout/net against official datasheets.
   - Run `scripts/native_check.py --kind ERC` and `scripts/bom_audit.py` (confirm MPN, DNP/Variants, duplicate refs).
   - Run peripheral inventory, pinmux, power-budget, and schematic topology audits (`STAGE_01_SCHEMATIC.md`).
   - Record immutable Stage 1 evidence (including Git commit SHA / dependency hashes of the `.ato` or `.tsx` source via `skillctl dependencies`) and **stop for external human Stage 1 Ed25519 sign-off**.

## 2. Stages 2–4 — Layout, Routing, Visual & DRC Verification
1. Follow `STAGE_02_PLACEMENT.md`, `STAGE_03_ROUTING.md`, and `STAGE_04_OPTIMIZATION.md` on the KiCad `.kicad_pcb`.
2. If layout/routing uses an external KiCad MCP server or external autorouter (`Freerouting 2.x`, `OrthoRoute`, `DeepPCB`, `Quilter`), apply `playbooks/MCP_EXECUTION_BRIDGE.md` or `playbooks/EXTERNAL_AUTOROUTERS.md`.
3. Run `skillctl visual-review` (`kicad-cli pcb render` + SVG) to inspect generated footprints, pin-1 markers, silkscreen orientation, and mechanical clearances visually alongside strict native `kicad-cli pcb drc --schematic-parity`.
4. **Source-of-Truth Rule after Stage 1 sign-off:** Never silently overwrite `PROJECT/*.kicad_sch` or libraries by re-running `ato build` / `tsci build` after Stage 1 approval—any schematic or netlist regeneration changes `source_tree` SHA-256 and requires formal ECO review (`DESIGN_REPAIR.md`) and re-approval from Stage 1.

## 3. Stage 5 — Governed PCBA Release
Run `skillctl --project PROJECT release --output release/pkg [--variant VAR] [--jobset FILE.kicad_jobset] [--with-renders] --execute`, verify all 457 criteria & 25 conflicts, snapshot all release members, and stop for final external human Ed25519 release sign-off.
