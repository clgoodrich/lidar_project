# Publication remediation tracker (Nature Communications review)

Started 2026-12-08. This file tracks every point in the outside review triage and the WP1–WP7 plan. It records three things for each point: what the repo already holds, what Claude can do without help, and what only the user can do.

Status keys:
- **DONE**: closed, with evidence linked.
- **IN REPO**: the number or analysis exists and only needs pulling into the manuscript.
- **CLAUDE**: desk work or compute Claude can run here.
- **USER**: needs a person, a field visit, outside data access, or an author decision.

The manuscript under review is **not in this repo**. `docs/publication/WellSight_Paper.md` is the April–June template-matching paper, which has been superseded. Edits that need the manuscript text are marked USER-INPUT until the current draft (the one with Fig. 1d, Table 1 and Tile 616591) is added. See [Manual list](#manual-list-for-the-user).

---

## WP1 audit: code facts checked 2026-12-08

Each finding comes from reading the code that produced the headline numbers. These are what the Methods must say. Several of them confirm a reviewer point.

| # | Reviewer question | What the code actually does | Verdict |
|---|---|---|---|
| A1 | Normalization leakage (fold-local in the isolated pit run) | `feature_stats.json` mean/sd was computed **once over the original single-split train blocks** and reused for every CV fold (`s3_train/_pit_unet_cv5.py` docstring, "KNOWN LIMITATION"). That leaks 14 numbers into each fold. These are global first and second moments, not percentiles. There is no test-tile leakage: Tile 616591 and 613590 inference reads mu/sd from each checkpoint (`s5_eval/_tile616591_model_613590.py`). | **Real but small.** Fix: either retrain with per-fold stats (pits ~1 h, pads ~2.7 h on the RTX 4070), or measure how far per-fold stats move from the global ones and disclose that. CLAUDE. |
| A2 | Inner validation split spatial? | Yes. 20% of the non-held-out **375 m blocks** (`INNER_VAL_FRAC=0.20`), seeded `CV_SEED+1000k`. **Corrected 2026-12-08:** the sampler constrains only the patch centre, so whole windows did reach forbidden ground. Simulated share of training windows touching a held-out or inner-val block: pits 19–24%, pads 31–36% (`data/9t/results/wp1_rescore/splits/sampler_leakage_test_9t.json`). `protocol_gates_and_metrics.md` section 3 had already recorded this. | **REAL LEAK.** The isolated pad CV exists (F2 recall 0.891 vs 0.912). The isolated pit CV is training now. Tile 616591 is unaffected except for its cutoffs. |
| A3 | 1:1 matching | **Greedy 1:1 by prediction score**, not Hungarian (`match_scores`, `_pit_unet_cv5.py`). It is already strictly 1:1, so no double counting. | **DONE 2026-12-08**: Hungarian = greedy in all 40 cells (`docs/iterations/wp1_stats_calibration_audit.md`). |
| A4 | Pit polygons: floor or floor+rim? | Threshold on **P(floor)** only (softmax class 1). `ndi.label` connected components, score = mean prob in blob, **min area 4 m²** (pits) / **100 m²** (pads, CV) / **50 m²** (pads, Tile 616591 script). No morphology, no hole filling, no max area. IoU is predicted floor vs `pit_inside` (floor) only. | **Inconsistency found:** pad min area is 100 m² in CV but 50 m² on Tile 616591. Must be harmonized and re-scored. CLAUDE. |
| A5 | Sliding-window blending | CV out-of-fold rasters: `predict_full_tile`, **uniform averaging**, pit 256 px / overlap 64, pad 384 / overlap 96. Tile 616591: `predict_array(hann=True)`, i.e. **Hann-weighted**, pit overlap 128, pad overlap 192. | The two test settings use **different inference**. Re-infer 9t with Hann so it matches, or state both. CLAUDE. |
| A6 | Ensemble threshold on Tile 616591 | **Mean of the five fold F2 cutoffs** (pit 0.41, pad 0.54) applied to the **mean probability**. No calibration. | Reviewer point valid. Add per-fold mean±SD (already computed: pit R 0.961±0.022, pad 0.863±0.014) and AP/PR on the tile. Calibrated ensemble cutoff from OOF. CLAUDE. |
| A7 | Road focal weights 0.10/0.72/0.25 | `FocalCE` multiplies each pixel's focal term by alpha[class] and takes the mean over valid pixels. The alphas are **unnormalized per-class weights, not a typo**. The sum is irrelevant apart from a global loss scale that AdamW largely absorbs. Pit 0.05/0.475/0.475 and pad 0.15/0.85 happen to sum to 1. | Methods: write the equation `L = −mean_i α_{y_i}(1−p_{i,y_i})^γ log p_{i,y_i}`, γ=2. CLAUDE (text). |
| A8 | Patch sizes | Pit 256 px = 128 m @0.5 m. Pad 384 px = 192 m @0.5 m. Road 256 px = 256 m @1 m. Jitter: pit 30 m, pad 40 m. Roads: every ~40 m chunk is a patch centre. | Text. |
| A9 | U-Net widths | 4-level, 32-64-128-256-512, (conv3×3-BN-ReLU)×2, maxpool down, ConvTranspose 2×2 up, 1×1 head. 7,770,165 params (3-class). AdamW 1e-3, wd 1e-4 (road 2e-4), cosine LR, batch 16, 40 epochs, AMP, D4 augmentation. | Text. |
| A10 | Rim polygons | `pit_wall` = `pit_outside` minus `pit_inside`, computed geometrically. Both outlines were **hand-drawn** (floor and rim outline separately). | Text. |
| A11 | Scored n | 503 / 650 = features whose centroid falls in a scored block. Precision counts only predictions whose centroid is in the held-out block footprint. The 40 m (pit) / 80 m (pad) buffer exists only so blobs are not clipped. The 735 road chunks are the "clean" subset (the parent road is fully held out). | Text, plus the area table (being computed). |
| A12 | "roughness_11" | Mislabelled. It is a 5×5-cell stdev (2.5 m) at 0.5 m. LRM windows are in cells (lrm_25 = 12.5 m, lrm_5 = 2.5 m). Openness: Yokoyama, 8 azimuths, L = 25 m. | Text. Rename only in the paper, not in checkpoints. |

---

## Item-by-item

### Concern 1: external ground truth / circularity
| Step | Status | Notes |
|---|---|---|
| 1.1 DEP nearest-neighbour + terrain-conditioned null + cross-K, V_DEP | **CLAUDE** | DEP layers exist: `data/_source/reference/dep_wells/venango_wells_all.gpkg` (20,108 rows), and OOF/ensemble probs exist for 9t and Tile 616591. **Earlier runs are WITHDRAWN** (`record_assoc_pits_9t.md`, `recall_gap_newly_documented_9t.md`: wrong input). In the withdrawn run the pit match rate at 50 m was no better than chance (0.111 vs 0.090 null), so this test may come back negative. Follow the rules in `protocol_gates_and_metrics.md` section 4. DEP was never used to train or tune (`lidar_methodology_brief.md` §1.2). |
| 1.2 Penn Pilot 1938–50s audit | **CLAUDE prep / USER audit** | Claude can download the Penn Pilot frames, georeference them where PASDA has no georeferenced copy, and draw the blinded stratified sample sheets (150 objects, shuffled, scores hidden). **A human must do the visual classification.** If Claude did it, the audit would not be blind and would carry no independent weight. |
| 1.3 NETL / Oil Creek field-verified wells | **USER (request) + CLAUDE (run)** | `docs/iterations/oilcreek_derivatives_05.md` shows Oil Creek derivatives were already built. Field-verified coordinates are not public as far as the repo records (`outreach_requests_drafts.md`). The user has to send the request. Claude runs the models zero-shot once the coordinates arrive. |
| 1.4 Blinded multi-annotator | **USER** | Claude writes the 2-page SOP and the scoring script. The annotators must be people. |
| 1.5 Field verification | **USER** | Claude can draw the n=90 stratified sample and print the field sheets. |
| Reframe title/claims | **USER-INPUT** | Needs the manuscript. Recommended title direction: "topographic signatures of historic oil and gas well sites". |

### Concern 2: selection bias, negative controls, transfer
| Step | Status | Notes |
|---|---|---|
| Score all inspected tiles | **CLAUDE** | `data/616593`, `data/613590` (whole), `607594`, `610594`, `610605` exist. **USER must state which tiles were visually inspected before 616591 was chosen.** Only the user knows this. |
| 613590 pits/pads | **IN REPO / partial** | Pit transfer recall 0.911 (153 floors). Annotation covers only 70% of the tile, so precision is invalid there. Pads are unscored. |
| Negative-control tiles | **CLAUDE (selection + compute) / USER (sign-off)** | 3DEP LAZ download plus the derivative build can run here. The user should approve the tiles chosen (charcoal hearth terrain, coal prospect terrain, steep hollows outside DEP pools). |
| Warren cross-survey | **IN REPO / partial** | `transfer_warren_prereg.md` is pre-registered. Check whether the Warren LAZ is on disk. |
| Point thinning 2.6→0.5 pts/m² | **CLAUDE** | Unblocked 2026-12-08: the LAZ for 616591 and its neighbours is in `data/_source/lidar/westernpa/`, and the nine 9t tiles are in `data/OTHER_DATA/`. On the laptop, since 2026-12-11, `westernpa` is a link to `H:\Colton\_BACKUPS\lidar_project_MIRROR\data\_source\lidar\westernpa` (197 tiles), so H: must be plugged in. Brief §0 is stale on this. |

### Concern 3: multi-feature integration and baselines
| Step | Status | Notes |
|---|---|---|
| Template matching, Mask R-CNN, YOLO, U-Net++ in one table | **IN REPO** | `LEADERBOARD.md`, `pit_07_maskrcnn.md`, `pit_08_yolo.md`, `arch_compare_1m_four_architectures.md`. Not all of them are on ann712 5-fold. Re-scoring is CLAUDE work. |
| LightGBM pixel baseline | **CLAUDE** | |
| Stage-2 pit+pad+road fusion on OOF probs | **CLAUDE** | OOF pit and pad rasters exist per fold. Road OOF does not: the road model is single-split. |
| 100–500 km² regional screen | **CLAUDE, blocked on data** | Needs a LAZ download (~50–200 GB) and disk space. The user should approve the footprint and the disk. |

### Concern 4: stats / ensemble / roads
| Step | Status |
|---|---|
| Fold mean±SD, median[IQR], block bootstrap CI | **DONE 2026-12-08** for 9t pits/pads (LEADERBOARD WP1 section) |
| Single fold models vs ensemble on 616591 | **IN REPO** (recall). AP/PR **CLAUDE**. |
| AP/PR/FROC/calibration on 616591 | **CLAUDE** (reuse `_cv5_pr_calibration_pit_pad_9t.py` logic) |
| Road labels on Tile 616591 | **USER** (hand digitizing, blind to predictions) |
| Road threshold inside inner CV, Wiedemann metrics | **CLAUDE** (needs road 5-fold retrain, ~hours GPU) |
| Hungarian matching, post-processing spec | **DONE** (matching); spec in the WP1 audit table |

### Concern 5: ablations
| Ablation | Status |
|---|---|
| A1 pit 2- vs 3-class | **CLAUDE** (~1 h GPU per variant) |
| A2 road drainage | Check `drainage_unet_1m.md` / `arch_compare_1m_four_architectures.md` first, then **CLAUDE** |
| A3 channel groups | **CLAUDE** (~1 h per group, pits; ~2.7 h pads) |
| A4 learning curve | **CLAUDE** (~12 runs × 1 h) |

### Concern 6: feature recall vs well recall
Falls out of Concern 1 step 1.1 (V_DEP). The wording audit is **USER-INPUT** until the manuscript is available.

### Concern 7 + minor
The spec content is in the WP1 audit table above and in `lidar_methodology_brief.md`. Claude can write the Methods block. Manuscript edits (Fig. 1d→1c, "~700-fold", [TODO]s) are **USER-INPUT**.
- Context (county, HUC, geomorphology) for 9t and 616591: **CLAUDE**.
- Literature (Trier 2019, Verschoof-van der Vaart 2019/2021, Bonhage 2021, Kazimi, Guyot 2021): **CLAUDE**. Verify each citation and add it to `literature/CITATIONS.md`.

---

## Manual list for the user

1. **Put the current manuscript in the repo**, e.g. `docs/publication/natcomm_draft.docx` or `.md`. Every wording, figure-label, title and [TODO] fix waits on it.
2. **How Tile 616591 was chosen: block 613590 chosen at random (user); choice of the tile inside it not recorded by the user.** User, 2026-12-08: "chosen at random", then clarified that this meant the 4.5 km **613590 block**. The user did not recognise 616591 as a separate tile. The poster, v21 talk, website and quick reference say it was chosen because it had the most hand-drawn pads in the region. Label history: on 2026-11-06 (commit 6aed32b) the tile already held 61 of the 155 drawn pits and 27 of the 32 drawn pads in the 613590 block, the most of its nine tiles. The other 59 pads were added by 2026-11-27. Pit models were first run over the block on 2026-09-20. In the paper, "random" may describe the block only, not the tile.
   **Annotation files:** `qgis/annotations/pad.shp` in git is the 2026-10-28 save (27 pads in the tile). The current one (1,086 rows, 86 in the tile) and `pit_inside.shp` (715 rows, 62 in the tile) are in `E:/Colton/_BACKUPS/lidar_project_MIRROR/qgis/annotations/`, saved or synced 2026-12-03, and need committing.
3. ~~Attach the drive holding the raw LAZ.~~ Not needed on the desktop. On the laptop the WesternPA LAZ is reached through a link to H: (2026-12-11), so H: must be plugged in.
   **New: say whether Tile 616591 was drawn without seeing model output.** The records do not say.
4. **Digitize roads on Tile 616591** without looking at model output, using the 9t protocol.
5. **Penn Pilot audit**: classify the 150 blinded chips Claude prepares into the 5 classes. Better still, have a second person do it as well.
6. **Recruit 2 annotators** for the inter-annotator study (Claude writes the SOP and scores the result).
7. **Contact NETL / Saint-Vincent et al.** for field-verified Oil Creek well coordinates. Drafts are in `docs/iterations/outreach_requests_drafts.md`.
8. **Approve the negative-control tile choice** and the disk budget for the regional screen.
9. **Field trip (optional)**: equipment and permissions.
10. **Author decision on framing**: "orphaned wells" vs "topographic signatures of historic well sites".

---

## Progress log
- 2026-12-08: tracker created. WP1 code audit done (table above). Hungarian re-score, fold statistics and CV area accounting done: `notebooks/wellsight_v2/s5_eval/_wp1_rescore_pit_pad_9t.py`. Hungarian = greedy everywhere. Pit F2 16.8 FP/km² on 9t.
- 2026-12-08 (later): A2 corrected (real sampler leak). Isolated pit 5-fold CV started, `data/9t/models/pit/unet_iso_cv5/`.
- Next (CLAUDE): Tile 616591 per-fold + ensemble AP/PR/FP/km² with harmonized pad min area, Hann re-inference on 9t, and calibrated ensemble cutoff from OOF.
- 2026-12-08: four random blind test tiles drawn (606605, 610608, 613602, 616597; seed 20261208, 161 eligible). `data/_source/reference/random_test/random_test_tiles_westernpa.csv`, script `notebooks/wellsight_v2/s1_build/_pick_random_test_tiles.py`. The user draws pits and pads on them without model output or well records in view.
- 2026-12-08: newest pad and pit drawings restored from the E: mirror and pushed (c046e33).
- 2026-12-08: Historic oil maps listed in `docs/iterations/history_oil_maps_inventory_venango.md`: about 12 maps from 1864–1890 that plot wells or leases in the townships of 9t and all four random tiles, plus Carll's 1880 survey atlas. The DEP farmline maps and the PASDA/NETL digitised historic wells hold nothing in these areas. Nothing downloaded or georeferenced yet.
- 2026-12-08: Penn Pilot aerials located. 67 photos from 1938-39, 52 from about 1950, 49 from about 1958 and 46 from about 1968 reach 9t or the random tiles. Index `data/_source/imagery/penn_pilot/penn_pilot_index_test_areas.csv`, script `notebooks/wellsight_v2/s1_build/_fetch_penn_pilot_aerials.py`. Low-resolution previews of two photos near the centre of 9t (2 July 1939 and 17 October 1950) show nearly closed forest with leaves on, so most pits and pads there would be judged "indeterminate".

- 2026-12-09: CORRECTION. The note that the random tiles can use `roughness_5` as `roughness_11` was wrong. The training channel `roughness_11` is a std over an 11 x 11 window (5.5 m at 0.5 m); `roughness_5` is 5 x 5 and about half as large. The random tiles need a true 11 x 11 roughness before inference.
- 2026-12-09 to 2026-12-10: Derivative builder reworked so new tiles are built the same way as the training block. Design: `docs/iterations/deriv_builder_rework.md`; full pipeline with verbatim scripts: `docs/handoff/lidar_laz_to_rrim_pipeline.md` (regenerated 2026-12-12 from 47ab50f3). Changes:
  - `notebooks/wellsight/fetch/_fetch_pa_laz.py` rejects truncated downloads. It also stopped looping on HTTP 416 and now writes to `data/_source/lidar/<area>/`.
  - `tools/fetch_lidar_aws_pa.py` keeps the CRS, which is stored in an extended header block. The AWS copy matches the USGS original on all 17,067,160 points.
  - `roughness_11` and `roughness_5` are locked to the legacy float32 formula, which reproduces the 9t training channel bit-for-bit. `roughness_11_clean` is written beside them.
  - `notebooks/wellsight_v2/s1_build/_build_derivatives.py`:
    - crops each source tile in parallel, adds a 20 m buffer and drops Withheld points
    - writes `features_<sfx>.tif` and has an `--ml-only` mode
    - slope is the 5x5 Florinsky fit, matching training
    - reads COPC tiles single-threaded, so point order and the DEM are reproducible
    - optional extra layers, with failures recorded in `extras_failed`
  - Extras built for all six areas, and `roughness_11` built for the four random tiles. All 7 model channels now exist there; nothing has been run on them yet.
- 2026-12-11: On the laptop, six large untracked folders (17.3 GB) moved to `H:\lidar_project_offload\` with links left at the same paths: `nisar/sentinel1/source`, `nisar/derived/9t/nisar_features_5m`, `nisar/derived/warren`, `data/9t/derived/smrf05`, `data/_source/lidar/warren_sheffield`, `data/warren/derived`. They now exist only on H:.
- 2026-12-12: Handoff builders (`tools/build_laz_rrim_handoff.py`, `tools/build_detection_handoff.py`) were dropping the first letter of the paths in their header ("otebooks"). Fixed, and both handoff docs regenerated.
