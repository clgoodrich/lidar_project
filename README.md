# lidar_project

**Last updated: 2026-11-30.** Documentation index for the whole project: [`docs/README.md`](docs/README.md). This README describes the repository as it stands today. For the single most complete account (data, metadata, code, results, corrections, limits) read [`docs/project_readout_full_20261129.md`](docs/project_readout_full_20261129.md). For a fast, dense brief written for another model read [`docs/lidar_methodology_brief.md`](docs/lidar_methodology_brief.md).

Terrain-only feature detection from airborne lidar, with a radar side study, under one toolchain (Python, PDAL, GDAL, WhiteboxTools, PyTorch).

- **Lidar well-signature detection** (the main effort; internal working name "WellSight", which is never used on audience-facing material). Find the surface signs that old oil and gas wells leave under forest in western Pennsylvania: **pits**, **pads** and **access roads**.
- **NISAR radar side study** (`nisar/`). Does L-band radar carry a repeatable marker at known well pads, pits and equipment? Scoped to the training block (repo name `9t`).
- **Expansion programme** (`expansions/`). Twenty-one planned frameworks for other places, sensors and tasks. Code and synthetic tests exist; nothing confirmatory has run.

The earlier Barlow / FINESST Antarctic stream-change effort was parked and archived on 2026-08-12 (`data/_archive/parked/barlow_finesst/`). It is no longer part of the working tree. Permian (Texas) work was parked at the same time and removed from the worklist.

Every detection is a **candidate**. No site has been visited. Nothing here is a confirmed well.

---

## 1. The problem and the idea

Pennsylvania has a very large number of oil and gas wells drilled over 150+ years, many never documented. Old wells can leak methane and brine and are a physical hazard. Under forest, satellite and ordinary aerial imagery miss many of them (Ramachandran et al. 2024 report that canopy hides about half of well pads from satellites), and legacy DEP coordinates can be tens to hundreds of metres off.

An old well usually leaves up to three signs in the ground itself:

| Sign | What it is | Typical size in our hand-drawn labels |
|---|---|---|
| Pit | collapsed cellar or slush pit: a bowl with a raised rim | floor median 29 m² |
| Pad | the levelled work area | median 1,343 m² |
| Road | the access track to the pad | median 104 m per drawn line |

Leaf-off airborne lidar sees the bare ground under the trees. We build terrain rasters from the ground returns, train a small U-Net for each sign, and score the output against outlines a person drew by hand in QGIS (without the DEP well records in view).

## 2. Current results (2026-11-29)

All training-block numbers are block-wise 5-fold cross-validation, IoU ≥ 0.3, with the cutoff chosen on inner validation data to weight recall four times as heavily as precision (the "F2 cutoff"). Precision is a **lower bound** because a detection with no hand-drawn match may be a real feature nobody drew.

### Training block (repo name `9t`), 4.5 × 4.5 km, Venango County

| | Recall | Precision (lower bound) | Recall at IoU 0.5 | Ground flagged |
|---|---|---|---|---|
| Pits | **93%** (467 of 503) | 63% | 82% | 0.13% |
| Pads | **91%** (593 of 650) | 59% | 77% | 10% |
| Roads | **98%** (722 of 735 held-out 40 m chunks) | not object-scored | not applicable | 5.0% |

Threshold-free ranking (average precision at IoU 0.3, 95% block-bootstrap interval): pits 0.818 [0.778, 0.857], pads 0.745 [0.703, 0.789].

### Tile 616591 (17TPF616591, 1.5 km, never seen in training)

| | Drawn | Recall | Recall at IoU 0.5 | Precision (lower bound) | Ground flagged |
|---|---|---|---|---|---|
| Pits | 62 | **98%** (61 of 62) | 94% | at least 52% | 0.14% |
| Pads | 86 | **88%** (76 of 86) | 67% | at least 54% | 11% |

Source: `data/613590/results/tile616591/summary_tile616591.json` (mean of the five fold models, thresholds frozen from the training block). Tile 616591 is one small tile and its drawn set may favour obvious features, so treat it as a transfer check, not a guarantee.

### What these mean
- Recall is high and stable. The weak number is precision, and it never exceeds about 0.65 at any threshold.
- A 3.4× larger pretrained network did not beat the plain 7.8 M-parameter U-Net on pits (IoU 0.561 against 0.559). Pretraining helps pads by about 0.04–0.05 IoU. Data and labels, not architecture, limit pit accuracy.
- Recovering the ~1 M accurate ground returns the vendor leaves unassigned beyond an 18° scan angle does **not** improve pit detection (paired by fold, no |t| reaches 2).
- Radar (NISAR) did not add to lidar in any design tested; see section 7.

History note: until 2026-07-27 this README quoted precision of 3–6%. That was a measurement bug (extent and class mismatch, untuned thresholds), not a model result. Corrected values are 0.54–0.69. Older rows in `docs/iterations/LEADERBOARD.md` are marked STALE.

## 3. Names used for the same ground

| Poster and talk | Repo | Meaning |
|---|---|---|
| Training block | `9t` | 4.5 km block, x 619,500–624,000, y 4,593,000–4,597,500 (EPSG:6346). Training, validation, cross-validation |
| Tile 616591 | `tile616591` inside `data/613590/results/` | 1.5 km tile, x 616,500–618,000, y 4,591,500–4,593,000. Unseen in training |
| (parent block of Tile 616591) | `613590` | 4.5 km block west of the training block; out-of-domain tests |

## 4. Pipeline

```
LAZ tiles (USGS 3DEP PA_WesternPA_2019_D20, leaf-off, ~2.7 ground points per m2)
  -> PDAL via CLI: ground class only, Delaunay TIN -> 0.5 m DEM
  -> DSM, CHM, hillshade, slope, relief, openness, TPI, roughness
  -> 7-channel stack (lrm_25, lrm_5, slope, tpi_05, openness_pos, openness_neg, roughness)
  -> hand-drawn labels (QGIS) -> 375 m blocks -> 5 block-wise folds
  -> one four-level U-Net per sign (7.8 M parameters, focal loss, AdamW, 40 epochs)
  -> sliding-window inference -> threshold -> polygons
  -> match to hand outlines (greedy 1:1) -> recall, precision, AP, ground flagged
  -> review in QGIS -> corrections return as hard negatives
```
Roads run at 1 m with drainage as an explicit third class (channels look like roads in relief). Details, parameters and reasons: `docs/project_readout_full_20261129.md` sections 5 to 8.

## 5. Data

| Data | Source | Where |
|---|---|---|
| Lidar | USGS 3DEP, project `PA_WesternPA_2019_D20` (QL2), flown leaf-off Nov 2019 to Mar 2020 | `data/_source/lidar/` (raw LAZ is offloaded to mirror drives, not on C:) |
| Other lidar | PAMAP 2006–2008; McKean QL1 `PA_Northcentral_2019_B19`; Warren/Sheffield D20; Oil Creek | `data/_source/lidar/`, `data/mckean`, `data/warren`, `data/oilcreek` |
| Well records (reference only, never used to score) | PA DEP orphan list 2022-05-09; DEP oil and gas locations export 2026-04 (20,108 Venango rows) | `data/_source/reference/dep_wells/`, `legacy_data/` |
| Other states' well lists | IL, KS, KY, NY, OH, OK, WV, national orphan lists | `data/_source/reference/wells_*`, ledger `data/_source/_download_ledger.csv` |
| Aerial photo | NAIP, 2022-06-19, 0.6 m, via Microsoft Planetary Computer | fetched at figure-build time |
| Land cover | NLCD 2019, PA land cover | `data/_source/reference/` |
| Radar | NISAR L-band GSLC/SLC (beta, provisional), Sentinel-1 C-band, NOAA GHCN-Daily, PRISM | `nisar/` |
| Hand-drawn truth | pits 712, pads 995, roads 3,690 lines, drainage 1,791, decoys 112 | `qgis/annotations/annotations_proj.gpkg` and shapefiles beside it |

Canonical CRS: **EPSG:6346** (NAD83(2011) / UTM 17N). Always verify CRS from source headers before spatial operations.

## 6. Repository layout

```
CLAUDE.md             agent operating rules (documentation, data, naming, colour rules)
STRUCTURE.md          full directory map, tile keys, path conventions
config/paths.toml     single source of truth for every directory (use path_for("<key>"))
data/                 AREA-MAJOR: data/<area>/{derived,models,results,experiments}
  9t/ 613590/ ...     study areas (models trained in 9t)
  _source/            immutable raw lidar and reference data
  _results/ _experiments/ _pretrained/ _logs/ _archive/
qgis/                 wellsight.qgz (61 layers) and annotations/ (the hand-drawn truth)
notebooks/wellsight_v2/   ACTIVE code, by stage: s1_build s2_labels s3_train s4_infer s5_eval s6_review s7_analysis
nisar/                NISAR radar side study (README there; code, results, docs, writeup, reviews)
expansions/           one folder per expansion project (README there)
agu_poster/           AGU 44 x 44 in poster builders, figures, outputs
docs/                 analysis_log.md, iterations/, presentation/, plans/, publication/, articles/
literature/           CITATIONS.md master list, papers/ PDFs
roads_studio/ ui/     interactive road post-processing board; control UI
tools/ tests/         path gate, duplicate finder, move applier, backups; pytest
archive/ personal/    parked material; author-private files
```
`STRUCTURE.md` has the full tree. Heavy regenerable data lives in-repo but gitignored.

## 7. NISAR radar side study (tile 9t)

Question: at known sites, does NISAR show a repeatable marker tied to a well pad, pit or surface equipment? Start at `nisar/README.md`.

- Radar did **not** improve the lidar detector in any design tried (pre-set gate: gain of 0.05 AUC over rich lidar; pit test on 36 unseen pits gave −0.017, interval −0.055 to +0.020).
- Tile-wide pad scores (AUC 0.64) are a place effect; against decoys near each pad they fall to chance (0.48).
- Strongest lead: a small brightness contrast at 506 mapped pits (+0.25 dB in fall HH, +0.19 dB in summer HV against decoys), not yet tied to well sites in particular. Pad coherence, matched decoys: p = 0.056. Steel at pads is mostly terrain illumination after matching.
- Sentinel-1 C-band cross-check found no pit signal.
- No result may use dates before 2026-06-01 (`DATE_FLOOR`). Data are beta and provisional; validated reprocessing is expected in 2027.
- Write-ups: `nisar/docs/NISAR_PROCESS_AND_OUTCOMES.md`, `nisar/writeup/nisar_secondary_writeup_9t.pdf` (three pages).

## 8. Deliverables

- **AGU poster, 44 × 44 in:** `agu_poster/agu_poster_filled_44in.pptx` and `.pdf`. Figure 1 is a four-panel Tile 616591 window (NAIP aerial, red relief map, pad probability, pit probability). Rules: Georgia only, no bold, colourblind-safe. Notes: `docs/iterations/agu_poster_filled.md`.
- **Talk decks:** `docs/presentation/` (versions v2–v18, the 15-minute v20, and v21 in the RemoteSensing_option2 format at `docs/presentation/v21_remotesensing/RemoteSensing_option2_v21.pptx`, 45 slides).
- **Methodology brief and appendix:** `docs/lidar_methodology_brief.md`; `docs/lidar_methodology_appendix.md` (generated, every script and result file).
- **Tools:** Roads Studio (`Roads Studio.bat`), control UI (`wellsight_ui.bat`).

## 9. Documentation system (enforced)

- Every experiment: a write-up in `docs/iterations/<name>.md` (goal, inputs and provenance, parameters, results, interpretation, reproduce command). 60 write-ups exist.
- `docs/iterations/LEADERBOARD.md`: all model results. Only the "ann712" cross-validation sections are current.
- `docs/iterations/BACKLOG.md`: the live "revisit later" list.
- `docs/analysis_log.md`: append-only, newest at top, every decision and run.
- `literature/CITATIONS.md`: every literature-based decision, with the files it produced.
- Stale-on-purpose records: `docs/development_history.md` and `docs/methodology.md` (2026-04–06 template-matching era), `docs/03_las_inspection_report.md` (as of 2026-04-13). Each carries a banner.

## 10. Environment

Windows 11, Python 3.13 in a repo `.venv`, miniconda GDAL/OGR on PATH. Libraries: rasterio, geopandas/pyogrio, numpy/scipy, laspy (headers only), PyTorch and torchvision, ultralytics, whitebox, python-pptx, matplotlib. **PDAL's Python bindings do not work here:** every PDAL step writes a pipeline JSON and runs the CLI through `subprocess` (`run_pdal` in `notebooks/wellsight_v2/_common.py`). QGIS is used for annotation and review. Tests: `pytest` from the repo root.

## 11. Data policy and rules

- **No file ≥ 100 MB enters git.** Every heavy output gets a `.gitignore` rule in the same change (audit loop in `CLAUDE.md`).
- `output_wells.csv` and the DEP records are read-only; work from copies.
- All remote-sensing inputs are public. Candidates are labelled *candidate*, never confirmed.
- Colourblind rule: no red/green pair with different meanings in any figure; validate all pairs.
- Filenames: `<section>_<what>_<meaning>_<area>.<ext>`, about 45 characters or fewer. Renames go through `tools/apply_moves.py` (logged in `docs/MOVES.csv`, reversible).
- Report the full path of every new file.

## 12. Limits you should know

1. One 4.5 km training area, one survey, one annotator style. Tile 616591 (62 pits, 86 pads) is the only transfer measure, and only for recall and a lower-bound precision.
2. Precision is a lower bound everywhere and invalid where annotation is incomplete (the full 613590 block is about 70% annotated).
3. Roads are scored at threshold 0.20, on a clean subset of chunks, with no object-level precision.
4. Deployed cutoffs in `s4_infer/_postfilter_tile_candidates.py` disagree with the cross-validated ones and have not been replaced (an operating-point policy decision is pending).
5. No field verification.
6. Leaf-off lidar, Appalachian Plateau terrain only; untested on steep terrain or other regions.

## 13. Reproducing

Restore the raw LAZ from a mirror first. Then, from the repo root:

```
python notebooks/wellsight_v2/s1_build/_build_derivatives.py --suffix <tile>_05 --res 0.5 --crs EPSG:6346 --dem-method delaunay --bbox <xmin,ymin,xmax,ymax> --tiles "<glob>"
python notebooks/wellsight_v2/s3_train/_pit_unet_cv5.py
python notebooks/wellsight_v2/s3_train/_pad_unet_cv5.py
python notebooks/wellsight_v2/s5_eval/_tile616591_model_613590.py
python agu_poster/_make_agu_poster.py --mockup
```
The complete run order is in `docs/lidar_methodology_appendix.md` section 8; every iteration write-up carries the command for its own numbers. Check each script's header for arguments.
