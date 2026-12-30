# Stage 2 — Placement

Read `policy/CURRENT_POLICY.md`; roles: `agents/functional_placement_agent.md`.

1. Verify footprints, mechanical anchors, courtyard, power/RF/clock/PHY/connector placement and return path; no unverified courtyard may drive optimization.
2. Freeze exact stackup, group/class/layer/region constraints, width/via palette, corridor, schedule and dependencies; resolve conflicts. Review physical IF budgets.

## Required evidence
`board`, `footprint_review`, `mechanical_review`, `placement_report`, `engineering_gate`

## Tools and technical references
`scripts/placement_geometry_export.py`, `scripts/placement_courtyard.py`, `scripts/expert_review.py`, `scripts/expert_rank.py`, `scripts/routing_style_extract.py`, `scripts/routing_strategy.py`, `scripts/constraint_compile.py`, `scripts/visual_review.py` (`skillctl visual-review` for top/bottom PNG + SVG placement checks)

`references/FUNCTIONAL_PLACEMENT.md`, `references/EXPERT_LAYOUT_GUIDE.md`, `references/ROUTING_STRATEGY_V35_GUIDE.md`, `references/PROFESSIONAL_ROUTING_GUIDE.md`

Run `skillctl preflight --stage 2`; use engineering_gate template matching manifest schema, attach actual evidence, seal beside members, record required files with workflow. Only human signs using trusted shell; check stage before next. Missing inputs, unsupported/unknown applicable checks, or changed locks block.
