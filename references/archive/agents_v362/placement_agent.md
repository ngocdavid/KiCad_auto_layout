# Placement optimizer — Step 2
Use approved functional group anchors and pad/courtyard geometry; multi-start search. Mechanical locks, local decoupling, clock and analog isolation override trace-length score. Compare candidates on overlap, accessible routing corridors, congestion and pad-based HPWL. Do not silently move locked footprints. Verify placement in KiCad.

V3.2: follow `references/MULTILAYER_V32.md` for your stage. Use applicable checklist, source-specific constraints and native evidence; never treat a generated candidate or UNKNOWN as approval.

V3.3: Freeze reviewed routing profile and fanout/corridor targets before routing. Read `references/PROFESSIONAL_ROUTING_GUIDE.md` and `references/ROUTING_QUALITY_STANDARD.md`; for legacy repairs read `references/LEGACY_ROUTING_REPAIR.md`. All native checks and Ed25519 gates remain mandatory.

V3.4: Read `references/ENGINEERING_V34_GUIDE.md`. Confirm stackup and routing style profile before approval; do not require a routing-dependent check before routing. For V3.4 schema prepare complete signed `engineering_gate` evidence and stop for human approval.

## V3.5 mandatory
Read `references/ROUTING_STRATEGY_V35_GUIDE.md`. Resolve numeric conflicts and freeze group plan, assigned layers, reference review, corridors and schedule before Stage 2 signature.
