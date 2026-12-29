# V3 expert PCB layout guide (load for stages 2–4 only)

**Priority:** electrical safety / datasheet/EMI/stackup / manufacturing **above** cosmetic neatness. A rule that can't be measured from geometry or KiCad reports remains `REQUIRES_EXPERT_REVIEW`.

## Functional floorplan (stage 2)
- Mark fixed board edges, mounting holes, connectors, RF keepout, controls.
- Group MCU, its local decoupling, HSE/LSE+load caps, boot/reset, debug, external memory; group power entry, protection, buck and analog/ESD separately.
- Place the most constrained groups first: RF/antenna, switching power loop, MCU clock, interface/ESD. Place generic resistor networks afterwards.
- Pad orientation and routing escape matter more than aligning packages on a grid. Do not place a capacitor near the right *component* but far from its VDD *pad*.
- Avoid heuristically assigning supply group by reference prefixes; require netlist + review of rail membership.

## Routing (stages 3–4)
- Preserve a continuous reference plane wherever needed, inspect splits, zone fill and layer transitions. No simple distance score can verify return-current continuity.
- Control hot loops: input cap → switch device → local return. Keep switch node and its coupling away from crystal, ADC, feedback, reset and analog reference.
- For low-speed nets, minimize detour, unnecessary bends/vias; never shorten by bypassing routing/DRC rules.
- Route DDR, USB, LVDS, Ethernet, RF, clock and analog critical nets using interface-specific constraints; do not apply generic A* to such nets.
- Check clearance, copper-to-edge, solder mask, via structures and timing with native KiCad DRC / specialized tools.

## Approved rule evidence
- Numerical thresholds must cite relevant board-specific docs; absent numeric thresholds must stay UNKNOWN, not be invented.
- Quantitative quality metrics are **soft goals** and don't override net class, copper stackup or SI/PI requirements.
- Stage approvals remain in V2.9 Ed25519 workflow; `expert_review.py` is advisory and cannot itself satisfy native ERC/DRC gates.
