# Derivative builder rework (2026-12-09)

## Goal
Faster `.laz` to derivative-stack build, plus optional new layers, without changing any model input.

## Changes
| file | change |
|---|---|
| `notebooks/wellsight_v2/s1_build/_build_derivatives.py` | per-tile PDAL crop in parallel (replaces the merged LAS); Withheld points dropped; 20 m crop buffer; Florinsky slope and Horn hillshade in numpy; threaded openness and filters; FFT for `tpi_15/25`; `features_<sfx>.tif`; `roughness_11`, `roughness_11_clean`; `--ml-only`, `--extras`, `--with-extras`, `--extras-only`; `_PROVENANCE.json` |
| `notebooks/wellsight_v2/_common.py` | multi-threaded GeoTIFF compression; dead commented writers removed |
| `notebooks/wellsight_v2/s1_build/_make_rrim.py` | colour-limit and nodata guards, internal mask, `--dlim`, `--gray-base` |
| `notebooks/wellsight/fetch/_fetch_pa_laz.py` | HTTP 416 resume fix, one session per thread, output under `data/_source/lidar/`, 2 workers |
| `tools/fetch_lidar_aws_pa.py` | partial tiles snapped to the 1,500 m grid, point pre-cut, parallel LAZ reader |

## Parameters of the extra layers
| layer | parameters | basis |
|---|---|---|
| `dem_breached` | 50 m radius, max cost 50, flat increment 1e-3, fill remaining | radius from the 1 m stream script; **cost cap chosen without any test** |
| `dem_filled`, `depth_in_sink` | `fix_flats=False` | keeps artificial gradients out of the depth |
| `svf` | R = 25 m, 16 directions | Zakšek et al. 2011 |
| `geomorphons` | search 25 m, flatness 1 degree, 10 forms | **not tuned**; 0 vs 1 degree script `s7_analysis/_geomorph_flat_angle_pits_9t.py` |

## Departures from the checklist
- Horn slope would differ from the training channel by up to 6 degrees, so slope is Florinsky.
- numba and cv2 are not installed; threads in numpy and scipy instead.
- New heavy outputs fall under the existing `.gitignore` rule `data/**/derived/**`.

## Results
Tested 2026-12-09 on tile 606605 (3400x3400, 0.5 m, built into a scratch folder) and on the 9t DEM.

| test | result |
|---|---|
| 9t: 7 model channels recomputed from the 9t DEM | bit-identical to the training rasters |
| AWS rebuild of 17TPF634569 | 17,067,160 points = USGS; all dimensions equal to the copy on disk; CRS 6346+5703 |
| driver, full build with extras | 154 s wall; point stage 56 s; `dem_breached` 3 s; SVF 16 s |
| `ground_density`, `intensity_ground` vs old laspy outputs | 0 cells differ |
| r(svf, openness_pos) | 0.965 all, 0.991 concave (758,861 cells) |

Inner 1.5 km tile, new `features` bands against the old rasters:

| channel | cells differing > 1e-4 | max | r |
|---|---|---|---|
| lrm_25 | 0.0043% | 0.026 | 0.9999999 |
| lrm_5 | 0.043% | 0.024 | 0.999999 |
| slope | 0.071% | 0.96 deg | 0.9999999 |
| tpi_05 | 0.012% | 0.026 | 0.9999999 |
| openness_pos / neg | 0.038% | 1.13 deg | 0.9999997 |
| roughness_11 (vs recomputed from the old DEM) | 0.16% | 0.22 | 0.9988 |

The differences come from the DEM: TIN tie-breaking changes with the stored coordinate offset (shown by re-running the old
points with another offset). `roughness_11` moves most because its float32 noise changes with any change in the window.

The `.venv` test suite: 233 pass, 4 skip, 1 fails (`test_paths_config`: `_common._DEFAULTS` has no `expansions` entry; not
from this work). Running it also rewrites the tracked `tests/fixtures/cornrow_test_tile.las`.

Bug found by testing: `fetch_lidar_aws_pa.py` never wrote the CRS record (EVLR). Fixed.

Not yet run: extras on 9t, 613590 and the other blind tiles; the 0 vs 1 degree geomorphon comparison.

## Reproduce
One command, `.laz` to RRIM (driver for the scripts above):
```bash
python notebooks/wellsight_v2/s1_build/_run_lidar_to_rrim.py --tile 606605 --with-extras
```
The underlying builder call:

Needs the repo `.venv` and the `pdal` CLI on PATH (conda env `lidar`).
```bash
python notebooks/wellsight_v2/s1_build/_build_derivatives.py \
    --tiles "data/_source/lidar/westernpa/USGS_LPC_PA_WesternPA_2019_D20_17TPG60[467]60[356].laz" \
    --bbox 605900,4604900,607600,4606600 --res 0.5 --suffix 606605_05 --out-dir <scratch dir> --with-extras
```

## COPC window read (2026-12-09)

**Builder reads COPC tiles through `readers.copc` with a bounds window** (user's snippet), `threads: 1` added because the default threaded read changes point order between runs (TIN tie-breaks). Both COPC tiles in `data/_source/lidar/westernpa` give the same point set as `readers.las` + crop. Crop read 4-12x faster at the default thread count; one-thread central 500 m window about 2.0 s vs about 6 s. 500 m build on 17TPF621594: two new runs identical; vs old reader DEM 0.0025% cells differ (max 7 mm), `features` 0.10% (max 0.46). Plain `.laz` tiles are unaffected.

## Speed levers 1-4 (2026-12-09)

**Builder speed levers 1-4 applied** (user's spec) in `_build_derivatives.py`, `_make_rrim.py`, `_run_lidar_to_rrim.py`. Ground-only crop for `--ml-only`; roughness skips the count convolution when there are no gaps; WhiteboxTools run together through their own subprocess calls (the stock wrapper does `os.chdir`, unsafe across threads); numba horizon scans for openness and SVF (arctan stays in NumPy); OpenCV disk max/min; 3x3 parallel Delaunay blocks with 30 m overlap; float32 RRIM, PIL preview, RRIM in-process. `numba` 0.68.1 and `opencv-python-headless` 5.1.0 installed in `.venv` (optional: the NumPy/SciPy paths remain). **606605 full run with extras and RRIM 151 s -> 125 s; `--ml-only` about 80 s -> 48 s.** openness, SVF, local_relief_10 and roughness_11 bit-identical to the NumPy path (9t and a gapped 606605). 9t contract: all 7 channels values identical (slope flagged only for the CRS label, 2D EPSG:6346 vs compound). Sub-tiled DEM vs single TIN on 606605: 276 of 11.56M cells differ (17 by >1 cm), not concentrated on seams; two `--ml-only` / full builds identical. **WBT least-cost breaching was already non-repeatable** (29% of cells differ between two old-code runs on one DEM, max 1.75 m); `--max_procs=1` makes it exact at the same 3 s. All six extras identical across two runs. pytest 233 pass, 4 skip, 1 known fail (`test_paths_config`).

Not done: converting tiles to COPC (spec: only for county-scale batches). Predicted 35-45 s full run was not reached; in a full run the single DSM + density + intensity PDAL job (about 27 s) now sets the point stage.

Reproduce: `.venv/Scripts/python.exe notebooks/wellsight_v2/s1_build/_run_lidar_to_rrim.py --tile 606605 --with-extras`
