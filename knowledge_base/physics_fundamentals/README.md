# Eight physics principles (adapted from supplied PCB Expert V4.2.0 §0)
1. Electromagnetic energy transport is described by fields around conductors and dielectric; copper is not an ideal lossless guide.
2. Forward and return paths are coupled; return distribution varies with frequency and geometry, not a universal frequency threshold or 100% confinement.
3. Rise/fall time determines spectral content. 0.5/tr and wavelength/12 are screening heuristics, not interface mandates.
4. Loop geometry and proximity matter for inductance. No universal nH/mm value.
5. Earth, chassis and signal reference have different functions; bonding/shield termination is conditional on safety and EMC design.
6. PDN target impedance ΔV/ΔI is a starting point. Effective capacitance, ESR/ESL, regulator, package and plane models affect resonances.
7. Common-mode conversion can dominate radiation; cable geometry and compliance setup determine actual emission.
8. Timing depends on propagation velocity, geometry, dielectric and package/via delay. No universal ps/mm or ps/via values; use endpoint budgets.
