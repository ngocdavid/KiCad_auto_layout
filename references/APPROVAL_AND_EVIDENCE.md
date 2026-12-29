# Approval + evidence (v2.9)

- Initialize `workflow.py --project PROJECT init`; record required evidence in each stage.
- Human generates Ed25519 keypair outside the agent's write scope, sets `PCB_AGENT_PUBLIC_KEY_FILE` for both agent and trusted approval shell. `approve N --reviewer ... --note ... --private-key KEY` requires interactive TTY. Private key must be outside PROJECT; never share with agent.
- Signed approval binds stage number, evidence snapshot digest, schematic/library tree digest, reviewer, note and UTC timestamp. `record/status/check/release` verify with externally pinned public key. If no public key is available, stages remain OPEN (fail-closed).
- Keep public trust anchor **outside the agent-writable project and skill folder**. A public key replaced by an attacker does not provide authenticity; neither does a modified verifier.
- Stage 1 pins `.kicad_sch`, `.kicad_sym`, `.kicad_mod`, `sym-lib-table`, `fp-lib-table`. Stage 3 requires **one** `project_rules` JSON listing **all** project `.kicad_pro` and `.kicad_dru` at the root. Generate with `scripts/project_rules.py` and record. If these change, re-record/reapprove stage 3 and dependent later stages.
- `erc_report` / `drc_report` must come with raw KiCad JSON and matching SHA-256 input. The verifier recalculates violations, unconnected nets and baseline differences from raw reports. ERC supports nested `sheets[].violations`; DRC includes `schematic_parity`.
- Review evidence must include schema, reviewer, source, nonempty items and file path+SHA256 per item. Placement/return-path reports also require matching board SHA256. Create using `scripts/review_evidence.py` (source paths in CSV must refer to actual files).
- BOM is nonempty CSV (Reference/Value/Footprint). Component, mechanical, footprint, routing and comparison review reports are structured `kind-1` JSON with `status`, `reviewer`, `findings[]`. Release requires valid nonempty ZIP archives and `release_manifest.json` with per-file hashes.
- An agent-written JSON or raw KiCad report does **not** independently prove a human reviewed a design or KiCad produced the file. Verify on trusted KiCad for production.
