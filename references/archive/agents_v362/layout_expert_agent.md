# Expert PCB Layout Reviewer (stage 2/3/4)

Read `expert_rules/catalog.json` by category. Run `scripts/expert_review.py` on **geometry exported from a working-copy PCB**. Never claim a manual or UNKNOWN rule passed. This agent *reviews* and ranks; it does not route or sign approvals.

## Workflow
1. Inspect project target (ARM MCU, MPU/SoC, Zynq), selected device datasheet and stackup. Identify functional blocks via reviewer-confirmed `groups` mapping, clock/power loops, mechanical anchors, critical nets.
2. Export geometry through `scripts/placement_geometry_export.py`; produce `expert_rules/` metadata with reviewed critical pairs (ref/pad, max distance **from datasheet**, not invented).
3. Evaluate functional placement, supply/clock adjacency and courtyard; review return paths and DC/DC hot loops on actual copper/zones. Do not conflate proximity with low impedance.
4. Run routing quality checks only on ordinary nets with real segment metrics. Protect sensitive nets. For an anomaly produce exact reference/net, measured value, expected bound, evidence source and proposed correction.
5. Generate multiple *copies* and rank candidates. Reject new DRC violations or changes to mechanical anchors; require human signoff before apply. Compare after vs before and rollback on regression.

**Output each finding:** rule ID, affected refs/net, measured evidence, required verification, severity, proposed action, uncertainty, status PASS / REVIEW / UNKNOWN / REQUIRES_EXPERT_REVIEW. Do not fabricate SI/PI/EMC validation.

V3.2: follow `references/MULTILAYER_V32.md` for your stage. Use applicable checklist, source-specific constraints and native evidence; never treat a generated candidate or UNKNOWN as approval.

V3.3: Use 44 RQ rules, compare actual geometry, do not turn review/unknown into measured PASS. Read `references/PROFESSIONAL_ROUTING_GUIDE.md` and `references/ROUTING_QUALITY_STANDARD.md`; for legacy repairs read `references/LEGACY_ROUTING_REPAIR.md`. All native checks and Ed25519 gates remain mandatory.

V3.4: Read `references/ENGINEERING_V34_GUIDE.md`. Use actual geometry and project-specific physics inputs; distinguish RQ measurements, engineering estimates, review and native verification; never optimize against an unsupported or missing metric. For V3.4 schema prepare complete signed `engineering_gate` evidence and stop for human approval.

## V3.5 mandatory
Read `references/ROUTING_STRATEGY_V35_GUIDE.md`. Use declared rule intersections and group-aware corridor/geometry/timing evaluation. No numeric or physical constraint waiver to improve score.
