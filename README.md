# KiCad Auto Layout V3.9.0

Governed five-stage KiCad 8/9/10 PCB engineering skill & Antigravity plugin:
457 design criteria, 25 conflict groups, multimodal visual review (`kicad-cli pcb render` / SVG),
KiCad 10 Design Variants & Jobsets, quarantined layout experiments, and external Ed25519 human approval gates.

## Quick start
```bash
python scripts/bootstrap.py
python scripts/skillctl.py doctor
python -m unittest discover -s tests -v
python scripts/skillctl.py --project PROJECT init --v37
python scripts/skillctl.py --project PROJECT status
python scripts/skillctl.py --project PROJECT context --stage 1
```
Use the virtual environment Python after bootstrap and absolute script paths. `workflow.py init` without `--v37` retains V3.6. Never sign from the agent; set `PCB_AGENT_REQUIRE_V37=1` in trusted launchers for V3.7+ projects.

## Visual & headless review
```bash
python scripts/skillctl.py --project PROJECT inspect PROJECT/board.kicad_pcb
python scripts/skillctl.py --project PROJECT review PROJECT/board.kicad_pcb --native-drc
python scripts/skillctl.py --project PROJECT visual-review PROJECT/board.kicad_pcb --out-dir review/visual --schematic PROJECT/board.kicad_sch --iso
python scripts/quality.py PROJECT/board.kicad_pcb -o metrics.json
```
Headless inventory and visual renders never authorize routing or replace native ERC/DRC.

## Unified V3.8+ quarantined layout & Stage 5 release
```bash
python scripts/skillctl.py layout plan examples/layout_v38_demo/reviewed_model.json -o /tmp/v38-plan.json
python scripts/skillctl.py layout optimize examples/layout_v38_demo/reviewed_model.json --attempts 4 -o /tmp/v38-opt.json
python scripts/skillctl.py --project PROJECT release --output release/pkg --variant DEFAULT --with-renders --execute
```
Legacy `scripts/layout_v38.py` and `scripts/layout_rc3.py` remain supported. Candidate layout outputs remain opt-in and permanently quarantined (`REJECTED_CANDIDATE.txt`).

## Plugin & documentation
- Antigravity plugin bundle: `plugin.json`, `rules/AGENTS.md`, `skills/kicad-auto-layout/SKILL.md`, and optional `mcp_config.example.json`.
- Guides & workflow: `SKILL.md`, `policy/CURRENT_POLICY.md`, `references/STAGE_INDEX.md`, `references/V38_STABLE_GUIDE.md`, `references/HUONG_DAN_V3.8_VI.md`, `references/HUONG_DAN_V3.7_VI.md`, `CHANGELOG.md`, and `VALIDATION_V39.txt`.
