# WellSight lidar pipeline: from `.laz` download to RRIM

Generated 2026-12-12 by `tools/build_laz_rrim_handoff.py` from git commit `47ab50f3`. **Do not edit by hand**; re-run the builder.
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
python notebooks/wellsight_v2/s1_build/_build_derivatives.py \
    --tiles "data/_source/lidar/westernpa/USGS_LPC_PA_WesternPA_2019_D20_17TPG60[467]60[356].laz" \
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

### 1a. Download, USGS original LAZ (rockyweb)
`notebooks/wellsight/fetch/_fetch_pa_laz.py` (185 lines, sha1 9ca3261872)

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
import random
import re
import sys
import threading
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "wellsight_v2"))
from _common import ROOT

OUT_BASE = ROOT / "data" / "_source" / "lidar"

API = "https://tnmaccess.nationalmap.gov/api/v1/products"

TARGETS = {
    "mkf": dict(
        bbox=(-78.6359, 41.9326, -78.5119, 42.0201),
        area="mckean",
        wanted_project="PA_Northcentral_2019_B19",
    ),
    "9t": dict(
        bbox=(-79.5687, 41.4797, -79.5139, 41.5195),
        area="westernpa",
        wanted_project="PA_WesternPA_2019_D20",
    ),
}


def list_tiles(bbox, wanted_project):
    items, seen, offset = [], set(), 0
    while True:
        url = (f"{API}?datasets=Lidar%20Point%20Cloud%20(LPC)"
               f"&bbox={bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}"
               f"&prodFormats=LAS,LAZ&max=500&offset={offset}")
        for attempt in range(5):
            try:
                r = _session().get(url, timeout=60)
                r.raise_for_status()
                page = r.json()["items"]
                break
            except (requests.RequestException, ValueError, KeyError):
                if attempt == 4:
                    raise
                time.sleep(2 ** attempt + random.random())
        new = [it for it in page if it.get("downloadURL") not in seen]
        if not new:                      # empty page, or the API ignored the offset
            break
        seen.update(it.get("downloadURL") for it in new)
        items += new
        offset += 500
    pat = re.compile(r"USGS Lidar Point Cloud (\S+)")
    keep = []
    for it in items:
        m = pat.search(it.get("title", ""))
        if not m or m.group(1) != wanted_project:
            continue
        keep.append({
            "title": it.get("title"),
            "url": it.get("downloadURL"),
            "size": int(it.get("sizeInBytes", 0)),
        })
    return keep


_local = threading.local()


def _session():
    """One requests.Session per thread, so each worker reuses its TLS connection."""
    if not hasattr(_local, "session"):
        _local.session = requests.Session()
    return _local.session


def download_one(url, dest, expected_size, retries=5, chunk=1 << 20):
    if dest.exists() and dest.stat().st_size == expected_size and expected_size > 0:
        return ("skip", dest.name)
    tmp = dest.with_suffix(dest.suffix + ".part")
    last_err = None
    # 2026-12-09: the server can close a connection mid-file without an error, so
    # r.read() just returns b"" early. Check the size before accepting the file, and
    # resume a short .part with an HTTP Range request instead of starting over.
    for attempt in range(retries):
        try:
            have = tmp.stat().st_size if tmp.exists() else 0
            # A .part at or past the full size cannot be resumed: the Range request
            # would get HTTP 416 on every retry. Drop it and start over.
            if expected_size > 0 and have >= expected_size:
                tmp.unlink()
                have = 0
            headers = {"Range": f"bytes={have}-"} if have else {}
            with _session().get(url, headers=headers, stream=True, timeout=120) as r:
                if r.status_code == 416:  # unknown expected_size: same dead end
                    tmp.unlink(missing_ok=True)
                r.raise_for_status()
                mode = "ab" if have and r.status_code == 206 else "wb"
                with open(tmp, mode) as f:
                    for buf in r.iter_content(chunk):
                        f.write(buf)
            got = tmp.stat().st_size
            if expected_size > 0 and got != expected_size:
                raise IOError(f"short file {got} of {expected_size} bytes")
            tmp.replace(dest)
            return ("ok", dest.name)
        except Exception as e:
            last_err = e
            _local.__dict__.pop("session", None)       # a broken stream can poison it
            wait = min(2 ** attempt, 30)
            resp = getattr(e, "response", None)
            if resp is not None and resp.status_code == 429:
                after = resp.headers.get("Retry-After", "")
                if after.isdigit():
                    wait = max(wait, min(int(after), 120))
            time.sleep(wait + random.random())
    return ("err", f"{dest.name}: {last_err}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2,
                    help="rockyweb answers HTTP 429 under heavier load")
    ap.add_argument("--targets", nargs="+", default=list(TARGETS.keys()))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    jobs = []
    for key in args.targets:
        spec = TARGETS[key]
        tiles = list_tiles(spec["bbox"], spec["wanted_project"])
        dest_dir = OUT_BASE / spec["area"]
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
`tools/fetch_lidar_aws_pa.py` (192 lines, sha1 ea6a6200a9)

```python
"""Rebuild USGS 3DEP Western PA 2019 (D20) 1.5 km LAZ tiles from the public copy on AWS (usgs-lidar-public/PA_WesternPA_2_2019, EPT, EPSG:3857).
Why: rockyweb.usgs.gov is rate limited (HTTP 429) and gave 0.06-0.5 MB/s; the AWS copy gave about 2 MB/s.
Usage: py tools/fetch_lidar_aws_pa.py --urls data/_source/reference/sgl72/sgl72_lidar_tiles.csv   (needs Python with laspy, pyproj, requests: use `py`)
       py tools/fetch_lidar_aws_pa.py --tiles 17TPF634569,17TPF634566
Method (adapted from C:/Users/colto/Documents/GitHub/game/tools/fetch_lidar_aws.py): each tile's point count and extent come from the first 375 bytes of the USGS
LAZ header (HTTP Range request). The tile is cut out of the octree nodes, converted back to EPSG:6346 (the project CRS), rounded to the survey's 0.01 m,
and saved ONLY if the number of points equals USGS's own count. Fields not in the AWS copy (scanner_channel) are left 0; points are in time order.
Verified 2026-12-09 against the USGS original of 17TPF634569 (17,067,160 points, matched in GPS-time/XYZ order): X, Y, Z, intensity, classification,\nflags, scan angle, user data, point source and GPS time equal on 100% of points. KNOWN LOSSES: scanner_channel is 0 (original 1-2); return_number and\nnumber_of_returns of 8 or more wrap to 0-7 in the AWS copy (942 and 6,944 points in that tile, 0.006% / 0.04%), so a 0 there means 8+.
Safe to stop and rerun: finished tiles and downloaded nodes (--cache) are kept.
"""
import argparse, csv, json, re, struct, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import laspy, numpy as np, pyproj, requests
from laspy.vlrs.vlrlist import VLRList

ROOT = Path(__file__).resolve().parents[1]
EPT = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/PA_WesternPA_2_2019/"
USGS = ("https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/PA_WesternPA_2019_D20/PA_WesternPA_2_2019/LAZ/"
        "USGS_LPC_PA_WesternPA_2019_D20_%s.laz")
X0, Y0, WIDTH = -8965171, 4889038, 203256.0   # ept.json bounds of PA_WesternPA_2_2019

ap = argparse.ArgumentParser()
ap.add_argument("--urls", help="CSV with a url column (e.g. sgl72_lidar_tiles.csv); only WesternPA_2019 rows are used")
ap.add_argument("--tiles", help="comma list like 17TPF634569")
ap.add_argument("--out", default=str(ROOT / "data/_source/lidar/westernpa"))
ap.add_argument("--cache", default=str(ROOT / "data/_source/lidar/_aws_cache"))   # under data/_source/**, already gitignored
ap.add_argument("--like", default=str(ROOT / "data/_source/lidar/westernpa/USGS_LPC_PA_WesternPA_2019_D20_17TPF604590.laz"), help="an original tile, for the CRS record")
ap.add_argument("--jobs", type=int, default=8)
a = ap.parse_args()
out, cache = Path(a.out), Path(a.cache)
cache.mkdir(parents=True, exist_ok=True)
out.mkdir(parents=True, exist_ok=True)
LAZ_BACKEND = (laspy.LazBackend.LazrsParallel if laspy.LazBackend.LazrsParallel.is_available()
               else laspy.LazBackend.detect_available()[0])
to_web = pyproj.Transformer.from_crs(6346, 3857, always_xy=True)
to_utm = pyproj.Transformer.from_crs(3857, 6346, always_xy=True)
local, lock = threading.local(), threading.Lock()
got_b, t0 = 0, time.time()
a.size = 1500


def get(url, name):
    """Download once into the cache and return the path."""
    global got_b
    p = cache / name
    if p.exists():
        return p
    for n in range(12):
        try:
            if not hasattr(local, "s"):
                local.s = requests.Session()
            r = local.s.get(url, timeout=60)
            r.raise_for_status()
            if len(r.content) != int(r.headers.get("Content-Length", len(r.content))):
                raise OSError("short read")
            tmp = p.with_name(p.name + f".{threading.get_ident()}.part")
            tmp.write_bytes(r.content)
            tmp.replace(p)
            with lock:
                got_b += len(r.content)
            return p
        except (requests.RequestException, OSError):
            local.__dict__.pop("s", None)
            if n == 11:
                raise
            time.sleep(min(2 ** n, 60))


hier = {}


def nodes(pool, x_min, x_max, y_min, y_max):
    """Every octree node that can hold points of the tile (extent in EPSG:6346)."""
    x, y = to_web.transform([x_min, x_max, x_min, x_max], [y_min, y_min, y_max, y_max])
    x0, x1, y0, y1 = min(x) - 3, max(x) + 3, min(y) - 3, max(y) + 3
    found, todo = [], ["0-0-0-0"]
    while todo:
        new = [k for k in todo if k not in hier]
        for k, p in zip(new, pool.map(lambda k: get(f"{EPT}ept-hierarchy/{k}.json", f"h{k}.json"), new)):
            hier[k] = [(q, v, *map(int, q.split("-")[:3])) for q, v in json.loads(p.read_text()).items()]
        nxt = []
        for k in todo:
            for q, v, d, i, j in hier[k]:
                w = WIDTH / 2 ** d
                if X0 + i * w <= x1 and X0 + (i + 1) * w >= x0 and Y0 + j * w <= y1 and Y0 + (j + 1) * w >= y0:
                    if v == -1:
                        nxt.append(q)
                    elif v > 0:
                        found.append(q)
        todo = nxt
    return found


def build(e, n, paths, want, final):
    """Cut the tile out of the nodes; returns the number of points (saved only when it equals `want`)."""
    with laspy.open(a.like) as f:
        like = f.header
    hd = laspy.LasHeader(point_format=6, version="1.4")
    hd.scales, hd.offsets = like.scales, like.offsets
    hd.vlrs.extend(v for v in like.vlrs if v.user_id == "LASF_Projection")
    # 2026-12-09: the WesternPA originals keep the CRS WKT in an EVLR, not a VLR; without this the tile had no CRS
    hd.evlrs = VLRList(v for v in (like.evlrs or []) if v.user_id == "LASF_Projection")
    hd.global_encoding.wkt = True
    hd.global_encoding.gps_time_type = like.global_encoding.gps_time_type
    parts = []
    wx, wy = to_web.transform([e, e + a.size, e, e + a.size], [n, n, n + a.size, n + a.size])
    for p in paths:
        s = laspy.read(p, laz_backend=LAZ_BACKEND)
        sx, sy = np.asarray(s.x), np.asarray(s.y)
        # cheap cut in the node's own CRS first; reprojection is the slow step
        near = (sx >= min(wx) - 3) & (sx <= max(wx) + 3) & (sy >= min(wy) - 3) & (sy <= max(wy) + 3)
        if not near.any():
            continue
        s = s[near]
        x, y = to_utm.transform(sx[near], sy[near])
        X, Y = np.rint(x * 100).astype(np.int64), np.rint(y * 100).astype(np.int64)   # whole cm, as the survey stores them
        m = (X >= e * 100) & (X < (e + a.size) * 100) & (Y >= n * 100) & (Y < (n + a.size) * 100)
        if not m.any():
            continue
        r = laspy.ScaleAwarePointRecord.zeros(int(m.sum()), header=hd)
        r["X"], r["Y"], r["Z"] = X[m], Y[m], np.rint(np.asarray(s.z)[m] * 100).astype(np.int64)
        for k in ("intensity", "return_number", "number_of_returns", "scan_direction_flag", "edge_of_flight_line", "classification",
                  "user_data", "point_source_id", "gps_time"):
            r[k] = np.asarray(s[k])[m]
        dims = set(s.point_format.dimension_names)
        flags = np.asarray(s["ClassFlags"])[m].astype(np.uint8)
        for bit, k in enumerate(("synthetic", "key_point", "withheld", "overlap")):
            r[k] = (flags >> bit) & 1
        if "ScanChannel" in dims:
            r["scanner_channel"] = np.asarray(s["ScanChannel"])[m]
        r["scan_angle"] = np.rint(np.asarray(s["scan_angle_rank"])[m] / 0.006).astype(np.int16)
        parts.append(r.array)
    if not parts:
        return 0
    pts = np.concatenate(parts)
    if len(pts) != want:
        return len(pts)
    pts = pts[np.argsort(pts["gps_time"], kind="stable")]
    tmp = final.with_name(final.name + ".part")
    with laspy.open(tmp, mode="w", header=hd, do_compress=True, laz_backend=LAZ_BACKEND) as w:
        w.write_points(laspy.ScaleAwarePointRecord(pts, hd.point_format, hd.scales, hd.offsets))
        w.write_evlrs(hd.evlrs)      # the CRS WKT; the writer does not do this by itself
    tmp.replace(final)
    return len(pts)




def header(tile):
    """Grid corner, true extent and point count of the USGS tile from its first 375 header bytes."""
    for n in range(12):
        try:
            r = requests.get(USGS % tile, headers={"Range": "bytes=0-374"}, timeout=60)
            r.raise_for_status()
            b = r.content
            mx, nx, my, ny = struct.unpack("<4d", b[179:211])
            # A partial tile (water, project edge) does not start on the grid, so snap
            # the corner to the 1,500 m grid and keep the true extent for the node search.
            # 1e-4, not 0.01: coordinates are in whole cm, so +0.01 would push x.99 into the next tile
            e, n_ = (int((v + 1e-4) // a.size) * a.size for v in (nx, ny))
            return e, n_, (nx, mx, ny, my), struct.unpack("<Q", b[247:255])[0]
        except (requests.RequestException, struct.error):
            time.sleep(min(2 ** n, 30))
    raise OSError("no header for " + tile)


if a.tiles:
    tiles = a.tiles.split(",")
else:
    with open(a.urls) as f:
        found = [re.search(r"_(17T\w+)\.laz", r["url"]) for r in csv.DictReader(f) if "WesternPA_2019" in r["url"]]
    tiles = [m.group(1) for m in found if m]
tiles = [t for t in tiles if not (out / f"USGS_LPC_PA_WesternPA_2019_D20_{t}.laz").exists()]
print(len(tiles), "tiles to build:", tiles, flush=True)
bad, ok = [], 0
with ThreadPoolExecutor(a.jobs) as pool:
    for t in tiles:
        e, n, extent, want = header(t)
        try:
            ps = list(pool.map(lambda k: get(f"{EPT}ept-data/{k}.laz", k + ".node"), nodes(pool, *extent)))
            m = build(e, n, ps, want, out / f"USGS_LPC_PA_WesternPA_2019_D20_{t}.laz")
        except Exception as ex:
            m = repr(ex)
        good = m == want
        ok += good
        if not good:
            bad.append(t)
        print(f"{ok}/{len(tiles)} {t} {'ok' if good else 'FAILED'}: {m} points, USGS {want}; {got_b / 1e9:.2f} GB, "
              f"{got_b / 1e6 / (time.time() - t0):.2f} MB/s", flush=True)
print(f"finished: {ok} ok, {len(bad)} failed {bad}, {(time.time() - t0) / 60:.0f} min")
sys.exit(1 if bad else 0)
```

### 2. Shared helpers: paths, CRS, PDAL CLI wrapper, GeoTIFF I/O
`notebooks/wellsight_v2/_common.py` (392 lines, sha1 1ff085b8fb)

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
        "num_threads": "all_cpus",
    }
    if bigtiff:
        profile["BIGTIFF"] = "YES"
    return profile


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
```

### 3. LAZ -> DEM, DSM, CHM and the derivative stack (incl. openness)
`notebooks/wellsight_v2/s1_build/_build_derivatives.py` (1066 lines, sha1 669c888e10)

```python
"""Generic LAZ -> derivative-stack builder.

Reads one or more LAS/LAZ tiles, merges + (optionally) reprojects + crops to a
target bbox, classifies ground points, and writes the full WellSight
derivative stack at the chosen resolution. Single entry point that replaced
the older per-area builders (now in ``archive/wellsight/build/``).

Outputs land in ``--out-dir`` (default ``data/<sfx>/derived/``), suffix kept in every
filename so individual files remain self-describing if pulled out:
    features_<sfx>.tif            7-band model stack, order = _dl.DEFAULT_CHANNELS
    dem_<sfx>.tif                 ground DEM      (PDAL delaunay -> faceraster)
    lrm_{5,25}, slope, tpi_05, openness_{pos,neg}, roughness_11   (the 7 model channels)
  full mode also writes:
    dsm_<sfx>.tif, chm_<sfx>.tif  DSM (PDAL writers.gdal max, return 1) and DSM - DEM
    hillshade_<sfx>.tif           Horn hillshade  (315/45), display only
    ground_density_<sfx>.tif      uint16          ground returns per cell
    intensity_ground_<sfx>.tif    float32         mean intensity of ground returns
    roughness_5, roughness_11_clean, local_relief_10, lrm_{3,11}, tpi_{15,25},
    tpi_grad_{mag,dir}, tile_overview_<sfx>.png
  --extras hydro,svf,geomorphons (never part of features_<sfx>.tif):
    dem_breached, dem_filled, depth_in_sink, svf, geomorphons

Points flagged Withheld are dropped before any product is made.

PARITY: the 7 model channels must stay bit-identical to the 9t training rasters
(check with ``tools/check_ml_input_contract.py``). Do not "clean up" their
arithmetic. roughness_{5,11} are the unshifted float32 form on purpose, and slope
is WhiteboxTools' 5x5 Florinsky method reproduced in numpy, not Horn 3x3.

Interpreter: the repo ``.venv`` with the ``pdal`` CLI on PATH.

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
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import matplotlib
matplotlib.use("Agg")          # headless: never open a window for the overview PNG
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from scipy.ndimage import uniform_filter
from scipy.signal import oaconvolve

try:                       # optional speed-ups; the pure NumPy/SciPy paths remain
    from numba import njit
except ImportError:
    njit = None
try:
    import cv2
except ImportError:
    cv2 = None

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import DST_CRS, PDAL_EXE, ROOT, make_profile, read_tif, run_pdal, write_tif, path_for

# Same order as _dl.DEFAULT_CHANNELS (not imported: that would pull in torch).
ML_CHANNELS = ("lrm_25", "lrm_5", "slope", "tpi_05",
               "openness_pos", "openness_neg", "roughness_11")
EXTRAS = ("hydro", "svf", "geomorphons")

CROP_BUFFER_M = 20.0
DEM_SUBTILES = 3             # NxN parallel triangulation for large grids
DEM_SUBTILE_MIN_CELLS = 4_000_000
DEM_SUBTILE_OVERLAP_M = 30.0
BIG_POINTS = 60e6          # above this, one PDAL pipeline per product (bounded RAM)
BREACH_DIST_M = 50.0
BREACH_MAX_COST = 50.0
BREACH_FLAT_INCREMENT = 1e-3
SVF_RADIUS_M = 25.0
SVF_DIRS = 16
GEOMORPH_SEARCH_M = 25.0
GEOMORPH_FLAT_DEG = 1.0
OPENNESS_L_M = 25.0


# ---------------------------------------------------------------------------
# Kernel / derivative helpers
# ---------------------------------------------------------------------------

def disk_kernel(r_cells: float) -> np.ndarray:
    r = int(round(r_cells))
    y, x = np.ogrid[-r:r+1, -r:r+1]
    return (x * x + y * y) <= r * r


def _by_strips(fn, arrays, halo: int, n_out: int = 1, workers: int | None = None):
    """Run ``fn`` on overlapping row strips in threads and stitch the cores.

    Bit-identical to one whole-array call for any operator whose output depends
    only on cells within ``halo`` rows (not true of running-sum filters such as
    ``uniform_filter``; do not use it for those).
    """
    H = arrays[0].shape[0]
    workers = workers or os.cpu_count() or 4
    # capped so memory-hungry operators (slope holds 25 float64 arrays) stay bounded
    size = min(256, max(2 * halo, 64, H // (4 * workers)))

    def one(r0: int):
        r1 = min(r0 + size, H)
        lo, hi = max(0, r0 - halo), min(H, r1 + halo)
        res = fn(*[a[lo:hi] for a in arrays])
        res = res if n_out > 1 else (res,)
        return r0, r1, [x[r0 - lo:r1 - lo] for x in res]

    out = None
    with ThreadPoolExecutor(workers) as pool:
        for r0, r1, parts in pool.map(one, range(0, H, size)):
            if out is None:
                out = [np.empty((H,) + x.shape[1:], dtype=x.dtype) for x in parts]
            for o, x in zip(out, parts):
                o[r0:r1] = x
    return out if n_out > 1 else out[0]


def _by_tiles(fn, arrays, halo: int, n_out: int = 1, size: int = 512):
    """:func:`_by_strips` cut in both directions, so each piece stays in CPU cache.

    For the ray-march operators, whose output depends only on cells within
    ``halo`` rows AND columns.
    """
    H, W = arrays[0].shape

    def one(rc):
        r0, c0 = rc
        r1, c1 = min(r0 + size, H), min(c0 + size, W)
        lr, hr = max(0, r0 - halo), min(H, r1 + halo)
        lc, hc = max(0, c0 - halo), min(W, c1 + halo)
        res = fn(*[a[lr:hr, lc:hc].copy() for a in arrays])
        res = res if n_out > 1 else (res,)
        return r0, r1, c0, c1, [x[r0 - lr:r1 - lr, c0 - lc:c1 - lc] for x in res]

    out = None
    with ThreadPoolExecutor(os.cpu_count() or 4) as pool:
        for r0, r1, c0, c1, parts in pool.map(
                one, [(r, c) for r in range(0, H, size) for c in range(0, W, size)]):
            if out is None:
                out = [np.empty((H, W), dtype=x.dtype) for x in parts]
            for o, x in zip(out, parts):
                o[r0:r1, c0:c1] = x
    return out if n_out > 1 else out[0]


def nanmean_filter(a: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    valid = np.isfinite(a).astype(np.float32)
    a0 = np.where(valid.astype(bool), a, 0).astype(np.float32)
    k = kernel.astype(np.float32)
    halo = k.shape[0] // 2
    conv = lambda x: ndi.convolve(x, k, mode="nearest")
    s = _by_strips(conv, [a0], halo)
    # With no gaps every count equals the kernel sum; skip the second convolution.
    c = (np.full(a.shape, k.sum(), dtype=np.float32) if valid.all()
         else _by_strips(conv, [valid], halo))
    out = np.full_like(a, np.nan, dtype=np.float32)
    np.divide(s, c, out=out, where=c > 0)
    return out


def tpi_wide(dem: np.ndarray, r_cells: float) -> np.ndarray:
    """TPI for large radii by FFT in float64, about 100x faster than direct sums.

    Agrees with ``dem - nanmean_filter(dem, disk)`` to 3e-5 m. Not used for any
    model channel (tpi_05 stays on the exact path).
    """
    k = disk_kernel(r_cells).astype(np.float64)
    h = k.shape[0] // 2
    valid = np.isfinite(dem)
    z = np.where(valid, dem.astype(np.float64) - float(np.nanmean(dem)), 0.0)
    conv = lambda a: oaconvolve(np.pad(a, h, mode="edge"), k, mode="valid")
    s = conv(z)
    c = k.sum() if valid.all() else np.rint(conv(valid.astype(np.float64)))
    with np.errstate(invalid="ignore", divide="ignore"):
        out = (z - s / c).astype(np.float32)
    out[~valid] = np.nan
    return out


def _nanmax_disk(a: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    if cv2 is not None:                      # same result as the SciPy path, faster
        big = np.where(np.isfinite(a), a, np.float32(-1e30)).astype(np.float32)
        r = cv2.dilate(big, kernel.astype(np.uint8), borderType=cv2.BORDER_REPLICATE)
        return np.where(r > np.float32(-1e29), r, np.nan).astype(np.float32)
    big = np.where(np.isfinite(a), a, -np.inf)
    r = _by_strips(lambda x: ndi.maximum_filter(x, footprint=kernel, mode="nearest"),
                   [big], kernel.shape[0] // 2)
    return np.where(np.isfinite(r), r, np.nan).astype(np.float32)


def _nanmin_disk(a: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    if cv2 is not None:
        small = np.where(np.isfinite(a), a, np.float32(1e30)).astype(np.float32)
        r = cv2.erode(small, kernel.astype(np.uint8), borderType=cv2.BORDER_REPLICATE)
        return np.where(r < np.float32(1e29), r, np.nan).astype(np.float32)
    small = np.where(np.isfinite(a), a, np.inf)
    r = _by_strips(lambda x: ndi.minimum_filter(x, footprint=kernel, mode="nearest"),
                   [small], kernel.shape[0] // 2)
    return np.where(np.isfinite(r), r, np.nan).astype(np.float32)


def _shift_slices(shape, dy: int, dx: int):
    """(dest, src) slices such that a[src] is the cell (-dy, -dx) from a[dest]."""
    H, W = shape
    if abs(dy) >= H or abs(dx) >= W:
        return None
    dest = (slice(max(dy, 0), H + min(dy, 0)), slice(max(dx, 0), W + min(dx, 0)))
    src = (slice(max(-dy, 0), H + min(-dy, 0)), slice(max(-dx, 0), W + min(-dx, 0)))
    return dest, src


if njit is not None:
    # Only the horizon scans are compiled. They release the GIL, so _by_tiles runs
    # them on all cores, and the arctan/sqrt stay in NumPy, which keeps the result
    # bit-identical to the pure NumPy path.
    @njit(nogil=True, cache=True)
    def _horizon_up_down(z, v, dr, dc, L, step):
        """Highest and lowest slope toward the cell (-dr, -dc) * k, k = 1..L."""
        H, W = z.shape
        up = np.full((H, W), -np.inf, dtype=np.float32)
        down = np.full((H, W), np.inf, dtype=np.float32)
        for k in range(1, L + 1):
            oy, ox = dr * k, dc * k
            if abs(oy) >= H or abs(ox) >= W:
                break
            d = k * step
            y0, y1, x0, x1 = max(oy, 0), H + min(oy, 0), max(ox, 0), W + min(ox, 0)
            for i in range(y1 - y0):
                zc, mu, md = z[y0 + i, x0:x1], up[y0 + i, x0:x1], down[y0 + i, x0:x1]
                zn, vn = z[y0 - oy + i, x0 - ox:x1 - ox], v[y0 - oy + i, x0 - ox:x1 - ox]
                for j in range(x1 - x0):
                    if vn[j]:
                        ta = np.float32(np.float64(np.float32(zn[j] - zc[j])) / d)
                        mu[j] = ta if ta > mu[j] else mu[j]
                        md[j] = ta if ta < md[j] else md[j]
        return up, down

    @njit(nogil=True, cache=True)
    def _horizon_ray(z, v, drs, dcs, dists):
        """Highest slope above flat along one ray of (row, col) offsets."""
        H, W = z.shape
        up = np.zeros((H, W), dtype=np.float32)
        for n in range(drs.size):
            dr, dc, dist = drs[n], dcs[n], dists[n]
            if abs(dr) >= H or abs(dc) >= W:
                break
            y0, y1, x0, x1 = max(-dr, 0), H + min(-dr, 0), max(-dc, 0), W + min(-dc, 0)
            for i in range(y1 - y0):
                zc, mu = z[y0 + i, x0:x1], up[y0 + i, x0:x1]
                zn, vn = z[y0 + dr + i, x0 + dc:x1 + dc], v[y0 + dr + i, x0 + dc:x1 + dc]
                for j in range(x1 - x0):
                    if vn[j]:
                        ta = np.float32(zn[j] - zc[j]) / dist
                        mu[j] = ta if ta > mu[j] else mu[j]
        return up


def openness(z: np.ndarray, *, L_cells: int, cellsize: float):
    """Yokoyama 1998 positive and negative openness, 8 directions."""
    dirs = [(-1,0),(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1)]
    valid = np.isfinite(z)
    z0 = np.where(valid, z, 0).astype(np.float32)

    def strip(z0s, vs):
        gaps = not vs.all()                 # a masked ufunc is several times slower
        phi = np.zeros(z0s.shape, dtype=np.float32)
        psi = np.zeros(z0s.shape, dtype=np.float32)
        for dr, dc in dirs:
            step = cellsize * np.hypot(dr, dc)
            if njit is not None:
                mtu, mtd = _horizon_up_down(z0s, vs, dr, dc, L_cells, step)
            else:
                mtu = np.full(z0s.shape, -np.inf, dtype=np.float32)
                mtd = np.full(z0s.shape, np.inf, dtype=np.float32)
            for k in range(1, L_cells + 1) if njit is None else ():
                sl = _shift_slices(z0s.shape, dr * k, dc * k)
                if sl is None:
                    break
                dest, src = sl
                ta = ((z0s[src] - z0s[dest]) / (k * step)).astype(np.float32)
                keep = vs[src] if gaps else True
                np.fmax(mtu[dest], ta, out=mtu[dest], where=keep)
                np.fmin(mtd[dest], ta, out=mtd[dest], where=keep)
            phi += (np.pi / 2 - np.arctan(np.where(np.isfinite(mtu), mtu, 0))).astype(np.float32)
            psi += (np.pi / 2 + np.arctan(np.where(np.isfinite(mtd), mtd, 0))).astype(np.float32)
        return (np.degrees(phi / 8).astype(np.float32),
                np.degrees(psi / 8).astype(np.float32))

    phi, psi = _by_tiles(strip, [z0, valid], L_cells, n_out=2)
    phi[~valid] = np.nan; psi[~valid] = np.nan
    return phi, psi


def sky_view_factor(z: np.ndarray, *, radius_m: float, cellsize: float, n_dirs: int = SVF_DIRS):
    """Zaksek et al. 2011 sky-view factor over a true circular radius."""
    valid = np.isfinite(z)
    z0 = np.where(valid, z, 0).astype(np.float32)
    L = int(round(radius_m / cellsize))
    rays = []
    for i in range(n_dirs):
        th = 2 * np.pi * i / n_dirs
        cells = []
        for k in range(1, L + 1):
            dr, dc = int(round(-k * np.cos(th))), int(round(k * np.sin(th)))
            dist = float(np.hypot(dr, dc)) * cellsize
            if 0 < dist <= radius_m + 1e-9 and (dr, dc, dist) not in cells:
                cells.append((dr, dc, dist))
        rays.append(cells)
    packed = [(np.array([c[0] for c in cells], np.int64),
               np.array([c[1] for c in cells], np.int64),
               np.array([c[2] for c in cells], np.float32)) for cells in rays]

    def strip(z0s, vs):
        gaps = not vs.all()
        acc = np.zeros(z0s.shape, dtype=np.float32)
        for cells, offsets in zip(rays, packed):
            if njit is not None:
                mtu = _horizon_ray(z0s, vs, *offsets)
            else:
                mtu = np.zeros(z0s.shape, dtype=np.float32)   # horizon never below flat
            for dr, dc, dist in cells if njit is None else ():
                sl = _shift_slices(z0s.shape, -dr, -dc)       # look toward (+dr, +dc)
                if sl is None:
                    break
                dest, src = sl
                ta = (z0s[src] - z0s[dest]) / np.float32(dist)
                np.fmax(mtu[dest], ta, out=mtu[dest], where=vs[src] if gaps else True)
            acc += mtu / np.sqrt(1 + mtu * mtu)
        return (1 - acc / len(rays)).astype(np.float32)

    svf = _by_tiles(strip, [z0, valid], L)
    svf[~valid] = np.nan
    return svf


def slope_florinsky(dem: np.ndarray, res: float) -> np.ndarray:
    """Slope (degrees), 5x5 third-order fit (Florinsky 2016).

    This is what WhiteboxTools 2.4.0 ``slope`` computes on a projected DEM, and so
    what the 9t training channel holds (reproduced exactly on 9t and 606605).
    Missing or off-grid neighbours take the centre value.
    """
    def strip(zs):
        zs = zs.astype(np.float64)
        pad = np.pad(zs, 2, constant_values=np.nan)
        h, w = zs.shape

        def nb(dr, dc):
            v = pad[2 + dr:2 + dr + h, 2 + dc:2 + dc + w]
            return np.where(np.isnan(v), zs, v)

        (z1, z2, z3, z4, z5, z6, z7, z8, z9, z10, z11, z12, _, z14, z15,
         z16, z17, z18, z19, z20, z21, z22, z23, z24, z25) = [
            nb(dr, dc) for dr in range(-2, 3) for dc in range(-2, 3)]
        P = (44*(z4+z24-z2-z22) + 31*(z1+z21-z5-z25+2*(z9+z19-z7-z17))
             + 17*(z15-z11+4*(z14-z12)) + 5*(z10+z20-z6-z16)) / (420*res)
        Q = (44*(z6+z10-z16-z20) + 31*(z21+z25-z1-z5+2*(z7+z9-z17-z19))
             + 17*(z3-z23+4*(z8-z18)) + 5*(z2+z4-z22-z24)) / (420*res)
        out = np.degrees(np.arctan(np.hypot(P, Q))).astype(np.float32)
        out[np.isnan(zs)] = np.nan
        return out

    return _by_strips(strip, [dem], 2)


def hillshade_horn(dem: np.ndarray, res: float, azimuth: float = 315.0, altitude: float = 45.0):
    """Horn 3x3 hillshade scaled 0..32767 (display only, not a model input)."""
    pad = np.pad(dem.astype(np.float64), 1, mode="edge")
    a, b, c = pad[:-2, :-2], pad[:-2, 1:-1], pad[:-2, 2:]
    d, f = pad[1:-1, :-2], pad[1:-1, 2:]
    g, h, i = pad[2:, :-2], pad[2:, 1:-1], pad[2:, 2:]
    dzdx = ((c + 2*f + i) - (a + 2*d + g)) / (8*res)          # east positive
    dzdy = ((a + 2*b + c) - (g + 2*h + i)) / (8*res)          # north positive
    az, alt = np.radians(azimuth), np.radians(altitude)
    lx, ly, lz = np.sin(az)*np.cos(alt), np.cos(az)*np.cos(alt), np.sin(alt)
    sh = (lz - dzdx*lx - dzdy*ly) / np.sqrt(1 + dzdx**2 + dzdy**2)
    out = np.clip(sh, 0, 1) * 32767
    return np.where(np.isfinite(out), out, -32768).astype(np.int16)


def roughness(dem: np.ndarray, win: int) -> np.ndarray:
    """Std of the DEM in a win x win window (ddof=1), LEGACY float32 form.

    DO NOT REFACTOR. The frozen 9t checkpoints were trained on this exact
    arithmetic: unshifted float32 sums, so it carries catastrophic-cancellation
    noise. Shifting, float64 or ``uniform_filter`` all change the model input.
    For a clean version see :func:`roughness_clean`.
    """
    k = np.ones((win, win), dtype=np.float32)
    v = np.isfinite(dem).astype(np.float32)
    z0 = np.where(v.astype(bool), dem, 0).astype(np.float32)
    conv = lambda x: ndi.convolve(x, k, mode="nearest")
    s = _by_strips(conv, [z0], win // 2)
    s2 = _by_strips(conv, [z0 * z0], win // 2)
    # with no gaps every window holds win*win cells; skip the third convolution
    n = (np.full(dem.shape, win * win, dtype=np.float32) if v.all()
         else _by_strips(conv, [v], win // 2))
    var = np.where(n > 1, (s2 - s * s / np.maximum(n, 1)) / np.maximum(n - 1, 1), np.nan)
    rough = np.sqrt(np.clip(var, 0, None)).astype(np.float32)
    rough[n < win * win] = np.nan
    return rough


def roughness_clean(dem: np.ndarray, win: int) -> np.ndarray:
    """Same statistic without the cancellation noise. Not a current model input."""
    v = np.isfinite(dem)
    z0 = np.where(v, dem.astype(np.float64) - float(np.nanmean(dem)), 0.0)
    cells = win * win
    n = np.rint(uniform_filter(v.astype(np.float64), size=win, mode="nearest") * cells)
    s = uniform_filter(z0, size=win, mode="nearest") * cells
    s2 = uniform_filter(z0 * z0, size=win, mode="nearest") * cells
    var = (s2 - s * s / np.maximum(n, 1)) / np.maximum(n - 1, 1)
    out = np.sqrt(np.clip(var, 0, None)).astype(np.float32)
    out[n < cells] = np.nan
    return out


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


def _las_header(path: Path) -> tuple[float, float, float, float, int]:
    """(min_x, min_y, max_x, max_y, point count) from the LAS/LAZ public header."""
    with open(path, "rb") as f:
        b = f.read(375)
    max_x, min_x, max_y, min_y = struct.unpack("<4d", b[179:211])
    n = (struct.unpack("<Q", b[247:255])[0] if b[25] >= 4
         else struct.unpack("<I", b[107:111])[0])
    return min_x, min_y, max_x, max_y, n


def _estimate_points(tiles: list[Path], box) -> float:
    """Header-based estimate of points inside ``box`` (assumes uniform tiles)."""
    total = 0.0
    for t in tiles:
        x_lo, y_lo, x_hi, y_hi, n = _las_header(t)
        area = max((x_hi - x_lo) * (y_hi - y_lo), 1.0)
        ox = max(0.0, min(box[2], x_hi) - max(box[0], x_lo))
        oy = max(0.0, min(box[3], y_hi) - max(box[1], y_lo))
        total += n * min(1.0, ox * oy / area)
    return total


def _dem_subtiled(parts, work: Path, *, x0, y0, W, H, res):
    """TIN DEM triangulated in DEM_SUBTILES x DEM_SUBTILES overlapping blocks.

    ``parts`` hold ground returns only. Each block's grid is an exact pixel window
    of the full grid. Returns (dem, jobs); the jobs fill ``dem`` when run.
    """
    boxes = [(str(q), _las_header(q)[:4]) for q in parts]
    rows = np.linspace(0, H, DEM_SUBTILES + 1, dtype=int)
    cols = np.linspace(0, W, DEM_SUBTILES + 1, dtype=int)
    y_top, ov = y0 + H * res, DEM_SUBTILE_OVERLAP_M
    dem = np.full((H, W), np.nan, np.float32)

    def block(ri: int, ci: int) -> None:
        r0, r1, c0, c1 = int(rows[ri]), int(rows[ri + 1]), int(cols[ci]), int(cols[ci + 1])
        h, w = r1 - r0, c1 - c0
        sx0, sy0 = x0 + c0 * res, y_top - r1 * res
        sx1, sy1 = sx0 + w * res, sy0 + h * res
        use = [q for q, (lx, ly, hx, hy) in boxes
               if hx >= sx0 - ov and lx <= sx1 + ov and hy >= sy0 - ov and ly <= sy1 + ov]
        if not use:
            return
        tif = work / f"dem_{ri}_{ci}.tif"
        run_pdal(use + ([{"type": "filters.merge"}] if len(use) > 1 else []) + [
            {"type": "filters.crop",
             "bounds": f"([{sx0 - ov},{sx1 + ov}],[{sy0 - ov},{sy1 + ov}])"},
            {"type": "filters.delaunay"},
            {"type": "filters.faceraster", "resolution": res, "origin_x": sx0,
             "origin_y": sy0, "width": w, "height": h},
            {"type": "writers.raster", "filename": str(tif), "data_type": "float32"},
        ], label=f"dem_{ri}_{ci}", tmp_dir=work, verbose=False)
        dem[r0:r1, c0:c1] = read_tif(tif)

    jobs = [lambda ri=ri, ci=ci: block(ri, ci)
            for ri in range(DEM_SUBTILES) for ci in range(DEM_SUBTILES)]
    return dem, jobs


def _run_point_products(tiles, want: set[str], *, out, x0, y0, W, H, res, dst_crs,
                        src_crs, merge_path, dem_method, big: bool) -> int:
    """Make the requested DEM / DSM / density / intensity rasters from the tiles.

    1. One PDAL process per tile crops it to the buffered box (LAZ decompression
       is the slow part and PDAL does it on one core).
    2. PDAL reads those temporary files and writes the rasters. Each pipeline is
       ONE linear chain (PDAL only executes the ancestors of the last stage), and
       ``where`` limits a writer to a subset without dropping points downstream.
    """
    x1, y1 = x0 + W * res, y0 + H * res
    gopt = "COMPRESS=DEFLATE,TILED=YES,BLOCKXSIZE=512,BLOCKYSIZE=512,NUM_THREADS=ALL_CPUS,PREDICTOR="
    grid = {"resolution": res, "origin_x": x0, "origin_y": y0, "width": W, "height": H}
    # 1 mm north shift: PDAL bins [y, y+res) from the bottom, the project convention
    # is floor((y_top - y)/res). Data are in cm, so this only moves boundary points.
    bin_grid = {**grid, "origin_y": y0 + 0.001, "binmode": True}
    b = CROP_BUFFER_M
    bx0, bx1, by0, by1 = x0 - b, x1 + b, y0 - b, y1 + b
    # DEM only (--ml-only): non-ground points are never used, so drop them at once
    only_ground = want == {"dem"} and merge_path is None
    split = ("dem" in want and dem_method == "delaunay" and W * H >= DEM_SUBTILE_MIN_CELLS)

    def crop_one(job) -> Path | None:
        """Decompress one tile and keep its usable points in the buffered box."""
        i, tile = job
        if not src_crs:                          # header bbox is in the target CRS
            x_lo, y_lo, x_hi, y_hi, _ = _las_header(tile)
            if x_hi < bx0 or x_lo > bx1 or y_hi < by0 or y_lo > by1:
                return None
        part = work / f"part{i:04d}.las"
        window = f"([{bx0},{bx1}],[{by0},{by1}])"
        if tile.name.endswith(".copc.laz") and not src_crs:
            # COPC is spatially indexed: only the nodes touching the window are read
            stages = [{"type": "readers.copc", "filename": str(tile), "bounds": window,
                       "override_srs": dst_crs,
                       # one thread keeps the point order, and so the TIN, repeatable
                       "threads": 1}]
        else:
            stages = [{"type": "readers.las", "filename": str(tile),
                       "override_srs": src_crs or dst_crs}]
            if src_crs:
                stages.append({"type": "filters.reprojection", "in_srs": src_crs,
                               "out_srs": dst_crs})
            stages.append({"type": "filters.crop", "bounds": window})
        keep = "Withheld == 0 && Classification == 2" if only_ground else "Withheld == 0"

        def writer(path: Path) -> dict:
            # fixed offsets keep every stage streamable (low memory per worker)
            return {"type": "writers.las", "filename": str(path), "minor_version": 4,
                    "dataformat_id": 6, "a_srs": dst_crs, "offset_x": x0, "offset_y": y0,
                    "offset_z": 0, "scale_x": 0.01, "scale_y": 0.01, "scale_z": 0.01}

        stages += [{"type": "filters.expression", "expression": keep}, writer(part)]
        if split and not only_ground:          # small ground-only copy for the DEM blocks
            stages += [{"type": "filters.expression", "expression": "Classification == 2"},
                       writer(work / f"ground{i:04d}.las")]
        run_pdal(stages, label=f"crop_{i}", tmp_dir=work, verbose=False)
        if not part.exists() or part.stat().st_size < 255:
            return None
        with open(part, "rb") as f:                        # LAS 1.4 point count
            f.seek(247)
            n = int.from_bytes(f.read(8), "little")
        return part if n else None

    def tail(keys: set[str]):
        stages = []
        if "dsm" in keys:
            stages.append({"type": "writers.gdal", "filename": str(out("dsm")),
                           # pass every point on, or ground returns > 1 would be lost below
                           "where": "ReturnNumber == 1", "where_merge": "true",
                           "output_type": "max",
                           "data_type": "float32", "gdalopts": gopt + "3", **grid})
        if keys - {"dsm"} and not only_ground:
            stages.append({"type": "filters.expression", "expression": "Classification == 2"})
        if "ground_density" in keys:
            stages.append({"type": "writers.gdal", "filename": str(tmp["ground_density"]),
                           "output_type": "count", "data_type": "uint16", "nodata": 0,
                           "gdalopts": gopt + "2", **bin_grid})
        if "intensity_ground" in keys:
            stages.append({"type": "writers.gdal", "filename": str(tmp["intensity_ground"]),
                           "output_type": "mean", "dimension": "Intensity",
                           "data_type": "float32", "nodata": -9999,
                           "gdalopts": gopt + "3", **bin_grid})
        if "dem" in keys:
            if dem_method == "gdal":
                stages.append({"type": "writers.gdal", "filename": str(out("dem")),
                               "output_type": "idw", "window_size": 3,
                               "data_type": "float32", "gdalopts": gopt + "3", **grid})
            else:
                stages += [{"type": "filters.delaunay"},
                           {"type": "filters.faceraster", **grid},
                           {"type": "writers.raster", "filename": str(out("dem")),
                            "data_type": "float32", "gdalopts": gopt + "3"}]
        return stages

    with tempfile.TemporaryDirectory(prefix="pts_") as td:
        work = Path(td)
        # binned rasters are written here first, so a crash leaves nothing in out_dir
        tmp = {k: work / f"{k}.tif" for k in ("ground_density", "intensity_ground")}
        t0 = time.time()
        with ThreadPoolExecutor(min(len(tiles), os.cpu_count() or 4)) as pool:
            parts = [q for q in pool.map(crop_one, enumerate(tiles)) if q]
        if not parts:
            raise RuntimeError("no points inside the requested bbox")
        print(f"  cropped {len(tiles)} tiles in {time.time() - t0:.0f}s")
        read = [str(q) for q in parts]                     # tile order is preserved
        if len(read) > 1:
            read.append({"type": "filters.merge"})
        if merge_path is not None:
            run_pdal(read + [{"type": "filters.crop", "bounds": f"([{x0},{x1}],[{y0},{y1}])"},
                             {"type": "writers.las", "filename": str(merge_path),
                              "minor_version": 4, "dataformat_id": 7, "a_srs": dst_crs,
                              "compression": "false",
                              "offset_x": "auto", "offset_y": "auto", "offset_z": "auto",
                              "scale_x": 0.01, "scale_y": 0.01, "scale_z": 0.01}],
                     label="merge", tmp_dir=work)
        # The DEM (triangulation) and the binned rasters are independent: run them at
        # once, unless the area is large enough that two copies would not fit in RAM.
        def point_job(g: set[str]):
            return lambda: run_pdal(read + tail(g), label=f"points_{'_'.join(sorted(g))}",
                                    tmp_dir=work)

        if big:
            groups = [{k} for k in sorted(want - ({"dem"} if split else set()))]
        else:
            groups = [g for g in (want & {"dem"} if not split else set(), want - {"dem"}) if g]
        jobs = [point_job(g) for g in groups]
        dem = None
        if split:
            ground = parts if only_ground else [q for q in (
                work / q.name.replace("part", "ground") for q in parts) if _las_header(q)[4]]
            if not ground:
                raise RuntimeError("no ground points inside the requested bbox")
            dem, blocks = _dem_subtiled(ground, work, x0=x0, y0=y0, W=W, H=H, res=res)
            jobs += blocks
        workers = (4 if split else 1) if big else min(len(jobs), os.cpu_count() or 4)
        t0 = time.time()
        with ThreadPoolExecutor(max(workers, 1)) as pool:
            list(pool.map(lambda job: job(), jobs))
        if split:
            write_tif(out("dem"), dem, transform=from_origin(x0, y1, res, res), crs=dst_crs)
            print(f"  point products incl. {DEM_SUBTILES}x{DEM_SUBTILES} DEM blocks "
                  f"({time.time() - t0:.0f}s)")

        transform = from_origin(x0, y1, res, res)  # undo the 1 mm shift on the binned rasters
        if "ground_density" in want:
            d = read_tif(tmp["ground_density"], with_nan=False)
            write_tif(out("ground_density"), d.astype(np.uint16), transform=transform,
                      crs=dst_crs, dtype="uint16", nodata=0)
        if "intensity_ground" in want:
            write_tif(out("intensity_ground"), read_tif(tmp["intensity_ground"]),
                      transform=transform, crs=dst_crs)
    return DEM_SUBTILES if split else 1


def write_features(path: Path, channels: dict, *, transform, crs) -> None:
    """The 7-band model stack, float32 with NaN nodata, written from memory."""
    H, W = channels[ML_CHANNELS[0]].shape
    prof = make_profile(width=W, height=H, transform=transform, crs=crs, dtype="float32",
                        nodata=np.nan, count=len(ML_CHANNELS), bigtiff=True)
    with rasterio.open(path, "w", **prof) as ds:
        for i, name in enumerate(ML_CHANNELS, 1):
            ds.write(channels[name].astype(np.float32), i)
            ds.set_band_description(i, name)


def build_extras(extras, dem: np.ndarray, *, out, res, transform, crs,
                 openness_pos: np.ndarray | None = None) -> dict:
    """Optional layers, never part of features_<sfx>.tif. Returns provenance."""
    info: dict = {}
    save = lambda name, a, **kw: write_tif(out(name), a, transform=transform, crs=crs, **kw)
    sink = None
    with tempfile.TemporaryDirectory(prefix="wbt_") as td:
        td = Path(td)
        if {"hydro", "geomorphons"} & set(extras):
            import whitebox
            from whitebox.whitebox_tools import to_camelcase

            class Tools(whitebox.WhiteboxTools):
                """The stock run_tool does os.chdir, which is unsafe across threads."""

                def run_tool(self, tool_name, args, callback=None):
                    cmd = [os.path.join(self.exe_path, self.exe_name),
                           f"--run={to_camelcase(tool_name)}", f"--wd={self.work_dir}",
                           *args, "-v=false", "--compress_rasters=False"]
                    if tool_name == "breach_depressions_least_cost":
                        cmd.append("--max_procs=1")   # threaded breaching is not repeatable
                    r = subprocess.run(cmd, cwd=self.exe_path, capture_output=True)
                    self.last_output = (r.stdout + r.stderr).decode("utf8", "replace")
                    return r.returncode

            # Plain uncompressed input: WBT does not read every GeoTIFF predictor.
            prof = make_profile(width=dem.shape[1], height=dem.shape[0], transform=transform,
                                crs=crs)
            for key in ("compress", "predictor", "num_threads"):
                prof.pop(key)
            dem_in = td / "dem.tif"
            with rasterio.open(dem_in, "w", **prof) as ds:
                ds.write(np.where(np.isnan(dem), -9999.0, dem).astype(np.float32), 1)

            def run(tool, name, **kw):
                wbt = Tools()
                wbt.set_working_dir(str(td))
                dst = td / f"{name}.tif"
                rc = getattr(wbt, tool)(str(dem_in), str(dst), **kw)
                if rc != 0 or not dst.exists():
                    raise RuntimeError(f"WhiteboxTools {name} failed (rc={rc})\n"
                                       f"{getattr(wbt, 'last_output', '').strip()[-800:]}")
                return read_tif(dst)

        t0 = time.time()
        jobs = {}
        if "hydro" in extras:
            valid = np.isfinite(dem)
            holes = int((ndi.binary_fill_holes(valid) & ~valid).sum())
            if holes:
                print(f"  WARNING: {holes} interior NoData cells in the DEM drain sinks "
                      f"in fill_depressions")
            cells = int(round(BREACH_DIST_M / res))
            jobs["breached"] = ("breach_depressions_least_cost", dict(
                dist=cells, max_cost=BREACH_MAX_COST, min_dist=True,
                flat_increment=BREACH_FLAT_INCREMENT, fill=True))
            jobs["filled"] = ("fill_depressions", dict(fix_flats=False))
            info.update(breach_dist_m=BREACH_DIST_M, breach_dist_cells=cells,
                        breach_max_cost=BREACH_MAX_COST, breach_min_dist=True,
                        breach_flat_increment=BREACH_FLAT_INCREMENT, breach_fill=True,
                        fill_fix_flats=False)
        if "geomorphons" in extras:
            cells = int(round(GEOMORPH_SEARCH_M / res))
            jobs["geomorphons"] = ("geomorphons", dict(
                search=cells, threshold=GEOMORPH_FLAT_DEG, fdist=0, skip=0, forms=True))
            info.update(geomorphons_search_cells=cells,
                        geomorphons_threshold_deg=GEOMORPH_FLAT_DEG,
                        geomorphons_forms=True)

        if jobs:                                   # independent processes
            # each result is written as it arrives, so one failure keeps the others
            workers = int(os.environ.get("WELLSIGHT_WBT_WORKERS", len(jobs)))
            failed = {}
            with ThreadPoolExecutor(max(1, workers)) as pool:
                futures = {pool.submit(run, tool, name, **kw): name
                           for name, (tool, kw) in jobs.items()}
                for f in as_completed(futures):
                    name = futures[f]
                    try:
                        got = f.result()
                    except Exception as exc:             # noqa: BLE001
                        failed[name] = str(exc)
                        print(f"  WARNING: {exc}")
                        continue
                    if name == "breached":
                        save("dem_breached", got)
                    elif name == "filled":
                        save("dem_filled", got)
                        sink = np.maximum(got - dem, 0.0).astype(np.float32)
                        save("depth_in_sink", sink)
                    else:
                        got = np.where(np.isfinite(dem) & np.isfinite(got), got, 0)
                        save("geomorphons", got.astype(np.uint8), dtype="uint8", nodata=0)
            if failed:
                info["extras_failed"] = failed
            print(f"  {', '.join(n for n in jobs if n not in failed)}  ({time.time() - t0:.0f}s)")

    if "svf" in extras:
        t0 = time.time()
        svf = sky_view_factor(dem, radius_m=SVF_RADIUS_M, cellsize=res)
        save("svf", svf)
        print(f"  svf  ({time.time() - t0:.0f}s)")
        info.update(svf_r_m=SVF_RADIUS_M, svf_dirs=SVF_DIRS, svf_openness_r=OPENNESS_L_M)
        if openness_pos is not None:
            m = int(round(100.0 / res))                     # inner tile: drop a 100 m rim
            if min(dem.shape) <= 3 * m:
                m = 0
            inner = (slice(m, dem.shape[0] - m), slice(m, dem.shape[1] - m))
            sv, op = svf[inner], openness_pos[inner]
            ok = np.isfinite(sv) & np.isfinite(op)
            concave = op < 85
            if sink is None and out("depth_in_sink").exists():
                sink = read_tif(out("depth_in_sink"))
            if sink is not None:
                concave |= sink[inner] > 0
            concave &= ok
            r = lambda sel: float(np.corrcoef(sv[sel], op[sel])[0, 1]) if sel.sum() > 2 else None
            info.update(svf_openness_r_all=r(ok), svf_openness_r_concave=r(concave),
                        svf_concave_cells=int(concave.sum()), svf_inner_margin_m=m * res)
            print(f"  r(svf, openness_pos): all={info['svf_openness_r_all']}  "
                  f"concave={info['svf_openness_r_concave']}")
    return info


def _git(*args) -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True,
                              text=True, timeout=30).stdout.strip()
    except Exception:                                    # noqa: BLE001
        return ""


def write_provenance(out_dir: Path, key: str, entry: dict) -> None:
    """Add this build under ``builds`` without discarding what the file holds."""
    path = out_dir / "_PROVENANCE.json"
    data = json.loads(path.read_text(encoding="utf8")) if path.exists() else {}
    entry = {"git_sha": _git("rev-parse", "HEAD"),
             "git_dirty": bool(_git("status", "--porcelain", "--untracked-files=no")),
             "built": time.strftime("%Y-%m-%dT%H:%M:%S"), **entry}
    data.setdefault("builds", {})[key] = entry
    path.write_text(json.dumps(data, indent=2), encoding="utf8")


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
    ml_only: bool = False,
    extras: tuple[str, ...] = (),
) -> None:
    t_start = time.time()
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

    # 1) Everything that needs the points, in one PDAL pass.
    #   delaunay -> faceraster gives a gap-free TIN DEM but holds the whole
    #   triangulation in RAM; on dense QL1 3DEP 3x3 mosaics (~200M ground pts)
    #   it dies with "bad allocation". For those use dem_method="gdal" (IDW).
    products = ["dem"]
    if not (ml_only or openness_only):
        products += ["dsm", "ground_density", "intensity_ground"]
    want = {p for p in products if not (skip_existing and out(p).exists())}
    if want or (merge_path is not None and not (skip_existing and merge_path.exists())):
        box = (x0 - CROP_BUFFER_M, y0 - CROP_BUFFER_M, x1 + CROP_BUFFER_M, y1 + CROP_BUFFER_M)
        n_est = _estimate_points(tiles, box) if not src_crs else float("inf")
        subtiles = _run_point_products(
            tiles, want, out=out, x0=x0, y0=y0, W=W, H=H, res=res, dst_crs=dst_crs,
            src_crs=src_crs, merge_path=merge_path, dem_method=dem_method,
            big=n_est > BIG_POINTS)
    for p in products:
        with rasterio.open(out(p)) as ds:
            if (ds.height, ds.width) != (H, W) or not np.allclose(
                    ds.transform[:6], transform[:6], atol=1e-6):
                raise RuntimeError(f"{out(p).name}: grid {ds.width}x{ds.height} does not match "
                                   f"the requested {W}x{H}; rebuild with --overwrite")
            if ds.crs != rasterio.crs.CRS.from_user_input(dst_crs):
                print(f"  WARNING: reused {out(p).name} has a CRS other than {dst_crs}: "
                      f"{str(ds.crs)[:80]}")
    dem = read_tif(out("dem"))
    print(f"  DEM: nan={100*np.isnan(dem).mean():.2f}%  "
          f"z={np.nanmin(dem):.1f}..{np.nanmax(dem):.1f} m  ({time.time() - t_start:.0f}s)")

    def save(stem: str, a: np.ndarray, **kw) -> np.ndarray:
        write_tif(out(stem), a, transform=transform, crs=dst_crs, **kw)
        return a

    # openness_only: just openness pos/neg (lean Permian annotation grids).
    if openness_only:
        op_pos, op_neg = openness(dem, L_cells=int(OPENNESS_L_M / res), cellsize=res)
        save("openness_pos", op_pos)
        save("openness_neg", op_neg)
        print(f"  openness_only: wrote openness_pos + openness_neg for {sfx}")
        return

    # 2) The seven model channels.
    if abs(res - 0.5) > 1e-9:
        print(f"  WARNING: {res} m stack. The frozen models were trained at 0.5 m, and the 1 m "
              f"models expect roughness_5 where features_<sfx>.tif holds roughness_11.")
    ch: dict[str, np.ndarray] = {}
    valid = np.isfinite(dem).astype(np.float32)
    z0 = np.where(valid.astype(bool), dem, 0).astype(np.float32)

    def lrm(size: int) -> np.ndarray:
        sm = uniform_filter(z0, size=size, mode="nearest")
        sc = uniform_filter(valid, size=size, mode="nearest")
        smooth = np.where(sc > 0, sm / sc, np.nan)
        return (dem - smooth).astype(np.float32)

    def tpi(r_m: float) -> np.ndarray:
        return (dem - nanmean_filter(dem, disk_kernel(r_m / res))).astype(np.float32)

    ch["lrm_25"] = save("lrm_25", lrm(25))
    ch["lrm_5"] = save("lrm_5", lrm(5))
    ch["slope"] = save("slope", slope_florinsky(dem, res))
    ch["tpi_05"] = save("tpi_05", tpi(5.0))
    ch["openness_pos"], ch["openness_neg"] = openness(
        dem, L_cells=int(OPENNESS_L_M / res), cellsize=res)
    save("openness_pos", ch["openness_pos"])
    save("openness_neg", ch["openness_neg"])
    ch["roughness_11"] = save("roughness_11", roughness(dem, 11))
    write_features(out("features"), ch, transform=transform, crs=dst_crs)
    print(f"  wrote features_{sfx}.tif  ({time.time() - t_start:.0f}s)")

    # 3) Everything else.
    if not ml_only:
        dsm = read_tif(out("dsm"))
        chm = save("chm", np.where(np.isnan(dsm) | np.isnan(dem), np.nan,
                                   np.maximum(dsm - dem, 0)).astype(np.float32))
        hs = hillshade_horn(dem, res)
        save("hillshade", hs, nodata=-32768)
        save("roughness_5", roughness(dem, 5))
        save("roughness_11_clean", roughness_clean(dem, 11))
        rk = disk_kernel(10 / res)
        local_relief = save("local_relief_10",
                            (_nanmax_disk(dem, rk) - _nanmin_disk(dem, rk)).astype(np.float32))
        save("lrm_3", lrm(3))
        lrm11 = save("lrm_11", lrm(11))
        t15 = save("tpi_15", tpi_wide(dem, 15.0 / res))
        save("tpi_25", tpi_wide(dem, 25.0 / res))
        gy, gx = np.gradient(t15, res)
        save("tpi_grad_mag", np.hypot(gx, gy).astype(np.float32))
        save("tpi_grad_dir", (np.degrees(np.arctan2(gx, -gy)) % 360).astype(np.float32))

    extra_info = {}
    if extras:
        extra_info = build_extras(extras, dem, out=out, res=res, transform=transform,
                                  crs=dst_crs, openness_pos=ch["openness_pos"])

    if overview and not ml_only:
        step = max(1, max(H, W) // 1200)
        panels = [
            ("hillshade", np.where(hs == -32768, np.nan, hs), "gray", (None, None)),
            ("DEM (m)", dem, "terrain", (None, None)),
            ("slope (deg)", ch["slope"], "magma", (0, 30)),
            ("ground intensity", read_tif(out("intensity_ground")), "cividis", (None, None)),
            ("ground density", read_tif(out("ground_density"), with_nan=False), "viridis", (0, 8)),
            ("CHM (m)", chm, "Greens", (0, 30)),
            ("LRM 5", ch["lrm_5"], "RdBu_r", (-0.6, 0.6)),
            ("LRM 11", lrm11, "RdBu_r", (-0.8, 0.8)),
            ("TPI 15 m", t15, "RdBu_r", (-0.5, 0.5)),
            ("openness_pos", ch["openness_pos"], "viridis", (None, None)),
            ("openness_neg", ch["openness_neg"], "viridis", (None, None)),
            ("local relief (10 m)", local_relief, "magma", (0, 3)),
        ]
        fig, axes = plt.subplots(3, 4, figsize=(20, 18))
        for ax, (title, a, cmap, lim) in zip(axes.ravel(), panels):
            kw = {"cmap": cmap, "extent": [x0, x1, y0, y1]}
            if lim[0] is not None:
                kw["vmin"], kw["vmax"] = lim
            im = ax.imshow(a[::step, ::step], **kw)
            ax.set_title(title, fontsize=10)
            ax.set_xticks([]); ax.set_yticks([])
            plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        fig.suptitle(f"{sfx} — {res:g} m derivative stack", fontsize=14)
        fig.tight_layout(rect=[0, 0, 1, 0.98])
        fig.savefig(out("tile_overview", "png"), dpi=120, bbox_inches="tight")
        plt.close(fig)
        print(f"  wrote tile_overview_{sfx}.png")

    pdal_v = subprocess.run([PDAL_EXE, "--version"], capture_output=True, text=True).stdout
    write_provenance(out_dir, sfx, {
        "argv": sys.argv, "tiles": [{"path": str(t), "bytes": t.stat().st_size} for t in tiles],
        "bbox": [x0, y0, x1, y1], "res": res, "crs": dst_crs, "src_crs": src_crs,
        "dem_method": dem_method, "dem_reused": "dem" not in want,
        # point-stage settings apply only to rasters made in this run
        **({"crop_buffer_m": CROP_BUFFER_M, "withheld_dropped": True} if want else {}),
        **({"delaunay_subtiles": subtiles, "subtile_overlap_m": DEM_SUBTILE_OVERLAP_M}
           if "dem" in want and dem_method == "delaunay" else {}),
        "rebuilt": sorted(want), "ml_only": ml_only, "band_order": list(ML_CHANNELS),
        "pdal": next((ln.strip() for ln in pdal_v.splitlines() if "pdal" in ln.lower()), ""),
        "numpy": np.__version__, "extras": list(extras), **extra_info,
        "wall_s": round(time.time() - t_start, 1)})
    print(f"=== {sfx} DONE in {time.time() - t_start:.0f}s ===\n")


def extras_from_existing(out_dir: Path, sfx: str, extras) -> list[str]:
    """Add extra layers beside an existing stack; touches none of its rasters."""
    t_start = time.time()
    out = lambda stem, ext="tif": out_dir / f"{stem}_{sfx}.{ext}"
    with rasterio.open(out("dem")) as ds:
        transform, crs, res = ds.transform, ds.crs, ds.res[0]
    dem = read_tif(out("dem"))
    op = read_tif(out("openness_pos")) if out("openness_pos").exists() else None
    print(f"=== {sfx} extras {','.join(extras)} @ {res} m ===")
    info = build_extras(extras, dem, out=out, res=res, transform=transform, crs=crs,
                        openness_pos=op)
    write_provenance(out_dir, f"{sfx}:extras", {
        "argv": sys.argv, "dem": str(out("dem")), "res": res, "extras": list(extras), **info,
        "wall_s": round(time.time() - t_start, 1)})
    print(f"=== {sfx} extras DONE in {time.time() - t_start:.0f}s ===")
    return list(info.get("extras_failed", {}))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tiles", help="Glob (relative to repo root) or comma-separated paths")
    ap.add_argument("--bbox", help="X0,Y0,X1,Y1 in target CRS (m)")
    ap.add_argument("--suffix", required=True, help="Output suffix (e.g. 9t_1m)")
    ap.add_argument("--res", type=float, default=1.0)
    ap.add_argument("--crs", default=DST_CRS, help=f"Target CRS (default {DST_CRS})")
    ap.add_argument("--src-crs", default=None,
                    help="Source CRS for reprojection (omit if source already in target CRS)")
    ap.add_argument("--merge-path", default=None,
                    help="Also write the cropped points to this LAS (not needed by the builder)")
    ap.add_argument("--overwrite", action="store_true",
                    help="Rebuild outputs that already exist")
    ap.add_argument("--out-dir", default=None,
                    help="Explicit output directory (default: data/<suffix>/derived/)")
    ap.add_argument("--dem-method", default="delaunay", choices=["delaunay", "gdal"],
                    help="DEM interpolation: delaunay (TIN, high RAM) or gdal (IDW, streams — use for dense QL1)")
    ap.add_argument("--ml-only", action="store_true",
                    help="Only the DEM, the seven model channels and features_<sfx>.tif")
    ap.add_argument("--extras", default="", help=f"Comma list of: {','.join(EXTRAS)}")
    ap.add_argument("--with-extras", action="store_true", help="All extras")
    ap.add_argument("--extras-only", action="store_true",
                    help="Add extras from the DEM already in --out-dir; no points needed")
    ap.add_argument("--no-overview", action="store_true")
    args = ap.parse_args()

    extras = EXTRAS if args.with_extras else tuple(e for e in args.extras.split(",") if e)
    if set(extras) - set(EXTRAS):
        ap.error(f"unknown extras {sorted(set(extras) - set(EXTRAS))}; choose from {EXTRAS}")
    if args.extras_only:
        if not (extras and args.out_dir):
            ap.error("--extras-only needs --out-dir and --extras or --with-extras")
        return 1 if extras_from_existing(Path(args.out_dir), args.suffix, extras) else 0
    if not (args.tiles and args.bbox):
        ap.error("--tiles and --bbox are required")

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
          dem_method=args.dem_method, ml_only=args.ml_only, extras=extras,
          overview=not args.no_overview)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### 4. Derivatives -> RRIM
`notebooks/wellsight_v2/s1_build/_make_rrim.py` (167 lines, sha1 cc9007ed3b)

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
TEAL = np.array([0, 158, 162], np.float32)     # concave  (valley / pit)  -> depression tint
GRAY = np.array([138, 138, 138], np.float32)   # flat
YELLOW = np.array([254, 255, 172], np.float32) # convex   (ridge)         -> ridge tint
WHITE = np.array([255, 255, 255], np.float32)  # slope 0  (flat)
RED = np.array([182, 39, 0], np.float32)       # slope high (steep)       -> vivid red
# Neutral base ramp of Chiba et al. (2008), for --gray-base.
BLACK_N = np.array([20, 20, 20], np.float32)
WHITE_N = np.array([255, 255, 255], np.float32)


def _read(path, out_shape=None):
    with rasterio.open(path) as ds:
        a = ds.read(1, out_shape=out_shape, resampling=Resampling.bilinear).astype("float32")
        if ds.nodata is not None and not np.isnan(ds.nodata):
            a = np.where(a == ds.nodata, np.nan, a)
        return a, ds.profile


def _diverge(t, neg_color, pos_color, mid_color):
    """t in [-1,1] -> RGB via mid->neg (t<0) / mid->pos (t>0). Returns (...,3)."""
    t = t[..., None]
    lo = mid_color + (neg_color - mid_color) * (-t)   # t<0
    hi = mid_color + (pos_color - mid_color) * (t)    # t>=0
    return np.where(t < 0, lo, hi)


def _stretch(a, pct, dlim):
    """Colour limit: the given one, else a percentile of |a|; never 0 or NaN."""
    if dlim is None:
        finite = np.abs(a[np.isfinite(a)])
        dlim = np.percentile(finite, pct) if finite.size else 1.0
    return float(dlim) if np.isfinite(dlim) and dlim > 0 else 1.0


def build_rrim(tile_dir, tile, simple=False, slope_hi=40.0, do_pct=98.0,
               base_brightness=18.0, suffix="1m", dlim=None, gray_base=False):
    # Input filenames are `<name>_<tile>_<suffix>.tif` — suffix is "1m" for the
    # data_3x3 build, "05" for the native 0.5 m 9t stack (slope_9t_05.tif, etc.).
    slope, prof = _read(os.path.join(tile_dir, f"slope_{tile}_{suffix}.tif"))
    valid = np.isfinite(slope)

    if simple:
        # Local Relief Model base (Simple Red Relief). Prefer the 11-cell LRM.
        lrm_path = os.path.join(tile_dir, f"lrm_11_{tile}_{suffix}.tif")
        base_raw, _ = _read(lrm_path)
        dlim = _stretch(base_raw, do_pct, dlim)
        t = np.clip(base_raw / dlim, -1, 1)
        base_label = "LRM-11 (Simple Red Relief)"
    else:
        op, _ = _read(os.path.join(tile_dir, f"openness_pos_{tile}_{suffix}.tif"))
        on, _ = _read(os.path.join(tile_dir, f"openness_neg_{tile}_{suffix}.tif"))
        do = (op - on) / 2.0                    # differential openness (deg)
        valid &= np.isfinite(op) & np.isfinite(on)
        dlim = _stretch(do, do_pct, dlim)
        t = np.clip(do / dlim, -1, 1)
        base_label = f"differential openness (±{dlim:.2f} deg)"

    t = np.nan_to_num(t, nan=0.0)
    ends = (BLACK_N, WHITE_N) if gray_base else (TEAL, YELLOW)
    base = _diverge(t, ends[0], ends[1], GRAY) + np.float32(base_brightness)
    base = np.clip(base, 0, 255)

    # red slope overlay: 0 deg -> white, slope_hi -> vivid red
    u = np.clip(np.nan_to_num(slope, nan=0.0) / np.float32(slope_hi), 0, 1)[..., None]
    slope_rgb = WHITE + (RED - WHITE) * u

    rrim = base * slope_rgb / np.float32(255.0)  # multiply blend
    rrim = np.clip(rrim, 0, 255)
    rrim[~valid] = 255.0                        # nodata -> white
    rrim = rrim.astype("uint8")

    return rrim, prof, base_label, dlim, slope_hi, valid


def main(argv: list[str] | None = None):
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
    ap.add_argument("--dlim", type=float, default=None,
                    help="fixed colour limit for the base layer (default: 98th percentile per tile)")
    ap.add_argument("--gray-base", action="store_true",
                    help="neutral black-grey-white base (Chiba 2008) instead of teal-grey-yellow")
    args = ap.parse_args(argv)

    # Area-major layout: data/<area>/derived/<res>/. Resolved through path_for so
    # a future directory move stays one edit in config/paths.toml. The old default
    # was the pre-2026-08-13 path data/derivatives/tiles/data_3x3/<region>/<tile>,
    # which no longer exists.
    if args.dir is None:
        args.dir = str(path_for("derived") / args.tile / "derived" / args.suffix)

    rrim, prof, base_label, dlim, shi, valid = build_rrim(
        args.dir, args.tile, simple=args.simple, slope_hi=args.slope_hi,
        suffix=args.suffix, dlim=args.dlim, gray_base=args.gray_base)
    H, W, _ = rrim.shape
    base = "simple" if args.simple else "openness"
    out_tif = os.path.join(args.dir, f"rrim_{base}_{args.tile}_{args.suffix}.tif")

    prof.update(count=3, dtype="uint8", nodata=None, compress="deflate",
                predictor=2, tiled=True, blockxsize=512, blockysize=512, photometric="RGB",
                num_threads="all_cpus")
    # Internal mask, so GIS tools can tell nodata from white without a sidecar file.
    with rasterio.Env(GDAL_TIFF_INTERNAL_MASK=True), rasterio.open(out_tif, "w", **prof) as ds:
        for b in range(3):
            ds.write(rrim[:, :, b], b + 1)
        ds.write_mask(valid)
    sz = os.path.getsize(out_tif) / 1e6
    print(f"wrote {out_tif}  ({W}x{H}, {sz:.1f} MB)  base={base_label}  slope_hi={shi}")

    # preview PNG (downsampled) next to the tif, with a title bar
    try:
        from PIL import Image, ImageDraw, ImageFont
        step = max(1, int(max(H, W) / 1600))
        prev = Image.fromarray(rrim[::step, ::step])
        sheet = Image.new("RGB", (prev.width, prev.height + 40), "white")
        sheet.paste(prev, (0, 40))
        ImageDraw.Draw(sheet).text(
            (prev.width // 2, 20), f"RRIM · {args.tile} ({args.suffix}) · {base_label}",
            fill="black", anchor="mm", font=ImageFont.load_default(size=22))
        out_png = os.path.join(args.dir, f"rrim_{base}_{args.tile}_{args.suffix}_preview.png")
        sheet.save(out_png, compress_level=1)
        print(f"wrote {out_png}  ({prev.width}x{prev.height})")
    except Exception as e:
        print("preview skipped:", type(e).__name__, e)


if __name__ == "__main__":
    main()
```

### 5. Driver: one command, .laz -> RRIM
`notebooks/wellsight_v2/s1_build/_run_lidar_to_rrim.py` (145 lines, sha1 609036bb6d)

```python
"""One command from .laz to RRIM for a Western PA 1.5 km tile.

    1. find the tile and its 8 neighbours (--download rebuilds missing ones from AWS)
    2. _build_derivatives.py : DEM, the 7 model channels, features_<sfx>.tif, other layers
    3. _make_rrim.py         : RRIM (viewing only, not a model input)

Only a driver: all processing lives in those scripts, so there is one copy of it.

    python notebooks/wellsight_v2/s1_build/_run_lidar_to_rrim.py --tile 606605
    python notebooks/wellsight_v2/s1_build/_run_lidar_to_rrim.py --tile 606605 --download --with-extras
    python notebooks/wellsight_v2/s1_build/_run_lidar_to_rrim.py --tile 606605 --dry-run

Outputs: data/<tile>/derived/05/ (--out-dir changes it). An existing DEM there is
REUSED unless --overwrite is given; the layers derived from it are rewritten.
"""
from __future__ import annotations

import argparse
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
LAZ_DIR = ROOT / "data/_source/lidar/westernpa"
PREFIX = "USGS_LPC_PA_WesternPA_2019_D20_17T"
SIZE = 1500


def corner(tile: str) -> tuple[int, int]:
    """Lower-left corner of a tile id such as 606605 (EPSG:6346, 1,500 m grid)."""
    e_km, n_km = int(tile[:3]), int(tile[3:]) + 4000
    x, y = (math.ceil(k * 1000 / SIZE) * SIZE for k in (e_km, n_km))
    if (x // 1000, y // 1000) != (e_km, n_km):
        raise ValueError(f"{tile} is not a corner of the 1,500 m grid (did you mean "
                         f"{x // 1000:03d}{y // 1000 - 4000:03d}?)")
    return x, y


def usgs_name(x: int, y: int) -> str:
    """USGS name part, e.g. PG606605: MGRS 100 km square (UTM zone 17) + km."""
    col = "JKLMNPQR"[x // 100_000 - 1]
    row = "ABCDEFGHJKLMNPQRSTUV"[(y // 100_000) % 20]
    return f"{col}{row}{x // 1000:03d}{y // 1000 - 4000:03d}"


def laz_path(name: str) -> Path:
    return LAZ_DIR / f"{PREFIX}{name}.laz"


def environment() -> dict:
    """The current environment, with the pdal CLI findable."""
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    if not shutil.which("pdal"):
        for base in ("miniconda3", "anaconda3"):
            folder = Path.home() / base / "envs/lidar/Library/bin"
            if (folder / "pdal.exe").exists():
                # first, so another GDAL/PROJ on PATH cannot shadow conda's DLLs
                env["PATH"] = str(folder) + os.pathsep + env.get("PATH", "")
                break
        else:
            sys.exit("pdal CLI not found: put it on PATH (conda env 'lidar')")
    return env


def run(cmd: list, env: dict, dry: bool, check: bool = True) -> int:
    print("\n>", subprocess.list2cmdline([str(c) for c in cmd]), flush=True)
    if dry:
        return 0
    rc = subprocess.run([str(c) for c in cmd], cwd=ROOT, env=env).returncode
    if rc and check:
        sys.exit(f"step failed (rc={rc})")
    return rc


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tile", required=True, help="six digits, e.g. 606605")
    ap.add_argument("--margin", type=float, default=100.0, help="metres around the tile (default 100)")
    ap.add_argument("--bbox", help="X0,Y0,X1,Y1 instead of tile + margin")
    ap.add_argument("--res", type=float, default=0.5)
    ap.add_argument("--out-dir", help="default: data/<tile>/derived/<res>")
    ap.add_argument("--download", action="store_true", help="rebuild missing tiles from the AWS copy")
    ap.add_argument("--overwrite", action="store_true", help="rebuild DEM/DSM/density/intensity too")
    ap.add_argument("--ml-only", action="store_true", help="model channels only (no RRIM)")
    ap.add_argument("--with-extras", action="store_true", help="also breach, fill, sink depth, SVF, geomorphons")
    ap.add_argument("--no-rrim", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not (len(a.tile) == 6 and a.tile.isdigit()):
        ap.error("--tile must be six digits")

    venv = ROOT / ".venv/Scripts/python.exe"
    py = venv if venv.exists() else Path(sys.executable)
    env = environment()

    x, y = corner(a.tile)
    centre = usgs_name(x, y)
    names = [usgs_name(x + dx, y + dy) for dx in (-SIZE, 0, SIZE) for dy in (-SIZE, 0, SIZE)]

    missing = [n for n in names if not laz_path(n).exists()]
    if missing and a.download:
        # an import error must not look like "that tile does not exist"
        run([py, "-c", "import laspy, lazrs, pyproj, requests, numpy"], env, a.dry_run)
        # a tile may not exist at all (water, survey edge), so a failure here is not fatal
        run([py, ROOT / "tools/fetch_lidar_aws_pa.py", "--tiles",
             ",".join("17T" + n for n in missing)], env, a.dry_run, check=False)
        missing = [n for n in names if not laz_path(n).exists()]
    if laz_path(centre) in [laz_path(n) for n in missing] and not a.dry_run:
        sys.exit(f"the tile itself is missing: {laz_path(centre)} (try --download)")
    if missing:
        print(f"WARNING: {len(missing)} of 9 tiles absent, the margin may have gaps: {missing}")
    tiles = [laz_path(n) for n in names if n not in missing or a.dry_run]

    if a.bbox:
        bbox = a.bbox
    else:
        m = a.margin
        bbox = ",".join(f"{v:.2f}" for v in (x - m, y - m, x + SIZE + m, y + SIZE + m))
    tag = "05" if a.res == 0.5 else f"{a.res:g}m"
    sfx = f"{a.tile}_{tag}"
    out_dir = Path(a.out_dir) if a.out_dir else ROOT / "data" / a.tile / "derived" / tag
    if (out_dir / f"dem_{sfx}.tif").exists() and not a.overwrite:
        print(f"NOTE: reusing the DEM already in {out_dir} (--overwrite rebuilds it)")

    cmd = [py, HERE / "_build_derivatives.py", "--tiles", ",".join(str(t) for t in tiles),
           "--bbox", bbox, "--res", f"{a.res:g}", "--suffix", sfx, "--out-dir", out_dir]
    cmd += ["--ml-only"] * a.ml_only + ["--with-extras"] * a.with_extras + ["--overwrite"] * a.overwrite
    run(cmd, env, a.dry_run)

    if not (a.ml_only or a.no_rrim):
        argv = ["--tile", a.tile, "--suffix", tag, "--dir", str(ROOT / out_dir)]
        if not a.dry_run and Path(sys.executable).resolve() == py.resolve():
            import _make_rrim                      # same interpreter: skip a Python start
            _make_rrim.main(argv)
        else:
            run([py, HERE / "_make_rrim.py", *argv], env, a.dry_run)
    print(f"\nfeatures: {out_dir / f'features_{sfx}.tif'}")


if __name__ == "__main__":
    main()
```
