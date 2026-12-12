# WellSight detection pipeline: from terrain rasters to scored detections

Generated 2026-12-09 by `tools/build_detection_handoff.py` from git commit `c046e33` plus uncommitted changes in: `xpansions/0_prerequisites/p1_splits_manifests/src/_pit_unet_iso_train_9t.py`, `notebooks/wellsight_v2/s5_eval/_tile616591_model_613590.py`, `notebooks/wellsight_v2/s5_eval/_tile616591_pr_613590.py`, `notebooks/wellsight_v2/s5_eval/_wp1_rescore_pit_pad_9t.py`. **Do not edit by hand**; re-run the builder.
Companion to `docs/handoff/lidar_laz_to_rrim_pipeline.md` (download → DEM → derivatives → RRIM). Code sections at the end are
verbatim copies of the scripts the project runs. Written for an outside agent to review.

## 0. Scope and one correction to a common assumption
**The RRIM is not a model input.** It is a visualisation for people. The detectors read a 7-channel stack of raw terrain
derivatives (section 2). Everything below starts from the derivative rasters written by `_build_derivatives.py`.

Targets: **reserve pits** (sunken basin + berm, about 12–16 m across) and **well pads** (levelled clearings) of oil wells, mostly
drilled 1960–85 (PA DEP records over the training block), under forest in Venango County, Pennsylvania.

## 1. Areas and truth
| area | role | extent |
|---|---|---|
| `9t` | training and 5-fold CV | 4.5 km × 4.5 km, EPSG:6346 x 619500–624000, y 4593000–4597500, 0.5 m |
| Tile 616591 (inside block 613590) | independent test, never trained on | x 616500–618000, y 4591500–4593000 |
| 606605, 610608, 613602, 616597 | blind test tiles, drawn at random 2026-12-08 (seed 20261208) | not yet labelled |

Truth = hand-drawn polygons, `qgis/annotations/` (EPSG:4326 on disk, reprojected on read): `pit_inside` (pit floor), `pit_full` /
`pit_wall`, `pad`, roads. In 9t: 503 pit floors in 115 pit-bearing blocks, 650 pads in 129 pad-bearing blocks (the CV truth sets).
Truth is one annotator; unmatched detections are not necessarily false (undocumented wells exist), so precision is a lower bound.

## 2. Feature stack (section A)
7 float32 channels at 0.5 m, in this order: `lrm_25`, `lrm_5`, `slope`, `tpi_05`, `openness_pos`, `openness_neg`, `roughness_11`.
Written as one multi-band GeoTIFF (`data/9t/derived/05/features_pit_9t_05.tif`); both pit and pad models read it.
Normalisation: per-channel mean/sd. The original models used one global set from training blocks; the leak-free pit models fit
mean/sd per fold on 5,000 training windows and store them in the checkpoint. Inference always uses the checkpoint's mean/sd.
**Reviewer note:** the script that built the 9t stack is in `archive/`; new tiles are stacked by `_predict_on_tile.py` (section F).

## 3. Labels and spatial blocks (sections B, C)
- Pit labels: 0 background, 1 floor (`pit_inside`), 2 wall (`pit_wall`). Pad labels: 0 background, 1 pad.
- 9t is cut into a 12 × 12 grid of **375 m blocks**. Every pit, pad and road takes the split of the block it sits in.
- 5-fold CV is **by block** (pits 115 blocks, pads 129). In each fold, 20% of the non-held-out blocks are inner validation.
- The **leak-free split file** (`data/9t/results/wp1_rescore/splits/cv_splits_future_9t_v1.json`, hash checked and stored in each
  checkpoint) is read, never rebuilt.

## 4. Models and training (sections D, E)
| | pits | pads |
|---|---|---|
| network | U-Net, 4 down / 4 up, base 32 channels, conv-BN-ReLU blocks | same |
| classes | 3 (bg, floor, wall) | 2 (bg, pad) |
| patch | 256 px (128 m) | 384 px (192 m) |
| loss | focal cross-entropy (Lin 2017), α = (0.05, 0.475, 0.475), γ = 2 | α = (0.15, 0.85), γ = 2 |
| optimiser | AdamW, lr 1e-3, weight decay 1e-4, cosine decay, AMP | same |
| batch / epochs | 16 / 40 | 8 / 40 |
| sampling | windows centred on a feature ± 30 m jitter, plus random backgrounds; D4 flips/rotations | ± 40 m |
| best epoch | highest inner-validation IoU score | same |
| cutoffs | F1- and F2-optimal probability on inner validation, per fold | same |

**The leak and its fix.** The original sampler constrained only the window *centre*, so 19–24% of pit windows and 31–36% of pad
windows reached held-out or inner-validation ground. The leak-free trainers reject any window that touches those blocks
(`IsolatedSampler`). The leak-free **pit** trainer also uses the frozen split file and fold-local normalisation (buffer 0 m,
5,000 normalisation windows, torch seed 20261208 + fold). The leak-free **pad** trainer isolates windows but keeps its own fold
assignment and the global normalisation: a remaining small leak.

## 5. Inference and post-processing (sections F, G)
- Sliding window over the tile, patch-sized windows with overlap, Hann-weighted blending on test tiles. The 9t out-of-fold mosaic
  used uniform averaging (an inconsistency found in the audit).
- Pit score = floor probability. Threshold at the fold's cutoff, connected components → polygons, drop pits < 4 m² and
  pads < 100 m². Score per polygon = mean probability.
- Ensemble on a test tile = mean of the five fold models' probabilities; its cutoff = mean of the five fold cutoffs (uncalibrated).

## 6. Scoring (section G)
- One-to-one matching of predicted to drawn polygons at IoU ≥ 0.3 (also 0.5). Greedy by score; Hungarian gives identical counts.
- Recall, precision, false positives per km², share of ground flagged.
- 95% intervals: **block bootstrap** over 375 m blocks, B = 2000; paired bootstrap for model differences.
- Threshold-free: ranked average precision (VOC envelope) from low-cutoff proposals.

## 7. Current results (leak-free models; full table in `docs/iterations/LEADERBOARD.md`)
| | recall @IoU 0.3 [95% CI] | precision | FP/km² |
|---|---|---|---|
| pits, 9t CV, F2 cutoff | 0.924 [0.904, 0.944] | 0.656 | 15.1 |
| pads, 9t CV, F2 cutoff | 0.891 [0.861, 0.918] | 0.564 | 24.6 |
| pits, Tile 616591, single fold mean / ensemble | 0.926 / 0.952 | 0.546 (ens.) | 21.8 (ens.) |
| pads, Tile 616591, single fold mean / ensemble | 0.819 / 0.826 | 0.555 (ens.) | 25.3 (ens.) |

## 8. Run commands
```bash
python notebooks/wellsight_v2/s2_labels/_build_pit_dataset_v2.py --dry-run          # refuses to reassign the split without --force
python expansions/0_prerequisites/p1_splits_manifests/src/_pit_unet_iso_train_9t.py \
    --splits data/9t/results/wp1_rescore/splits/cv_splits_future_9t_v1.json --buffer-m 0 --norm-windows 5000 --epochs 40
python notebooks/wellsight_v2/s3_train/_pad_unet_iso_cv5.py --folds 5 --epochs 40
python notebooks/wellsight_v2/s5_eval/_wp1_rescore_pit_pad_9t.py
python notebooks/wellsight_v2/s5_eval/_tile616591_pr_613590.py
```

## 9. Known issues an outside reviewer should check
1. Pad leak-free training still uses global normalisation and its own folds (section 4).
2. Ensemble cutoff on test tiles is the mean of fold cutoffs, not calibrated.
3. 9t out-of-fold blending (uniform) differs from test-tile blending (Hann).
4. The feature-stack builder for 9t is archived; there is no single maintained stacking script used by both training and inference.
5. **`roughness_11` channel mismatch risk.** The 9t training channel is the DEM standard deviation in an **11 × 11-cell window**
   (5.5 m at 0.5 m; checked 2026-12-09: correlation 0.94 and mean ratio 0.96 against a recomputed 11 × 11 std, versus 0.87 / 2.03
   for 5 × 5). The current derivative builder writes only `roughness_5` (5 × 5). `_predict_on_tile.py` looks for `roughness_11` at
   0.5 m and only falls back to `roughness_5` for 1 m suffixes. Any 0.5 m tile built with the current builder therefore lacks the
   training channel; substituting `roughness_5` would feed values about half the size the models learned.
6. One annotator; no inter-annotator agreement yet. Pads are drawn more consistently than pit walls.
7. Unmatched detections include undocumented wells, so precision and FP/km² are bounds, not exact.
8. Stage 2 (pit + pad + road fusion, candidate re-scoring) is planned, not built.

## 10. Code (verbatim)

### A. Feature stack (7 channels) for 9t: ARCHIVED script that produced the stack in use
`notebooks/wellsight_v2/s1_build/archive/_stack_features.py` (82 lines, sha1 55aba7e3e0)

```python
"""Stack the per-pixel input features into a single multi-band float32 GeoTIFF.

Output: data/derivatives/tiles/9t/features_pit_9t_05.tif (7 bands, float32, tiled, deflate)
Channels (in order):
  1 lrm_25       2 lrm_5      3 slope        4 tpi_05
  5 openness_pos 6 openness_neg  7 roughness_11
Also writes feature_stats.json with per-channel mean/std computed over TRAIN blocks only.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import rasterize

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import DERIV_9T as D

CHANNELS = [
    ("lrm_25",       "lrm_25_9t_05.tif"),
    ("lrm_5",        "lrm_5_9t_05.tif"),
    ("slope",        "slope_9t_05.tif"),
    ("tpi_05",       "tpi_05_9t_05.tif"),
    ("openness_pos", "openness_pos_9t_05.tif"),
    ("openness_neg", "openness_neg_9t_05.tif"),
    ("roughness_11", "roughness_11_9t_05.tif"),
]


def main():
    paths = [(name, D / fname) for name, fname in CHANNELS]
    for _, p in paths:
        if not p.exists():
            raise FileNotFoundError(p)

    with rasterio.open(paths[0][1]) as r0:
        profile = r0.profile.copy()
        H, W = r0.height, r0.width
        transform = r0.transform
    print(f"Reference grid: {W} x {H} @ 0.5 m")

    out_path = D / "features_pit_9t_05.tif"
    profile.update(count=len(paths), dtype="float32", compress="deflate",
                   predictor=3, tiled=True, blockxsize=512, blockysize=512,
                   BIGTIFF="YES", nodata=np.nan)

    # Load TRAIN block mask for stats
    blocks = gpd.read_file(D / "pit_blocks_9t.gpkg", layer="blocks")
    train_blocks = blocks[blocks.split == "train"]
    train_mask = rasterize(
        [(g, 1) for g in train_blocks.geometry],
        out_shape=(H, W), transform=transform, fill=0, dtype="uint8",
    ).astype(bool)
    print(f"Train mask: {int(train_mask.sum())} px = {train_mask.mean()*100:.1f}% of tile")

    stats = {}
    with rasterio.open(out_path, "w", **profile) as dst:
        for i, (name, src) in enumerate(paths, start=1):
            with rasterio.open(src) as r:
                arr = r.read(1).astype(np.float32)
                if r.nodata is not None:
                    arr = np.where(arr == r.nodata, np.nan, arr)
            # Stats from train block, excluding NaN
            vals = arr[train_mask]
            vals = vals[np.isfinite(vals)]
            mu, sd = float(np.mean(vals)), float(np.std(vals))
            stats[name] = {"mean": mu, "std": sd, "p2": float(np.percentile(vals, 2)),
                           "p98": float(np.percentile(vals, 98))}
            print(f"  band {i} {name:14s}  mean={mu:8.3f}  std={sd:8.3f}  "
                  f"p2={stats[name]['p2']:8.2f}  p98={stats[name]['p98']:8.2f}")
            dst.write(arr, i)
            dst.set_band_description(i, name)

    with open(D / "feature_stats.json", "w") as f:
        json.dump(stats, f, indent=2)
    print(f"\nWrote {out_path.name} and feature_stats.json")


if __name__ == "__main__":
    main()
```

### B1. Pit labels, 375 m block grid, per-pit manifest
`notebooks/wellsight_v2/s2_labels/_build_pit_dataset_v2.py` (379 lines, sha1 5062cffedb)

```python
"""Build the pit label raster, the spatial-block split, and the per-pit manifest.

Rewrite of ``_build_pit_dataset.py``. Same outputs and same values; three
differences that matter.

**It refuses to reassign the split unless told to.** Regenerating the manifest
moves every block tally, and therefore every CV5 fold, away from whatever the
deployed checkpoints were trained against. That happened for real on
2026-08-12 and was recovered only from the E: mirror -- see
``docs/golden/NON_DETERMINISTIC.md:28-62``. ``--force`` is a decision to retrain
everything downstream, not a way past a prompt.

**Nothing is written until every input has been validated**, so a failed run
cannot leave a fresh raster beside a stale manifest. The original wrote the
raster at its line 77 and the manifest at 159, and currently dies in between.

**``--out-dir`` and ``--dry-run``** make it possible to see what a run would do
without touching the live training inputs. Their absence is how the 2026-08-12
incident happened.

It no longer writes the pad mask the original emitted as ``mask_plat_9t_05.tif``:
zero readers repo-wide, and byte-identical to ``labels_pad_9t_05.tif`` from
``_build_pad_road_dataset.py``. The stale copy now sits at
``mask_pad_9t_05_dupe.tif`` under the _dupe rule.
Dropping it also means the pad layer is never loaded -- ``pad_id`` already rides
on ``pit_inside``.

Inputs
    data/9t/derived/05/dem_9t_05.tif        reference grid; nothing is resampled
    qgis/annotations/annotations_proj.gpkg  layers pit_inside, pit_wall

Outputs (into <out-dir>)
    labels_pit_9t_05.tif      uint8: 0=bg, 1=pit_floor, 2=pit_wall, nodata=255
    pit_blocks_9t.gpkg        layer "blocks", all 144 cells, carrying `split`
    pit_dataset_manifest.csv  pit_inside_id, pad_id, block_id, split, centroid_x/y

Run
    python notebooks/wellsight_v2/s2_labels/_build_pit_dataset_v2.py --dry-run
    python notebooks/wellsight_v2/s2_labels/_build_pit_dataset_v2.py --out-dir /tmp/scratch
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Mapping, NamedTuple, Sequence

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from shapely.geometry import box

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent))          # notebooks/wellsight_v2, for _common
sys.path.insert(0, str(_HERE))                 # s2_labels, for _manifest_guard

from _common import DERIV_9T, normalize_ids, path_for, read_layer
from _manifest_guard import check_or_refuse

# Spatial-block grid: 12 x 12 = 144 cells over the 4.5 km tile, each 375 m.
# Finer grid -> more blocks contain pits -> better-balanced splits.
GRID_NX, GRID_NY = 12, 12
#: Fractions of PITS, not of blocks. Pits cluster on pads, so splitting by block
#: count could hand test a fifth of the blocks and a twentieth of the pits.
SPLIT_FRACS: dict[str, float] = {"train": 0.70, "val": 0.15, "test": 0.15}
RNG_SEED = 42

REF_NAME = "dem_9t_05.tif"
LABELS_NAME = "labels_pit_9t_05.tif"
BLOCKS_NAME = "pit_blocks_9t.gpkg"
#: Carries no area or resolution token, unlike every other output. That breaks
#: the descriptive-filename rule, but 12 readers hardcode it. Follow-up.
MANIFEST_NAME = "pit_dataset_manifest.csv"


class Grid(NamedTuple):
    """The reference DEM's grid. Every output copies these numbers verbatim,
    which is what makes label pixel (r, c) the same ground as feature pixel
    (r, c)."""
    profile: dict
    transform: rasterio.Affine
    height: int
    width: int
    bounds: rasterio.coords.BoundingBox
    crs: rasterio.crs.CRS

    @property
    def px_m2(self) -> float:
        """Ground area of one pixel, m^2. 0.5 x 0.5 = 0.25 at the usual grid."""
        return self.transform.a * (-self.transform.e)


def load_grid(ref_path: Path) -> Grid:
    with rasterio.open(ref_path) as r:
        return Grid(r.profile.copy(), r.transform, r.height, r.width, r.bounds, r.crs)


def load_pits(ann_path: Path, grid: Grid) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Read the two pit layers and validate them against the reference grid.

    ``read_layer`` resolves canonical layer names against legacy ones and
    normalizes the ID columns, so a pre-rename GeoPackage loads unchanged.
    """
    pit_inside = read_layer(ann_path, "pit_inside")
    pit_wall = read_layer(ann_path, "pit_wall")

    # The block grid is built from the DEM's bounds but was historically stamped
    # with the ANNOTATION crs. If those ever diverge the sjoin below either
    # raises or, worse, mis-assigns every pit. Compare CRS objects, never their
    # str(): the DEM carries full WKT PROJCS while DST_CRS is "EPSG:6346", and
    # CRS.__eq__ compares by definition.
    for name, gdf in (("pit_inside", pit_inside), ("pit_wall", pit_wall)):
        if gdf.crs is None:
            raise SystemExit(f"{name} has no CRS; expected {grid.crs.to_string()}")
        if gdf.crs != grid.crs:
            raise SystemExit(
                f"CRS mismatch on {name}\n"
                f"  reference grid : {grid.crs.to_string()}\n"
                f"  annotation     : {gdf.crs.to_string()}\n"
                "Reproject the annotation upstream. Doing it here would silently "
                "shift every centroid and every burned pixel.")

    # A duplicated or null id would be collapsed silently by the sjoin lookup.
    ids = pit_inside["pit_inside_id"]
    if ids.isna().any():
        raise SystemExit(f"pit_inside has {int(ids.isna().sum())} rows with no pit_inside_id")
    if ids.duplicated().any():
        dupes = sorted(ids[ids.duplicated()].unique())[:10]
        raise SystemExit(f"pit_inside_id is not unique; repeated: {dupes}")

    return pit_inside, pit_wall


def rasterize_labels(pit_inside: gpd.GeoDataFrame,
                     pit_wall: gpd.GeoDataFrame,
                     grid: Grid) -> np.ndarray:
    """Burn the annotations onto the grid: 0 background, 1 floor, 2 wall.

    Walls are listed first so floors paint over them where they overlap.
    ``all_touched=False`` means a pixel is claimed only if its CENTRE falls
    inside the shape -- True would fatten every pit by a half-pixel of invented
    rim, 25 cm at 0.5 m.
    """
    shapes = ([(g, 2) for g in pit_wall.geometry if g and not g.is_empty]
              + [(g, 1) for g in pit_inside.geometry if g and not g.is_empty])
    if not shapes:
        # rasterize() raises on an empty iterable; an empty annotation set is a
        # legitimate (if useless) input, so return a blank grid instead.
        return np.zeros((grid.height, grid.width), dtype="uint8")

    label = rasterize(shapes, out_shape=(grid.height, grid.width),
                      transform=grid.transform, fill=0, dtype="uint8",
                      all_touched=False)

    # Protect the downstream contract where it is produced rather than where it
    # is consumed: _dl.py:99 FocalLoss(ignore=255) and _pit_unet_v2_infer.py
    # hardcode {0, 1, 2}.
    seen = set(np.unique(label).tolist())
    if not seen <= {0, 1, 2}:
        raise SystemExit(f"label raster holds unexpected classes: {sorted(seen)}")
    return label


def write_labels(path: Path, label: np.ndarray, grid: Grid) -> None:
    """Write the label raster on the DEM's exact profile.

    Deliberately not _common.write_tif: make_profile hardcodes tiled=True /
    blocksize=512, while the DEM (and therefore every existing label raster) is
    tiled=False with 9000x1 row strips. Matching those bytes is what lets a v1
    and v2 run be compared by sha256.
    """
    profile = grid.profile.copy()
    profile.update(dtype="uint8", count=1, nodata=255,
                   compress="deflate", predictor=2)
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(label, 1)


def build_blocks(grid: Grid, nx: int = GRID_NX, ny: int = GRID_NY) -> gpd.GeoDataFrame:
    """The nx-by-ny chessboard, row-major from the bottom-left.

    Every cell is kept, including the pit-free ones: four s7_analysis scripts
    take unary_union over every row to define "the 9t region", and dropping the
    empties would silently shrink it.
    """
    minx, miny, maxx, maxy = (grid.bounds.left, grid.bounds.bottom,
                              grid.bounds.right, grid.bounds.top)
    bw, bh = (maxx - minx) / nx, (maxy - miny) / ny
    ij = [(i, j) for j in range(ny) for i in range(nx)]
    return gpd.GeoDataFrame(
        {"block_id": [j * nx + i for i, j in ij],
         "ix": [i for i, _ in ij],
         "iy": [j for _, j in ij],
         "geometry": [box(minx + i * bw, miny + j * bh,
                          minx + (i + 1) * bw, miny + (j + 1) * bh) for i, j in ij]},
        crs=grid.crs)


def assign_blocks(pit_inside: gpd.GeoDataFrame, blocks: gpd.GeoDataFrame,
                  grid: Grid) -> tuple[pd.DataFrame, gpd.GeoDataFrame]:
    """Place each pit in a block by its centroid, and tally pits per block.

    Centroid, not overlap, so a pit straddling a block edge counts once.
    ``block_id`` stays float64 -- the off-grid pits force NaN into it, and
    Int64 would rewrite 77.0 as 77 in the CSV that 12 readers parse.
    """
    pits = pit_inside[["pit_inside_id", "pad_id"]].copy()
    centroids = pit_inside.geometry.centroid
    pits["cx"], pits["cy"] = centroids.x, centroids.y

    probes = gpd.GeoDataFrame(pits[["pit_inside_id"]], geometry=centroids, crs=grid.crs)
    hit = gpd.sjoin(probes, blocks[["block_id", "geometry"]],
                    how="left", predicate="intersects")
    # predicate="intersects" over a partition can match two blocks on a shared
    # edge. The original silently kept the first; make it loud instead, because
    # a duplicated probe would also corrupt the positional assignment below.
    if len(hit) != len(pits):
        extra = hit.index[hit.index.duplicated()].unique().tolist()[:10]
        raise SystemExit(
            f"{len(hit) - len(pits)} centroid(s) matched more than one block "
            f"(probe rows {extra}); the block grid is not a clean partition.")
    pits["block_id"] = hit["block_id"].values

    blocks = blocks.copy()
    blocks["n_pits"] = (blocks.block_id.map(pits.block_id.value_counts())
                        .fillna(0).astype(int))
    return pits, blocks


def assign_splits(blocks: gpd.GeoDataFrame,
                  fracs: Mapping[str, float] = SPLIT_FRACS,
                  seed: int = RNG_SEED) -> tuple[gpd.GeoDataFrame, dict[int, str]]:
    """Deal pit-bearing blocks into train/val/test, balanced on PIT COUNT.

    Shuffle once with a fixed seed, then give each block to whichever split is
    furthest below its target. Ties go to the first key in ``fracs`` -- build
    ``running`` in that order so reordering the dict cannot silently flip it.
    """
    blocks = blocks.copy()
    bearing = (blocks[blocks.n_pits > 0][["block_id", "n_pits"]]
               .sample(frac=1, random_state=seed).values)
    total = int(sum(n for _, n in bearing))
    targets = {s: total * f for s, f in fracs.items()}
    running = {s: 0 for s in fracs}
    split_of: dict[int, str] = {}
    for bid, n_pits in bearing:
        chosen = max(running, key=lambda s: targets[s] - running[s])
        split_of[int(bid)] = chosen
        running[chosen] += int(n_pits)

    # Pit-free blocks are "unused", spelled exactly: _build_pad_road_dataset.py
    # reads it back with str() and propagates it into the pad and road manifests.
    blocks["split"] = blocks["block_id"].map(split_of).fillna("unused")
    return blocks, split_of


def build_manifest(pits: pd.DataFrame, split_of: Mapping[int, str]) -> pd.DataFrame:
    """One row per pit: which block it sits in and which split that block took.

    ``block_id`` is float64 here; the map still hits because hash(77.0) ==
    hash(77). Casting it to int would break the NaN rows.
    """
    pits = pits.copy()
    pits["split"] = pits["block_id"].map(split_of).fillna("unused")
    manifest = pits[["pit_inside_id", "pad_id", "block_id", "split", "cx", "cy"]].copy()
    manifest.columns = ["pit_inside_id", "pad_id", "block_id", "split",
                        "centroid_x", "centroid_y"]
    return manifest


def report(grid: Grid, label: np.ndarray, blocks: gpd.GeoDataFrame,
           manifest: pd.DataFrame) -> None:
    n_floor = int((label == 1).sum())
    n_wall = int((label == 2).sum())
    print(f"Label pixels: floor={n_floor} ({n_floor * grid.px_m2:.0f} m^2)  "
          f"wall={n_wall} ({n_wall * grid.px_m2:.0f} m^2)")

    # The original never surfaced either of these. Ten percent of the training
    # set vanishing with no message is how you find out six months later.
    off = int(manifest.block_id.isna().sum())
    print(f"Off-grid: {off} of {len(manifest)} pit centroids fall outside the "
          f"reference grid -> 'unused'")
    no_pad = int(manifest.pad_id.isna().sum())
    print(f"No pad:   {no_pad} of {len(manifest)} pits sit on no drawn pad")

    print("\nBlock split summary:")
    for s in ("train", "val", "test", "unused"):
        sub = blocks[blocks.split == s]
        print(f"  {s:7s}  blocks={len(sub):3d}  pits={int(sub.n_pits.sum()):4d}")

    print("\nManifest split counts:")
    print(manifest["split"].value_counts().to_string())


def build(*, ann_path: Path, out_dir: Path, ref_path: Path | None = None,
          grid_nx: int = GRID_NX, grid_ny: int = GRID_NY,
          fracs: Mapping[str, float] = SPLIT_FRACS, seed: int = RNG_SEED,
          force: bool = False, dry_run: bool = False) -> int:
    # The DEM is an INPUT and lives with the derivative stack, not with the
    # outputs. Defaulting it to out_dir made --out-dir unusable on a scratch
    # directory, which is the flag's whole purpose.
    ref_path = ref_path or (DERIV_9T / REF_NAME)
    labels_path = out_dir / LABELS_NAME
    blocks_path = out_dir / BLOCKS_NAME
    manifest_path = out_dir / MANIFEST_NAME

    grid = load_grid(ref_path)
    print(f"Reference grid: {grid.width} x {grid.height} @ {grid.transform.a} m, "
          f"bounds={tuple(grid.bounds)}")
    print(f"Annotations:    {ann_path}")
    print(f"Output dir:     {out_dir}\n")

    pit_inside, pit_wall = load_pits(ann_path, grid)
    print(f"Loaded {len(pit_inside)} pit floors, {len(pit_wall)} rims")

    # Everything above this line is read-only. The guard sits here, once, so a
    # refusal leaves every output exactly as it was -- including the raster,
    # which the original replaced before it could fail.
    check_or_refuse(manifest_path, id_col="pit_inside_id",
                    new_count=len(pit_inside), force=force)

    label = rasterize_labels(pit_inside, pit_wall, grid)
    blocks = build_blocks(grid, grid_nx, grid_ny)
    pits, blocks = assign_blocks(pit_inside, blocks, grid)
    blocks, split_of = assign_splits(blocks, fracs, seed)
    manifest = build_manifest(pits, split_of)

    report(grid, label, blocks, manifest)

    if dry_run:
        print("\n--dry-run: nothing written. Would have written:")
        for p in (labels_path, blocks_path, manifest_path):
            print(f"  {p}")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    # Manifest last on purpose: if the process dies mid-write the old row count
    # survives, so the next run is refused rather than sailing through on a
    # half-updated state.
    write_labels(labels_path, label, grid)
    print(f"\nWrote {labels_path.name}")
    blocks.to_file(blocks_path, layer="blocks", driver="GPKG")
    print(f"Wrote {blocks_path.name}")
    manifest.to_csv(manifest_path, index=False)
    print(f"Wrote {manifest_path.name}  ({len(manifest)} pits)")

    # The layer four s7_analysis scripts union over. Cheap to confirm.
    from pyogrio import list_layers
    written = [n for n, _ in list_layers(str(blocks_path))]
    assert written == ["blocks"], f"{blocks_path.name} holds {written}"
    assert len(blocks) == grid_nx * grid_ny, f"{len(blocks)} blocks, expected {grid_nx * grid_ny}"
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ann", type=Path,
                    default=path_for("truth") / "annotations_proj.gpkg",
                    help="annotation GeoPackage (legacy column names are accepted)")
    ap.add_argument("--out-dir", type=Path, default=DERIV_9T,
                    help="where the three outputs go")
    ap.add_argument("--ref", type=Path, default=None,
                    help=f"reference DEM (default: {DERIV_9T / REF_NAME})")
    ap.add_argument("--force", action="store_true",
                    help="reassign the split even though the annotation count changed. "
                         "This invalidates the held-out claim behind every deployed "
                         "checkpoint until they are retrained.")
    ap.add_argument("--dry-run", action="store_true",
                    help="compute and report, write nothing")
    args = ap.parse_args(argv)

    return build(ann_path=args.ann, out_dir=args.out_dir, ref_path=args.ref,
                 force=args.force, dry_run=args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
```

### B2. Pad and road labels on the same block grid
`notebooks/wellsight_v2/s2_labels/_build_pad_road_dataset.py` (269 lines, sha1 b6ef2296f7)

```python
"""Build labels and manifests for pad segmentation, road segmentation, and road classification.

WHAT THIS IS FOR
----------------
`_build_pit_dataset_v2.py` decided the train/val/test split by cutting the tile
into a 12x12 grid of blocks and handing each block to a split. This script does
NOT re-decide anything. It reads that block grid and asks, for every pad and
every road, which block do you sit in -- and therefore which split are you.

That inversion is the whole idea. Pits, pads and roads then never disagree about
which ground is held out, so a patch centred on a training pad cannot overlap a
block the pit model is being scored on.

THREE GRANULARITIES, ONE GRID
-----------------------------
    pads   -> one row per polygon
    roads  -> one row per ~40 m CHUNK of a polyline (see CHUNK_M below)
    points -> one row per sample point every 4 m along a line

All three carry a block_id and a split traced back to the same grid.

Outputs (under data/derivatives/tiles/9t/):
    labels_pad_9t_05.tif        uint8  0=bg, 1=pad
    labels_road_9t_05.tif        uint8  0=bg, 1=road  (roads buffered 1.5 m)
    pad_dataset_manifest.csv    one row per pad: pad_id, block_id, split, centroid_x/y
    road_dataset_manifest.csv    one row per road LINE: road_id, kind, block_id, split, mid_x/y
    road_classifier_samples.csv  one row per sample POINT along lines (for the classifier)
    road_chunks_9t.gpkg          the chunk GEOMETRY, so eval can draw what it scored

Reads pit_blocks_9t.gpkg, so it is stale the moment the pit dataset is rebuilt.
Nothing enforces that coupling -- rerun this after every pit dataset rebuild.
"""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from shapely.geometry import LineString

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import DERIV, DERIV_9T as D, path_for, read_layer

ANN = path_for("truth") / "annotations_proj.gpkg"
REF = D / "dem_9t_05.tif"
BLOCKS = D / "pit_blocks_9t.gpkg"

ROAD_BUFFER_M = 1.5  # half-width for road rasterization
SAMPLE_STRIDE_M = 4.0  # sample points along lines for the classifier
CHUNK_M = 40.0  # split long road/not_road polylines into ~40 m segments so the
                # U-Net samples patch centers ALONG every road (not just the
                # midpoint) and the eval scores comparable-length units. Drainage
                # already arrives pre-chunked from the cross-section filter.


def chunk_line(line: LineString, chunk_m: float):
    """Split a polyline into ~chunk_m segments (densified to ~5 m vertices).

    Two reasons, both about fairness rather than convenience:

    TRAINING  the sampler centres a patch on each row. Leave a 2 km road as one
              row and the model only ever sees its midpoint.
    EVAL      a 2 km road and a 30 m spur are not the same unit. Scoring them
              as if they were lets one long correct road hide fifty short misses.
    """
    if line is None or line.is_empty:
        return []
    if line.length <= chunk_m:
        return [line]                       # already short enough, leave it alone
    # Cut at evenly spaced distances along the line, so every piece is the same
    # length rather than however the original vertices happened to fall.
    n = int(np.ceil(line.length / chunk_m))
    edges = np.linspace(0.0, line.length, n + 1)
    out = []
    for t0, t1 in zip(edges[:-1], edges[1:]):
        # Re-densify to ~5 m vertices. interpolate() walks the true curve, so a
        # chunk cut from a bend keeps the bend instead of becoming a chord.
        inner = max(2, int(np.ceil((t1 - t0) / 5.0)) + 1)
        ts = np.linspace(t0, t1, inner)
        seg = LineString([(p.x, p.y) for p in (line.interpolate(t) for t in ts)])
        if not seg.is_empty and seg.length > 0:
            out.append(seg)
    return out


def assign_split(geom_or_pt, blocks):
    """Look up which block (and thereby split) a point or geometry falls in.

    This is the inversion described at the top of the file: the feature asks the
    grid, rather than the grid handing out splits. A polygon is reduced to its
    centroid first, so a pad straddling a block boundary lands in exactly one
    block instead of two.

    Anything outside every block returns the literal string "unused" -- the same
    token the pit manifest writes, and the one `_build_pad_road_dataset` consumers
    filter on. It is not None and it is not "test".
    """
    if geom_or_pt is None or getattr(geom_or_pt, "is_empty", True):
        return None, "unused"
    if hasattr(geom_or_pt, "centroid"):
        pt = geom_or_pt.centroid if geom_or_pt.geom_type != "Point" else geom_or_pt
    else:
        pt = geom_or_pt
    hit = blocks[blocks.geometry.contains(pt)]
    if len(hit):
        return int(hit.iloc[0].block_id), str(hit.iloc[0].split)
    return None, "unused"


def sample_along_line(line: LineString, stride_m: float):
    """One point every stride_m along a line, for the road CLASSIFIER.

    Different job from chunk_line. The classifier does not segment; it answers
    "is this spot on a road, yes or no" at a point, so it wants dense point
    samples rather than geometry.
    """
    pts = []
    L = line.length
    if L < 1.0:
        # Shorter than a metre: one sample at the midpoint, or the stride
        # arithmetic below would yield nothing at all.
        pts.append(line.interpolate(0.5, normalized=True))
        return pts
    n = max(1, int(L // stride_m))
    for i in range(n + 1):
        d = min(i * stride_m, L)   # clamp so the last sample lands on the end
        pts.append(line.interpolate(d))
    return pts


def main():
    # Step 1. Take the grid from the DEM. Everything rasterized below has to land
    # on exactly this grid or the labels will not line up with the features.
    with rasterio.open(REF) as r:
        profile = r.profile.copy()
        H, W = r.height, r.width
        tf = r.transform
        crs = r.crs

    # Step 2. Read the block grid the pit builder already decided, plus the four
    # annotation layers. `not_roads` are things a human looked at and ruled out --
    # they are negatives, not missing data, and the classifier needs them.
    blocks = gpd.read_file(BLOCKS, layer="blocks")
    pad = read_layer(ANN, "pad")
    roads = read_layer(ANN, "roads")
    not_roads = read_layer(ANN, "not_roads")
    drainage = (read_layer(ANN, "drainage")
                if "drainage" in gpd.list_layers(ANN)["name"].tolist()
                else gpd.GeoDataFrame(geometry=[], crs=roads.crs))
    print(f"pad={len(pad)}  roads={len(roads)}  not_roads={len(not_roads)}  "
          f"drainage={len(drainage)}")

    # --- Step 3. pad label raster (binary) ---
    # A pad is drawn as a polygon, so it rasterizes directly: every cell whose
    # centre falls inside a pad becomes 1. No buffering needed.
    #
    # WATCH OUT: rasterize() returns an all-zero array for an empty shape list.
    # It does not raise. A label raster of nine million zeros writes, compresses
    # and opens in QGIS exactly like a good one -- check the printed pixel count.
    pad_arr = rasterize(
        [(g, 1) for g in pad.geometry if g and not g.is_empty],
        out_shape=(H, W), transform=tf, fill=0, dtype="uint8",
    )
    p1 = profile.copy()
    p1.update(dtype="uint8", count=1, nodata=255, compress="deflate", predictor=2)
    with rasterio.open(D / "labels_pad_9t_05.tif", "w", **p1) as dst:
        dst.write(pad_arr, 1)
    print(f"labels_pad_9t_05.tif  ({int(pad_arr.sum())} px = {int(pad_arr.sum()*0.25)} m^2)")

    # --- Step 4. road label raster (binary, buffered) ---
    # Roads are drawn as centrelines, which have no width, so rasterizing them
    # raw would give a one-cell thread. Buffer by the half-width first: 1.5 m
    # each side approximates a single-lane haul road.
    buffered = [g.buffer(ROAD_BUFFER_M) for g in roads.geometry if g and not g.is_empty]
    road_arr = rasterize(
        [(g, 1) for g in buffered],
        out_shape=(H, W), transform=tf, fill=0, dtype="uint8",
    )
    with rasterio.open(D / "labels_road_9t_05.tif", "w", **p1) as dst:
        dst.write(road_arr, 1)
    print(f"labels_road_9t_05.tif  ({int(road_arr.sum())} px = {int(road_arr.sum()*0.25)} m^2)")

    # --- Step 5. pad manifest: one row per pad polygon ---
    # The rasters above say WHERE things are. The manifest says which ones the
    # sampler may centre a patch on, and which split each belongs to. Without it
    # the trainer has pixels but no list of examples.
    pad_rows = []
    for _, row in pad.iterrows():
        if row.geometry is None or row.geometry.is_empty:
            continue
        bid, split = assign_split(row.geometry, blocks)
        c = row.geometry.centroid
        pad_rows.append({"pad_id": int(row.pad_id), "block_id": bid, "split": split,
                          "centroid_x": c.x, "centroid_y": c.y,
                          "area_m2": float(row.geometry.area)})
    pad_man = pd.DataFrame(pad_rows)
    pad_man.to_csv(D / "pad_dataset_manifest.csv", index=False)
    print(f"pad_dataset_manifest.csv  splits={pad_man['split'].value_counts().to_dict()}")

    # --- Step 6. road CHUNK manifest + chunk geometries (used by the road U-Net) ---
    # Roads/not_roads are long polylines -> chunk them so every ~40 m becomes its
    # own patch center (training) and eval unit. Drainage is already short chunks.
    chunk_rows = []   # -> road_dataset_manifest.csv (centers + split for sampler)
    chunk_geoms = []  # -> road_chunks_9t.gpkg (geometry for eval)
    # Three sources, one loop. `kind` is carried through to the manifest so the
    # trainer can weight them differently: road is the positive, not_road is a
    # human-confirmed negative, drainage is the confuser that used to be scored
    # as a false road. Drainage arrives pre-chunked from the cross-section
    # filter, so do_chunk is False for it.
    for src, kind, do_chunk in [(roads, "road", True),
                                (not_roads, "not_road", True),
                                (drainage, "drainage", False)]:
        for i, row in src.reset_index(drop=True).iterrows():
            g = row.geometry
            if g is None or g.is_empty:
                continue
            segs = chunk_line(g, CHUNK_M) if do_chunk else [g]
            for j, seg in enumerate(segs):
                # The chunk's midpoint decides its split. A 40 m chunk cannot
                # meaningfully straddle a 375 m block, so one lookup is enough.
                mid = seg.interpolate(0.5, normalized=True)
                bid, split = assign_split(mid, blocks)
                lid = f"{kind}_{i}_{j}"
                chunk_rows.append({"line_id": lid, "kind": kind,
                                   "parent_id": i, "seg_idx": j,
                                   "block_id": bid, "split": split,
                                   "mid_x": mid.x, "mid_y": mid.y,
                                   "length_m": float(seg.length)})
                chunk_geoms.append({"line_id": lid, "kind": kind, "split": split,
                                    "geometry": seg})
    road_man = pd.DataFrame(chunk_rows)
    road_man.to_csv(D / "road_dataset_manifest.csv", index=False)
    gchunks = gpd.GeoDataFrame(chunk_geoms, crs=roads.crs)
    gchunks.to_file(D / "road_chunks_9t.gpkg", layer="chunks", driver="GPKG")
    for k in ("road", "not_road", "drainage"):
        sub = road_man[road_man.kind == k]
        if len(sub):
            used = sub[sub.split.isin(["train", "val", "test"])]
            print(f"road_dataset_manifest.csv  {k:9s} chunks={len(sub):5d}  "
                  f"in-tile median_len={used.length_m.median():.0f}m  "
                  f"splits={used['split'].value_counts().to_dict()}")
    print(f"wrote road_chunks_9t.gpkg ({len(gchunks)} chunks)")

    # --- Step 7. road classifier sample points (per POINT along lines) ---
    # A separate, much simpler model from the U-Net: given the terrain channels
    # at one location, is this a road? Trained on points, so it needs points --
    # label 1 from roads, label 0 from the human-rejected not_roads.
    pt_rows = []
    for src, kind, label in [(roads, "road", 1), (not_roads, "not_road", 0)]:
        for i, row in src.reset_index(drop=True).iterrows():
            line_id = f"{kind}_{i}"
            if row.geometry is None or row.geometry.is_empty:
                continue  # keep i aligned with the gpkg row order used by eval
            for pt in sample_along_line(row.geometry, SAMPLE_STRIDE_M):
                bid, split = assign_split(pt, blocks)
                pt_rows.append({"line_id": line_id, "kind": kind, "label": label,
                                "block_id": bid, "split": split,
                                "x": pt.x, "y": pt.y})
    pts_df = pd.DataFrame(pt_rows)
    pts_df.to_csv(D / "road_classifier_samples.csv", index=False)
    by_split = pts_df.groupby(["label", "split"]).size().unstack(fill_value=0)
    print(f"road_classifier_samples.csv  total={len(pts_df)}")
    print(by_split)


if __name__ == "__main__":
    main()
```

### C1. Leak-free split: shared library
`expansions/0_prerequisites/p1_splits_manifests/src/_split_core_lib_9t.py` (239 lines, sha1 dea4460d06)

```python
"""P1 core. Deterministic CV block splits, list hashing and window-leakage geometry for tile 9t.

Purpose
    One module that every P1 stage script imports. It holds no data paths of its own except through
    the historical trainers' constants, which it reads lazily so the trainers stay the source of truth.
    Nothing here edits the trainers.

What is here
    trainer(task)                     the historical trainer module (_pit_unet_cv5 / _pad_unet_cv5), lazily
    load_manifest(task)               manifest DataFrame with canonical id columns
    held_out_folds(man, k, seed, fn)  historical held-out assignment (assign_folds, NaN dropped by groupby)
    inner_split(man, held, k, ...)    inner val / train per fold, mode "historical" (NaN kept, the bug) or "fixed"
    make_splits(...)                  {fold: {"held_out", "inner_val", "train"}} for every fold
    canonical(obj), lists_hash(obj)   canonical JSON and its SHA-256 (the identity of a split)
    window_boxes(r0, c0, patch, tf)   pixel windows as world rectangles
    count_window_leaks(boxes, polys)  how many windows overlap a forbidden polygon with positive area
    receptive_field_px(model, ...)    receptive field of a model, measured from gradient support

Inputs (through the trainers)
    data/9t/derived/05/pit_dataset_manifest.csv, pad_dataset_manifest.csv, pit_blocks_9t.gpkg, pad_blocks_9t.gpkg

Outputs
    None. Library only.

Run
    Not a script. `python -m pytest -q expansions/0_prerequisites/p1_splits_manifests/src/test_p1.py -p no:cacheprovider`
"""
from __future__ import annotations

import hashlib
import importlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[3] / "_shared" / "src"))
import expkit as ek  # noqa: E402

S3_TRAIN = ek.REPO / "notebooks" / "wellsight_v2" / "s3_train"
TASKS = ("pit", "pad")
TRAINER = {"pit": "_pit_unet_cv5", "pad": "_pad_unet_cv5"}
ID_COL = {"pit": "pit_inside_id", "pad": "pad_id"}
COUNT_COL = {"pit": "n_pits", "pad": "n_pads"}
ROLES = ("held_out", "inner_val", "train")
BUFFER_ROLE = "buffer"          # train blocks removed by the P1 S4 buffer (block mode). Never trained or scored.


# ----------------------------------------------------------------------------- trainer access
def trainer(task: str):
    """Import the historical trainer module read-only. Importing it trains nothing."""
    if str(S3_TRAIN) not in sys.path:
        sys.path.insert(0, str(S3_TRAIN))
    return importlib.import_module(TRAINER[task])


def load_manifest(task: str, path: Path | None = None) -> pd.DataFrame:
    from _common import normalize_ids
    p = Path(path) if path else trainer(task).MANIFEST
    if not p.exists():
        raise FileNotFoundError(f"manifest for {task} not found at {p}")
    return normalize_ids(pd.read_csv(p))


def task_params(task: str) -> dict:
    """Seed, inner fraction, patch and jitter exactly as the trainer defines them."""
    t = trainer(task)
    return dict(seed=int(t.CV_SEED), inner_val_frac=float(t.INNER_VAL_FRAC), patch=int(t.PATCH),
                jitter_m=float(t.JITTER_M), assign_folds=t.assign_folds,
                manifest=Path(t.MANIFEST), blocks=Path(t.BLOCKS))


# ----------------------------------------------------------------------------- splits
def held_out_folds(man: pd.DataFrame, k: int, seed: int, assign_folds, count_col: str = "n") -> dict[int, list[int]]:
    """Historical held-out lists. groupby drops NaN block ids, exactly as the trainers do."""
    n_per = man.groupby("block_id").size().rename(count_col).reset_index()
    fold_of = assign_folds(n_per[["block_id", count_col]], k, seed)
    out = {f: [] for f in range(k)}
    for b, f in fold_of.items():
        out[int(f)].append(int(b))
    return {f: sorted(v) for f, v in out.items()}


def inner_split(man: pd.DataFrame, held: list[int], fold: int, seed: int, frac: float,
                mode: str = "fixed") -> tuple[list, list]:
    """Inner validation and training blocks for one fold.

    historical  rest = sorted(set(man.block_id.unique()) - set(held)). NaN stays in the set and lands at a
                position that depends on the process (hash(nan) is id-based on Python >= 3.10).
    fixed       NaN dropped and ids cast to int before the sort (P1 S2 step 4).
    The draw is np.random.default_rng(seed + 1000 * fold).permutation(rest), first round(frac * n) are val.
    """
    if mode == "historical":
        rest = sorted(set(man.block_id.unique()) - set(held))
    elif mode == "fixed":
        rest = sorted(int(b) for b in set(man.block_id.dropna().astype(int).unique()) - set(int(h) for h in held))
    else:
        raise ValueError(mode)
    rng = np.random.default_rng(ek.child_seed(seed, fold))
    shuf = list(rng.permutation(np.array(rest, dtype=float if mode == "historical" else np.int64)))
    nv = max(1, int(round(frac * len(shuf))))
    val, tr = sorted(shuf[:nv]), sorted(shuf[nv:])
    if mode == "fixed":
        return [int(b) for b in val], [int(b) for b in tr]
    # keep NaN visible as None so the historical lists can be hashed and compared
    def clean(v):
        return [None if (isinstance(b, float) and math.isnan(b)) else int(b) for b in v]
    return clean(val), clean(tr)


def make_splits(man: pd.DataFrame, k: int, seed: int, frac: float, assign_folds, mode: str = "fixed") -> dict:
    held = held_out_folds(man, k, seed, assign_folds)
    out = {}
    for f in range(k):
        val, tr = inner_split(man, held[f], f, seed, frac, mode)
        out[f] = {"held_out": held[f], "inner_val": val, "train": tr}
    return out


def check_roles(splits: dict, expected_blocks: set[int] | None = None) -> list[str]:
    """QC. No NaN, no block in two roles within a fold, union equals the expected block set."""
    problems = []
    for f, roles in splits.items():
        seen: dict[int, str] = {}
        for role in ROLES + ((BUFFER_ROLE,) if BUFFER_ROLE in roles else ()):
            for b in roles[role]:
                if b is None or (isinstance(b, float) and math.isnan(b)):
                    problems.append(f"fold {f}: NaN block in {role}")
                    continue
                if b in seen:
                    problems.append(f"fold {f}: block {b} in {seen[b]} and {role}")
                seen[b] = role
        if expected_blocks is not None and set(seen) != set(expected_blocks):
            problems.append(f"fold {f}: union of roles {len(seen)} blocks != expected {len(expected_blocks)}")
    held_all = [b for r in splits.values() for b in r["held_out"]]
    if len(held_all) != len(set(held_all)):
        problems.append("a block is held out in more than one fold")
    return problems


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def lists_hash(obj) -> str:
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


def fold_hashes(splits: dict) -> dict:
    return {str(f): {role: lists_hash(r[role]) for role in ROLES + (BUFFER_ROLE,) if role in r}
            for f, r in splits.items()}


def near_held_out(splits: dict, blocks_gdf, buffer_m: float) -> dict[int, list[int]]:
    """Per fold, the train blocks that overlap the held-out ground dilated by buffer_m (positive area).

    Same test as the P2 block buffer (mitre join, overlap area above 1e-6 m2). Raises if a listed block has
    no polygon, so a missing geometry can never pass as 'far away'."""
    g = blocks_gdf.assign(block_id=blocks_gdf.block_id.astype(int)).set_index("block_id").geometry
    out = {}
    for f, roles in splits.items():
        missing = sorted((set(roles["held_out"]) | set(roles["train"])) - set(g.index))
        if missing:
            raise AssertionError(f"fold {f}: blocks without a polygon {missing[:10]}")
        held = g.loc[roles["held_out"]].union_all().buffer(buffer_m, join_style="mitre")
        out[f] = sorted(int(b) for b in roles["train"] if g.loc[b].intersection(held).area > 1e-6)
    return out


def apply_block_buffer(splits: dict, blocks_gdf, buffer_m: float) -> tuple[dict, dict[int, list[int]]]:
    """Block-mode buffer. Train blocks within buffer_m of held-out ground move to role 'buffer'.

    Deterministic (pure geometry, no draw). Held-out and inner-validation lists are unchanged.
    Returns (new splits, removed ids per fold)."""
    near = near_held_out(splits, blocks_gdf, buffer_m)
    out = {}
    for f, roles in splits.items():
        rm = set(near[f])
        out[f] = {**roles, "train": [b for b in roles["train"] if b not in rm], BUFFER_ROLE: sorted(rm)}
    return out, near


# ----------------------------------------------------------------------------- window geometry
def window_boxes(r0, c0, patch: int, transform):
    """Pixel windows (top-left row, col, square side) to shapely boxes in world coordinates."""
    import shapely
    r0, c0 = np.asarray(r0, float), np.asarray(c0, float)
    a, e, x0, y0 = transform.a, transform.e, transform.c, transform.f
    xmin, xmax = x0 + c0 * a, x0 + (c0 + patch) * a
    ya, yb = y0 + r0 * e, y0 + (r0 + patch) * e
    return shapely.box(xmin, np.minimum(ya, yb), xmax, np.maximum(ya, yb))


def count_window_leaks(boxes, polys, eps: float = 1e-6) -> tuple[int, np.ndarray]:
    """Windows that overlap any forbidden polygon with positive area. Shared edges do not count.

    Returns (count, boolean array per window).
    """
    import shapely
    from shapely.strtree import STRtree
    boxes = np.asarray(boxes)
    hit = np.zeros(len(boxes), bool)
    polys = list(polys)
    if not len(boxes) or not polys:
        return 0, hit
    shrunk = shapely.buffer(boxes, -eps, join_style="mitre")
    tree = STRtree(polys)
    idx = tree.query(shrunk, predicate="intersects")
    if idx.size:
        hit[np.unique(idx[0])] = True
    return int(hit.sum()), hit


# ----------------------------------------------------------------------------- receptive field
def receptive_field_px(model, in_ch: int, size: int = 512, seed: int = 0) -> dict:
    """Receptive field of the centre output pixel, measured as the support of its input gradient.

    Random input, eval mode, CPU. The support is the set of input pixels with a non-zero gradient.
    Returns the full width and the radius in pixels. Raises if the support touches the input border,
    which means `size` was too small to measure it.
    """
    import torch
    torch.manual_seed(seed)
    m = model.cpu().eval()
    x = torch.randn(1, in_ch, size, size, requires_grad=True)
    y = m(x)
    c = size // 2
    y[0, :, c, c].sum().backward()
    g = x.grad.abs().sum(1)[0].numpy() > 0
    rows, cols = np.where(g.any(1))[0], np.where(g.any(0))[0]
    if rows.min() == 0 or cols.min() == 0 or rows.max() == size - 1 or cols.max() == size - 1:
        raise RuntimeError(f"receptive field reaches the {size} px border. Use a larger size.")
    width = int(max(rows.max() - rows.min() + 1, cols.max() - cols.min() + 1))
    radius = int(max(c - rows.min(), rows.max() - c, c - cols.min(), cols.max() - c))
    return {"width_px": width, "radius_px": radius, "measured_on_px": size}
```

### C2. Leak-free split: writes the frozen split file
`expansions/0_prerequisites/p1_splits_manifests/src/_split_future_write_9t.py` (305 lines, sha1 47cf88a4cf)

```python
"""P1 S2. Write the immutable future split file for the 9t pit and pad CV, or verify an existing one.

Purpose
    Build the deterministic split (P1 S2 algorithm) and save it as one JSON with explicit block lists per
    task, fold and role. Held-out lists come from the historical assign_folds and seed, so they do not
    change. Inner validation is drawn from `sorted(int ids not held out)` with
    `np.random.default_rng(seed + 1000 * k)` and the 20% rule. The file also records the seed, the dropped
    NaN row counts, the manifest SHA-256 and a SHA-256 of every list. A file that exists is never
    overwritten. A new version gets a new name (`--version 2`).
    Buffer (review P1-02). The derived buffer per task is read from the P1 S4 buffer JSON through
    `ek.read_buffer`. In `block` mode (default) every train block that overlaps held-out ground dilated by
    the buffer moves to role `buffer` in that fold. The count per fold is saved as `buffer_removed_by_fold`.
    In `window` mode the lists stay and the sampler must reject windows. A missing buffer stops the
    writer unless `--no-buffer` is given (exploratory, saved as buffer_m null).
    `--verify FILE` recomputes everything from the manifests and checks the file. It compares every field
    (seed, inner fraction, list hashes, counts, buffer, lists). Declared exclusions are re-derived from
    the audit file they name, and its sha256 must match. It fails on any difference, also after a rehash.

QC (fail closed)
    No NaN id, no block in two roles within a fold, union of roles (with `buffer`) equals the block set,
    held-out lists equal the exporter lists in data/9t/results/splits/cv_split_blocks_<task>_9t.csv.

Inputs
    data/9t/derived/05/pit_dataset_manifest.csv, pad_dataset_manifest.csv (through the trainers)
    data/9t/results/splits/cv_split_blocks_{pit,pad}_9t.csv (exporter, held-out lists only)
    data/9t/results/splits/buffer_derivation_9t.json (--buffer-json, P1 S4) and pit/pad_blocks_9t.gpkg

Outputs
    <out-dir>/cv_splits_future_9t_v<version>.json
    Default out-dir C:/Users/colto/Documents/GitHub/lidar_project/data/9t/results/splits/
    Run record under expansions/0_prerequisites/p1_splits_manifests/results/<run_id>/

Run
    python expansions/0_prerequisites/p1_splits_manifests/src/_split_future_write_9t.py [--buffer-json FILE] [--buffer-mode block] [--out-dir DIR] [--version 1]
    python expansions/0_prerequisites/p1_splits_manifests/src/_split_future_write_9t.py --verify data/9t/results/splits/cv_splits_future_9t_v1.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _split_core_lib_9t as sc  # noqa: E402
ek = sc.ek

K = 5
BUFFER_MODES = ("block", "window")
# 2026-11-06. User accepted the default buffer mode `window` ("take defaults"). Train blocks keep their role and
# the sampler rejects windows within the buffer of held-out ground. Change freely.
DEFAULT_BUFFER_MODE = "window"
PATH_KEYS = ("manifest", "blocks")        # path strings are not compared by verify. Their hashes are.


def _p2():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "p2_audit_set" / "src"))
    import _audit_guard_lib as ag
    return ag


def audit_exclusion(path: Path, allow_unfrozen: bool = False) -> tuple[set[int], dict]:
    """Audit and buffer block ids of a P2 audit file, and the traceable source record {path, sha256}."""
    aud = _p2().load_audit(path, allow_unfrozen=allow_unfrozen)
    return set(aud.block_id.astype(int)), {"path": str(path), "sha256": aud.attrs["sha256"]}


def buffer_spec(task: str, path: Path) -> dict:
    """Derived buffer for one task from the P1 S4 buffer JSON (through ek.read_buffer). Raises if absent."""
    return {"buffer_m": float(ek.read_buffer(task, path)), "path": str(path), "sha256": ek.sha256(path)}


def build(manifests: dict[str, Path | None] | None = None, exporter_dir: Path | None = None,
          check_exporter: bool = True, exclude: set[int] | None = None, exclude_source: dict | None = None,
          buffers: dict[str, dict | None] | None = None, blocks: dict[str, Path | None] | None = None,
          buffer_mode: str = DEFAULT_BUFFER_MODE) -> dict:
    """The split document for every task. Raises on any QC problem.

    exclude      block ids (P2 audit and buffer rows) removed from every role after the historical fold
                 assignment. Held-out lists then become subsets of the historical ones. Fold assignment is
                 not redone, so the folds stay comparable with the historical models. exclude_source is
                 {path, sha256} of the audit file, so verify() can re-derive the set.
    buffers      {task: buffer_spec(...) or None}. A task without an entry gets no buffer, recorded as null.
    buffer_mode  block   train blocks overlapping held-out ground dilated by the buffer move to role 'buffer'
                 window  lists unchanged. The near blocks are counted and the sampler must reject windows
    """
    if buffer_mode not in BUFFER_MODES:
        raise ValueError(f"buffer_mode {buffer_mode} not in {BUFFER_MODES}")
    exclude = set(exclude or ())
    if exclude and not (isinstance(exclude_source, dict) and exclude_source.get("sha256")):
        raise ValueError("exclusions need a traceable exclude_source {path, sha256} (review P1-05)")
    manifests = manifests or {t: None for t in sc.TASKS}
    buffers = buffers or {}
    blocks = blocks or {}
    doc = {"schema": "wellsight.cv_splits.v2", "tile": "9t", "k": K, "label": "future",
           "note": "Immutable once committed. A new version gets a new file. Held-out lists equal the "
                   "historical ones. Inner lists are new and were never used by the historical models. "
                   "Role 'buffer' (block mode) holds train blocks within the derived buffer of held-out ground.",
           "tasks": {}}
    for task, mpath in manifests.items():
        p = sc.task_params(task)
        mp = Path(mpath) if mpath else p["manifest"]
        man = sc.load_manifest(task, mp)
        n_nan = int(man.block_id.isna().sum())
        splits = sc.make_splits(man, K, p["seed"], p["inner_val_frac"], p["assign_folds"], "fixed")
        all_blocks = set(int(b) for b in man.block_id.dropna().astype(int).unique())
        removed = sorted(all_blocks & exclude)
        if exclude:
            splits = {f: {r: [b for b in v if b not in exclude] for r, v in roles.items()} for f, roles in splits.items()}
        kept = all_blocks - exclude
        buf = buffers.get(task)
        rec_buf = {"buffer_m": None, "buffer_mode": None, "buffer_source": None, "blocks": None,
                   "blocks_sha256": None, "buffer_removed_by_fold": None, "near_held_out_by_fold": None}
        if buf is not None:
            bp = Path(blocks.get(task) or p["blocks"])
            import geopandas as gpd
            gdf = gpd.read_file(bp, layer="blocks")
            ek.assert_crs(gdf)
            if buffer_mode == "block":
                splits, near = sc.apply_block_buffer(splits, gdf, buf["buffer_m"])
            else:
                near = sc.near_held_out(splits, gdf, buf["buffer_m"])
            rec_buf = {"buffer_m": buf["buffer_m"], "buffer_mode": buffer_mode,
                       "buffer_source": {"path": buf["path"], "sha256": buf["sha256"]},
                       "blocks": str(bp), "blocks_sha256": ek.sha256(bp),
                       "buffer_removed_by_fold": ({str(f): len(v) for f, v in near.items()}
                                                  if buffer_mode == "block" else None),
                       "near_held_out_by_fold": {str(f): len(v) for f, v in near.items()}}
        probs = sc.check_roles(splits, kept)
        if check_exporter:
            ed = exporter_dir or (ek.path_for("results_9t") / "splits")
            exp = ed / f"cv_split_blocks_{task}_9t.csv"
            if not exp.exists():
                probs.append(f"exporter list missing at {exp}")
            else:
                import pandas as pd
                e = pd.read_csv(exp)
                for f in range(K):
                    eh = sorted(e[(e.fold == f) & (e.role == "held_out")].block_id.astype(int))
                    eh = [b for b in eh if b not in exclude]
                    if eh != splits[f]["held_out"]:
                        probs.append(f"{task} fold {f}: held-out differs from exporter")
        if probs:
            raise AssertionError(f"{task} split QC failed: " + "; ".join(probs))
        roles_out = sc.ROLES + ((sc.BUFFER_ROLE,) if sc.BUFFER_ROLE in splits[0] else ())
        doc["tasks"][task] = {
            "manifest": str(mp), "manifest_sha256": ek.sha256(mp), "manifest_rows": int(len(man)),
            "rows_without_block_dropped": n_nan, "n_blocks": len(kept), "seed": p["seed"],
            "excluded_audit_blocks": removed, "exclude_source": exclude_source if exclude else None,
            "inner_val_frac": p["inner_val_frac"], "child_seed_rule": "seed + 1000 * fold",
            **rec_buf,
            "folds": {str(f): {r: splits[f][r] for r in roles_out} for f in range(K)},
            "list_sha256": {str(f): v for f, v in sc.fold_hashes(splits).items()},
        }
    doc["content_sha256"] = sc.lists_hash(doc["tasks"])
    return doc


def write_split(doc: dict, dst: Path) -> Path:
    """Write a split document. Never overwrites (a new split gets a new version)."""
    dst = Path(dst)
    if dst.exists():
        raise FileExistsError(f"{dst} exists and is immutable. Use a new version for a new split.")
    dst.parent.mkdir(parents=True, exist_ok=True)
    doc = {**doc, "written": dt.datetime.now().isoformat(timespec="seconds")}
    dst.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    return dst


def verify(path: Path, manifests=None, exporter_dir=None, check_exporter=True, blocks=None) -> list[str]:
    """Recompute everything and compare. Returns a list of problems (empty means pass).

    Seed, inner fraction, list hashes, block counts and every list are recomputed from the trainers and
    compared with the file. Declared exclusions are re-derived from the audit file they name (its sha256
    must match), and the buffer is re-read from the buffer JSON it names (sha256 must match). A file that
    was edited and then rehashed therefore fails (review P1-05)."""
    saved = json.loads(Path(path).read_text(encoding="utf-8"))
    probs = []
    if sc.lists_hash(saved["tasks"]) != saved.get("content_sha256"):
        probs.append("content_sha256 does not match the file's own lists (file edited by hand?)")
    tasks = saved["tasks"]
    mans = manifests or {t: Path(tasks[t]["manifest"]) for t in tasks}
    excl, src = set(), None
    declared = [t for t, v in tasks.items() if v.get("excluded_audit_blocks") or v.get("exclude_source")]
    if declared:
        srcs = {json.dumps(tasks[t].get("exclude_source"), sort_keys=True) for t in tasks}
        if len(srcs) != 1:
            return probs + ["tasks name different exclusion sources"]
        src = tasks[declared[0]].get("exclude_source")
        if not (isinstance(src, dict) and src.get("path") and src.get("sha256")):
            return probs + [f"declared exclusions cannot be traced to an audit file (exclude_source {src!r})"]
        try:
            excl, src_now = audit_exclusion(Path(src["path"]), allow_unfrozen=True)
        except (FileNotFoundError, AssertionError) as e:
            return probs + [f"exclusion source unreadable: {e}"]
        if src_now["sha256"] != src["sha256"]:
            return probs + [f"audit file {src['path']} changed since the split was written"]
    modes = {v.get("buffer_mode") for v in tasks.values() if v.get("buffer_mode")}
    if len(modes) > 1:
        return probs + [f"tasks use different buffer modes {modes}"]
    bufs, blks = {}, dict(blocks or {})
    for t, v in tasks.items():
        bs = v.get("buffer_source")
        if not bs:
            bufs[t] = None
            continue
        try:
            bufs[t] = buffer_spec(t, Path(bs["path"]))
        except (FileNotFoundError, KeyError, TypeError) as e:
            return probs + [f"{t}: buffer source unreadable: {e}"]
        bufs[t]["path"] = bs["path"]
        if bufs[t]["sha256"] != bs.get("sha256"):
            probs.append(f"{t}: buffer JSON changed since the split was written")
        blks.setdefault(t, Path(v["blocks"]))
    try:
        now = build(mans, exporter_dir, check_exporter, exclude=excl, exclude_source=src, buffers=bufs,
                    blocks=blks, buffer_mode=next(iter(modes)) if modes else DEFAULT_BUFFER_MODE)
    except (AssertionError, ValueError) as e:
        return probs + [str(e)]
    for t in tasks:
        a, b = tasks[t], now["tasks"].get(t)
        if b is None:
            probs.append(f"{t}: missing on recompute")
            continue
        if a.get("manifest_sha256") != b["manifest_sha256"]:
            probs.append(f"{t}: manifest hash changed since the split file was written")
        if a.get("folds") != b["folds"]:
            probs.append(f"{t}: recomputed lists differ")
        for key in sorted(set(a) | set(b)):
            if key in PATH_KEYS or key in ("folds", "manifest_sha256"):
                continue
            if a.get(key) != b.get(key):
                probs.append(f"{t}: field '{key}' differs from the recompute (file {a.get(key)!r}, now {b.get(key)!r})")
    for key in ("schema", "k", "tile"):
        if saved.get(key) != now.get(key):
            probs.append(f"top-level '{key}' differs from the recompute")
    return probs


def split_file_for(task: str, path: Path) -> dict:
    """Reader used by trainers. Returns {fold(int): {role: [ids]}} and checks the file's own hash."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if sc.lists_hash(doc["tasks"]) != doc.get("content_sha256"):
        raise AssertionError(f"{path}: content hash mismatch")
    return {int(f): v for f, v in doc["tasks"][task]["folds"].items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="P1 S2 write or verify the future split file")
    ap.add_argument("--out-dir", type=Path, default=None, help="default data/9t/results/splits/")
    ap.add_argument("--version", type=int, default=1)
    ap.add_argument("--verify", type=Path, default=None)
    ap.add_argument("--no-exporter-check", action="store_true")
    ap.add_argument("--exclude-audit", type=Path, default=None,
                    help="frozen P2 audit file. Its audit and buffer blocks leave every role (write v2 or later)")
    ap.add_argument("--buffer-json", type=Path, default=None,
                    help="P1 S4 buffer_derivation_9t.json. Default ek.default_buffer_path()")
    ap.add_argument("--buffer-mode", choices=BUFFER_MODES, default=DEFAULT_BUFFER_MODE,
                    help="window (default) keeps the lists and the sampler rejects windows within the buffer. "
                         "block moves train blocks within the buffer of held-out ground to role 'buffer'")
    ap.add_argument("--no-buffer", action="store_true",
                    help="exploratory only. Write the split with no buffer (recorded as buffer_m null)")
    a = ap.parse_args(argv)
    if a.verify:
        probs = verify(a.verify, check_exporter=not a.no_exporter_check)
        print("PASS" if not probs else "FAIL\n  " + "\n  ".join(probs))
        return 0 if not probs else 1
    out = a.out_dir or (ek.path_for("results_9t") / "splits")
    dst = out / f"cv_splits_future_9t_v{a.version}.json"
    if dst.exists():
        raise SystemExit(f"{dst} exists and is immutable. Use --version {a.version + 1} for a new split.")
    buffers = {}
    if not a.no_buffer:
        bj = a.buffer_json or ek.default_buffer_path()
        if not Path(bj).exists():
            raise SystemExit(f"buffer JSON missing: {bj}. Run _split_buffer_derive_9t.py (P1 S4), pass "
                             "--buffer-json, or pass --no-buffer for an exploratory split.")
        for t in sc.TASKS:
            try:
                buffers[t] = buffer_spec(t, Path(bj))
            except KeyError as e:
                raise SystemExit(f"{e}. Pass --no-buffer for an exploratory split.")
    excl, src = set(), None
    if a.exclude_audit:
        excl, src = audit_exclusion(a.exclude_audit)
    doc = build(check_exporter=not a.no_exporter_check, exclude=excl, exclude_source=src, buffers=buffers,
                buffer_mode=a.buffer_mode)
    write_split(doc, dst)
    run = ek.new_run("p1", "split_future", {"version": a.version, "out": str(out), "buffer_mode": a.buffer_mode,
                                            "no_buffer": a.no_buffer},
                     why="S2 write the immutable future split file.")
    ek.write_provenance(run, inputs=[Path(v["manifest"]) for v in doc["tasks"].values()], outputs=[dst],
                        params={"content_sha256": doc["content_sha256"]})
    for t, v in doc["tasks"].items():
        sizes = {f: tuple(len(r[x]) for x in sc.ROLES) for f, r in v["folds"].items()}
        print(f"{t}: {v['n_blocks']} blocks, {v['rows_without_block_dropped']} rows without block dropped, "
              f"(held, val, train) per fold {sizes}, buffer {v['buffer_m']} m {v['buffer_mode']}, "
              f"train blocks moved to buffer per fold {v['buffer_removed_by_fold']}")
    print(f"content_sha256 {doc['content_sha256']}\nfile sha256 {ek.sha256(dst)}\nwrote {dst}\nrun record {run}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### C3. Leak-free split: sampler leakage test and isolated-window rules
`expansions/0_prerequisites/p1_splits_manifests/src/_split_sampler_leakage_9t.py` (221 lines, sha1 46a29f3dd3)

```python
"""P1 S5. Window-level leakage test of the training samplers, and a trace check on fitted normalisation.

Purpose
    For every fold, draw N training windows from (a) the historical `CenteredPatchSampler` and (b) the
    isolated sampler (`IsolatedSampler` from `_pad_unet_iso_cv5.py`, the one the isolated pit trainer uses).
    The real `__getitem__` of each sampler runs. Only the raster reads are replaced by a recorder, so the
    test exercises the production window logic without reading pixels. Each window is turned into a world
    rectangle and tested exactly (shapely, positive-area overlap) against the forbidden polygons: the
    held-out and inner-validation blocks of that fold, dilated by the derived buffer of the task.
    The buffer is read from the P1 S4 buffer JSON through `ek.read_buffer(task)` (review P1-02). The script
    stops if it is missing, unless `--buffer-m` is given explicitly.
    Gate. The isolated sampler gives zero leaking windows in every fold. The historical count is reported.
    It measures the original leakage and is expected to be non-zero.
    `--check-norm DIR` also checks every `norm_stats_fold{k}.npz` written by the isolated pit trainer.
    Every window it was fitted on must clear the forbidden set, and the statistics must differ between folds.
    Every fold of the split must have its statistics file. A missing fold fails the trace.

Inputs
    split file from P1 S2 (data/9t/results/splits/cv_splits_future_9t_v1.json), the P1 S4 buffer JSON
    (--buffer-json, default data/9t/results/splits/buffer_derivation_9t.json), the manifests and blocks
    (through the trainers), the 9t feature raster header (data/9t/derived/05/features_pit_9t_05.tif)

Outputs
    <out-dir>/sampler_leakage_test_9t.json  per task and fold: windows drawn, leaking windows for each
                                            sampler, share, and the norm trace result if requested
    Default out-dir C:/Users/colto/Documents/GitHub/lidar_project/data/9t/results/splits/
    Run record under expansions/0_prerequisites/p1_splits_manifests/results/<run_id>/

Run
    python expansions/0_prerequisites/p1_splits_manifests/src/_split_sampler_leakage_9t.py --splits data/9t/results/splits/cv_splits_future_9t_v1.json [--n 100000] [--tasks pit,pad] [--check-norm data/9t/models/pit/unet_iso_cv5]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _split_core_lib_9t as sc  # noqa: E402
from _split_future_write_9t import split_file_for  # noqa: E402
ek = sc.ek


class _Recorder:
    """Stands in for an open rasterio dataset. Records every window and returns 1x1 arrays."""

    def __init__(self, height: int, width: int, count: int):
        self.height, self.width, self.count = height, width, count
        self.windows: list[tuple[int, int, int, int]] = []

    def read(self, *args, window=None, **kw):
        self.windows.append((int(window.row_off), int(window.col_off), int(window.height), int(window.width)))
        if args:                                   # label read, band 1
            return np.zeros((1, 1), np.uint8)
        return np.zeros((self.count, 1, 1), np.float32)


def draw_windows(sampler, n: int, height: int, width: int, n_ch: int, seed: int | None = None) -> np.ndarray:
    """Run the sampler's own __getitem__ n times. Returns an (n, 2) array of (row_off, col_off)."""
    feat, lbl = _Recorder(height, width, n_ch), _Recorder(height, width, 1)
    sampler._feat, sampler._lbl = feat, lbl
    if seed is not None:
        sampler._rng = np.random.default_rng(seed)
    sampler.augment = False
    fails = 0
    for i in range(n):
        try:
            sampler[i]
        except RuntimeError:                      # isolated sampler found no clear window in 300 draws
            fails += 1
    rc = np.array([(w[0], w[1]) for w in feat.windows], int).reshape(-1, 2)
    draw_windows.last_failures = fails
    return rc


def forbidden_polys(blocks_gdf, ids, buffer_m: float = 0.0):
    g = blocks_gdf[blocks_gdf.block_id.astype(int).isin([int(b) for b in ids])].geometry
    return list(g.buffer(buffer_m, join_style="mitre") if buffer_m > 0 else g)


def build_samplers(task: str, roles: dict, man, blocks_gdf, feat_path: Path, transform, patch: int,
                   jitter: float, n_ch: int, buffer_m: float, seed: int):
    """Historical and isolated training samplers for one fold, built the way the trainers build them."""
    from _dl import CenteredPatchSampler
    iso_mod = isolated_module()
    tr, forbid_ids = roles["train"], roles["held_out"] + roles["inner_val"]
    pts = man.loc[man.block_id.isin(tr), ["centroid_x", "centroid_y"]].to_numpy()
    bb = np.array([g.bounds for g in blocks_gdf[blocks_gdf.block_id.astype(int).isin(tr)].geometry])
    mu, sd = np.zeros(n_ch, np.float32), np.ones(n_ch, np.float32)
    kw = dict(feat_path=feat_path, lbl_path=feat_path, policies=[(task, pts, jitter)], block_bounds=bb,
              transform=transform, mu=mu, sd=sd, patch=patch, augment=False, seed=seed)
    forbid = forbidden_polys(blocks_gdf, forbid_ids, buffer_m)
    return CenteredPatchSampler(**kw), iso_mod.IsolatedSampler(**kw, forbid=forbid), forbid


def isolated_module():
    """The isolated pad trainer module, imported read-only for its IsolatedSampler."""
    import importlib
    if str(sc.S3_TRAIN) not in sys.path:
        sys.path.insert(0, str(sc.S3_TRAIN))
    return importlib.import_module("_pad_unet_iso_cv5")


def leakage_for_task(task: str, splits: dict, man, blocks_gdf, feat_path: Path, n: int, buffer_m: float,
                     patch: int, jitter: float) -> dict:
    import rasterio
    with rasterio.open(feat_path) as r:
        H, W, C, tf = r.height, r.width, r.count, r.transform
    out = {}
    for f, roles in splits.items():
        hist, iso, forbid = build_samplers(task, roles, man, blocks_gdf, feat_path, tf, patch, jitter, C,
                                           buffer_m, seed=ek.child_seed(1, f))
        res = {"n_windows": n, "patch_px": patch, "buffer_m": buffer_m, "n_forbidden_blocks": len(forbid)}
        for name, s in (("historical", hist), ("isolated", iso)):
            rc = draw_windows(s, n, H, W, C, seed=ek.child_seed(7, f))
            boxes = sc.window_boxes(rc[:, 0], rc[:, 1], patch, tf)
            k, _ = sc.count_window_leaks(boxes, forbid)
            res[f"{name}_no_window"] = draw_windows.last_failures
            res[f"{name}_leaking"] = k
            res[f"{name}_share"] = round(k / max(len(rc), 1), 6)
        out[str(f)] = res
    return out


def check_norm(model_dir: Path, splits: dict, blocks_gdf, transform, buffer_m: float) -> dict:
    """Every fitted normalisation object traced to training windows only, and fold-local."""
    res, mus = {}, []
    for f, roles in splits.items():
        p = Path(model_dir) / f"fold{f}" / f"norm_stats_fold{f}.npz"
        if not p.exists():
            res[str(f)] = {"present": False}
            continue
        z = np.load(p)
        forbid = forbidden_polys(blocks_gdf, roles["held_out"] + roles["inner_val"], buffer_m)
        boxes = sc.window_boxes(z["r0"], z["c0"], int(z["patch"]), transform)
        k, _ = sc.count_window_leaks(boxes, forbid)
        mus.append(z["mu"])
        res[str(f)] = {"present": True, "n_windows": int(len(z["r0"])), "leaking_windows": k,
                       "split_sha256": str(z["split_sha256"]) if "split_sha256" in z else None}
    distinct = len({m.tobytes() for m in mus}) == len(mus) if len(mus) > 1 else None
    res["stats_differ_between_folds"] = distinct
    missing = [str(f) for f in splits if not res[str(f)]["present"]]
    res["missing_folds"] = missing
    res["pass"] = (not missing and bool(mus) and distinct is not False
                   and all(v.get("leaking_windows", 0) == 0 for v in res.values() if isinstance(v, dict) and v.get("present")))
    return res


def resolve_buffers(tasks, buffer_m: float | None, buffer_json: Path | None) -> dict[str, float]:
    """Per-task buffer. An explicit --buffer-m wins. Otherwise ek.read_buffer, and a missing value stops."""
    if buffer_m is not None:
        return {t: float(buffer_m) for t in tasks}
    p = Path(buffer_json) if buffer_json else ek.default_buffer_path()
    if not p.exists():
        raise SystemExit(f"derived buffer missing: {p}. Run _split_buffer_derive_9t.py (P1 S4), pass "
                         "--buffer-json, or pass --buffer-m explicitly.")
    out = {}
    for t in tasks:
        try:
            out[t] = ek.read_buffer(t, p)
        except KeyError as e:
            raise SystemExit(f"{e}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="P1 S5 sampler leakage test")
    ap.add_argument("--splits", type=Path, required=True, help="split file from P1 S2")
    ap.add_argument("--tasks", default="pit,pad")
    ap.add_argument("--n", type=int, default=100_000, help="windows per fold per sampler")
    ap.add_argument("--buffer-m", type=float, default=None,
                    help="explicit buffer for every task. Default the derived buffer per task (ek.read_buffer)")
    ap.add_argument("--buffer-json", type=Path, default=None, help="P1 S4 buffer JSON. Default ek.default_buffer_path()")
    ap.add_argument("--check-norm", type=Path, default=None, help="isolated pit model dir with norm_stats_fold*.npz")
    ap.add_argument("--out-dir", type=Path, default=None, help="default data/9t/results/splits/")
    a = ap.parse_args(argv)
    if not a.splits.exists():
        raise SystemExit(f"split file not found: {a.splits}. Run _split_future_write_9t.py first (P1 S2).")
    import geopandas as gpd
    import rasterio
    tasks = a.tasks.split(",")
    bufs = resolve_buffers(tasks + (["pit"] if a.check_norm else []), a.buffer_m, a.buffer_json)
    res = {"splits": str(a.splits), "splits_sha256": ek.sha256(a.splits), "buffer_m_by_task": bufs,
           "buffer_source": "explicit --buffer-m" if a.buffer_m is not None else str(a.buffer_json or ek.default_buffer_path()),
           "tasks": {}}
    for task in tasks:
        p = sc.task_params(task)
        man = sc.load_manifest(task)
        blocks = gpd.read_file(p["blocks"], layer="blocks")
        ek.assert_crs(blocks)
        feat = sc.trainer(task).FEATURES
        res["tasks"][task] = leakage_for_task(task, split_file_for(task, a.splits), man, blocks, Path(feat),
                                              a.n, bufs[task], p["patch"], p["jitter_m"])
    if a.check_norm:
        p = sc.task_params("pit")
        blocks = gpd.read_file(p["blocks"], layer="blocks")
        with rasterio.open(sc.trainer("pit").FEATURES) as r:
            tf = r.transform
        res["norm_trace"] = check_norm(a.check_norm, split_file_for("pit", a.splits), blocks, tf, bufs["pit"])
    iso_ok = all(v["isolated_leaking"] == 0 for t in res["tasks"].values() for v in t.values())
    res["gate"] = "pass" if iso_ok and res.get("norm_trace", {}).get("pass", True) else "fail"
    out = a.out_dir or (ek.path_for("results_9t") / "splits")
    out.mkdir(parents=True, exist_ok=True)
    js = out / "sampler_leakage_test_9t.json"
    js.write_text(json.dumps(res, indent=2), encoding="utf-8")
    run = ek.new_run("p1", "sampler_leakage", {"n": a.n, "tasks": a.tasks, "buffer_m_by_task": bufs},
                     why="S5 window-level leakage test.")
    ek.write_provenance(run, inputs=[a.splits], outputs=[js])
    for t, v in res["tasks"].items():
        print(t, f"buffer {bufs[t]} m", {f: (x["historical_leaking"], x["isolated_leaking"], x["isolated_no_window"])
                                         for f, x in v.items()},
              "(historical, isolated leaking windows, isolated draws with no clear window) per fold")
    print(f"gate {res['gate']}\nwrote {js}\nrun record {run}")
    return 0 if res["gate"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
```

### D1. Deep-learning core: U-Net, focal loss, samplers, training loop, sliding-window inference
`notebooks/wellsight_v2/_dl.py` (527 lines, sha1 e7afb582d6)

```python
"""Shared deep-learning building blocks for pit / road / pad U-Net trainers.

What's here vs. what stays in the per-task scripts:

  * ``UNet``, ``FocalCE``                — model + loss (single definition)
  * ``DEFAULT_CHANNELS``, ``load_stats`` — channel order + normalisation stats
  * ``CenteredPatchSampler``             — common patch-sampling base class
  * ``random_d4``                        — D4 augmentation (rot90 × flip)
  * ``run_epoch``                        — one pass with optional grad / AMP
  * ``train_loop``                       — full per-epoch driver, writes log CSV + best ckpt
  * ``predict_full_tile``                — sliding-window full-tile inference

Per-task scripts (``pits/_pit_unet_v2.py``, ``roads/_road_unet.py``,
``s3_train/_pad_unet.py``) supply: task-specific sample policy, ``n_classes``,
focal-loss class weights, patch size, label raster path, and the test-eval
function — the rest is reused verbatim.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Callable, Iterable, Optional, Sequence

import numpy as np
import pandas as pd
import rasterio
import torch
import torch.nn as nn
import torch.nn.functional as F
from rasterio.windows import Window
from torch.utils.data import DataLoader, Dataset

__all__ = [
    "DEVICE", "DEFAULT_CHANNELS",
    "UNet", "FocalCE",
    "load_stats", "normalize",
    "CenteredPatchSampler", "random_d4",
    "run_epoch", "train_loop", "predict_full_tile", "predict_array",
]

DEVICE: torch.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Channel order frozen across pit / road / pad tasks. Must match the band
# order produced by ``pits/_stack_features.py``.
DEFAULT_CHANNELS: tuple[str, ...] = (
    "lrm_25", "lrm_5", "slope", "tpi_05",
    "openness_pos", "openness_neg", "roughness_11",
)


# ---------------------------------------------------------------------------
# Model + loss
# ---------------------------------------------------------------------------

def _cbr(in_ch: int, out_ch: int) -> nn.Sequential:
    """Conv-BN-ReLU twice — the standard U-Net block."""
    return nn.Sequential(
        nn.Conv2d(in_ch, out_ch, 3, padding=1, bias=False),
        nn.BatchNorm2d(out_ch), nn.ReLU(inplace=True),
        nn.Conv2d(out_ch, out_ch, 3, padding=1, bias=False),
        nn.BatchNorm2d(out_ch), nn.ReLU(inplace=True),
    )


class UNet(nn.Module):
    """Custom 4-level U-Net, base=32 by default (~8 M params at in_ch=7)."""

    def __init__(self, in_ch: int = 7, n_classes: int = 3, base: int = 32):
        super().__init__()
        self.d1 = _cbr(in_ch,    base)
        self.d2 = _cbr(base,     base * 2)
        self.d3 = _cbr(base * 2, base * 4)
        self.d4 = _cbr(base * 4, base * 8)
        self.bot = _cbr(base * 8, base * 16)
        self.up4 = nn.ConvTranspose2d(base * 16, base * 8, 2, 2); self.u4 = _cbr(base * 16, base * 8)
        self.up3 = nn.ConvTranspose2d(base * 8,  base * 4, 2, 2); self.u3 = _cbr(base * 8,  base * 4)
        self.up2 = nn.ConvTranspose2d(base * 4,  base * 2, 2, 2); self.u2 = _cbr(base * 4,  base * 2)
        self.up1 = nn.ConvTranspose2d(base * 2,  base,     2, 2); self.u1 = _cbr(base * 2,  base)
        self.out = nn.Conv2d(base, n_classes, 1)
        self.pool = nn.MaxPool2d(2)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        d1 = self.d1(x)
        d2 = self.d2(self.pool(d1))
        d3 = self.d3(self.pool(d2))
        d4 = self.d4(self.pool(d3))
        b = self.bot(self.pool(d4))
        u4 = self.u4(torch.cat([self.up4(b),  d4], 1))
        u3 = self.u3(torch.cat([self.up3(u4), d3], 1))
        u2 = self.u2(torch.cat([self.up2(u3), d2], 1))
        u1 = self.u1(torch.cat([self.up1(u2), d1], 1))
        return self.out(u1)


class FocalCE(nn.Module):
    """Focal cross-entropy with per-class alpha weights (Lin et al. 2017)."""

    def __init__(self, alpha: Sequence[float], gamma: float = 2.0, ignore: int = 255):
        super().__init__()
        self.gamma = gamma
        self.ignore = ignore
        self.register_buffer("alpha", torch.tensor(alpha, dtype=torch.float32))

    def forward(self, logits: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        log_p = F.log_softmax(logits, 1)
        p = log_p.exp()
        valid = target != self.ignore
        t = target.clone(); t[~valid] = 0
        oh = F.one_hot(t, logits.shape[1]).permute(0, 3, 1, 2).float()
        focal = (1 - p) ** self.gamma
        a = self.alpha.view(1, -1, 1, 1)
        loss = -(oh * a * focal * log_p).sum(1)
        if not bool(valid.any()):
            # All-ignore patch (possible with corridor-supervised blocks):
            # return a graph-connected zero instead of NaN from empty mean().
            return (logits * 0.0).sum()
        return loss[valid].mean()


# ---------------------------------------------------------------------------
# Stats + normalisation
# ---------------------------------------------------------------------------

def load_stats(
    stats_path: Path,
    channels: Sequence[str] = DEFAULT_CHANNELS,
    *,
    sd_floor: float = 1e-6,
) -> tuple[np.ndarray, np.ndarray]:
    """Read per-channel ``mean`` / ``std`` from a feature_stats.json."""
    stats = json.loads(stats_path.read_text())
    mu = np.array([stats[c]["mean"] for c in channels], dtype=np.float32)
    sd = np.array([max(stats[c]["std"], sd_floor) for c in channels], dtype=np.float32)
    return mu, sd


def normalize(feat: np.ndarray, mu: np.ndarray, sd: np.ndarray) -> np.ndarray:
    """Replace NaNs with 0, then z-score per channel.

    Expects ``feat`` of shape (C, H, W) and 1-D mu/sd of length C.
    """
    feat = np.where(np.isfinite(feat), feat, 0.0)
    return (feat - mu[:, None, None]) / sd[:, None, None]


# ---------------------------------------------------------------------------
# Dataset base + augmentation
# ---------------------------------------------------------------------------

def random_d4(feat: np.ndarray, lbl: np.ndarray, rng: np.random.Generator):
    """Random D4 (rot90 x flip) augmentation, in-place safe.

    ``feat`` is (C, H, W), ``lbl`` is (H, W). Returns possibly-rotated/flipped
    copies (always copies because numpy rotations return views).
    """
    k = int(rng.integers(0, 4))
    if k:
        feat = np.rot90(feat, k, axes=(1, 2)).copy()
        lbl = np.rot90(lbl, k).copy()
    if rng.random() < 0.5:
        feat = feat[:, :, ::-1].copy()
        lbl = lbl[:, ::-1].copy()
    return feat, lbl


class CenteredPatchSampler(Dataset):
    """Samples PATCH x PATCH windows centered on points + random backgrounds.

    Subclass usage: the per-task script builds a sampler with a list of
    centroid policies — each policy is a ``(name, points_xy_array)`` pair
    — plus a list of "background block" bounds (a (B, 4) array of
    ``(minx, miny, maxx, maxy)``). On each ``__getitem__`` call we pick which
    policy generates the centroid for that index by cycling through them, and
    if a policy has zero points we fall back to a random block-interior point.

    Args:
        feat_path: Path to the stacked-features GeoTIFF.
        lbl_path: Path to the label GeoTIFF.
        policies: Ordered list of ``(name, xy_array, jitter_m)`` tuples
            describing centered-sampling sources. The dataset cycles through
            them per index modulo ``len(policies) + 1`` (the +1 slot is the
            random-background draw).
        block_bounds: ``(B, 4)`` array of ``(minx, miny, maxx, maxy)`` for
            random background sampling within the split's spatial blocks.
        transform: Rasterio affine of the feature raster (used to map
            world XY -> pixel row/col).
        mu, sd: Per-channel normalisation stats.
        patch: Window side length in pixels (must be even).
        augment: Apply random D4 augmentation.
        seed: Base RNG seed (forked per-worker via ``worker_init_fn``).
    """

    def __init__(
        self,
        feat_path: Path,
        lbl_path: Path,
        policies: list[tuple[str, np.ndarray, float]],
        block_bounds: np.ndarray,
        transform,
        mu: np.ndarray,
        sd: np.ndarray,
        *,
        patch: int = 256,
        augment: bool = True,
        seed: int = 0,
    ):
        self.feat_path = feat_path
        self.lbl_path = lbl_path
        self.policies = policies
        self.block_bounds = block_bounds
        self.transform = transform
        self.mu = mu.astype(np.float32)
        self.sd = sd.astype(np.float32)
        self.patch = patch
        self.augment = augment
        self.seed = seed

        # Stride pattern is (#centered policies + 1 background draw).
        self.stride = len(policies) + 1
        # Length grows with the largest policy, so each pit/road/etc. is
        # seen at least once per epoch.
        max_pts = max((len(arr) for _, arr, _ in policies), default=0)
        self._epoch_len = max(max_pts, 1) * self.stride

        # Lazily-opened rasterio handles (per-worker).
        self._feat: Optional[rasterio.io.DatasetReader] = None
        self._lbl: Optional[rasterio.io.DatasetReader] = None
        self._rng: Optional[np.random.Generator] = None

    def __len__(self) -> int:
        return self._epoch_len

    def _open(self) -> None:
        if self._feat is None:
            self._feat = rasterio.open(self.feat_path)
            self._lbl = rasterio.open(self.lbl_path)
        if self._rng is None:
            wi = torch.utils.data.get_worker_info()
            worker_id = wi.id if wi is not None else 0
            self._rng = np.random.default_rng(self.seed + worker_id)

    def _world_to_rowcol(self, x: float, y: float) -> tuple[int, int]:
        tf = self.transform
        col = (x - tf.c) / tf.a
        row = (y - tf.f) / tf.e
        return int(round(row)), int(round(col))

    def _pick_center(self, idx: int) -> tuple[float, float]:
        slot = idx % self.stride
        rng = self._rng
        if slot < len(self.policies):
            _, pts, jitter = self.policies[slot]
            if len(pts):
                cx, cy = pts[rng.integers(0, len(pts))]
                cx += rng.uniform(-jitter, jitter)
                cy += rng.uniform(-jitter, jitter)
                return float(cx), float(cy)
        # Fallback / background draw: uniform inside a random block.
        bb = self.block_bounds[rng.integers(0, len(self.block_bounds))]
        return rng.uniform(bb[0], bb[2]), rng.uniform(bb[1], bb[3])

    def __getitem__(self, idx: int):
        self._open()
        cx, cy = self._pick_center(idx)
        row, col = self._world_to_rowcol(cx, cy)
        H, W = self._feat.height, self._feat.width
        r0 = int(np.clip(row - self.patch // 2, 0, H - self.patch))
        c0 = int(np.clip(col - self.patch // 2, 0, W - self.patch))
        win = Window(c0, r0, self.patch, self.patch)
        feat = self._feat.read(window=win).astype(np.float32)
        lbl = self._lbl.read(1, window=win).astype(np.int64)
        feat = normalize(feat, self.mu, self.sd)
        if self.augment:
            feat, lbl = random_d4(feat, lbl, self._rng)
        return torch.from_numpy(feat), torch.from_numpy(lbl)


# ---------------------------------------------------------------------------
# Epoch / training driver
# ---------------------------------------------------------------------------

def _amp_ctx(enabled: bool):
    return torch.amp.autocast(device_type="cuda", enabled=enabled)


def run_epoch(
    model: nn.Module,
    loader: DataLoader,
    opt: Optional[torch.optim.Optimizer],
    loss_fn: nn.Module,
    scaler: Optional[torch.amp.GradScaler],
    n_classes: int,
    *,
    train: bool,
) -> tuple[float, list[float]]:
    """Run one epoch. Returns ``(mean_loss, per_class_iou)``."""
    model.train(mode=train)
    use_amp = DEVICE.type == "cuda"
    total = 0.0
    n_batches = 0
    inter = np.zeros(n_classes)
    union = np.zeros(n_classes)
    ctx_grad = torch.enable_grad() if train else torch.no_grad()
    with ctx_grad:
        for x, y in loader:
            x = x.to(DEVICE, non_blocking=True)
            y = y.to(DEVICE, non_blocking=True)
            if train and opt is not None:
                opt.zero_grad(set_to_none=True)
            with _amp_ctx(use_amp):
                logits = model(x)
                loss = loss_fn(logits, y)
            if train and opt is not None and scaler is not None:
                scaler.scale(loss).backward()
                scaler.step(opt)
                scaler.update()
            total += float(loss)
            n_batches += 1
            pred = logits.argmax(1)
            for c in range(n_classes):
                pm = pred == c
                tm = y == c
                inter[c] += int((pm & tm).sum())
                union[c] += int((pm | tm).sum())
    iou = [(inter[c] / union[c]) if union[c] else float("nan") for c in range(n_classes)]
    return total / max(n_batches, 1), iou


def train_loop(
    *,
    model: nn.Module,
    train_loader: DataLoader,
    val_loader: DataLoader,
    loss_fn: nn.Module,
    epochs: int,
    lr: float,
    n_classes: int,
    out_dir: Path,
    checkpoint_extra: dict,
    score: Callable[[list[float]], float],
    weight_decay: float = 1e-4,
    log_name: str = "train_log.csv",
    ckpt_name: str = "best.pt",
    extra_iou_names: Iterable[str] = (),
) -> dict:
    """Full training loop. Writes ``train_log.csv`` and saves best ckpt.

    Args:
        score: Function (val_iou) -> scalar; higher is better, used to pick
            the best epoch.
        checkpoint_extra: Extra fields merged into the saved checkpoint dict.
        extra_iou_names: Column suffixes for per-class IoUs in the log CSV
            (e.g. ``("bg", "floor", "wall")``). Length must equal ``n_classes``.
    """
    extra_iou_names = tuple(extra_iou_names) or tuple(f"c{c}" for c in range(n_classes))
    if len(extra_iou_names) != n_classes:
        raise ValueError(f"extra_iou_names must have len {n_classes}")

    model.to(DEVICE)
    loss_fn.to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=DEVICE.type == "cuda")

    out_dir.mkdir(parents=True, exist_ok=True)
    log_rows: list[dict] = []
    best_score = -float("inf")
    for ep in range(1, epochs + 1):
        t0 = time.time()
        tr_loss, _ = run_epoch(model, train_loader, opt, loss_fn, scaler, n_classes, train=True)
        va_loss, va_iou = run_epoch(model, val_loader, None, loss_fn, None, n_classes, train=False)
        sched.step()
        dt = time.time() - t0
        s = float(score(va_iou))
        iou_str = "  ".join(f"{name}={va_iou[i]:.3f}" for i, name in enumerate(extra_iou_names))
        print(f"ep {ep:3d}/{epochs}  tr_loss={tr_loss:.4f} va_loss={va_loss:.4f}  "
              f"va_iou {iou_str}  score={s:.3f}  {dt:.1f}s")
        row = {"epoch": ep, "tr_loss": tr_loss, "va_loss": va_loss,
               "score": s, "sec": dt}
        for i, name in enumerate(extra_iou_names):
            row[f"iou_{name}"] = va_iou[i]
        log_rows.append(row)
        if s > best_score:
            best_score = s
            ckpt = {"state_dict": model.state_dict(), "epoch": ep,
                    "score": s, **checkpoint_extra}
            torch.save(ckpt, out_dir / ckpt_name)
            print(f"    -> new best (score={s:.3f}), saved")
    pd.DataFrame(log_rows).to_csv(out_dir / log_name, index=False)
    print(f"\nBest score: {best_score:.3f}. Outputs in {out_dir}")
    return {"best_score": best_score, "log": log_rows}


# ---------------------------------------------------------------------------
# Sliding-window inference
# ---------------------------------------------------------------------------

def predict_full_tile(
    model: nn.Module,
    features_path: Path,
    mu: np.ndarray,
    sd: np.ndarray,
    *,
    patch: int,
    overlap: int,
    n_classes: int,
    batch: int = 16,
) -> tuple[np.ndarray, np.ndarray, dict]:
    """Sliding-window full-tile inference with overlap averaging.

    Returns ``(prob, argmax, src_profile)``.
    """
    if overlap >= patch:
        raise ValueError(f"overlap ({overlap}) must be < patch ({patch})")
    step = patch - overlap
    with rasterio.open(features_path) as r:
        H, W = r.height, r.width
        profile = r.profile.copy()

    def _row_cols(extent: int) -> list[int]:
        # Tile + ensure right/bottom edge always covered exactly once.
        xs = list(range(0, max(extent - patch + 1, 1), step))
        if not xs or xs[-1] != extent - patch:
            xs.append(extent - patch)
        return sorted(set(max(x, 0) for x in xs))

    rs, cs = _row_cols(H), _row_cols(W)
    print(f"Inference grid: {len(rs)} x {len(cs)} = {len(rs)*len(cs)} patches")

    prob = np.zeros((n_classes, H, W), dtype=np.float32)
    count = np.zeros((H, W), dtype=np.float32)
    use_amp = DEVICE.type == "cuda"

    # Patches are moved to DEVICE below, so the model must be there too. Callers
    # that train first get this from train_loop; a caller that loads a
    # checkpoint and predicts straight away does not, and used to die with
    # "Input type (torch.cuda.HalfTensor) and weight type (torch.FloatTensor)".
    model.to(DEVICE)
    model.eval()
    buf_x: list[np.ndarray] = []
    buf_pos: list[tuple[int, int]] = []

    def flush() -> None:
        if not buf_x:
            return
        x = torch.from_numpy(np.stack(buf_x)).to(DEVICE)
        with torch.no_grad(), _amp_ctx(use_amp):
            p = torch.softmax(model(x), 1).cpu().numpy()
        for arr, (r0, c0) in zip(p, buf_pos):
            prob[:, r0:r0+patch, c0:c0+patch] += arr
            count[r0:r0+patch, c0:c0+patch] += 1
        buf_x.clear(); buf_pos.clear()

    t0 = time.time()
    with rasterio.open(features_path) as src:
        for r0 in rs:
            for c0 in cs:
                f = src.read(window=Window(c0, r0, patch, patch)).astype(np.float32)
                f = normalize(f, mu, sd)
                buf_x.append(f); buf_pos.append((r0, c0))
                if len(buf_x) >= batch:
                    flush()
        flush()
    print(f"  inference done in {time.time()-t0:.1f}s")

    np.maximum(count, 1, out=count)
    prob /= count
    argmax = prob.argmax(0).astype(np.uint8)
    return prob, argmax, profile


def predict_array(
    model: nn.Module,
    feat: np.ndarray,
    mu: np.ndarray,
    sd: np.ndarray,
    *,
    patch: int,
    overlap: int,
    n_classes: int,
    batch: int = 16,
    hann: bool = True,
) -> np.ndarray:
    """Sliding-window inference on an in-memory (C, H, W) array. Returns softmax (n_classes, H, W).

    ``hann=True`` weights each patch by a 2-D Hann window so patch edges, where the network has least context,
    contribute almost nothing. This removes the square seams that plain averaging (``predict_full_tile``) leaves
    where patches meet. Added 2026-11-27 for poster figures. ``predict_full_tile`` is unchanged, so every existing
    probability raster and score is unaffected.
    """
    C, H, W = feat.shape
    if overlap >= patch:
        raise ValueError(f"overlap ({overlap}) must be < patch ({patch})")
    if H < patch or W < patch:
        feat = np.pad(feat, ((0, 0), (0, max(0, patch - H)), (0, max(0, patch - W))), mode="constant", constant_values=np.nan)
        Hp, Wp = feat.shape[1:]
    else:
        Hp, Wp = H, W
    step = patch - overlap

    def _starts(extent: int) -> list[int]:
        xs = list(range(0, max(extent - patch + 1, 1), step))
        if xs[-1] != extent - patch:
            xs.append(extent - patch)
        return sorted(set(xs))

    one = np.hanning(patch + 2)[1:-1].astype(np.float32)
    wgt = np.outer(one, one) if hann else np.ones((patch, patch), np.float32)
    wgt = np.maximum(wgt, 1e-3)
    prob = np.zeros((n_classes, Hp, Wp), np.float32)
    den = np.zeros((Hp, Wp), np.float32)
    x_all = normalize(feat.astype(np.float32), mu, sd)
    model.to(DEVICE)
    model.eval()
    pos = [(r, c) for r in _starts(Hp) for c in _starts(Wp)]
    use_amp = DEVICE.type == "cuda"
    for i in range(0, len(pos), batch):
        chunk = pos[i:i + batch]
        x = torch.from_numpy(np.stack([x_all[:, r:r + patch, c:c + patch] for r, c in chunk])).to(DEVICE)
        with torch.no_grad(), _amp_ctx(use_amp):
            p = torch.softmax(model(x), 1).float().cpu().numpy()
        for arr, (r, c) in zip(p, chunk):
            prob[:, r:r + patch, c:c + patch] += arr * wgt
            den[r:r + patch, c:c + patch] += wgt
    prob /= np.maximum(den, 1e-6)
    return prob[:, :H, :W]
```

### D2. Shared helpers (v2): paths, layers, I/O
`notebooks/wellsight_v2/_common.py` (450 lines, sha1 b14c1258ac)

```python
"""Shared utilities for active WellSight scripts.

This is the small, focused replacement for the previously-archived ``wsight``
package. Everything in here is actually imported by sibling scripts; nothing
here is speculative scaffolding.

Provides:
  * Project paths and CRS constants (``ROOT``, ``DERIV``, ``DERIV_9T``, ``DST_CRS``)
  * PDAL CLI helper (``run_pdal``) — single source of truth for the
    write-JSON-then-subprocess pattern documented in ``CLAUDE.md``.
  * Raster I/O helpers (``read_tif``, ``write_tif``, ``make_profile``).
    ``write_tif(..., rgb_bool=True)`` writes a 3-band uint8 RGB GeoTIFF.
  * Annotation vocabulary shims (``normalize_ids``, ``read_layer``) so a
    legacy GeoPackage still loads after the 2026-08-18 rename.

Other internal modules: ``_dl.py`` (deep-learning building blocks).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

import numpy as np
import rasterio
from rasterio.transform import Affine

__all__ = [
    "ROOT", "DERIV", "DERIV_9T", "DST_CRS", "PDAL_EXE",
    "PATHS", "CONFIG", "path_for",
    "run_pdal",
    "read_tif", "write_tif", "make_profile",
    "LEGACY_ID_ALIASES", "LEGACY_LAYER_ALIASES", "normalize_ids", "read_layer",
]

# ---------------------------------------------------------------------------
# Paths and constants
# ---------------------------------------------------------------------------
# Read from config/paths.toml so a directory move is one edit in one file
# instead of a hunt through 92 scripts. ROOT was hardcoded to one username's
# home directory until 2026-08-12.
#
# EVERY LEGACY NAME IS PRESERVED. ROOT, DERIV, DERIV_9T, DST_CRS and PDAL_EXE
# mean exactly what they meant before, so all 67 importing scripts keep working
# with no change. If the config is missing or unreadable, the old values are
# reconstructed from __file__ -- a broken config must never take the pipeline
# down.

#
# GENERATED FROM config/paths.toml -- do not hand-edit, and do not let it drift.
# The config wins at runtime; this is the fallback for a missing or unparseable
# file. It went stale across the 2026-08-13 move and would have silently sent a
# broken-config run at data/derivatives, a directory that no longer exists.
# tests/test_paths_config.py asserts the two stay identical.
_DEFAULTS: dict[str, str] = {
    'data': 'data',
    'source': 'data/_source/lidar',
    'source_laz': 'data/_source/lidar',
    'reference': 'data/_source/reference',
    'external': 'data/_source/reference',
    'landcover': 'data/_source/reference/landcover',
    'dep_wells': 'data/_source/reference/dep_wells',
    'pretrained': 'data/_pretrained',
    'experiments': 'data/_experiments',
    'shared_results': 'data/_results',
    'candidates': 'data/_results/candidates',
    'validation': 'data/_results/validation',
    'archive': 'data/_archive',
    'truth': 'qgis/annotations',
    'annotations': 'qgis/annotations',
    'truth_grids': 'qgis/annotations/grids',
    'truth_history': 'qgis/annotations/_history',
    'nine_t': 'data/9t/derived/05',
    'nine_t_1m': 'data/9t/derived/1m',
    'models': 'data/9t/models',
    'models_retired': 'data/9t/models/_retired',
    'results_9t': 'data/9t/results',
    'results_613590': 'data/613590/results',
    'derived': 'data',
    'tiles': 'data',
    'data_3x3': 'data',
    'label_grids': 'data/grids',
    'results': 'data/_results',
    'literature': 'literature',
    'docs': 'docs',
    'ledgers': 'docs/_ledgers',
    'figures': 'docs/figures',
    'qgis': 'qgis',
    'tools': 'tools',
}



def _load_config() -> tuple[Path, dict]:
    """Resolve ROOT and read config/paths.toml. Never raises."""
    import os

    # 1. auto-detect: notebooks/wellsight_v2/_common.py -> repo root
    root = Path(__file__).resolve().parents[2]
    cfg: dict = {}
    try:
        import tomllib
        cfg_path = root / "config" / "paths.toml"
        if cfg_path.is_file():
            cfg = tomllib.loads(cfg_path.read_text(encoding="utf8"))
    except Exception:                      # noqa: BLE001 - config is optional
        cfg = {}

    # 2. root_override in the config file beats auto-detection
    override = cfg.get("root_override")
    if override:
        root = Path(override)
    # 3. the environment beats everything, for CI and second machines
    env = os.environ.get("WELLSIGHT_ROOT")
    if env:
        root = Path(env)
    return root, cfg


ROOT, CONFIG = _load_config()

#: Named project directories, resolved to absolute paths.
PATHS: dict[str, Path] = {
    k: ROOT / v for k, v in {**_DEFAULTS, **CONFIG.get("paths", {})}.items()
}


def path_for(name: str) -> Path:
    """Look up a configured directory by name, e.g. ``path_for("annotations")``.

    Prefer this over hand-assembling ``ROOT / "data" / "derivatives" / ...`` in
    new code. Raises KeyError with the valid names rather than silently
    returning a path that does not exist.
    """
    try:
        return PATHS[name]
    except KeyError:
        raise KeyError(
            f"unknown path {name!r}; configured names: {sorted(PATHS)}") from None


# --- Legacy names, unchanged in meaning ------------------------------------
#: LEGACY. Before the 2026-08-13 area-major move this was data/derivatives, the
#: catch-all that held rasters, models, results and ground truth at one depth.
#: That directory no longer exists. DERIV now means the DATA ROOT, and it is
#: kept only so the ~20 scripts with `from _common import DERIV` still import.
#: There are zero remaining `DERIV / ...` uses -- new code must not add one.
#: Use path_for("derived") / <area> / "derived", or the specific key.
DERIV: Path = PATHS["data"]
DERIV_9T: Path = PATHS["nine_t"]
DST_CRS: str = CONFIG.get("crs", {}).get("project", "EPSG:6346")
PDAL_EXE: str = (shutil.which("pdal")
                 or CONFIG.get("tools", {}).get("pdal", "pdal"))


# ---------------------------------------------------------------------------
# PDAL helper
# ---------------------------------------------------------------------------

def run_pdal(
    pipeline_stages: Iterable[Any],
    *,
    label: str = "pipeline",
    tmp_dir: Optional[Path] = None,
    capture_meta: bool = False,
    timeout: int = 3600,
    verbose: bool = True,
) -> Optional[Path]:
    """Run a PDAL pipeline via the CLI; return path to the metadata JSON if
    ``capture_meta`` is True, else None.

    The pipeline JSON is written into ``tmp_dir`` (default: ``DERIV``) and
    cleaned up on success. On non-zero exit, raises ``RuntimeError`` with the
    tail of stderr — keeping with the project's existing failure mode.

    Args:
        pipeline_stages: Iterable of PDAL pipeline stage dicts (or input-file
            strings, which PDAL treats as ``readers.las``).
        label: Short tag for logs / temp file names.
        tmp_dir: Directory for ``_tmp_<label>.json`` (default: ``DERIV``).
        capture_meta: If True, request ``--metadata _meta_<label>.json`` and
            return that path on success.
        timeout: ``subprocess.run`` timeout, seconds.
        verbose: Print rc + duration line on completion.

    Raises:
        RuntimeError: PDAL exited non-zero (stderr tail in message).
    """
    if tmp_dir is None:
        tmp_dir = DERIV
    tmp_dir.mkdir(parents=True, exist_ok=True)
    pipeline_json = tmp_dir / f"_tmp_{label}.json"
    meta_json = tmp_dir / f"_meta_{label}.json" if capture_meta else None
    pipeline_json.write_text(json.dumps({"pipeline": list(pipeline_stages)}, indent=2))

    cmd = [PDAL_EXE, "pipeline"]
    if meta_json is not None:
        cmd += ["--metadata", str(meta_json)]
    cmd.append(str(pipeline_json))

    t0 = time.time()
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    dt = time.time() - t0
    if verbose:
        print(f"  [{label}] rc={result.returncode} in {dt:.1f}s")
    if result.returncode != 0:
        # Mirror existing project convention: surface tail of stderr.
        raise RuntimeError(
            f"PDAL pipeline failed (rc={result.returncode}) for {label}:\n"
            f"{result.stderr[-2000:]}"
        )
    pipeline_json.unlink(missing_ok=True)
    return meta_json


# ---------------------------------------------------------------------------
# Annotation vocabulary
# ---------------------------------------------------------------------------
# The 2026-08-18 rename adopted the notebook's names project-wide. A column now
# says what it POINTS AT rather than how it was derived, which is the rule
# ``pad_id`` already followed. These maps keep every pre-rename artefact
# readable -- the 2026-06-10 fixture, older manifests, anything restored from a
# backup -- so nothing has to be regenerated just to be opened.
#
# ``pit_id`` and ``matched_pit_id`` BOTH map to ``pit_inside_id`` on purpose.
# In the old schema ``pit_id`` meant "my own id" on pit_inside and "the pit I
# belong to" on pit_outside/pit_wall. Both are now the same foreign key, which
# is what makes this a flat rename instead of a per-layer judgement call.
LEGACY_ID_ALIASES: dict[str, str] = {
    "pit_id": "pit_inside_id",
    "matched_pit_id": "pit_inside_id",
    "pit_id_outer": "pit_full_id",
    "pit_outside_id": "pit_full_id",
    "plat_id": "pad_id",
}

#: Old layer name -> new. ``pit_outside`` held the floor PLUS the rim, so
#: "outside" read as the opposite of what it contained.
LEGACY_LAYER_ALIASES: dict[str, str] = {
    "pit_outside": "pit_full",
    "plat": "pad",
}


def normalize_ids(df):
    """Rename legacy ID columns to the canonical ones.

    Idempotent, and safe on any DataFrame or GeoDataFrame -- columns that are
    not present are simply not renamed. Call it once immediately after reading
    an annotation layer or a manifest.
    """
    return df.rename(columns={k: v for k, v in LEGACY_ID_ALIASES.items()
                              if k in df.columns})


def read_layer(path: Path, layer: str, **kwargs):
    """Read a vector layer by its canonical name, falling back to the legacy one.

    Resolves the layer name against what the file actually contains, then runs
    the result through :func:`normalize_ids`. A caller asks for ``pit_full`` and
    gets it whether the file on disk calls it ``pit_full`` or ``pit_outside``.
    """
    import geopandas as gpd
    from pyogrio import list_layers

    available = {name for name, _ in list_layers(str(path))}
    if layer not in available:
        legacy = {v: k for k, v in LEGACY_LAYER_ALIASES.items()}.get(layer)
        if legacy in available:
            layer = legacy
        else:
            raise KeyError(
                f"{path.name} has no layer {layer!r} (or its legacy alias "
                f"{legacy!r}); present: {sorted(available)}")
    return normalize_ids(gpd.read_file(path, layer=layer, **kwargs))


# ---------------------------------------------------------------------------
# Raster I/O
# ---------------------------------------------------------------------------

def read_tif(path: Path, *, band: int = 1, with_nan: bool = True) -> np.ndarray:
    """Read a single-band raster as float32, mapping nodata to NaN.

    Args:
        path: GeoTIFF path.
        band: 1-indexed band number.
        with_nan: When True, replace ``nodata`` with NaN. When False, return
            the raw values (useful for int rasters).
    """
    with rasterio.open(path) as ds:
        arr = ds.read(band)
        if with_nan:
            arr = arr.astype(np.float32, copy=False)
            nd = ds.nodata
            if nd is not None:
                arr = np.where(arr == nd, np.nan, arr)
    return arr


def make_profile(
    *,
    width: int,
    height: int,
    transform: Affine,
    crs: str | rasterio.crs.CRS,
    dtype: str = "float32",
    nodata: float | int | None = -9999.0,
    count: int = 1,
    compress: str = "deflate",
    predictor: int | None = None,
    tiled: bool = True,
    blocksize: int = 512,
    bigtiff: bool = False,
) -> dict:
    """Build a rasterio profile dict with the project's standard compression."""
    if predictor is None:
        predictor = 3 if dtype.startswith("float") else 2
    profile: dict[str, Any] = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": count,
        "dtype": dtype,
        "crs": crs,
        "transform": transform,
        "nodata": nodata,
        "compress": compress,
        "predictor": predictor,
        "tiled": tiled,
        "blockxsize": blocksize,
        "blockysize": blocksize,
    }
    if bigtiff:
        profile["BIGTIFF"] = "YES"
    return profile


# def write_tif(
#     path: Path,
#     arr: np.ndarray,
#     *,
#     transform: Affine,
#     crs: str | rasterio.crs.CRS,
#     dtype: str | None = None,
#     nodata: float | int | None = -9999.0,
#     **extra: Any,
# ) -> None:
#     """Write a 2-D array as a single-band GeoTIFF with project-standard
#     compression. Float arrays have NaNs replaced with ``nodata`` automatically.
#     """
#     if dtype is None:
#         dtype = str(arr.dtype)
#     out = arr.astype(dtype, copy=False)
#     if dtype.startswith("float") and nodata is not None:
#         out = np.where(np.isnan(out), nodata, out).astype(dtype, copy=False)
#     profile = make_profile(
#         width=out.shape[1], height=out.shape[0],
#         transform=transform, crs=crs,
#         dtype=dtype, nodata=nodata,
#         **extra,
#     )
#     with rasterio.open(path, "w", **profile) as ds:
#         ds.write(out, 1)

def write_tif(
    path: Path,
    arr: np.ndarray,
    *,
    transform: Affine,
    rgb_bool: bool = False,
    crs: str | rasterio.crs.CRS,
    dtype: str | None = None,
    nodata: float | int | None = -9999.0,
    **extra: Any,
) -> None:
    """Write ``arr`` as a GeoTIFF with project-standard compression.

    Single-band by default: ``arr`` is 2-D ``(H, W)``, any dtype, and NaNs in a
    float array are replaced with ``nodata``. With ``rgb_bool=True`` it writes a
    3-band RGB image instead: ``arr`` must be ``(H, W, 3)`` and is cast to uint8.

    Always writes. There is no skip-if-exists guard: it could only compare
    shape and dtype, which stay identical when a parameter changes, so it
    silently kept stale rasters.
    """
    if not rgb_bool:
        if dtype is None:
            dtype = str(arr.dtype)
        out = arr.astype(dtype, copy=False)
        if dtype.startswith("float") and nodata is not None:
            out = np.where(np.isnan(out), nodata, out).astype(dtype, copy=False)
        profile = make_profile(
            width=out.shape[1], height=out.shape[0],
            transform=transform, crs=crs,
            dtype=dtype, nodata=nodata,
            **extra,
        )
        with rasterio.open(path, "w", **profile) as ds:
            ds.write(out, 1)
    else:
        if arr.ndim != 3 or arr.shape[2] != 3:
            raise ValueError(f"expected an (H, W, 3) array, got {arr.shape}")
        out = arr.astype("uint8", copy=False)
        profile = make_profile(
            width=out.shape[1], height=out.shape[0],
            transform=transform, crs=crs,
            dtype="uint8", nodata=None, count=3, predictor=2,
            **extra,
        )
        # Without this QGIS opens the file as three grey bands instead of a colour image.
        profile["photometric"] = "RGB"
        with rasterio.open(path, "w", **profile) as ds:
            for b in range(3):
                ds.write(out[:, :, b], b + 1)



# def write_rgb_tif(
#     path: Path,
#     rgb: np.ndarray,
#     *,
#     transform: Affine,
#     crs: str | rasterio.crs.CRS,
#     **extra: Any,
# ) -> None:
#     """Write an ``(H, W, 3)`` uint8 array as a 3-band RGB GeoTIFF.
#
#     ``write_tif`` is single-band only (it ends in ``ds.write(arr, 1)``), and its
#     default ``nodata=-9999`` is out of range for uint8, so colour products like
#     the RRIM need this instead. Bands are written one at a time to avoid
#     materialising a band-first copy of a full-tile array.
#     """
#     if rgb.ndim != 3 or rgb.shape[2] != 3:
#         raise ValueError(f"expected an (H, W, 3) array, got {rgb.shape}")
#     out = rgb.astype("uint8", copy=False)
#     profile = make_profile(
#         width=out.shape[1], height=out.shape[0],
#         transform=transform, crs=crs,
#         dtype="uint8", nodata=None, count=3, predictor=2,
#         **extra,
#     )
#     # Without this QGIS opens the file as three grey bands instead of a colour image.
#     profile["photometric"] = "RGB"
#     with rasterio.open(path, "w", **profile) as ds:
#         for b in range(3):
#             ds.write(out[:, :, b], b + 1)
```

### E1. Pit trainer, original 5-fold CV (constants imported by E2)
`notebooks/wellsight_v2/s3_train/_pit_unet_cv5.py` (547 lines, sha1 f3cd509922)

```python
"""5-fold cross-validation of the pit U-Net on 9t.

WHY
---
Every pit number we quote rests on 65 test pits from ONE split. That is small
enough that a 3-point difference is noise, and it invites the fair objection
that the split was lucky. This trains five models, each holding out a different
fifth of the tile, so:

  * ALL 426 hand-drawn pits get scored, each by a model that never saw it
  * the spread across folds says whether a number is stable or noise

No new annotation. No change to the architecture, loss, channels or schedule.

DESIGN
------
Split by BLOCK, never by well. Training patches are 128 m with 30 m jitter, so a
patch centred on a training pit can physically overlap a neighbouring held-out
pit. The 12x12 grid of 375 m blocks (115 of which contain pits) is the unit.

Folds are balanced on PIT COUNT, not block count, because pits cluster on pads.
Same greedy-deficit assignment as `_build_pit_dataset.py`, different seed.

Per fold k:
  held-out  = fold k blocks                          (~20% of pits)
  inner val = 20% of the remaining blocks            (~16% of pits)
  train     = the rest                               (~64% of pits)
The held-out fold NEVER influences its own threshold or its own best epoch.
That is what makes the number defensible.

THRESHOLD SELECTION -- BOTH OBJECTIVES, DECLARED UP FRONT
---------------------------------------------------------
The probability threshold is selected on the inner val split, twice:
  F1  weights recall and precision equally
  F2  weights recall 4x precision -- a missed well costs more than a false alarm
Both are frozen and scored once on the held-out fold. Reporting both, chosen
before seeing any held-out data, is the opposite of cherry-picking. Picking
whichever looks better afterwards would not be.

Also reported, threshold-free, so no cutoff has to be defended at all:
  the FULL recovery curve over probability thresholds, per fold.

SCORING
-------
  recall@IoU     predicted floor vs annotated floor (`pit_inside`), greedy 1:1
  containment    predicted floor centroid inside the annotated rim
                 (`pit_full`) -- LOCATING a pit, not delineating it
  precision      predictions restricted to the held-out fold's block footprint,
                 the extent-matching fix from `_reeval_instance_precision_9t.py`

KNOWN LIMITATION, STATED NOT HIDDEN
------------------------------------
Channel normalisation stats (`feature_stats.json`, 7 means + 7 sds) were
computed once over the original train blocks and are reused for every fold. They
are not recomputed per fold. This leaks 14 global numbers into each fold. The
effect is negligible but it is not zero, and it is cheaper to disclose than to
re-derive.

Every fold is still 9t -- one landscape, one survey, one canopy condition. This
measures whether our number is STABLE. It does not measure whether it TRANSFERS.

Run:
  python notebooks/wellsight_v2/s3_train/_pit_unet_cv5.py --folds 5 --epochs 40
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import torch
from rasterio.features import rasterize as _rasterize, shapes
from scipy import ndimage as ndi
from shapely.geometry import shape
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import DERIV_9T, path_for, read_layer, normalize_ids
from _dl import (DEFAULT_CHANNELS, CenteredPatchSampler, FocalCE, UNet,
                 load_stats, predict_full_tile, train_loop)

ROOT = Path(__file__).resolve().parents[3]
ANN_GPKG = path_for("truth") / "annotations_proj.gpkg"
#: Defaults are the vendor-ground stack. --features / --stats / --tag
#: swap in another stack WITHOUT touching any of these, so the baseline
#: run and its outputs are never overwritten by an experiment. Labels,
#: blocks and manifest stay shared on purpose: the whole point of the
#: comparison is that only the input rasters differ.
FEATURES = DERIV_9T / "features_pit_9t_05.tif"
LABELS = DERIV_9T / "labels_pit_9t_05.tif"
STATS = DERIV_9T / "feature_stats.json"
BLOCKS = DERIV_9T / "pit_blocks_9t.gpkg"
MANIFEST = DERIV_9T / "pit_dataset_manifest.csv"
OUTDIR = path_for("models") / "pit" / "unet_cv5"

CRS = "EPSG:6346"
PATCH = 256
OVERLAP = 64
N_CLASSES = 3
JITTER_M = 30.0
FOCAL_ALPHA = (0.05, 0.475, 0.475)
FOCAL_GAMMA = 2.0
MIN_AREA_M2 = 4.0
INNER_VAL_FRAC = 0.20
CV_SEED = 20260727
PROB_GRID = np.round(np.arange(0.10, 0.86, 0.05), 2)
REPORT_TAUS = (0.3, 0.5)
SEL_TAU = 0.3                      # IoU at which thresholds are selected
SCORE_BUF_M = 40.0                 # buffer on the scored footprint, >> a pit


# ---------------------------------------------------------------------------
# folds
# ---------------------------------------------------------------------------
def assign_folds(blocks_n: pd.DataFrame, k: int, seed: int) -> dict[int, int]:
    """Greedy-deficit assignment of blocks to k folds, balanced on pit count."""
    shuffled = blocks_n.sample(frac=1, random_state=seed).values
    total = int(shuffled[:, 1].sum())
    quota = [total / k] * k
    got = [0] * k
    out = {}
    for bid, n in shuffled:
        f = int(np.argmax([quota[i] - got[i] for i in range(k)]))
        out[int(bid)] = f
        got[f] += int(n)
    return out


# ---------------------------------------------------------------------------
# scoring
# ---------------------------------------------------------------------------
def polygonize(prob, transform, crs, thr, min_area=MIN_AREA_M2):
    """Probability raster -> scored polygons.

    Three steps: cut at the threshold, label the connected blobs, then give each
    blob the MEAN probability inside it as its score. The mean is what the
    threshold sweep later ranks on, so a large confident blob outranks a small
    marginal one.

    min_area drops specks below the size of a real pit. Without it the low
    thresholds produce tens of thousands of single-cell polygons and the IoU
    matching below slows to a crawl.
    """
    mask = prob >= thr
    if not mask.any():
        return gpd.GeoDataFrame({"score": []}, geometry=[], crs=crs)
    lbl, n = ndi.label(mask)
    means = ndi.mean(prob, labels=lbl, index=np.arange(1, n + 1))
    rows = []
    for geom, val in shapes(lbl.astype(np.int32), mask=mask, transform=transform):
        i = int(val)
        if i < 1:
            continue
        g = shape(geom)
        if g.area < min_area:
            continue
        rows.append({"score": float(means[i - 1]), "geometry": g})
    return (gpd.GeoDataFrame(rows, crs=crs) if rows
            else gpd.GeoDataFrame({"score": []}, geometry=[], crs=crs))


def match_scores(gt, pred, taus=REPORT_TAUS):
    """Greedy 1:1 IoU matching. Returns {tau: dict(tp, recall, precision, f1)}.

    1:1 is the point. One prediction may claim at most one annotated pit, and
    vice versa. Without that, a single sprawling blob covering five pits would
    score as five hits, and recall would look excellent while the model was
    actually failing to separate anything.

    Greedy by SCORE: the most confident pairing is taken first, then both sides
    are struck off. Optimal assignment would be marginally better and far
    slower; the difference is negligible at these overlaps.
    """
    n_gt, n_pred = len(gt), len(pred)
    # Build every candidate (gt, pred, IoU) pair first. The spatial index means
    # only geometries whose bounding boxes touch are ever compared.
    pairs = []
    if n_gt and n_pred:
        sidx = pred.sindex
        sc = pred["score"].to_numpy()
        for gi, r in enumerate(gt.itertuples()):
            g = r.geometry
            for pj in sidx.intersection(g.bounds):
                p = pred.geometry.iloc[pj]
                inter = g.intersection(p).area
                if inter <= 0:
                    continue
                u = g.area + p.area - inter
                if u > 0:
                    pairs.append((gi, int(pj), inter / u, float(sc[pj])))
    res = {}
    for t in taus:
        ug, up, tp = set(), set(), 0
        for gi, pj, iou, s in sorted((p for p in pairs if p[2] >= t),
                                     key=lambda p: -p[3]):
            if gi in ug or pj in up:
                continue
            ug.add(gi); up.add(pj); tp += 1
        rec = tp / n_gt if n_gt else 0.0
        pre = tp / n_pred if n_pred else 0.0
        res[t] = dict(tp=tp, n_gt=n_gt, n_pred=n_pred, recall=rec,
                      precision=pre,
                      f1=2 * pre * rec / (pre + rec) if (pre + rec) else 0.0,
                      f2=5 * pre * rec / (4 * pre + rec) if (4 * pre + rec) else 0.0)
    return res


def containment(rims, pred):
    """Fraction of rims holding at least one prediction centroid.

    The honest metric for this problem. IoU asks whether the model traced the
    floor boundary the way a human did, and that boundary is a judgement call
    even between two humans. Containment asks the question that actually
    matters: did the model put something inside this depression?

    Reported alongside IoU recall, never instead of it.
    """
    if not len(rims):
        return 0.0, 0
    if not len(pred):
        return 0.0, 0
    hits = 0
    sidx = pred.sindex
    cents = pred.geometry.centroid
    for r in rims.itertuples():
        for pj in sidx.intersection(r.geometry.bounds):
            if r.geometry.contains(cents.iloc[pj]):
                hits += 1
                break
    return hits / len(rims), hits


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--only-folds", type=str, default="",
                    help="comma list, e.g. '4'. Default: all folds.")
    ap.add_argument("--features", default=None,
                    help="alternate feature stack; same grid required")
    ap.add_argument("--stats", default=None,
                    help="normalisation stats for --features")
    ap.add_argument("--tag", default=None,
                    help="suffix for the output dir, e.g. smrf")
    args = ap.parse_args()

    global FEATURES, STATS, OUTDIR
    if args.features:
        FEATURES = Path(args.features)
        STATS = Path(args.stats) if args.stats else STATS
        if not FEATURES.exists():
            raise SystemExit(f"no feature stack at {FEATURES}")
    if args.tag:
        OUTDIR = OUTDIR.parent / f"{OUTDIR.name}_{args.tag}"
    OUTDIR.mkdir(parents=True, exist_ok=True)
    print(f"features {FEATURES}")
    print(f"stats    {STATS}")
    print(f"out      {OUTDIR}\n")
    K = args.folds
    want = ({int(x) for x in args.only_folds.split(",") if x.strip() != ""}
            if args.only_folds else set(range(K)))

    print(f"== pit U-Net {K}-fold cross-validation on 9t ==\n")

    # Step 1. Load the manifest and cut the blocks into k folds. normalize_ids
    # lets an older manifest written under the pre-rename column names still
    # load, so this works against the June fixture as well as today's file.
    man = normalize_ids(pd.read_csv(MANIFEST))
    blocks = gpd.read_file(BLOCKS, layer="blocks").to_crs(CRS)
    n_per = man.groupby("block_id").size().rename("n_pits").reset_index()
    fold_of = assign_folds(n_per[["block_id", "n_pits"]], K, CV_SEED)
    man["fold"] = man.block_id.map(fold_of)
    blocks["fold"] = blocks.block_id.map(fold_of)

    print(f"  {len(man)} pits across {man.block_id.nunique()} pit-bearing blocks")
    for f in range(K):
        sub = man[man.fold == f]
        print(f"    fold {f}: {sub.block_id.nunique():3d} blocks  {len(sub):4d} pits")
    print()

    # Step 2. Ground-truth geometry, two layers with different jobs:
    #   pit_inside -> the FLOOR, what the model is asked to segment
    #   pit_full   -> the RIM, the container the containment metric tests
    # dissolve() collapses a pit drawn as several parts into one row, so a
    # two-part annotation cannot be counted as two pits.
    floors = read_layer(ANN_GPKG, "pit_inside").to_crs(CRS)
    floors = floors[["pit_inside_id", "geometry"]].dissolve(by="pit_inside_id").reset_index()
    floors = floors.merge(man[["pit_inside_id", "fold"]], on="pit_inside_id", how="inner")
    rims = read_layer(ANN_GPKG, "pit_full").to_crs(CRS)
    rims = rims[["pit_inside_id", "geometry"]].dissolve(by="pit_inside_id").reset_index()
    rims = rims.merge(man[["pit_inside_id", "fold"]], on="pit_inside_id", how="inner")

    mu, sd = load_stats(STATS, DEFAULT_CHANNELS)
    with rasterio.open(FEATURES) as r:
        tf = r.transform
        rcrs = r.crs

    t_start = time.time()

    # Carry forward rows for folds we are NOT re-running, so a resumed partial
    # run still writes complete CSVs instead of clobbering earlier folds.
    fold_csv = OUTDIR / "pit_cv5_per_fold_9t.csv"
    curve_csv = OUTDIR / "pit_cv5_recovery_curve_9t.csv"

    def _carry(path):
        if not path.exists():
            return []
        old = pd.read_csv(path)
        return old[~old.fold.isin(want)].to_dict("records")

    fold_rows, curve_rows = _carry(fold_csv), _carry(curve_csv)
    if fold_rows or curve_rows:
        print(f"  carried forward {len(fold_rows)} fold rows / "
              f"{len(curve_rows)} curve rows from previous run\n")

    def flush():
        pd.DataFrame(fold_rows).sort_values(["fold", "objective"]).to_csv(
            fold_csv, index=False)
        pd.DataFrame(curve_rows).sort_values(["fold", "prob_threshold"]).to_csv(
            curve_csv, index=False)

    for k in range(K):
        if k not in want:
            continue
        print(f"{'='*70}\nFOLD {k}\n{'='*70}")
        fd = OUTDIR / f"fold{k}"
        fd.mkdir(parents=True, exist_ok=True)
        prob_tif = fd / f"pit_prob_floor_cvfold{k}_9t_05.tif"

        held_blocks = sorted(man.loc[man.fold == k, "block_id"].unique())
        # Drop NaN BEFORE the set difference. NaN is the off-tile annotations (no block).
        # hash(nan) is id-based on Python >= 3.10, so NaN landed in a different place in
        # sorted(rest) every process, which changed rng.permutation and the inner val split.
        # Found by the 2026-11-04 adversarial review, reproduced 2026-11-05 (NaN index 9 or 92).
        rest = sorted(b for b in set(man.block_id.dropna().unique()) - set(held_blocks))
        # Seed per fold, not once before the loop. A single shared RNG makes the
        # inner-val draw depend on how many folds ran before it in the process,
        # so --only-folds silently gives a different split than a full run.
        rng = np.random.default_rng(CV_SEED + 1000 * k)
        rest_shuf = list(rng.permutation(rest))
        n_val = max(1, int(round(INNER_VAL_FRAC * len(rest_shuf))))
        val_blocks = sorted(rest_shuf[:n_val])
        tr_blocks = sorted(rest_shuf[n_val:])

        def pits_in(bids):
            return man.loc[man.block_id.isin(bids),
                           ["centroid_x", "centroid_y"]].to_numpy()

        def bounds_of(bids):
            return np.array([g.bounds for g in
                             blocks.loc[blocks.block_id.isin(bids)].geometry])

        tr_pits, va_pits = pits_in(tr_blocks), pits_in(val_blocks)
        print(f"  train {len(tr_pits)} pits / {len(tr_blocks)} blocks   "
              f"inner-val {len(va_pits)} / {len(val_blocks)}   "
              f"HELD-OUT {int((man.fold == k).sum())} / {len(held_blocks)}")

        # Patches are centred on annotated pits, jittered by up to JITTER_M so
        # the model never learns "the thing I want is always dead centre".
        # block_bounds clips the sampler to this fold's own blocks -- that is
        # what stops a jittered training patch from reaching into held-out
        # ground. Augment on for train, off for val, so the val number is stable
        # between epochs.
        tr_ds = CenteredPatchSampler(
            feat_path=FEATURES, lbl_path=LABELS,
            policies=[("pit", tr_pits, JITTER_M)], block_bounds=bounds_of(tr_blocks),
            transform=tf, mu=mu, sd=sd, patch=PATCH, augment=True, seed=100 + k)
        va_ds = CenteredPatchSampler(
            feat_path=FEATURES, lbl_path=LABELS,
            policies=[("pit", va_pits, JITTER_M)], block_bounds=bounds_of(val_blocks),
            transform=tf, mu=mu, sd=sd, patch=PATCH, augment=False, seed=200 + k)

        # Resumable: a finished checkpoint or prob raster is reused as-is. Both
        # are deterministic products of a fold that already ran, so re-deriving
        # them would change nothing and costs ~9 min of GPU each.
        model = UNet(in_ch=len(DEFAULT_CHANNELS), n_classes=N_CLASSES, base=32)
        tlog = fd / "train_log.csv"
        n_done = len(pd.read_csv(tlog)) if tlog.exists() else 0
        if (fd / "best.pt").exists() and n_done >= args.epochs:
            print(f"  reusing existing checkpoint {fd / 'best.pt'} "
                  f"({n_done} epochs)")
        else:
            if (fd / "best.pt").exists():
                print(f"  DISCARDING partial checkpoint in {fd.name}: "
                      f"{n_done}/{args.epochs} epochs -- retraining from scratch")
            train_loop(
                model=model,
                train_loader=DataLoader(tr_ds, batch_size=args.batch, shuffle=True,
                                        num_workers=args.workers, pin_memory=True),
                val_loader=DataLoader(va_ds, batch_size=args.batch, shuffle=False,
                                      num_workers=args.workers, pin_memory=True),
                loss_fn=FocalCE(alpha=FOCAL_ALPHA, gamma=FOCAL_GAMMA),
                epochs=args.epochs, lr=args.lr, n_classes=N_CLASSES, out_dir=fd,
                checkpoint_extra={"mu": mu, "sd": sd, "fold": k,
                                  "channels": list(DEFAULT_CHANNELS), "patch": PATCH,
                                  "held_out_blocks": held_blocks},
                score=lambda iou: float(np.nanmean(iou[1:])),
                extra_iou_names=("bg", "floor", "wall"))

        if prob_tif.exists():
            print(f"  reusing existing probability raster {prob_tif}")
            with rasterio.open(prob_tif) as r:
                floor = r.read(1).astype(np.float32)
        else:
            ck = torch.load(fd / "best.pt", map_location="cpu", weights_only=False)
            model.load_state_dict(ck["model"] if "model" in ck else ck["state_dict"])
            prob, _, prof = predict_full_tile(model, FEATURES, mu, sd, patch=PATCH,
                                              overlap=OVERLAP, n_classes=N_CLASSES,
                                              batch=args.batch)
            floor = prob[1].astype(np.float32)
            del prob
            with rasterio.open(prob_tif, "w",
                               driver="GTiff", height=floor.shape[0],
                               width=floor.shape[1], count=1, dtype="float32",
                               crs=prof["crs"], transform=prof["transform"],
                               nodata=-1.0, compress="deflate", predictor=2,
                               tiled=True, BIGTIFF="YES") as d:
                d.write(floor, 1)

        gt_val = floors[floors.pit_inside_id.isin(man.loc[man.block_id.isin(val_blocks),
                                                   "pit_inside_id"])]
        gt_held = floors[floors.fold == k]
        rim_held = rims[rims.fold == k]
        foot_val = blocks.loc[blocks.block_id.isin(val_blocks)].geometry.union_all()
        foot_held = blocks.loc[blocks.block_id.isin(held_blocks)].geometry.union_all()

        # Only predictions whose centroid falls in the val or held-out footprint
        # are ever scored, so zero the rest before polygonizing. Buffered by
        # SCORE_BUF_M (>> a pit) so no scored blob is clipped mid-object. This is
        # a large speedup and changes no scored number.
        keep = _rasterize(
            [(g, 1) for g in
             [foot_val.buffer(SCORE_BUF_M), foot_held.buffer(SCORE_BUF_M)]],
            out_shape=floor.shape, transform=tf, fill=0, dtype="uint8").astype(bool)
        floor_scored = np.where(keep, floor, 0.0).astype(np.float32)
        print(f"  scoring mask covers {100*keep.mean():.1f}% of tile")

        # ---- sweep once, reuse for selection AND for the reported curve ----
        # One pass over the probability grid produces both things: the inner-val
        # numbers that CHOOSE the threshold, and the held-out numbers at every
        # threshold that make up the reported recovery curve. Selection only ever
        # reads val_by_thr; held_by_thr is not consulted until the choice is made.
        val_by_thr, held_by_thr = {}, {}
        for pt in PROB_GRID:
            t0 = time.time()
            allp = polygonize(floor_scored, tf, rcrs, float(pt))
            if len(allp):
                cen = allp.geometry.centroid
                val_by_thr[float(pt)] = match_scores(
                    gt_val, allp[cen.within(foot_val)].reset_index(drop=True))
                hp = allp[cen.within(foot_held)].reset_index(drop=True)
            else:
                val_by_thr[float(pt)] = match_scores(gt_val, allp)
                hp = allp
            held_by_thr[float(pt)] = (match_scores(gt_held, hp),
                                      containment(rim_held, hp), len(hp))
            m, c, npred = held_by_thr[float(pt)]
            print(f"    thr {pt:.2f}: {len(allp):5d} poly in mask, "
                  f"{npred:4d} in held-out, recall@0.3 {m[0.3]['recall']:.3f} "
                  f"({time.time()-t0:.0f}s)")
            curve_rows.append(dict(
                fold=k, prob_threshold=float(pt), n_pred_heldout=npred,
                n_heldout=len(gt_held),
                recall_iou30=m[0.3]["recall"], precision_iou30=m[0.3]["precision"],
                f1_iou30=m[0.3]["f1"], recall_iou50=m[0.5]["recall"],
                containment=c[0], containment_hits=c[1], n_rims=len(rim_held)))

        # Pick the threshold on INNER VAL, then read the held-out number at that
        # threshold exactly once. Both objectives were declared before any of
        # this ran: F1 treats a miss and a false alarm alike, F2 says a missed
        # well costs four times a false alarm. Reporting both is what stops the
        # choice from being made after seeing which looked better.
        for obj in ("f1", "f2"):
            best_pt = max(val_by_thr, key=lambda t: val_by_thr[t][SEL_TAU][obj])
            m, c, npred = held_by_thr[best_pt]
            fold_rows.append(dict(
                fold=k, objective=obj, prob_threshold=best_pt,
                val_score=val_by_thr[best_pt][SEL_TAU][obj],
                n_heldout=len(gt_held), n_pred_heldout=npred,
                recall_iou30=m[0.3]["recall"], precision_iou30=m[0.3]["precision"],
                f1_iou30=m[0.3]["f1"], recall_iou50=m[0.5]["recall"],
                containment=c[0], containment_hits=c[1], n_rims=len(rim_held)))
            print(f"  [{obj.upper()}-selected thr {best_pt:.2f}]  held-out "
                  f"recall@0.3 {m[0.3]['recall']:.3f}  P {m[0.3]['precision']:.3f}"
                  f"  recall@0.5 {m[0.5]['recall']:.3f}  containment "
                  f"{c[0]:.3f} ({c[1]}/{len(rim_held)})")

        # Write after EVERY fold. The first run of this script lost four folds of
        # completed work when fold 4 died, because the CSVs were only written
        # after the loop.
        flush()
        print(f"  flushed results through fold {k} -> {fold_csv.name}")

        del model, floor, floor_scored, keep
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        print(f"  fold {k} done, {(time.time()-t_start)/60:.1f} min elapsed\n")

    fdf = pd.DataFrame(fold_rows)
    cdf = pd.DataFrame(curve_rows)
    flush()
    man[["pit_inside_id", "block_id", "fold"]].to_csv(
        OUTDIR / "pit_cv5_fold_assignment_9t.csv", index=False)

    print(f"\n{'='*70}\nPOOLED RESULT ({K} folds, all {len(man)} pits scored once "
          f"by a model that never saw them)\n{'='*70}")
    # Pooled numbers are WEIGHTED by fold size, not a plain mean of five
    # percentages. Folds hold different pit counts, so a plain mean would let a
    # small fold swing the headline. The per-fold min-max printed beside each
    # pooled figure is the honest measure of whether it is stable.
    for obj in ("f1", "f2"):
        g = fdf[fdf.objective == obj]
        tot_gt = g.n_heldout.sum()
        pooled_r = (g.recall_iou30 * g.n_heldout).sum() / tot_gt
        pooled_c = (g.containment * g.n_rims).sum() / g.n_rims.sum()
        pooled_p = (g.precision_iou30 * g.n_pred_heldout).sum() / g.n_pred_heldout.sum()
        print(f"\n  threshold selected on inner val by {obj.upper()}:")
        print(f"    prob thresholds chosen: {sorted(g.prob_threshold.tolist())}")
        print(f"    recall @ IoU 0.3   {pooled_r:.3f}   "
              f"per-fold {g.recall_iou30.min():.3f}-{g.recall_iou30.max():.3f}  "
              f"(sd {g.recall_iou30.std():.3f})")
        print(f"    precision @ IoU 0.3 {pooled_p:.3f}   "
              f"per-fold {g.precision_iou30.min():.3f}-{g.precision_iou30.max():.3f}")
        print(f"    recall @ IoU 0.5   {(g.recall_iou50*g.n_heldout).sum()/tot_gt:.3f}   "
              f"per-fold {g.recall_iou50.min():.3f}-{g.recall_iou50.max():.3f}")
        print(f"    containment        {pooled_c:.3f}   "
              f"per-fold {g.containment.min():.3f}-{g.containment.max():.3f}  "
              f"({int(g.containment_hits.sum())}/{int(g.n_rims.sum())} rims)")

    print(f"\n  wrote {OUTDIR / 'pit_cv5_per_fold_9t.csv'}")
    print(f"  wrote {OUTDIR / 'pit_cv5_recovery_curve_9t.csv'}")
    print(f"  wrote {OUTDIR / 'pit_cv5_fold_assignment_9t.csv'}")
    print(f"  total {(time.time()-t_start)/60:.1f} min")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### E2. Pit trainer, leak-free (isolated windows, split file, fold-local normalisation)
`expansions/0_prerequisites/p1_splits_manifests/src/_pit_unet_iso_train_9t.py` (301 lines, sha1 9c4671e327)

```python
"""P1 S3 and S6. Isolated 5-fold pit U-Net on 9t. Splits from file, whole-window rejection, fold-local normalisation.

Purpose
    The pit counterpart of `_pad_unet_iso_cv5.py`, with every P1 fix. Architecture, loss, channels, patch,
    jitter and epochs are the historical pit trainer's (`_pit_unet_cv5.py`, imported read-only). Changes.
    1. Splits are read from the P1 S2 split file. They are never rebuilt. The file hash is checked and saved
       in every checkpoint.
    2. Training windows are drawn with `IsolatedSampler`. A draw is rejected if the whole window touches any
       held-out or inner-validation block, dilated by the derived pit buffer. The buffer is read through
       `ek.read_buffer("pit")` from the P1 S4 buffer JSON (`--buffer-json`). The trainer stops if it is
       missing, unless `--buffer-m` is given explicitly (review P1-02). Background draws obey the same rule.
       Audit blocks from P2 (`--audit-file`) join the forbidden set and the P2 guard refuses any audit
       block in a training or validation list.
    3. Fold-local normalisation. Mean and standard deviation per channel from `--norm-windows` training
       windows (default 20,000) read on a decimated grid. Saved as `norm_stats_fold{k}.npz` with the window
       origins, so P1 S5 can trace every fitted number to training ground.
    4. Validation windows lie wholly inside inner-validation blocks.
    5. Best epoch and both cutoffs (F1, F2) are chosen on inner validation only. The held-out fold is scored once.
    6. The out-of-fold mosaic is float32, not uint8, so scores and ties are not quantised.
    `--dry-run` builds every split, sampler and normalisation object on a small sample and trains nothing.
    `--measure-epoch` trains one epoch of fold 0 and writes the measured time and a GPU-hour estimate (S6).
    Full training is a user decision (P1 S6). Do not run it without that decision.

Inputs
    split file data/9t/results/splits/cv_splits_future_9t_v1.json (--splits, required)
    data/9t/derived/05/features_pit_9t_05.tif, labels_pit_9t_05.tif, pit_blocks_9t.gpkg, pit_dataset_manifest.csv
    qgis/annotations/annotations_proj.gpkg layers pit_inside, pit_full (through the pit trainer constants)
    optional P2 audit file and its registry (--audit-file)

Outputs (default out-dir C:/Users/colto/Documents/GitHub/lidar_project/data/9t/models/pit/unet_iso_cv5/)
    fold{k}/best.pt, fold{k}/train_log.csv, fold{k}/norm_stats_fold{k}.npz, fold{k}/pit_prob_floor_isofold{k}_9t_05.tif
    pit_prob_floor_outoffold_iso_9t_05.tif, pit_iso_cv5_per_fold_9t.csv, pit_iso_epoch_time_9t.json (S6)
    Run record under expansions/0_prerequisites/p1_splits_manifests/results/<run_id>/

Run
    python expansions/0_prerequisites/p1_splits_manifests/src/_pit_unet_iso_train_9t.py --splits data/9t/results/splits/cv_splits_future_9t_v1.json [--buffer-json FILE] --dry-run
    python expansions/0_prerequisites/p1_splits_manifests/src/_pit_unet_iso_train_9t.py --splits data/9t/results/splits/cv_splits_future_9t_v1.json --measure-epoch
    python expansions/0_prerequisites/p1_splits_manifests/src/_pit_unet_iso_train_9t.py --splits data/9t/results/splits/cv_splits_future_9t_v1.json --epochs 40
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import _split_core_lib_9t as sc  # noqa: E402
from _split_future_write_9t import split_file_for  # noqa: E402
from _split_sampler_leakage_9t import draw_windows, forbidden_polys, isolated_module, resolve_buffers  # noqa: E402
ek = sc.ek

P2_SRC = HERE.parents[2] / "p2_audit_set" / "src"


def fold_norm_stats(feat_path: Path, rc: np.ndarray, patch: int, read_px: int, n_ch: int):
    """Per-channel mean and sd over the given windows, NaN ignored. Each window is read at read_px x read_px."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.windows import Window
    s1 = np.zeros(n_ch); s2 = np.zeros(n_ch); n = np.zeros(n_ch)
    with rasterio.open(feat_path) as r:
        for r0, c0 in rc:
            a = r.read(window=Window(int(c0), int(r0), patch, patch), out_shape=(n_ch, read_px, read_px),
                       resampling=Resampling.nearest).astype(np.float64)
            ok = np.isfinite(a)
            if r.nodata is not None and np.isfinite(r.nodata):
                ok &= a != r.nodata
            a = np.where(ok, a, 0.0)
            s1 += a.sum((1, 2)); s2 += (a * a).sum((1, 2)); n += ok.sum((1, 2))
    mu = s1 / np.maximum(n, 1)
    sd = np.sqrt(np.maximum(s2 / np.maximum(n, 1) - mu * mu, 0))
    return mu.astype(np.float32), np.maximum(sd, 1e-6).astype(np.float32), n.astype(np.int64)


def guard_lists(audit_file: Path | None, roles: dict, buffer_m: float = 0.0) -> list[int]:
    """P2 guard. Raises if an audit block is in train, inner_val or held_out. Returns the audit ids to forbid."""
    if audit_file is None:
        return []
    sys.path.insert(0, str(P2_SRC))
    import _audit_guard_lib as ag
    audit = ag.load_audit(audit_file, task="pit")
    ag.assert_no_audit(roles["train"] + roles["inner_val"] + roles.get("held_out", []), audit,
                       label="isolated pit trainer lists")
    need = float(audit.attrs.get("header", {}).get("buffer_m", 0.0))
    if buffer_m < need:
        raise AssertionError(f"--buffer-m {buffer_m} is below the audit file's buffer {need} m")
    return sorted(audit["block_id"].astype(int).tolist())        # audit and buffer rows both forbidden


def build_fold(k, roles, man, blocks, feat, lbl, tf, mu_sd, patch, jitter, buffer_m, audit_ids, seed_base=100):
    from _dl import DEFAULT_CHANNELS  # noqa: F401
    Iso = isolated_module().IsolatedSampler
    tr, va = roles["train"], roles["inner_val"]
    pts = lambda ids: man.loc[man.block_id.isin(ids), ["centroid_x", "centroid_y"]].to_numpy()  # noqa: E731
    bb = lambda ids: np.array([g.bounds for g in blocks[blocks.block_id.astype(int).isin(ids)].geometry])  # noqa: E731
    mu, sd = mu_sd
    forbid_tr = forbidden_polys(blocks, roles["held_out"] + va + audit_ids, buffer_m)
    forbid_va = forbidden_polys(blocks, roles["held_out"] + tr + audit_ids, 0.0)
    tr_ds = Iso(feat_path=feat, lbl_path=lbl, policies=[("pit", pts(tr), jitter)], block_bounds=bb(tr),
                transform=tf, mu=mu, sd=sd, patch=patch, augment=True, seed=seed_base + k, forbid=forbid_tr)
    va_ds = Iso(feat_path=feat, lbl_path=lbl, policies=[("pit", pts(va), jitter)], block_bounds=bb(va),
                transform=tf, mu=mu, sd=sd, patch=patch, augment=False, seed=2 * seed_base + k, forbid=forbid_va)
    return tr_ds, va_ds, forbid_tr


def select_and_score(pit, floor, tf, crs, floors, rims, blocks, roles):
    """F1 and F2 cutoffs chosen on inner val, then held-out scored once at each. Historical scoring code."""
    from rasterio.features import rasterize
    val_ids = roles["inner_val"]; held_ids = roles["held_out"]
    foot = lambda ids: blocks[blocks.block_id.astype(int).isin(ids)].geometry.union_all()  # noqa: E731
    fv, fh = foot(val_ids), foot(held_ids)
    keep = rasterize([(fv.buffer(pit.SCORE_BUF_M), 1), (fh.buffer(pit.SCORE_BUF_M), 1)], out_shape=floor.shape,
                     transform=tf, fill=0, dtype="uint8").astype(bool)
    fs = np.where(keep, floor, 0.0).astype(np.float32)
    gv = floors[floors.block_id.isin(val_ids)]; gh = floors[floors.block_id.isin(held_ids)]
    rh = rims[rims.block_id.isin(held_ids)]
    val_by, held_by = {}, {}
    for t in pit.PROB_GRID:
        allp = pit.polygonize(fs, tf, crs, float(t))
        cen = allp.geometry.centroid if len(allp) else allp.geometry
        pv = allp[cen.within(fv)].reset_index(drop=True) if len(allp) else allp
        ph = allp[cen.within(fh)].reset_index(drop=True) if len(allp) else allp
        val_by[float(t)] = pit.match_scores(gv, pv)
        held_by[float(t)] = (pit.match_scores(gh, ph), pit.containment(rh, ph), len(ph))
    rows = []
    for obj in ("f1", "f2"):
        bt = max(val_by, key=lambda t: val_by[t][pit.SEL_TAU][obj])
        m, c, npred = held_by[bt]
        rows.append(dict(objective=obj, prob_threshold=bt, val_score=val_by[bt][pit.SEL_TAU][obj],
                         n_heldout=len(gh), n_pred_heldout=npred, recall_iou30=m[0.3]["recall"],
                         precision_iou30=m[0.3]["precision"], recall_iou50=m[0.5]["recall"],
                         containment=c[0], containment_hits=c[1], n_rims=len(rh)))
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="P1 S3 isolated pit U-Net CV on 9t")
    ap.add_argument("--splits", type=Path, required=True)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--only-folds", default="")
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--torch-seed", type=int, default=20261208, help="weights and loader shuffle, plus fold")
    ap.add_argument("--norm-windows", type=int, default=20_000)
    ap.add_argument("--norm-read-px", type=int, default=32, help="each norm window read at this size")
    ap.add_argument("--buffer-m", type=float, default=None,
                    help="explicit buffer. Default the derived pit buffer through ek.read_buffer('pit')")
    ap.add_argument("--buffer-json", type=Path, default=None, help="P1 S4 buffer JSON. Default ek.default_buffer_path()")
    ap.add_argument("--audit-file", type=Path, default=None, help="P2 audit_blocks_9t_v1.csv")
    ap.add_argument("--features", type=Path, default=None)
    ap.add_argument("--labels", type=Path, default=None)
    ap.add_argument("--manifest", type=Path, default=None)
    ap.add_argument("--blocks", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=None, help="default data/9t/models/pit/unet_iso_cv5/")
    ap.add_argument("--dry-run", action="store_true", help="build splits, samplers and norm on a sample. No training")
    ap.add_argument("--measure-epoch", action="store_true", help="S6. Time one epoch of fold 0")
    a = ap.parse_args(argv)
    buffer_src = "explicit --buffer-m" if a.buffer_m is not None else str(a.buffer_json or ek.default_buffer_path())
    a.buffer_m = resolve_buffers(["pit"], a.buffer_m, a.buffer_json)["pit"]
    print(f"buffer {a.buffer_m} m from {buffer_src}")

    import geopandas as gpd
    import rasterio
    pit = sc.trainer("pit")
    feat = a.features or Path(pit.FEATURES); lbl = a.labels or Path(pit.LABELS)
    blocks_p = a.blocks or Path(pit.BLOCKS); man_p = a.manifest or Path(pit.MANIFEST)
    for q in (a.splits, feat, lbl, blocks_p, man_p):
        if not Path(q).exists():
            raise SystemExit(f"input missing: {q}")
    split_sha = ek.sha256(a.splits)
    splits = split_file_for("pit", a.splits)
    man = sc.load_manifest("pit", man_p)
    blocks = gpd.read_file(blocks_p, layer="blocks")
    ek.assert_crs(blocks)
    with rasterio.open(feat) as r:
        ek.assert_crs(r)
        tf, crs, n_ch = r.transform, r.crs, r.count
    from _dl import DEFAULT_CHANNELS
    if n_ch != len(DEFAULT_CHANNELS):
        raise AssertionError(f"{feat} has {n_ch} bands, model expects {len(DEFAULT_CHANNELS)}")
    out = a.out_dir or (ek.path_for("models") / "pit" / "unet_iso_cv5")
    out.mkdir(parents=True, exist_ok=True)
    want = {int(x) for x in a.only_folds.split(",") if x.strip()} or set(range(a.folds))
    if a.measure_epoch:
        want, a.epochs = {0}, 1
    n_norm = min(a.norm_windows, 256) if a.dry_run else a.norm_windows
    cfg = {k: str(v) for k, v in vars(a).items()} | {"split_sha256": split_sha}
    run = ek.new_run("p1", "pit_iso_train" + ("_dry" if a.dry_run else ""), cfg,
                     why="S3 isolated pit trainer" + (" dry run" if a.dry_run else ""))
    summary, fold_rows = {"split_sha256": split_sha, "buffer_m": a.buffer_m, "buffer_source": buffer_src, "folds": {}}, []

    for k in sorted(want):
        roles = splits[k]
        problems = sc.check_roles({k: roles})
        if problems:
            raise AssertionError("; ".join(problems))
        audit_ids = guard_lists(a.audit_file, roles, a.buffer_m)
        fd = out / f"fold{k}"
        fd.mkdir(parents=True, exist_ok=True)
        unit = (np.zeros(n_ch, np.float32), np.ones(n_ch, np.float32))
        tr0, _, forbid_tr = build_fold(k, roles, man, blocks, feat, lbl, tf, unit, pit.PATCH, pit.JITTER_M,
                                       a.buffer_m, audit_ids)
        rc = draw_windows(tr0, n_norm, tr0.H, tr0.W, n_ch, seed=ek.child_seed(20261105, k))
        boxes = sc.window_boxes(rc[:, 0], rc[:, 1], pit.PATCH, tf)
        leaks, _ = sc.count_window_leaks(boxes, forbid_tr)
        if leaks:
            raise AssertionError(f"fold {k}: {leaks} normalisation windows touch forbidden ground")
        mu, sd, npx = fold_norm_stats(feat, rc, pit.PATCH, a.norm_read_px, n_ch)
        npz = fd / f"norm_stats_fold{k}.npz"
        np.savez(npz, mu=mu, sd=sd, n_px=npx, r0=rc[:, 0], c0=rc[:, 1], patch=pit.PATCH, fold=k,
                 split_sha256=split_sha, channels=np.array(DEFAULT_CHANNELS))
        tr_ds, va_ds, _ = build_fold(k, roles, man, blocks, feat, lbl, tf, (mu, sd), pit.PATCH, pit.JITTER_M,
                                     a.buffer_m, audit_ids)
        summary["folds"][str(k)] = {"n_train_blocks": len(roles["train"]), "n_val_blocks": len(roles["inner_val"]),
                                    "n_held_blocks": len(roles["held_out"]), "norm_windows": int(len(rc)),
                                    "norm_mu": mu.round(5).tolist(), "draw_failures": draw_windows.last_failures}
        print(f"fold {k}: train {len(roles['train'])} / val {len(roles['inner_val'])} / held "
              f"{len(roles['held_out'])} blocks, norm on {len(rc)} windows, mu {np.round(mu, 3).tolist()}")
        if a.dry_run:
            xb, yb = tr_ds[0]
            xv, yv = va_ds[0]
            assert tuple(xb.shape) == (n_ch, pit.PATCH, pit.PATCH) and tuple(xv.shape) == tuple(xb.shape)
            continue

        import torch
        from torch.utils.data import DataLoader
        from _dl import UNet, FocalCE, train_loop, predict_full_tile
        torch.manual_seed(a.torch_seed + k)
        model = UNet(in_ch=n_ch, n_classes=pit.N_CLASSES, base=32)
        t0 = time.time()
        train_loop(model=model,
                   train_loader=DataLoader(tr_ds, batch_size=a.batch, shuffle=True, num_workers=a.workers, pin_memory=True),
                   val_loader=DataLoader(va_ds, batch_size=a.batch, shuffle=False, num_workers=a.workers, pin_memory=True),
                   loss_fn=FocalCE(alpha=pit.FOCAL_ALPHA, gamma=pit.FOCAL_GAMMA), epochs=a.epochs, lr=a.lr,
                   n_classes=pit.N_CLASSES, out_dir=fd,
                   checkpoint_extra={"mu": mu, "sd": sd, "fold": k, "channels": list(DEFAULT_CHANNELS),
                                     "patch": pit.PATCH, "held_out_blocks": roles["held_out"],
                                     "inner_val_blocks": roles["inner_val"], "train_blocks": roles["train"],
                                     "split_sha256": split_sha, "norm_stats": str(npz), "buffer_m": a.buffer_m},
                   score=lambda iou: float(np.nanmean(iou[1:])), extra_iou_names=("bg", "floor", "wall"))
        if a.measure_epoch:
            sec = time.time() - t0
            est = {"epoch_seconds_fold0": sec, "epochs_planned": 40, "folds": a.folds,
                   "gpu_hours_estimate": sec * 40 * a.folds / 3600,
                   "note": "first epoch includes warm-up. Backlog says epoch time was under-reported 1.8 times."}
            (out / "pit_iso_epoch_time_9t.json").write_text(json.dumps(est, indent=2), encoding="utf-8")
            print(json.dumps(est, indent=2))
            break
        ck = torch.load(fd / "best.pt", map_location="cpu", weights_only=False)
        model.load_state_dict(ck["model"] if "model" in ck else ck["state_dict"])
        prob, _, prof = predict_full_tile(model, feat, mu, sd, patch=pit.PATCH, overlap=pit.OVERLAP,
                                          n_classes=pit.N_CLASSES, batch=a.batch)
        floor = prob[1].astype(np.float32)
        del prob
        ptif = fd / f"pit_prob_floor_isofold{k}_9t_05.tif"
        with rasterio.open(ptif, "w", driver="GTiff", height=floor.shape[0], width=floor.shape[1], count=1,
                           dtype="float32", crs=prof["crs"], transform=prof["transform"], nodata=-1.0,
                           compress="deflate", predictor=2, tiled=True, BIGTIFF="YES") as d:
            d.write(floor, 1)
        from _common import read_layer
        idc = man.dropna(subset=["block_id"])[["pit_inside_id", "block_id"]].astype({"block_id": int})
        fl = read_layer(pit.ANN_GPKG, "pit_inside").to_crs(crs)[["pit_inside_id", "geometry"]]
        fl = fl.dissolve(by="pit_inside_id").reset_index().merge(idc, on="pit_inside_id")
        rm = read_layer(pit.ANN_GPKG, "pit_full").to_crs(crs)[["pit_inside_id", "geometry"]]
        rm = rm.dissolve(by="pit_inside_id").reset_index().merge(idc, on="pit_inside_id")
        for row in select_and_score(pit, floor, tf, crs, fl, rm, blocks, roles):
            fold_rows.append({"fold": k, **row})
        pd.DataFrame(fold_rows).to_csv(out / "pit_iso_cv5_per_fold_9t.csv", index=False)

    if not a.dry_run and not a.measure_epoch and want == set(range(a.folds)):
        mosaic = None
        for k in range(a.folds):
            with rasterio.open(out / f"fold{k}" / f"pit_prob_floor_isofold{k}_9t_05.tif") as r:
                p = r.read(1); prof = r.profile
            if mosaic is None:
                mosaic = np.full(p.shape, -1.0, np.float32)
            from rasterio.features import rasterize
            hm = rasterize([(g, 1) for g in blocks[blocks.block_id.astype(int).isin(splits[k]["held_out"])].geometry],
                           out_shape=p.shape, transform=prof["transform"], fill=0, dtype="uint8").astype(bool)
            mosaic[hm] = p[hm]
        prof.update(nodata=-1.0)
        with rasterio.open(out / "pit_prob_floor_outoffold_iso_9t_05.tif", "w", **prof) as d:
            d.write(mosaic, 1)
    js = run / "pit_iso_summary.json"
    js.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    ek.write_provenance(run, inputs=[a.splits, man_p, blocks_p], outputs=[js] + sorted(out.glob("fold*/norm_stats_fold*.npz")),
                        params=cfg, seeds={"norm_draw": "child_seed(20261105, fold)", "sampler": "100 + fold"})
    print(f"{'dry run done' if a.dry_run else 'done'}. outputs in {out}\nrun record {run}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### E3. Pad trainer, leak-free windows (own folds, global normalisation)
`notebooks/wellsight_v2/s3_train/_pad_unet_iso_cv5.py` (537 lines, sha1 9e9cdcc8ff)

```python
"""5-fold cross-validation of the pad U-Net on 9t, with whole-window block isolation (2026-10-27).

WHY THIS COPY EXISTS
--------------------
The audit of 2026-10-26 (nisar/docs/iterations/nisar_methodology_audit_20261026.md, finding 3) showed that the original
`_pad_unet_cv5.py` chooses a training patch centre inside a training block but reads the whole 384 px window. The
window can reach into a held-out block, so the model can train on held-out pixels and labels. Simulated exposure
was 18% to 22% of background draws per fold.

This copy keeps everything else identical (same folds, seed, architecture, loss, channels, 40 epochs) and changes one
thing. A training patch is accepted only if its entire window lies outside every held-out block. Inner-validation
patches avoid the held-out blocks, and training patches also avoid the inner-validation blocks. A pad near a
held-out block is therefore sampled less often. The sampler redraws up to 300 times per patch.

Output goes to data/9t/models/pad/unet_cv5_iso/ so the original probability rasters stay for comparison.
The original docstring follows.

---
5-fold cross-validation of the pad (pad) U-Net on 9t.

WHY
---
Direct companion to `pits/_pit_unet_cv5.py`. Every pad number we quote rests on
93 test pads from ONE split. That is small enough that a 3-point difference is
noise, and it invites the fair objection that the split was lucky. This trains
five models, each holding out a different fifth of the tile, so:

  * ALL 650 in-tile hand-drawn pads get scored, each by a model that never saw it
  * the spread across folds says whether a number is stable or noise

No new annotation. No change to the architecture, loss, channels or schedule.
Parameters are copied verbatim from `_pad_unet.py` (patch 384, jitter 40 m,
2 classes, focal alpha 0.15/0.85) so this measures the split, not a new model.

DESIGN
------
Split by BLOCK, never by pad. Training patches are 384 px (192 m) with 40 m
jitter, so a patch centred on a training pad can physically overlap a
neighbouring held-out pad. The block is the unit.

Folds are balanced on PAD COUNT, not block count. Same greedy-deficit assignment
and same seed as the pit CV, so the two runs are argued the same way.

Per fold k:
  held-out  = fold k blocks                          (~20% of pads)
  inner val = 20% of the remaining blocks            (~16% of pads)
  train     = the rest                               (~64% of pads)
The held-out fold NEVER influences its own threshold or its own best epoch.

THRESHOLD SELECTION -- BOTH OBJECTIVES, DECLARED UP FRONT
---------------------------------------------------------
Selected on the inner val split, twice:
  F1  weights recall and precision equally
  F2  weights recall 4x precision -- a missed pad costs more than a false alarm
Both are frozen and scored once on the held-out fold. Reporting both, chosen
before seeing any held-out data, is the opposite of cherry-picking.

Also reported, threshold-free: the FULL recovery curve over probability
thresholds, per fold.

SCORING
-------
  recall@IoU     predicted pad vs annotated pad (`pad` layer), greedy 1:1
  locate         annotated pad containing >=1 predicted centroid -- LOCATING a
                 pad, not delineating it. This is the pad analogue of the pit
                 rim-containment metric. Pads have no inside/outside pair, so
                 the pad polygon itself is the target.
  precision      predictions restricted to the held-out fold's block footprint

Ground truth is hand-drawn annotation only. No state well coordinate is used.

KNOWN LIMITATION, STATED NOT HIDDEN
------------------------------------
Channel normalisation stats (`feature_stats.json`) are computed once over the
original train blocks and reused for every fold, leaking 14 global numbers into
each. Same disclosure as the pit CV.

Every fold is still 9t -- one landscape, one survey, one canopy condition. This
measures whether our number is STABLE. It does not measure whether it TRANSFERS.

Run:
  python notebooks/wellsight_v2/s3_train/_pad_unet_iso_cv5.py --folds 5 --epochs 40
  python notebooks/wellsight_v2/s3_train/_pad_unet_iso_cv5.py --only-folds 3,4
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import torch
from rasterio.features import rasterize as _rasterize, shapes
from rasterio.windows import Window
from affine import Affine
from scipy import ndimage as ndi
from shapely.geometry import shape
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import DERIV_9T, path_for, read_layer, normalize_ids
from _dl import (DEFAULT_CHANNELS, CenteredPatchSampler, FocalCE, UNet, normalize, random_d4,
                 load_stats, predict_full_tile, train_loop)

ROOT = Path(__file__).resolve().parents[3]
ANN_GPKG = path_for("truth") / "annotations_proj.gpkg"
FEATURES = DERIV_9T / "features_pit_9t_05.tif"
LABELS = DERIV_9T / "labels_pad_9t_05.tif"
STATS = DERIV_9T / "feature_stats.json"
BLOCKS = DERIV_9T / "pad_blocks_9t.gpkg"
MANIFEST = DERIV_9T / "pad_dataset_manifest.csv"
OUTDIR = path_for("models") / "pad" / "unet_cv5_iso"
OUTDIR.mkdir(parents=True, exist_ok=True)

# Every constant below that differs from `_pit_unet_cv5.py` differs because a
# pad is a large, flat, man-made platform and a pit is a small depression:
#   PATCH/OVERLAP  bigger, so a whole pad plus its surroundings fits in one view
#   N_CLASSES      2, because a pad has no floor/wall pair to separate
#   FOCAL_ALPHA    less lopsided, because pads cover far more pixels than pits
#   MIN_AREA_M2    100, since the smallest thing that could be a pad is 260 m2
#   SCORE_BUF_M    80, still comfortably wider than the object being scored
# The seed is deliberately the SAME as the pit CV so both are argued alike.
CRS = "EPSG:6346"
PATCH = 384                        # pads are bigger than pits -> more context
OVERLAP = 96
N_CLASSES = 2                      # bg, pad
JITTER_M = 40.0
FOCAL_ALPHA = (0.15, 0.85)
FOCAL_GAMMA = 2.0
MIN_AREA_M2 = 100.0                # smallest annotated pad is 260 m2
INNER_VAL_FRAC = 0.20
CV_SEED = 20260727                 # same seed as the pit CV
PROB_GRID = np.round(np.arange(0.10, 0.86, 0.05), 2)
REPORT_TAUS = (0.3, 0.5)
SEL_TAU = 0.3                      # IoU at which thresholds are selected
SCORE_BUF_M = 80.0                 # buffer on the scored footprint, >> a pad


class IsolatedSampler(CenteredPatchSampler):
    """CenteredPatchSampler that redraws until the whole window clears every forbidden polygon."""

    F = 8     # coarse cell, in pixels, for the integral-image test (conservative: any touched cell blocks)

    def __init__(self, *a, forbid, **k):
        super().__init__(*a, **k)
        with rasterio.open(self.feat_path) as r:
            self.H, self.W = r.height, r.width
        t = self.transform * Affine.scale(self.F)
        m = _rasterize([(g, 1) for g in forbid], out_shape=((self.H + self.F - 1) // self.F, (self.W + self.F - 1) // self.F),
                       transform=t, fill=0, dtype="uint8", all_touched=True)
        self.ii = np.pad(m.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))

    def _clear(self, r0, c0):
        f = self.F
        a, b = r0 // f, c0 // f
        a2, b2 = (r0 + self.patch - 1) // f + 1, (c0 + self.patch - 1) // f + 1
        return self.ii[a2, b2] - self.ii[a, b2] - self.ii[a2, b] + self.ii[a, b] == 0

    def __getitem__(self, idx):
        self._open()
        for _ in range(300):
            cx, cy = self._pick_center(idx)
            row, col = self._world_to_rowcol(cx, cy)
            r0 = int(np.clip(row - self.patch // 2, 0, self.H - self.patch))
            c0 = int(np.clip(col - self.patch // 2, 0, self.W - self.patch))
            if self._clear(r0, c0):
                break
        else:
            raise RuntimeError("no isolated window found in 300 draws")
        win = Window(c0, r0, self.patch, self.patch)
        feat = normalize(self._feat.read(window=win).astype(np.float32), self.mu, self.sd)
        lbl = self._lbl.read(1, window=win).astype(np.int64)
        if self.augment:
            feat, lbl = random_d4(feat, lbl, self._rng)
        return torch.from_numpy(feat), torch.from_numpy(lbl)


def assign_folds(blocks_n: pd.DataFrame, k: int, seed: int) -> dict[int, int]:
    """Greedy-deficit assignment of blocks to k folds, balanced on pad count."""
    shuffled = blocks_n.sample(frac=1, random_state=seed).values
    total = int(shuffled[:, 1].sum())
    quota = [total / k] * k
    got = [0] * k
    out = {}
    for bid, n in shuffled:
        f = int(np.argmax([quota[i] - got[i] for i in range(k)]))
        out[int(bid)] = f
        got[f] += int(n)
    return out


def polygonize(prob, transform, crs, thr, min_area=MIN_AREA_M2):
    mask = prob >= thr
    if not mask.any():
        return gpd.GeoDataFrame({"score": []}, geometry=[], crs=crs)
    lbl, n = ndi.label(mask)
    means = ndi.mean(prob, labels=lbl, index=np.arange(1, n + 1))
    rows = []
    for geom, val in shapes(lbl.astype(np.int32), mask=mask, transform=transform):
        i = int(val)
        if i < 1:
            continue
        g = shape(geom)
        if g.area < min_area:
            continue
        rows.append({"score": float(means[i - 1]), "geometry": g})
    return (gpd.GeoDataFrame(rows, crs=crs) if rows
            else gpd.GeoDataFrame({"score": []}, geometry=[], crs=crs))


def match_scores(gt, pred, taus=REPORT_TAUS):
    """Greedy 1:1 IoU matching. Returns {tau: dict(tp, recall, precision, f1)}."""
    n_gt, n_pred = len(gt), len(pred)
    pairs = []
    if n_gt and n_pred:
        sidx = pred.sindex
        sc = pred["score"].to_numpy()
        for gi, r in enumerate(gt.itertuples()):
            g = r.geometry
            for pj in sidx.intersection(g.bounds):
                p = pred.geometry.iloc[pj]
                inter = g.intersection(p).area
                if inter <= 0:
                    continue
                u = g.area + p.area - inter
                if u > 0:
                    pairs.append((gi, int(pj), inter / u, float(sc[pj])))
    res = {}
    for t in taus:
        ug, up, tp = set(), set(), 0
        for gi, pj, iou, s in sorted((p for p in pairs if p[2] >= t),
                                     key=lambda p: -p[3]):
            if gi in ug or pj in up:
                continue
            ug.add(gi); up.add(pj); tp += 1
        rec = tp / n_gt if n_gt else 0.0
        pre = tp / n_pred if n_pred else 0.0
        res[t] = dict(tp=tp, n_gt=n_gt, n_pred=n_pred, recall=rec,
                      precision=pre,
                      f1=2 * pre * rec / (pre + rec) if (pre + rec) else 0.0,
                      f2=5 * pre * rec / (4 * pre + rec) if (4 * pre + rec) else 0.0)
    return res


def locate_rate(gt, pred):
    """Fraction of annotated pads holding at least one prediction centroid.

    The pad analogue of the pit rim-containment metric, and it answers the same
    question: did the model FIND this thing, never mind whether it traced the
    outline the way a human would.

    A pit has an inside/outside pair -- floor to segment, rim to be contained by.
    A pad has no such pair, so the pad polygon itself is both the segmentation
    target and the container.
    """
    if not len(gt) or not len(pred):
        return 0.0, 0
    hits = 0
    sidx = pred.sindex
    cents = pred.geometry.centroid
    for r in gt.itertuples():
        for pj in sidx.intersection(r.geometry.bounds):
            if r.geometry.contains(cents.iloc[pj]):
                hits += 1
                break
    return hits / len(gt), hits


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch", type=int, default=8)   # patch 384 -> smaller batch
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--only-folds", type=str, default="",
                    help="comma list, e.g. '4'. Default: all folds.")
    args = ap.parse_args()
    K = args.folds
    want = ({int(x) for x in args.only_folds.split(",") if x.strip() != ""}
            if args.only_folds else set(range(K)))

    print(f"== pad U-Net {K}-fold cross-validation on 9t ==\n")

    man = normalize_ids(pd.read_csv(MANIFEST))
    blocks = gpd.read_file(BLOCKS, layer="blocks").to_crs(CRS)
    n_per = man.groupby("block_id").size().rename("n_pads").reset_index()
    fold_of = assign_folds(n_per[["block_id", "n_pads"]], K, CV_SEED)
    man["fold"] = man.block_id.map(fold_of)
    blocks["fold"] = blocks.block_id.map(fold_of)

    print(f"  {len(man)} pads across {man.block_id.nunique()} pad-bearing blocks")
    for f in range(K):
        sub = man[man.fold == f]
        print(f"    fold {f}: {sub.block_id.nunique():3d} blocks  {len(sub):4d} pads")
    print()

    # Ground truth is ONE layer here, unlike the pit CV's floor/rim pair.
    # dissolve() collapses a pad drawn in several pieces into a single row, so a
    # multi-part annotation cannot be counted as several pads.
    pads = read_layer(ANN_GPKG, "pad").to_crs(CRS)
    pads = pads[["pad_id", "geometry"]].dissolve(by="pad_id").reset_index()
    pads = pads.merge(man[["pad_id", "fold"]], on="pad_id", how="inner")
    print(f"  {len(pads)} annotated pad polygons matched to the manifest\n")

    mu, sd = load_stats(STATS, DEFAULT_CHANNELS)
    with rasterio.open(FEATURES) as r:
        tf = r.transform
        rcrs = r.crs

    t_start = time.time()

    fold_csv = OUTDIR / "pad_cv5_per_fold_9t.csv"
    curve_csv = OUTDIR / "pad_cv5_recovery_curve_9t.csv"

    def _carry(path):
        if not path.exists():
            return []
        old = pd.read_csv(path)
        return old[~old.fold.isin(want)].to_dict("records")

    fold_rows, curve_rows = _carry(fold_csv), _carry(curve_csv)
    if fold_rows or curve_rows:
        print(f"  carried forward {len(fold_rows)} fold rows / "
              f"{len(curve_rows)} curve rows from previous run\n")

    def flush():
        if fold_rows:
            pd.DataFrame(fold_rows).sort_values(["fold", "objective"]).to_csv(
                fold_csv, index=False)
        if curve_rows:
            pd.DataFrame(curve_rows).sort_values(["fold", "prob_threshold"]).to_csv(
                curve_csv, index=False)

    for k in range(K):
        if k not in want:
            continue
        print(f"{'='*70}\nFOLD {k}\n{'='*70}")
        fd = OUTDIR / f"fold{k}"
        fd.mkdir(parents=True, exist_ok=True)
        prob_tif = fd / f"pad_prob_cvfold{k}_9t_05.tif"

        held_blocks = sorted(man.loc[man.fold == k, "block_id"].unique())
        rest = sorted(set(man.block_id.unique()) - set(held_blocks))
        # Seed per fold, not once before the loop. A single shared RNG makes the
        # inner-val draw depend on how many folds ran before it in the process,
        # so --only-folds silently gives a different split than a full run.
        rng = np.random.default_rng(CV_SEED + 1000 * k)
        rest_shuf = list(rng.permutation(rest))
        n_val = max(1, int(round(INNER_VAL_FRAC * len(rest_shuf))))
        val_blocks = sorted(rest_shuf[:n_val])
        tr_blocks = sorted(rest_shuf[n_val:])

        def pads_in(bids):
            return man.loc[man.block_id.isin(bids),
                           ["centroid_x", "centroid_y"]].to_numpy()

        def bounds_of(bids):
            return np.array([g.bounds for g in
                             blocks.loc[blocks.block_id.isin(bids)].geometry])

        tr_pads, va_pads = pads_in(tr_blocks), pads_in(val_blocks)
        print(f"  train {len(tr_pads)} pads / {len(tr_blocks)} blocks   "
              f"inner-val {len(va_pads)} / {len(val_blocks)}   "
              f"HELD-OUT {int((man.fold == k).sum())} / {len(held_blocks)}")

        polys = lambda bids: list(blocks.loc[blocks.block_id.isin(bids)].geometry)  # noqa: E731
        tr_ds = IsolatedSampler(
            feat_path=FEATURES, lbl_path=LABELS,
            policies=[("pad", tr_pads, JITTER_M)], block_bounds=bounds_of(tr_blocks),
            transform=tf, mu=mu, sd=sd, patch=PATCH, augment=True, seed=100 + k,
            forbid=polys(held_blocks) + polys(val_blocks))
        va_ds = IsolatedSampler(
            feat_path=FEATURES, lbl_path=LABELS,
            policies=[("pad", va_pads, JITTER_M)], block_bounds=bounds_of(val_blocks),
            transform=tf, mu=mu, sd=sd, patch=PATCH, augment=False, seed=200 + k,
            forbid=polys(held_blocks))

        # Resumable, but ONLY from a checkpoint whose fold ran the full schedule.
        # A run killed mid-fold leaves a best.pt from a partial schedule. Reusing
        # it would silently give this fold fewer epochs than its siblings, which
        # breaks the one thing cross-validation is for -- folds that differ only
        # in which blocks are held out. train_log.csv is the completion record.
        model = UNet(in_ch=len(DEFAULT_CHANNELS), n_classes=N_CLASSES, base=32)
        tlog = fd / "train_log.csv"
        n_done = len(pd.read_csv(tlog)) if tlog.exists() else 0
        if (fd / "best.pt").exists() and n_done >= args.epochs:
            print(f"  reusing existing checkpoint {fd / 'best.pt'} "
                  f"({n_done} epochs)")
        else:
            if (fd / "best.pt").exists():
                print(f"  DISCARDING partial checkpoint in {fd.name}: "
                      f"{n_done}/{args.epochs} epochs -- retraining from scratch")
            train_loop(
                model=model,
                train_loader=DataLoader(tr_ds, batch_size=args.batch, shuffle=True,
                                        num_workers=args.workers, pin_memory=True),
                val_loader=DataLoader(va_ds, batch_size=args.batch, shuffle=False,
                                      num_workers=args.workers, pin_memory=True),
                loss_fn=FocalCE(alpha=FOCAL_ALPHA, gamma=FOCAL_GAMMA),
                epochs=args.epochs, lr=args.lr, n_classes=N_CLASSES, out_dir=fd,
                checkpoint_extra={"mu": mu, "sd": sd, "fold": k,
                                  "channels": list(DEFAULT_CHANNELS), "patch": PATCH,
                                  "held_out_blocks": held_blocks},
                score=lambda iou: float(iou[1]),
                extra_iou_names=("bg", "pad"))

        if prob_tif.exists():
            print(f"  reusing existing probability raster {prob_tif}")
            with rasterio.open(prob_tif) as r:
                pad_prob = r.read(1).astype(np.float32)
        else:
            ck = torch.load(fd / "best.pt", map_location="cpu", weights_only=False)
            model.load_state_dict(ck["model"] if "model" in ck else ck["state_dict"])
            prob, _, prof = predict_full_tile(model, FEATURES, mu, sd, patch=PATCH,
                                              overlap=OVERLAP, n_classes=N_CLASSES,
                                              batch=args.batch)
            pad_prob = prob[1].astype(np.float32)
            del prob
            with rasterio.open(prob_tif, "w",
                               driver="GTiff", height=pad_prob.shape[0],
                               width=pad_prob.shape[1], count=1, dtype="float32",
                               crs=prof["crs"], transform=prof["transform"],
                               nodata=-1.0, compress="deflate", predictor=2,
                               tiled=True, BIGTIFF="YES") as d:
                d.write(pad_prob, 1)

        gt_val = pads[pads.pad_id.isin(man.loc[man.block_id.isin(val_blocks),
                                                "pad_id"])]
        gt_held = pads[pads.fold == k]
        foot_val = blocks.loc[blocks.block_id.isin(val_blocks)].geometry.union_all()
        foot_held = blocks.loc[blocks.block_id.isin(held_blocks)].geometry.union_all()

        # The model predicts over the WHOLE tile, but only two footprints are
        # ever scored: inner val and this fold's held-out blocks. Zero everything
        # else before polygonizing -- otherwise most of the polygonize cost goes
        # on blobs no metric will read. Buffered well past a pad's size so a
        # scored object is never clipped in half by the footprint edge. This is
        # a speedup only; it changes no scored number.
        keep = _rasterize(
            [(g, 1) for g in
             [foot_val.buffer(SCORE_BUF_M), foot_held.buffer(SCORE_BUF_M)]],
            out_shape=pad_prob.shape, transform=tf, fill=0, dtype="uint8").astype(bool)
        pad_scored = np.where(keep, pad_prob, 0.0).astype(np.float32)
        print(f"  scoring mask covers {100*keep.mean():.1f}% of tile")

        val_by_thr, held_by_thr = {}, {}
        for pt in PROB_GRID:
            t0 = time.time()
            allp = polygonize(pad_scored, tf, rcrs, float(pt))
            if len(allp):
                cen = allp.geometry.centroid
                val_by_thr[float(pt)] = match_scores(
                    gt_val, allp[cen.within(foot_val)].reset_index(drop=True))
                hp = allp[cen.within(foot_held)].reset_index(drop=True)
            else:
                val_by_thr[float(pt)] = match_scores(gt_val, allp)
                hp = allp
            held_by_thr[float(pt)] = (match_scores(gt_held, hp),
                                      locate_rate(gt_held, hp), len(hp))
            m, c, npred = held_by_thr[float(pt)]
            print(f"    thr {pt:.2f}: {len(allp):5d} poly in mask, "
                  f"{npred:4d} in held-out, recall@0.3 {m[0.3]['recall']:.3f} "
                  f"({time.time()-t0:.0f}s)")
            curve_rows.append(dict(
                fold=k, prob_threshold=float(pt), n_pred_heldout=npred,
                n_heldout=len(gt_held),
                recall_iou30=m[0.3]["recall"], precision_iou30=m[0.3]["precision"],
                f1_iou30=m[0.3]["f1"], recall_iou50=m[0.5]["recall"],
                locate=c[0], locate_hits=c[1]))

        for obj in ("f1", "f2"):
            best_pt = max(val_by_thr, key=lambda t: val_by_thr[t][SEL_TAU][obj])
            m, c, npred = held_by_thr[best_pt]
            fold_rows.append(dict(
                fold=k, objective=obj, prob_threshold=best_pt,
                val_score=val_by_thr[best_pt][SEL_TAU][obj],
                n_heldout=len(gt_held), n_pred_heldout=npred,
                recall_iou30=m[0.3]["recall"], precision_iou30=m[0.3]["precision"],
                f1_iou30=m[0.3]["f1"], recall_iou50=m[0.5]["recall"],
                locate=c[0], locate_hits=c[1]))
            print(f"  [{obj.upper()}-selected thr {best_pt:.2f}]  held-out "
                  f"recall@0.3 {m[0.3]['recall']:.3f}  P {m[0.3]['precision']:.3f}"
                  f"  recall@0.5 {m[0.5]['recall']:.3f}  locate "
                  f"{c[0]:.3f} ({c[1]}/{len(gt_held)})")

        flush()
        print(f"  flushed results through fold {k} -> {fold_csv.name}")

        del model, pad_prob, pad_scored, keep
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        print(f"  fold {k} done, {(time.time()-t_start)/60:.1f} min elapsed\n")

    fdf = pd.DataFrame(fold_rows)
    flush()
    man[["pad_id", "block_id", "fold"]].to_csv(
        OUTDIR / "pad_cv5_fold_assignment_9t.csv", index=False)

    if fdf.empty:
        print("\n  no fold rows -- nothing to pool (dry check?)")
        return 0

    print(f"\n{'='*70}\nPOOLED RESULT ({K} folds, all {len(man)} pads scored once "
          f"by a model that never saw them)\n{'='*70}")
    for obj in ("f1", "f2"):
        g = fdf[fdf.objective == obj]
        tot_gt = g.n_heldout.sum()
        pooled_r = (g.recall_iou30 * g.n_heldout).sum() / tot_gt
        pooled_l = (g.locate * g.n_heldout).sum() / tot_gt
        pooled_p = (g.precision_iou30 * g.n_pred_heldout).sum() / g.n_pred_heldout.sum()
        print(f"\n  threshold selected on inner val by {obj.upper()}:")
        print(f"    prob thresholds chosen: {sorted(g.prob_threshold.tolist())}")
        print(f"    recall @ IoU 0.3   {pooled_r:.3f}   "
              f"per-fold {g.recall_iou30.min():.3f}-{g.recall_iou30.max():.3f}  "
              f"(sd {g.recall_iou30.std():.3f})")
        print(f"    precision @ IoU 0.3 {pooled_p:.3f}   "
              f"per-fold {g.precision_iou30.min():.3f}-{g.precision_iou30.max():.3f}")
        print(f"    recall @ IoU 0.5   {(g.recall_iou50*g.n_heldout).sum()/tot_gt:.3f}   "
              f"per-fold {g.recall_iou50.min():.3f}-{g.recall_iou50.max():.3f}")
        print(f"    locate             {pooled_l:.3f}   "
              f"per-fold {g.locate.min():.3f}-{g.locate.max():.3f}  "
              f"({int(g.locate_hits.sum())}/{int(tot_gt)} pads)")

    print(f"\n  wrote {fold_csv}")
    print(f"  wrote {curve_csv}")
    print(f"  wrote {OUTDIR / 'pad_cv5_fold_assignment_9t.csv'}")
    print(f"  total {(time.time()-t_start)/60:.1f} min")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### F. Inference on a new tile (rebuilds the 7-channel stack)
`notebooks/wellsight_v2/s4_infer/_predict_on_tile.py` (234 lines, sha1 319c4bf70b)

```python
"""Run trained pit / road / pad U-Nets on a tile suffix's derivative stack.

Generalisation of ``_predict_on_mkf.py``: given a ``--suffix`` (e.g.
``mck_e1423n2238_05``), discovers the 7 channel rasters from the standard
WellSight naming convention, stacks them, and runs all three trained models.

Channel resolution: if the suffix ends in ``_05`` we look for ``roughness_11``
(matches the 0.5 m training); otherwise we fall back to ``roughness_5``
(closest physical kernel at 1 m).

CLI:
  python notebooks/wellsight/build/_predict_on_tile.py --suffix mck_e1423n2238_05

Outputs land under data/derivatives/inference_<suffix>/:
    features_<sfx>.tif          reusable 7-band feature stack
    pit_argmax_<sfx>.tif        uint8: 0=bg 1=floor 2=wall
    pit_prob_floor_<sfx>.tif    float32 prob of class 1
    pit_prob_wall_<sfx>.tif     float32 prob of class 2
    road_argmax_<sfx>.tif       uint8: 0=bg 1=road
    road_prob_<sfx>.tif         float32
    pad_argmax_<sfx>.tif       uint8: 0=bg 1=pad
    pad_prob_<sfx>.tif         float32
    overlay_<sfx>.png           4-panel hillshade + predictions composite
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import rasterio
import torch
from matplotlib.colors import ListedColormap

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import DERIV, make_profile, write_tif, path_for
from _dl import DEVICE, UNet, predict_full_tile

# Channel order MUST match what was saved in best.pt['channels'].
#
# This is the single easiest thing to get wrong in the whole pipeline, and it
# fails SILENTLY. The model takes a 7-band array; nothing checks that band 3 is
# the slope it was trained on rather than tpi. Swap two and inference still
# runs, still writes a plausible-looking probability raster, and is nonsense.
# best.pt records the order it was trained with -- trust that, not this tuple.
TRAINING_CHANNELS = (
    "lrm_25", "lrm_5", "slope", "tpi_05",
    "openness_pos", "openness_neg", "roughness_11",
)

# Per-task config: name, ckpt subdir, n_classes, patch, overlap.
TASKS = [
    ("pit",  "pit_unet_v2", 3, 256, 64),
    ("road", "road_unet",   2, 256, 64),
    ("pad", "pad_unet",   2, 384, 96),
]


def find_channel_files(sfx: str) -> list[tuple[str, Path]]:
    """Resolve the 7 training-channel files for a tile suffix.

    Tries the new layout first
    (``data/derivatives/<sfx>/<channel>_<sfx>.tif``), then falls back to the
    legacy flat layout (``data/derivatives/<channel>_<sfx>.tif``).
    """
    # 0.5 m derivatives use roughness_11; 1 m derivatives use roughness_5.
    rough_band = "roughness_11" if sfx.endswith("_05") else "roughness_5"
    files: list[tuple[str, Path]] = []
    for name in TRAINING_CHANNELS:
        on_disk = rough_band if name == "roughness_11" else name
        candidates = [
            path_for("derived") / sfx / "derived" / f"{on_disk}_{sfx}.tif",   # new layout (subdir + descriptive name)
            path_for("derived") / sfx / "derived" / f"{on_disk}_{sfx}.tif",
        ]
        for p in candidates:
            if p.exists():
                files.append((name, p))
                break
        else:
            raise FileNotFoundError(
                f"channel {name} missing: tried {candidates[0]} and {candidates[1]}"
            )
    return files


def stack_features(sfx: str, out_path: Path) -> Path:
    """Seven separate channel rasters -> one 7-band float32 stack.

    The model wants all seven bands for the same window at once, so reading
    seven files per patch would be seven seeks per patch. Building the stack
    once costs disk and saves that on every patch of every task.

    Nodata is converted to NaN on the way in: each channel may declare a
    different nodata value, and a raw -9999 fed through normalisation becomes an
    enormous finite input rather than something the model can ignore.
    """
    if out_path.exists():
        print(f"reusing existing {out_path.name}")
        return out_path
    channels = find_channel_files(sfx)
    with rasterio.open(channels[0][1]) as r0:
        H, W = r0.height, r0.width
        transform = r0.transform
        crs = r0.crs
    profile = make_profile(
        width=W, height=H, transform=transform, crs=crs,
        dtype="float32", nodata=np.nan,
        count=len(channels), bigtiff=True,
    )
    print(f"stacking {len(channels)} bands -> {out_path.name}  ({W}x{H})")
    with rasterio.open(out_path, "w", **profile) as dst:
        for i, (name, path) in enumerate(channels, start=1):
            with rasterio.open(path) as r:
                arr = r.read(1).astype(np.float32)
                if r.nodata is not None:
                    arr = np.where(arr == r.nodata, np.nan, arr)
            dst.write(arr, i)
            dst.set_band_description(i, name)
            finite = np.isfinite(arr).sum() / arr.size * 100
            print(f"  band {i} {name:14s}  finite={finite:.1f}%  "
                  f"range={np.nanmin(arr):+.3f}..{np.nanmax(arr):+.3f}")
    return out_path


def infer_one(name: str, ckpt: Path, n_classes: int, patch: int, overlap: int,
              features: Path, out_dir: Path, sfx: str) -> np.ndarray:
    """Load one checkpoint and run it across the whole tile.

    mu and sd come OUT OF THE CHECKPOINT, not off disk. That is deliberate: the
    model must see inputs normalised exactly the way they were during training.
    Recomputing stats on this tile, or reading a regenerated feature_stats.json,
    shifts every input by a couple of percent and nothing errors -- the numbers
    just quietly get worse.

    predict_full_tile slides a `patch`-sized window with `overlap` between
    positions and blends the seams, so the output has no visible tile grid.
    """
    print(f"\n=== [{name}] inference ===")
    ck = torch.load(ckpt, map_location=DEVICE, weights_only=False)
    mu = np.asarray(ck["mu"], dtype=np.float32)
    sd = np.asarray(ck["sd"], dtype=np.float32)
    print(f"  ckpt ep={ck['epoch']}  channels={ck['channels']}")
    model = UNet(in_ch=len(ck["channels"]), n_classes=n_classes, base=32).to(DEVICE)
    model.load_state_dict(ck["state_dict"])

    t0 = time.time()
    prob, argmax, prof = predict_full_tile(
        model, features, mu, sd,
        patch=patch, overlap=overlap, n_classes=n_classes,
    )
    print(f"  done in {time.time()-t0:.1f}s")

    tf, crs = prof["transform"], prof["crs"]
    am_profile = make_profile(
        width=argmax.shape[1], height=argmax.shape[0],
        transform=tf, crs=crs, dtype="uint8", nodata=255, bigtiff=True,
    )
    with rasterio.open(out_dir / f"{name}_argmax_{sfx}.tif", "w", **am_profile) as ds:
        ds.write(argmax, 1)
    write_tif(out_dir / f"{name}_prob_{sfx}.tif", prob[1],
              transform=tf, crs=crs, dtype="float32", nodata=-1.0, bigtiff=True)
    if name == "pit":
        # The pit model is the only 3-class one, so "the foreground probability"
        # is ambiguous for it. Name band 1 explicitly as the FLOOR and write the
        # wall probability out separately, rather than leaving a reader to guess
        # which class pit_prob_*.tif holds.
        # rename foreground prob to be explicit, and add wall prob.
        (out_dir / f"pit_prob_{sfx}.tif").rename(out_dir / f"pit_prob_floor_{sfx}.tif")
        write_tif(out_dir / f"pit_prob_wall_{sfx}.tif", prob[2],
                  transform=tf, crs=crs, dtype="float32", nodata=-1.0, bigtiff=True)
    return argmax


def render_overlay(argmaps: dict[str, np.ndarray], sfx: str, out_dir: Path) -> None:
    hs_path = path_for("derived") / sfx / "derived" / f"hillshade_{sfx}.tif"   # new layout
    if not hs_path.exists():
        hs_path = path_for("derived") / sfx / "derived" / f"hillshade_{sfx}.tif"
    with rasterio.open(hs_path) as r:
        hs = r.read(1); b = r.bounds
    extent = [b.left, b.right, b.bottom, b.top]
    cmap_pit = ListedColormap(["#00000000", "#ff3333aa", "#3399ffaa"])  # red floor, blue wall
    cmap_bin = ListedColormap(["#00000000", "#ffaa00cc"])               # orange foreground

    fig, axes = plt.subplots(2, 2, figsize=(18, 18))
    axes[0, 0].imshow(hs, cmap="gray", extent=extent)
    axes[0, 0].set_title(f"hillshade {sfx}")
    axes[0, 1].imshow(hs, cmap="gray", extent=extent)
    axes[0, 1].imshow(argmaps["pit"], cmap=cmap_pit, vmin=0, vmax=2,
                      interpolation="nearest", extent=extent)
    axes[0, 1].set_title("pit argmax (red=floor, blue=wall)")
    axes[1, 0].imshow(hs, cmap="gray", extent=extent)
    axes[1, 0].imshow(argmaps["road"], cmap=cmap_bin, vmin=0, vmax=1,
                      interpolation="nearest", extent=extent)
    axes[1, 0].set_title("road argmax (orange)")
    axes[1, 1].imshow(hs, cmap="gray", extent=extent)
    axes[1, 1].imshow(argmaps["pad"], cmap=cmap_bin, vmin=0, vmax=1,
                      interpolation="nearest", extent=extent)
    axes[1, 1].set_title("pad argmax (orange)")
    for ax in axes.ravel():
        ax.set_xlabel("UTM 17N E (m)"); ax.set_ylabel("UTM 17N N (m)")
    fig.suptitle(f"Inference on {sfx}", fontsize=14)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    png = out_dir / f"overlay_{sfx}.png"
    fig.savefig(png, dpi=140, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {png}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--suffix", required=True,
                    help="Tile suffix matching the per-channel rasters "
                         "(e.g. mck_e1423n2238_05)")
    args = ap.parse_args()

    out_dir = path_for("derived") / args.suffix / "derived" / "inference"
    out_dir.mkdir(parents=True, exist_ok=True)
    features = stack_features(args.suffix, out_dir / f"features_{args.suffix}.tif")

    argmaps: dict[str, np.ndarray] = {}
    for name, sub, n_cls, patch, overlap in TASKS:
        ckpt = path_for("nine_t") / sub / "best.pt"
        argmaps[name] = infer_one(name, ckpt, n_cls, patch, overlap,
                                  features, out_dir, args.suffix)
    render_overlay(argmaps, args.suffix, out_dir)
    print(f"\nDONE. outputs in {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### G1. Scoring: polygonise, 1:1 matching, block bootstrap, original vs leak-free
`notebooks/wellsight_v2/s5_eval/_wp1_rescore_pit_pad_9t.py` (223 lines, sha1 3b1f16b675)

```python
"""WP1 re-score: Hungarian vs greedy 1:1 matching, fold spread, block-bootstrap CIs,
FP/km2, ground flagged, and the CV area table. Pits and pads, 9t, ann712 5-fold.

Nothing is retrained or re-tuned. Each fold's out-of-fold probability raster and
its inner-val-selected cutoff (F1 and F2 rows of *_cv5_per_fold_9t.csv) are
read frozen. Polygonization is identical to the CV scripts: connected
components of P >= thr, score = mean P in blob, min area 4 m2 (pit) / 100 m2
(pad), predictions kept if their centroid lies in the held-out block footprint.

Matching
  greedy     the CV scripts' rule: pairs with IoU >= tau, taken in order of
             prediction score, both sides struck off (already 1:1).
  hungarian  scipy linear_sum_assignment maximising (IoU >= tau) * (1 + IoU),
             i.e. the most matches at tau, ties broken by total IoU.

Model sets
  original   unet_cv5. Training windows could reach held-out ground (leaky).
  isolated   whole-window isolation. Pits unet_iso_cv5 (also fold-local
             normalisation), pads unet_cv5_iso (global normalisation).
Blobs are never clipped. The first version masked the raster to the held-out
footprint + buffer first, which cut pad blobs and added one false match
(594 for 593 of 650). Features go to their manifest block in the bootstrap.

Outputs (data/9t/results/wp1_rescore/):
  pit_pad_match_per_fold_9t.csv   one row per task x objective x fold x matcher x tau
  pit_pad_match_summary_9t.json   pooled, mean+-sd, median[IQR], 95% block bootstrap
  cv_area_by_fold_9t.csv          km2 train / inner-val / held-out / unscored per fold

Run: python notebooks/wellsight_v2/s5_eval/_wp1_rescore_pit_pad_9t.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize, shapes
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment
from shapely.geometry import shape

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import DERIV_9T, path_for, read_layer, normalize_ids  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
ANN = path_for("truth") / "annotations_proj.gpkg"
MOD = path_for("models")
OUT = ROOT / "data/9t/results/wp1_rescore"
CRS = "EPSG:6346"
SPLITS = OUT / "splits/cv_splits_future_9t_v1.json"
TAUS = (0.3, 0.5)
B = 2000

TASKS = {
    "pit": dict(layer="pit_inside", idcol="pit_inside_id", blocks="pit_blocks_9t.gpkg", min_area=4.0),
    "pad": dict(layer="pad", idcol="pad_id", blocks="pad_blocks_9t.gpkg", min_area=100.0),
}
# (task, set) -> model dir, per-fold csv, raster name
SETS = {
    ("pit", "original"): ("unet_cv5", "pit_cv5_per_fold_9t.csv", "pit_prob_floor_cvfold{k}_9t_05.tif"),
    ("pit", "isolated"): ("unet_iso_cv5", "pit_iso_cv5_per_fold_9t.csv", "pit_prob_floor_isofold{k}_9t_05.tif"),
    ("pad", "original"): ("unet_cv5", "pad_cv5_per_fold_9t.csv", "pad_prob_cvfold{k}_9t_05.tif"),
    ("pad", "isolated"): ("unet_cv5_iso", "pad_cv5_per_fold_9t.csv", "pad_prob_cvfold{k}_9t_05.tif"),
}


def polygonize(prob, tf, thr, min_area):
    mask = prob >= thr
    lbl, n = ndi.label(mask)
    if n == 0:
        return gpd.GeoDataFrame({"score": []}, geometry=[], crs=CRS)
    means = ndi.mean(prob, labels=lbl, index=np.arange(1, n + 1))
    rows = []
    for geom, v in shapes(lbl.astype(np.int32), mask=mask, transform=tf):
        g = shape(geom)
        if int(v) >= 1 and g.area >= min_area:
            rows.append({"score": float(means[int(v) - 1]), "geometry": g})
    return gpd.GeoDataFrame(rows, geometry="geometry", crs=CRS) if rows else \
        gpd.GeoDataFrame({"score": []}, geometry=[], crs=CRS)


def iou_pairs(gt, pred):
    out = []
    if not len(gt) or not len(pred):
        return out
    sidx = pred.sindex
    for gi, g in enumerate(gt.geometry):
        for pj in sidx.intersection(g.bounds):
            p = pred.geometry.iloc[pj]
            inter = g.intersection(p).area
            if inter > 0:
                out.append((gi, int(pj), inter / (g.area + p.area - inter)))
    return out


def match(pairs, n_gt, n_pred, scores, tau, how):
    """Return list of (gi, pj) matched pairs at IoU >= tau."""
    cand = [(g, p, i) for g, p, i in pairs if i >= tau]
    if how == "greedy":
        ug, up, m = set(), set(), []
        for g, p, i in sorted(cand, key=lambda c: -scores[c[1]]):
            if g in ug or p in up:
                continue
            ug.add(g); up.add(p); m.append((g, p))
        return m
    if not cand:
        return []
    W = np.zeros((n_gt, n_pred))
    for g, p, i in cand:
        W[g, p] = 1.0 + i
    r, c = linear_sum_assignment(-W)
    return [(g, p) for g, p in zip(r, c) if W[g, p] > 0]


def block_of(points, blocks):
    j = gpd.sjoin(gpd.GeoDataFrame(geometry=points, crs=CRS), blocks[["block_id", "geometry"]],
                  how="left", predicate="within")
    j = j[~j.index.duplicated()]
    return j.block_id.to_numpy()


def summarise(vals):
    a = np.asarray(vals, float)
    q1, med, q3 = np.percentile(a, [25, 50, 75])
    return dict(mean=float(a.mean()), sd=float(a.std(ddof=1)), median=float(med),
                q1=float(q1), q3=float(q3), min=float(a.min()), max=float(a.max()))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, area_rows, units, summary = [], [], [], {}
    for (task, mset), (sub, csv, ras) in SETS.items():
        c, d = TASKS[task], MOD / task / sub
        # held-out folds are the same in every set; the original fold map is the reference
        fa = normalize_ids(pd.read_csv(MOD / task / "unet_cv5" / f"{task}_cv5_fold_assignment_9t.csv"))
        fa = fa.dropna(subset=["block_id"]).astype({"block_id": int, "fold": int})
        fold_of = fa.groupby("block_id").fold.first().to_dict()
        blocks = gpd.read_file(DERIV_9T / c["blocks"], layer="blocks").to_crs(CRS).astype({"block_id": int})
        thr_tab = pd.read_csv(d / csv)
        gt_all = read_layer(ANN, c["layer"]).to_crs(CRS)[[c["idcol"], "geometry"]].dissolve(by=c["idcol"]).reset_index()
        gt_all = gt_all.merge(fa[[c["idcol"], "block_id", "fold"]], on=c["idcol"], how="inner")
        km2 = blocks.set_index("block_id").geometry.area / 1e6
        for k in range(5):
            held = sorted(b for b, f in fold_of.items() if f == k)
            foot = blocks[blocks.block_id.isin(held)].geometry.union_all()
            with rasterio.open(d / f"fold{k}" / ras.format(k=k)) as r:
                prob, tf = r.read(1).astype(np.float32), r.transform
            inh = rasterize([(foot, 1)], out_shape=prob.shape, transform=tf, fill=0, dtype="uint8").astype(bool)
            vals = prob[inh & (prob >= 0)]
            gt = gt_all[gt_all.fold == k].reset_index(drop=True)
            gb = gt.block_id.to_numpy()
            for obj in ("f1", "f2"):
                q = thr_tab[(thr_tab.fold == k) & (thr_tab.objective == obj)].iloc[0]
                thr = float(q.prob_threshold)
                allp = polygonize(prob, tf, thr, c["min_area"])
                pred = allp[allp.geometry.centroid.within(foot)].reset_index(drop=True)
                pb = block_of(pred.geometry.centroid, blocks)
                pairs, sc = iou_pairs(gt, pred), pred["score"].to_numpy()
                for how in ("greedy", "hungarian"):
                    for tau in TAUS:
                        m = match(pairs, len(gt), len(pred), sc, tau, how)
                        key = dict(task=task, models=mset, objective=obj, matcher=how, tau=tau, fold=k)
                        tp, area = len(m), float(km2[held].sum())
                        rows.append(dict(**key, thr=thr, n_gt=len(gt), n_pred=len(pred), tp=tp, recall=tp / len(gt),
                                         precision=tp / max(len(pred), 1), fp=len(pred) - tp, km2=area,
                                         fp_per_km2=(len(pred) - tp) / area, ground_flagged=float((vals >= thr).mean()),
                                         recall_as_run=q[f"recall_iou{int(tau * 100)}"]))
                        tg = pd.Series([gb[g] for g, _ in m]).value_counts()
                        tpd = pd.Series([pb[p] for _, p in m]).value_counts()
                        ng, npd = pd.Series(gb).value_counts(), pd.Series(pb).value_counts()
                        units += [dict(**key, km2=km2[b], n_gt=ng.get(b, 0), tp_gt=tg.get(b, 0),
                                       n_pred=npd.get(b, 0), tp_pred=tpd.get(b, 0)) for b in held]
                print(task, mset, k, obj, f"thr {thr:.2f} pred {len(pred)} gt {len(gt)}", flush=True)
            del prob, inh, vals

    for task, folds in json.loads(SPLITS.read_text())["tasks"].items() if SPLITS.exists() else []:
        km = (gpd.read_file(DERIV_9T / TASKS[task]["blocks"], layer="blocks").astype({"block_id": int})
              .set_index("block_id").geometry.area / 1e6)
        for k, ro in folds["folds"].items():
            a = {n: float(km[ro[n]].sum()) for n in ("held_out", "inner_val", "train")}
            area_rows.append(dict(task=task, fold=int(k), **{f"km2_{n}": v for n, v in a.items()},
                                  km2_no_features=float(km.sum() - sum(a.values()))))
    pd.DataFrame(area_rows).to_csv(OUT / "cv_area_by_fold_9t.csv", index=False)

    df, bu = pd.DataFrame(rows), pd.DataFrame(units)
    df.to_csv(OUT / "pit_pad_match_per_fold_9t.csv", index=False)
    by = ["task", "models", "objective", "matcher", "tau"]
    for key, g in df.groupby(by):
        u = bu[(bu[by] == list(key)).all(axis=1)]
        rng = np.random.default_rng(20261208)      # same block draws for every row of a task: paired
        S = np.zeros((B, 5))
        for f in range(5):
            x = u[u.fold == f][["n_gt", "tp_gt", "n_pred", "tp_pred", "km2"]].to_numpy(float)
            S += x[rng.integers(0, len(x), (B, len(x)))].sum(1)
        bs = dict(recall=S[:, 1] / S[:, 0], precision=S[:, 3] / S[:, 2], fp_per_km2=(S[:, 2] - S[:, 3]) / S[:, 4])
        summary["|".join(map(str, key))] = dict(
            pooled=dict(recall=g.tp.sum() / g.n_gt.sum(), precision=g.tp.sum() / g.n_pred.sum(), tp=int(g.tp.sum()),
                        n_gt=int(g.n_gt.sum()), n_pred=int(g.n_pred.sum()), fp_per_km2=g.fp.sum() / g.km2.sum(),
                        ground_flagged=(g.ground_flagged * g.km2).sum() / g.km2.sum()),
            ci95_block_bootstrap={m: np.percentile(v, [2.5, 97.5]).tolist() for m, v in bs.items()},
            across_folds={m: summarise(g[m]) for m in ("recall", "precision", "fp_per_km2", "ground_flagged")})
        summary["|".join(map(str, key))]["_bs"] = bs
    diffs = {}
    for k, v in summary.items():                   # paired isolated minus original
        if "|isolated|" in k and "greedy" in k:
            o = summary[k.replace("isolated", "original")]
            diffs[k] = {m: [float(v["pooled"][m] - o["pooled"][m]),
                            *np.percentile(v["_bs"][m] - o["_bs"][m], [2.5, 97.5]).tolist()] for m in v["_bs"]}
    for v in summary.values():
        del v["_bs"]
    meta = dict(script="notebooks/wellsight_v2/s5_eval/_wp1_rescore_pit_pad_9t.py", run="2026-12-08",
                bootstrap=f"B={B}, 375 m held-out blocks resampled within each fold, seed 20261208")
    (OUT / "pit_pad_match_summary_9t.json").write_text(
        json.dumps(dict(meta=meta, results=summary, isolated_minus_original_diff_ci95=diffs), indent=2, default=float))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
```

### G2. Independent tile 616591: single folds vs ensemble, ranked AP
`notebooks/wellsight_v2/s5_eval/_tile616591_pr_613590.py` (93 lines, sha1 1336596824)

```python
"""Tile 616591: single fold models against the five-model ensemble, with AP, PR / FROC and FP per km2.

Answers the review's ensemble confound. Nothing is tuned on the tile. Post-processing is the CV scripts':
min area 4 m2 pits, 100 m2 pads (the first tile script, `_tile616591_model_613590.py`, used 50 m2 for pads).
Model sets: original (unet_cv5) and isolated (no training window touches held-out or inner-val blocks).
All of them trained on 9t only, so the tile is unseen by both. Only the cutoffs inherit the 9t leak.

Ranked AP: blobs at a fixed low proposal cutoff (0.35 pits, 0.525 pads, the medians of the 9t recall-driven proposal cutoffs), ranked by mean probability, greedy
1:1 at IoU 0.3 / 0.5, VOC envelope. Ensemble cutoff = mean of the five fold F2 cutoffs. There is no
out-of-fold ensemble on 9t (each block has one model that never saw it), so the ensemble cutoff cannot be
calibrated without tile labels. The fold-model mean is the number comparable with CV.

The tile may not be fully drawn, so precision and AP are lower bounds and FP per km2 an upper bound.
Outputs: data/613590/results/tile616591/{pit_pad_pr_metrics,pit_pad_pr_curves}_tile616591.csv
Run: python notebooks/wellsight_v2/s5_eval/_tile616591_pr_613590.py
"""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _dl import DEVICE, UNet, predict_array  # noqa: E402
from _tile616591_model_613590 import OUT, PAD_M, T, read_feats  # noqa: E402
from _wp1_rescore_pit_pad_9t import MOD, SETS, TASKS, iou_pairs, match, polygonize  # noqa: E402

KM2 = (T[2] - T[0]) * (T[3] - T[1]) / 1e6
NET = {"pit": (3, 256, 128), "pad": (2, 384, 192)}
PROPOSAL = {"pit": 0.35, "pad": 0.525}


def ranked(gt, pred, tau):
    """AP (VOC envelope) and the curve, walking down the score-ranked list."""
    sc = pred["score"].to_numpy()
    hit = {p for _, p in match(iou_pairs(gt, pred), len(gt), len(pred), sc, tau, "greedy")}
    o = np.argsort(-sc, kind="stable")
    tp = np.cumsum([i in hit for i in o])
    n = np.arange(1, len(o) + 1)
    rec, pre = tp / len(gt), tp / n
    env = np.maximum.accumulate(pre[::-1])[::-1]
    return float(np.sum(np.diff(np.r_[0, rec]) * env)), rec, pre, (n - tp) / KM2, sc[o]


def main():
    feats, _ = read_feats()
    i, tf = int(PAD_M / 0.5), rasterio.transform.from_origin(T[0], T[3], 0.5, 0.5)
    rows, curves = [], []
    for (task, mset), (sub, csv, _) in SETS.items():
        ncls, patch, ov = NET[task]
        gt = gpd.read_file(OUT / f"{task}_truth_scored_tile616591.gpkg")   # 62 / 86, as scored; pad.shp in git is older
        th = pd.read_csv(MOD / task / sub / csv)
        th = th[th.objective == "f2"].set_index("fold").prob_threshold
        probs = []
        for k in range(5):
            ck = torch.load(MOD / task / sub / f"fold{k}" / "best.pt", map_location=DEVICE, weights_only=False)
            m = UNet(in_ch=len(ck["channels"]), n_classes=ncls, base=32).to(DEVICE)
            m.load_state_dict(ck["state_dict"])
            m.eval()
            probs.append(predict_array(m, feats, np.asarray(ck["mu"], np.float32), np.asarray(ck["sd"], np.float32),
                                       patch=patch, overlap=ov, n_classes=ncls, hann=True)[1][i:-i, i:-i])
        runs = [(f"fold{k}", p, float(th[k])) for k, p in enumerate(probs)]
        runs.append(("ensemble", np.mean(probs, 0).astype(np.float32), float(th.mean())))
        for name, p, thr in runs:
            pred = polygonize(p, tf, thr, TASKS[task]["min_area"])
            pairs, sc = iou_pairs(gt, pred), pred["score"].to_numpy()
            tp = {t: len(match(pairs, len(gt), len(pred), sc, t, "hungarian")) for t in (0.3, 0.5)}
            prop = polygonize(p, tf, PROPOSAL[task], TASKS[task]["min_area"])
            ap = {}
            for t in (0.3, 0.5):
                ap[t], r, pr, fp, s = ranked(gt, prop, t)
                curves.append(pd.DataFrame(dict(task=task, models=mset, run=name, iou=t, score=s, recall=r,
                                                precision=pr, fp_per_km2=fp)))
            rows.append(dict(task=task, models=mset, run=name, thr=thr, n_gt=len(gt), n_pred=len(pred),
                             recall_iou30=tp[0.3] / len(gt), recall_iou50=tp[0.5] / len(gt),
                             precision_iou30=tp[0.3] / len(pred), fp_per_km2=(len(pred) - tp[0.3]) / KM2,
                             ap_iou30=ap[0.3], ap_iou50=ap[0.5], ground_flagged=float((p >= thr).mean())))
            print(rows[-1], flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "pit_pad_pr_metrics_tile616591.csv", index=False)
    pd.concat(curves).to_csv(OUT / "pit_pad_pr_curves_tile616591.csv", index=False)
    num = ["recall_iou30", "recall_iou50", "precision_iou30", "fp_per_km2", "ap_iou30", "ap_iou50", "ground_flagged"]
    f = df[df.run != "ensemble"].groupby(["task", "models"])[num]
    print(f.mean().round(3).to_string(), "\nSD\n", f.std().round(3).to_string())
    print(df[df.run == "ensemble"].round(3).to_string())


if __name__ == "__main__":
    main()
```

### G3. Tile 616591 feature read and original scoring (imported by G2)
`notebooks/wellsight_v2/s5_eval/_tile616591_model_613590.py` (87 lines, sha1 af33735a14)

```python
"""Run the five 9t fold models (pit, pad) on the 1.5 km tile 616500,4591500 of Area B (613590) and score them
against the 2026-11-27 annotation drop (qgis/annotations/pad.shp, pit_inside.shp).

Frozen from 9t: F2 cutoffs per fold (pit/pad *_cv5_per_fold_9t.csv), mu/sd from each checkpoint. Nothing tuned here.
Recall is valid. Precision is a LOWER BOUND: the tile is not known to be fully drawn (many pads have no pits drawn).
Outputs: data/613590/results/tile616591/
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, rasterio, torch
from rasterio.windows import from_bounds
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _dl import DEVICE, UNet, predict_array
from _transfer_pit_cv5_to_613590_05 import polygonize, match_scores

ROOT = Path(__file__).resolve().parents[3]
FEAT = ROOT / "data/613590/derived/inference_05/features_613590_05.tif"
MOD = ROOT / "data/9t/models"
ANN = ROOT / "qgis/annotations"
OUT = ROOT / "data/613590/results/tile616591"
T = (616500.0, 4591500.0, 618000.0, 4593000.0)
PAD_M = 96.0
TASKS = {"pit": ("pit/unet_cv5", 3, 256, 128, "pit_inside"), "pad": ("pad/unet_cv5", 2, 384, 192, "pad")}


def read_feats():
    b = (T[0] - PAD_M, T[1] - PAD_M, T[2] + PAD_M, T[3] + PAD_M)
    with rasterio.open(FEAT) as r:
        a = r.read(window=from_bounds(*b, r.transform), boundless=True, fill_value=np.nan).astype(np.float32)
        crs = r.crs
    return a, crs


def truth(layer):
    g = gpd.read_file(ANN / f"{layer}.shp")
    g = g[g.geometry.notna() & ~g.geometry.is_empty].to_crs(6346)
    from shapely.geometry import box
    g = g[g.geometry.representative_point().within(box(*T))]
    return g.reset_index(drop=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    feats, crs = read_feats()
    i = int(PAD_M / 0.5)
    tf = rasterio.transform.from_origin(T[0], T[3], 0.5, 0.5)
    summary = {"tile_bounds_epsg6346": T, "annotation_files": "qgis/annotations/{pad,pit_inside}.shp (2026-11-27)", "tasks": {}}
    for task, (sub, ncls, patch, ov, layer) in TASKS.items():
        gt = truth(layer)
        thr_tab = pd.read_csv(MOD / sub.split("/")[0] / "unet_cv5" / f"{task}_cv5_per_fold_9t.csv")
        thr_tab = thr_tab[thr_tab.objective == "f2"].set_index("fold").prob_threshold
        probs, rows = [], []
        for k in range(5):
            ck = torch.load(MOD / sub / f"fold{k}" / "best.pt", map_location=DEVICE, weights_only=False)
            m = UNet(in_ch=len(ck["channels"]), n_classes=ncls, base=32).to(DEVICE)
            m.load_state_dict(ck["state_dict"]); m.eval()
            p = predict_array(m, feats, np.asarray(ck["mu"], np.float32), np.asarray(ck["sd"], np.float32),
                              patch=patch, overlap=ov, n_classes=ncls, hann=True)[1][i:-i, i:-i]
            probs.append(p)
            pred = polygonize(p, tf, crs, float(thr_tab[k]), min_area=4.0 if task == "pit" else 50.0)
            s = match_scores(gt, pred)
            rows.append(dict(fold=k, thr=float(thr_tab[k]), n_gt=len(gt), n_pred=len(pred),
                             recall_iou30=s[0.3]["recall"], recall_iou50=s[0.5]["recall"],
                             precision_iou30_lower_bound=s[0.3]["tp"] / max(len(pred), 1)))
            print(task, rows[-1], flush=True)
        ens = np.mean(probs, 0).astype(np.float32)
        thr = float(np.mean(list(thr_tab.values)))
        pred = polygonize(ens, tf, crs, thr, min_area=4.0 if task == "pit" else 50.0)
        s = match_scores(gt, pred)
        ensd = dict(thr=thr, n_gt=len(gt), n_pred=len(pred), recall_iou30=s[0.3]["recall"], recall_iou50=s[0.5]["recall"],
                    precision_iou30_lower_bound=s[0.3]["tp"] / max(len(pred), 1))
        print(task, "ensemble", ensd, flush=True)
        prof = dict(driver="GTiff", height=ens.shape[0], width=ens.shape[1], count=1, dtype="float32", crs=crs, transform=tf, compress="deflate")
        with rasterio.open(OUT / f"{task}_prob_ens_tile616591.tif", "w", **prof) as d:
            d.write(ens, 1)
        pred.to_file(OUT / f"{task}_pred_ens_tile616591.gpkg", driver="GPKG")
        gt["found_iou30"] = [j in set(s[0.3]["matched_gt_idx"]) for j in range(len(gt))]
        gt.to_file(OUT / f"{task}_truth_scored_tile616591.gpkg", driver="GPKG")
        pd.DataFrame(rows).to_csv(OUT / f"{task}_per_fold_tile616591.csv", index=False)
        summary["tasks"][task] = dict(per_fold_mean_recall_iou30=float(np.mean([r["recall_iou30"] for r in rows])),
                                      per_fold_sd_recall_iou30=float(np.std([r["recall_iou30"] for r in rows])), ensemble=ensd)
    (OUT / "summary_tile616591.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":   # 2026-12-09: guard added; importing read_feats re-ran the whole script
    main()
```
