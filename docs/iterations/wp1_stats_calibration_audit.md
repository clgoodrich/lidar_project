# WP1: statistics, matching and reproducibility audit (pits, pads, 9t ann712 5-fold)

Run 2026-12-08. Part of the Nature Communications remediation (`docs/plans/publication_remediation_tracker.md`).

> **Corrected later on 2026-12-08.** The CV numbers below come from the original models, whose training windows could reach held-out ground. They are optimistic. Leak-free (isolated) results are now in LEADERBOARD, section "WP1 leak-free models": pit F2 R 0.924 [0.904, 0.944], pad F2 R 0.891 [0.861, 0.918]. The pad F2 row was also wrong by one match: 0.914 was a blob-clipping artifact and 0.912 (593/650) is right.

## Goal
Answer reviewer Concerns 4 and 7 without retraining anything:
- Is the object matching strictly 1:1 and optimal?
- What is the fold-to-fold spread?
- What are the block-bootstrap CIs, FP/km², ground flagged, and the exact CV areas?

## Inputs (frozen, nothing re-tuned)
- **Out-of-fold probability rasters**: `data/9t/models/pit/unet_cv5/fold{k}/pit_prob_floor_cvfold{k}_9t_05.tif` and `data/9t/models/pad/unet_cv5/fold{k}/pad_prob_cvfold{k}_9t_05.tif`.
- **Cutoffs**: inner-val-selected F1/F2 cutoffs from `pit_cv5_per_fold_9t.csv` and `pad_cv5_per_fold_9t.csv`.
- **Fold maps**: `*_cv5_fold_assignment_9t.csv`.
- **Truth**: `qgis/annotations/annotations_proj.gpkg` (`pit_inside`, `pad`), joined to the fold manifest.
- **Polygonization**: identical to the CV scripts. Connected components of P ≥ cutoff, score = mean P in the blob, min area 4 m² for pits and 100 m² for pads. A prediction is kept only if its centroid falls in the held-out block footprint.

## Method
- **greedy**: the CV rule. Pairs with IoU ≥ τ, taken in descending prediction score, one-to-one.
- **hungarian**: `scipy.optimize.linear_sum_assignment` maximizing (IoU ≥ τ)·(1+IoU). This finds the most matches at τ, with ties broken by total IoU.
- **Spread**: mean ± SD (ddof 1), median and IQR over the 5 folds.
- **CI**: 95% block bootstrap, B = 2000. Within each fold, the 375 m held-out blocks are resampled with replacement and the pooled ratio is recomputed. Seed 20261208.
- **FP/km²**: unmatched predictions ÷ held-out block area.
- **Ground flagged**: share of valid held-out pixels with P ≥ cutoff.

## Results

Pooled over 5 folds at IoU 0.3. Hungarian and greedy are **identical in all 40 cells** (2 tasks × 2 objectives × 5 folds × τ 0.3/0.5).

| task | cutoff | recall [95% CI] | fold SD | precision* [95% CI] | fold SD | FP/km² (fold SD) | ground flagged |
|---|---|---|---|---|---|---|---|
| pit | F2 | 0.928 [0.905, 0.950] | 0.023 | 0.633 [0.580, 0.684] | 0.072 | 16.8 (5.0) | 0.13% |
| pit | F1 | 0.861 [0.829, 0.892] | 0.045 | 0.686 [0.640, 0.731] | 0.054 | 12.2 (3.9) | 0.08% |
| pad | F2 | 0.914 [0.898, 0.945] | 0.020 | 0.588 [0.546, 0.630] | 0.056 | 23.0 (3.9) | 9.91% |
| pad | F1 | 0.888 [0.863, 0.923] | 0.051 | 0.597 [0.554, 0.635] | 0.038 | 21.5 (2.8) | 8.31% |

At IoU 0.5 the recall is: pit F2 0.823 [0.788, 0.856] and pad F2 0.774 [0.740, 0.820].

\* Precision counts undrawn real features as false, so on 9t it is a lower bound in the topographic sense. Concern 6 still applies: these are features, not wells.

**CV area accounting** (`cv_area_by_fold_9t.csv`, km², 375 m blocks = 0.1406 km²):

| task | held-out per fold | inner-val per fold | train per fold | never scored (no features) | held-out total |
|---|---|---|---|---|---|
| pit | 2.81–3.66 | 2.53–2.67 | 9.98–10.69 | 4.08 (29 blocks) | 16.17 |
| pad | 3.38–3.80 | 2.81–2.95 | 11.53–11.81 | 2.11 (15 blocks) | 18.14 |

There are no buffer blocks between folds: held-out blocks touch training blocks. The inner-val split is by 375 m blocks (20% of non-held-out blocks, seed `20260727+1000k`).

## Interpretation
- **Matching (reviewer 4.5)**: the reported numbers already come from strict 1:1 matching, and an optimal assignment changes nothing. Methods can state "Hungarian-optimal 1:1; identical to greedy for all folds".
- **The ~25 FP/km² extrapolation**: on 9t the pit FP density is 16.8/km² at F2, not 25. On Tile 616591 it is higher (57 unmatched pits on 2.25 km² ≈ 25/km²). The reviewer's sparse-terrain argument still holds, because even 12–17 FP/km² swamps 1 well/km².
- **Pad recall**: the first version of the script clipped blobs at the scoring-mask edge and gained one match (594). Unclipped it gives 593/650 = 0.912, the as-run value. The annotation file had not changed.

## Audit findings that still need action (from the tracker)
1. **Normalization**: the global train-block mu/sd is reused across folds. Next step: measure the per-fold drift, or retrain with per-fold stats.
2. **Inference blending differs between settings**: uniform averaging is used for 9t OOF and Hann for Tile 616591. Next step: re-infer 9t with Hann.
3. **Pad min area differs between scripts**: 100 m² in CV and 50 m² on Tile 616591. Next step: re-score Tile 616591 at 100 m².
4. **Ensemble cutoff on Tile 616591**: the mean of the fold cutoffs, uncalibrated. Next step: AP/PR and an OOF-calibrated cutoff.

## Outputs
- `data/9t/results/wp1_rescore/pit_pad_match_per_fold_9t.csv`
- `data/9t/results/wp1_rescore/pit_pad_match_summary_9t.json`
- `data/9t/results/wp1_rescore/cv_area_by_fold_9t.csv`

## Reproduce
```
python notebooks/wellsight_v2/s5_eval/_wp1_rescore_pit_pad_9t.py
```
Runtime is about 15 min on CPU.
