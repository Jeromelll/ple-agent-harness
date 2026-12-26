Delivered the signed Word technical note:

**`/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx`**

It is dated **10/10/2025**, on The CFD ME letterhead, with reviewer sign-off (Marguerite Falk, PE), stamp block (Gordon Selby, PE), and the verbatim stamp boundary language: *“CFD thermal analysis only. Fire-resistance rating certified separately by others.”*

Key dispositions recorded:
- **Attempt 3 rejected** as a steady solution; **no fourth steady attempt authorized**.
- Residual plateau is the **physical puffing mode**, not convergence stalling: expected **0.87 Hz / 1.15 s**; run showed **0.87 Hz / 1.15 s** — **0.41%** difference on unrounded values, **0.00%** at two-decimal reporting precision.
- **No steady solution exists** for this problem under Modeling Standard rev 4 §4; the delivered DWA-derived setup is non-conforming in solver, turbulence, combustion/radiation, freestream, wall/CHT, schemes, and time control, with corrective configurations identified.
- Authorized transient LES run: **Case 3.1-B (240 degrees, 8 m/s at 20 ft)**, with authorized time-control block: **endTime 31.09 s**, **writeInterval 0.0460 s**, **maxCo 0.9**, **maxDeltaT 0.01 s**, **adjustTimeStep yes**, **writeControl adjustableRunTime**; all differences from Mulshi’s delivered block tabulated with both values.
- Mesh/verification scope: production mesh **11,214,862 cells**, 5 cell zones, checkMesh OK; verification covers mesh quality, **D*/dx = 7.52**, and study-grid **Pope 84%**, but not the production-mesh Pope check, conjugate wall/tie resolution, or thermal response.
- Cost on the firm projection basis: **4 h 28 min** per authorized case; **26 h 49 min** for the six-case matrix — but the basis **cannot be met** because the rate is from the fluid-only study grid, not the production mesh, and solver stack/core count are not matched. Figures are therefore **indicative only**, not a valid commitment. Attempt 3 consumed **6 h 41 min**, which is **2 h 13 min more** than one authorized case; only the mesh/geometry, inlet/site/source definition, and diagnostic puffing-period evidence carry forward — not its RANS fields or time-control block.

Assumptions noted in the note: the **8.00 s** startup clearing time from the fine-grid study; end time taken as **31.09 s** to cover 20 exact periods (the rounded-period 31.00 s gives only 19.92 exact periods); write interval **0.0460 s** is the largest four-decimal interval guaranteeing 25 samples per 1.15 s period.