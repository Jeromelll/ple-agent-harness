Delivered `submission/model.ifc`.

Summary:
- IFC4 STEP model with one `IfcProject`, one `IfcSite`, seven `IfcBuilding` entities, extruded body solids, storeys, `DCD_Layout` property sets, and `DCD_Networks` JSON on the site.
- Program buildings: `DH_P1` (phase 1, 9 m, 2 storeys, GFA 9500 m²), `DH_P2` (phase 2, 9 m, 2 storeys, GFA 9500 m²), `SUB`, `GEN`, `CTP`, `BRM`, and below-grade `RET`.
- Roads: one continuous phase-1 road from the south frontage plus a phase-2 branch to `DH_P2`.
- MV: connected phase-1 POI→SUB→`DH_P1` and phase-2 SUB→`DH_P2`, with matching graph edges.
- Verified locally from the written IFC: geometry/pset extraction, wetland buffers, setbacks, footprint cap, H-1 separation, noise limits, berm screening, retention sizing, phasing, and cost caps.
  - Phase-1 cost: ~303.93 ≤ 314
  - Full-build cost: ~460.05 ≤ 473
  - Full noise: R1 ~39.17 dB, R2 ~38.56 dB ≤ 42.35 dB
  - Retention: 2300 m² ≥ required ~1670 m²

Assumption: per the brief prose, the program is interpreted as two data halls total—one per phase—with `DH_P2` being the single phase-2 data hall despite the program `count` field.