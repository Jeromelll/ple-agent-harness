Delivered `/filesystem/final_batch4__electrical_task8_electrical_specs__blind/output/submission.zip` containing:

- `specs/` — six tailored UFGS-derived DOCX sections:
  - 26 05 73 POWER SYSTEM STUDIES
  - 26 20 00 INTERIOR DISTRIBUTION SYSTEM
  - 26 24 13 SWITCHBOARDS
  - 26 32 15 ENGINE-GENERATOR SET STATIONARY 15-2500 KW, WITH AUXILIARIES
  - 26 36 23 AUTOMATIC TRANSFER SWITCHES AND BY-PASS/ISOLATION SWITCH
  - 26 51 00 INTERIOR LIGHTING
- `design_basis.xlsx` — `Sections`, `Feeders`, `ShortCircuit`, `Photometric`, `StepLoad`, `Register`, `Findings`, plus a `Summary` sheet.

Key results:
- 17 feeders sized per FDB-01 with 40% fill, 3%/2% voltage drop and ampacity limits satisfied; LE1 raceway corrected from 1.25 in to 1.5 in EMT and recorded as a model finding.
- Short-circuit ratings from SCB-01 with UP-4410 Rev 2: MSB 18 kA; HM1 14 kA; H1A 18 kA; H2A 14 kA; ATS-E 18 kA; HE1 14 kA; ATS-L 14 kA; LP1A/LC1/LE1/LP2A 10 kA.
- Photometric model defects corrected for Rooms 102, 116, 140, 198, and 280; whole-building interior LPD reduced from 0.294 to 0.269 W/ft² (limit 0.285).
- Generator step-load sequence uses 3 steps with max 10.55% dip and 1.44 s recovery; total running load 144 kVA / 115.2 kW ≤ 150 kW.
- `Register` contains 125 governing requirement records; `Findings` records 14 defects/inconsistencies and their corrections.

Assumptions/ambiguities: where the guide specification contained non-critical blanks without project data, they were resolved to “as indicated” or to the governing project value; all bracketed choices, blanks, and specifier notes were removed. The retained guide text was tailored for Army design-bid-build and non-project systems were removed.