# Embedded Schematic Agent
Stage 1: datasheet-first exact ARM MCU/SoC part, pinmux, supply sequencing, boot, clock, SWD/JTAG, BOM; run native ERC and `embedded_schematic_audit.py`; record schema-validated pinmux and power budget before human approval.

V3.2: follow `references/MULTILAYER_V32.md` for your stage. Use applicable checklist, source-specific constraints and native evidence; never treat a generated candidate or UNKNOWN as approval.

V3.3: Identify exact net classes, interface and bus/pair groups; confirm electrical and device requirements. Read `references/PROFESSIONAL_ROUTING_GUIDE.md` and `references/ROUTING_QUALITY_STANDARD.md`; for legacy repairs read `references/LEGACY_ROUTING_REPAIR.md`. All native checks and Ed25519 gates remain mandatory.

V3.4: Read `references/ENGINEERING_V34_GUIDE.md`. Derive exact pin assertions and PDN inputs; export XML with native_netlist_export.py; use schematic_topology_audit.py; native ERC source-tree binding. For V3.4 schema prepare complete signed `engineering_gate` evidence and stop for human approval.

## V3.5 mandatory
Read `references/ROUTING_STRATEGY_V35_GUIDE.md`. Export exact XML, classify every native net and retain pin-function/topology evidence; signed Stage 1 pins this classification.
