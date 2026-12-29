# Commands (consult only when needed)
```bash
python3 -m unittest discover -s tests -q
python3 scripts/workflow.py --project /ABS/COPY init
python3 scripts/workflow.py --project /ABS/COPY status
python3 scripts/embedded_schematic_audit.py /ABS/netlist.xml /ABS/manifest.json -o /tmp/audit.json
python3 scripts/functional_group_constraints.py /ABS/netlist.xml /ABS/manifest.json --base-constraints config/constraints.json -o /tmp/groups.json
/usr/bin/python3 scripts/extract_board.py /ABS/board.kicad_pcb -o /tmp/geometry.json
python3 scripts/electrical_review.py /ABS/reviewed_route_input.json -o /tmp/electrical.json
python3 scripts/route.py examples/sample_route.json -o /tmp/routes.json --attempts 12
```
`extract_board.py` requires KiCad's compatible `pcbnew` bindings. Inspect `scripts/* --help` and installed `kicad-cli --help` before further actions. `arm_routing_policy.example.json` is NOT approved for routing.

## Native ERC/DRC evidence (run from skill root)
```bash
python3 scripts/native_check.py --kind ERC --input /ABS/PROJECT_COPY/board.kicad_sch --output /ABS/PROJECT_COPY/reports/erc_summary.json
python3 scripts/native_check.py --kind DRC --input /ABS/PROJECT_COPY/board.kicad_pcb --output /ABS/PROJECT_COPY/reports/drc_summary.json
```
Intermediate DRC baseline only: supply `--baseline-json <prior.native.json>` and `--protected-review <review.json>`; the review must explicitly enumerate *every* retained unconnected item and human reviewer. Never use this exception for stage-5 manufacturing. KiCad 9/10 CLI supports `--severity-all` and `--schematic-parity`; check actual installed help.

## V2.8 native verification and evidence

```sh
python /ABS/SKILL/scripts/native_check.py --kind ERC --input /ABS/PROJECT/root.kicad_sch --output /ABS/PROJECT/reports/erc.json
python /ABS/SKILL/scripts/native_check.py --kind DRC --input /ABS/PROJECT/root.kicad_pcb --output /ABS/PROJECT/reports/drc.json --emit-review-template /ABS/PROJECT/reports/protected_review.json
python /ABS/SKILL/scripts/review_evidence.py pinmux --input-csv /ABS/PROJECT/reviews/pinmux.csv --reviewer ENGINEER --source datasheet-revision -o /ABS/PROJECT/reviews/pinmux.json
```

The template is intentionally `reviewed: false`; it must be completed by an engineer before protected-net DRC baseline acceptance.
