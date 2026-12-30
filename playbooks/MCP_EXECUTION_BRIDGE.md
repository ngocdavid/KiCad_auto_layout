# MCP Execution Bridge — Governance Layer Protocol (V3.10.0)

Read `policy/CURRENT_POLICY.md` first. External KiCad MCP servers (`Konnect-EDA` / `KiCAD-MCP-Server`, `kicad-mcp-kipy`, `NiRuLabs kicad-mcp-server`, or the Antigravity `CAD and Simulation` plugin) act strictly as an **execution and visualization layer**. They **never** replace this plugin's five-stage Ed25519 approval gates, 457 technical criteria, or native KiCad ERC/DRC.

## 1. Prerequisites
1. Work only on a backed-up project copy (never mutate signed snapshots, `.pcb-agent-evidence/`, or protected original boards).
2. Enable KiCad's IPC API server (`Preferences → Plugins → Enable KiCad API`) when using live KiCad 9/10/11 sessions.
3. Optional Python IPC client: `pip install kicad-python` (or `pip install -e .[ipc]` metadata reference).
4. Verify connectivity before starting:
   ```bash
   python scripts/skillctl.py doctor
   python scripts/skillctl.py ipc probe
   ```

## 2. Six-Step Governed MCP Edit Protocol

1. **Pin the Baseline (Before MCP Edits):**
   Verify current stage status (`skillctl --project PROJECT status`) and copy/hash the baseline `.kicad_pcb` (e.g., `review/baseline.kicad_pcb`).
2. **Inspect Live KiCad Identity (Optional Live Session):**
   ```bash
   python scripts/skillctl.py --project PROJECT ipc inspect --board PROJECT/board.kicad_pcb -o review/ipc-before.json
   ```
   Confirm `open_board` matches the exact working-copy board and `unsaved_changes_suspected` is `false`.
3. **Execute Scoped Edits via External MCP Server:**
   Instruct the MCP server to edit only within the authorized stage/group/ECO scope (e.g., footprint placement, Push & Shove routing, silkscreen adjustment). Keep locked objects and unrelated nets untouched.
4. **Save in KiCad & Verify Disk Sync:**
   Save the modified `.kicad_pcb` to disk, then re-run `skillctl ipc inspect --board PROJECT/board.kicad_pcb` to confirm `unsaved_changes_suspected: false`.
5. **Run Mandatory Post-Edit Governance Audit (Fail-Closed):**
   ```bash
   python scripts/skillctl.py --project PROJECT ipc audit-mcp-edit \
     --baseline review/baseline.kicad_pcb \
     --after PROJECT/board.kicad_pcb \
     --scope review/allowed_scope.json \
     --native-drc \
     --visual-dir review/visual_after \
     -o review/mcp-audit.json
   ```
   - `BLOCKED_LOCKED_CHANGE`: MCP modified locked copper or protected geometry → revert or re-scope.
   - `BLOCKED_SCOPE`: MCP added copper outside `allowed_nets` / `allowed_layers` → revert or re-scope.
   - `BLOCKED_NATIVE_DRC`: native `kicad-cli pcb drc` reported violations or unconnected items → fix before continuing.
   - `MCP_EDIT_SCREEN_REVIEW_REQUIRED`: screen passed; inspect `review/visual_after/pcb_*.png` and `review/mcp-audit.json` alongside stage criteria.
6. **Record Evidence & Stop for Human Sign-Off:**
   Record verified artifacts through `scripts/workflow.py` and stop for external Ed25519 human approval. Never claim an MCP tool success message is design approval.
