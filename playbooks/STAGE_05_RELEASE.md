# Stage 5 — Release

Read `policy/CURRENT_POLICY.md`; roles: `agents/manufacturing_agent.md`.

1. Verify all earlier approvals and exact Stage 4 PCB. DFM/DFA/DFT, test access and actual source-specific compliance.
2. Complete all 321 base criteria, 25 conflict dispositions, every applicable IF criterion and bound. Carry only eligible signed Stage 1 references after validation; no physical check carried. Export packages, manifest, snapshot every member, human Stage 5 signature.

## Required evidence
`release_manifest`, `fab_package`, `assembly_package`, `engineering_gate`

## Tools and technical references
`scripts/pcba_release.py` (supports KiCad 10 `--variant`, `--jobset`, `--with-renders`), `scripts/bom_audit.py` (DNP/variant-aware), `scripts/native_check.py`, `scripts/routing_quality_check.py`, `scripts/engineering_audit.py`

`references/APPROVAL_AND_EVIDENCE.md`, `references/REPORT_SCHEMAS.md`, `references/COMMAND_REFERENCE.md`

Run `skillctl preflight --stage 5`; use engineering_gate template matching manifest schema, attach actual evidence, seal beside members, record required files with workflow. Only human signs using trusted shell; check stage before next. Missing inputs, unsupported/unknown applicable checks, or changed locks block.
