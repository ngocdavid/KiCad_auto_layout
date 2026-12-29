# Zynq / AMD adaptive SoC design review (datasheet-dependent)

- Exact device/temperature grade/package, official schematic checklist and reference board revision: **TBD**
- PS domains: rails, power sequencing, power-good, reset, voltage tolerances: **TBD**
- PS DDR: compatible type/topology, VREF/VTT/termination, byte lanes, length rules, placement and SI simulation: **TBD**
- MIO/EMIO: pinmux, boot straps, peripheral IO supply, JTAG and debug: **TBD**
- PL banks: VCCO/VREF per bank, IO standards, bank conflicts, configuration interface, dedicated clock pins: **TBD**
- Clocks: jitter, oscillator supply/grounding, PLL inputs, reference topology: **TBD**
- Thermal/current: regulator transient, decoupling, power budget and thermal design: **TBD**
- Stackup: controlled impedance, return planes and layer change return vias; fab confirmation: **TBD**
- Do not autoroute DDR/serdes/clock or impedance-critical nets with the generic A* engine.
- Gate outcome: BLOCKED until exact part-specific vendor guides, pinouts and stackup are reviewed.
