The final submission package is complete and verified. Summary of what was delivered to `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip`:

- `CT_SCHEDULE_CUP.dxf` — CUP 4 × CTX-0600-S, 1800 gpm, reset 65 °F floor / 11.25 °F offset, COC 4.14, DE-2, SS-304, premium 20 hp motors, 4 cell outlines in CUP-S1/S2.
- `CT_SCHEDULE_ANNEX.dxf` — ANNEX 4 × CTX-0900-S, 2846 gpm, reset 75 °F / 9 °F, COC 4.72, DE-2, SS-304, premium 30 hp motors, 4 cell outlines in ANNEX-S1/S2.
- `CT_SCHEDULE_LAB.dxf` — LAB 3 × CTX-0900-H, 2025 gpm, reset 58 °F / 9 °F, COC 3.87, DE-2, SS-304, premium 20 hp motors, 3 cell outlines in LAB-S1.
- `CT_CALC_CUP.xlsx`, `CT_CALC_ANNEX.xlsx`, `CT_CALC_LAB.xlsx` — five-sheet workbooks (DesignPoint, OffDesign 180 rows summing to 8760 h, WaterBalance, Energy, LifeCycleCost).
- `constraint_register.csv` — 152 requirement rows with document/clause/value/items bound; no superseded or cancelled document is cited as authority.
- `design_basis.md` — governing documents, conflict resolutions, weather/evaporation/LCC methods, governing constraint lines, and judgement calls.

Key results:
- CUP: peak 514.02 kW, annual LCC makeup 8,401 kgal (LOSS-FACTOR), NS ≈ +$245,639; governing constraint structural capacity (margin 0.0250).
- ANNEX: peak 586.42 kW, annual makeup 12,599 kgal, NS ≈ −$193,347 (best compliant 4-cell design versus the 3-cell basic design); governing constraint water allocation (margin 0.00008).
- LAB: peak 635.12 kW vs 641.14 kW adjusted MCC-R3 spare, annual makeup 14,507 kgal, NS ≈ +$293,873; governing constraint electrical capacity (margin 0.0094).

Assumptions recorded in the design basis: LOSS-FACTOR is declared for the workbook water balance and allocation checks while LCC water costs use SATURATED-EXIT per EC-01 paragraph 6; missing wet-bulb observations in the station record were excluded; COC is rounded down to two decimals below the computed PSI-5.60 maximum.