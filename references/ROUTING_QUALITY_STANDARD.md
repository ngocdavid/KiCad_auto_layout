# V3.3 Professional Routing Geometry & Layout Quality Standard — 44 RQ rules

Mandatory Agent requirements. Hard means required when applicable and verified; approved local exceptions must be technically justified. Review rules are optimization/engineering checks, not unconditionally measurable. Electrical, safety, timing, DRC, mechanical and manufacturing constraints take precedence. An unresolved mandatory check must be escalated, never fabricated as PASS. See PROFESSIONAL_ROUTING_GUIDE.md for executable scope.

## Geometry

### RQ-01 — Standard track directions (HARD)
Use H/V/45 degree straight segments; arbitrary angles only with documented local exception.
Verification: segment angle. V3.3 implementation: `automated_straight_segments`.

### RQ-02 — No direct right-angle or sharp bend (HARD)
At ordinary degree-two same-net same-layer corners, direction change <=45 degrees; smooth arcs only after review. T-junctions/pads/vias are not ordinary corners.
Verification: endpoint turn. V3.3 implementation: `automated_ordinary_endpoint_corners`.

### RQ-03 — Meaningful chamfer (REVIEW)
For short diagonal links between two orthogonal legs, target chamfer length >=1.5 times track width; review cramped fanout and impedance requirements.
Verification: chamfer heuristic. V3.3 implementation: `heuristic`.

### RQ-04 — Remove unnecessary zigzags (REVIEW)
Remove avoidable zigzags; preserve timing, RF and justified obstacle detours.
Verification: zigzag heuristic. V3.3 implementation: `heuristic`.

### RQ-05 — Merge exact collinear segments (REVIEW)
Merge redundant unlocked collinear segments only where topology and copper are preserved. Never merge through branches/pads/vias/arcs.
Verification: collinear heuristic. V3.3 implementation: `heuristic`.

## Width

### RQ-06 — Fixed class/layer width (HARD)
Each reviewed net belongs to one explicit routing class and each routed layer has exactly one target width. Local exception must be bound to object.
Verification: exact width. V3.3 implementation: `automated_exact_width`.

### RQ-07 — Reviewed width palette (HARD)
Freeze width and clearance profile before routing; derive from actual constraints, not illustrative dimensions or majority width.
Verification: profile coverage. V3.3 implementation: `automated_profile_coverage_partial`.

### RQ-08 — No arbitrary width changes (HARD)
Avoid unjustified width changes along a continuous route; transitions for fanout, current or impedance only with review.
Verification: exact width plus transition review. V3.3 implementation: `partial_width_and_transition`.

### RQ-09 — Bounded neck-down (HARD)
Neck-down only in reviewed escape region, shortest justified length, return to nominal width.
Verification: manual region/transition review. V3.3 implementation: `manual_or_native_review`.

## Bus

### RQ-10 — Uniform parallel spacing (REVIEW)
Use reviewed edge-to-edge spacing within bus corridors, never reduce electrical clearance.
Verification: parallel spacing review. V3.3 implementation: `partial_explicit_parallel_corridor_check`.

### RQ-11 — Group routing (REVIEW)
Route bus as group with coherent corridor, direction and escape patterns; match lengths only where required.
Verification: bus corridor review. V3.3 implementation: `manual_or_native_review`.

### RQ-12 — Coherent bends (REVIEW)
Use coordinated corner pattern for related parallel nets; preserve gap and timing.
Verification: bus corner review. V3.3 implementation: `manual_or_native_review`.

## Via

### RQ-13 — Fixed via palette (HARD)
Use reviewed via diameter/drill/span/type by net class or documented purpose; no random sizes.
Verification: exact via geometry. V3.3 implementation: `automated_via_palette`.

### RQ-14 — Organized via arrays (REVIEW)
Align or stagger related vias, without creating antipad wall or worsening return path.
Verification: via array review. V3.3 implementation: `manual_or_native_review`.

### RQ-15 — Limit layer changes (REVIEW)
Minimize avoidable layer changes subject to return path, connectivity and congestion.
Verification: via count metric. V3.3 implementation: `metric_only`.

### RQ-16 — Consistent fanout (REVIEW)
Use coherent pad exit direction, escape length and width according to package and board rules.
Verification: fanout review. V3.3 implementation: `manual_or_native_review`.

## Path

### RQ-17 — Direct paths (REVIEW)
Prefer direct paths unless obstacle, timing, thermal or electrical needs justify detours.
Verification: trace length metric. V3.3 implementation: `metric_only`.

### RQ-18 — Avoid excessive bends (REVIEW)
Minimize avoidable bends, not at expense of required geometry or timing.
Verification: bend count metric. V3.3 implementation: `metric_only`.

### RQ-19 — Avoid unused stubs (REVIEW)
Remove confirmed unintended dangling copper; do not remove test, tuning, antenna or intended branch structures.
Verification: native connectivity and visual review. V3.3 implementation: `manual_or_native_review`.

### RQ-20 — Avoid redundant overlap (REVIEW)
Do not create duplicate/overlapping same-net tracks without design purpose; distinguish legitimate junctions.
Verification: duplicate segment detection. V3.3 implementation: `partial_duplicate_detection`.

### RQ-21 — Avoid unintended loops (REVIEW)
Identify and review unintended conductive loops; intentional ground/power mesh remains valid.
Verification: topology review. V3.3 implementation: `manual_or_native_review`.

### RQ-22 — Clearance margin (REVIEW)
Use sufficient space beyond manufacturing minimum where feasible; no arbitrary squeezing.
Verification: native DRC plus margin review. V3.3 implementation: `manual_or_native_review`.

### RQ-23 — Functional segregation (REVIEW)
Avoid irrelevant functional areas where feasible; respect critical zones and noise isolation.
Verification: functional area review. V3.3 implementation: `manual_or_native_review`.

### RQ-24 — Layer direction strategy (REVIEW)
Set preferred layer direction where appropriate; not an absolute electrical constraint.
Verification: layer strategy review. V3.3 implementation: `manual_or_native_review`.

### RQ-25 — Maintain corridors (REVIEW)
Reserve reviewed bus, power and critical-signal routing corridors.
Verification: corridor review. V3.3 implementation: `manual_or_native_review`.

### RQ-26 — Avoid congestion (REVIEW)
Distribute routing to avoid unnecessary bottlenecks; keep reference planes intact.
Verification: congestion review. V3.3 implementation: `manual_or_native_review`.

## Differential

### RQ-27 — Matched pair width (HARD)
P/N widths follow reviewed layer-specific impedance profile; transitions coordinated.
Verification: width plus pair review. V3.3 implementation: `partial_pair_width`.

### RQ-28 — Differential gap (HARD)
Maintain verified pair gap on coupled segments; use native DRC and channel constraints.
Verification: native differential gap review. V3.3 implementation: `manual_or_native_review`.

### RQ-29 — Coherent pair bends (REVIEW)
Maintain coupling and coherent bends; local skew compensation where needed.
Verification: pair geometry review. V3.3 implementation: `manual_or_native_review`.

### RQ-30 — Symmetric layer transitions (HARD)
Use equivalent transition topology and appropriate return path for P/N.
Verification: pair transition review. V3.3 implementation: `manual_or_native_review`.

### RQ-31 — Bound uncoupled length (HARD)
Limit uncoupled sections to verified interface limits.
Verification: native DRC and endpoint review. V3.3 implementation: `manual_or_native_review`.

### RQ-32 — Verify skew (HARD)
Use actual device/interface timing budget; include package and layer delay where needed.
Verification: timing review. V3.3 implementation: `manual_or_native_review`.

### RQ-33 — Controlled tuning geometry (REVIEW)
Meanders must respect spacing, coupling and timing; do not remove necessary tuning.
Verification: tuning review. V3.3 implementation: `manual_or_native_review`.

### RQ-34 — Treat pair atomically (HARD)
When editing either member, review both members, coupling, skew and channel requirements.
Verification: pair scope review. V3.3 implementation: `manual_or_native_review`.

## Legacy

### RQ-35 — Preserve existing good style (REVIEW)
Extract baseline style as observations; adopt only reviewed good geometry.
Verification: inventory and comparison. V3.3 implementation: `inventory_only`.

### RQ-36 — Local routing scope (HARD)
Modify only approved ECO net/layer/region and explicitly allowed baseline object IDs.
Verification: scope comparison. V3.3 implementation: `automated_scope_partial`.

### RQ-37 — Protect tracks and objects (HARD)
Preserve locked and non-authorized baseline objects; compare full serialized routing items and fixed board content.
Verification: object diff. V3.3 implementation: `automated_object_diff_partial`.

### RQ-38 — Inherit verified width (HARD)
Retain reviewed baseline widths, or document approved electrical change.
Verification: same-profile width audit. V3.3 implementation: `automated_same_profile_partial`.

### RQ-39 — Inherit verified via palette (HARD)
Retain reviewed baseline via types and dimensions, or approved change.
Verification: same-profile via audit. V3.3 implementation: `automated_same_profile_partial`.

### RQ-40 — Connection boundaries (HARD)
Verify connectivity, width transition and continuity at old/new routing interface.
Verification: native DRC/parity and review. V3.3 implementation: `manual_or_native_review`.

### RQ-41 — No full board rip-up (HARD)
No wholesale removal or reroute of baseline unless separately authorized through formal redesign.
Verification: scope comparison. V3.3 implementation: `automated_scope_partial`.

### RQ-42 — No geometry regression (HARD)
Compare baseline and candidate per finding identity and metrics, not just total error count.
Verification: regression comparison. V3.3 implementation: `automated_new_finding_comparison_partial`.

### RQ-43 — Before/after evidence (HARD)
Keep immutable baseline, profile, board hashes, object diff, DRC and review evidence.
Verification: hash-bound comparison. V3.3 implementation: `automated_hash_comparison_partial`.

### RQ-44 — Rollback on regression (HARD)
Reject failed candidate; retain baseline and use a new candidate copy. Never silently weaken constraints.
Verification: candidate rejection protocol. V3.3 implementation: `reject_only_not_rollback`.

