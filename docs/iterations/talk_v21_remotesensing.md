# Talk v21: shortened deck in the RemoteSensing_option2 format

Goal: put the contents of `docs/presentation/WellSight_Presentation - shortened.pptx` into the format of `docs/presentation/RemoteSensing_option2.pptx` (white slide, red band and UH logo along the foot, Calibri), with numbers and figures brought up to the current data (the AGU poster).

Output: `docs/presentation/v21_remotesensing/RemoteSensing_option2_v21.pptx` (45 slides).
Scripts (all in `docs/presentation/v21_remotesensing/`): `_build_v21_remotesensing.py` (deck), `_build_pipeline_v21.py` (pipeline figure), `_build_tileB_figs_v21.py` (Tile B figures).
Figures: `docs/presentation/v21_remotesensing/figures/pipeline_diagram_areaA.png`, `tileB_locator_areaA.png`, `tileB_pits_rrim_vs_prob.png`, `tileB_pads_rrim_vs_prob.png`; Tile B detail slide uses `agu_poster/figures/poster_pred_tile616591.png`.

The "template" holds no real layouts: the red band and logo are shapes drawn on each slide, so the build copies those shapes onto every slide and shrinks the content above the band.

## What changed from the shortened deck
- Test area: old tile 613590 replaced by Tile B (17TPF616591, unseen in training; 62 pits, 86 pads drawn). `9t` is now "Area A", as on the poster.
- Tile B numbers (`data/613590/results/tile616591/summary_tile616591.json`): pits recall 98% (61/62), 94% at IoU 0.5, precision at least 52%, flags 0.14%; pads 88% (76/86), 67%, at least 54%, flags 11%.
- Area A cross-validation numbers match the poster: pits 93% (467/503), precision 63%; pads 91% (593/650), 59%; roads 98% (722/735), flags 5.0%.
- Lidar: leaf-off Nov 2019 to Mar 2020, 2.7 ground points per m2 (docs/analysis_log.md measured), 0.5 m DEM, seven terrain layers. Old text said 2018 to 2020, about 4 points per m2, 1 m DEM.
- Pipeline diagram rebuilt with those values.
- Limits and Next slides rewritten (Next: further field checking, other oil and gas fields, methane emissions).

## Dropped
- Shortened slides 35 and 36 (roads and drainage on 613590): Tile B holds no road or drainage labels, and road models were trained with 613590.
- Template slide 3 (pipeline and results bullets): now the Pipeline Overview and "What the numbers say" slides.
- Shortened slide 1 (title): the template title slide is used.

## Not changed, check by eye
Figures baked from old data that still carry old labels or numbers: study-area map, annotation maps, split and network diagrams (Area A, unchanged data), the NISAR slide, and the references and appendix tables (only density and DEM resolution edited).
