# Project readout: everything we are doing, why, with what data, how, and what came out

**Written and last updated:** 2026-11-29. **Scope:** the whole `lidar_project` repository as it stands on branch `reorg/phase4` (last commits `9ff7f7e`, `46573f1`, `94ee71e`, `983112e`).
**Audience:** a collaborator, reviewer or future model who needs the full picture in one place.
**How this was made:** assembled from the repository's own records (`docs/analysis_log.md`, `docs/iterations/*.md`, `docs/lidar_methodology_brief.md`, `STRUCTURE.md`, `nisar/docs/*`, the poster and talk builders, `literature/CITATIONS.md`) and the session work of 2026-11-26 to 2026-11-29. Where a number comes from a file, the file is named so you can check it. Where I could not verify something against the current disk, it is marked **[unverified]**.

> "WellSight" is the internal working name. It is the name of the repository's code and docs. It must not appear on anything audience-facing (posters, slides, figures).
> Every detection in this project is a **candidate**. No site has been visited. Nothing here is a confirmed well.

---

## Contents

1. Mission and the question being asked
2. Names, areas and vocabulary (read this before the numbers)
3. Timeline: how the project got here
4. Data sources
5. Datasets and metadata
6. Method: the pipeline, stage by stage
7. Code: where it lives and what it does
8. Results (current)
9. Side studies that shaped the method
10. The NISAR radar subproject
11. The expansion programme (planned, mostly not run)
12. Deliverables: poster, talks, write-ups, tools
13. Engineering and governance: rules, gates, backups, tests
14. Changes and corrections ledger
15. Limits, caveats, and things that are not established
16. Open work and backlog
17. Documentation map and how to reproduce
18. Inconsistencies in the repo records you should know about

---

## 1. Mission and the question being asked

### 1.1 The problem
Pennsylvania has a very large number of oil and gas wells drilled over 150+ years, many never documented. The PA Department of Environmental Protection (DEP) holds records for only part of them (about 8,840 documented orphaned wells statewide in the project's early framing; estimates of undocumented wells run to the hundreds of thousands). Old wells can leak methane and brine, contaminate water, and are a physical hazard. Locating them is the first step to plugging them.

Under forest the usual satellite and aerial tools fail. The project's cited background says canopy hides about half of well pads from satellite detection (Ramachandran et al. 2024), and legacy DEP coordinates can be tens to hundreds of metres off (the NISAR work measured a median DEP offset of about 36 m to the nearest annotated pit).

### 1.2 The approach
An old well leaves up to three surface signs even after the rig is gone:

| Sign | What it is | Typical size in our labels |
|---|---|---|
| **Pit** | collapsed cellar or slush pit: a bowl with a raised rim | floor median 29 m² (p10 15, p90 51); rim outline median 197 m² |
| **Pad** | the levelled work area | median 1,343 m² (p10 667, p90 2,357) |
| **Road** | the access track to the pad | median 104 m per hand-drawn line |

Leaf-off airborne lidar sees the bare ground under the trees. We turn the ground returns into terrain rasters, train a small U-Net (a convolutional neural network that outputs a per-pixel map) for each sign, and score the output against outlines a person drew by hand.

### 1.3 The central question and its honest form
"How well does a small U-Net find pits, pads and roads in leaf-off lidar, on ground it has never seen?"
Two tests answer it:
- **Spatial cross-validation** on the training block (block-wise, so a jittered patch of one well cannot leak into a held-out block).
- **Transfer** to a separate tile (Tile 616591) the models never trained on.

### 1.4 What the project does not claim
- No field visits. Detections are candidates.
- DEP records are **not** used to score anything. The annotator drew outlines without seeing them.
- Precision is a lower bound everywhere (an unmatched detection may be a real feature nobody drew).
- Roads are scored at a loose threshold with no object-level precision.
- All headline numbers come from one 4.5 km tile, one survey, one annotator's style.

### 1.5 Two other efforts live in the same repo
1. **NISAR radar subproject** (`nisar/`): does L-band radar carry a repeatable marker at well pads, pits and surface equipment? Section 10.
2. **Expansion programme** (`expansions/`, `docs/plans/`): 21 frameworks for other geographies, modalities and tasks. Mostly plan-only. Section 11.

The repository README also describes a **Barlow / FINESST** Antarctic stream-change subproject. It was parked and archived on 2026-08-12 (`barlow/` is no longer in the working tree; archived under `data/_archive/parked/barlow_finesst/`). See section 18.

---

## 2. Names, areas and vocabulary

This is the single biggest source of confusion in the records. The same ground has had several names.

| Poster / talk name | Repo name | What it is | Bounds (EPSG:6346) | Role |
|---|---|---|---|---|
| **Training block** | `9t` | 4.5 × 4.5 km block, Venango County, PA. Nine 1.5 km lidar tiles, tiles 17TPF619593 to 17TPF622596 (block named by its southwest tile) | x 619,500–624,000, y 4,593,000–4,597,500 | training, validation, cross-validation, every headline number |
| (parent of Tile 616591) | `613590` | 4.5 × 4.5 km block west of the training block. Eight source tiles | x 613,500–618,000, y 4,590,000–4,594,500 | out-of-domain tests; no overlap with the training block |
| **Tile 616591** | `tile616591` (inside `data/613590/results/tile616591/`), LAZ tile 17TPF616591 | 1.5 km tile inside the 613590 block, 1.5 km west of the training block | x 616,500–618,000, y 4,591,500–4,593,000 | the transfer test on the poster and talk: unseen in training, annotated for pits and pads (2026-11-27) |

Other vocabulary:
- **IoU** (intersection over union): overlap of a predicted shape with a hand-drawn one. A detection "matches" when IoU ≥ 0.3 (headline) or ≥ 0.5 (strict).
- **F2 cutoff**: the probability threshold chosen on inner-validation data to maximise F-score with recall weighted 4× as heavily as precision. This is the poster's operating point.
- **Ground flagged**: the share of scored ground above the cutoff. It tells a reader how small a search area the detector leaves.
- **RRIM** (Red Relief Image Map, Chiba et al. 2008): a display of terrain made from slope and openness. Display only; never a model input.
- **Openness** (Yokoyama et al.): how open the sky looks from a cell, positive and negative. Bowls score low on positive openness.
- **LRM** (local relief model): DEM minus a local mean. Highlights small bowls and mounds.
- **Out-of-fold (OOF)**: a prediction made by the model that never saw that pixel's block.
- **Hann blending**: tapered weighting of overlapping inference windows so patch seams disappear.
- **NAIP**: USDA National Agriculture Imagery Program aerial photography (leaf-on; used for the poster's Figure 1 aerial panel, June 2022, 0.6 m).

---

## 3. Timeline: how the project got here

664 commits since the initial commit on 2026-03-14. Commit counts by month: Mar 6, Apr 1, May 11, Jun 47, Jul 187, Aug 62, Sep 116, Oct 53, Nov 181.

| When | What happened |
|---|---|
| 2026-03-14 to 04-13 | Start. One 1.5 km Venango tile (`output2.las`, ~9.7 M points), 84 DEP orphan records. Documentation-first rule: scope, data dictionary, LAS inspection, design spec and pipeline diagram written before any detector code (`docs/01`–`05`). |
| 2026-04 to 06 | Classical pipeline: terrain derivatives, template matching (normalised cross-correlation) for pit candidates, 88 features into XGBoost/LightGBM ensembles with isotonic calibration, blind test on an adjacent tile. Superseded by U-Nets (`docs/development_history.md`, `docs/methodology.md` describe this era and are stale for current numbers). |
| 2026-06 | Semantic U-Nets for pits, pads, roads. Road model gets drainage as an explicit negative class (fix in training, not with a post-filter). Road focal alpha 0.60 → 0.72 closes road gaps on 613590. Instance models (Mask R-CNN, YOLOv8-seg) tried; Mask R-CNN overfits on 74 pits / 51 pads. |
| 2026-07-02 | Honest 1:1 matching protocol introduced (precision and F1 reported beside recall). |
| 2026-07-27 | **Measurement bug found and corrected**: the 3–6% precision figures were an artefact (extent mismatch, class mismatch, untuned thresholds). Real precision was 0.54–0.69. The "detection volume is the limiting problem" conclusion was withdrawn. Block cross-validation introduced the same week. |
| 2026-08-06 | Road labels fixed (+19 km of faint road); label recovery beat any architecture change in the road sweep. First out-of-domain road test on 613590. |
| 2026-08-12/13 | Repository reorganised to an **area-major layout** (`data/<area>/{derived,models,results}`), path config (`config/paths.toml`), Barlow and Permian parked. An incident the same week: a dataset script regenerated manifests and moved folds, and the 1 m stack was lost and restored from the E: mirror. Guards added (`--force`, trap on the source directory). |
| 2026-09-04 / 09-17 | Annotation grew 527 → 712 pit floors; whole pit/pad CV5 retrained (`ann712`). |
| 2026-09-18 | Scan-angle finding: the vendor ground class stops at 18° off nadir, leaving about a million accurate ground returns per tile unassigned. SMRF ground re-classification run on two tiles. |
| 2026-09-19 | Four-architecture comparison on identical folds (does the network matter?). |
| 2026-09-20 | Transfer test of pit CV5 models to 613590. |
| 2026-09-23 | Threshold-free ranked-list analysis (AP, FROC, calibration) and operating-point policy sweep. |
| 2026-10 | NISAR work built out; pumpjack-in-lidar pilot (negative); NISAR review fixes. |
| 2026-11-04 to 06 | Expansion programme planned, reviewed adversarially, then scaffolded (21 frameworks, 38 test files, 238 synthetic tests). Several association results **withdrawn** after an input bug was found. |
| 2026-11-08 to 11-28 | AGU poster built and iterated (44 × 44 in). Four-panel hero figure with NAIP aerial. Tile 616591 annotated and scored. NISAR 9t write-up, three-page report, and talk deck through two outside reviews. |
| 2026-11-28 | Talk v21 built in the RemoteSensing_option2 format (45 slides) with Tile 616591 numbers. |
| 2026-11-29 | This readout. |

---

## 4. Data sources

### 4.1 Lidar (the core input)

| Item | Value |
|---|---|
| Product | USGS 3DEP lidar point cloud, project `PA_WesternPA_2019_D20` (quality level QL2), western Pennsylvania |
| File naming | `USGS_LPC_PA_WesternPA_2019_D20_17TPF{XXX}{YYY}.laz`; XXX = easting in km, YYY = northing minus 4000 km; each tile 1,500 × 1,500 m |
| Tile index | `data/_source/lidar/laz_tile_index.csv`, 176 rows |
| Inspected sample (`output2.las`, 2026-04-13) | LAS 1.4, point format 7, 9,717,579 points, 334 MB, Z 363.31–517.99 m |
| Density | mean 4.32 points/m² (all returns), **2.62 ground points/m²** (class 2). The talk and poster quote 2.7 ground points/m² from a later measurement in the analysis log; an earlier poster draft said 2.6. Both mean "about 2.6–2.7" |
| Point classes | 1 unclassified 39.25%, 2 ground 60.75%, 7 noise, 17 bridge, 18 high noise. No vegetation split. Ground classification is the vendor's, used as delivered |
| Returns | 79.0% first, 17.2% second, 3.4% third |
| CRS | NAD83(2011) / UTM 17N (EPSG:6346), metres; vertical NAVD88 + Geoid12B (EPSG:5703) |
| Acquisition | Leaf-off. Dates checked from GpsTime: 5–18 March 2020 in one area, 26 November 2019 for one tile group. Poster and talk say "Nov 2019 to Mar 2020" |
| Sensor | RIEGL VQ-1560 series (documented in `literature/CITATIONS.md`) |
| Scan-angle quirk | The vendor ground class stops at 18° off nadir. About 1 M accurate (0.065–0.067 m RMSE vs neighbouring lines) at-ground returns per tile are left unassigned (`docs/iterations/nonground_classification_and_scan_angle_cut.md`). The McKean acquisition does not do this |

Other lidar held but not used in any headline number:
- **PAMAP 2006–2008** statewide LAZ, about 0.6 points/m², EPSG:2271 (feet). Used in the old pipeline and the ICP change study.
- **McKean County** QL1 `PA_Northcentral_2019_B19`, 9–10 points/m² (455 MB `mckean_full.las` on F:). Roads annotated there; no pit or pad number uses it.
- **Warren / Sheffield and Warren-Forest** D20 tiles (about 4.8 points/m²) for the pumpjack pilot and transfer planning.
- **Oil Creek** (22 tiles of derivatives).
- **Permian (TX_WestTexas_2018, QL1, 12–15 points/m² measured)**: parked 2026-08-12 and removed from the worklist on request. Not part of the current effort.
- **Lidar window inventory** tools for other US states (`s1_build/_list_lidar_*`, `_fetch_lidar_windows_us.py`).

**Raw LAZ is not on the C: disk** (offloaded to F:/E:/H: mirrors; `docs/offload_manifest_20261124.csv`). Derived rasters under `data/<area>/derived/` are regenerable from LAZ via `_build_derivatives.py`, but only if the LAZ is restored.

### 4.2 Well records (reference only, never used for scoring)

| Dataset | Where | Notes |
|---|---|---|
| PA DEP orphan list, release 2022-05-09 | `data/_source/reference/legacy_data/US_Documented_Orphan_Wells.csv` (named national, but PA-only per project memory) | 84 rows in the original 1.5 km tile; `Status == Orphan`; EPSG:4326 |
| PA DEP oil and gas locations, export 2026-04 | `data/_source/reference/dep_wells/venango_wells_all.gpkg` | 20,108 Venango rows; 1,068 inside the training block (171 orphan/abandoned, 271 plugged, 616 active) |
| `wells_in_tile.gpkg`, `dep_wells_snapped_9tile.gpkg` | same folder | 107 rows each; the snapped file carries distance to the nearest annotated pit |
| Other states | `data/_source/reference/wells_{il_isgs,ks_kgs,ky_kgs,ny_dec,oh_odnr,ok_occ,wv_dep}`, `wells_us_orphan_2022`, `wells_us_orphan_2026` | downloaded 2026-11-04; ledger `data/_source/_download_ledger.csv` (folder, file, MB, rows, access date, SHA, path) |
| Texas RRC orphan layer | confirmed Permian orphans (ArcGIS layer 2) | parked with the Permian work |

DEP coordinates are documentary, not survey grade. 92% of Venango orphan-list wells carry the `1800-01-01` "historic, date unknown" sentinel (997 of 1,079), so spud dates cannot date most of them.

### 4.3 Imagery and context rasters
- **NAIP** leaf-on aerial photography via Microsoft Planetary Computer STAC. Scene used for the poster: 2022-06-19, 0.6 m. Available dates 2010–2022. Credit: USDA Farm Service Agency, NAIP. The earlier Planet satellite image in Figure 1 was dropped on 2026-11-28 in favour of NAIP at the user's choice.
- **NLCD 2019** land cover (Dewitz 2021) and PA land cover under `data/_source/reference/{landcover,PA_LandCover}`.
- **TIGER roads**, census boundaries, historic topographic probe, oil-creek and related-work folders under `data/_source/reference/`.
- **Pennsylvania basemap** for the poster locator (Figure 2). **Provider credit for this base map is still open** (section 16).

### 4.4 Radar (NISAR subproject only)
- **NISAR L-band** (wavelength 24 cm, 1.257 GHz), left-looking. L2 GSLC and SLC at 5 m, HH and HV. Tracks 26, 90 and 162 with 8, 11 and 14 dates in the first findings text (later text counts 8–12 dates per track). Status: beta (not fully calibrated) and provisional; validated reprocessing is scheduled for 2027. **Rule: no finding may use pre-2026-06-01 dates** (enforced by `DATE_FLOOR` in `nisar/code/_nisar_area.py`).
- **Sentinel-1** C-band cross-check (about 5 GB of raw downloads, gitignored).
- **NOAA GHCN-Daily** weather (Pleasantville, Titusville, Tionesta, Franklin stations) and PRISM (Daly et al. 2008) for the rain-versus-pad-brightness test.
- NISAR DEM v1.2 (the GSLC's own heights); datum shifts NAD83(2011) → ITRF2014 → WGS84/UTM 17N.

### 4.5 Literature
`literature/CITATIONS.md` (855 lines, about 114 entries) is the master list; 27 PDFs sit in `literature/papers/`; blocked ones are marked "cite-only" with the source URL. Groups:
- Terrain visualisation and derivatives: Yokoyama (openness), Chiba (RRIM), Auld-Thomas, Hesse (LRM), Sofia (SLLAC), Wood, Zakšek (sky-view factor).
- Road and line detection: Frangi, Sato, Steger, Ferraz, Batra, Shit (clDice), Wiedemann (road evaluation).
- Losses and calibration: focal loss (Lin 2017), Tversky variants, boundary loss, Betti matching, temperature scaling, Platt, isotonic, ECE, conformal risk control (Angelopoulos 2022), Elkan cost-sensitive thresholds.
- Archaeology-style lidar detection (the closest analogues): Suh 2021 (charcoal hearths with U-Net), Fiorucci 2022 and Lidberg 2024 (why IoU is a poor score for small objects), Verschoof-van der Vaart (WODAN), Gallwey 2019.
- Ground filtering: Axelsson 2000, Pingel 2013 (SMRF), USGS 3DEP base specification.
- Orphan-well literature: Ramachandran 2024, Saint-Vincent 2020/2021, Hammack 2016/2023, Veloski 2024, Sams, Gorantla, Reeder, Ciulla 2024 (historical topo maps), Seth 2024 (Alberta Wells), Kang 2014 (methane), Follansbee 2025, Cusworth, Carbon Mapper.
- SAR and InSAR (for NISAR): Small (RTC), Richards, ISCE3, Ferretti (permanent scatterers), Berardino (small baseline), Touzi, Zebker, De Zan, Cloude-Pottier, Kim-van Zyl.
- Statistics: Clopper-Pearson/Newcombe, Hanley-McNeil, Holm, Horvitz-Thompson, Kish, Chapman, Gebru (datasheets).
- Poster additions 2026-11-27: NAIP credit; Planet scene dropped.

---

## 5. Datasets and metadata

### 5.1 Annotations (the ground truth)
File: `qgis/annotations/annotations_proj.gpkg` (EPSG:6346) plus shapefiles beside it. Hand-drawn in QGIS by the project owner on terrain renders, **without the DEP records visible**.

| Layer | Geometry | Total | Training block | 613590 block | Notes |
|---|---|---|---|---|---|
| `pit_inside` | MultiPolygon | 712 | 503 | 153 | pit floor; Tile 616591 holds 62 of the 153 |
| `pit_outside` | Polygon | 723 | 506 | 36 | pit rim outline |
| `pit_wall` | MultiPolygon | 586 | 503 | 36 | rim ring (outside minus inside); class 2 in the pit label raster |
| `plat` | MultiPolygon | 995 | 650 | 0 | pad. A newer `pad.shp` (saved 2026-10-28, then 2026-11-27) holds 1,085 rows including pads in 613590/Tile 616591 (Tile 616591: 86) and 90 pads not in `plat`; **not yet exported to the gpkg or scored on the full set** |
| `roads` | LineString | 3,690 | 1,358 | 1,490 | `src` column: `613590_review_r2` (138.23 km, a previous model's output vetted by hand) and `613590_added_r2` (48.87 km, drawn from scratch) |
| `not_roads` | LineString | 112 | 61 | 0 | decoys |
| `drainage` | LineString | 1,791 | 1,791 | 0 | Training block only; extracted from the DEM then hand-reviewed |

Annotation history: ann426 → ann527 → ann712 (the 2026-09-04 split reassignment). Only `ann712` numbers are current. Training block is annotated over 99% of the tile. The 613590 block is annotated over only about 70% of its extent (36 rims against 153 floors; largest blank region 63%), which is why precision is not computable on the full 613590 block and why Tile 616591 was annotated fully for pits and pads on 2026-11-27.

Counts you will see on the poster: "712 pits and 995 pads" is the total over all areas. The scored counts in the training block are **503 pits and 650 pads**.

### 5.2 Terrain derivatives (per area, 0.5 m, 9,000 × 9,000 px per 4.5 km block)

Built by `notebooks/wellsight_v2/s1_build/_build_derivatives.py`. Files live in `data/<area>/derived/05/` (and `1m/` for roads).

| Layer | Definition | Note |
|---|---|---|
| `dem` | Delaunay triangulation of class-2 ground, rasterised at 0.5 m, float32, nodata −9999 | PDAL `filters.range` → `filters.delaunay` → `filters.faceraster` |
| `dsm`, `chm` | first-return max; CHM = DSM − DEM | |
| hillshade, slope | WhiteboxTools (azimuth 315°, altitude 45°); slope in degrees | |
| `roughness_5` | stdev of DEM in a 5 × 5 **cell** window (2.5 m at 0.5 m) | |
| `lrm_{3,5,11,25}` | DEM minus box mean; size in **cells** (`lrm_25` = 12.5 m window, `lrm_5` = 2.5 m window at 0.5 m) | the poster once said 25 m and 5 m; fixed 2026-11-26 |
| `tpi_{05,15,25}` | DEM minus disk mean, radius in **metres** | |
| `openness_{pos,neg}` | Yokoyama 1998, 8 directions, L = 25 m | |
| ground density, mean ground intensity | counts per cell, mean | |
| RRIM | red slope tint over differential openness; Auld-Thomas colour stops | 3-band uint8, display only |

**The seven-channel model input stack** (`features_pit_9t_05.tif`, `features_613590_05.tif`; float32; band order frozen across tasks):
`lrm_25, lrm_5, slope, tpi_05, openness_pos, openness_neg, roughness_11`.
`roughness_11` is a **mislabel** of `roughness_5` at 0.5 m. The name was kept so existing checkpoints stay compatible.

Normalisation: per-channel mean and standard deviation from the original training blocks (`data/9t/derived/05/feature_stats.json`), stored inside every checkpoint. **Inference must read mean/sd from the checkpoint and never recompute them on a new tile.**

Extra channels tried for roads and not in the stack: slope residual, Frangi/Sato ridge, curvature doublet, structure-tensor anisotropy (`_build_extra_channels.py`).

### 5.3 Label rasters, blocks and folds
- Pit labels `labels_pit_9t_05.tif` (uint8): 0 background, 1 floor, 2 wall, 255 nodata. Walls burned first, floors over them.
- Pad labels `labels_pad_9t_05.tif`: 0/1.
- Road labels 1 m: 0 background, 1 road, 2 drainage (the original 1 m stack was lost 2026-08-12; the rebuild is not byte-identical).
- **Blocks:** a 12 × 12 grid of 375 m blocks over the training block (144 blocks; 115 contain pits, 129 contain pads).
- **Folds:** block-wise, never by well, balanced on feature count with greedy deficit assignment, `CV_SEED = 20260727`.
  - Pit folds (blocks/pits): 25/103, 26/100, 20/99, 23/100, 21/101 = 503.
  - Pad folds (blocks/pads): 24/130, 27/129, 26/129, 27/132, 25/130 = 650.
  - Pits and pads use different fold maps.
- Inner split per fold: 20% of the remaining blocks for validation, the rest to train. The held-out fold never touches epoch or threshold choice.

### 5.4 Model checkpoints
| Path | What |
|---|---|
| `data/9t/models/pit/unet_cv5/fold{0-4}/best.pt` | pit CV5 (epochs 30, 22, 24, 31, 32; 57.3 min total) |
| `data/9t/models/pad/unet_cv5/fold{0-4}/best.pt` | pad CV5 (epochs 25, 25, 26, 33, 34; 159.9 min total) |
| `data/9t/models/road/unet_1m_recall/best.pt` | road model (weight decay 2e-4, best epoch 38, validation road IoU 0.643) |
| `pit/unet_v2`, `pad/unet` | older single-split models (different mean/sd) |
| `pit/unet_cv5_smrf` | pit CV5 trained on SMRF-reclassified ground |
| `_retired/` | ann527 checkpoints, kept for the record |

Checkpoints (`best.pt`) and probability rasters are gitignored (≥100 MB rule) and regenerable only by retraining.

### 5.5 Where the data sits on disk
`data/` is about 46 GB on this machine; `nisar/derived` about 11 GB and `nisar/sentinel1/source` about 5 GB (gitignored). Area-major tree:

```
data/<area>/{derived,models,results,experiments}
data/_source/   immutable raw lidar and reference data
data/_results/  results spanning areas
data/_experiments/, _pretrained/, _logs/, _archive/ (with ARCHIVE_MANIFEST.csv)
qgis/annotations/   hand-drawn truth (not under an area, because roads.shp spans Oil Creek to McKean)
```
`config/paths.toml` is the single source of truth for paths; scripts call `path_for("<key>")`. `tools/verify_no_path_literals.py` (Gate E) rejects new hard-coded paths.

---

## 6. Method: the pipeline, stage by stage

```
LAZ tiles
  -> PDAL (CLI via subprocess): crop, ground class 2 only, Delaunay TIN, faceraster -> 0.5 m DEM
  -> DSM (first returns), CHM, hillshade, slope (WhiteboxTools), NumPy/SciPy terrain layers
  -> 7-channel stack (lrm_25, lrm_5, slope, tpi_05, openness_pos, openness_neg, roughness)
  -> hand outlines (QGIS) -> label rasters, 375 m blocks, 5 block-wise folds
  -> one four-level U-Net per sign (pit, pad), road U-Net at 1 m
  -> sliding-window inference, probability map
  -> threshold (F2 cutoff chosen on inner validation) -> polygons
  -> match to hand outlines (greedy 1:1, IoU >= 0.3) -> recall, precision, AP, ground flagged
  -> review packages in QGIS -> corrections come back as hard negatives
```

### 6.1 Why each choice (the reason, not just the what)
- **Ground returns only, Delaunay TIN.** Pits and pads are ground shape. Vegetation, colour and intensity are deliberately not used: the idea is that surface features leave signatures in ground shape alone. TIN interpolation keeps small depressions that IDW smooths away. (IDW remains an option for very dense mosaics.)
- **0.5 m grid.** Pit floors are about 29 m² (a few pixels across at 1 m, tens at 0.5 m). The 1 m grid is kept for roads, which are long and narrow.
- **Seven channels.** Multi-scale relief (12.5 m and 2.5 m windows), slope, topographic position, positive and negative openness, and roughness give the net both the bowl and the rim. Display layers (RRIM, hillshade) are not inputs.
- **Block-wise folds, never by well.** Patches are centred on labelled features with random jitter. A well-wise split would let the same ground appear in training and test through the jitter. 375 m blocks make that impossible.
- **Focal cross-entropy (gamma 2) with class weights.** Pits and pads are a tiny fraction of pixels. Weights: pit 0.05/0.475/0.475 (background/floor/wall), pad 0.15/0.85, road 0.10/0.72/0.25 (background/road/drainage).
- **Drainage as a named negative class for roads.** Stream channels look like roads in relief. The fix was made in training, not as a post-filter (a standing user preference).
- **F2 cutoff.** A missed well costs more than a wasted check, so recall is weighted 4× in choosing the cutoff. The cutoff is chosen on inner validation only.
- **IoU 0.3 as the headline match, 0.5 reported beside it.** Pit floors and pad edges are drawn inconsistently. Fiorucci 2022 and Lidberg 2024 argue IoU is a harsh score for small discrete objects; the project keeps IoU (so numbers stay comparable) but reports both levels and a centroid-based analysis (`centroid_matching_pit_pad_9t.md`).

### 6.2 Model details
- **Architecture** (`_dl.UNet`): custom 4-level U-Net, base width 32, channel widths 32-64-128-256-512; each level is two conv3×3-BatchNorm-ReLU; max-pool down, ConvTranspose2d(2,2) up, skip concatenation, 1×1 head. 7,770,165 parameters (3 classes) or 7,770,132 (2 classes). 7 input channels.
- **Training:** AdamW, learning rate 1e-3, weight decay 1e-4, cosine annealing over 40 epochs, batch 16, AMP on CUDA, random flips and 90° rotations (D4), `CenteredPatchSampler` (patches centred on a labelled feature with random jitter, plus random background patches inside the split's blocks). Best epoch chosen on inner-validation score.

| Task | Classes | Patch | Jitter | Focal alpha |
|---|---|---|---|---|
| Pit | background, floor, wall | 256 px = 128 m | 30 m | 0.05, 0.475, 0.475 |
| Pad | background, pad | 384 px = 192 m | 40 m | 0.15, 0.85 |
| Road | background, road, drainage | 256 px at 1 m | roads chunked ~40 m, each chunk a patch centre | 0.10, 0.72, 0.25 |

- **Inference:** sliding window over the tile (pit patch 256 overlap 64; pad patch 384 overlap 96), softmax probability for the class of interest, threshold, polygonise (rasterio shapes), drop blobs under 4 m². `_dl.predict_array` adds a Hann-weighted window on an in-memory array (used for poster figures); `predict_full_tile` is unchanged, so no earlier raster moved. Seams remain only where adjacent blocks belong to different folds.
- **Tile 616591 inference:** the mean of the five fold models' class-1 probability, thresholds frozen from the training block's out-of-fold work (script `notebooks/wellsight_v2/s5_eval/_tile616591_model_613590.py`; output `data/613590/results/tile616591/summary_tile616591.json`).

### 6.3 Evaluation protocol
- **Match:** greedy 1:1 by score, predicted polygon against annotated polygon, IoU ≥ 0.3 (selection and headline), ≥ 0.5 (strict). Pit match: predicted floor vs `pit_inside`. Pad match: predicted pad vs `plat`.
- **Threshold selection:** inner validation only, declared up front, under both F1 and F2.
- **Precision** counts only predictions inside the held-out fold's block footprint (scored area buffered 40 m). Undrawn real features count as false, so precision is a lower bound.
- **Containment** (pits): predicted floor centroid inside the annotated rim. **Locate** (pads): an annotated pad contains a predicted centroid.
- **Threshold-free:** candidates are blobs at a recall-driven proposal cutoff (0.35 for pits), ranked by score, fitted leave-one-fold-out. Average precision (AP) is the area under the held-out precision-recall curve (VOC envelope). 2,000 block bootstraps (resample 375 m blocks within a fold) give the 95% intervals. FROC gives recall against false positives per km². Calibration is measured by expected calibration error.
- **Roads:** line-level. `recall_clean` is recall on 40 m chunks whose entire parent road was held out (735 of 1,220 chunks, 221 of 344 parent roads, 43.07 km) at threshold 0.20. About 39.8% of all held-out chunks share a parent road with training chunks, so the clean subset is a workaround, not a fix. Out-of-domain road scoring uses Wiedemann et al. 1998 completeness, correctness and quality with a 5 m buffer.
- **Ground flagged:** the share of scored ground above the cutoff, computed from out-of-fold rasters over 1,547 ha of the training block's 2,025 ha that carry both pit and pad out-of-fold coverage.

### 6.4 The review and correction loop
`s6_review/` builds review packages (road, pit, drainage). The owner corrects in QGIS; the diff comes back as new labels and as **hard negatives** (rejected detections become negative examples). Used for road active learning on 613590. A blinded multi-class confuser review (hearths, quarries, mine features, road cuts, hydrology, buildings; `docs/iterations/confuser_codebook.md`) is designed but not run. Budget: about 2 hours per 20 candidates per reviewer.

---

## 7. Code: where it lives and what it does

About 659 Python files across `notebooks/`, `nisar/code`, `expansions`, `roads_studio`, `ui`, `tools` and `agu_poster`, and about 450 Markdown files across `docs`, `nisar` and `expansions`. 60 iteration write-ups sit in `docs/iterations/`.

### 7.1 Active WellSight code: `notebooks/wellsight_v2/`
Shared helpers: `_common.py` (paths, PDAL runner `run_pdal`, GeoTIFF IO), `_dl.py` (U-Net, focal loss, patch sampler, training and prediction), `_instance_common.py` (instance metrics).

| Stage | Folder | What is in it (examples) |
|---|---|---|
| s1 build | `s1_build/` | `_build_derivatives.py` (the stack), `_make_rrim.py`, `_build_extra_channels.py`, lidar and well fetchers (`_fetch_*`, `_list_lidar_*`), 3×3 block builders |
| s2 labels | `s2_labels/` | `_build_pit_dataset_v2.py` (refuses to move splits without `--force`), `_build_pad_road_dataset.py`, `_prep_road_1m.py`, road driving-surface watershed variants, `_manifest_guard.py` |
| s3 train | `s3_train/` | `_pit_unet_cv5.py`, `_pad_unet_cv5.py`, `_road_unet_1m_recall.py`, `_arch_compare_9t_1m.py`, `_drainage_unet_1m.py`, Mask R-CNN and YOLO trainers, `_road_sweep_202607.py` |
| s4 infer | `s4_infer/` | `_infer_pit_pad_613590_05.py`, `_road_infer.py`, `_postfilter_tile_candidates.py` (deployed pit 0.60, pad 0.70, min areas 20 and 300 m²: **disagrees with CV; see 16**) |
| s5 eval | `s5_eval/` | cross-validation PR and calibration (`_cv5_pr_calibration_pit_pad_9t.py`), `_operating_point_policy_sweep_pit_pad_9t.py`, `_transfer_pit_cv5_to_613590_05.py`, `_tile616591_model_613590.py`, instance re-evaluation, record association, pumpjack metrics, road methods compare |
| s6 review | `s6_review/` | review package builders and correction diffs |
| s7 analysis | `s7_analysis/` | scan-angle and ground-classification studies, SMRF, ICP change, well-age morphology, CHM striping tests, RRIM studies, SAR geometry simulator, and `_lidar_methodology_appendix.py` (generates the 0.4 MB appendix) |

Naming rule: `<section>_<what>_<meaning>_<area>.<ext>`, about 45 characters or fewer. Renames go through `tools/apply_moves.py`, which logs to `docs/MOVES.csv` and is reversible with `--undo`.

### 7.2 Other code areas
- `nisar/code/`: `_nisar_area.py` (paths, `to_radar()` datum transform), `s1_build` (fetch and geocode), `s5_eval` (tests), `s6_review`, `s7_analysis`, `nisar_reflectors/` (a framework never run).
- `expansions/_shared/src/expkit.py` and per-expansion `src/` folders: 38 test files, 238 synthetic-data tests, CPU only.
- `roads_studio/`: interactive road post-processing board (a NiceGUI web app at 127.0.0.1:8095; launched by `Roads Studio.bat`). Tunes enhance → threshold → path-open → skeleton → prune → reconnect → island, exports GeoPackage for QGIS. No retraining.
- `ui/` and `wellsight_ui.bat`: a multi-page control UI (jobs, registry, state, widgets).
- `tools/`: path-literal gate, duplicate finder, move applier, reference index, script-usage audit, archive planners, backup scripts (`backup_to_E.bat`, `backup_to_externals.ps1`, `backup_to_t7.ps1`), `golden.py`.
- `tests/`: path-config tests and a "no legacy id columns" test.
- `agu_poster/`: poster builders (`_make_agu_poster.py`, `_make_poster_figures.py`, `_make_poster_locator.py`, `_fig_hero_tileB_naip.py`).
- `docs/presentation/`: deck builders per version (`_build_deck_v6.py` … `_build_v18_from_v15.py`) and `v21_remotesensing/`.

### 7.3 Toolchain and constraints
Python 3.13 in a repo `.venv`, miniconda GDAL/OGR on PATH. Libraries: rasterio, geopandas/pyogrio, numpy/scipy, laspy (header inspection only), PyTorch and torchvision, ultralytics, whitebox, python-pptx, matplotlib. **PDAL's Python bindings do not work here**: every PDAL step writes a pipeline JSON to a temp file and runs the CLI through `subprocess` (`run_pipeline()` / `run_pdal()`). WhiteboxTools handles hillshade and slope. QGIS is used for annotation and review. Windows 11. Canonical CRS EPSG:6346.

---

## 8. Results (current)

All training-block numbers are block-wise 5-fold cross-validation on `ann712`, IoU 0.3 and the F2 cutoff unless stated.

### 8.1 Headline table (poster Table 1)

| | Recall | Precision (lower bound) | Recall at IoU 0.5 | Ground flagged |
|---|---|---|---|---|
| Pits | **93%** (467 of 503) | 63% | 82% | 0.13% |
| Pads | **91%** (593 of 650) | 59% | 77% | 10% |
| Roads | **98%** (722 of 735 held-out 40 m chunks) | not object-scored | not applicable | 5.0% |

Per-selection detail (`docs/iterations/LEADERBOARD.md`, "ann712" sections):

| Task | Selection | Recall @0.3 (sd) | Precision @0.3 | Recall @0.5 | Containment / locate |
|---|---|---|---|---|---|
| Pit | F1 | 0.861 (0.045) | 0.686 | 0.700 | 0.914 |
| Pit | F2 | 0.928 (0.023) | 0.633 | 0.823 | 0.956 |
| Pad | F1 | 0.888 (0.051) | 0.597 | 0.749 | 0.923 |
| Pad | F2 | 0.912 (0.022) | 0.587 | 0.774 | 0.917 |

Precision never exceeds about 0.65 at any threshold: roughly one false polygon per two true at the best operating point. Between ann527 and ann712 pit precision rose from 0.637 to 0.686 as undrawn pits were drawn, which supports (for pits only) the hypothesis that some "false" detections are real undrawn features.

Pad recall by IoU (older 650-pad run, F1-selected): 0.917, 0.865, 0.782, 0.622, 0.380 at IoU 0.3, 0.4, 0.5, 0.6, 0.7. The fall comes mostly from delineation: where a pad meets a wide road the edge is an arbitrary line.

### 8.2 Threshold-free ranking (use this to compare models)
Source: `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json`; write-up `docs/iterations/cv5_threshold_free_pr_and_calibration_pit_pad_9t.md`.

| Model | Ranked AP @IoU 0.3 (95% block bootstrap) | AP @IoU 0.5 | Recall ceiling @0.3 | Recall at 10 false positives/km² @0.3 |
|---|---|---|---|---|
| Pit, vendor ground | 0.818 [0.778–0.857] | 0.637 [0.580–0.697] | 0.946 | 0.903 |
| Pit, SMRF ground | 0.818 [0.780–0.856] | 0.495 [0.430–0.564] | 0.934 | 0.869 |
| Pad, vendor ground | 0.745 [0.703–0.789] | 0.582 [0.532–0.634] | 0.900 | 0.774 |

SMRF versus vendor ground: no difference at IoU 0.3; at IoU 0.5 SMRF is 0.143 lower with all five folds negative (paired t −3.33).

Calibration: raw blob expected calibration error is 0.17–0.20; after a leave-one-fold-out Platt fit it is 0.03–0.04. Isotonic had worse log loss on every model.

### 8.3 Tile 616591: the unseen-tile test (poster and talk v21)
Source: `data/613590/results/tile616591/summary_tile616591.json`. Annotated 2026-11-27 from `qgis/annotations/{pad,pit_inside}.shp`. Ensemble of five fold models, thresholds frozen from the training block.

| | Drawn | Predicted | Recall @0.3 | Recall @0.5 | Precision (lower bound) | Cutoff | Mean of five folds (sd) |
|---|---|---|---|---|---|---|---|
| Pits | 62 | 118 | **98%** (61 of 62) | 94% | at least 52% | 0.41 | 0.961 (0.022) |
| Pads | 86 | 142 | **88%** (76 of 86) | 67% | at least 54% | 0.54 | 0.863 (0.014) |

Ground flagged on Tile 616591: 0.14% pits, 11% pads. Before Tile 616591, pit transfer to the whole 613590 block was scored from the older single-annotation set: recall 0.911 (sd 0.045) on 153 drawn floors under F2 (0.792, sd 0.100, under F1), against 0.928 on the training block, containment 0.906. That figure is still in `lidar_methodology_brief.md` and in older notes; the poster and talk now use Tile 616591.

Caveats for Tile 616591: it is one 1.5 km tile; the drawn set may be biased toward obvious pits (which would flatter recall); both numbers are recall-and-lower-bound-precision only.

### 8.4 Roads
- Training block: `road_unet_1m_recall` pixel IoU 0.581, line average precision 0.999, mean P(road) 0.778 on road and 0.004 on drainage. `recall_clean` 0.982 at threshold 0.20 (735 chunks).
- Chunk leakage on the full held-out set is 39.8% (measured cost about 1.5 recall points).
- Out of domain, 613590 "added" subset (48.87 km drawn from scratch where an earlier model missed): non-trained models reach completeness 0.69–0.82 and quality 0.58–0.69; the best untrained `sweep_orient` quality is 0.686. Correctness is a lower bound. The `review_r2` subset (138.23 km) is a previous model's own output vetted by hand and cannot rank anything.
- The poster's Table 1 footnote (an earlier draft) quoted roads on the 613590 block at completeness 0.76 and correctness 0.83 at probability 0.50, from the older single-split model. Tile 616591 has no road labels.
- What worked: raising road focal alpha 0.60 → 0.72 on clean training-block data. What did not: multi-block training across six outside blocks (191 km of drawn road) overfit and was under-confident (mean P(road) 0.508), diluting the trusted dense core.
- Road sweep of July 2026 (clDice, boundary loss, alpha, orientation head, 0.5 m, linear-feature channels): two poles, connectivity versus precision, no runaway winner. Label recovery (+19 km of faint road) gained more than any architecture change.

### 8.5 Does the network matter? (2026-09-19)
Four architectures, identical folds, channels, loss and schedule (1 m grid, batch 8). Validation IoU of the scored class at each fold's best epoch (`docs/iterations/arch_compare_1m_four_architectures.md`):

| Target | Architecture | Parameters | IoU (sd) |
|---|---|---|---|
| Pit | plain U-Net | 7.8 M | 0.559 (0.020) |
| Pit | ResNet-34 from scratch | 24.4 M | 0.528 (0.025) |
| Pit | ResNet-34 ImageNet | 24.4 M | 0.548 (0.015) |
| Pit | U-Net++ ResNet-34 ImageNet | 26.1 M | 0.561 (0.020) |
| Pad | plain U-Net | 7.8 M | 0.555 (0.020) |
| Pad | ResNet-34 from scratch | 24.4 M | 0.567 (0.028) |
| Pad | ResNet-34 ImageNet | 24.4 M | 0.599 (0.018) |
| Pad | U-Net++ ResNet-34 ImageNet | 26.1 M | 0.608 (0.019) |

Reading: for pits, a 3.4× larger pretrained network gains nothing (0.561 against 0.559, inside the fold spread). For pads, pretraining helps by about 0.04–0.05 IoU. The poster says "data and labels limit accuracy, not architecture" for pits; that statement is supported for pits and is softer for pads. The road-and-drainage arm of the comparison was not run.

### 8.6 Operating-point policy (2026-09-23)
Not yet decided; the choice is the user's.
- Cut the **ranked candidate list**, not the pixel map. Raising the pixel cutoff shrinks blobs until they miss IoU, so pit precision falls above cutoff 0.58.
- The deployed pad cutoff is the worst operating point measured: at the same 41 candidates/km² a ranked cut gives recall 0.822 and precision 0.717 against 0.640 and 0.556.
- Four policy families swept: cost ratio (Elkan), review budget (K candidates/km²), conformal recall guarantee, F-β. Recommended: the review budget, which is the most stable across folds and needs no labels on a new tile.
- Platt is monotonic and cannot change top-K recall.

### 8.7 Instance models (history; not used in headline numbers)
Mask R-CNN (ResNet50-FPN v2, 45.9 M parameters) and YOLOv8-seg were scored on the 2026-06 split (65 pit and 93 pad test instances). After the 2026-07-27 correction the real precisions were 0.54–0.69 (pit_07 Mask R-CNN recall 0.938, F1 0.748; pit_08 YOLO F1 0.699). Mask R-CNN overfit on the early small sets. All of this is STALE against the ann712 split and is retained in the LEADERBOARD for history only.

---

## 9. Side studies that shaped the method

Each study below has a write-up in `docs/iterations/` (name in brackets). Outcomes are quoted from those write-ups.

### 9.1 Ground classification and the 18-degree scan-angle cut (2026-09-18)
- **Finding** [`nonground_classification_and_scan_angle_cut.md`]: 43.7% of all returns sit in class 1 (unassigned). The vendor's ground class stops at 18 degrees off nadir. About 1 M returns per tile that measure 0.065 to 0.067 m RMSE against neighbouring flight lines (inside the USGS QL2 bar of 0.10 m) are left out. The McKean acquisition does not apply this cut, so it is not a standard. Fixing it is a reprocessing job, not a flag.
- **Recovered ground maps** [`recovered_ground_maps_9t.md`]: over the training block, 13.79% of 0.5 m cells the laser reached have no ground return as delivered, 8.24% with the discarded points added (2,857,002 cells closed, 13,746,698 points added). A 300 m section at bearing 010 degrees has 32% of its length without ground as delivered and 2% after. The loss runs in three hard vertical stripes across the whole 4.5 km (swath edges, a processing rule), plus diffuse speckle under dense canopy (real occlusion no method can invent).
- **SMRF re-classification** [`smrf_ground_reclassification.md`]: running our own Simple Morphological Filter with no angle rule on two tiles (616591, 621594) recovered 1,451,879 and 1,615,359 points (class 1 to ground), 73% and 75.5% of them beyond 18 degrees, median height above ground 0.005 m; only 480 and 1,131 points were dropped; per-point agreement with the vendor 84.7% and 82.0%.
- **Does it help detection?** [`smrf_ground_retrain_pit_cv5.md`] No. Pit CV5 retrained on SMRF ground, paired by fold: F1 recall +0.032 (3 of 5 folds better, t +0.83); F2 recall -0.014 (1 of 5, t -1.19); F2 recall at IoU 0.5 -0.082 (t -1.91). No |t| reaches 2 and the two objectives disagree in sign: a null, with SMRF slightly worse at IoU 0.5. Only 26.8% of 1 m void cells are wide-angle-only; 68.1% hold near-nadir returns and still have no ground because canopy occluded it. **Decision recorded: do not reprocess the remaining 175 map squares.**
- **Vendor bridging over pits** [`ground_reclassification_pit_depth.md`]: closed. Ground density inside pit floors is 92% of the ring (2.695 vs 2.926 per m2); zero of 216 pit floors contain no class-2 points (median floor holds 84, sparsest 5). The TIN is sitting on real ground inside every pit, not spanning over it.
- **CHM striping and scan-line tests:** a series of scripts (`s7_analysis/_test_chm_*`, `_test_corduroy_*`, `_scanline_*`) with JSON results in `data/9t/results/chm_striping/`. The saved figure for the corduroy test is named `..._INCONCLUSIVE.png`, so treat the striping-origin question as inconclusive unless the write-up says otherwise.

### 9.2 Does the network matter? (2026-09-19)
See section 8.5. Short answer: for pits no (0.561 vs 0.559 IoU for a 3.4x larger pretrained U-Net++), for pads pretraining adds about 0.04 to 0.05 IoU.

### 9.3 Why IoU, and the centroid alternative (2026-08-04)
[`centroid_matching_pit_pad_9t.md`] A reviewer comment on the AGU abstract ("I don't understand this methodology") pointed at sentences reporting recall across a range of IoU thresholds. Fiorucci et al. 2022 and Lidberg et al. 2024 argue IoU is inadequate for small discrete objects (a few pixels of boundary disagreement swamp the ratio). Switching to the centroid criterion, expanding the annotation set and retraining moved pit F1 from 0.716 to 0.809 and pad precision from 0.613 to 0.898. **Most of that precision gain is a corrected measurement, not a better model**; the document says which is which. The poster still reports IoU 0.3 and 0.5 so numbers stay comparable with the rest of the record.

### 9.4 Pit candidate extraction (2026-06-16, re-run 2026-07-02)
[`pit_optimize.md`] The road post-processing pattern ported to pits: enhance, mask (global, Otsu or hysteresis), connected components, shape filter (area, circularity, eccentricity), polygonise, centroid; centroid match within 6 m. Precision was low and fed the active-learning loop. A point-level row in the LEADERBOARD (recall 0.49, precision 0.092) comes from this and is not comparable with the object-level rows.

### 9.5 Linear-feature channels for roads (2026-06)
[`linear_feature_channels.md`] Visual QC on a 500 m crop: the Savitzky-Golay quadratic residual is the clear winner (the plain local-relief mean residual is contaminated by hillslope curvature, which is the real reason it underperforms on road treads, not slope); `frangi_lrm` and `rough_aniso` also light up roads; `ridge_sato` is strong but shows a cross-hatch scan-pattern artefact; black top-hat traces roads cleanly; `sllac_len` and `curv_doublet` are weak. None of these entered the 7-channel stack.

### 9.6 Drainage model (2026-06)
[`drainage_unet_1m.md`] Flipping the road model's focal weights yields a drainage detector: Training block held-out best validation IoU 0.811, test pixel IoU 0.532, average precision for drainage against road 0.990, mean P(drain) 0.696 on drainage and 0.0016 on road. The lower IoU is because drainage lines are narrow, not because of confusion with roads.

### 9.7 Morphology bins and dating (2026-07)
- **Well age** [`well_age_morphology.md`]: 92% of Venango orphan-list wells carry the 1800 sentinel date, so can pad or pit shape recover an era? In the annotated area 1,118 wells have real dates and 46 are sentinel; none predates 1956 (when PA permitting began). Within the dated range morphology carries a real but weak era signal (n = 615 pad-matched wells; Spearman against spud year: perimeter -0.273, wells on pad -0.258, compactness +0.232, area -0.203, elongation not significant). Newer wells sit on smaller, rounder, less shared pads. It cannot date the undated orphans, because none are in the calibration range.
- **Pad bins** [`pad_morphology_bins.md`]: four bins from clustering: 0 canopy-gap sites (45; canopy deficit 7.3 m, a recency proxy), 1 sprawling irregular lease clusters (150), 2 flat compact pads on gentle terrain (240), 3 pit-bearing benched sites on steep hillsides (215). The strongest separators are what 2-D outlines lack: canopy deficit, edge slope, terrain context, pit presence. Cross-check against dated wells was deliberately not done ("bins first, meaning second").
- **Road bins** [`road_morphology_bins.md`]: k = 2 is best (silhouette 0.229) but the premise was half right: the bins differ by incision depth (0.51 m vs 0.86 m), relief amplitude and the hillslope at the crossing (2.85 vs 7.85 degrees), not by width (14.0 vs 15.0 m berm to berm). Model P(road) is the same in both (0.746 vs 0.753).

### 9.8 Surface change between surveys (2026-07-25)
[`icp_change_9t.md`] The 2006-08 and 2019 surveys were aligned with PDAL ICP (2019 fixed). The clipped difference of DEMs has a median offset of +0.003 m (datum agreement is effectively perfect after the foot-to-metre conversion), robust sigma 0.136 m, raw standard deviation 0.183 m; 1.94% of cells differ by more than 0.5 m and 0.14% by more than 1.0 m. A registration test followed, because a residual shift dx masquerades as an elevation change of dx times tan(slope) on steep ground.

### 9.9 Road work, in order
Out-of-domain test on 613590 [`road_613590_out_of_domain_test.md`]; the recall fix by focal alpha [`road_unet_1m_recall.md`]; the corrected-label retrain [`road_unet_1m_corrected.md`]; the July sweep [`road_sweep_202607.md`]; bold versus faint roads [`road_bold_vs_faint.md`]; driving-surface watershed width [`road_driving_surface_watershed_9t.md`]; drainage review [`drainage_review_613590.md`]; 9t stream extraction at threshold 5000 [`streams_9t_t5000.md`]. See section 8.4.

### 9.10 Negative or withdrawn results (kept on purpose)
| Study | Date | Outcome | File |
|---|---|---|---|
| Pumpjack in raw lidar | 2026-10-22 | **Negative.** A bright compact object 2-7 m up within 40 m of the point occurs at 37% of wells and 53-57% of controls (p 0.007 and 0.033). Intensity alone does not find pumpjacks. Not ruled out: DEP positions are tens of metres off, there is no pumpjack truth, intensity is not normalised for scan angle or range | `lidar_pumpjack_pilot_warren.md` |
| Record association with a shifted-record null | 2026-11-04 | **Withdrawn as evidence.** The loader dropped every row with `dup_on_pit = 1`, removing all 481 matched detections and keeping 204 leftovers. Rerun after the input contract is fixed | `record_assoc_pits_9t.md` |
| Recall gap on newly documented wells | 2026-11-04 | **Withdrawn** for the same reason. The interval for the six new wells (0 to 0.46) was inconclusive anyway | `recall_gap_newly_documented_9t.md` |
| Instance models (Mask R-CNN, YOLO) | 2026-06/07 | Superseded by U-Nets; overfit on small sets; all rows STALE | `pit_07_maskrcnn.md`, `pit_08_yolo.md`, `pad_05_maskrcnn.md`, `pad_06_yolo.md` |
| Multi-block road training | 2026-06 | Worse (overfit, under-confident) | `road_unet_1m_recall.md` |

---

## 10. The NISAR radar subproject

Folder: `nisar/` (start at `nisar/README.md`). Consolidated there 2026-11-13. Scope rule: **tile 9t only** for present work and slides; 613590 is left out of the current NISAR write-ups (2026-11-23). Goal as now stated: identify persistent-scatterer candidates at 9t wells; no change detection or motion claims; pit and pad brightness is one supporting line.

### 10.1 The question
At known sites, does NISAR show a repeatable marker tied to a well pad, pit or surface equipment? Each mapped feature is compared with its surroundings and with matched decoys. The outcome is the strength and consistency of a measured contrast. Prediction, candidate ranking and discovery are outside the present scope (the classifier and candidate-scoring work was archived 2026-11-15 in `nisar/archive/prediction/`).

### 10.2 Inputs
NISAR L2 GSLC and SLC at 5 m, HH and HV, left-looking, tracks 26, 90, 162; window 4.9 km square (EPSG:32617) around the 4.5 km lidar tile; beta and provisional products (mixing is a known risk). The "SLC" stack is re-placed on lidar heights; the corrected results use `--slc`. Registration: the NASA product sat about 10 m off the lidar; after placing the radar on lidar heights, 46 of 48 blocks on 9t agree within 2.5 m with a lidar simulation (agreement with a simulation, not an independent position check). Vectors had a ~1.29 m datum offset (PROJ null NAD83(2011) → WGS84), fixed on 2026-11-26 with `to_radar()` (shift −0.80 E, +1.01 N).

### 10.3 Findings (2026-10-27 first pass, then reruns)
- **Does not justify adding NISAR to the lidar detector.** No design showed a reliable gain over lidar. The pre-set gate (NISAR + rich lidar must beat rich lidar by AUC 0.05) failed. Pit test on 36 Tile-613590 pits: NISAR alone 0.658, rich lidar 0.881, combined 0.865; gain −0.017, 95% interval −0.055 to +0.020.
- Pad AUC 0.64 against decoys anywhere on the tile is a **place effect**: it falls to 0.48 against decoys near their own target, and a map-coordinate-only model finds placebo pads at 0.89.
- Free Sentinel-2 imagery does as well as the radar or better where lidar is absent.
- **After the 26 November rerun** (datum fix, per-date scaling, ddof=1, pixel floor): pads sit 2–3 points above controls for steel, never significant; slope signal is troposphere, not creep (dry delay 2.97 m vs fitted offsets 2.88 m); the processor change on 23 October is a flat gain (HH −0.38 and −0.27 dB on tracks 26 and 162).
- **Steel at pads, slope-and-canopy-matched controls** (469 complete sets): raw any-track 19.6% vs 14.1% (swap p 0.0009); terrain-flattened 12.6% vs 10.1% (p 0.065). The raw excess is mostly terrain. Reading in the deck: "mostly lit slopes, small borderline residual" (gap shrank 5.5 → 2.5 points).
- **Pad coherence, matched decoys:** 205 vs 182, swap p 0.056 (was 0.007 before matching); 46% of events on active-well pads.
- **Seasonal:** pads fall in HH (−0.13 dB vs 40 decoys, −0.12 matched); pits rise in summer HV (+0.21 / +0.16 dB, p 0.004). At the date level the fall pad darkening is half rain, half season; dry fall dates are still darker than dry summer dates (−0.29 vs −0.05 dB, p 0.0004); window chosen after looking, so descriptive only. A second autumn is needed.
- **Pit-sized hollows (well-free):** summer HV +0.09 dB, CI −0.29 to +0.41, p 0.48; not settled, because 9t lacks enough well-free pit-sized dips (the hollow detector's 30 m² floor excludes most real pits: 395 of 506 pits hold a dip deeper than 0.2 m, only 158 pass the size rules).
- **Strongest lead** (README): a small brightness contrast at 506 mapped pits (+0.25 dB in fall HH, +0.19 dB in summer HV vs decoys), not yet tied to well sites in particular. **Secondary lead:** slightly less signal stability at pads (169 events vs 136.4 expected). **No marker:** pad brightness, steel, water, motion.
- **Sentinel-1 C-band cross-check:** no pit signal in coherence, motion or steady bright targets.
- **Canopy penetration (27 Nov):** no direct measurement; indirect evidence only (surface-height test 10% of canopy best; open vs closed AUC 0.50–0.56).
- **Equipment pads** P5, P55, P57, P14: P5 seen on 2 tracks, P55 1, P57 0, P14 0. Only 1 of 9 NAIP buildings falls inside the 9t lidar tile, so building geolocation settles nothing yet; a reflector or adjacent-tile lidar is needed.

### 10.4 Reviews and corrections
An independent adversarial review (`nisar/reviews/nisar_adversarial_20261109/REPORT.md`) and two later outside reviews (2026-11-28) were checked against the records. Fixes applied: robust SD for the 2.3 dB figure is around the 250 m median after averaging dates (not date-to-date speckle); look-direction sentence corrected (descending sees slopes from the west; track 26 looks east); track 162's reversal is attributed to incidence angle (47°), since tracks 90 and 162 both look west; a DEM height error shifts pixels on flat ground too (Δh/tan θ); the geocoder uses bare ground only (technical write-up erratum of 26 Nov). Two review items (2–3 fall dates, ~14% longer slant path) were not added because they were not checked against our data.

### 10.5 Outputs
- `nisar/docs/NISAR_PROCESS_AND_OUTCOMES.md`, `NISAR_FINDINGS.md`, `NISAR_METHODS.md`, `nisar_technical_writeup_9t.md`, `nisar_pipeline_spec_9t.md`, `nisar_pipeline_appendix_9t.md` (1.0 MB, generated).
- `nisar/writeup/nisar_secondary_writeup_9t.{md,docx,pdf}`: a three-page report (about 1,500 words, 2 tables), with a builder script.
- Checkpoint talk deck on claude.ai ("NISAR Markers at Well Sites", 12 slides, version 45 on 2026-11-28).
- Open review items in `docs/iterations/BACKLOG.md` (bright-target merge chaining, random-control matching, per-date gain normalisation default, track 162 low power, RSLC calibration tables, epoch policy in `lidar_heights()`, looser slope-motion rule, pad-matched decoys, pad test on 613590).

---

## 11. The expansion programme (planned; mostly nothing run)

`expansions/README.md` is the index; entry point `docs/plans/EXPANSION_MASTER_PLAN.md`; the rules that win on any conflict are `docs/plans/protocol_gates_and_metrics.md`.

- **Origin:** 2026-11-04 plans, written to be handed off. Two outside adversarial reviews (2026-11-04 and 2026-11-06) and a consolidated review forced repairs: the association results were withdrawn, the audit set is not "untouched" by default, A5 (multitemporal lidar at plugged wells) is blocked because flight dates are not established, A9 (pre-registration template) moves first.
- **2026-11-05:** deferral ended; 21 frameworks rewritten to full depth, each with an "Assumed data" section where every assumption is tagged VERIFY and an early pre-specified close outcome where the evidence may rule it out.
- **Build status:** every expansion has code, a config naming assumed inputs and a passing synthetic smoke test (38 test files, 238 tests). **Nothing confirmatory has run.** The confirmatory path waits on user decisions (2026-11-05 parallel-build entry in the analysis log).
- **Groups:** prerequisites (reproducible splits and manifests; audit set and training history), geography (transfer protocol; Warren, Forest and McKean; low-relief slope sensitivity), modalities (magnetometry pilot; multitemporal lidar at plugged wells; historic maps and aerials; drone lidar density ladder), tasks (context features as a second-stage model; record association), adjacent (confuser classes and negative-class training), scale.
- **Proposed order:** (1) negative classes (hearths, mill dams, quarries from our own false positives); (2) DEP record correction by snapping to detections, with a shifted-record placebo; (3) context features from out-of-fold roads and pads; (4) historic topo and aerial labels; (5) Warren and Forest under D20 as the same-survey neighbour, with blind pad labels; (6) magnetometer pilot and a field campaign.
- **Standing decisions** (memory): K = 40 candidates/km², annotators did not see DEP, McKean in scope, margin set per experiment, reviewers not named.
- **Needs a decision:** is McKean still set aside? Where is the thermal feature work the pasted list mentions? No thermal work was found in `docs/`.
- **Reproducibility prerequisite:** both CV scripts rebuild splits at run time; explicit split manifests must be saved and spatial separation checked before any retraining.

---

## 12. Deliverables: poster, talks, write-ups, tools

### 12.1 AGU poster (44 × 44 in)
Built with python-pptx from `agu_poster/_make_agu_poster.py` and checked through a PowerPoint COM render. Outputs: `agu_poster/agu_poster_filled_44in.pptx`, `.pdf`, `agu_poster_filled_preview.png`; figures in `agu_poster/figures/`; v1 preserved as `agu_poster_filled_44in_v1_20261126.*`. Revision notes: `docs/iterations/agu_poster_filled.md`.

Poster rules (all enforced): Georgia only, no bold, no colour variation in body text, plain section headings, classic scientific graphics (axes, scale bars, north arrows, lettered panels), numbered captions in standard form, no text on images beyond standard labels, colourblind-safe (no red/green pair).

Current state:
- Takeaway line: airborne lidar finds 93% of well pits under forest canopy while flagging 0.13% of the ground.
- **Figure 1 (hero):** four panels of one 400 m window of **Tile 616591** (unseen in training; window chosen as the one with the most hand-drawn pads and pits): (a) NAIP aerial 2022-06-19, (b) RRIM, (c) pad probability with drawn pads (yellow dashed), (d) pit probability with drawn pits (blue). Probabilities are the mean of the five fold models. Builder `agu_poster/_fig_hero_tileB_naip.py`, output `agu_poster/figures/poster_hero_tileB_naip.png`. NAIP replaced the Planet image on 2026-11-28 at the user's preference. (The 2026-11-27 first version of Figure 1 used a training-block window with out-of-fold probabilities; that builder is `poster_hero4_9t.png` and is no longer placed.)
- **Figure 2:** PA documented-well locator (`poster_pa_wells_locator.png`). **Figure 3:** hand labels on RRIM, pit 60 m, pad 180 m, road 180 m (`poster_signs_gallery_9t.png`). **Figure 4:** northern 750 m of Tile 616591 with predictions (`poster_pred_tile616591.png`). **Figure 5:** CV block grid (`poster_cv_folds_pit_9t.png`). **Figure 6:** error strip, found / missed / unlabelled pit, three 50 m windows from a held-out cross-validation block of the training block (`poster_errors_9t.png`).
- Overlay colours on the red RRIM: pits blue #1A3CFF, pads yellow #FFE000, roads white.
- Body text about 600 words; Methods is a spec table plus short text.

### 12.2 Talks
- Series of decks `docs/presentation/WellSight_Presentation v2 … v18.pptx`, notes PDF, and builder scripts per version.
- v20 15-minute deck: `docs/presentation/v20_15min/WellSight_Presentation v20 15min.pptx` (commit d6dca5c); `docs/iterations/talk_15min_v20.md`. **Not checked against Tile 616591 numbers.**
- `WellSight_Presentation - shortened.pptx` (46 slides).
- **v21** (2026-11-28): `docs/presentation/v21_remotesensing/RemoteSensing_option2_v21.pptx`, 45 slides, 71 MB, in the user's RemoteSensing_option2 format (white slide, red band, UH logo, Calibri). Tile 616591 replaces 613590; "training block" replaces "9t"; lidar facts updated (leaf-off Nov 2019–Mar 2020, 2.7 ground points/m², 0.5 m, seven layers); pipeline and Tile 616591 figures rebuilt. Dropped: roads/drainage test-tile slides, the template's slide 3 (merged), the shortened title slide. **Not regenerated:** baked figures (study-area map, annotation maps, split and network diagrams, NISAR slide); references and appendix tables only lightly edited. Notes: `docs/iterations/talk_v21_remotesensing.md`. Commit 94ee71e is local and not pushed.
- NISAR 12-slide checkpoint deck (claude.ai artifact) and a Sept four-slide deck.

### 12.3 Written
- Methodology: `docs/lidar_methodology_brief.md` (23 KB, dense, for another LLM) and `docs/lidar_methodology_appendix.md` (0.4 MB generated: tile index, raster profiles, checkpoint contents, annotation schemas, fold tables, result files verbatim, run order, full source of 27 scripts).
- `docs/HOW_IT_WORKS.md`, `docs/RUNBOOK.md`, `docs/ROADMAP.md` (2026-07-06; its "where we are" is stale), `docs/development_history.md` (2026-04–06 narrative; stale on numbers), `docs/methodology.md` (stale).
- Articles/explainers in `docs/articles/` (pit research, filtering methods, Kang 2014, Ramachandran explained, outreach contact lists, well photo sources).
- Proposal-related: `docs/finesst/` and `docs/publication/` (**FINESST documents are plan-only**: no preliminary results, figures or "already built" claims).

### 12.4 Tools
- **Roads Studio** (`Roads Studio.bat`, `roads_studio/`): knob board for road post-processing.
- **UI** (`wellsight_ui.bat`, `ui/`): launcher and job pages.
- QGIS project `qgis/wellsight.qgz` (61 layers, all resolving) and per-grid projects.

---

## 13. Engineering and governance

### 13.1 Standing rules (from `CLAUDE.md` and project memory)
- **Documentation-first and documentation-maintenance:** every iteration gets `docs/iterations/<name>.md` (goal, inputs and provenance, parameters, results, interpretation, reproduce command); `LEADERBOARD.md` updated with every model result; `docs/analysis_log.md` is append-only, newest at top; `BACKLOG.md` checked before proposing directions.
- **Large-file rule:** any file ≥100 MB needs a `.gitignore` rule in the same change; audit with the `find -size +100M` + `git check-ignore` loop in `CLAUDE.md`.
- **Full-path rule:** every new item is reported with its full path.
- **Filename rule:** descriptive, unique, short.
- **Colourblind rule:** no red/green pair with different meanings; run the dataviz validator over all pairs (`--pairs all`). Validated palettes: lost/found (`#1F5FA8`, `#D97706`, `#A31515`) and classification. **The validator has not been run on the blue/yellow/white poster overlays.**
- **`_dupe` rule:** identical files get a `_dupe` suffix on the redundant copy; never delete or guess.
- **Literature-citation rule:** log every literature-based decision in `literature/CITATIONS.md` in the same change.
- **Quality control before publishing:** CRS consistency, spatial accuracy, classification validity, statistics, reproducibility.
- **Candidates only:** every detection carries a confidence score, a method and the distance to the nearest known well; never presented as confirmed.
- **User preferences recorded in memory:** push after major code changes (stage selectively, branch off default); fix root causes in training not with filters; no dense prose (define terms at first use, one idea per sentence); fork the user's own drafts before editing; never say "WellSight" in audience-facing material; match the user's voice in essays; state limits, do not shelve data-limited results; explain why, not just what; no Permian pitches; images go in the repo under `data/<area>/results` from a script.

### 13.2 Gates and checks
- Gate E: `tools/verify_no_path_literals.py` (226 literal path sites on 2026-08-12; 206 converted; 20 frozen in `docs/_ledgers/path_literals_baseline.json`).
- Duplicate detection `tools/find_duplicates.py`; reference index `docs/reference_index.csv`; script usage audits (`docs/script_usage_audit.md`, `docs/unused_scripts_report.md`).
- `pytest` from the repo root (`pytest.ini`); expansion smoke tests as in section 11.
- Protocol gates in `docs/plans/protocol_gates_and_metrics.md`.

### 13.3 Backups
Mirrors on E:, F:, H: and a T7 drive (`tools/backup_to_*`; last-run logs at the repo root; `docs/verify_backup_report.md`, `docs/backup_only_inventory.md`). **E: is the only backup of some history** (project memory, after the 2026-08 history rewrite). Raw LAZ and heavy rasters live on the mirrors, not on C:.

### 13.4 Branch and git state
Current branch `reorg/phase4`; main branch `main`. The working tree carries many unrelated modified and deleted files (NISAR code moves, derived index CSVs, figure PNGs) that predate this session. Commits from this session (983112e poster NAIP, 94ee71e talk v21) are local only.

---

## 14. Changes and corrections ledger (what was wrong, what was fixed)

| Date | What was wrong | Fix |
|---|---|---|
| 2026-07-27 | Instance precision of 3–6% was a measurement bug (extent, class, thresholds) | Re-scored: 0.54–0.69; conclusion withdrawn |
| 2026-08-12 | A dataset script moved folds and the 1 m stack was lost | Restored from E:; `--force` guard and source-directory trap |
| 2026-09-04/17 | Annotation grew; all prior pit/pad numbers stale | Retrained on ann712; banners on LEADERBOARD |
| 2026-09-23 | CV inner-validation draw is not reproducible: `set(man.block_id.unique())` holds NaN (209 pits and 345 pads have no block), so sets and `sorted()` are process-dependent | Evaluation now uses leave-one-fold-out and does not depend on it; the one-line fix (drop NaN) awaits a decision because it changes future splits |
| 2026-09-23 | LEADERBOARD headings say "all 712 pits / 995 pads" but 503 and 650 are scored | Noted; headings still to fix |
| 2026-11-04 | Record association and recall-gap results used the wrong input (matched detections dropped) | Withdrawn; rerun after the input contract is fixed |
| 2026-11-26 | Poster said relief windows of 25 m and 5 m; they are 12.5 m and 2.5 m (cells) | Corrected; `roughness_11` documented as `roughness_5` |
| 2026-11-26 | NISAR vectors ~1.29 m off the radar grid; D_A ddof and scaling | `to_radar()`, ddof=1, per-date scaling; reruns |
| 2026-11-26 | NISAR "pad_id dissolve bug" suspected | Checked: not real (995 of 995 unique) |
| 2026-11-27 | NISAR write-up said geocoder used ground plus 10% canopy | Erratum: bare ground only |
| 2026-11-27 | LEADERBOARD 0.21% flagged vs poster 0.13% | Different evaluations (127 rims thr 0.20 vs 503 rims F2); must not be paired |
| 2026-11-28 | Planet satellite image in Figure 1 | Replaced by NAIP June 2022; credits and CITATIONS updated |
| 2026-11-28 | NISAR write-up look-direction sentence backwards; 2.3 dB mis-described | Corrected after outside review |
| 2026-11-28 | Talk v21 first build overflowed the band, small Tile 616591 figure, blue subtitles, tiny pipeline text | Rescaled per slide; recoloured; figure widened |

---

## 15. Limits, caveats and things not established

1. **One tile, one survey, one annotator style.** Cross-validation measures stability. Only Tile 616591 (62 pits, 86 pads) measures transfer, and only for recall and a lower-bound precision. The drawn set on Tile 616591 may favour obvious features.
2. **Precision is a lower bound everywhere** and is invalid where annotation is incomplete (613590 block). The unmatched count is emitted as `n_unmatched_pred_NOT_FALSE_POSITIVES`. Phase 5 (blind, score-stratified review of detections) is the biggest bias fix and has not been done.
3. **Roads:** threshold 0.20, clean-subset recall, no precision, 39.8% chunk leakage on the full set.
4. **Shared normalisation statistics** leak 14 global numbers into each fold (negligible, not zero).
5. **Fold seeding:** pit fold 4 and pad fold 2 inner-validation draws were execution-order dependent in the first runs (held-out sets identical, numbers stand, not bit-reproducible).
6. **Deployed cutoffs disagree with CV:** `_postfilter_tile_candidates.py` uses pit 0.60, pad 0.70 and minimum areas of 20 and 300 m²; 158 of 712 annotated pit floors (22%) are under 20 m².
7. **One sensor, one season, one DEM method.** Leaf-off only; no steep terrain; Appalachian Plateau of Venango County only.
8. **No field verification.** Candidate wells are unconfirmed.
9. **DEP coordinates are not ground truth**; the annotator did not see them, and association with records is currently unscored (withdrawn).
10. **NISAR:** beta/provisional data, short stacks (8–12 dates per track vs 20–30 for persistent-scatterer screening), no VV over North America, windows chosen after looking in places (descriptive only), pads/pits tests low power.
11. **Do not re-run** `_build_pit_dataset_v2.py --force` or `_prep_road_1m.py` unless retraining everything downstream.
12. **Colourblind validation** of the poster's blue/yellow/white overlays is not done.

---

## 16. Open work and backlog

### 16.1 Poster
- Co-authors, funding text, QR target.
- Credit for Figure 2's base map provider.
- Verify the Gorantla and Sams citation years.
- Figures 3 (labels gallery) and 6 (error strip) still come from the training block; move them to Tile 616591 if the poster should show only unseen ground.
- Run the colourblind all-pairs validator on the overlays.
- Consider exporting the newer `pad.shp` (1,085 pads) and scoring pads on the full set.

### 16.2 Talk
- Check v20 15-minute deck against Tile 616591 numbers.
- Regenerate baked figures in v21 (study-area map, annotation maps, split/network diagrams, NISAR slide); enlarge the pipeline and Tile 616591 figures; trim the 71 MB file size.
- Push the local commits (983112e, 94ee71e) once you say so.

### 16.3 Science (from `docs/iterations/BACKLOG.md`, 705 lines; the main live items)
- **Operating-point policy:** pick cost ratio, review budget or conformal recall guarantee; replace deployed cutoffs; fix the NaN block bug.
- **Phase 4 test:** does the road alpha bump change ranked AP or only calibration?
- **Phase 5:** blind, stratified review of detections to remove the precision lower-bound bias.
- **Save logits, not only one class probability,** in future CV runs, so a true temperature can be fitted.
- **Pit/pad SMRF second seed** to pin down the −0.143 AP effect at IoU 0.5.
- **Road driving-surface watershed items:** edge-strength minimum, flat-ground roads, hand-traced width truth, pad seeding for counties with no annotations.
- **Expansion programme:** start with negative classes and record snapping once the withdrawn input is fixed.
- **NISAR:** the open review items listed in section 10.5; a second autumn of data; reflector or adjacent-tile lidar for position checks.

---

## 17. Documentation map and how to reproduce

### 17.1 Where to read
| Question | Read |
|---|---|
| What is the project and its current numbers? | this file, then `docs/lidar_methodology_brief.md` |
| Every raw number and script, verbatim | `docs/lidar_methodology_appendix.md` |
| Current pit/pad results | `docs/iterations/LEADERBOARD.md` (ann712 CV5 sections only; many rows are STALE) |
| What did we say we would revisit? | `docs/iterations/BACKLOG.md` |
| What happened on a given day? | `docs/analysis_log.md` (7,852 lines, newest first) |
| One experiment | `docs/iterations/<name>.md` (60 files) |
| Layout and paths | `STRUCTURE.md`, `config/paths.toml` |
| Scope, data dictionary, LAS report, design spec, pipeline | `docs/01_project_scope.md` … `05_processing_pipeline.md` (dated 2026-04) |
| Citations | `literature/CITATIONS.md` |
| NISAR | `nisar/README.md`, then `nisar/docs/NISAR_PROCESS_AND_OUTCOMES.md` |
| Expansions | `expansions/README.md`, `docs/plans/EXPANSION_MASTER_PLAN.md` |
| Poster | `docs/iterations/agu_poster_filled.md` |
| Talk v21 | `docs/iterations/talk_v21_remotesensing.md` |

### 17.2 Reproduce (current pipeline, run from the repo root)
Raw LAZ must first be restored from a mirror.
```
# 1. terrain stack for a block
python notebooks/wellsight_v2/s1_build/_build_derivatives.py --suffix <tile>_05 --res 0.5 --crs EPSG:6346 --dem-method delaunay --bbox <xmin,ymin,xmax,ymax> --tiles "<glob>"
# 2. labels and folds (do NOT add --force unless retraining everything)
python notebooks/wellsight_v2/s2_labels/_build_pit_dataset_v2.py
python notebooks/wellsight_v2/s2_labels/_build_pad_road_dataset.py
# 3. train the five-fold models (pit about 57 min, pad about 160 min on this GPU)
python notebooks/wellsight_v2/s3_train/_pit_unet_cv5.py
python notebooks/wellsight_v2/s3_train/_pad_unet_cv5.py
# 4. threshold-free ranking, calibration, operating-point sweep
python notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py
python notebooks/wellsight_v2/s5_eval/_operating_point_policy_sweep_pit_pad_9t.py
# 5. Tile 616591 ensemble
python notebooks/wellsight_v2/s5_eval/_tile616591_model_613590.py
# 6. poster
python agu_poster/_make_poster_locator.py
python agu_poster/_make_poster_figures.py
python agu_poster/_make_agu_poster.py --mockup
# 7. talk v21
python docs/presentation/v21_remotesensing/_build_pipeline_v21.py
python docs/presentation/v21_remotesensing/_build_tileB_figs_v21.py
python docs/presentation/v21_remotesensing/_build_v21_remotesensing.py
```
The full run order is in `docs/lidar_methodology_appendix.md` section 8; check argument names against each script header before running **[unverified: I did not execute these commands for this readout]**.

---

## 18. Inconsistencies in the repo records you should know about

- **README.md, ROADMAP.md, methodology.md and development_history.md were brought current or bannered on 2026-11-29.** The README is rewritten; the other three carry a STATUS banner pointing here. They described, respectively, the pre-correction precision of 3–6%, the 2026-07-06 plan, and the 2026-04–06 template-matching pipeline.
- **LEADERBOARD** has banners and many STALE rows; only the ann712 CV5 sections are current.
- **Ground-point density:** 2.62 (header inspection) vs 2.7 (later measurement) vs the old "about 4" (that is all returns, 4.32).
- **Tile naming (changed 2026-11-29):** the poster, talk, README and readout say training block (repo `9t`, nine tiles) and Tile 616591 (one tile inside the 613590 block, results in `data/613590/results/tile616591/`). Repo paths and older iteration docs still say `9t`, `613590`, Area A and Tile B.
- **Transfer figure:** the brief and some notes quote 91% pit recall on 613590 (153 floors, older annotation); the poster and talk now quote 98% on Tile 616591 (62 floors).
- **Older notes describe an earlier Figure 1** (Training block window, `poster_hero4_9t.png`, out-of-fold probabilities). The placed Figure 1 is now Tile 616591.
- **Poster text "712 pits and 995 pads"** is the all-area total; scored training-block counts are 503 and 650.
- **Duplicate/odd filenames** at the repo root (`Tab 1.md`, `_head.tmp`, `example region.png`, `little_box_thing.jpg`, `image_good_date.jpg`, `RemoteSensing_option2.pptx`, `test_line_cross_section.gpkg`) are untracked or scratch items **[unverified: not checked against git status]**.

---

*End of readout. Companion files: `docs/lidar_methodology_brief.md`, `docs/lidar_methodology_appendix.md`, `nisar/docs/NISAR_PROCESS_AND_OUTCOMES.md`.*
