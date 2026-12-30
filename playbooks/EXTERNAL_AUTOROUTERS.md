# External Autorouters Bridge — Quarantine & Verification Protocol (V3.10.0)

Read `policy/CURRENT_POLICY.md` and `references/V38_STABLE_GUIDE.md` first.
The internal pure-Python router (`layout_v38/router.py`) is intentionally bounded to simple rectangular `LOW_SPEED`/`GENERAL_GPIO` experiments. For dense multilayer routing, delegate heavy routing to a specialized external engine and use this plugin as the **independent quarantine, scope, DRC, and visual verification layer**.

## Supported External Routing Engines

| Engine | Best Fit | Interface | Governance Gate |
|---|---|---|---|
| **Freerouting 2.x** (native binary or legacy JAR) | Open-source local bulk routing (no Java needed for 2.x native binaries) | `skillctl layout freerouting` (`--mode auto\|native\|jar`, pinned SHA-256) → manual SES import on quarantine copy | `skillctl layout audit-external --engine freerouting --native-drc --visual-dir ...` |
| **OrthoRoute** (GPU CUDA/Metal KiCad plugin) | High-density / high-net-count multilayer boards | Export/run OrthoRoute on isolated working copy → save `.kicad_pcb` | `skillctl layout audit-external --engine orthoroute --native-drc --visual-dir ...` |
| **DeepPCB** (InstaDeep RL cloud autorouter) | Bulk routing of non-critical nets after human placement & critical routing | Route non-critical nets on copy → import result back to quarantine copy | `skillctl layout audit-external --engine deeppcb --native-drc --visual-dir ...` |
| **Quilter** (physics-driven placement & routing) | Autonomous placement/routing from reviewed schematic/constraints | Export KiCad project from Quilter into isolated quarantine copy | `skillctl layout audit-external --engine quilter --native-drc --visual-dir ...` + full Stage 2–4 review |

## 1. Running Freerouting 2.x (Native Binary or Legacy JAR)
Pin the exact SHA-256 of the trusted binary or JAR first (`sha256sum freerouting`):
```bash
# Freerouting 2.x native executable (auto-detected when suffix is not .jar; no Java required)
python scripts/skillctl.py layout freerouting design.dsn /path/to/freerouting EXPECTED_SHA256 work/out.ses --max-passes 50 -o work/freerouting-report.json

# Legacy Java JAR (auto-detected for .jar, or force --mode jar)
python scripts/skillctl.py layout freerouting design.dsn /path/to/freerouting.jar EXPECTED_SHA256 work/out.ses --mode jar -o work/freerouting-report.json
```
Output status is `SES_PREVIEW_ONLY` (`import_allowed: false`). Never import directly into a signed production board.

## 2. Mandatory Quarantine Audit After Any External Autorouter
After importing the SES or opening the externally routed `.kicad_pcb` on a separate quarantine copy:
```bash
python scripts/skillctl.py layout audit-external \
  baseline.kicad_pcb \
  quarantine/routed.kicad_pcb \
  review/allowed_scope.json \
  --engine orthoroute \
  --native-drc \
  --visual-dir review/visual_routed \
  -o review/external-audit.json
```
`review/allowed_scope.json` defines `{"allowed_nets": [...], "allowed_layers": [...]}` (for through-vias, `allowed_layers` must cover the complete physical copper stack).

- **Fail-closed checks performed:**
  1. `audit_external`: verifies fixed board content, zone fills, and existing copper fingerprints are untouched, and every added segment/via is inside authorized nets and layers.
  2. `board_model.compare`: blocks any locked copper modification (`BLOCKED_LOCKED_CHANGE`).
  3. `--native-drc`: runs real `kicad-cli pcb drc --schematic-parity` (`BLOCKED_NATIVE_DRC` on any violation or unconnected item).
  4. `--visual-dir`: renders Top/Bottom 3D PNGs + 2D SVGs for multimodal visual inspection.
- **No automatic promotion:** Even `EXTERNAL_CANDIDATE_SCREEN_REVIEW_REQUIRED` has `approval: false` and `release_allowed: false`. Review SI/PI, return paths, high-speed skew, and manufacturing constraints, then advance via the signed production workflow (`scripts/workflow.py`).
