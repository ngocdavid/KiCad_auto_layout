---
name: kicad-auto-layout
description: >-
  Use for governed embedded PCB design, multimodal visual inspection, routing,
  review, ECO repair, and PCBA release with KiCad 8/9/10 (.kicad_sch, .kicad_pcb,
  .kicad_pro, .kicad_jobset). Covers MCU/SoC/STM32/Zynq, 457 design criteria,
  25 conflict groups, native ERC/DRC, Design Variants, Jobsets, and five-stage
  human Ed25519 approval gates.
---

# KiCad Auto Layout (Plugin Skill Entrypoint)

This cross-platform plugin entrypoint (Antigravity & Claude Code) delegates directly to the root skill guide,
policy, playbooks, and CLI scripts bundled in this repository:

1. Read [../../SKILL.md](../../SKILL.md) for the command summary and safety invariants.
2. Read [../../policy/CURRENT_POLICY.md](../../policy/CURRENT_POLICY.md) and the active stage playbook from [../../references/STAGE_INDEX.md](../../references/STAGE_INDEX.md).
3. Run all commands via [../../scripts/skillctl.py](../../scripts/skillctl.py) using absolute paths.
4. For optional live KiCad MCP pairing, see [../../mcp_config.example.json](../../mcp_config.example.json) — external MCP tools act as an execution layer only and never bypass this plugin's five-stage Ed25519 governance gates.
