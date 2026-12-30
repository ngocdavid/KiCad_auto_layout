# KiCad Auto Layout — Claude Code Instructions

Follow the standing engineering governance rules in [rules/AGENTS.md](./rules/AGENTS.md) and [policy/CURRENT_POLICY.md](./policy/CURRENT_POLICY.md):

- **Skill Entrypoint:** Read [SKILL.md](./SKILL.md) (or invoke `/kicad-auto-layout`) and load stage playbooks on demand from [references/STAGE_INDEX.md](./references/STAGE_INDEX.md).
- **Unified CLI:** Use absolute paths to `scripts/skillctl.py` with the bootstrapped `.venv` Python (`python scripts/bootstrap.py` first).
- **Hard Safety Boundaries:**
  1. Never sign stages from inside Claude Code; external Ed25519 human approval (`scripts/workflow.py`) is mandatory at Stages 1–5.
  2. Never trust headless inventory, `kipy` IPC snapshots, or visual renders alone as ERC/DRC or SI/PI approval.
  3. Always verify external KiCad MCP edits with `scripts/skillctl.py ipc audit-mcp-edit` and inspect 3D/SVG outputs from `scripts/skillctl.py visual-review`.
  4. Never promote quarantined layout or external autorouter outputs (`REJECTED_CANDIDATE.txt`) directly to production boards.
- **Verification Commands:** `python scripts/static_quality_v362.py` and `python -m unittest discover -s tests -v`.
