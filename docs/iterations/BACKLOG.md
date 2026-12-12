# WellSight Backlog — "things we said we'd revisit"

Live list of deferred ideas and open follow-ups. Check this before proposing new directions. Recreated 2026-06-03 (the prior file was missing from disk).


## Derivative builder (added 2026-12-09)
From `docs/iterations/deriv_builder_rework.md`.
- Tune the breach cost cap (50, chosen without a test) and the geomorphon flatness angle (1 degree), on 9t only.
- `--ml-only` is dominated by single-threaded PDAL triangulation. Tiling the TIN would be faster but changes tie-breaking.
- `roughness_11_clean` is ready for a deliberate retrain.
- Measure `depth_in_sink` and `geomorphons` false positives over the full tile before promoting either to the model stack.

## Publication remediation (added 2026-12-08)

The live list is `docs/plans/publication_remediation_tracker.md`. Open WP1 fixes: per-fold normalization (measure drift, or retrain); re-infer 9t OOF with Hann blending; re-score Tile 616591 pads at 100 m² min area; AP/PR, calibration and calibrated ensemble cutoff on Tile 616591; road 5-fold with the cutoff chosen in inner CV.

## US county derivatives (added 2026-12-03)

From `docs/iterations/us_county_derivatives_1m.md`.
- Re-download the 37 tiles in `H:\lidar\failed_downloads.txt` (mostly Ohio, HTTP 429). Then rerun the county; only the missing blocks are rebuilt.
- ~~The PA models consume `roughness_11`, which the builder does not emit.~~ Fixed 2026-12-09: the builder now writes it. County stacks built before that date still lack it, and they are 1 m, not the 0.5 m the models trained on.
- `.venv/pyvenv.cfg` still points at the old base Python path (`AppData\...\Python313`). Recreate the venv or edit `home`, so that `multiprocessing` works without the workaround.

## Plan documents (added 2026-11-04)
Authoritative rules `docs/plans/protocol_gates_and_metrics.md`. Downloads `docs/plans/download_manifest.md`. Association and recall-gap results WITHDRAWN (wrong input), rerun after the input contract is fixed.
One plan per expansion item in `docs/plans/` (index `docs/plans/README.md`). Do P1 and P2 first. Nothing in them has been run.

## Expansion options (added 2026-11-04) — PLANNED, NOTHING RUN

Full methods: `docs/iterations/expansion_options_methods.md` (geography, modality, task, adjacent problems, scale, with an ordering table in section 8).

- Feasibility verdicts, a phased gameplan, decision gates and a handoff checklist are in `docs/iterations/expansion_gameplan_feasibility.md`. Phase A (days 0 to 3) lists tasks A0 to A9 with inputs, steps and acceptance tests.
- Done 2026-11-04. Record association on 9t (`docs/iterations/record_assoc_pits_9t.md`). Orphan records not above chance.
- Order proposed. (1) Negative classes: hearths, mill dams, quarries from our own false positives. (2) DEP record correction by snapping to detections, with a shifted-record placebo. (3) Context features from out-of-fold roads and pads. (4) Historic topo and aerial labels. (5) Warren and Forest under D20 as the same-survey neighbour, with blind pad labels. (6) Magnetometer pilot and a field campaign.
- Needs a decision. Is McKean still set aside (note dated 2026-07)? Where is the thermal feature work the pasted list mentions? No thermal work was found in `docs/`.
- Claims to re-check before a proposal are listed in section 9 of the methods file.

## NISAR review follow-ups (added 2026-10-19) — OPEN

From `nisar/docs/iterations/nisar_review_fixes_flatten_test.md`. Not fixed in that pass.

- Bright-target merge (`_nisar_bright_targets_9t.py` `merge_tracks`): links same-track points, chains
  beyond 15 m, takes position and `da_min` from different members, drops per-track positions. Keep per-track
  points and match across tracks only.
- Random controls in the bright-target summary need validity on every track, targets do not. Match the eligible area.
- Decide whether per-date gain normalisation becomes the default before `D_A`. It lifts SBT counts 30% on
  613590 track 162 but also removes real seasonal signal.
- Find why 613590 track 162 (beta dates) has mean HH power near -14 dB, 6 dB below every other track.
- RSLC calibration tables are not carried through the subsetter. Read the product metadata, then measure
  calibrated ratios by date.
- `lidar_heights()` converts NAD83(2011) to ITRF with no epoch while `datum_offset()` uses one. Make the policy one.
- Slope-motion rule (every pair coherent at 0.45) keeps 5% of pixels on 9t. Try a looser rule with explicit gaps.
- Pad-change swap test assumes decoys are exchangeable with pads. Add a pad-matched decoy set (slope, aspect, distance to roads).
- Pad-change test has never run on 613590 (0 of 995 annotated pads inside the window). Needs pad annotations there.

## NISAR compact reflectors (added 2026-10-19) — FRAMEWORK ONLY

Design: `nisar/docs/iterations/nisar_reflector_framework.md`. Python contracts:
`nisar/code/nisar_reflectors/`. No processing backend or tests run.

- Implement frozen manifest and explicit metadata/validity adapters without importing
  analysis modules that consume global command-line arguments.
- Validate datum/epoch, absolute location, point impulse response and radiometric
  conventions on 3–5 independent targets plus clutter before scaling.
- Implement native-chip HH/HV measurements and short-record persistence sensitivity.
- Implement constrained cross-track association, ambiguity records and arrangement
  descriptors; avoid connected-component chaining and untested material labels.
- Implement independent equipment truth evaluation and matched well-association
  controls with shared support, spatial splits and exported control ledgers.
- Keep legacy detectors as explicit baselines; the framework does not fix or replace
  their current code. See the design for acceptance cases before execution.

## Road driving-surface watershed (added 2026-10-01) — OPEN
See `docs/iterations/road_driving_surface_watershed_9t.md`.
- 15% of transects reach the 6 m ring on one side, meaning no slope break was found there. Decide whether to fall back to a fixed half-width on capped sides or leave them flagged.
- Flat-ground roads have no break to find. Try a cross-slope or micro-relief test, or the 0.5 m CHM canopy gap as a weak constraint.
- Tune the ring distance and slope threshold against hand-traced driving surfaces at 20–30 stations. No width truth exists yet.
- Junctions and switchbacks merge into blobs. Split them by nearest centreline if per-segment polygons are needed.
- Find why the baseline rerun after adding the pad modes gains 0.47 ha in ~120 m² slivers (109.4 → 109.9 ha). The inputs are unchanged.
- A quarter of road stations widen by more than 0.5 m when the corridor goes from 6 to 8 m. Find a corridor-independent edge rule, e.g. require an edge-strength minimum at the flood boundary.
- Model-seeded pads over-claim 119 ha. Try a stricter pad threshold, or an out-of-fold pad raster from the cv5 folds, before using model seeds in a new county.
- Hybrid pads: try band 1 m and 3 m. Pads come out 8% smaller than drawn at 2 m. Seed pads from the pad model when moving to a county without annotations.

## Operating point: choose precision against recall by policy, not by hand (added 2026-09-23) — OPEN

Plan: `docs/iterations/operating_point_policy_plan.md`. Phases 0–2 are done. Phase 3 is swept. Results: `docs/iterations/cv5_threshold_free_pr_and_calibration_pit_pad_9t.md` and `docs/iterations/operating_point_policy_sweep_pit_pad_9t.md`.

- **Phase 3 needs one user decision:** the cost ratio, a review budget (K candidates per km²), or a conformal recall guarantee. All are swept. Recommended: the review budget, which is the most stable across folds and needs no labels on a new tile.
- **CV inner-val split is not reproducible (bug, found 2026-09-23).** `_pit_unet_cv5.py` and `_pad_unet_cv5.py` build `rest = sorted(set(man.block_id.unique()) - set(held_blocks))`. 209 pits and 345 pads have no block, so the set holds NaN, and NaN makes both set order and `sorted()` process-dependent. Fold 2 logged 64 inner-val pits; re-draws gave 63 and 61. Proposed one-line fix: drop NaN before sorting. That changes future splits, so it needs a decision before the next CV retrain. Evaluation now uses leave-one-fold-out fitting and does not depend on it.
- **Features with no block are never scored by CV.** That is 209 of 712 pits and 345 of 995 pads. The LEADERBOARD headings say "all 712 pits" and "all 995 pads", but 503 and 650 are scored. Check whether these features sit off the block grid, and fix the headings.
- **The deployed pad cutoff is the worst operating point measured.** At the same 41 candidates/km², a ranked cut gives recall 0.822 and precision 0.717, against 0.640 and 0.556.
- **The deployed cutoffs disagree with CV.** `notebooks/wellsight_v2/s4_infer/_postfilter_tile_candidates.py` uses pit 0.60, pad 0.70, and minimum areas of 20 and 300 m². 158 of 712 annotated pit floors (22%) are smaller than 20 m². Not changed yet. Escalated to the user. Phase 3 replaces all four.
- **Cut the ranked list, not the pixel map.** Raising the pixel cutoff shrinks blobs until they miss IoU, so pit precision falls above cutoff 0.58. Any operating point should be a rank cut at a fixed proposal cutoff.
- **Calibrate with Platt before any cost-based cut.** Raw blob ECE is 0.17–0.20. After a leave-one-fold-out Platt fit it is 0.03–0.04. Isotonic has worse log loss on every model.
- **SMRF outlines pits worse at IoU 0.5.** Ranked ΔAP is −0.143, with all five folds negative (t −3.33). The size depends on the proposal cutoff (−0.085 under the first run's cutoffs). A second seed per arm would pin down the size.
- **Phase 4 test to run first:** does the road α bump (0.60 → 0.72) change the ranked-list AP, or only the calibration? The pixel intercepts here (−0.7 to −1.9) show α is shifting scores. It needs pit/pad per-pixel records like these for the road model.
- **Phase 5 is the biggest bias fix.** Every precision is a lower bound until detections are reviewed blind and stratified by score.
- **Save logits, not only one class probability,** in future CV runs. Then a true softmax temperature can be fitted.

## Grid resolution: 0.5 m may be finer than the data supports (added 2026-09-21) — OPEN

Measured on 9t, from `count_vendorground_9t_0p5m.tif`:

| | |
|---|---|
| vendor ground returns in 9t | 54,703,309 |
| ground-return density | 2.70 pts / m² |
| mean spacing between ground returns | **0.61 m** |

Void fraction by grid, same points block-summed:

| grid | cells | cells with no ground return | mean pts / cell |
|---|---|---|---|
| 0.5 m | 81,000,000 | **45.2%** | 0.68 |
| 1 m | 20,250,000 | 7.5% | 2.70 |
| 2 m | 5,062,500 | 0.7% | 10.81 |

The ground returns sit 0.61 m apart. A 0.5 m grid therefore asks for a
measurement roughly twice as often as one exists, and 45.2% of cells are filled
by interpolation. At 1 m that falls to 7.5%.

This is also the likely origin of the woven cross-hatch in the missing-ground
mask: gridding finer than the point spacing draws the scan pattern.

**What it does not invalidate.** Interpolation does not fabricate pits, and
every score was measured on held-out blocks at the same resolution. The cost is
compute and a noisy input, not a wrong answer.

**The argument for keeping 0.5 m.** Pit floors average about 29 m² (503 floors,
14,659 m² on 9t), so roughly 6 m across. At 1 m that is a 6-pixel blob, and a
four-level U-Net halves the image four times — the object is gone by level 3. At
0.5 m it is 12 pixels and survives. Roads already run at 1 m and are fine; pit
floors are the class with something to lose.

**Queued test.** Re-run `_pit_unet_cv5.py` at 1 m over the same five spatial
blocks, same labels, same channels, same schedule, and compare recall directly.
Only that settles it. Time one epoch by wall clock before sizing the run —
`--time-one-epoch` under-reported the roaddrain rate by 1.8x (339 s predicted,
651 s measured) and that mistake has now been made twice.

## Scan-angle ground cut (added 2026-09-18) — OPEN, and the biggest one here

The PA WesternPA 2019 D20 **March-2020 flight block** discards every at-ground
return beyond 18 degrees off nadir — roughly **1 M per tile**, measuring
0.065–0.067 m RMSE against neighbouring flight lines, inside the QL2 spec of
0.10 m. Details in
`docs/iterations/nonground_classification_and_scan_angle_cut.md`.

Scoped 2026-09-19 by measuring all 258 map squares: **165 of the 177 squares in
the March-2020 block** have the cut, every one of them at exactly 18 degrees,
costing the block 190,855,059 at-ground returns. The November-2019 Venango block (16 squares)
and the McKean April-2019 block (59) do not. It is one batch of flights, not a
county and not a convention.

- ~~**Run our own ground classification and compare.**~~ **DONE 2026-09-18** on
  two tiles — `docs/iterations/smrf_ground_reclassification.md`. SMRF recovers
  1.45–1.62 M points per tile and halves the DEM void rate (15.99% → 9.97%,
  12.36% → 6.27%) without moving ground the vendor already had (0.3% of covered
  cells differ by more than 10 cm). Pit depth unchanged.
- ~~**Rebuild the feature stack on SMRF ground and re-score a model.**~~
  **ANSWERED 2026-09-19 — it does not improve detection.**
  `docs/iterations/smrf_ground_retrain_pit_cv5.md`. Full 9-square SMRF stack on
  the vendor stack's exact grid, same labels, same folds, same schedule, only the
  ground classification differs. Paired per fold, **no |t| reaches 2** on any
  metric: F1-selected recall@0.3 +0.032 (t +0.83), F2-selected recall@0.3 −0.014
  (t −1.19), and the biggest single effect is SMRF being *worse* at IoU 0.5 under
  F2 (−0.082, t −1.91). The two objectives disagree in sign, which is what a null
  looks like.
  Why, in one line: only **26.8%** of void cells are wide-angle-only, while
  **68.1%** hold near-nadir returns and still no ground because the canopy
  occluded it. SMRF closes about a quarter of the holes and that moved nothing.
  The rougher SMRF surface (train-block sd ratios 1.09–1.42 across the seven
  channels) recovers real micro-relief and retains low vegetation as ground, and
  the two appear to cancel.
- ~~**Only 2 of the 177 affected squares are repaired.**~~ **DO NOT reprocess the
  rest.** That day of compute was deferred pending the re-score above. The
  re-score says no.
- **The Data QA section is a rigour story, not a results story.** It should now
  say so out loud: we found systematic gaps, showed the missing returns measure
  as well as the kept ones, tested whether it changed detection, and it did not.
  A section that demonstrates a problem without testing whether it matters
  invites the question from the floor.
- **Do NOT fix it by promoting flags.** The reference surface is built from
  class 2, so promoting points moves the surface and re-opens the question. One
  pass does not converge.
- **CHM "corduroy" is NoData, not canopy — and it is a RENDERING bug
  (added 2026-09-19, corrected and closed 2026-09-19).** The bright parallel
  bands in `chm_300m_9t.png` are missing data. matplotlib paints NaN as the
  figure background, and on the panel's black-to-white greyscale ramp the
  background is brighter than the maximum value, so a hole renders brighter
  than 27.9 m of canopy.
  Measured by `s7_analysis/_test_chm_nodata_bands_9t.py` over the 300 m window
  at 41.49264, -79.546127:
  - **11,603 cells, 3.22% of the window.** CHM NoData and DSM NoData are the
    same 11,603 cells, **100% overlap**; the DEM has **0.00%** NoData. CHM =
    DSM − DEM, so every hole is inherited from the DSM.
  - **Zero first-returns land in a void cell.** 652 returns total against
    175,632 in the valid cells — 0.06 per cell versus 0.50, a ratio of 0.111 —
    and not one of the 652 is a first return. The DSM cell is empty because
    nothing came back to put in it.
  - **Bearing 79.0°**, against the user's hand-measured 79.4°. Bands at 4.25 m
    median spacing from 15 projection peaks (the peak count is sensitive to the
    `find_peaks` height/distance settings — treat the spacing as 3–4 m, not a
    fixed constant).
  - ~~**RETRACTED: "21% single-return on the streaks against 70% off them",
    "20 discrete GPS-time bands", "same scan angle 3.8° vs 3.6°".**~~ Those came
    from `_test_chm_scanline_streaks_9t.py`, whose mask is
    `chm >= percentile(chm, 99.3)` — by construction only cells that HAVE a
    value, the exact complement of the bands it meant to measure. It was
    measuring canopy versus ground. **Do not quote any number from that script
    or from the earlier "scanner sweeps with elevated first returns" framing.**
  - ~~**RETRACTED: bearings 121° / 135° / 139°.**~~ Wrong twice over. The mask
    was wrong as above, and both scripts applied a `(90 − ang)` conversion that
    does not belong: calibrated against synthetic lines at 0/30/45/79/120/135°,
    the projection angle **is** the map bearing, returned unchanged.
  Consequence: **CHM is not one of the seven model channels, so nothing
  downstream is affected.** Two things remain to do:
  - **`_build_derivative_panel.py` has no `set_bad`**, so every greyscale panel
    it renders shows NoData as maximum brightness. Any raster with holes is
    affected, not just the CHM. Fix the builder and re-render.
  - The vegetation-structure idea below still cannot use CHM raw — now because
    of the holes, not because of an instrument artifact.
- **Vegetation structure is an unused channel.** Canopy p95 is 1.3–2.8 m lower
  over annotated pads and pits than the forest ring around them, same direction
  on 5 of 5 feature/tile combinations, pad effect Cliff's d −0.242 over 3,427
  cells. Built from points currently discarded. Candidate input channel — but
  nothing yet shows it adds anything the existing channels do not.
- **The spatial void claim is not general.** Voids stripe with swath geometry on
  four tiles and give r = −0.04 on 615591. Do not quote "DEM voids are swath
  stripes" without that caveat.
- **`data/9t/results/nonground_classification/` is misfiled.** Three of its four
  tiles are in the 613590 block, not 9t. The repo is area-major; this should move
  or be split. Cosmetic, but it will mislead someone.

## Ground classification (added 2026-09-18) — CLOSED, with one residual

The bridging hypothesis was tested and rejected on 2026-09-18
(`docs/iterations/ground_reclassification_pit_depth.md`). Class 2 is sound inside
our pits and no depth-derived channel is damped. Two things were deliberately left
open:

- **Pits bridged badly enough that we never annotated them are outside the test
  by construction.** The experiment measures 216 floors we drew; a depression
  erased from the DEM would never have been drawn. A way to probe this without
  circularity: rebuild a DEM from class 1 + class 2 over a whole tile, run the pit
  model on it, and look at candidates that appear ONLY in the reclassified
  version. Not obviously worth it given how small the surface change was, but it
  is the one gap the current result cannot close.
- **Scope is four tiles of PA WesternPA 2019 D20 (QL2).** Nothing here transfers
  to the McKean QL1 delivery or to any future acquisition. Re-run the same script
  on a new delivery before assuming its class 2 behaves the same way — it is one
  command and about 12 minutes.

## Phase 4 rollout leftovers (added 2026-09-04)

- **`_build_pad_road_dataset.py` has no argparse and no manifest guard.** It
  ignores `--help` and runs the full build. It regenerates
  `pad_dataset_manifest.csv`, `road_dataset_manifest.csv`,
  `labels_pad_9t_05.tif`, `labels_road_9t_05.tif` and `road_chunks_9t.gpkg`
  straight into `DERIV_9T` with no way to redirect, dry-run, or refuse. Same
  footgun `_build_pit_dataset_v2.py` just fixed. Give it the identical
  `--ann` / `--out-dir` / `--force` / `--dry-run` treatment.
- **The CV5 trainers reuse a checkpoint whenever `best.pt` exists and the epoch
  count is complete** (`_pit_unet_cv5.py:317`, same in `_pad_unet_cv5.py`). The
  comment justifies it as "a deterministic product of a fold that already ran",
  which holds only while the split is unchanged. When the split moves, the
  trainer silently keeps models trained on the old one. Worked around on
  2026-09-04 by moving the stale fold dirs into `_retired/` before retraining.
  Real fix: fingerprint the manifest (row count + hash) into `train_log.csv` and
  refuse to reuse a checkpoint whose fingerprint no longer matches.
- **`annotations_proj.gpkg` still uses the legacy layer names** `plat` and
  `pit_outside`. Reads work because `_common.read_layer()` resolves them through
  `LEGACY_LAYER_ALIASES`, so this is cosmetic, but the Phase 0 notebook was
  supposed to emit `pad` and `pit_full` and did not. Either finish the notebook
  rename or delete the aliases and accept the legacy names as canonical.
- **209 of 712 pit floors fall outside the 9t reference grid** and are marked
  `unused`, up from 56 of 527. Most recent annotation work is outside this tile.
  Worth confirming which area those pits belong to and whether they should be
  driving a second tile's dataset rather than sitting inert in the 9t manifest.
- **`docs/script_map.md` has no generator any more** -- only a stale
  `tools/__pycache__/map_scripts.cpython-313.pyc` remains. The file declares
  itself a historical record that is deliberately not rewritten, so this may be
  intentional; if so, say so in `tools/` rather than leaving an orphan `.pyc`.

## Methodology-audit findings (2026-07-01) — fix before trusting/publishing metrics

Full three-part audit in `analysis_log.md` (2026-07-01 methodology-evaluation entry). Ranked:

- ~~**Post-proc tuning happens ON the test blocks.**~~ **FIXED 2026-07-02**: `_road_optimize.py` / `_pit_optimize.py` and `_unet_instance_eval.py` now select on val, freeze, and score test once (pit post-proc test F1 0.155; road extraction test F1 0.754; both splits saved in the `*_postproc_best.json`).
- **Split leakage at block boundaries.** Patches (128–256 m + jitter) read a global label raster, so train patches overlapping test blocks see test labels; Mask R-CNN/YOLO explicitly paint off-split instances into targets (`_pit_maskrcnn.py` "Full polygon set (not just split)"); road ~40 m chunks are split by midpoint so adjacent chunks of the same road straddle train/test. Fix: split-mask the label rasters or erode a patch-radius buffer at block edges; build instance targets from the split subset.
- ~~**Instance metrics have no precision column and no 1:1 matching**~~ **FIXED 2026-07-02** (`per_instance_metrics` does greedy 1:1 + precision/F1; legacy loose recall kept as `recall_loose_*`). Result: precision is 3–6% on all four instance models. **Still open: the score-threshold sweep** — thresholds (0.3; YOLO pit 0.05) were never tuned. Cheap to do: re-threshold the saved `instances.gpkg` scores, select on val, freeze, rescore test — no GPU needed.
- **GT-local eval windows hide FPs**: per-object IoU computed inside GT bbox ±6/±15 m; "Line AP" samples probs only along GT lines (it's class separability, not detection AP). Relabel and add full-region numbers.
- **U-Net trainers unseeded** (only samplers take seeds; no `set_determinism`, no loader generator) → reported numbers not reproducible run-to-run. Val patches are also re-jittered every epoch, so best-epoch selection is noisy.
- ~~**Test n / dataset-era mixing**~~ **FIXED 2026-07-02**: all four instance evals re-run on the current 65/93 test split with same-era checkpoints (pad_05 Mask R-CNN retrained same day, best = ep 3); LEADERBOARD is now single-era with old numbers quarantined in a legacy block. Still open: report binomial CIs (n = 65/93 is still small).
- **DEP-well 0.42 recall lacks a null model**: compute random-point matching rate at 25 m before citing it.
- **NISAR language overshoots**: "InSAR proven viable over PA" rests on one beta fall pair (coherence 0.50, n=1); keep the seasonal-viability framing as a hypothesis until the validated CONUS release (~Jul 2026) + a multi-pair stack.
- **NISAR GSLC stack follow-ups (added 2026-09-30).** See `nisar/docs/iterations/nisar_gslc_stack_pad_pit_seasonal_9t.md`. Against same-shape decoys, pads are 0.2–0.4 dB darker. Pits show about −0.4 dB only when the data are shifted onto the lidar. The shift comes from a weak canopy correlation, ρ ≤ 0.07. To do:
  - register each track against point targets (pumpjacks, tanks, buildings) found in the lidar DSM. This decides whether the pit signal is real.
  - add March–April GSLCs when released. That is the flooded-forest HH double-bounce test for water-filled pits.
  - ~~coherence from the saved complex windows (reappraisal option 2)~~ **DONE 2026-10-05**: null at pit scale (`nisar/docs/iterations/nisar_gslc_interferogram_pits_9t.md`). Tile coherence 0.50 HH in snow-free 12-day pairs, which suits cluster or slope motion (option 3).
  - re-run the GCOV pad test with decoys. Its −0.44 dB includes a pad-size effect.
  - **Steel, pad change and slope motion tried 2026-10-07** (`nisar/docs/iterations/nisar_wells_steel_pads_slopes_9t.md`). No usable well signal yet. Open items from it:
    - confirm the NISAR GSLC phase sign from the product specification. The summer slope signal flips meaning on it.
    - get a PA landslide inventory (PAGS) for 9t. The one on disk is in Antarctica.
    - re-run slope motion with a longer snow-free stack (2027) and test for a soil-moisture phase.
    - check the top candidate pad events against imagery or DEP inspection records. Re-draw pad decoys on open ground.
    - steel needs finer pixels or more dates. Retry when the full NISAR archive gives 60+ dates per track.
    - (2026-10-08) pit interferogram test: pit rings fall on pads, decoy rings on forest. Keep pads out of the pit ring, or draw each pit's decoys in the same setting (pad or forest). Re-run before trusting the pit-scale null.
    - (2026-10-09) fix the look direction in `_nisar_slope_motion_9t.py` (lines 155–157 assume right-looking). Use the GSLC `losUnitVectorX/Y` cubes per pixel. The aspect result now reads as downslope creep if the phase sign is "positive = toward".
    - (2026-10-09) re-place NISAR pixels on the lidar ground. Plan in `nisar/docs/iterations/nisar_regeocode_plan_9t.md`. **Stage 0 done 2026-10-09: gate failed (0 of 48 blocks within 2.5 m, features 8–12 m away from the satellite on all 3 tracks), so go on to Stage 1 (RSLC fetch).** **Stage 1 done 2026-10-09: 34 RSLC windows held.** **Stage 2 and V1 done 2026-10-10. Our re-placement reproduces NASA's GSLC: placement within 0.02 px, interferogram match 0.998. Next: lidar heights (geoid unit test first), then V2, V3 and the full stack.** **Lidar heights and V3 done 2026-10-12 on 9t: offset 9–12 m down to 1.3–1.6 m, 26 of 48 blocks within 2.5 m. Next: track 026 along-track offset (3 m, also in NASA's stack), V2, re-run the well, pad and pit tests on the corrected stack, then RSLC fetch and re-placement for 613590 and McKean.** **Leftover offsets fixed and V2 run 2026-10-13: check datum fixed, 2 bad granules dropped, dates lined up, each track tied to the lidar. 46 of 48 blocks within 2.5 m on the canopy-modelled check, 48 of 48 within 5 m on bare earth. V2 slope 1.03 / 1.27 / 1.18 (passes on 026 only).** Still open: **(2026-10-13) 9t downstream tests re-run on the corrected stack: abandoned-well lead and pad darkening gone, pit leads stay (see the plan doc). Still open: the same on 613590 (RSLC fetch first) and McKean, and a McKean pad re-check.** **(2026-10-14) 613590 fixed and re-tested: 31 of 48 blocks within 2.5 m, no well signal, pit lead repeats in direction. Open: why 613590 is weaker than 9t (held-out blocks 3-6 of 8), V1 on 613590, McKean (RSLC fetch, track 098 in UTM 18), a fixed-in-advance pit test on fresh data.**
      - re-run the well, pad and pit tests on the final 9t stack (`nisar/derived/9t/nisar_slc_lidar_5m/`). Add the `source` switch to `load_complex` first.
      - every GSLC loader must drop `BAD_DATES` through `_nisar_area.usable()`. Earlier track 026 results on all 3 areas include 2026-09-08, and McKean's include 2026-07-22.
      - every NASA GSLC stack mixes beta and provisional dates, which sit 3.2 m apart in slant range (4–7 m on the ground). Re-run multi-date GSLC results only on lined-up stacks.
      - RSLC fetch, lidar heights, line-up and per-track constants for 613590 and McKean.
      - report the provisional range offset (2.0–3.9 m long in slant range on 9t) and the track 026 along-track jumps (0–7.7 m) to the NISAR team, with the numbers in the plan doc.
      - find out why the V2 slope is 1.18–1.27 on the ascending tracks.
    - (2026-10-12) other areas, from `nisar/docs/iterations/nisar_area_extension_613590_mkf.md`:
      - abandoned wells beat decoys for steady bright targets in all 3 areas (p 0.063 / 0.21 / 0.017). Fix one test in advance and check it on fresh dates or a 4th area.
      - slope motion in McKean: compare track 162 against 098 (090 misses McKean).
      - McKean pads are annotated in two clusters only. Annotate the rest, or keep decoys inside the annotated clusters.
      - McKean lidar covers 58% of the window. Fetch the missing B19 tiles, or build from `F:/lidar_project/consolidated/lidar_all/mckean_full.las`.
      - steady-target counts scale with how few dates a track has. Require a minimum date count, or scale D_A, before comparing tracks or areas.
    - (2026-10-08) check the 8 two-track bright targets in `nisar_bright_targets_points_9t.gpkg` against imagery. Find out why track 090 gives six times more targets than track 162.
- **NISAR GCOV pad test, follow-ups (added 2026-09-26).** See `nisar/docs/iterations/nisar_gcov_pad_vs_forest_backscatter_9t.md`. The single January beta image gives a faint pad signal: open pads are about 0.8 dB darker in HH. The open/closed control is also weak (HV AUC 0.62). To do:
  - repeat on a leaf-on or fall snow-free GCOV granule
  - average several dates to beat speckle
  - measure the ~10 m E / 5 m N beta misregistration against a sharp target, not canopy correlation
- **Barlow builder**: pin EDI package revisions at fetch time (currently auto-newest → provenance drift); fix flow-accum nodata→0 leak (`np.clip` turns nodata into log1p(0)=0 valid values); document the vertical-datum assumption (all three epochs ellipsoidal — constant offsets are absorbed by the DoD median-bias correction, but say so); curvature is profile (WBT) vs Barlow's ArcGIS standard curvature — a deliberate, documented deviation to keep.

## Pit/pad scoring + annotation (added 2026-08-04)

Full results in `docs/iterations/centroid_matching_pit_pad_9t.md`.

- **[DEFERRED 2026-08-04] Review the 187 unreviewed pit candidates.**
  `data/derivatives/eval_9t_centroid_matching/pit_candidates_filtered_heldout_9t.shp`.
  Pads went precision 0.623 -> 0.898 on a complete review; pits have had none, so
  the 0.72 vs 0.90 gap in the abstract is review effort, not model quality. User
  explicitly held this for another time.
- **Retrain the pad model.** Pads were never retrained. The 277 confirmed pads
  are scoring evidence only and are unused as training signal.
- **Rebuild pits on 503.** The retrain used the 12:35 label raster (471 in 9t);
  32 more floors and 37 rims arrived at 12:59, after it started.
- **`e1423n2235` (McKean) as a second block.** 56 annotated pits already sit
  there with a full 1 m derivative stack but no label raster or manifest, so they
  train nothing. This is the cheapest route to the held-out-TILE score that
  `benchmark_context_what_counts_as_good.md` ranks as the top methodology fix.
- **[METRIC] IoU is retired for pits and pads**, retained for roads. Centroid
  matching per Fiorucci et al. 2022 / Lidberg et al. 2024. Any older doc quoting
  pit/pad IoU recall is on the superseded metric.
- **Recall-from-verified-detections is circular** and must never be quoted.
  Precision may use confirmed detections; recall needs an independently drawn
  reference set. Applies to `well_head_pts_reprojected.gpkg` too — see the ICP
  circularity finding.
- 4 rims with no floor and 1 floor with no rim remain inside 9t.

## Road label coverage (added 2026-07-29) — HIGHEST PRIORITY for roads

Full results in `docs/iterations/road_bold_vs_faint.md`.

- **[PARTLY DONE 2026-07-30] The faint road class had ~zero labels.** The user
  added **159 lines / 15.55 km** to `roads.shp` inside 9t; faint exemplars
  present in the layer went 0/21 -> 18/21. The bold/faint cut now validates at
  **94.1% grouped CV** and the network splits 57.0% bold / 43.0% faint. Still
  open: the model remains blind to the class — exemplar-matched faint segments
  score **0.037** mean P(road) against 0.855 for bold. **Retrain the road model
  on the extended `roads.shp`** and re-measure; that is now the top road task.
- **[CRS ALERT 2026-07-31] Audit every read of `drainage.shp`.** It is stored in
  **EPSG:6346 with no `.prj`**, unlike `roads.shp`/`bold_roads.shp`/
  `faint_roads.shp` which are unprojected. The project-wide
  `set_crs(4326).to_crs(DST_CRS)` idiom therefore mangles it silently — length
  reads 0.00 km instead of 45.04 km, no exception. The road model uses drainage
  as a **negative class**, so any trainer applying that idiom placed its
  negatives at garbage coordinates. Also 986 of 2777 records have null geometry.
  Check `_road_unet*.py` and the drainage retrain before trusting those runs.
- **Inspect segment `f0058` at 622846.8, 4593369.5 (EPSG:6346).** Faint-labelled
  but sits inside the bold cluster on every trough metric (`opos` -3.43,
  `incision` 0.78 m > bold median 0.487) while scoring P_road 0.0007. Its only
  sibling on parent line 8 is flat (`opos` +0.08), so the line crosses something
  incised rather than following it. Likely a gully or ditch in the faint
  exemplar set. The `drainage.shp` test was inconclusive — nearest drainage
  annotation to any exemplar is 142 m, so that layer does not cover this ground.
- **Add 3 features to the bold/faint panel** (swept 2026-07-31, full table in
  `analysis_log.md`): `berm_min_m` (δ +0.964, beats `incision_depth_m`),
  `sgres19_zcontrast` (δ -0.963, raster never sampled), `raniso_zcontrast`
  (δ +0.862, replaces the quantised `roughness_11`). Low priority — all three
  correlate 0.72-0.86 with `opos_zcontrast`, so they add little to a
  single-feature cut. They matter only if the classifier goes multivariate,
  which at n = 79 labelled segments it should not yet.
- **Find a non-geometric channel.** Every feature that separates bold from faint
  is measuring the same trough. `intensity_ground` was the one surface-material
  candidate in `tiles/9t` and it fails (δ -0.200, p = 0.12). Nothing currently
  measures compaction, surface material, or vegetation regrowth. This is the
  actual limit on the panel, not the number of terrain derivatives.
- **`tread_flat_m` has a backwards sign** (bold rougher, 0.084 vs 0.035, δ
  +0.808). Suspect the |d| <= 2 m window catches the cut walls. Fix the window
  and retest before using.
- **Extend the faint labels beyond 9t.** 9t is one landscape, one survey, one
  annotator. Nothing here is known to transfer.
- **Every published road metric is bold-conditional.** The 0.754 extraction F1,
  [[road_unet_1m_recall]] recall figures, and the alpha tuning in
  [[road_recall_alpha_fix]] were scored against `roads.shp`, which contains only
  bold roads. Re-state the restriction or re-measure once faint labels exist.
- **The 613590 added roads are probably this class.** 373 lines / 37.68 km the
  user drew as model misses. Check their morphology against the faint profile
  before treating them as ordinary hard positives — if they are the faint class,
  they are the seed of the missing label set.
- **Resolve the pad confound.** All 8 bold exemplars touch an annotated pad
  (`dist_pad_m` = 0 vs 126 m for faint), so bold-vs-faint is entangled with
  pad-adjacent-vs-not. Label bold roads away from pads and faint roads at pads
  to break it.
- **[DONE 2026-07-30] Grow the exemplar set.** Superseded by matching exemplars
  to `roads.shp` segments: 79 matched segments (37 bold / 42 faint) instead of
  29 lines, which supports grouped cross-validation. AUC 0.990, CV 94.1%.
- **The 3 orphan faint exemplars.** 18 of 21 faint exemplars now match a
  `roads.shp` line; 3 remain 54.9-107.2 m from anything. Either they are a
  different feature type or they are still unannotated roads. Check them.
- **CHM is unusable as a median.** `chm_9t_05` is zero-inflated (tile median
  0.091 m, p99 25.8 m). Any analysis wanting canopy must use a cover fraction
  (CHM > 2 m) or a high percentile. Audit prior uses of CHM medians.

## Road expansion / drainage (added 2026-07-29)

Full results in `docs/iterations/drainage_review_613590.md`.

- **Fetch LAZ for the 10 unbuildable westernpa_d20 blocks.** 604608, 609608,
  613608, 618591, 618608, 622591, 622594, 622599, 622603, 622608 have DEMs on
  disk but no source LAZ, so `enumerate_blocks` skips them and no water mask
  (or any class-9 product) can be built. Water coverage is 15/15 of *buildable*
  blocks, not 25/25. This gates water masking on 40% of the Venango footprint.
- **Apply the water mask inside the road pipeline, not just as a diagnostic.**
  `water_banks` removes 22.2% of 613590's human-rejected road segments at zero
  cost to real roads. Decide whether it belongs as a `to_mask()` gate in
  `_road_optimize.py`, an extra U-Net input channel, or a training negative —
  the project's fix-in-training preference argues for the last.
- **Regenerate the 613590 road review from the corrected model + water mask.**
  55% of the current deletions are already fixed by `road_unet_1m_corrected`
  and 22% are water, so most remaining review effort is redundant. Write to a
  new `review_r2/` so in-progress edits survive.
- **Review the 613590 drainage package** (`review_drainage/`, 1,131 segments /
  30.60 km) and draw missed channels into `added_drainage_613590.gpkg`, then
  ingest as a corrections block mirroring `_build_road_corrections_613590.py`.
- **clDice drainage retrain.** The vectorized drainage is fragmented — many
  short disconnected stubs instead of connected downhill networks. Topology
  failure, not placement failure. clDice won the connectivity pole in
  [[road_sweep_202607]] and suits drainage better than roads (it was designed
  for tubular connected structures); the loss is already implemented in
  `_road_sweep_202607.py`. Deliberately NOT fixed by post-hoc bridging — an
  invented channel taught as a positive is worse than a gap drawn by hand.
- **Re-check other extraction params inherited across tasks.** The 100 m island
  filter cost drainage 27 points of completeness purely because it was carried
  over from roads. `_road_optimize.py`'s other stages (spur prune, min_px,
  hysteresis bounds) were tuned for roads too and are reused unaudited wherever
  a new linear feature is vectorized.
- **Drainage labels exist for 9t only.** `drainage.shp` spans x 620,659–624,000;
  any block outside that runs the drainage class unsupervised (`gt_dist_m` is
  null for all 1,131 613590 segments). Consider per-region drainage labels or a
  hydrology-derived weak label (flow accumulation) as a substitute.
- **The road sweep tiebreak is still open.** `cldice` vs `boundary` through
  `_road_optimize.py` extraction vs the 0.754 test F1, per
  [[road_sweep_202607]]. Blocked on nothing — `_road_optimize.py` hardcodes
  `MODEL_DIR_NAME` and needs a `--model-dir` flag.
- **25 Venango blocks still carry June-8 road_prob rasters**, two model
  generations stale, and only 613590 has been vectorized. Re-inference is
  ~25 s/block (~11 min for all 25) once a champion is declared.

## From the pit 5-fold cross-validation (added 2026-07-27)

Full results in `docs/iterations/pit_unet_cv5_9t.md`.

- ~~**Every pit number rests on one 65-pit split.**~~ **FIXED 2026-07-27**: 5-fold CV scores all 426 pits, each by a model that never saw it. Pooled R@0.3 = 0.854 (F1-selected) / 0.920 (F2-selected). The single split was pessimistic, not optimistic.
- ~~**Do the same 5-fold treatment for pads.**~~ **DONE 2026-07-28**: all 650 pads scored, pooled R@0.3 0.917 (F1-sel, sd 0.021) / 0.920 (F2-sel), P 0.606. Single split (0.882/0.547) was pessimistic, same as pits. See [[pad_unet_cv5_9t]].
- **Score on 613590 as a genuinely held-out tile.** Every CV fold is still 9t — one landscape, one survey, one annotator. CV proves the number is *stable*, not that it *transfers*. This remains the single largest unquantified optimism in every pit and pad number we publish. Blocked on 613590 having zero hand annotations (annotations start at x≈619,503; the tile spans 613,500–618,000), so it needs annotation work first.
- **Precision is the ceiling, not recall.** Pit precision never exceeds 0.65 at any of the 16 thresholds swept, while recall reaches 0.94. Whatever is generating the extra polygons is where the next real gain is — not in recall tuning.
- **Recompute `feature_stats.json` per fold.** Currently 7 means + 7 sds from the original train blocks are reused across all folds, leaking 14 global numbers into each. Effect is small; disclosed in the write-up rather than fixed.
- **CV gives a spread, so use it.** Per-fold sd (0.035 under F2, 0.088 under F1) is now a real basis for saying whether a difference between two models is a result. Apply it before quoting any future 3-point improvement.

- ~~**CV inner-val draw is execution-order dependent.**~~ **FIXED 2026-07-28**: both CV scripts now seed per fold (`CV_SEED + 1000 * k`), so the draw no longer depends on which folds run. Held-out sets were never affected, so no published number is invalid. Pad folds 0–1 vs 2–4, and pit fold 4, were drawn under the old behaviour and are disclosed in their iteration docs.

## From the pit/pad/road threshold sweeps (added 2026-07-27)

Full results in `docs/iterations/threshold_sweeps_pit_pad_road_9t.md`.

- **The PAD model is now the highest-value target, not the pit model.** At its best operating point (0.45–0.50) it reaches 0.918 recall on 194 held-out pads while claiming **10–12% of the tile**. Pit hits 0.992 at 0.21% and road 0.982 at 4–5%. Pad also claims ~197.95 ha at 0.50 against roughly 110 ha of total annotated pad area, so it is over-claiming by ~2x.
- **Pad probability background is 4x the road model's** (tile mean 0.162 vs 0.039). Determine whether this is the focal-loss under-confidence issue from the refinement survey, or a genuine class-prior problem. It is what makes pad predictions merge into super-blobs below ~0.30.
- **Road chunk leakage is now quantified: 485/1220 held-out chunks (39.8%) share a parent road with train chunks.** `recall_clean` (735 clean chunks, 221 fully-held-out parent roads) is a reporting workaround, not a fix — the real fix is splitting by parent road, not by chunk. Measured cost of the leakage is ~1.5 points of recall, so this is a correctness/reporting issue rather than a result-changing one.
- **Single found/missed criteria are not safe across tasks.** The pit centroid-containment rule reported 0/194 pads found at threshold 0.05 purely from blob merging. Any new task needs its criteria checked at both ends of the sweep before the numbers are trusted.

## Pit U-Net refinements (added 2026-07-27)

Full survey with citations in `docs/iterations/pit_refinement_options.md`. Ordered cheapest-first; steps 1–4 need no retraining and score on the existing 127 held-out rims via `_heldout_rim_containment_9t.py`.

- **1. Diagnose fragmentation vs the 128 m patch grid** (~1 h, no retrain). Decides whether fragmented pit floors are an inference-stitching artifact or a model property. Do this before spending a day on a loss function.
- **2. Cosine/Hann patch feathering** (~2 h, no retrain). `_dl.py:445-449` blends overlapping patches with a uniform box mean, so one-sided-context edge predictions get the same weight as full-context centre predictions.
- **3. D4 test-time augmentation** (~2 h, no retrain). Wang et al. 2019. Nadir terrain rasters have no canonical orientation, so the equivariance assumption holds exactly. Targets both low confidence and fragmentation.
- **4. Temperature scaling on val** (~1 h, no retrain). Guo et al. 2017. Monotonic, so it cannot change recall at a re-tuned threshold — this is for honest reporting and threshold transfer between tiles, not for finding new pits.
- **5. Sky-view factor channel + redundancy check** (~2 h). Zakšek et al. 2011, motivated by Suh et al. 2021 (VAT best-performing on relict charcoal hearths, the closest published analogue to this project). **Must** correlate against `openness_pos` first — this is the same shape of claim that got RRIM rejected as a model input.
- **6. Focal + Tversky region term** (~1 d, retrain). Salehi et al. 2017 / Abraham & Khan 2019. `beta > alpha` buys recall and restores the incentive to saturate confident pixels that pure focal removes.
- **7. Boundary loss term** (~1 d, retrain). Kervadec et al. 2019. Pit floors are 0.14–0.21% of the tile, the imbalance regime it targets.
- **8. Betti-0 topology loss** (~3 d, retrain). Hu et al. 2019 + Stucki et al. 2024. The pit-shaped analogue of clDice — clDice is for tubular structures and is wrong for blobs. Encodes "one annotated pit is one component". Park until 1–4 are measured.

## High priority — directly limits current results

- **~~Grow the training label set~~ → USE the grown label set (updated 2026-07-01).** The old "110 pit / 79 pad" figure is stale: annotations now total **426 pits / 1,053 pads** (user annotation push). The 2026-06-10 dataset rebuild picked up all 426 pits + the 650 pads inside 9t (test split now 65 pits / 93 pads), and the U-Nets were retrained on it. Still outstanding: (a) **403 pads lie outside 9t** and are in NO dataset — they need per-region feature stacks; (b) ~~**~58 newest pads** postdate the last `annotations_proj.gpkg` regen (pad.shp 1053 vs gpkg 995) — re-run `_prep_annotations` + dataset rebuild~~ **RESOLVED 2026-07-19 (misdiagnosis):** the 58 are null-geometry rows in `pad.shp` (QGIS delete artifacts), not new pads — gpkg 995 = every pad with geometry, nothing stale. Optionally purge the null rows from the shapefile; (c) ~~the instance models' saved test metrics are stale~~ — DONE 2026-07-02, all four re-run on the 65/93 split (see LEADERBOARD).
- **Pad over-prediction is unsolved — and now quantified.** The 2026-07-02 re-eval puts pad_05 at P@0.3 = 0.029 (3,075 detections / 93 GT); pit models sit at ~5%. Next: (a) **score-threshold sweep selected on val** (re-threshold saved `instances.gpkg` — no GPU), (b) active-learning hard negatives. Feature richness was NOT the fix; more data alone wasn't either (9× pads did not move precision).
- **Oil Creek inference — `roughness_11` blocker is now UNBLOCKED (2026-09-19).**
  Derivatives built at 0.5 m but `_build_derivatives.py` only writes
  `roughness_5`. `build_roughness_11()` in
  `notebooks/wellsight_v2/s7_analysis/_smrf_feature_stack_9t.py` generates the
  missing band from the DEM with the builder's own formula at WIN=11; verified
  against the vendor band at corr 0.996, mean |diff| 0.0013. Lift that function
  into `_build_derivatives.py` rather than copying it a third time. Then →
  assemble `features_oilcreek_22tile_05.tif` (7 bands, canonical order) → run
  pit/pad inference. Still open: whether 9t-derived `mu`/`sd` transfer or must be
  recomputed per region. See [[oilcreek_derivatives_05]].
  **Correction to the standing note:** `roughness_11` is a mislabel of
  `roughness_5` **at 1 m only**, where a 5-cell window spans the same ground as
  11 cells at 0.5 m. At 0.5 m the vendor band is a genuine 11×11 and the two are
  different surfaces (5×5 recomputation correlates 0.568, means 0.076 vs 0.151).
  Do not substitute one for the other at 0.5 m.

## Promotion candidates from diagnostics (2026-06-03)

- **Add `depth_in_sink` + `geomorphons` to the pit feature stack.** Validated as the strongest hand-crafted pit signals: depth-in-sink hits 90% of pit centroids (vs 1% background); geomorphons puts 106/110 pits in concave classes. See [[diagnostics_9t]]. **Before promoting:** recompute at 0.5 m and measure the full-tile false-positive rate (culverts, natural kettles) — they were only validated *at* known pits, not for precision.
- **Evaluate curvature (profile/plan) + `sar` for pad/road edges** — promising but not yet quantitatively validated; eyeball in QGIS first.
- ~~**Clean residual road false-positives (drainage/waterways).**~~ SUPERSEDED 2026-06-08 by the **in-model fix**: 3-class road U-Net (bg/road/drainage) trained with `drainage.shp` as an explicit class ([[road_unet_1m]] §v2). P(road) on drainage → 0.006. The post-hoc `_refine` drainage filter ([[road_refine]]) is retired (was too aggressive, terrain-dependent).
- **Vectorize per-block road rasters → line features (deferred).** `_refine_roads_data_3x3.py` can do this (skeletonize + `skan` + gap-bridging) but is retired for now; current pipeline uses the 3-class raster outputs (`road_prob`/`drainage_prob`/`road_argmax`) directly. Revisit when line features are needed for well cross-referencing. The stale `roads_<key>_1m.gpkg`/`road_clean_*` from the 2-class rollout are obsolete and can be deleted.
- **Cross-reference refined roads against well candidates.** Now that roads are vector lines, use proximity-to-road-remnant as a well-access signal in candidate scoring.
- **Per-region road model + refine check** — the 1 m road model and the drainage-refine params (`xdrop`/stream thresholds) were tuned on the 9t / Venango-area WesternPA D20 blocks. Spot-check a northcentral_b19 (mckean) block before trusting roads or the refine rule there.

## Well-age binning follow-ups (from [[well_age_morphology]], 2026-07-19)

- **DEM-derived per-well era features** — pit depth (depth_in_sink at well point), pad cut/fill volume, road width at nearest road. 2-D outlines gave AUC 0.66 (1956–79 vs 1980–99); 3-D relief may carry more of the era signal.
- **Annotate a sentinel-1800-dense block** to power the historic-vs-modern morphology contrast — the annotated 9t footprint holds only 46 sentinel wells (20 pad-matched), all tests ns.
- **Purge the 58 null-geometry rows from `pad.shp`** next annotation pass.

## Linear-feature channel refinements (from lit review + agent bench diagnosis, 2026-07-23)

Context: `_build_extra_channels.py` added SavGol quadratic residual + top-hat cut/fill
channels after the agent's diagnosis that LRM unsharp mask is curvature-contaminated
(`DEM − focal_mean` leaks `(σ²/2)∇²z`). Confirmed on 613590_05 (see docs/iterations
write-up). Deferred refinements from that same advice:

- **Robust IRLS quadratic fit** — bisquare weights, 2–3 iterations, so the cutbank/fill
  lip don't drag the trend surface toward the feature being isolated. Incremental over
  the plain SavGol; matters most on narrow benches in tight windows.
- **Slope-normal residual frame** — on sustained >30° Appalachian sideslopes, fit a
  broad-window plane, rotate the neighborhood to hillslope-horizontal, measure residual
  perpendicular. Vertical residual under-reads bench depth by ~cos(θ) and smears the
  cut/fill pair. Makes one threshold work basin-wide instead of tuning by aspect. Heaviest
  piece (per-pixel plane fit + rotation) — the highest-value follow-up.
- **1D perpendicular-transect detector** — cast rays perpendicular to contours at ~2 m,
  robustly detrend each 1D profile, detect benches on the transect. Cheap, debuggable
  escape hatch; per-transect detections link into paths readily.
- **Feed winners into the road model** — test SavGol residual + `frangi_lrm` + `rough_aniso`
  (+ `ridge_orient`) as road-U-Net input channels vs the current 7. Prior separability test
  said bolt-on channels give diminishing returns, but those were elevation/derivative
  channels, not ridge/orientation — re-test.
- **Fix Sato cross-hatch artifact** — raise the min sigma so the small-scale Hessian stops
  picking up the QL2 scan-pattern / interpolation-grid weave.

## Model / architecture ideas (deferred)

- ~~**Does a bigger or pretrained network beat the plain U-Net?**~~ **ANSWERED
  2026-09-19, no** — `docs/iterations/arch_compare_1m_four_architectures.md`. Four
  architectures, same folds, same channels, same schedule, 1 m. Every rung of the
  ladder is inside the fold-to-fold noise: deeper encoder −0.031 pit / +0.013 pad,
  ImageNet pretraining +0.020 / +0.032, dense skips +0.013 / −0.004, against
  pooled sds of 0.018–0.035. A 26.1 M U-Net++ scores 0.561 where the 7.8 M plain
  U-Net scores 0.559. **Keep the plain U-Net.** Two follow-ups survive:
  - **Pretraining is the only rung worth re-testing.** Largest positive delta on
    both targets and the only one with the same sign on both, but still short of
    the noise on five folds. More seeds or more folds would settle it; nothing
    else in that table would.
  - **The comparison is segmentation IoU, not detection.** Whether any of these
    gaps move recall at IoU 0.3 is unmeasured, and the leaderboard speaks in
    detection terms. Scoring the 40 existing checkpoints held-out needs no
    training, only inference.
- **`roaddrain` has no architecture row.** `_arch_compare_9t_1m.py --target
  roaddrain --arch unet` ran 1 of 40 epochs on fold 0 and stopped. Nothing usable.
- **`_arch_compare_9t_1m.py` hides its own failures.** It writes
  `pooled_metrics.json` only when a single invocation finishes every requested
  fold, so a run that dies partway leaves no summary at all — that is how 37
  finished folds sat unscored. Its docstring also promises a per-fold
  `fold_metrics.json` it never writes. Fix the trainer, or keep using
  `s5_eval/_aggregate_arch_compare_1m.py`, which reads the folds directly.
- **ConvNet / ConvNeXt backbones** as alternatives to ResNet50-FPN for the detectors.
- **TerraScan** evaluation for point-cloud classification / feature extraction.
- **Overfit mitigations** for the thin-data regime: smaller backbone, frozen FPN, stronger augmentation, explicit early-stopping (we already know best ckpt = ep 0–1).
- **YOLO multi-channel support.** YOLO pit/pad models are still 3-band (rgb3); Mask R-CNN moved to the 7-band stack. Widen YOLO input to 7 bands for an apples-to-apples comparison.

## ICP / change detection

- **[DONE 2026-07-31] Rebuilt with one ICP solve.** Per-tile spread 0.103 →
  0.0576 m, robust sigma 0.1358 → 0.1119 m, reconstruct test now exact. Use
  `dod_9t_singleicp_2m.tif`. See [[icp_change_9t]] Part 3.
- **[CIRCULARITY 2026-07-31] `well_head_pts_reprojected.gpkg` is NOT a well
  list.** It is byte-identical to `wellhead_pits.gpkg` — 861 hand-digitised
  pits placed on the 2019 DEM. Any test that compares a 2019-derived product
  against these points is circular. It produced an apparent 14.63%-vs-4.08%
  DoD signal (p = 0.001 under a spatial null) that is fully explained by the
  2006-08 survey resolving only 72% of pit depth at 7x lower density. **Get a
  non-DEM-derived well list (DEP permit coordinates) before any further
  validation against "known wells".** Audit past work that used this layer as
  ground truth.
- **[DONE 2026-09-23] Part 2 re-derived on the single-ICP DoD, then
  reviewed.** `_icp_change_classify_9t.py --source singleicp`. The review
  replaced the grid-pinned Gaussian null with IAAFT surrogates and the point
  channel null with a same-shape null. Result: change is real in aggregate
  (240 patches vs 90 +/- 7 from noise) but **no non-erosional patch is
  individually separable from noise** (cutoff 7,888 m²). Channel enrichment is
  1.13x, not 1.36x. See [[icp_change_9t]] Part 4.
- **[DONE 2026-09-23] Destriping applied.** Row-median std 0.0726 m → 3.2e-5 m;
  destripe + 400 m edge-preserving high-pass takes sigma 0.1119 → 0.0784 m.
- **Band-wise destripe of the 9t DoD (added 2026-09-23) — do this next.**
  The global row/column median destripe leaves north-south streaks confined to
  east-west bands, with seams between bands (`change_classified_9t_singleicp.png`).
  Likely the main reason no patch clears the IAAFT null. Detect the seams, take
  column medians per band, then re-run the null. See [[icp_change_9t]] Part 4,
  finding 3.
- **Manual triage of the 22 non-erosional patches against imagery (added
  2026-09-23).** Now the only route to trusting any single patch, since the
  DoD statistics cannot. Start with #20 and #391 (coherent rectangular fills,
  no paired cut). #267, #899, #1530 look like dipoles across road cuts. Crops
  in `top_changes_9t_singleicp.png`.
- **Re-fetch the four 2006-08 tiles (added 2026-09-23).** `002958, 002959,
  003111, 003112` exist only on F:, which is not mounted. The ICP rebuild is
  not reproducible and the older-survey density under each patch cannot be
  measured until they are back. Public, USGS 3DEP.
- **[SUPERSEDED] Rebuild the 9t DoD — the shipped one fails its own
  reconstruct test.** `dem_diff_2m.tif` covers 99.97% of 9t while the
  `dem_new_2m.tif` it was supposedly built from covers 44.4%, and
  `diff − (new − old)` has mean |r| 0.24 m against a DoD σ of 0.14 m (not a
  shift — ±4 px scanned, dy=dx=0 optimal). The repo script is not the version
  that made the rasters (rasters 2026-05-21; `_icp_change_map.py` edited
  2026-05-22 `acce517`, 2026-05-23 `375f9f5`) and its `mosaic_3x3` input no
  longer exists. Rebuild reading `dem_9t_05.tif` as the 2019 side instead.
  Inputs are all on hand. See [[icp_change_9t]].
- **[CORRECTION 2026-07-31] The ±0.22 m "acquisition striping" is really
  per-tile ICP residual bias.** Median DoD per old-tile footprint: 002958
  −0.038, 002959 −0.057, 003111 +0.046, 003112 +0.044 m — 0.103 m spread vs a
  0.136 m pooled σ. Each tile was solved independently and the mosaic butts the
  biases together. Fix at the source: one ICP across the merged tile set, or
  remove per-tile vertical offsets on the overlaps before mosaicking. This also
  means Part 2's destripe/high-pass stack was tuned against the wrong artifact
  geometry, so the 16 "reliable non-erosional patches" are not trustworthy.
- **[CRS ALERT 2026-07-31] Never read the 2006-2008 LAZ without forcing
  EPSG:2271.** Their WKT is self-contradictory — ftUS false easting (1968500)
  and ftUS units, but stamped `AUTHORITY["EPSG",32128]` (the metre variant).
  PDAL's derived proj4 is the mangled hybrid `+x_0=600000 +units=us-ft`;
  trusting it lands the data ~417 km off. `_icp_change_map.py` already
  hard-codes 2271, so existing work is safe.
- **Six more 2006-2008 tiles are now on disk** (`002960, 003113, 003254-003257`
  in `F:\lidar_project\consolidated\lidar_all\`). None overlap 9t — they extend
  the change footprint north and east to X[616093..628618]
  Y[4592119..4601369]. Only useful if the change-detection line continues.
- **Vegetation / canopy masking** before differencing.
- **Decide whether recent-activity change detection is a project goal.** The
  2006→2019 pair provably cannot find historic orphaned wells (they predate both
  surveys; no significant DoD signal at 540 known wells). It *can* find new pads,
  regrading, plugging, and subsidence. If that is not a goal, this line stops.
- **Clean up the stale failed-run metadata** at
  `data/derivatives/experiments/icp/003111/_meta_icp_5m.json` (`converged: false`,
  fitness 39.4) — superseded, but misleading to anyone reading it directly.

## Data quality / coverage

- **Better / more LiDAR data** — broader, higher-density, or newer surveys; current tiles vary by survey (see provenance note in [[streams_9t_t5000]]).
- **Per-region normalization stats** — confirm whether 9t `mu`/`sd` generalize to other regions or each region needs its own `feature_stats.json`.

## Documentation / housekeeping

- **Full pad→pad rename** is partial: on-disk artifacts still use legacy `pad` names (GPKG layer `pad`, `pad_dataset_manifest.csv`, `pad_unet`). Code has back-compat aliases. Finish the rename when convenient.
- Keep `analysis_log.md`, per-iteration docs, and `LEADERBOARD.md` current each pass (see CLAUDE.md documentation-maintenance rule).

## NISAR pad features (2026-10-26)

- **Done 2026-10-26:** road-adjacent decoy control (passed), rain/freeze, sub-aperture, height residual, road context, pit scoring.
- **Pad-size matching** of decoys, then a held-out U-Net comparison.
- **Pit follow-up:** decoys matched on roughness would test whether NISAR sees the pit or only its surroundings. A pit set that excludes pits beside pads is only 88 pits.
- **Freeze response** has 1-2 frozen dates per track. Revisit when a colder winter is in the stack.
- **Per-pixel rainfall** (radar-derived or a gridded product finer than 4 km) if rain response looks worth pursuing.
- **Warren:** needs the lidar radar simulation before the geometry product can run; no pad annotations there.

## NISAR vs lidar U-Net (added 2026-10-26) — OPEN

- Held-out comparison of NISAR against the pad U-Net on the same pads and decoys, and fusion of the two. Needs U-Net per-pad scores on the decoy discs. Not built.
- Warren: no pad annotations and no lidar radar simulation.

## NISAR outstanding checks after the 2026-10-26 reviews — DONE 2026-10-27

All ten items were run. Results: `nisar/docs/iterations/nisar_checks_9t.md`. None changed the conclusion (NISAR does not add to lidar on 9t). Still open after those checks:
- A pad held-out test on a second tile. 613590 has no annotated pad polygons, so only pits (36) were tested. Needs pad annotation on another tile with NISAR coverage.
- The unresolved disagreement between the tile-wide design (NISAR 0.64) and the local-decoy design (0.48). Not a subset effect. Not explained.
- A calibrated HV noise floor. The RSLC windows carry no noise table.
- LOS motion as connected-network displacement. Kept labelled exploratory instead.
- Change detection through time, and areas without lidar. Never tested here.
- Confuser test has only about 60 pads with enough matched clearing ground. More annotated pads or a looser match would give it power.

## NISAR follow-up checks after the two reviews of nisar/docs/NISAR_FINDINGS.md — DONE 2026-10-27
All seven were run. Results: `nisar/docs/iterations/nisar_followup_checks_9t.md`. Closed: the tile-wide 0.64 against local 0.48 (a place effect, distance bands), the weak-lidar test, radar against Sentinel-2, terrain flattening of HV, the pit-drop split, the optical audit. Still open:
- Pad held-out test on a second tile. Blocked by labels. Mark `verdict` in `nisar/results/613590/nisar_pad_review_candidates_613590.gpkg` (161 candidates) in QGIS and add missed pads, then write the pad version of `_nisar_feat_heldout_9t.py` (plan in the iteration doc, section 6).
- Registration from point targets. The test with lidar objects was null and uninformative. Needs a better point set (surveyed structures, corner reflectors) or a different method.
- Pads against other clearings, radar against Sentinel-2. 60 pads tie them. Needs more annotated pads or a looser match.
- Pit decoys with footprint matching alone and incidence matching alone. The split inside the design step is unknown.
- Pads that lidar cannot see at all. The labels come from lidar, so they are outside every test.
- A split of ground and canopy energy. R2 does not give one.

## Outside review leftovers (2026-11-03)

- Get the 2006-08 flight dates (USGS flight log or project metadata). Blocks any before/after test of a dated well.
- Find the cause of the 9,186 column-seam cells in the change surface. Not 2006 passes, not 2019 passes, not tile edges, not mapped features.
- Pit flags persist at near-equal point density (129 of 436). Test 2006 ground classification flattening berms against real settling.
- NISAR pad transfer test on a second tile with pad labels made without the radar. Freeze and commit the model before scoring. Save per-row scores.
- Overlap offsets use narrow overlaps in one chain. Add a loop check or cross-track tilt term.
- Blind aerial triage of patches 899 and 1530 (old ids 899 and 1530, v2 ids 810 and 1277) against dated imagery or grading records.

## Third review follow-ups (added 2026-11-04) — listing scripts and ranking DONE 2026-11-04, rest OPEN
Source. `docs/plans/adversarial_codex_review_revised_20261104.md`, checked in `docs/plans/review_response_20261104.md` section 8.
- DONE. Lidar listing scripts (`notebooks/wellsight_v2/s1_build/_list_lidar_pilot_windows_us.py`, `_list_lidar_by_county_us.py`). Paginate. Separate successful-empty, failed and incomplete. Keep an asset table and an asset-to-window table. Store tile geometries and compute union coverage of the window. Warn at exactly 200 results.
- DONE. Cover and recommended project rebuilt from tile geometry (`lidar_win_projects_us.csv`).
- Archival rebuild of the operating-point sweep from the per-fold object tables (3.0).
- Quantify the leakage from full-window reads and shared normalisation by an isolated pit retrain (P1).
- Specify distinct-well accounting for 5.4.

- **Wells-PDF ingest (added 2026-12-09)**: five increments in `docs/plans/knowledge_ingest_architecture_wells_pdf.md` section 8: claims ledger; test the 1960–85 era claim on 9t DEP spud dates; DEP AML overlay; Carter hearths over State Game Lands 72; Landsat pilot on 9t. Also ablate the macro-slope channel and class-balanced batches (chat heuristic, unbenchmarked). Bradford roadside bump-outs deferred until verified.

- 2026-12-09: Test whether DEP-to-pit offsets are systematic, as map georeferencing error would give (`docs/iterations/tile616591_dep_distance.md`).
