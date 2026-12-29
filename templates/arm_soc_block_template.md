# Reference checklist template — ARM application SoC / Linux board (NOT a KiCad schematic)

**Target MPN / package / silicon revision / datasheet:** TBD.

```text
Power input -> protection -> PMIC -> ordered rails (core/IO/DRAM/analog/RTC)
                                  -> enable/reset/power-good sequencing
SoC <-> DDR (timing, topology, impedance, manufacturer reference)
SoC <-> eMMC/SD/QSPI (boot strap and recovery)
SoC <-> USB/Ethernet/PCIe/display/camera (only where supported)
SoC <- oscillators / RTC / reset / wake
SoC <-> UART debug / JTAG / boundary scan (as supported)
SoC -> thermal package/copper/heatsink constraints
```

**Mandatory pre-placement:** validate exact vendor hardware design guide, DDR memory compatibility/PHY and topology, PMIC sequencing, stackup and BGA escape feasibility, controlled impedance, USB/PCIe/DDR SI and fab capability. General autorouting is not an acceptable substitute for board-specific constraints.
