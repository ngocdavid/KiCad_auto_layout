---
name: kicad-auto-layout
description: AI-assisted embedded PCB design, routing, review, repair and governed PCBA release with KiCad (.kicad_sch, .kicad_pcb), STM32, Zynq, MCU/SoC, ERC/DRC, EMI/EMC, SI/PI, stackup, Gerber, BOM and assembly. Five stages, 457 criteria, native checks and human approval.
---
# KiCad Auto Layout V3.8.0 Stable

**V3.8.0 Stable — qualified scope only.** Based on the supplied RC4 native qualification report (Ubuntu 24.04, KiCad 10.0.8). All executable Python and JSON are unchanged from RC4. Production approval remains the V3.7 signed five-stage schema with the RC4 validator identity. V3.8 layout candidates remain opt-in and permanently quarantined; no automatic promotion. Read `references/V38_STABLE_GUIDE.md` for current commands, scope and migration. Historical RC guides are subordinate to current policy.

Read `policy/CURRENT_POLICY.md` first. Select DESIGN, REVIEW or REPAIR; run `scripts/skillctl.py --project PROJECT status` and `doctor`. Read the current stage playbook from `references/STAGE_INDEX.md` and its relevant technical sources. Context output is a checklist, not a substitute for rules. Use absolute script paths.

For new V3.7 projects on a copy, use `init --v37` and `engineering_gate.py template --v37`; existing V3.6 approvals remain on their original schema. Keep `PCB_AGENT_REQUIRE_V37=1` in a trusted launcher for V3.7. Do not automatically migrate. V3.7.0 enables KiCad 10 candidate compilation based on the supplied RC4 native qualification report for 10.0.8; repeat native verification on the actual project. Native qualification was reported for RC4; rerun on the installed toolchain and actual project.

Workflow: Stage 1 schematic → Stage 2 placement and plan → Stage 3 group routing → Stage 4 optimization/regression → Stage 5 PCBA. Stop at every human gate. For review/repair, use the corresponding playbook; never auto-approve, silently change scope or write protected files. Headless inventory is not a native connectivity or routing model. All technical rules, native verification and existing safeguards still apply. See `references/HUONG_DAN_V3.7_VI.md` for commands and limits.

For native compiler qualification run `scripts/native_release_v37.py` and read `references/V37_STABLE_RELEASE.md`. Target 10 is enabled for candidate generation; all 26 controls must be rerun on the installed toolchain. Verify old V3.7 approvals using their original trusted package before explicit reapproval on a copy; validator identity changed at RC4, not at the V3.8.0 promotion.
