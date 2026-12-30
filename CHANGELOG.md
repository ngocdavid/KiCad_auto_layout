# V3.10.0 — KiCad IPC (`kipy`), MCP Bridge, Freerouting 2.x & Hardware-as-Code (Packages 3 + 4)

- **KiCad 9/10/11 IPC API (`kicad-python` / `kipy`) adapter (Package 3):**
  - Added read-only `board_model/ipc_adapter.py` (`probe_ipc`, `read_board_ipc`, `metrics_ipc`) with lazy optional `kipy` loading, strict open-board identity matching, unsaved-change detection vs. saved `.kicad_pcb`, and KiCad 11 SWIG deprecation readiness.
  - Extended `scripts/quality.py` and `scripts/extract_board.py` with `--backend ipc` / `--ipc-socket`; updated `scripts/kicad_capabilities.py` and `scripts/doctor.py` to probe live IPC status and report legacy SWIG deprecation guidance.
- **MCP Execution Bridge Governance Layer (Package 3):**
  - Added `scripts/ipc_bridge.py` and unified `scripts/skillctl.py ipc <probe|inspect|audit-mcp-edit>` commands to audit post-MCP edits against baseline diff, locked copper, additive scope, native DRC, and visual renders (`kicad-mcp-governance-audit-v310-1`).
  - Added `playbooks/MCP_EXECUTION_BRIDGE.md`, updated `SKILL.md`, `rules/AGENTS.md`, `policy/kicad_capabilities_v37.json`, `mcp_config.example.json`, and `pyproject.toml` (`[project.optional-dependencies] ipc`).
- **External Autorouters & Hardware-as-Code Bridges (Package 4):**
  - Upgraded `layout_v38/external.py` and `scripts/layout_v38.py` to support **Freerouting 2.x native binaries** (no Java required, auto-detected via `--mode auto|native|jar`, pinned SHA-256, optional `--max-passes`) alongside legacy JARs.
  - Added `audit_external_engine()` (`skillctl layout audit-external --engine freerouting|orthoroute|deeppcb|quilter|external --native-drc --visual-dir ...`) combining additive scope check, locked-copper diff, native KiCad DRC, and visual review under permanent quarantine (`kicad-v38-external-audit-v310-1`).
  - Added `playbooks/EXTERNAL_AUTOROUTERS.md` and `playbooks/HARDWARE_AS_CODE_BRIDGE.md` (`atopile` / `tscircuit` → KiCad five-stage governance).
  - Preserved `policy_sha256` and `validator_sha256` unchanged from V3.9.0.

# V3.9.0 — Skill/Plugin Packaging, Unified CLI & KiCad 10 Native Enhancements

- **Skill & Antigravity Plugin packaging (Package 1):**
  - Rewrote `SKILL.md` for concise progressive disclosure; added `plugin.json`, `rules/AGENTS.md`, `skills/kicad-auto-layout/SKILL.md`, and `mcp_config.example.json`.
  - Unified quarantined layout and visual inspection entrypoints under `scripts/skillctl.py` (`layout`, `visual-review`, and extended `release` flags); legacy `layout_v38.py` and `layout_rc3.py` preserved.
- **KiCad 10 Native Automation (Package 2):**
  - Added `scripts/visual_review.py` (`skillctl visual-review`) using `kicad-cli pcb render` (Top/Bottom/Iso PNG) and `kicad-cli pcb/sch export svg` with source SHA-256 immutability verification and multimodal review checklist.
  - Extended `scripts/pcba_release.py` with KiCad 10 `--variant`, `--jobset` / `--jobset-output`, `--with-renders`, `--kicad-cli`, and Safe-Path imports while keeping mandatory ERC/DRC gates fail-closed.
  - Upgraded `scripts/bom_audit.py` for DNP/Design Variant awareness, duplicate reference detection, and supplier PN column discovery.
  - Extended `scripts/kicad_capabilities.py` and `policy/kicad_capabilities_v37.json` to probe and document KiCad 10 `pcb render`, `pcb export svg`, `jobset run`, Design Variants, Graphical DRC, and Time-Domain Tuning.
- **Cross-platform CI hardening:**
  - Added `resolve_path()` in `common/path_utils.py` to resolve ancestor symlinks (macOS `/var -> /private/var`) and Windows 8.3 short paths (`RUNNER~1`) on Python 3.10 when output leaf paths do not yet exist.
  - Updated `validator_sha256` intentionally (policy SHA-256 unchanged; all 457 rules and 25 conflicts preserved).

# V3.8.0 Stable — qualified scope promotion

- Documentation and distribution metadata only; no executable or JSON changes from RC4.
- Native qualification reported on KiCad 10.0.8: 552 tests, 26 DRC controls, 8 runtime checks and migration.
- Retain RC4 validator identity, all quarantine and preview limitations.
- Consolidated current guides; preserve historical CLI names.

# V3.8 RC4 maintenance

- Signed quality with scope revalidation; deterministic optimized model reconstruction.
- Repair seven lazy-import paths under Safe Path; validator stamp changes.
- Fanout skip reasons; remove redundant predecessor check.
- Native requalification script adapted from supplied RC3 script; not run locally.

# V3.8 RC3 — experimental signed scope and optimization

Includes RC2 import precedence, signed-depth fanout, net-zero sentinel fixes. Adds read-only signed Stage 2 group scope, human-signed prefix receipt, conservative constraint/corridor checks, bounded ordering/congestion search, multi-terminal and auto-fanout previews, quality metrics. No promotion or V3.7 validator change. Native RC3 qualification pending.

## V3.8 RC1 — isolated Safe Layout Automation
- Absolute integer-nm routing lattice, rectangular Edge.Cuts centerline, octilinear off-grid endpoint stubs, bounded multi-layer A* with physical-stack via checks and declared via palette.
- Native reviewed conservative geometry template; graph/clearance screen; QFP/QFN directional fanout preview.
- Additive S-expression candidate transaction in quarantined project copy; source/fingerprint preservation and native DRC comparison; no production promotion.
- Isolated Freerouting DSN-to-SES launcher and additive scope audit. Native V3.8, complex geometry, BGA, signed group integration, SES import pending. V3.7 policy and validator hashes unchanged.

## V3.7.0 Stable — Native compatibility
- Enable KiCad 10 candidate generation with identical 9/10 DRU syntax; RC4 external report documents 26/26 native matches.
- Accept KiCad BOM Refs; repair legacy CLI Safe Path and worker entrypoint; doctor suggests verified system Python without silent fallback.
- Validator identity changes; explicit archive/reapproval on project copy. Preserve catalog and router limits. Exact Stable native retest remains pending.

## V3.7 Native Qualification RC4
- Add 14 advanced native candidate controls (26 total) and canonical full-suite runner.
- Preserve RC3 validator stamp, technical policy and compiler major 10 block pending native human review.
- Add native qualification regression tests and operational documentation.

# V3.7 RC3 — Operational Refinement

- Restore discovery keywords, create report parent directories, support safe-path imports, refresh current documentation. Preserve exclusive output creation and RC2 validator identity.
- No compiler or headless geometry unlock.

# V3.7 RC2 — Completion candidate

- Raw padstack, courtyard, zone, stackup and via inventory; conservative UUID ECO comparison.
- Full review draft for inherited rules, conflicts and interface instances; explicit artifact suggestions and external dependency hashes.
- Signed carry-forward now requires current source members with unchanged bytes, expanded local validator stamp; explicit RC1 archive/reset command.
- Optional routing and engineering audits plus native DRC in read-only `skillctl review`.
- Native compiler control generator (six fabrication floors), external qualification runner for all compiler fields and scope selectors; compiler 10 remains blocked.
- Native smoke count parity and local benchmark command.
- Pending native geometry parity, real KiCad 10 compiler qualification, IPC adapter, full semantic rule mapping and real Agent benchmark.

## V3.7 RC1 — Unified Architecture & Agent Efficiency

- Headless board inventory and track metrics with arc length; conservative unsupported-geometry flags and distinct non-routing schema.
- State-first policies, five stage playbooks, review/repair playbooks, seven updated Agent roles, context and CLI.
- Opt-in signed V3.7 lifecycle overlay for 136 IF IDs; release coverage preserved, limited signed Stage 1 carry-forward, explicit migration.
- Python bootstrap and native qualification probes; KiCad 10 compiler remains blocked pending actual fixtures.
- No new autorouter, no native qualification claimed.

# V3.6.2 — Native Runtime Reliability

- Fix undefined `pins` in native placement export and JSON `Path` boundary in board extraction.
- Layer-aware via geometry adapter: actual span, maximum diameter as conservative envelope, no automatic via insertion. Legacy fallback only for identified KiCad 8/9 signature mismatch.
- Preserve native worker error traceback and bounded log tail; optional external diagnostics directory. Assertion suppression is opt-in and diagnostic-only, results rejected.
- Eliminate unnecessary defensive copies in internal registry queries while keeping content-keyed cache and fresh hashes.
- Windows bootstrap explicit interpreter and launcher fallback; static global-name check and Ruff CI gate; full-operation mock subprocess tests and structured native smoke checks.
- Optional doctor board probe. All 32 technical catalog files unchanged, V3.6 workflow schema unchanged. Windows/KiCad native qualification pending.

# V3.6.1 — Stability & Compatibility

- Canonical POSIX relative keys for source tree, snapshots and release artifacts; reject unsafe paths and case collisions. Explicit `reapprove-v361` archives legacy manifest bytes and clears active evidence/approvals only when authorized.
- UTF-8 explicit text IO across production and test Python files. Dependency metadata, isolated bootstrap scripts and environment doctor.
- Content-keyed bounded registry parse cache with defensive copies; conflicts loads registry once; integrity hashes remain fresh.
- Cache-aware native courtyard export; explicit board-bound special envelope, both-side obstacle and locked placement; unverified fallback is review-only.
- Native worker process isolation with configurable timeout, staged output publication, candidate quarantine and gate rejection. No new routing permissions.
- Synthetic regression tests and optional read-only native smoke harness; platform CI workflow included, not executed here. KiCad 10 compiler and native integration qualification deferred.

# V3.6 — Peripheral Interface Intelligence

- Integrated 25 family profiles, 450 entries and 136 checklist IDs into original V3.5 archive without changing inherited catalog hashes.
- Added native XML pin/net verification, source/assignment checks, bounded pinmux candidate solver, first-order calculators, signed per-instance ledger and cross-stage inventory lock.
- Reuse V3.5 numerical intersection and style resolver; do not treat the screening result as native DRC.
- V3.6 default workflow schema; explicit migration with archive and reapproval.
- No vendor pin tables, automatic specialized router, full SI/PI, native KiCad or physical benchmark qualification.

# V3.5 — 2026-12-02
- Preserve 285 prior catalog entries, add 36 RS and 25 conditional conflict interactions.
- Unified source registry, explicit numeric intersection including style, group schedule and corridor/lock screening, candidate rank.
- Signed V3.5 schema: Stage 1 XML classification, Stage 2 plan and constraint lock, group snapshots and final coverage across 321 IDs.
- Optional cross-class native preflight and single-layer generic GPIO candidate adapter; local area neck-down generation remains fail-closed pending native validation.
- Legacy V3.4 schemas preserved; explicit upgrade-v35 archives prior manifest. 338 Python tests; native KiCad unavailable.

# V3.4
- Preserve all V3.3 catalogs, RQ audit/regression and routing/placement algorithms; retain V3.1 release snapshot fix and unchanged pcba_release.py.
- Adapt 49 EA criteria and 8 conditional physics principles from supplied PCB Expert V4.2.0. Store exact source markdown and hashes as reference only; no unsafe native templates/scripts imported.
- Add headless shared board view, exact pin topology, PDN sampled RLC, unique endpoint delay/timing groups, BGA pad/decoupling checks, stackup and via screens, serialized fill/edge/stitching and return proximity screens.
- Add project-setup candidate compiler wrapper, installed-tool capability probe, native XML export provenance and read-only engineering telemetry pipeline.
- Add signed engineering_gate evidence for V3.4 manifests, exact Stage 2 style lock, machine rechecks, hashed evidence members, strict Stage 4 DRC, source/rules binding and exact Stage 5 package binding; explicit legacy migration/archive and external enforcement option.
- Native report producer rejects stale output paths and captures source tree/rule hashes. Legacy schema/signatures remain compatible until migration. No native KiCad/IPC or field simulation validated in build environment.
- 297 Python tests (241 preserved, 56 new) using synthetic fixtures. Update guides and nine prompts.

# V3.3
- Based on original V3.2 ZIP. Keep legacy workflow, PCBA release, constraint compiler, algorithms and V3.2 catalogs unchanged.
- Add RQ-01..44 catalog and stage-specific mandatory routing quality procedure.
- Read-only KiCad board inventory, exact class/layer width and via palette audit, H/V/45 straight directions and ordinary corner checks, heuristic chamfer/jog/collinear/duplicate checks, partial explicit bus spacing checks.
- Scoped legacy routing-only ECO compare with baseline/profile binding, object fingerprints, net/layer/region checks and new-finding identity comparison; no automatic edit or rollback.
- Exact-width candidate DRC generation using V3.2 compiler; no installation or native validation in build environment.
- All rules retain explicit manual/unmeasured statuses and local documented exceptions. New CLI gate is independent; no change to Ed25519 evidence schema.
- Update agents, guides, prompts, profile/scope examples and synthetic tests.

# V3.2
- Based on original V3.1 ZIP; preserve workflow.py and pcba_release.py byte-for-byte.
- 140 traceable atomic multilayer review checks across 28 source groups, alongside 52 legacy rules.
- Reference-only stackup/interface/manufacturing/power profiles; conditional review guidance.
- Conservative Custom DRC candidate compiler, high-speed screening, stage checklist generator.
- Native validation not performed in this environment; no automatic project mutation or new signed gate.
- The raw source templates remain reference-only; generated subset replaces unsafe patterns, not full template parity.
