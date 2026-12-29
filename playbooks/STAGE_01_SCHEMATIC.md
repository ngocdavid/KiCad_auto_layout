# Stage 1 — Schematic

Read `policy/CURRENT_POLICY.md`; roles: `agents/embedded_schematic_agent.md`.

1. Identify exact part, package, source, pinmux, interface intent, power and reset; check actual native XML and pin/net inventory.
2. Check schematic topology, ERC, BOM, power budgets, native source-tree provenance. Review IF verification and planning rows.

## Required evidence
`schematic`, `bom`, `erc_report`, `component_review`, `schematic_audit`, `pinmux`, `power_budget`, `engineering_gate`

## Tools and technical references
`scripts/native_netlist_export.py`, `scripts/embedded_schematic_audit.py`, `scripts/schematic_topology_audit.py`, `scripts/peripheral.py`, `scripts/peripheral_pinmux.py`, `scripts/peripheral_calculators.py`, `scripts/native_check.py`, `scripts/highspeed_classifier.py`

`references/ARM_EMBEDDED_SCHEMATIC_GUIDE.md`, `references/PERIPHERAL_V36_GUIDE.md`, `references/ENGINEERING_V34_GUIDE.md`

Run `skillctl preflight --stage 1`; use engineering_gate template matching manifest schema, attach actual evidence, seal beside members, record required files with workflow. Only human signs using trusted shell; check stage before next. Missing inputs, unsupported/unknown applicable checks, or changed locks block.
