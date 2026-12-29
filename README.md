# KiCad Auto Layout V3.8.0 Stable

**V3.8.0 Stable — qualified scope only.** Based on the supplied RC4 native qualification report (Ubuntu 24.04, KiCad 10.0.8). All executable Python and JSON are unchanged from RC4. Production approval remains the V3.7 signed five-stage schema with the RC4 validator identity. V3.8 layout candidates remain opt-in and permanently quarantined; no automatic promotion. Read `references/V38_STABLE_GUIDE.md` for current commands, scope and migration. Historical RC guides are subordinate to current policy.

## Quick start
```
python scripts/bootstrap.py
python scripts/doctor.py
python -m unittest discover -s tests -v
python scripts/skillctl.py --project PROJECT init --v37
python scripts/skillctl.py --project PROJECT status
python scripts/skillctl.py --project PROJECT context --stage 1
```
Use the virtual environment Python after bootstrap. Use absolute paths to scripts. `workflow.py init` without `--v37` retains V3.6. No signing by agent. Set the trusted `PCB_AGENT_REQUIRE_V37=1` after V3.7 initialization/migration. Do not change trust anchors from Agent. Read `references/HUONG_DAN_V3.7_VI.md` for exact evidence and CLI instructions.

## Headless review
```
python scripts/skillctl.py --project PROJECT inspect PROJECT/board.kicad_pcb
python scripts/quality.py PROJECT/board.kicad_pcb -o metrics.json
python scripts/extract_board.py PROJECT/board.kicad_pcb --backend headless -o inventory.json
python scripts/native_smoke_v37.py PROJECT/board.kicad_pcb -o smoke.json
```
Headless inventory never authorizes routing; exact courtyard and routing candidate extraction still require verified native geometry. Use `--backend native` for native comparison. Native ERC/DRC and final engineering evidence remain mandatory. Compiler 10 candidate generation is enabled; `native_release_v37.py` runs all 26 qualification candidates; `compiler_probe_v37.py` remains a width-only diagnostic.

## Workflow
See references/STAGE_INDEX.md, five playbooks, current policy and the 15 prompts. See references/LEGACY_SCHEMAS.md for explicit migration. Prior detailed technical reference documents remain available; their historical flags do not override the current policy. See VALIDATION_V38_STABLE.txt, VALIDATION_V37_STABLE.txt and historical validation reports for test scope, limitations and acceptance criteria. All 457 rule IDs and 25 conflicts preserved.


## V3.8 layout tools
Use `scripts/layout_v38.py` and `scripts/layout_rc3.py` (legacy CLI name retained). See `references/V38_STABLE_GUIDE.md` and `references/HUONG_DAN_V3.8_VI.md`.
