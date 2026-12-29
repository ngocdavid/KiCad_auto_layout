# Five short phase prompts
1. **Schematic:** Use Skill V2.6 Step 1: exact ARM MPN/datasheet, power/clock/reset/boot/debug, pinmux, BOM, ERC; report evidence, stop for approval.
2. **Placement:** Use Step 2: footprints, mechanics and explicitly labeled functional groups; group power/MCU/clock/memory/analog/interfaces; compare variants; stop for approval.
3. **Routing:** Use Step 3: reviewed stackup/netclasses/EMI profile; protect critical nets, run only eligible low-speed candidate router and KiCad DRC; stop for approval.
4. **Optimization:** Use Step 4: compare routing quality without worsening electrical return paths or DRC; stop for approval.
5. **PCBA:** Use Step 5: current approval hashes, native ERC/DRC, BOM/DNP, Gerbers/drill/PnP/STEP, manufacturing reviews; stop for final signoff.
