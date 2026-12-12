"""Build docs/handoff/lidar_laz_to_rrim_pipeline.md: the WellSight .laz -> RRIM pipeline in one file for an outside reviewer.

The narrative and the run commands are written here; the code sections are pasted VERBATIM from the scripts the project
actually runs, so the document cannot drift from the code. Re-run after any change to those scripts.
Run: python tools/build_laz_rrim_handoff.py
"""
import argparse
import datetime as dt
import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/handoff/lidar_laz_to_rrim_pipeline.md"
SOURCES = [
    ("1a. Download, USGS original LAZ (rockyweb)", "notebooks/wellsight/fetch/_fetch_pa_laz.py"),
    ("1b. Download, fallback: rebuild tiles from the AWS copy", "tools/fetch_lidar_aws_pa.py"),
    ("2. Shared helpers: paths, CRS, PDAL CLI wrapper, GeoTIFF I/O", "notebooks/wellsight_v2/_common.py"),
    ("3. LAZ -> DEM, DSM, CHM and the derivative stack (incl. openness)", "notebooks/wellsight_v2/s1_build/_build_derivatives.py"),
    ("4. Derivatives -> RRIM", "notebooks/wellsight_v2/s1_build/_make_rrim.py"),
    ("5. Driver: one command, .laz -> RRIM", "notebooks/wellsight_v2/s1_build/_run_lidar_to_rrim.py"),
]

HEAD = """# WellSight lidar pipeline: from `.laz` download to RRIM

Generated {date} by `tools/build_laz_rrim_handoff.py` from git commit `{commit}`{dirty}. **Do not edit by hand**; re-run the builder.
Written for an outside agent to review. The code sections at the end are verbatim copies of the scripts the project runs.

## 0. What this pipeline is for
WellSight looks for orphaned and abandoned oil-well sites (reserve pits, pads, lease roads) under forest canopy in western
Pennsylvania, using airborne lidar. This document covers only the front end: getting the point cloud and turning it into the
terrain rasters the detectors use, ending in a Red Relief Image Map (RRIM, Chiba et al. 2008). Detection models are out of scope.

## 1. Data
| item | value |
|---|---|
| Survey | USGS 3DEP `PA_WesternPA_2019_D20` (work unit `PA_WesternPA_2_2019`), QL1/QL2 aerial lidar, 2019 |
| Tiles | 1.5 km x 1.5 km LAZ, named `USGS_LPC_PA_WesternPA_2019_D20_17T<sq><eee><nnn>.laz` (`<sq>` is the MGRS 100 km square: `PF` south of northing 4,600,000, `PG` north of it); `eee`/`nnn` are the UTM easting/northing of the lower-left corner in km (truncated, minus 4,000 for northing) |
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
 3 _build_derivatives.py  (PDAL CLI via subprocess, numpy/scipy; repo .venv)
   crop          ── one PDAL process per tile: readers.las → filters.crop (+20 m) → drop Withheld → temp LAS
   DEM           ── class 2 → filters.delaunay → filters.faceraster (float32)
   DSM, CHM      ── ReturnNumber 1 → writers.gdal max ; CHM = max(DSM − DEM, 0)
   density, intensity of ground returns ── writers.gdal, binmode
   MODEL INPUT   ── lrm_25, lrm_5, slope (5x5 Florinsky), tpi_05, openness_pos, openness_neg, roughness_11 → features_<sfx>.tif
   other         ── hillshade (Horn), roughness_5, roughness_11_clean, local_relief_10, lrm_3/11, tpi_15/25, TPI gradient
   optional      ── --extras: dem_breached, dem_filled, depth_in_sink (WhiteboxTools), svf, geomorphons
                                                                    │
 4 _make_rrim.py  ── differential openness (pos − neg)/2 as base × red slope tint ──► rrim_openness_<tile>_<res>.tif (+ preview PNG)
```

**One command** (section 5 of the code; calls steps 1b, 3 and 4):
```bash
python notebooks/wellsight_v2/s1_build/_run_lidar_to_rrim.py --tile 606605 --with-extras
```

## 3. Exact runs (most recent, 2026-12-08/09)
These tiles were built with the builder BEFORE the 2026-12-09 rework (commit c046e33; see the `_c046e33` copy of this document).
Four blind test tiles, 0.5 m, each grown by a 100 m margin (610608 has no lidar north of its edge, so no north margin):
```bash
# one tile shown; the others differ only in --tiles/--bbox/--suffix/--out-dir
python notebooks/wellsight_v2/s1_build/_build_derivatives.py \\
    --tiles "data/_source/lidar/westernpa/USGS_LPC_PA_WesternPA_2019_D20_17TPG60[467]60[356].laz" \\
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
   without one. Radius L = 25 m, 8 directions. Cells outside the raster are ignored, so openness within 25 m of an edge
   sees a shortened horizon.
5. **Resolution**: 0.5 m for detection tiles; 1 m for older blocks. The pipeline takes `--res`.
6. **Edges**: a 100 m margin is added before computing neighbourhood filters, then the scoring area is the inner tile.
7. **`_fetch_pa_laz.py`** once accepted short files when the server closed early, and could loop on HTTP 416 when resuming.
   Both fixed 2026-12-09.
8. Literature for each derivative is listed in `literature/CITATIONS.md` (Hesse 2010 LRM; Yokoyama 2002 openness; Chiba 2008 RRIM;
   Auld-Thomas 2022 Simple Red Relief).
9. **Rebuilding with the current code does not reproduce an old DEM bit for bit**: the triangulation breaks ties by how coordinates are
   stored, so a few cells in 100,000 differ by up to a few centimetres. Edges also differ, because of the new 20 m buffer.
10. **Tested 2026-12-09** (`docs/iterations/deriv_builder_rework.md`): seven model channels bit-identical from the 9t DEM; one full
    606605 run (154 s with extras); one AWS tile rebuild. The optional layers have not been run on other areas, and the breach
    cost cap and geomorphon angle are untuned.

## 5. Environment
| tool | how it is called |
|---|---|
| PDAL | **CLI only** (`pdal pipeline <json>` via `subprocess`); the Python bindings do not work in this environment |
| WhiteboxTools | `whitebox` Python package (optional layers only) |
| Python | builder: repo `.venv`, with the `pdal` CLI on PATH; AWS tool: `py` (laspy, pyproj, requests) |
| OS | Windows 11 |

## 6. Code (verbatim)
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default=None, help="git commit to read the scripts from (default: the files on disk now)")
    a = ap.parse_args()
    if a.ref:
        commit = subprocess.run(["git", "rev-parse", "--short", a.ref], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        when = subprocess.run(["git", "log", "-1", "--format=%ad", "--date=short", a.ref], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        dirty = f" (scripts read from that commit, dated {when}; working-tree changes after it are NOT included)"
        out = OUT.with_name(f"{OUT.stem}_{commit}{OUT.suffix}")
    else:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        changed = subprocess.run(["git", "status", "--porcelain", "--"] + [s for _, s in SOURCES], cwd=ROOT,
                                 capture_output=True, text=True).stdout.rstrip()  # rstrip: lstrip ate the first status column, so l[3:] lost a letter
        dirty = (" plus uncommitted changes in: " + ", ".join(f"`{l[3:]}`" for l in changed.splitlines())) if changed else ""
        out = OUT
    parts = [HEAD.format(date=dt.date.today().isoformat(), commit=commit, dirty=dirty)]
    for title, rel in SOURCES:
        if a.ref:
            r = subprocess.run(["git", "show", f"{a.ref}:{rel}"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
            if r.returncode:
                parts.append(f"\n### {title}\n`{rel}`: **not in commit {commit}** (created later).\n")
                continue
            src = r.stdout
        else:
            src = (ROOT / rel).read_text(encoding="utf-8")
        sha = hashlib.sha1(src.encode()).hexdigest()[:10]
        parts.append(f"\n### {title}\n`{rel}` ({len(src.splitlines())} lines, sha1 {sha})\n\n```python\n{src.rstrip()}\n```\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(parts), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size / 1e3:.0f} kB)")

if __name__ == "__main__":
    main()
