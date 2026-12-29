> Historical RC guidance below. V3.7.0 Stable current instructions: `references/V37_STABLE_RELEASE.md`. The Stable archive path is `.pcb-agent-evidence/pre-v37-stable-manifest.json`.

# V3.7 Native Qualification RC4

This release adds a complete **candidate test suite**, not a certified KiCad 10 compiler. It retains all RC3 gate validators and technical policy. Do not treat this qualification as PCB, SI/PI, manufacturing or production approval.

## One-command native qualification

Run from the skill directory using the Core Python virtual environment (not the KiCad SWIG interpreter). Install a supported KiCad 10 executable independently. No GUI/pcbnew is needed for these compiler controls.

```
python scripts/native_release_v37.py --kicad-cli kicad-cli -o review/native-v37.json
```

Windows example:

```
.\.venv\Scripts\python.exe scripts\native_release_v37.py --kicad-cli "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" -o review\native-v37.json
```

Adjust the executable path to the actual installation. Each report uses an exclusive output path. The runner generates a fresh canonical suite in a temporary directory and checks all 26 controls, preserving the raw native JSON, rule text, tool version/hash, fixture hashes and validator/policy stamp. The runner does not modify a design project or compiler settings. It requires matching negative errors with a unique intended rule marker and no target violation in the positive case; advanced controls must have no native unconnected items. Non-target violations are retained for human review. The base-floor controls inherited from RC2 intentionally need not be connected production circuits. `READY_FOR_HUMAN_NATIVE_REVIEW` does not mean zero DRC violations or authorization to manufacture. `BLOCKED` or `NOT_TESTED` is a nonzero exit. The canonical runner does not accept an externally supplied manifest or switch that skips cases.

## Reviewable fixture files and generic runner

```
python scripts/compiler_advanced_v37.py native-controls-v37
python scripts/native_qualification_v37.py native-controls-v37/manifest.json --kicad-cli kicad-cli -o review/native-controls-raw.json
```

The generator refuses an existing output directory. Each fixture contains `fixture.kicad_pcb`, `fixture.kicad_pro`, `profile.json`, `candidate.kicad_dru`; the manifest identifies the expected rule/type/polarity. All numbers are deliberately synthetic test limits, not defaults for user designs. The generic runner is useful for diagnosis and modified reviewer fixtures, but only the canonical runner evaluates the full new suite with the additional provenance/connectivity/severity checks. Positive means the target rule must not report a violation. Negative means that target rule must report a real error; an unrelated DRC error does not count. Native discrepancies, other errors and interpretation of semantics must be reviewed, not masked or reclassified.

| Pair | Positive geometry | Negative geometry | Rule exercised |
|---|---|---|---|
| Existing six floor constraints | RC2 baseline controls | RC2 baseline controls | FAB rules |
| Differential gap | Parallel 0.4 mm tracks, 0.8 mm center spacing (0.4 mm copper gap) | 0.65 mm center spacing (0.25 mm copper gap) | 0.35–0.6 mm gap |
| Differential uncoupled length | Coupled parallel routes | One route detours away from the other | Maximum 2 mm uncoupled; auxiliary gap rule defines coupling |
| Length | 8 mm centerline | 18 mm centerline | Maximum 12 mm |
| Skew | Two 20 mm traces | One 20 mm and one 25 mm trace | Maximum 1 mm, within differential pairs |
| Via count | One through-via on connected route | Two through-vias on connected route | Maximum one via |
| Netclass scope | TEST 0.8 mm; Default 0.4 mm | TEST 0.4 mm; Default 0.8 mm | Minimum 0.6 mm on TEST only |
| Layer scope | TEST F.Cu 0.8 mm; TEST B.Cu 0.4 mm | TEST F.Cu 0.4 mm; TEST B.Cu 0.8 mm | Minimum 0.6 mm on F.Cu only |

The two scope pairs include out-of-scope narrow witnesses to catch over-broad application. Actual length/gap/count measurements are those from KiCad, not assumed from the drawings. Synthetic PCB files use the established KiCad 20240108 board format, explicit netclass patterns and connected test endpoints; their interpretation on KiCad 10 must be qualified. Headless parser success is not native proof.

## Promotion boundary

1. Preserve the complete RC4 report with 26 controls and tool/fixture/compiler hashes. Confirm the exact KiCad build, no unexpectedly excluded/ignored target rule, fixture net membership, actual coupling and route length semantics. Review other DRC errors and ensure intended positive/negative controls are meaningful.
2. Review any discrepancies; do not weaken fixtures or suppress errors merely to pass. Rerun after changes. Native success on one KiCad build qualifies only the tested subset/build, not every version or rule combination.
3. Only a separately reviewed release may update `constraint_compiler/compiler.py` to accept major 10 and update capability/compatibility policy. This changes validator identity and requires migration/reapproval as appropriate. This RC4 intentionally keeps the old compiler blocked for major 10, even if the qualification runner completes. There is no runtime override or hidden activation flag.
4. Run project-specific native syntax/DRC/strict workflow checks and representative-board benchmarks; the 26 controls do not replace them. Headless backside, complex padstack, courtyard and routing input limitations remain unchanged.

References used when constructing the synthetic controls: KiCad 10 PCB Editor, Custom design rules and constraints, https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html ; KiCad DRC provider sources, https://docs.kicad.org/doxygen/drc__test__provider__diff__pair__coupling_8cpp_source.html . Native build behavior must still be tested.
