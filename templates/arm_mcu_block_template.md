# Reference checklist template — Cortex-M microcontroller board (NOT a KiCad schematic)

**Target orderable MPN:** TBD (must resolve). **Package:** TBD. **Datasheet/revision:** TBD. **Reference design revision:** TBD.

```text
Power input -> protection -> regulator(s) -> MCU rails -> peripherals
                                      |-> analog rail/filter / VREF (only when applicable)
MCU <- clock source (internal/external, vendor-dependent)
MCU <- reset / boot straps -> recovery interface
MCU <-> SWD/JTAG + test points
MCU <-> NVM/flash (if required)
MCU <-> UART / SPI / I2C / CAN / USB / Ethernet (only if supported)
External connectors -> ESD / level shift / termination -> MCU
```

Fill `templates/embedded_design_manifest.template.json`. Every actual regulator capacitor, crystal load capacitor, decoupler and pull-up/down value requires calculation or verified reference design; no generic value is asserted by this template.

**Review:** Exact package pad table, net names and power pins, reset+boot truth table, pinmux/alternate-function matrix, debug reflash route, BOM, ERC, optional firmware pin assignment crosscheck.
