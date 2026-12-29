# Reference layout benchmark protocol

Store only PCB projects with permission and known-good review. For each case keep: root schematic + PCB, manufacturing stackup, BOM, verified functional labels, locked anchors, DRC/ERC reports, expert-reviewed critical nets and photos or renders. Remove secrets and sensitive designs.

For a candidate compare (1) native DRC/connectivity/clearance; (2) power/clock/return path expert checks; (3) measured geometry (pad distance, courtyard, detour, bends/vias); (4) documented visual review. Include both initial and optimized geometry exported by the same KiCad version. No claims of improvement based on unknown or manual checks alone.
