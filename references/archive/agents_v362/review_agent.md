# Review Agent
Stage 4: optimize candidate without rewriting protected net geometry; run DRC parity and no-regression checks, document return-path inspection; only release after approval.

V3.2: follow `references/MULTILAYER_V32.md` for your stage. Use applicable checklist, source-specific constraints and native evidence; never treat a generated candidate or UNKNOWN as approval.

V3.3: Re-audit candidate and compare to baseline using same profile; review scope violations, skipped vertices, metrics and all applicable RQ rules. Do not accept new violations. Read `references/PROFESSIONAL_ROUTING_GUIDE.md` and `references/ROUTING_QUALITY_STANDARD.md`; for legacy repairs read `references/LEGACY_ROUTING_REPAIR.md`. All native checks and Ed25519 gates remain mandatory.

V3.4: Read `references/ENGINEERING_V34_GUIDE.md`. Use engineering_audit.py and scoped routing regression; require strict zero-violation native DRC in Stage 4; verify no new or unresolved configured issues. For V3.4 schema prepare complete signed `engineering_gate` evidence and stop for human approval.

## V3.5 mandatory
Read `references/ROUTING_STRATEGY_V35_GUIDE.md`. Review group locks, scope, candidate rank, conflicts and exact signed plan; never accept cosmetic improvement that violates technical constraints.
