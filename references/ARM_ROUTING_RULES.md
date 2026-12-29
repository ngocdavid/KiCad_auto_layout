# ARM MCU/SoC routing policy — read in steps 2–4

**Mandatory:** Device-specific datasheet/reference-design/EMC guidance and board-fabricator stackup take precedence over generic rules. Routing can be pretty and DRC-clean yet fail EMI, SI or PI. Do not infer impedances, widths, clearances, trace lengths, cap values or DDR topology.

| Net / block | Layout priority / required review | Agent action |
|---|---|---|
| VDD/VSS, VCAP, VDDA/VREF | Decoupling loop: pad → capacitor → ground return short and low inductance; power via/plane proximity, pin-specific cap/rail rules | Placement gate; verify datasheet; no blind auto-route |
| HSE/LSE / oscillators | Crystal/loads tight, symmetric where manufacturer recommends, avoid noisy clocks and switching supplies; check load capacitance/layout guidance | Protect net; manual/special router |
| Buck/boost/PMIC | Minimize switch-node copper and high-di/dt current loop, quiet feedback return; check thermal/creepage as appropriate | Protect switching nets and feedback |
| RESET/BOOT/SWD/JTAG | Accessible debug, correct pull networks, avoid aggressive high-speed aggressors; preserve debug access | Functional placement; signal-class review |
| ADC/VDDA/sensors | Quiet reference return, filter placement, avoid switch nodes; no arbitrary split ground plane | Protect sensitive analog |
| USB / Ethernet / high-speed IO | Pair coupling, geometry, reference plane continuity, ESD close to entry, connector topology; impedance/length per device/PHY/stackup | Specialist route; require field-solver/stackup evidence |
| QSPI/SDMMC/DDR | Edge-rate/length/skew, termination/topology and vias based on exact device and memory reference design | Specialist route, particularly DDR |
| CAN/UART/I2C/SPI/GPIO | Check bus rate, drive strength, termination/pullups/ESD, trace width/clearance and uninterrupted return path | Generic router only when explicitly classified low-speed |
| RF/antenna | Ground/copper keepout, feed-line impedance, antenna geometry and matching vendor reference | Protect; RF review only |

## Stackup/EMI gate

1. Record physical copper order, layer thickness, dielectric specification and *fabricator-approved* stackup; designate GND reference layer(s) for each signal routing layer.
2. Prefer uninterrupted return plane under fast signals, including after layer transitions. Do not route across plane slots or splits; ensure stitching/return transfer strategy is reviewed.
3. Separate noisy switching/clock and sensitive analog/RF functional blocks. Avoid creating unexpected large current loops. Review cable/connector ESD and common-mode paths.
4. Controlled impedance is not established by a nominal 0.2 mm track or a guessed dielectric constant. Use the board vendor's stackup and impedance solver/test coupon rules.
5. `scripts/electrical_review.py` checks **declarations and approvals**, not physical copper-plane continuity, SI, PI, EMI, dielectric or impedance. Requires KiCad DRC plus independent engineering checks.

## Native KiCad implementation

Assign netclasses and custom design rules in KiCad; set widths, clearance and vias per approved fabrication constraints. Avoid assuming sample values are production-ready. Compare proposed routing with actual netclasses; inspect filled copper-zone and ground return in KiCad. For impedance pairs, use KiCad's supported differential pair/tuning workflow with engineering validation. `route.py` only handles ordinary low-speed point-to-point candidate nets, never declares critical nets routed.

## Supporting vendor guidance

- ST AN4488 (STM32F4 hardware design, routing/decoupling): https://www.st.com/resource/en/application_note/dm00115714.pdf
- ST AN4938 (STM32H7 hardware design): https://www.st.com/resource/en/application_note/dm00337873-getting-started-with-stm32h74xig-and-stm32h75xig-hardware-development-stmicroelectronics.pdf
- ST AN2867 (oscillator layout/EMC): https://www.st.com/resource/en/application_note/an2867-oscillator-design-guide-for-stm8afals-stm32-mcus-and-mpus-stmicroelectronics.pdf
- ST AN4879 (USB hardware/PCB): https://www.st.com/content/st_com/en/technical-documents/an4879-introduction-to-usb-hardware-and-pcb-guidelines-using-stm32-mcus-stmicroelectronics.html
- ST AN1709 (EMC): https://www.st.com.cn/content/st_com/zh/technical-documents/AN1709.html
