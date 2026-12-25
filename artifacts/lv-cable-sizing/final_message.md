Delivered `output/submission.zip` containing the five required top-level files:

- `wire_schedule.csv` — 32 circuit rows with all 27 required columns.
- `E-621_wire_schedule.dxf` — title block for Project P-4210 / Sheet E-621 and 32 schedule text lines matching the CSV.
- `calc_book.xlsx` — sheets `front_sheet`, `duct_assignment`, `cost_ledger`.
- `constraint_register.xlsx` — 163 single-requirement register rows.
- `design_basis.md` — opening fenced JSON block plus engineering narrative.

Key design results:
- Optimized installed conductor package cost: **$150,567.80** (material $96,884.87 + labour $53,682.86), including the 6% campus quantity break (40,888 ft ≥ 38,000 ft).
- Standardized on exactly five phase sizes >#1 AWG: **4/0, 300, 400, 500, 600 kcmil**.
- Service entrance: **6 sets 500 kcmil CU** in DB-1 for the 2000 A main bus; VD load stated as 1600 A device rating.
- Duct banks: SE-1 in D1/D2/D5/D6/D9/D10, F-10 in D4/D8, F-05 in E1/E2/E3; max mutual-heating rise 31.094 K.
- Voltage-drop start at T-1 secondary lugs; no reset at K-13; all feeder chains ≤3% and all cumulative load drops ≤5%.
- Fire pump F-03 checked at locked rotor 543 A (≤15%) and running 96 A (≤5%).

Assumptions/notes:
- One copper EGC is counted per parallel set/raceway/duct.
- The 6% campus deduction is applied to both phase and EGC conductor material and labour.
- Fire pump schedule row reports the governing locked-rotor VD check (`vd_load_a = 543 A`); the running-FLA check is also recorded in the governing-constraint text and design basis.
- `termination_allowance_ft` is recorded as 8 ft per end (16 ft total applied).