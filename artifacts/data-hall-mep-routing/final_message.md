Delivered the complete IFC4 coordination model and supporting files:

- `output/solution.py` — self-contained, deterministic ifcopenshell script; writes the IFC to `sys.argv[1]` or default `output/model.ifc`. Runs in ~1.2 s with no PNG reads.
- `output/model.ifc` — 274 contained elements, EXPRESS-rule validated with `express_rules=True` (no errors).
- `output/reconciliation.json` — optional drawing-note reconciliation log.

Model content:
- 128 racks (`IfcFurniture` / `USERDEFINED` / `"Rack"`), 22 CRAHs, 6 PDUs, 6 structural columns, access floor, 4 containment roof panels + 8 doors, 79 sprinkler heads (63 ceiling + 16 in-aisle).
- Three connected service networks from entry `(0, 9900)`:
  - Telecom tray overhead, `z 2610..2737`.
  - Power busway in underfloor plenum, `z -207..-60` (25 mm clear below floor panel).
  - CHW pipe overhead, `OD 168.3`, `z 2875.85..3044.15`.
- Independent verification: 0 clashes, all rows ≥ 87 % covered within 2500 mm, all 22 CRAHs within 2500 mm of CHW, 0 CHW-in-PDU-dedicated-space violations, 460 mm sprinkler standoff satisfied, 2670 mm tray–busway vertical separation.

Assumptions recorded:
- CHW supply+return is modeled as one connected coordinated DN100 network envelope (`OD 168.3` over insulation) to satisfy the single-network connectivity gate.
- Busway is routed in the usable underfloor plenum, which also provides the required ≥300 mm tray–busway separation on the Z axis at the shared entry.
- Placement translations are written in metres while profile/extrusion dimensions are in millimetres, per the stated modelling contract.