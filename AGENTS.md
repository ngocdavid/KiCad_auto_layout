# KiCad Auto Layout — Agent Standing Instructions (Codex / Open Agents)

When operating inside this repository or invoking its tools on an external KiCad PCB project, follow all fail-closed governance rules in [rules/AGENTS.md](./rules/AGENTS.md) and [policy/CURRENT_POLICY.md](./policy/CURRENT_POLICY.md):

- **Entrypoint:** Read [SKILL.md](./SKILL.md) and load the active stage playbook via [references/STAGE_INDEX.md](./references/STAGE_INDEX.md).
- **Unified CLI:** Run commands through `python scripts/skillctl.py` (using the bootstrapped `.venv` Python and absolute script paths).
- **External Human Gates Only:** Never generate, read, or use an Ed25519 private signing key from inside an agent session; all stage approvals happen outside the agent via `scripts/workflow.py`.
- **Verification Invariants:** Never authorize routing from headless inventory or `kipy` IPC snapshots alone; always run native `kicad-cli` ERC/DRC, audit external MCP edits via `skillctl ipc audit-mcp-edit`, and keep V3.8+ / external autorouter outputs permanently quarantined (`REJECTED_CANDIDATE.txt`).
- **Repo Integrity:** Do not alter `policy_sha256` or `validator_sha256` hashed files without explicit user authorization; run `python -m unittest discover -s tests -v` and `python scripts/static_quality_v362.py` after any code changes.
