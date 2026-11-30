"""Which lidar area the NISAR scripts run on: 9t (default), 613590, mkf (McKean) or warren.

Every NISAR script imports this before it builds its paths. Pick the area with
`--area <tag>` on the command line (removed from sys.argv here, so each script's own
argparse never sees it) or with the NISAR_AREA environment variable.

    python nisar/code/s1_build/_fetch_nisar_gslc_window_9t.py --area 613590

The script names keep their `_9t` ending (they were written for 9t). Output names carry
the area tag, so 9t outputs are named exactly as before.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NISAR_ROOT = HERE.parent                     # the nisar/ folder: code/, results/, derived/, sentinel1/, docs/ ...
# `_common` (shared project code) stays in notebooks/wellsight_v2; the scripts in nisar/code import it from here
sys.path.insert(0, str(NISAR_ROOT.parent / "notebooks" / "wellsight_v2"))
from _common import path_for  # noqa: E402

# area tag -> (area directory under data/, 1 m derivative suffix)
AREAS = {
    "9t": ("9t", "9t_1m"),
    "613590": ("613590", "613590_1m"),
    "mkf": ("mckean/mkf", "mkf_1m"),
    "warren": ("warren", "warren_1m"),
}


def _pick() -> str:
    if "--area" in sys.argv:
        i = sys.argv.index("--area")
        tag = sys.argv[i + 1]
        del sys.argv[i:i + 2]
        os.environ["NISAR_AREA"] = tag     # so modules imported later agree
        return tag
    return os.environ.get("NISAR_AREA", "9t")


TAG = _pick()
AREA_KEY = TAG                               # folder name under nisar/results and nisar/derived (9t, 613590, mkf, warren)
if TAG not in AREAS:
    raise SystemExit(f"unknown area {TAG!r}; use one of {sorted(AREAS)}")


def _pick_stack() -> str:
    """`--slc` reads the lidar-placed SLC stack instead of NASA's GSLC (9t and 613590).
    Not `--stack`: the lidar-match script already owns that flag."""
    if "--slc" in sys.argv:
        sys.argv.remove("--slc")
        os.environ["NISAR_STACK"] = "slc"
        return "slc"
    return os.environ.get("NISAR_STACK", "gslc")


STACK = _pick_stack()
if STACK not in ("gslc", "slc"):
    raise SystemExit(f"unknown stack {STACK!r}; use gslc or slc")
if STACK == "slc" and TAG in ("mkf", "warren"):
    raise SystemExit("the lidar-placed SLC stack exists for 9t and 613590 only")
DATA = path_for("data") / AREAS[TAG][0]
D1M = DATA / "derived" / "1m" / ("full" if TAG == "warren" else "")
SFX = AREAS[TAG][1]
NISAR_DERIVED = NISAR_ROOT / "derived" / AREA_KEY    # git-ignored rasters; only the index CSVs are tracked
NISAR_RESULTS = NISAR_ROOT / "results" / AREA_KEY
GSLC = NISAR_DERIVED / ("nisar_slc_lidar_5m" if STACK == "slc" else "nisar_gslc_5m")
# Window index of the stack in use. The lidar-placed stack has its own index and its outputs
# carry the tag `9t_slc`, so they sit beside the GSLC results without overwriting them.
INDEX = GSLC / (f"nisar_slc_lidar_index_{TAG}.csv" if STACK == "slc" else f"nisar_gslc_window_index_{TAG}_5m.csv")
if STACK == "slc":
    TAG = f"{TAG}_slc"
RSLC = NISAR_DERIVED / "nisar_rslc_window"
RESULTS = NISAR_RESULTS
# DEP oil and gas locations. Venango areas keep the Venango export the 9t results used;
# McKean takes the statewide export of the same date (2026-04, same columns).
_DEP = path_for("data") / "_source" / "reference" / "dep_wells"
WELLS = _DEP / ("oil_gas_locations.gpkg" if TAG in ("mkf", "warren") else "venango_wells_all.gpkg")
# NASA granules that sit far from where the rest of their track puts the ground. Each one
# matches no other date of its track at any shift inside the window, in every area that
# holds it (checked 2026-10-13, nisar/docs/iterations/nisar_regeocode_plan_9t.md). (date, track).
BAD_DATES = {("2026-07-22", 26), ("2026-09-08", 26)}


# User rule, 2026-11-19 and 2026-11-23: nothing before June 2026 may be used for any finding or result.
# Why: the beta dates (Oct 2025 to Jan 2026) came from older, uncalibrated processing, and every
# fall and winter date was beta, so season and processing level could not be told apart.
# Applied here so every script that picks dates through usable() or usable_stack() obeys it.
DATE_FLOOR = "2026-06-01"
# 2026-11-29 user: "for the moment, relax the rule. I want to see what happens."
# Opt-in only: --beta (or NISAR_BETA=1) drops the floor and tags every output `_beta`, so the
# post-June results are never overwritten. Without the flag nothing changes.
if "--beta" in sys.argv:
    sys.argv.remove("--beta")
    os.environ["NISAR_BETA"] = "1"
BETA = os.environ.get("NISAR_BETA") == "1"
if BETA:
    DATE_FLOOR = "2025-01-01"
    TAG = f"{TAG}_beta"
    if STACK == "slc":   # lidar-placed stack that includes beta lives in its own folder
        GSLC = NISAR_DERIVED / "nisar_slc_lidar_beta_5m"
        INDEX = GSLC / INDEX.name


def usable(idx):
    """Rows of a NISAR window index worth using: on or after DATE_FLOOR, at least half valid, not in BAD_DATES."""
    bad = idx.apply(lambda r: (str(r.date), int(r.track)) in BAD_DATES, axis=1)
    return idx[(idx.date.astype(str) >= DATE_FLOOR) & (idx.valid_fraction >= 0.5) & ~bad]


def usable_stack(idx):
    """Rows to analyse: half-valid dates that are not in BAD_DATES."""
    return usable(idx)      # BAD_DATES are dropped on every stack (before 2026-10-26 the GSLC stack kept 2026-09-08 on track 26)


def lidar(name: str) -> Path:
    """1 m lidar derivative of this area, e.g. lidar('chm') -> .../chm_9t_1m.tif."""
    return D1M / f"{name}_{SFX}.tif"


def bounds(crs: str = "EPSG:32617"):
    """Area extent (from its 1 m DEM, or slope while the DEM is being built) in crs."""
    import rasterio
    from rasterio.warp import transform_bounds
    ref = next(p for p in (lidar("dem"), lidar("slope"), lidar("hillshade")) if p.exists())
    with rasterio.open(ref) as r:
        return transform_bounds(r.crs, crs, *r.bounds)


def wells(crs: str = "EPSG:32617", pad_m: float = 0.0):
    """DEP well records inside the area plus pad_m, in crs."""
    import geopandas as gpd
    x0, y0, x1, y1 = bounds(crs)
    w = gpd.read_file(WELLS).to_crs(crs)
    return w.cx[x0 - pad_m:x1 + pad_m, y0 - pad_m:y1 + pad_m].reset_index(drop=True)


RADAR_EPOCH = 2026.7   # mid-stack decimal year for the NAD83(2011) -> ITRF2014 step


def radar_shift(x: float, y: float) -> tuple[float, float]:
    """(dx, dy) in m that moves a NAD83(2011) UTM 17N point onto the radar grid. Set 2026-11-26.

    The radar grid is WGS84 / UTM 17N, with WGS84 taken as ITRF2014, the same as the re-geocoder.
    PROJ's plain EPSG:6346 -> EPSG:32617 route is a null transform, so it leaves about 1.2 m out.
    Route: 6346 -> 6319 (3-D) -> 7912 at RADAR_EPOCH -> 32617. Uniform to mm across one tile.
    """
    from pyproj import Transformer
    lon, lat = Transformer.from_crs("EPSG:6346", "EPSG:6318", always_xy=True).transform(x, y)
    lo, la, _, _ = Transformer.from_crs("EPSG:6319", "EPSG:7912", always_xy=True).transform(
        lon, lat, 0.0, RADAR_EPOCH)
    X, Y = Transformer.from_crs("EPSG:4326", "EPSG:32617", always_xy=True).transform(lo, la)
    return X - x, Y - y


def to_radar(gdf):
    """Reproject a vector layer onto the radar grid with the NAD83(2011) -> ITRF2014 shift."""
    g = gdf.to_crs("EPSG:6346")
    x0, y0, x1, y1 = g.total_bounds
    dx, dy = radar_shift((x0 + x1) / 2, (y0 + y1) / 2)
    g = g.set_geometry(g.geometry.translate(dx, dy))
    return g.set_crs("EPSG:32617", allow_override=True)
