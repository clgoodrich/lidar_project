# AGU poster, filled in

Built 2026-11-25 on the 2026-11-09 layout.

## Goal
Replace draft text with final text, and give every figure a numbered caption in standard scientific form.

## Inputs
- Layout and builder: `agu_poster/_make_agu_poster.py`, template `agu_poster/AGU_poster.pptx`.
- Figures: `agu_poster/figures/` from `_make_poster_figures.py`, plus the new locator map from `_make_poster_locator.py`.
- Numbers: `data/9t/models/{pit,pad}/unet_cv5/*_cv5_per_fold_9t.csv` (F2 rows, pooled by held-out count) and `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json`.

## What changed
- Title, author and affiliation filled in. Co-authors and funding are still open.
- Eight numbered figure captions and one table caption. Each states the scale, the data and the match rule.
- Table 1 headings now read Recall, Precision and IoU 0.5 recall. The earlier headings (Found, Correct, Tight fit) were plain-language stand-ins.
- Precision-recall figure now uses Precision and Recall axes and prints average precision on the curves.
- Pennsylvania map replaced by a cropped version with a redrawn 100 km scale bar and a north arrow. The old export had its scale bar and legend cut off by the crop.

## Revision 2026-11-25, style pass
- All poster text and all in-figure text set in Georgia. No bold, one text colour (charcoal) outside the header band.
- Figure 4 (map) rebuilt as a standard multi-panel figure. Panel (a) has easting and northing axes in EPSG:6346, a plain scale bar and a north arrow. Panels (b) to (d) are 50 m details with letters and 10 m scale bars. The legend is a framed box with line and fill symbols. The explanatory text that sat beside the insets moved into the caption.
- Processing chain redrawn as a plain flow chart, square boxes with thin outlines and no fills.
- The seven-layer thumbnail strip was removed. Its labels were too small to read at poster distance, and the layers are named in the text. Figures were renumbered 1 to 7.

## Numbers checked against source (2026-11-25)
| Sign | n | Recall (IoU 0.3) | Precision | IoU 0.5 recall | AP (IoU 0.3) |
|---|---|---|---|---|---|
| Pits | 503 | 467 = 92.8% | 0.633 | 82.3% | 0.818 [0.778, 0.857] |
| Pads | 650 | 593 = 91.2% | 0.587 | 77.4% | 0.745 [0.703, 0.789] |
| Roads | 735 segments | 98% | not object-scored | not applicable | not applicable |
Roads come from the v19 deck and LEADERBOARD. They were not recomputed here.

## Open before printing
1. Co-authors, and funding text in the footer.
2. QR code target.
3. Credit for the aerial photograph in Figure 2. It comes from `RemoteSensing_option2.pptx` and its source is not recorded.
4. The script's overflow estimate still warns on the right column. The PowerPoint render fits.

## Reproduce
```
python agu_poster/_make_poster_locator.py
python agu_poster/_make_poster_figures.py
python agu_poster/_make_agu_poster.py --mockup
```
Output: `agu_poster/agu_poster_filled_44in.pptx` (about 22 MB, under the 100 MB limit).

## Revision 2026-11-26, RRIM base image

Figures 3 and 4 now sit on the red relief image map (`data/9t/derived/05/rrim_openness_9t_05.tif`) instead of the hillshade. The RRIM is teal and brown, so the overlays changed to blue (pits), yellow (pads) and white (roads). They are set as `MPIT`, `MPAD` and `MROAD` in `agu_poster/_make_poster_figures.py`. The PR curve and fold figures keep the old palette. The Figure 3 and 4 captions name the base image and the colours. The Figure 4 caption was cut to two lines. Not yet run through the colourblind validator.

## Revision 2026-11-26, labels, scale bars and headings

Text removed from Figures 2 and 3 (the panel names now sit in the captions). All scale bars in Figures 3 and 4 use one standard form, `sci_scalebar()` in `agu_poster/_make_poster_figures.py`: alternating black and white blocks, ticks at 0 and full length, black text on a small white box. Figure 2 has no scale bar because the pixel size of the source images (from `RemoteSensing_option2.pptx`) is not recorded. Section headings are now Introduction, Study area and data, Well signatures, Methods, Validation, Results, Conclusions. The main-finding line states the numbers: 93% of pits and 91% of pads.

## Revision 2026-11-26, technical text
- Methods now states the model and training: four-level U-Net (base 32, about 8 M parameters, batch norm), focal cross-entropy (gamma 2), class weights 0.05/0.475/0.475 (pits) and 0.15/0.85 (pads), 128 m and 192 m patches with 30 m and 40 m jitter, D4 augmentation, AdamW lr 1e-3, wd 1e-4, cosine, 40 epochs, batch 16. Roads: 1 m, road/drainage/background, road weight 0.72. Source: `notebooks/wellsight_v2/s3_train/_pit_unet_cv5.py`, `_pad_unet_cv5.py`, `docs/iterations/road_unet_1m_recall.md`.
- Validation states block split, inner validation set (20% of remaining blocks) for epoch and cutoff, and the F2 objective.
- Results gives counts (467/503, 593/650), AP with bootstrap intervals, and the IoU 0.3 to 0.5 drop.
- Body text 30 pt, captions 26 pt, to fit. Figure heights reduced.
- Not checked: the pit class names (floor, rim) are read from `pit_inside`/`pit_outside` in the CV doc.

- 2026-11-26: Figure 7 (precision-recall plot) removed from the poster. AP and its intervals stay in the Results text. IoU definition moved into the Table 1 note. Results text says pad recall at IoU 0.5 drops because the pad/wide-road boundary is arbitrary.

## 2026-11-26 revision: larger hero, transfer figure on tile 613590

- Hero (Figure 4) window cropped to 750 x 312 m (aspect 2.4) so panel (a) fills about 62% of the figure width. Details b to d moved to a column beside it.
- New Figure 5, `agu_poster/figures/poster_transfer_613590.png`. The 9t-trained pit and pad models run unchanged on tile 613590 (pit and pad training scripts do not read 613590). Predictions are the argmax class-1 masks in `data/613590/derived/inference_05/{pit,pad}_argmax_613590_05.tif`, drawn on `rrim_openness_613590_05.tif`. Hand outlines come from `pit_inside` and `plat`. Annotation covers about 70% of that tile and only 36 rims against 153 floors (`data/613590/results/annotation_coverage_613590_vs_9t.json`), so no precision or recall is given.
- Removed the processing-chain diagram (old Figure 5) to make room. Body text 28 pt, `CHARS` 74. Figures renumbered 1 to 5.
- Script: `agu_poster/_make_poster_figures.py` (`fig_transfer`), `agu_poster/_make_agu_poster.py`.

Later on 2026-11-26: Figure 5 replaced by grey-scale probability maps, `agu_poster/figures/poster_prob_maps_613590.png`. Three 400 m panels of tile 613590: relief image with hand outlines, pit probability (`pit_prob_floor_613590_05.tif`), pad probability (`pad_prob_613590_05.tif`), linear grey scale 0 to 1, not rescaled. Pad probability shows faint square seams where inference patches meet. Maker: `fig_probmaps` in `agu_poster/_make_poster_figures.py`. `poster_transfer_613590.png` is kept but not placed.

## 2026-11-27 revision: four-panel hero (aerial, RRIM, pad probability, pit probability)

- v1 saved first: `agu_poster/agu_poster_filled_44in_v1_20261126.{pptx,pdf}`, preview `agu_poster_filled_preview_v1_20261126.png`, scripts `_make_agu_poster_v1_20261126.py`, `_make_poster_figures_v1_20261126.py`.
- Hero is now `agu_poster/figures/poster_hero4_9t.png`: 400 m window at (620200, 4594550), chosen as the window with held-out coverage for both tasks and the most drawn pits and pads (at least 6 and 3). Aerial is NAIP 2022-06-19 (0.6 m, Planetary Computer). Probability maps are out-of-fold: each pixel from the fold model that never saw its block, Hann blended with `_dl.predict_array`. Hand outlines sit on (c) and (d).
- Error strip `figures/poster_errors_9t.png` (found, missed, unlabelled, F2 cutoff) moved to Results. 613590 figure `figures/poster_prob_maps_613590.png` now shows the Hann-blended mean of the five fold models and sits in column 1.
- Table 1 gains "ground flagged": 0.13% pits, 10% pads (computed from out-of-fold rasters at F2 cutoffs over 1,547 ha), 5.0% roads (older single-split). Takeaway changed to pits recall with 0.13% flagged.
- Text cut to about 600 body words. Methods is a spec table plus short text. No bold, per the earlier instruction.

Naming 2026-11-27: on the poster tile 9t is "Area A" (tile block 17TPF619593, 619500-624000 E, 4593000-4597500 N) and tile 613590 is "Area B" (17TPF613590, 613500-618000 E, 4590000-4594500 N). Official names are the 1.5 km USGS tile files USGS_LPC_PA_WesternPA_2019_D20_17TPF<XXXYYY>, project PA_WesternPA_2019_D20. Repo and scripts keep 9t and 613590.

Prior work added 2026-11-27: Gorantla et al. 2024 (NETL AGU poster) and Sams et al. 2018 (NETL Pioneer Run poster) now in the Introduction and References. CITATIONS.md years corrected (Sams 2018, Gorantla 2024).

## Revision 2026-11-29, outside review

Applied after a pasted review of the rendered poster. Each point was checked against the builder before changing anything.

Changed:
- Headline now leads with the larger benchmark: "Lidar finds 93% of well pits under forest while flagging 0.13% of ground (98% on an unseen tile)". The first version of the longer wording wrapped to three lines and hit the hero figure, so it was shortened.
- Table 2 now shows Area A (five-fold cross-validation: pits 93% / 63% / 82% / 0.13%, pads 91% / 59% / 77% / 10%, roads 98% / none / none / 5.0%) above Tile B (pits 98% / at least 52% / 94% / 0.14%, pads 88% / at least 54% / 67% / 11%). Note rewritten with the counts (503 pits, 650 pads, 735 road segments; 62 pits, 86 pads). First column widened so labels stay on one line.
- Roads: one Results sentence (not labelled on Tile B; 735 held-out Area A segments, 98% recovered, 5.0% of ground flagged).
- Data text no longer quotes the all-area counts (712 and 995); it gives Area A and Tile B counts.
- Methods: "batch 16 (8 for pads)". The pad trainer defaults to batch 8 (`_pad_unet_cv5.py` line 218); the pit trainer to 16.
- Reference typo: double period after Ronneberger removed.
- Figure 1(d): pit outlines lighter blue (#5FB4E0, width 1.5) so they show on the black probability map. Figure 1(b): north arrow is black on a white box, like the scale bar.
- Figure 2: study-area box and label added. The box position is estimated from Area A's latitude and longitude relative to Erie, because the source export has no georeference; confirm it by eye.
- Figure 4: type, scale bar and outline widths enlarged and the figure given more height. The panels are still side by side: stacking them needs about 5 more inches in column 1, which is full.
- Figure 6 caption: blue fill is the model pit, blue outline is the hand-drawn pit floor.

Not changed, and why:
- The review said Figure 2 lacks a scale bar. It already has a 100 km bar.
- The review said the blue outline in Figure 6 is the hand-drawn pit rim. The code draws `pit_inside`, the pit floor, so the caption says floor.
- The review said the North arrow in Figure 1(b) was black on dark ground. It was already white; it is now black on a white box.
- Figure 2 base-map credit is still open: the source of the satellite base map is not recorded.
- The "tile with the most hand-drawn pads in that region" sentence in Testing Area is unchanged. It discloses how Tile B was chosen, which is the selection-bias point; it needs your confirmation that it is accurate.
- The 98% versus 93% gap (62 pits against 503) is a small-sample caution. The binomial 95% interval for 61 of 62 is roughly 91% to 100%, which includes 93%.

Reproduce: python agu_poster/_make_poster_locator.py; python agu_poster/_fig_tile616591_poster.py; python agu_poster/_fig_hero_tileB_naip.py; python agu_poster/_make_agu_poster.py --mockup; then export the .pdf and preview through PowerPoint.
