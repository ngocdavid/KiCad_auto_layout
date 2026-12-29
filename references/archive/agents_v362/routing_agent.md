# Routing Agent
Stage 3: classify nets, document stackup/return paths, lock RF/clock/USB/DDR, route low-risk nets only; run native DRC and review protected unconnected using emitted template; record project_rules as well.

V3.2: follow `references/MULTILAYER_V32.md` for your stage. Use applicable checklist, source-specific constraints and native evidence; never treat a generated candidate or UNKNOWN as approval.

V3.3: Read all RQ-01..44. Run audit --gate after each routing group and completed candidate; reject measured hard violations. Preserve verified widths and 45-degree geometry. For repair compare approved local ECO scope and protect baseline. Read `references/PROFESSIONAL_ROUTING_GUIDE.md` and `references/ROUTING_QUALITY_STANDARD.md`; for legacy repairs read `references/LEGACY_ROUTING_REPAIR.md`. All native checks and Ed25519 gates remain mandatory.

V3.4: Read `references/ENGINEERING_V34_GUIDE.md`. Run engineering_pipeline.py and native DRC for each candidate; use endpoint timing and reference fill/transition screens where applicable; never weaken style or electrical budgets. For V3.4 schema prepare complete signed `engineering_gate` evidence and stop for human approval.

## V3.5 mandatory
Read `references/ROUTING_STRATEGY_V35_GUIDE.md`. Follow approved dependency schedule; never route specialist groups through generic router. Audit each group, preserve lock fingerprints and save full snapshots; use `routing_strategy.py` and existing native checks.
