Delivered: `/filesystem/CFDME-2025-041_resolution_note_revA.docx` (3-page Word memorandum addressed to Marguerite Falk, PE).

Key points in the note:
- **D*/dx lands at ≈30, not 7.5** — D* = 3.76 m (recomputed 3.74 m), but the representative cell size in the two-level fire-source refinement zone is 0.125 m (not the 0.5 m background), so D*/dx = 30.1. This is above the QA rev 3 §5.1 band of 5–10 (over-resolved/wasteful, not under-resolved).
- **Acceptance can rest only on the Pope criterion (84% ≥ 80%)**, not on D*/dx. Because both criteria are the default expectation for AHJ/life-safety work, accepting Pope-alone and the over-refined mesh requires Marguerite’s documented decision.
- **The 84% resolved-TKE figure is spatially inside the refined buoyancy-dominated region** (probe at 0.75 D* above source top, ≈2.92 m AGL), so it pairs with the 0.125 m cell size/index of ≈30. The record lacks the required averaging-window/probe documentation.
- **D* uses standard 20 °C reference air, not the site 35–42 °C envelope.** Site-consistent correction changes D* only to ≈3.7–3.9 m (≈29–31 at dx = 0.125 m), so the band failure is driven by cell size, not ambient basis.
- **Item 4 cannot close as written.** The note sets out what would settle it on existing files: corrected Verification body, three-grid table moved to an appendix as sensitivity only, Marguerite’s Pope-alone/over-band decision, and reconciliation of the run of record (the reported 1461 K / 12.4 m/s and 84% are in the fluid-only study; the only solver log is a steady RANS k-epsilon attempt).

Assumptions noted in the document: site pressure ≈92 kPa is inferred from the ≈750 m elevation in the wind-load memo (not in the met CSV); D* file value 3.76 m is used with the 3.74 m recomputation noted.