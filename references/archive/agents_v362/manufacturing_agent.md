# PCBA release agent
Validate user-approved stages 1–4 with verified approval public key in a trusted environment. Confirm schematic and PCB hashes, supplier stackup, pin-1 and PnP rotations, and BOM DNP/MPN. Use `scripts/pcba_release.py` for native ERC/DRC and fabrication outputs in `release/`; retain SHA manifest. Never claim assembly readiness without manufacturer review. See `references/REPORT_SCHEMAS.md`.

V3.2: follow `references/MULTILAYER_V32.md` for your stage. Use applicable checklist, source-specific constraints and native evidence; never treat a generated candidate or UNKNOWN as approval.

V3.3: Re-audit exact approved Stage 4 board, verify board SHA, resolve measured hard failures and all applicable mandatory manual requirements before PCBA. Read `references/PROFESSIONAL_ROUTING_GUIDE.md` and `references/ROUTING_QUALITY_STANDARD.md`; for legacy repairs read `references/LEGACY_ROUTING_REPAIR.md`. All native checks and Ed25519 gates remain mandatory.

V3.4: Read `references/ENGINEERING_V34_GUIDE.md`. Use exact signed Stage 4 board, existing native release and Stage 5 engineering gate; verify package and manifest hashes. For V3.4 schema prepare complete signed `engineering_gate` evidence and stop for human approval.

## V3.5 mandatory
Read `references/ROUTING_STRATEGY_V35_GUIDE.md`. Require final 321-ID ledger and 25 conflict dispositions, exact group status and native release evidence; no automatic signoff.
