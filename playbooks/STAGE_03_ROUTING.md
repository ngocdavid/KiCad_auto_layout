# Stage 3 — Routing

Read `policy/CURRENT_POLICY.md`; roles: `agents/routing_agent.md`.

1. Verify signed Stage 1/2 and preflight. Use headless inventory for review only; native reviewed candidate geometry for eligible routing. Route signed groups in dependency order.
2. Run per-group audit, snapshot and lock; reject new violations, style/constraint conflicts, timing or return-path problems. Specialized interfaces require suitable tool/evidence. Native strict DRC with schematic parity and signed project rules.

## Required evidence
`board`, `drc_report`, `routing_report`, `electrical_review`, `project_rules`, `engineering_gate`

## Tools and technical references
`scripts/extract_board.py`, `scripts/quality.py`, `scripts/geometry_review.py`, `scripts/routing_strategy.py`, `scripts/route.py`, `scripts/apply_routes.py`, `scripts/routing_quality_check.py`, `scripts/engineering_audit.py`, `scripts/native_check.py`, `scripts/project_rules.py`, `scripts/visual_review.py` (`skillctl visual-review` for copper/silk/courtyard inspection)

`references/ARM_ROUTING_RULES.md`, `references/ROUTING_STRATEGY_V35_GUIDE.md`, `references/PROFESSIONAL_ROUTING_GUIDE.md`, `references/ENGINEERING_V34_GUIDE.md`, `references/PERIPHERAL_V36_GUIDE.md`

Run `skillctl preflight --stage 3`; use engineering_gate template matching manifest schema, attach actual evidence, seal beside members, record required files with workflow. Only human signs using trusted shell; check stage before next. Missing inputs, unsupported/unknown applicable checks, or changed locks block.
