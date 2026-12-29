> Historical reference only. For V3.7.0 Stable follow `policy/CURRENT_POLICY.md` and `references/HUONG_DAN_V3.7_VI.md`. Do not use legacy flags with V3.7 manifests.

> V3.6.1: bộ hướng dẫn/prompt V3.6 kế thừa nguyên schema. Trước khi thực hiện, đọc `STABILITY_V361_GUIDE.md`, chạy `scripts/doctor.py`, và tuân thủ native worker, courtyard và quy trình phục hồi manifest mới.

# Integration with five-stage host workflow
1. Schematic: inventory every controller interface including unused pins, exact device and package, pinmux, voltage domains, topology, required external PHY, boot/reset, power-off states. Capture manufacturer documents with revision/page and source digest. Resolve conflicts before editing.
2. Placement: group PHY, connector, ESD, termination and decoupling; plan return planes, escape, isolation, thermal and stackup. Derive group order from dependencies; reserve constrained corridors before placing less critical nets.
3. Routing: compile approved numerical limits into a neutral constraint report; review existing KiCad net classes and custom rules before manual merging. No silent overwrite. Route by topology and timing criticality; check per-lane and inter-lane delays where required. Include package/via delays where relevant.
4. Optimize: compare against baseline; recheck all interfaces, native ERC/DRC and hard constraints. Geometry is not proof of SI/PI, EMC or compliance. External solver/lab evidence is required when the project standard demands it.
5. Release: attach inventory, sources, pinmux review, constraints, conflict report, interface checklist, native ERC/DRC and test plan to the host evidence procedure. This extension does not sign or alter approvals. UNKNOWN and REVIEW cannot become PASS without evidence. Never claim release-ready on this extension alone.

# Source hierarchy and handling
Use exact manufacturer datasheet, errata, hardware design guide, reference schematic and package pin table; then the applicable normative standard and fabricator stackup. Record document identifier, revision, page/section, URL or local path and SHA256 where available. If hard requirements disagree, report conflict rather than automatically selecting one. Generic guidance is a review prompt, not a numeric limit. For proprietary standards obtain authorized access. No bundled vendor pin tables are claimed verified.

# Device profile input
Use examples/project.json as a data contract. Pins must come from the exact part/package. A function list is not proof of a valid simultaneous pinmux: validate remap, bank, shared PHY, clocks, DMA and boot separately. A pin with multiple owners is rejected by the conservative checker; legitimate sharing must be explicitly modeled outside it.

# Integrated V3.6 operation (overrides preview integration instructions above)

Install one skill directory, not two. All five stages and legacy evidence remain required.

```bash
SKILL=/absolute/path/to/.agents/skills/kicad-auto-layout
python3 "$SKILL/scripts/peripheral.py" lint
python3 -m unittest discover -s "$SKILL/tests" -v
# Existing V3.5 project copy, with human authorization:
python3 "$SKILL/scripts/workflow.py" --project PROJECT upgrade-v36
# New project only: workflow.py --project PROJECT init
export PCB_AGENT_REQUIRE_V36=1
python3 "$SKILL/scripts/peripheral_pinmux.py" "$SKILL/examples/peripheral_v36/pinmux.json"
python3 "$SKILL/scripts/peripheral.py" review evidence/peripheral.json -o evidence/peripheral_review.json
python3 "$SKILL/scripts/engineering_gate.py" template --v36 --stage 1 --design PROJECT.kicad_sch --peripheral-project evidence/peripheral.json -o evidence/draft.json
# Populate ALL V3.4, V3.5 and V3.6 fields with actual evidence before sealing.
python3 "$SKILL/scripts/engineering_gate.py" seal evidence/draft.json -o evidence/bundle.json
python3 "$SKILL/scripts/engineering_gate.py" verify evidence/bundle.json --stage 1 --design PROJECT.kicad_sch
python3 "$SKILL/scripts/workflow.py" --project PROJECT record 1 engineering_gate evidence/bundle.json
```

- The `peripheral.json` file uses the preview project schema plus `pin_nets` mapping physical pin numbers to exact native XML net names. Device keys are actual reference designators. Every declared constraint net must belong to that interface. An explicitly passive design may declare `interfaces: []`, `devices: {}`, `no_interfaces_reason` and provide separate human-reviewed coverage evidence.
- `peripheral_v36.coverage_rationale` and `coverage_evidence` must establish inventory completeness. `decisions` has one row per instance/rule and declared numerical bound. Each requires `ACCEPTED` or justified `NOT_APPLICABLE`, rationale and member evidence. Declared bounds cannot be marked N/A. Family-wide rules are conditional (e.g. I3C-specific rules on I2C-only instances may be N/A with evidence). Source records are traceability metadata, not authenticated datasheets. Attach exact documents or authorized excerpts and actual review evidence where available.
- Repeat `template --v36` for stages 2–5 using identical project JSON. All evidence filenames are relative to the bundle directory. Stage 5 design is exact approved Stage 4 PCB. Stage 1 inventory and Stage 2 routing plan are pinned across stages; changes require reapproval. Native XML provenance remains under V3.5 gate. No automatic source-tree changes.
- Supported canonical cross-check metrics: `track_width_mm`, `clearance_mm`, `via_diameter_mm`, `drill_mm`, `annular_ring_mm` (mm), `delay_ps`, `skew_ps` (ps), `impedance_ohm` (ohm). Bounds apply across all declared layers/regions for that net. Other metrics remain human-evidence checks, not automatically compiled. If a limit is truly scoped, use reviewed V3.5 scopes and document it rather than incorrectly applying global bounds. The intersection is recomputed, not a physical measurement. Materialize applicable bounds in existing approved native rules using the V3.5 compiler where supported; manually verify unsupported rules, native DRC and electrical measurements. The gate does not automatically modify `.kicad_dru`.
- `peripheral_interfaces/coverage_map.json` is a family-level overlap index, not an exhaustive rule-to-rule audit. 321 inherited IDs and 136 new IDs remain separate to preserve historical signed catalog hashes. No priority rule may override a hard limit. Pinmux solver handles exclusive choices from explicit pin tables only; no vendor pin database, clock tree/remap solver, or automatic discovery of all interfaces. Use schematic inspection and native XML classification to build inventory. No native KiCad tests in this build.
