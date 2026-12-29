# Synthetic example only — do not fabricate

Two artificial KiCad-like 2-layer S-expression fixtures. No complete schematic or footprints: intentionally not a native DRC pass or real electrical design. Demo profile/scope `reviewed:true` is ONLY a fixture attestation for executing tests. Never reuse it for actual PCB.

From the skill directory:

```bash
D=examples/routing_quality_demo
python3 scripts/routing_quality_check.py audit "$D/baseline.kicad_pcb" --profile "$D/style.json" -o /tmp/rq-before.json --gate
# Expected exit 2: two incorrect track widths, one 90-degree corner.
python3 scripts/routing_quality_check.py audit "$D/candidate.kicad_pcb" --profile "$D/style.json" -o /tmp/rq-after.json --gate
# Expected measured geometry pass, not native DRC.
python3 scripts/routing_quality_check.py compare "$D/baseline.kicad_pcb" "$D/candidate.kicad_pcb" --profile "$D/style.json" --scope "$D/scope.json" -o /tmp/rq-compare.json --gate
# Expected LOCAL_GEOMETRY_REVIEW_REQUIRED: more bends (two 45-degree turns instead of one 90), which must be reviewed despite corrected hard violations.
```

Use fresh output names on reruns. Existing `/KEEP` routing is preserved. The scope hashes are bound to the fixture files; edits to the fixture require scope regeneration. Native DRC, connectivity/parity and all manual RQ checks remain mandatory for a real design.
