# WellSight lidar pipeline: from `.laz` download to RRIM

Generated 2026-12-09 by `tools/build_laz_rrim_handoff.py` from git commit `c046e33` (scripts read from that commit, dated 2026-12-08; working-tree changes after it are NOT included). **Do not edit by hand**; re-run the builder.
Written for an outside agent to review. The code sections at the end are verbatim copies of the scripts the project runs.

## 0. What this pipeline is for
WellSight looks for orphaned and abandoned oil-well sites (reserve pits, pads, lease roads) under forest canopy in western
Pennsylvania, using airborne lidar. This document covers only the front end: getting the point cloud and turning it into the
terrain rasters the detectors use, ending in a Red Relief Image Map (RRIM, Chiba et al. 2008). Detection models are out of scope.

## 1. Data
| item | value |
|---|---|
| Survey | USGS 3DEP `PA_WesternPA_2019_D20` (work unit `PA_WesternPA_2_2019`), QL1/QL2 aerial lidar, 2019 |
| Tiles | 1.5 km x 1.5 km LAZ, named `USGS_LPC_PA_WesternPA_2019_D20_17TPF<eee><nnn>.laz`; `eee`/`nnn` are the UTM easting/northing of the lower-left corner in km (truncated, minus 4,000 for northing) |
| Format | LAS 1.4, point format 6, scale 0.01 m, offset 0 |
| CRS | NAD83(2011) / UTM 17N (EPSG:6346) + NAVD88 Geoid12B heights (EPSG:5703); stored as WKT in an **extended** VLR (EVLR) |
| Ground | vendor classification, ASPRS class 2. The pipeline does **not** re-classify ground |
| Project CRS | every product is written in EPSG:6346 (`config/paths.toml`, `[crs] project`) |
| Licence | USGS 3DEP, public domain |

## 2. Pipeline at a glance
```
 USGS TNM index ──► 1a _fetch_pa_laz.download_one()  ──► data/_source/lidar/westernpa/*.laz
 (or saved URL list)     size-checked, resumable (HTTP Range)        ▲
                                                                    │ fallback when rockyweb is slow (HTTP 429 / 504)
 AWS usgs-lidar-public/PA_WesternPA_2_2019 (EPT) ──► 1b fetch_lidar_aws_pa.py (rebuild tile, keep only if point count = USGS header)
                                                                    │
 3 _build_derivatives.py  (PDAL CLI via subprocess, WhiteboxTools, numpy/scipy)
   merge + crop  ── PDAL readers.las → filters.crop → writers.las (LAS 1.4, a_srs EPSG:6346)
   DEM           ── filters.range Classification[2:2] → filters.delaunay → filters.faceraster → writers.raster (float32)
   DSM, CHM      ── ReturnNumber[1:1] → writers.gdal max ; CHM = max(DSM − DEM, 0)
   density, intensity of ground returns (laspy, chunked)
   hillshade 315°/45°, slope (deg)  ── WhiteboxTools
   roughness_5, local_relief_10, LRM 3/5/11/25, TPI 5/15/25 m, TPI gradient
   openness_pos / openness_neg  ── Yokoyama 2002, numpy, L = 25 m, 8 directions
                                                                    │
 4 _make_rrim.py  ── differential openness (pos − neg)/2 as base × red slope tint ──► rrim_openness_<tile>_<res>.tif (+ preview PNG)
```

## 3. Exact runs (most recent, 2026-12-08/09)
Four blind test tiles, 0.5 m, each grown by a 100 m margin (610608 has no lidar north of its edge, so no north margin):
```bash
# one tile shown; the others differ only in --tiles/--bbox/--suffix/--out-dir
python notebooks/wellsight_v2/s1_build/_build_derivatives.py \
    --tiles "data/_source/lidar/westernpa/USGS_LPC_PA_WesternPA_2019_D20_17TPF60[4-7]60[4-7].laz" \
    --bbox 605900,4604900,607600,4606600 --res 0.5 --suffix 606605_05 --out-dir data/606605/derived/05
python notebooks/wellsight_v2/s1_build/_make_rrim.py --tile 606605 --suffix 05 --dir data/606605/derived/05
```
| tile | bbox EPSG:6346 (x0, y0, x1, y1) |
|---|---|
| 606605 | 605900, 4604900, 607600, 4606600 |
| 610608 | 610400, 4607900, 612100, 4609500 |
| 613602 | 613400, 4601900, 615100, 4603600 |
| 616597 | 616400, 4597400, 618100, 4599100 |

**Reviewer note:** the bboxes above are read from the written DEM headers. The exact `--tiles` glob used for each run was not
recorded in a run log; the derivative folders have no `_PROVENANCE.json`. Flagged as a reproducibility gap.

State Game Lands 72 tiles (8 tiles, 2019 survey, rebuilt from AWS, 2026-12-09):
```bash
py tools/fetch_lidar_aws_pa.py --urls data/_source/reference/sgl72/sgl72_lidar_tiles.csv
```

## 4. Known issues and decisions an outside reviewer should check
1. **AWS-rebuilt tiles are not byte-identical to USGS.** Checked against the USGS original of 17TPF634569 (17,067,160 points):
   X, Y, Z, intensity, classification, flags, scan angle, user data, point source and GPS time are equal on 100% of points.
   `scanner_channel` is 0 (original 1–2). `return_number` / `number_of_returns` of 8 or more wrap to 0–7 (942 and 6,944 points,
   0.006% and 0.04%). Point order is by GPS time. A first version wrote no CRS (the original keeps it in an EVLR); fixed 2026-12-09.
2. **Ground is the vendor's class 2**, used as delivered. No independent ground filter, no QA of misclassified low vegetation.
3. **DEM = Delaunay TIN rasterised by PDAL faceraster** (`--dem-method delaunay`). The IDW alternative (`gdal`) exists for very
   dense mosaics that exhaust RAM.
4. **Openness is a numpy implementation**, not WhiteboxTools, because `wbt.openness` needs a paid licence and fails silently
   without one. Radius L = 25 m, 8 directions. It shifts the DEM with `np.roll`, which **wraps around** the raster edges, so
   cells within 25 m of an edge compare against terrain from the opposite side. The 100 m margin keeps this out of the scored area,
   but any product used to the very edge is wrong there.
5. **Resolution**: 0.5 m for detection tiles; 1 m for older blocks. The pipeline takes `--res`.
6. **Edges**: a 100 m margin is added before computing neighbourhood filters, then the scoring area is the inner tile.
7. **`_fetch_pa_laz.py` had a silent-truncation bug** (accepted short files when the server closed early); fixed 2026-12-09 with a
   size check and HTTP Range resume. Its `OUT_BASE` default (`data/external/...`) is stale; callers pass the destination.
8. Literature for each derivative is listed in `literature/CITATIONS.md` (Hesse 2010 LRM; Yokoyama 2002 openness; Chiba 2008 RRIM;
   Auld-Thomas 2022 Simple Red Relief).

## 5. Environment
| tool | how it is called |
|---|---|
| PDAL | **CLI only** (`pdal pipeline <json>` via `subprocess`); the Python bindings do not work in this environment |
| WhiteboxTools | `whitebox` Python package (hillshade, slope) |
| Python | 3.13 (`python` = miniconda base with rasterio/geopandas; `py` = system Python with laspy/pyproj/requests for the AWS tool) |
| OS | Windows 11 |

## 6. Code (verbatim)

### 1a. Download, USGS original LAZ (rockyweb)
`notebooks/wellsight/fetch/_fetch_pa_laz.py` (133 lines, sha1 8c7ac294b0)

```python
"""Fetch USGS 3DEP LAZ tiles covering the McKean (mkf/mk5) and 9-tile (9t)
study areas in Pennsylvania.

Source projects (verified against existing build scripts):
  mkf / mk5  → PA_Northcentral_2019_B19
  9t         → PA_WesternPA_2019_D20

Total: ~6.1 GB across 128 tiles.

Idempotent: skips files already present at the destination with matching size.
"""
import argparse
import concurrent.futures as cf
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import ROOT

OUT_BASE = ROOT / "data" / "external" / "usgs_3dep_pa_lidar" / "laz"
OUT_BASE.mkdir(parents=True, exist_ok=True)

API = "https://tnmaccess.nationalmap.gov/api/v1/products"

TARGETS = {
    "mkf": dict(
        bbox=(-78.6359, 41.9326, -78.5119, 42.0201),
        wanted_project="PA_Northcentral_2019_B19",
    ),
    "9t": dict(
        bbox=(-79.5687, 41.4797, -79.5139, 41.5195),
        wanted_project="PA_WesternPA_2019_D20",
    ),
}


def list_tiles(bbox, wanted_project):
    url = (f"{API}?datasets=Lidar%20Point%20Cloud%20(LPC)"
           f"&bbox={bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}"
           f"&prodFormats=LAS,LAZ&max=500&offset=0")
    d = json.load(urllib.request.urlopen(url, timeout=60))
    pat = re.compile(r"USGS Lidar Point Cloud (\S+)")
    keep = []
    for it in d["items"]:
        m = pat.search(it.get("title", ""))
        if not m or m.group(1) != wanted_project:
            continue
        keep.append({
            "title": it.get("title"),
            "url": it.get("downloadURL"),
            "size": int(it.get("sizeInBytes", 0)),
        })
    return keep


def download_one(url, dest, expected_size, retries=5, chunk=1 << 20):
    if dest.exists() and dest.stat().st_size == expected_size and expected_size > 0:
        return ("skip", dest.name)
    tmp = dest.with_suffix(dest.suffix + ".part")
    last_err = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
                while True:
                    buf = r.read(chunk)
                    if not buf:
                        break
                    f.write(buf)
            tmp.rename(dest)
            return ("ok", dest.name)
        except Exception as e:
            last_err = e
            time.sleep(min(2 ** attempt, 30))
    return ("err", f"{dest.name}: {last_err}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--targets", nargs="+", default=list(TARGETS.keys()))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    jobs = []
    for key in args.targets:
        spec = TARGETS[key]
        tiles = list_tiles(spec["bbox"], spec["wanted_project"])
        dest_dir = OUT_BASE / spec["wanted_project"]
        dest_dir.mkdir(parents=True, exist_ok=True)
        total = sum(t["size"] for t in tiles)
        print(f"[{key}] {spec['wanted_project']}: {len(tiles)} tiles  {total/1e9:.2f} GB"
              f"  -> {dest_dir}", flush=True)
        for t in tiles:
            fname = t["url"].rsplit("/", 1)[-1]
            jobs.append((t["url"], dest_dir / fname, t["size"]))

    grand = sum(s for _, _, s in jobs)
    print(f"\nTotal jobs: {len(jobs)}  ({grand/1e9:.2f} GB)", flush=True)

    if args.dry_run:
        for url, dest, sz in jobs[:5]:
            print(f"  would fetch: {dest.name}  ({sz/1e6:.0f} MB)")
        print("  ... (dry-run)")
        return

    t0 = time.time()
    n_ok = n_skip = n_err = 0
    done_bytes = 0
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(download_one, u, d, s) for u, d, s in jobs]
        for i, fut in enumerate(cf.as_completed(futs), 1):
            status, msg = fut.result()
            if status == "ok":
                n_ok += 1
            elif status == "skip":
                n_skip += 1
            else:
                n_err += 1
                print(f"  ERR {msg}", flush=True)
            # rough progress: by job index, not by bytes
            if i % 10 == 0 or i == len(futs):
                el = time.time() - t0
                print(f"  [{i:4d}/{len(futs)}]  ok={n_ok} skip={n_skip} err={n_err}  "
                      f"elapsed={el:.0f}s", flush=True)
    print(f"\nDone: ok={n_ok} skip={n_skip} err={n_err}  in {(time.time()-t0):.0f}s")


if __name__ == "__main__":
    main()
```

### 1b. Download, fallback: rebuild tiles from the AWS copy
`tools/fetch_lidar_aws_pa.py`: **not in commit c046e33** (created later).

### 2. Shared helpers: paths, CRS, PDAL CLI wrapper, GeoTIFF I/O
`notebooks/wellsight/_common.py` (191 lines, sha1 22c79ca77d)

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
    "run_pdal",
    "read_tif", "write_tif", "make_profile",
]

# ---------------------------------------------------------------------------
# Paths and constants
# ---------------------------------------------------------------------------

ROOT: Path = Path(r"C:\Users\colto\Documents\GitHub\lidar_project")
DERIV: Path = ROOT / "data" / "derivatives"
DERIV_9T: Path = DERIV / "tiles" / "9t"
DST_CRS: str = "EPSG:6346"  # NAD83(2011) / UTM 17N — project canonical CRS
PDAL_EXE: str = shutil.which("pdal") or "pdal"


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


def write_tif(
    path: Path,
    arr: np.ndarray,
    *,
    transform: Affine,
    crs: str | rasterio.crs.CRS,
    dtype: str | None = None,
    nodata: float | int | None = -9999.0,
    **extra: Any,
) -> None:
    """Write a 2-D array as a single-band GeoTIFF with project-standard
    compression. Float arrays have NaNs replaced with ``nodata`` automatically.
    """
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
```

### 3. LAZ -> DEM, DSM, CHM and the derivative stack (incl. openness)
`notebooks/wellsight_v2/s1_build/_build_derivatives.py` (413 lines, sha1 6caaae3324)

```python
"""Generic LAZ -> derivative-stack builder.

Reads one or more LAS/LAZ tiles, merges + (optionally) reprojects + crops to a
target bbox, classifies ground points, and writes the full WellSight
derivative stack at the chosen resolution. Single entry point that replaced
the older per-area builders (now in ``archive/wellsight/build/``).

Outputs land under ``data/derivatives/<sfx>/`` with the suffix kept in every
filename so individual files remain self-describing if pulled out:
    dem_<sfx>.tif                 ground DEM      (PDAL delaunay -> faceraster)
    dsm_<sfx>.tif                 DSM             (PDAL writers.gdal max, return 1)
    chm_<sfx>.tif                 CHM = DSM - DEM
    hillshade_<sfx>.tif           WBT hillshade   (315/45)
    slope_<sfx>.tif               WBT slope       (degrees)
    ground_density_<sfx>.tif      uint16          ground returns per cell
    intensity_ground_<sfx>.tif    float32         mean intensity of ground returns
    roughness_5_<sfx>.tif         stdev DEM 5x5
    local_relief_10_<sfx>.tif     max-min DEM in 10 m disk
    lrm_{3,5,11,25}_<sfx>.tif     local relief model at multiple kernel sizes
    tpi_{05,15,25}_<sfx>.tif      TPI at 5/15/25 m disk radii
    tpi_grad_{mag,dir}_<sfx>.tif  gradient of tpi_15
    openness_{pos,neg}_<sfx>.tif  Yokoyama 1998 openness, L = 25 cells
    tile_overview_<sfx>.png       12-panel quick-look

CLI examples:
  # Venango 9-tile (already in UTM 17N, no reprojection needed)
  python notebooks/wellsight/build/_build_derivatives.py \\
      --tiles "data/source_laz/westernpa/USGS_LPC_PA_WesternPA_2019_D20_17TPF619*.laz" \\
      --bbox 619500,4593000,624000,4597500 --suffix 9t_1m

  # Full McKean (source in Albers, reproject on the fly)
  python notebooks/wellsight/build/_build_derivatives.py \\
      --tiles "data/source_laz/mckean/USGS_LPC_PA_Northcentral_2019_B19_*.laz" \\
      --bbox 696000,4645000,706000,4655000 --suffix mkf_1m \\
      --src-crs EPSG:6350
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import laspy
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from scipy.ndimage import uniform_filter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import DERIV, DST_CRS, ROOT, make_profile, read_tif, run_pdal, write_tif, path_for


# ---------------------------------------------------------------------------
# Kernel / derivative helpers
# ---------------------------------------------------------------------------

def disk_kernel(r_cells: float) -> np.ndarray:
    r = int(round(r_cells))
    y, x = np.ogrid[-r:r+1, -r:r+1]
    return (x * x + y * y) <= r * r


def nanmean_filter(a: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    valid = np.isfinite(a).astype(np.float32)
    a0 = np.where(valid.astype(bool), a, 0).astype(np.float32)
    k = kernel.astype(np.float32)
    s = ndi.convolve(a0, k, mode="nearest")
    c = ndi.convolve(valid, k, mode="nearest")
    out = np.full_like(a, np.nan, dtype=np.float32)
    np.divide(s, c, out=out, where=c > 0)
    return out


def _nanmax_disk(a: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    big = np.where(np.isfinite(a), a, -np.inf)
    r = ndi.maximum_filter(big, footprint=kernel, mode="nearest")
    return np.where(np.isfinite(r), r, np.nan).astype(np.float32)


def _nanmin_disk(a: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    small = np.where(np.isfinite(a), a, np.inf)
    r = ndi.minimum_filter(small, footprint=kernel, mode="nearest")
    return np.where(np.isfinite(r), r, np.nan).astype(np.float32)


def openness(z: np.ndarray, *, L_cells: int, cellsize: float):
    """Yokoyama 1998 positive and negative openness, 8 directions."""
    dirs = [(-1,0),(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1)]
    valid = np.isfinite(z)
    z0 = np.where(valid, z, 0).astype(np.float32)
    phi = np.zeros_like(z, dtype=np.float32)
    psi = np.zeros_like(z, dtype=np.float32)
    for dr, dc in dirs:
        step = cellsize * np.hypot(dr, dc)
        mtu = np.full_like(z, -np.inf, dtype=np.float32)
        mtd = np.full_like(z, np.inf, dtype=np.float32)
        for k in range(1, L_cells + 1):
            zs = np.roll(z0, shift=(dr * k, dc * k), axis=(0, 1))
            vs = np.roll(valid, shift=(dr * k, dc * k), axis=(0, 1))
            if dr > 0:   vs[:dr*k, :] = False
            elif dr < 0: vs[dr*k:, :] = False
            if dc > 0:   vs[:, :dc*k] = False
            elif dc < 0: vs[:, dc*k:] = False
            ta = np.where(vs, (zs - z0) / (k * step), np.nan).astype(np.float32)
            np.fmax(mtu, ta, out=mtu, where=vs)
            np.fmin(mtd, ta, out=mtd, where=vs)
        phi += (np.pi / 2 - np.arctan(np.where(np.isfinite(mtu), mtu, 0))).astype(np.float32)
        psi += (np.pi / 2 + np.arctan(np.where(np.isfinite(mtd), mtd, 0))).astype(np.float32)
    phi = np.degrees(phi / 8).astype(np.float32)
    psi = np.degrees(psi / 8).astype(np.float32)
    phi[~valid] = np.nan; psi[~valid] = np.nan
    return phi, psi


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

def resolve_tiles(spec: str) -> list[Path]:
    """Resolve a glob (relative to repo root) OR comma-separated paths."""
    if "," in spec:
        return [(Path(p.strip()) if Path(p.strip()).is_absolute() else ROOT / p.strip())
                for p in spec.split(",")]
    p = Path(spec)
    if p.is_absolute():
        return sorted(Path(p.anchor).glob(str(p.relative_to(p.anchor)).replace("\\", "/")))
    return sorted(ROOT.glob(spec))


def build(
    tiles: list[Path],
    *,
    x0: float, y0: float, x1: float, y1: float,
    res: float, sfx: str, dst_crs: str,
    src_crs: str | None = None,
    merge_path: Path | None = None,
    skip_existing: bool = True,
    out_dir: Path | None = None,
    dem_method: str = "delaunay",
    openness_only: bool = False,
    overview: bool = True,
) -> None:
    W = int(round((x1 - x0) / res))
    H = int(round((y1 - y0) / res))
    transform = from_origin(x0, y1, res, res)
    if out_dir is None:
        out_dir = path_for("derived") / sfx / "derived"
    out_dir.mkdir(parents=True, exist_ok=True)
    # Files inside the suffix subdir keep the full suffix in their name so they
    # remain self-describing if pulled out of the directory.
    def out(stem: str, ext: str = "tif") -> Path:
        return out_dir / f"{stem}_{sfx}.{ext}"
    print(f"\n=== {sfx} ===  grid {W}x{H} @ {res} m  CRS={dst_crs}  tiles={len(tiles)}")
    try:
        _shown = out_dir.resolve().relative_to(ROOT)
    except ValueError:  # output outside the repo (e.g. H:\lidar county stacks)
        _shown = out_dir
    print(f"  output dir: {_shown}")

    # 0) Merge (and optionally reproject + crop) if multiple inputs or reproj needed.
    if len(tiles) == 1 and src_crs is None:
        las_path = tiles[0]
    else:
        if merge_path is None:
            merge_path = path_for("source") / "westernpa" / f"_merged_{sfx}.las"
        if merge_path.exists() and skip_existing:
            print(f"  merge: reusing existing {merge_path.name}")
        else:
            stages: list = [{"type": "readers.las", "filename": str(p)} for p in tiles]
            if src_crs:
                stages.append({"type": "filters.reprojection",
                               "in_srs": src_crs, "out_srs": dst_crs})
            stages.append({"type": "filters.crop",
                           "bounds": f"([{x0},{x1}],[{y0},{y1}])"})
            # offset:auto recomputes header offset from the data so large UTM
            # coords don't overflow int32 when the source offset is 0 (seen on
            # some 3DEP tiles, e.g. TX zone-14 northings ~3.3e6). scale 0.01 (1 cm)
            # keeps scaled values well inside int32 for any 3 km block.
            # NOTE: do NOT forward source VLRs ("forward":"all"). Some 3DEP tiles
            # (e.g. TX West Central B4) carry a malformed vendor VLR that, once
            # copied into the merged LAS, makes PDAL reject the re-read with
            # "VLR size too large -- flows into point data". We set CRS (a_srs),
            # scale, offset, and format explicitly, so forwarding is unnecessary.
            stages.append({"type": "writers.las", "filename": str(merge_path),
                           "minor_version": 4, "dataformat_id": 7, "a_srs": dst_crs,
                           "compression": "false",
                           "offset_x": "auto", "offset_y": "auto", "offset_z": "auto",
                           "scale_x": 0.01, "scale_y": 0.01, "scale_z": 0.01})
            run_pdal(stages, label=f"merge_{sfx}")
            print(f"  merged: {merge_path.stat().st_size/1e9:.2f} GB")
        las_path = merge_path

    # 1) DEM
    #   delaunay -> faceraster gives a gap-free TIN DEM but holds the whole
    #   triangulation in RAM; on dense QL1 3DEP 3x3 mosaics (~200M ground pts,
    #   multi-GB) it dies with "bad allocation". For those, dem_method="gdal"
    #   uses writers.gdal IDW, which streams points into cells (low memory) and
    #   fills small gaps via window_size.
    dem_path = out("dem")
    if not (dem_path.exists() and skip_existing):
        ground = [
            {"type": "readers.las", "filename": str(las_path)},
            {"type": "filters.range", "limits": "Classification[2:2]"},
        ]
        if dem_method == "gdal":
            stages = ground + [
                {"type": "writers.gdal", "filename": str(dem_path),
                 "output_type": "idw", "resolution": res,
                 "origin_x": x0, "origin_y": y0, "width": W, "height": H,
                 "window_size": 3, "data_type": "float32"},
            ]
        else:
            stages = ground + [
                {"type": "filters.delaunay"},
                {"type": "filters.faceraster",
                 "resolution": res, "origin_x": x0, "origin_y": y0,
                 "width": W, "height": H},
                {"type": "writers.raster", "filename": str(dem_path),
                 "data_type": "float32"},
            ]
        run_pdal(stages, label=f"dem_{sfx}")
    dem = read_tif(dem_path)
    print(f"  DEM: nan={100*np.isnan(dem).mean():.2f}%  "
          f"z={np.nanmin(dem):.1f}..{np.nanmax(dem):.1f} m")

    # openness_only: skip the full analytical stack; emit just openness pos/neg
    # (Yokoyama) from the DEM. Used for the lean Permian annotation grids.
    if openness_only:
        op_pos, op_neg = openness(dem, L_cells=int(25 / res), cellsize=res)
        write_tif(out("openness_pos"), op_pos, transform=transform, crs=dst_crs)
        write_tif(out("openness_neg"), op_neg, transform=transform, crs=dst_crs)
        print(f"  openness_only: wrote openness_pos + openness_neg for {sfx}")
        return

    # 2) DSM + CHM
    dsm_path = out("dsm")
    if not (dsm_path.exists() and skip_existing):
        run_pdal([
            {"type": "readers.las", "filename": str(las_path)},
            {"type": "filters.range", "limits": "ReturnNumber[1:1]"},
            {"type": "writers.gdal", "filename": str(dsm_path),
             "output_type": "max", "resolution": res,
             "origin_x": x0, "origin_y": y0, "width": W, "height": H,
             "data_type": "float32"},
        ], label=f"dsm_{sfx}")
    dsm = read_tif(dsm_path)
    chm = np.where(np.isnan(dsm) | np.isnan(dem), np.nan,
                   np.maximum(dsm - dem, 0)).astype(np.float32)
    write_tif(out("chm"), chm, transform=transform, crs=dst_crs)

    # 3) Density + intensity (chunked laspy pass -> bounded RAM on multi-GB merges;
    #    laspy.read() would pull all ~200M pts of a dense QL1 3x3 into memory at once).
    print("  reading LAS for density + intensity...")
    density_flat = np.zeros(H * W, dtype=np.int64)
    sum_i = np.zeros(H * W, dtype=np.float64)
    cnt = np.zeros(H * W, dtype=np.float64)
    with laspy.open(str(las_path)) as lf:
        for pts in lf.chunk_iterator(5_000_000):
            cls = np.asarray(pts.classification)
            gm = cls == 2
            if not gm.any():
                continue
            xs = np.asarray(pts.x)[gm]; ys = np.asarray(pts.y)[gm]
            iv = np.asarray(pts.intensity).astype(np.float64)[gm]
            col = np.floor((xs - x0) / res).astype(np.int64)
            row = np.floor((y1 - ys) / res).astype(np.int64)
            ok = (col >= 0) & (col < W) & (row >= 0) & (row < H)
            fi = row[ok] * W + col[ok]
            density_flat += np.bincount(fi, minlength=H * W)
            sum_i += np.bincount(fi, weights=iv[ok], minlength=H * W)
            cnt += np.bincount(fi, minlength=H * W)
    density = density_flat.reshape(H, W).astype(np.uint16)
    write_tif(out("ground_density"), density,
              transform=transform, crs=dst_crs, dtype="uint16", nodata=0)
    mean_i = np.full(H * W, np.nan, dtype=np.float32)
    with np.errstate(invalid="ignore"):
        np.divide(sum_i, cnt, out=mean_i, where=cnt > 0)
    write_tif(out("intensity_ground"), mean_i.reshape(H, W),
              transform=transform, crs=dst_crs)
    del density_flat, sum_i, cnt, mean_i, density

    # 4) WBT hillshade + slope
    import whitebox
    wbt = whitebox.WhiteboxTools()
    wbt.set_working_dir(str(out_dir.resolve()))
    wbt.set_verbose_mode(False)
    wbt.hillshade(dem=f"dem_{sfx}.tif", output=f"hillshade_{sfx}.tif",
                  azimuth=315.0, altitude=45.0)
    wbt.slope(dem=f"dem_{sfx}.tif", output=f"slope_{sfx}.tif", units="degrees")
    print(f"  wrote hillshade_{sfx} + slope_{sfx}")

    # 5) Python derivatives
    # Roughness: stdev of DEM in 5x5 window.
    WIN = 5
    k = np.ones((WIN, WIN), dtype=np.float32)
    v = np.isfinite(dem).astype(np.float32)
    z0 = np.where(v.astype(bool), dem, 0).astype(np.float32)
    s = ndi.convolve(z0, k, mode="nearest")
    s2 = ndi.convolve(z0 * z0, k, mode="nearest")
    n = ndi.convolve(v, k, mode="nearest")
    var = np.where(n > 1, (s2 - s * s / np.maximum(n, 1)) / np.maximum(n - 1, 1), np.nan)
    rough = np.sqrt(np.clip(var, 0, None)).astype(np.float32)
    rough[n < WIN * WIN] = np.nan
    write_tif(out("roughness_5"), rough, transform=transform, crs=dst_crs)

    rk = disk_kernel(10 / res)
    lr = (_nanmax_disk(dem, rk) - _nanmin_disk(dem, rk)).astype(np.float32)
    write_tif(out("local_relief_10"), lr, transform=transform, crs=dst_crs)

    for size in (3, 5, 11, 25):
        valid = np.isfinite(dem).astype(np.float32)
        z0 = np.where(valid.astype(bool), dem, 0).astype(np.float32)
        sm = uniform_filter(z0, size=size, mode="nearest")
        sc = uniform_filter(valid, size=size, mode="nearest")
        smooth = np.where(sc > 0, sm / sc, np.nan)
        lrm = (dem - smooth).astype(np.float32)
        write_tif(out(f"lrm_{size}"), lrm, transform=transform, crs=dst_crs)

    def tpi(z: np.ndarray, r_m: float) -> np.ndarray:
        return (z - nanmean_filter(z, disk_kernel(r_m / res))).astype(np.float32)

    write_tif(out("tpi_05"), tpi(dem, 5.0),  transform=transform, crs=dst_crs)
    t15 = tpi(dem, 15.0)
    write_tif(out("tpi_15"), t15,            transform=transform, crs=dst_crs)
    write_tif(out("tpi_25"), tpi(dem, 25.0), transform=transform, crs=dst_crs)
    gy, gx = np.gradient(t15, res)
    write_tif(out("tpi_grad_mag"), np.hypot(gx, gy).astype(np.float32),
              transform=transform, crs=dst_crs)
    write_tif(out("tpi_grad_dir"),
              (np.degrees(np.arctan2(gx, -gy)) % 360).astype(np.float32),
              transform=transform, crs=dst_crs)

    print("  openness ...")
    op_pos, op_neg = openness(dem, L_cells=int(25 / res), cellsize=res)
    write_tif(out("openness_pos"), op_pos, transform=transform, crs=dst_crs)
    write_tif(out("openness_neg"), op_neg, transform=transform, crs=dst_crs)

    if not overview:
        print(f"=== {sfx} DONE (no overview) ===")
        return

    # 6) Overview PNG — stems are looked up via out() which adds the suffix.
    panels = [
        ("hillshade",        "hillshade",           "gray",   (None, None)),
        ("dem",              "DEM (m)",             "terrain",(None, None)),
        ("slope",            "slope (deg)",         "magma",  (0, 30)),
        ("intensity_ground", "ground intensity",    "cividis",(None, None)),
        ("ground_density",   "ground density",      "viridis",(0, 8)),
        ("chm",              "CHM (m)",             "Greens", (0, 30)),
        ("lrm_5",            "LRM 5",               "RdBu_r", (-0.6, 0.6)),
        ("lrm_11",           "LRM 11",              "RdBu_r", (-0.8, 0.8)),
        ("tpi_15",           "TPI 15 m",            "RdBu_r", (-0.5, 0.5)),
        ("openness_pos",     "openness_pos",        "viridis",(None, None)),
        ("openness_neg",     "openness_neg",        "viridis",(None, None)),
        ("local_relief_10",  "local relief (10 m)", "magma",  (0, 3)),
    ]
    fig, axes = plt.subplots(3, 4, figsize=(20, 18))
    for ax, (stem, title, cmap, lim) in zip(axes.ravel(), panels):
        a = read_tif(out(stem))
        kw = {"cmap": cmap, "extent": [x0, x1, y0, y1]}
        if lim[0] is not None:
            kw["vmin"], kw["vmax"] = lim
        im = ax.imshow(a, **kw)
        ax.set_title(title, fontsize=10)
        ax.set_xticks([]); ax.set_yticks([])
        plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.suptitle(f"{sfx} — {res:g} m derivative stack", fontsize=14)
    fig.tight_layout(rect=[0, 0, 1, 0.98])
    fig.savefig(out("tile_overview", "png"), dpi=120, bbox_inches="tight")
    plt.close(fig)
    print(f"  wrote tile_overview_{sfx}.png")
    print(f"=== {sfx} DONE ===\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tiles", required=True,
                    help="Glob (relative to repo root) or comma-separated paths")
    ap.add_argument("--bbox", required=True, help="X0,Y0,X1,Y1 in target CRS (m)")
    ap.add_argument("--suffix", required=True, help="Output suffix (e.g. 9t_1m)")
    ap.add_argument("--res", type=float, default=1.0)
    ap.add_argument("--crs", default=DST_CRS, help=f"Target CRS (default {DST_CRS})")
    ap.add_argument("--src-crs", default=None,
                    help="Source CRS for reprojection (omit if source already in target CRS)")
    ap.add_argument("--merge-path", default=None,
                    help="Optional path for the intermediate merged LAS")
    ap.add_argument("--overwrite", action="store_true",
                    help="Rebuild outputs that already exist")
    ap.add_argument("--out-dir", default=None,
                    help="Explicit output directory (default: data/derivatives/<suffix>/)")
    ap.add_argument("--dem-method", default="delaunay", choices=["delaunay", "gdal"],
                    help="DEM interpolation: delaunay (TIN, high RAM) or gdal (IDW, streams — use for dense QL1)")
    args = ap.parse_args()

    tiles = resolve_tiles(args.tiles)
    if not tiles:
        print(f"no tiles matched: {args.tiles}", file=sys.stderr)
        return 1
    x0, y0, x1, y1 = (float(v) for v in args.bbox.split(","))
    merge = Path(args.merge_path) if args.merge_path else None
    build(tiles, x0=x0, y0=y0, x1=x1, y1=y1,
          res=args.res, sfx=args.suffix, dst_crs=args.crs,
          src_crs=args.src_crs, merge_path=merge,
          skip_existing=(not args.overwrite),
          out_dir=Path(args.out_dir) if args.out_dir else None,
          dem_method=args.dem_method)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### 4. Derivatives -> RRIM
`notebooks/wellsight_v2/s1_build/_make_rrim.py` (149 lines, sha1 afa8fa0fb7)

```python
"""Red Relief Image Map (RRIM) for a WellSight tile.

Classic Chiba et al. (2008) recipe: a red-tinted *slope* layer multiplied over a
*differential-openness* base (ridges bright, valleys/pits dark). Uses the openness
rasters already produced by the derivatives pipeline (no recompute). An optional
--simple mode swaps the openness base for a Local Relief Model base, reproducing
Auld-Thomas' (2022) patent-free "Simple Red Relief".

Refs (PDFs in literature/papers/, logged in literature/CITATIONS.md):
  Chiba, Kaneta & Suzuki 2008 — Red Relief Image Map, IAPRS XXXVII.
  Auld-Thomas 2022 — "A Recipe for Simple Red Relief".

Outputs (into the tile's derivative dir, data/<area>/derived/<res>/):
  rrim_<tile>_1m.tif    georeferenced 3-band uint8 RGB
  plus a downsampled preview PNG next to it for quick viewing.
"""
import argparse
import os
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import path_for

sys.stdout.reconfigure(errors="replace")

# --- Simple Red Relief color stops (Auld-Thomas 2022), reused as the RRIM palette ---
TEAL = np.array([0, 158, 162], float)     # concave  (valley / pit)  -> depression tint
GRAY = np.array([138, 138, 138], float)   # flat
YELLOW = np.array([254, 255, 172], float) # convex   (ridge)         -> ridge tint
WHITE = np.array([255, 255, 255], float)  # slope 0  (flat)
RED = np.array([182, 39, 0], float)       # slope high (steep)       -> vivid red


def _read(path, out_shape=None):
    with rasterio.open(path) as ds:
        a = ds.read(1, out_shape=out_shape, resampling=Resampling.bilinear).astype("float32")
        a = np.where(a == ds.nodata, np.nan, a)
        return a, ds.profile


def _diverge(t, neg_color, pos_color, mid_color):
    """t in [-1,1] -> RGB via mid->neg (t<0) / mid->pos (t>0). Returns (...,3)."""
    t = t[..., None]
    lo = mid_color + (neg_color - mid_color) * (-t)   # t<0
    hi = mid_color + (pos_color - mid_color) * (t)    # t>=0
    return np.where(t < 0, lo, hi)


def build_rrim(tile_dir, tile, simple=False, slope_hi=40.0, do_pct=98.0,
               base_brightness=18.0, suffix="1m"):
    # Input filenames are `<name>_<tile>_<suffix>.tif` — suffix is "1m" for the
    # data_3x3 build, "05" for the native 0.5 m 9t stack (slope_9t_05.tif, etc.).
    slope, prof = _read(os.path.join(tile_dir, f"slope_{tile}_{suffix}.tif"))
    valid = np.isfinite(slope)

    if simple:
        # Local Relief Model base (Simple Red Relief). Prefer the 11-cell LRM.
        lrm_path = os.path.join(tile_dir, f"lrm_11_{tile}_{suffix}.tif")
        base_raw, _ = _read(lrm_path)
        dlim = np.nanpercentile(np.abs(base_raw), do_pct)
        t = np.clip(base_raw / dlim, -1, 1)
        base_label = "LRM-11 (Simple Red Relief)"
    else:
        op, _ = _read(os.path.join(tile_dir, f"openness_pos_{tile}_{suffix}.tif"))
        on, _ = _read(os.path.join(tile_dir, f"openness_neg_{tile}_{suffix}.tif"))
        do = (op - on) / 2.0                    # differential openness (deg)
        valid &= np.isfinite(op) & np.isfinite(on)
        dlim = np.nanpercentile(np.abs(do[np.isfinite(do)]), do_pct)
        t = np.clip(do / dlim, -1, 1)
        base_label = f"differential openness (±{dlim:.2f} deg)"

    t = np.nan_to_num(t, nan=0.0)
    base = _diverge(t, TEAL, YELLOW, GRAY) + base_brightness
    base = np.clip(base, 0, 255)

    # red slope overlay: 0 deg -> white, slope_hi -> vivid red
    u = np.clip(np.nan_to_num(slope, nan=0.0) / slope_hi, 0, 1)[..., None]
    slope_rgb = WHITE + (RED - WHITE) * u

    rrim = base * slope_rgb / 255.0             # multiply blend
    rrim = np.clip(rrim, 0, 255)
    rrim[~valid] = 255.0                        # nodata -> white
    rrim = rrim.astype("uint8")

    return rrim, prof, base_label, dlim, slope_hi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tile", default="613590")
    ap.add_argument("--dir", default=None,
                    help="derivative dir holding the inputs "
                         "(default: <area-major dir for --tile at --suffix>)")
    # 613590 and 9t both hold a 05 stack; the 1m block builds (607594, 610594,
    # 610605, 616593) need --suffix 1m explicitly.
    ap.add_argument("--suffix", default="05",
                    help="input resolution suffix: '05' (0.5 m) or '1m' (block builds)")
    ap.add_argument("--simple", action="store_true", help="LRM base (Simple Red Relief)")
    ap.add_argument("--slope-hi", type=float, default=40.0)
    args = ap.parse_args()

    # Area-major layout: data/<area>/derived/<res>/. Resolved through path_for so
    # a future directory move stays one edit in config/paths.toml. The old default
    # was the pre-2026-08-13 path data/derivatives/tiles/data_3x3/<region>/<tile>,
    # which no longer exists.
    if args.dir is None:
        args.dir = str(path_for("derived") / args.tile / "derived" / args.suffix)

    rrim, prof, base_label, dlim, shi = build_rrim(
        args.dir, args.tile, simple=args.simple, slope_hi=args.slope_hi,
        suffix=args.suffix)
    H, W, _ = rrim.shape
    base = "simple" if args.simple else "openness"
    out_tif = os.path.join(args.dir, f"rrim_{base}_{args.tile}_{args.suffix}.tif")

    prof.update(count=3, dtype="uint8", nodata=None, compress="deflate",
                predictor=2, tiled=True, blockxsize=512, blockysize=512, photometric="RGB")
    with rasterio.open(out_tif, "w", **prof) as ds:
        for b in range(3):
            ds.write(rrim[:, :, b], b + 1)
    sz = os.path.getsize(out_tif) / 1e6
    print(f"wrote {out_tif}  ({W}x{H}, {sz:.1f} MB)  base={base_label}  slope_hi={shi}")

    # preview PNG (downsampled) next to the tif
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        step = max(1, int(max(H, W) / 1600))
        prev = rrim[::step, ::step]
        fig, ax = plt.subplots(figsize=(9, 9))
        ax.imshow(prev)
        ax.set_xticks([]); ax.set_yticks([])
        ax.set_title(f"RRIM · {args.tile} ({args.suffix}) · {base_label}", fontsize=11)
        out_png = os.path.join(args.dir, f"rrim_{base}_{args.tile}_{args.suffix}_preview.png")
        fig.savefig(out_png, dpi=130, bbox_inches="tight")
        plt.close(fig)
        print(f"wrote {out_png}  ({prev.shape[1]}x{prev.shape[0]})")
    except Exception as e:
        print("preview skipped:", type(e).__name__, e)


if __name__ == "__main__":
    main()
```
