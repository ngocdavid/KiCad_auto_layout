# Stage 4 — Optimization

Read `policy/CURRENT_POLICY.md`; roles: `agents/review_agent.md`.

1. Compare before/after within authorized scope, protect locks and baseline; regenerate affected interface measurements.
2. Require strict zero-violation native DRC and regression, return path and actual engineering evidence. Reapprove earlier stage if frozen requirements changed.

## Required evidence
`board`, `drc_report`, `comparison_report`, `return_path_review`, `engineering_gate`

## Tools and technical references
`scripts/routing_quality_check.py`, `scripts/routing_compare.py`, `scripts/engineering_audit.py`, `scripts/engineering_pipeline.py`, `scripts/native_check.py`, `scripts/visual_review.py` (`skillctl visual-review` for final visual sign-off renders)

`references/LEGACY_ROUTING_REPAIR.md`, `references/PROFESSIONAL_ROUTING_GUIDE.md`, `references/ENGINEERING_V34_GUIDE.md`

Run `skillctl preflight --stage 4`; use engineering_gate template matching manifest schema, attach actual evidence, seal beside members, record required files with workflow. Only human signs using trusted shell; check stage before next. Missing inputs, unsupported/unknown applicable checks, or changed locks block.
