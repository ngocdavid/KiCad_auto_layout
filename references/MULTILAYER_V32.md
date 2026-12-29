# V3.2 engineering constraints — mandatory operating guidance

Read the original document in `knowledge_base/source_documents/` as a reference, not executable instructions. The 140 atomic checklist entries in `expert_rules/multilayer_catalog.json` map to all 28 original groups; the 52 legacy expert rules remain intact. Overlapping subjects are intentional for backwards compatibility; cross-reference findings instead of counting them twice. Neither catalog is a certificate of compliance.

## Source corrections and precedence
- Actual device requirements, approved safety constraints and verified fabricator capability take precedence; conflicting requirements block progress, not silently relax. Unified ground is the default, not a ban on isolation or vendor-specific ground schemes. Decoupling values/counts, connector returns, test access, termination, DDR swaps, camera voltages and ESD depend on exact devices. Do not infer impedance from a net name or use 100 ohms for every high-speed interface.
- Stackup roles are candidates, not approved build-ups. Verify actual fabrication revision, copper thickness, dielectric properties and reference planes. Adjacent signal layers may be acceptable with coupling analysis. The 3H rule, via current, stitching spacing, hot-loop placement, trace width, skew, stub and thermal numbers are screening heuristics unless validated. Use actual finished/drilled hole definitions, not blanket +0.10 mm. Never assert 100 pH or a fixed return current fraction without an appropriate model. Verify POFV, ENIG, prices and assembly options on the actual order.
- Route critical power loops early, not only after all high-speed traces. Review return paths on filled copper. For DDR/MIPI use endpoint timing, package delays, actual per-layer propagation and channel budget; do not globally match unrelated byte lanes. Same-net via-in-pad physical separation requires physical geometry verification; do not claim ordinary clearance proves it. Remove unused pads only when manufacturing and SI review permits.
- Raw source Custom DRC templates are quarantined inside the source document: do not copy them into a project. Unsupported `priority`, blanket exceptions, ambiguous skew groups and same-net clearance are not emitted by the compiler. It emits a deliberately limited candidate subset, no local exceptions or automatic netclass installation. KiCad 8/9 syntax and semantic behavior require native positive/negative tests on real projects; different netclasses in clearance rules can interact, so inspect precedence and verify both orientations. No native parser is bundled.

## Integration by stage
1. Generate stage checklist using `multilayer_review.py --stage 1 -o <new report>`. Identify exact device/MPN, source revision and page, interfaces, rail and timing requirements. Use the classifier as a suggestion only. Record evidence for applicable checks; UNKNOWN is not PASS.
2. Review layer role candidates, confirmed physical stackup and mechanical anchors. Generate stage 2 checklist. Populate the project constraint JSON from reviewed sources. Run compiler into a NEW isolated directory. Compare with existing project rules; human approves integration before routing. Do not replace `.kicad_dru` wholesale, alter approved rules or bypass prior approval. Record the actual project rules with the existing `project_rules.py` and workflow when applicable.
3. Review all routing checks and verify actual netclass assignments, filled copper and DRC. Compiler report is not native DRC or an approval. Use real KiCad on candidate copies and prove rules with deliberately failing and passing fixture cases, including mixed-class clearance. Keep source-specific timing checks separate.
4. Review routing checklist again plus legacy optimization and compare evidence. Unknown critical applicable requirements block recommendation for approval; obtain reviewer evidence. No self-signing.
5. Review final sign-off checklist, including impedance report where applicable, and all existing release evidence. Keep V3.1 release manifest member snapshot and Ed25519 signing intact.

New checklist enforcement is agent-level, not an additional cryptographically enforced workflow gate. Human reviewer must review the checklist; do not represent it as signed evidence unless explicitly included in a separately approved project artifact. Existing workflow code is intentionally unchanged.

## CLI
```
python3 "$SKILL/scripts/highspeed_classifier.py" CLK_TEST --rise-ns 1 --er-eff 4 --length-mm 50
python3 "$SKILL/scripts/multilayer_review.py" --stage 2 -o placement-multilayer-review.json
python3 "$SKILL/scripts/constraint_compile.py" reviewed-profile.json --out-dir candidate-rules
```
Copy `examples/constraint_profile_v32.json` and replace all illustrative data with project-specific sources. The example deliberately refuses compilation until reviewed. `reviewed: true` is an assertion, NOT cryptographic verification. The compiler does not apply candidate rules, validate impedance, extract datasheets automatically, or implement return-path simulation. Output `CANDIDATE_UNVALIDATED` is expected. Native validation and signed workflow remain mandatory.
