"""Derivative stacks for the multi-state county LAZ download (I:\\lidar\\<County>).

Each county folder holds USGS 3DEP LPC tiles in that project's native CRS
(13 different CRSs: UTM 11-15N, Albers, and US-survey-foot / intl-foot state
plane). The canonical builder (`_build_derivatives.build`) assumes metres, so
every county is put on one metric grid first, then built block by block.

Stages, per county
  A. Normalise + split: each source tile is streamed once (laspy), XY reprojected
     with pyproj to NAD83(2011) / UTM zone of the county centre (EPSG 6329+zone),
     Z scaled to metres, and every point appended to the LAZ piece of each
     buffered 1 km cell it falls in (<County>/_cells_utm/<E>_<N>/<tile>.laz).
     Why: feet kernels and feet Z would make LRM/TPI/openness incomparable to
     the PA stacks; splitting once means 5 km source tiles are not re-read per
     block. (A COPC-per-tile stage was tried first and dropped: ~10 min and
     ~8 GB RAM per 74 M-point tile, >8 h for the whole download.)
  B. Blocks: a 1 km grid aligned to multiples of 1000 m. Each block reads its
     cell + 30 m buffer (its pieces from stage A), runs build() unchanged
     (1 m, delaunay DEM, same parameters as the PA stacks), then crops back to
     the cell so blocks tile seamlessly. 30 m covers the widest kernel
     (openness L = 25 m, TPI r = 25 m).
     Void mask: cells > VOID_M from any lidar return are set to nodata in every
     layer, so the TIN does not paint ramps across missing tiles (see
     I:\\lidar\\failed_downloads.txt) or unreturned water.
  C. Per layer, a county-wide VRT; a 4-panel overview PNG; a summary JSON.

Outputs (outside the repo, beside the source tiles)
  I:\\lidar\\<County>\\derived\\<layer>\\<layer>_<tag>_<E>_<N>.tif   1 km blocks
  I:\\lidar\\<County>\\derived\\<layer>_<tag>.vrt                    county mosaic
  I:\\lidar\\<County>\\derived\\overview_<tag>.png
  I:\\lidar\\<County>\\derived\\_PROVENANCE.json
  <E>,<N> = block south-west corner in km (UTM). <tag> = e.g. oh_morgan.

Resumable: a block whose layer files all exist is skipped; a tile with a
_cells_utm/_done marker is not re-split. Cell pieces are deleted after a county
completes unless --keep-cells (C: has no room, and the data drive cannot hold pieces +
derivatives for every county at once).

Usage
  python notebooks/wellsight_v2/s1_build/_build_derivatives_us_counties.py            # all
  python ... --counties Ohio_Morgan,Kansas_Labette --max-blocks 2 --keep-cells      # pilot
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import laspy
import numpy as np
import rasterio
from pyproj import CRS, Transformer
from rasterio.windows import Window
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from _common import PDAL_EXE  # noqa: E402

LIDAR_ROOT = Path(r"I:\lidar")
BLOCK_M = 1000
BUF_M = 30
RES = 1.0
C_MIN_FREE_GB = 2.0   # pause guard, see build_block
VOID_M = 25          # cells farther than this from any return -> nodata
LAYERS = [
    "dem", "dsm", "chm", "hillshade", "slope", "ground_density",
    "intensity_ground", "roughness_5", "local_relief_10",
    "lrm_3", "lrm_5", "lrm_11", "lrm_25", "tpi_05", "tpi_15", "tpi_25",
    "tpi_grad_mag", "tpi_grad_dir", "openness_pos", "openness_neg",
]
UNIT_TO_M = {"metre": 1.0, "meter": 1.0, "us survey foot": 1200 / 3937,
             "foot": 0.3048, "foot_us": 1200 / 3937}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def county_tag(name: str) -> str:
    """'Ohio_Morgan' -> 'oh_morgan' (USPS state code + county)."""
    st = {"Arizona": "az", "Arkansas": "ar", "California": "ca", "Colorado": "co",
          "Illinois": "il", "Indiana": "in", "Kansas": "ks", "Kentucky": "ky",
          "Louisiana": "la", "Missouri": "mo", "NewMexico": "nm", "NewYork": "ny",
          "NorthDakota": "nd", "Ohio": "oh", "Oklahoma": "ok", "Tennessee": "tn",
          "Texas": "tx", "WestVirginia": "wv", "Wyoming": "wy"}
    s, c = name.split("_", 1)
    return f"{st.get(s, s.lower())}_{c.lower()}"


def run_pdal(stages: list, tmp_json: Path, timeout: int = 7200) -> None:
    """CLAUDE.md run_pipeline pattern: JSON to a temp file, PDAL CLI via subprocess."""
    tmp_json.parent.mkdir(parents=True, exist_ok=True)
    tmp_json.write_text(json.dumps({"pipeline": stages}, indent=1))
    r = subprocess.run([PDAL_EXE, "pipeline", str(tmp_json)],
                       capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"PDAL failed ({tmp_json.name}): {r.stderr[-1500:]}")
    tmp_json.unlink(missing_ok=True)


def unit_factor(axis_crs: CRS) -> float:
    u = axis_crs.axis_info[0].unit_name.lower()
    if u not in UNIT_TO_M:
        raise ValueError(f"unknown unit {u!r} in {axis_crs.name}")
    return UNIT_TO_M[u]


def source_crs_info(tiles: list[Path]) -> dict:
    """Horizontal WKT, XY and Z unit factors; checks every tile agrees."""
    seen = {}
    for t in tiles:
        with laspy.open(str(t)) as lf:
            c = lf.header.parse_crs()
        if c is None:
            raise ValueError(f"no CRS in {t.name}")
        seen.setdefault(c.to_wkt(), []).append(t.name)
    if len(seen) > 1:
        raise ValueError(f"mixed CRS in county: {[v[:2] for v in seen.values()]}")
    c = CRS.from_wkt(next(iter(seen)))
    if c.is_compound:
        h, v = c.sub_crs_list[0], c.sub_crs_list[1]
        zf, zsrc = unit_factor(v), f"vertical CRS {v.name}"
    else:
        h = c
        # USGS LPC convention: Z in the horizontal unit when no vertical CRS is given
        zf, zsrc = unit_factor(h), "assumed = horizontal unit (no vertical CRS)"
    return {"h_wkt": h.to_wkt(), "h_name": h.name, "h_epsg": h.to_epsg(),
            "xy_factor": unit_factor(h), "z_factor": zf, "z_source": zsrc,
            "compound": c.is_compound}


def utm_epsg_for(tiles: list[Path], h_wkt: str) -> int:
    xs, ys = [], []
    for t in tiles:
        with laspy.open(str(t)) as lf:
            h = lf.header
            xs += [h.mins[0], h.maxs[0]]; ys += [h.mins[1], h.maxs[1]]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    lon, lat = Transformer.from_crs(CRS.from_wkt(h_wkt), 4326, always_xy=True).transform(cx, cy)
    zone = int((lon + 180) // 6) + 1
    return 6329 + zone          # NAD83(2011) / UTM zone N (6339 = 10N ... 6348 = 19N)


# ---------------------------------------------------------------------------
# stage A: tile -> metric LAZ pieces, one per buffered 1 km cell
# ---------------------------------------------------------------------------

def split_tile(src: Path, cells_dir: Path, info: dict, epsg: int,
               cell_keys: set) -> list[tuple[int, int]]:
    """Stream one source tile: reproject XY (pyproj), scale Z to metres, and
    append every point to the LAZ piece of each buffered cell it falls in
    (a point within BUF_M of a cell edge goes to both cells). Pieces are
    <cells_dir>/<E>_<N>/<tile stem>.laz. A .done marker makes it resumable."""
    done = cells_dir / "_done" / f"{src.stem}.done"
    if done.exists():
        rec = json.loads(done.read_text())
        # a pilot splits into a subset of cells; re-split if this run wants more
        if {tuple(k) for k in rec["requested"]} >= set(cell_keys):
            return [tuple(k) for k in rec["written"]]
    tr = Transformer.from_crs(CRS.from_wkt(info["h_wkt"]), epsg, always_xy=True)
    zf = info["z_factor"]
    writers: dict[tuple[int, int], laspy.LasWriter] = {}
    parts: dict[tuple[int, int], Path] = {}
    try:
        with laspy.open(str(src)) as lf:
            pf = lf.header.point_format
            for pts in lf.chunk_iterator(4_000_000):
                ux, uy = tr.transform(np.asarray(pts.x), np.asarray(pts.y))
                uz = np.asarray(pts.z) * zf
                lo_e = np.floor((ux - BUF_M) / 1000).astype(np.int64)
                hi_e = np.floor((ux + BUF_M) / 1000).astype(np.int64)
                lo_n = np.floor((uy - BUF_M) / 1000).astype(np.int64)
                hi_n = np.floor((uy + BUF_M) / 1000).astype(np.int64)
                for e in range(int(lo_e.min()), int(hi_e.max()) + 1):
                    me = (lo_e <= e) & (hi_e >= e)
                    if not me.any():
                        continue
                    for n in range(int(lo_n.min()), int(hi_n.max()) + 1):
                        if (e, n) not in cell_keys:
                            continue
                        m = me & (lo_n <= n) & (hi_n >= n)
                        if not m.any():
                            continue
                        if (e, n) not in writers:
                            hdr = laspy.LasHeader(point_format=pf, version="1.4")
                            hdr.scales = np.array([0.01, 0.01, 0.01])
                            hdr.offsets = np.array([e * 1000.0, n * 1000.0, 0.0])
                            hdr.add_crs(CRS.from_epsg(epsg))
                            d = cells_dir / f"{e}_{n}"
                            d.mkdir(parents=True, exist_ok=True)
                            parts[(e, n)] = d / f"{src.stem}.part.laz"
                            writers[(e, n)] = laspy.open(str(parts[(e, n)]), mode="w",
                                                         header=hdr, do_compress=True)
                        arr = pts.array[m].copy()
                        arr["X"] = np.round((ux[m] - e * 1000.0) / 0.01).astype(np.int32)
                        arr["Y"] = np.round((uy[m] - n * 1000.0) / 0.01).astype(np.int32)
                        arr["Z"] = np.round(uz[m] / 0.01).astype(np.int32)
                        writers[(e, n)].write_points(laspy.PackedPointRecord(arr, pf))
    finally:
        for w in writers.values():
            w.close()
    for k, pth in parts.items():
        pth.replace(pth.with_name(pth.name.replace(".part.laz", ".laz")))
    done.parent.mkdir(parents=True, exist_ok=True)
    keys = sorted(parts)
    done.write_text(json.dumps({"requested": sorted(cell_keys), "written": keys}))
    return keys


# ---------------------------------------------------------------------------
# stage B: one block
# ---------------------------------------------------------------------------

def block_files(der: Path, tag: str, e: int, n: int) -> dict[str, Path]:
    return {L: der / L / f"{L}_{tag}_{e}_{n}.tif" for L in LAYERS}


def build_block(args: tuple) -> dict:
    (cell_dir, e, n, epsg, tag, der, tmp_root) = args
    pieces = sorted(cell_dir.glob("*.laz")) if cell_dir.exists() else []
    pieces = [c for c in pieces if not c.name.endswith(".part.laz")]
    finals = block_files(der, tag, e, n)
    if all(p.exists() for p in finals.values()):
        return {"block": f"{e}_{n}", "status": "skip"}
    if not pieces:
        return {"block": f"{e}_{n}", "status": "empty", "points": 0}
    # C: holds the system-managed pagefile; it grows with memory commit and
    # C: had 2.7 GB free on 2026-12-03. Refuse to start a block when C: is low;
    # the block is reported as failed and is rebuilt on the next (resumed) run.
    if shutil.disk_usage("C:\\").free < C_MIN_FREE_GB * 1e9:
        return {"block": f"{e}_{n}", "status": "fail", "error": "C: free space low; deferred"}
    t0 = time.time()
    x0, y0 = e * 1000 - BUF_M, n * 1000 - BUF_M
    x1, y1 = (e + 1) * 1000 + BUF_M, (n + 1) * 1000 + BUF_M
    sfx = f"{tag}_{e}_{n}"
    work = tmp_root / sfx
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    try:
        las = work / f"blk_{sfx}.las"
        bounds = f"([{x0},{x1}],[{y0},{y1}])"
        stages = [{"type": "readers.las", "filename": str(c)} for c in pieces]
        if len(pieces) > 1:
            stages.append({"type": "filters.merge"})
        stages.append({"type": "filters.crop", "bounds": bounds})
        stages.append({"type": "writers.las", "filename": str(las),
                       "minor_version": 4, "dataformat_id": 6,
                       "a_srs": f"EPSG:{epsg}", "compression": "false",
                       "scale_x": 0.01, "scale_y": 0.01, "scale_z": 0.01,
                       "offset_x": "auto", "offset_y": "auto", "offset_z": "auto"})
        run_pdal(stages, work / "_pl_read.json")
        with laspy.open(str(las)) as lf:
            npts = lf.header.point_count
        if npts < 1000:
            return {"block": f"{e}_{n}", "status": "empty", "points": int(npts)}

        import io, contextlib
        from _build_derivatives import build
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            build([las], x0=x0, y0=y0, x1=x1, y1=y1, res=RES, sfx=sfx,
                  dst_crs=f"EPSG:{epsg}", out_dir=work / "stack",
                  skip_existing=False, overview=False)

        # void mask from DSM coverage (any first return), on the buffered grid
        with rasterio.open(work / "stack" / f"dsm_{sfx}.tif") as ds:
            dsm = ds.read(1, masked=True)
        void = ndi.distance_transform_edt(dsm.mask) * RES > VOID_M
        b = int(BUF_M / RES)
        win = Window(b, b, int(BLOCK_M / RES), int(BLOCK_M / RES))
        void_c = void[b:b + win.height, b:b + win.width]
        # DEM validity on the cell: every layer is masked where the DEM is
        # nodata (WBT tags -32768 as nodata but writes -9999 values where its
        # input DEM was nodata, which would otherwise leak as real cells).
        with rasterio.open(work / "stack" / f"dem_{sfx}.tif") as ds:
            dcell = ds.read(1, window=win, masked=True)
        bad = np.ma.getmaskarray(dcell) | ~np.isfinite(dcell.filled(np.nan)) | void_c
        if bad.all():
            return {"block": f"{e}_{n}", "status": "empty", "points": int(npts),
                    "note": "no valid DEM inside the cell (buffer-only points)"}
        v = dcell.filled(np.nan)[~bad]
        stats = {"z_min": float(v.min()), "z_max": float(v.max()),
                 "dem_valid_pct": round(100 * v.size / bad.size, 2)}
        for L, dst in finals.items():
            src = work / "stack" / f"{L}_{sfx}.tif"
            with rasterio.open(src) as ds:
                prof = ds.profile.copy()
                a = ds.read(1, window=win)
                tr = ds.window_transform(win)
            nod = prof.get("nodata")
            if nod is not None:
                a = a.copy(); a[bad] = nod
                if np.issubdtype(a.dtype, np.floating):
                    a[~np.isfinite(a)] = nod
            prof.update(width=win.width, height=win.height, transform=tr,
                        blockxsize=256, blockysize=256, tiled=True)
            dst.parent.mkdir(parents=True, exist_ok=True)
            tmpdst = dst.with_suffix(".part.tif")
            with rasterio.open(tmpdst, "w", **prof) as out:
                out.write(a, 1)
            tmpdst.replace(dst)
        return {"block": f"{e}_{n}", "status": "ok", "points": int(npts),
                "void_pct": round(100 * float(void_c.mean()), 2),
                "sec": round(time.time() - t0, 1), **stats}
    except Exception as ex:  # keep going; failures are listed in the summary
        return {"block": f"{e}_{n}", "status": "fail", "error": f"{ex}",
                "trace": traceback.format_exc()[-1500:]}
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ---------------------------------------------------------------------------
# stage C: VRT + overview
# ---------------------------------------------------------------------------

def build_vrts(der: Path, tag: str) -> list[Path]:
    vrts = []
    for L in LAYERS:
        tifs = sorted((der / L).glob(f"{L}_{tag}_*.tif"))
        tifs = [t for t in tifs if not t.name.endswith(".part.tif")]
        if not tifs:
            continue
        lst = der / L / "_vrt_inputs.txt"
        lst.write_text("\n".join(str(t) for t in tifs))
        vrt = der / f"{L}_{tag}.vrt"
        r = subprocess.run(["gdalbuildvrt", "-q", "-input_file_list", str(lst), str(vrt)],
                           capture_output=True, text=True)
        lst.unlink(missing_ok=True)
        if r.returncode != 0:
            print(f"    gdalbuildvrt {L}: {r.stderr[-400:]}")
            continue
        vrts.append(vrt)
    return vrts


def overview_png(der: Path, tag: str, county: str, epsg: int) -> Path | None:
    """4 sequential single-hue/perceptual panels (gray, cividis, viridis, Greens).
    No categorical colours, so no red/green pair can carry two meanings."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    panels = [("hillshade", "Hillshade (315°/45°)", "gray", None, None),
              ("slope", "Slope (degrees)", "cividis", 0, 35),
              ("chm", "Canopy height (m)", "Greens", 0, 30),
              ("ground_density", "Ground returns per m²", "viridis", 0, 8)]
    if not (der / f"hillshade_{tag}.vrt").exists():
        return None
    fig, axes = plt.subplots(1, 4, figsize=(22, 6.5))
    for ax, (L, title, cmap, vmin, vmax) in zip(axes, panels):
        with rasterio.open(der / f"{L}_{tag}.vrt") as ds:
            f = max(1, int(math.ceil(max(ds.width, ds.height) / 2000)))
            a = ds.read(1, out_shape=(ds.height // f, ds.width // f), masked=True)
            b = ds.bounds
        im = ax.imshow(a, cmap=cmap, vmin=vmin, vmax=vmax,
                       extent=[b.left / 1000, b.right / 1000, b.bottom / 1000, b.top / 1000])
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("Easting (km)"); ax.set_ylabel("Northing (km)")
        plt.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    fig.suptitle(f"{county.replace('_', ' ')} — 1 m lidar derivatives, EPSG:{epsg}",
                 fontsize=13)
    fig.tight_layout()
    out = der / f"overview_{tag}.png"
    fig.savefig(out, dpi=110)
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# county driver
# ---------------------------------------------------------------------------

def process_county(cdir: Path, *, workers: int, split_workers: int,
                   max_blocks: int | None, keep_cells: bool) -> dict:
    county = cdir.name
    tag = county_tag(county)
    tiles = sorted(p for p in cdir.glob("*.laz") if not p.name.endswith(".part"))
    tiles += sorted(cdir.glob("*.las"))
    der = cdir / "derived"
    cells_dir = cdir / "_cells_utm"
    tmp_root = cdir / "_tmp_blocks"
    der.mkdir(exist_ok=True); cells_dir.mkdir(exist_ok=True)
    t0 = time.time()
    print(f"\n##### {county} ({tag}): {len(tiles)} tiles", flush=True)

    info = source_crs_info(tiles)
    epsg = utm_epsg_for(tiles, info["h_wkt"])
    print(f"  src: {info['h_name']}  xy×{info['xy_factor']:.6f}  z×{info['z_factor']:.6f}"
          f" ({info['z_source']})  -> EPSG:{epsg}", flush=True)

    # Block grid from source headers (4 corners reprojected, +5 m slack for
    # edge curvature), so a pilot converts only the tiles its blocks need.
    tr = Transformer.from_crs(CRS.from_wkt(info["h_wkt"]), epsg, always_xy=True)
    sb = {}
    for t in tiles:
        with laspy.open(str(t)) as lf:
            h = lf.header
        cx = [h.mins[0], h.maxs[0], h.maxs[0], h.mins[0]]
        cy = [h.mins[1], h.mins[1], h.maxs[1], h.maxs[1]]
        ux, uy = tr.transform(cx, cy)
        sb[t] = (min(ux) - 5, min(uy) - 5, max(ux) + 5, max(uy) + 5)

    def hits(b, x0, y0, x1, y1):
        return not (b[2] <= x0 or b[0] >= x1 or b[3] <= y0 or b[1] >= y1)

    cells: dict[tuple[int, int], list[Path]] = {}
    for t, b in sb.items():
        for e in range(int(b[0] // 1000), int(b[2] // 1000) + 1):
            for n in range(int(b[1] // 1000), int(b[3] // 1000) + 1):
                if hits(b, e * 1000, n * 1000, (e + 1) * 1000, (n + 1) * 1000):
                    cells.setdefault((e, n), [])
    for (e, n) in cells:
        cells[(e, n)] = [t for t, b in sb.items()
                         if hits(b, e * 1000 - BUF_M, n * 1000 - BUF_M,
                                 (e + 1) * 1000 + BUF_M, (n + 1) * 1000 + BUF_M)]
    keys = sorted(cells)
    if max_blocks:
        # pilot: blocks from the middle of the county (most likely fully covered)
        mid = len(keys) // 2
        keys = keys[mid: mid + max_blocks]
    # Resume: a block is finished when all its layer files exist, or a previous
    # run recorded it as empty. A county with every block finished and its
    # provenance written is skipped before splitting (re-splitting a finished
    # county cost ~1 min per small county and overwrote _blocks.json; 2026-12-03).
    prev = {}
    if (der / "_blocks.json").exists():
        prev = {r["block"]: r for r in json.loads((der / "_blocks.json").read_text())}
    def finished(k):
        if prev.get(f"{k[0]}_{k[1]}", {}).get("status") == "empty":
            return True
        return all(p.exists() for p in block_files(der, tag, k[0], k[1]).values())
    todo = [k for k in keys if not finished(k)]
    if not todo and (der / "_PROVENANCE.json").exists():
        print(f"  already complete ({len(keys)} blocks); skipped", flush=True)
        shutil.rmtree(cells_dir, ignore_errors=True)
        return json.loads((der / "_PROVENANCE.json").read_text())
    needed = sorted({t for k in todo for t in cells[k]})
    if len(todo) < len(keys):
        print(f"  resume: {len(keys) - len(todo)} of {len(keys)} blocks already done", flush=True)

    # A. split the tiles the chosen blocks need into buffered cell pieces
    a_fail = []
    kset = set(keys)
    with ProcessPoolExecutor(split_workers) as ex:
        futs = {ex.submit(split_tile, t, cells_dir, info, epsg, kset): t for t in needed}
        for i, fu in enumerate(as_completed(futs), 1):
            try:
                fu.result()
            except Exception as e:
                a_fail.append({"tile": futs[fu].name, "error": str(e)[-600:]})
                print(f"  SPLIT FAIL {futs[fu].name}: {str(e)[:300]}", flush=True)
            if i % 25 == 0 or i == len(needed):
                print(f"  split {i}/{len(needed)} tiles  ({time.time()-t0:.0f}s)", flush=True)
    # PDAL holds a whole block in RAM for the delaunay DEM (~110 B/point), so
    # dense counties (Ohio_Morgan ~70 pts/m², Louisiana_Caddo ~48) get fewer
    # parallel blocks: budget ~20 GB (halved 2026-12-03 after the C: pagefile grew).
    npts = area = 0.0
    for t in tiles:
        with laspy.open(str(t)) as lf:
            h = lf.header
            npts += h.point_count
            area += (h.maxs[0] - h.mins[0]) * (h.maxs[1] - h.mins[1]) * info["xy_factor"] ** 2
    dens = npts / max(area, 1.0)
    gb_per_block = dens * ((BLOCK_M + 2 * BUF_M) ** 2) * 110 / 1e9
    workers = max(1, min(workers, int(20 // max(gb_per_block, 0.1))))
    print(f"  blocks: {len(keys)} of {len(cells)} (1 km, +{BUF_M} m buffer); "
          f"~{dens:.1f} pts/m² -> {workers} parallel", flush=True)

    results = []
    jobs = [(cells_dir / f"{k[0]}_{k[1]}", k[0], k[1], epsg, tag, der, tmp_root) for k in keys]
    with ProcessPoolExecutor(workers) as ex:
        for i, r in enumerate(ex.map(build_block, jobs), 1):
            if r["status"] == "skip" and r["block"] in prev:
                r = prev[r["block"]]          # keep the earlier run's record (z range)
            elif r["status"] == "empty" and r.get("points") == 0 and prev.get(r["block"], {}).get("status") == "empty":
                r = prev[r["block"]]          # recorded empty before; cells not re-split
            results.append(r)
            if r["status"] == "fail":
                print(f"  FAIL {r['block']}: {r['error'][:300]}", flush=True)
            if i % 10 == 0 or i == len(jobs):
                print(f"  blocks {i}/{len(jobs)}  ({time.time()-t0:.0f}s)", flush=True)
    shutil.rmtree(tmp_root, ignore_errors=True)

    # C. mosaics
    vrts = build_vrts(der, tag)
    png = overview_png(der, tag, county, epsg)

    ok = [r for r in results if r["status"] in ("ok", "skip")]
    zmins = [r["z_min"] for r in results if r.get("z_min") is not None]
    zmaxs = [r["z_max"] for r in results if r.get("z_max") is not None]
    summ = {
        "county": county, "tag": tag, "built": datetime.now().isoformat(timespec="seconds"),
        "script": "notebooks/wellsight_v2/s1_build/_build_derivatives_us_counties.py",
        "builder": "notebooks/wellsight_v2/s1_build/_build_derivatives.py::build",
        "source_dir": str(cdir), "source_tiles": len(tiles),
        "source_crs": info["h_name"], "source_epsg": info["h_epsg"],
        "xy_factor_to_m": info["xy_factor"], "z_factor_to_m": info["z_factor"],
        "z_factor_source": info["z_source"], "target_crs": f"EPSG:{epsg}",
        "points_per_m2": round(dens, 2), "parallel_blocks": workers,
        "res_m": RES, "block_m": BLOCK_M, "buffer_m": BUF_M, "void_mask_m": VOID_M,
        "dem_method": "delaunay", "blocks_total": len(cells), "blocks_run": len(keys),
        "blocks_ok": len(ok), "blocks_empty": sum(r["status"] == "empty" for r in results),
        "blocks_failed": [r for r in results if r["status"] == "fail"],
        "split_failed": a_fail,
        "dem_z_range_m": [min(zmins), max(zmaxs)] if zmins else None,
        "layers": LAYERS, "vrts": [str(v) for v in vrts],
        "overview_png": str(png) if png else None,
        "minutes": round((time.time() - t0) / 60, 1),
        "pilot": bool(max_blocks),
    }
    (der / "_PROVENANCE.json").write_text(json.dumps(summ, indent=2))
    (der / "_blocks.json").write_text(json.dumps(results, indent=1))
    complete = not max_blocks and not summ["blocks_failed"] and not a_fail
    if complete and not keep_cells:
        shutil.rmtree(cells_dir, ignore_errors=True)
    print(f"  DONE {county}: {len(ok)}/{len(keys)} blocks ok, "
          f"z {summ['dem_z_range_m']}, {summ['minutes']} min", flush=True)
    return summ


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(LIDAR_ROOT))
    ap.add_argument("--counties", default=None, help="comma list; default = all folders")
    ap.add_argument("--workers", type=int, default=8, help="parallel blocks")
    ap.add_argument("--split-workers", type=int, default=8, help="parallel tile splits")
    ap.add_argument("--max-blocks", type=int, default=None, help="pilot: blocks per county")
    ap.add_argument("--keep-cells", action="store_true",
                    help="keep the reprojected cell pieces after a county completes")
    a = ap.parse_args()
    # .venv/pyvenv.cfg points at a base interpreter that has moved; spawn
    # workers with the venv launcher itself instead of sys._base_executable.
    # (popen_spawn_win32 swaps sys.executable for sys._base_executable; must be
    # set before that module is first imported, i.e. before the first pool.)
    sys._base_executable = sys.executable
    root = Path(a.root)
    dirs = sorted(d for d in root.iterdir() if d.is_dir() and not d.name.startswith("_"))
    if a.counties:
        want = set(a.counties.split(","))
        dirs = [d for d in dirs if d.name in want]
    allsum = []
    for d in dirs:
        try:
            allsum.append(process_county(d, workers=a.workers, split_workers=a.split_workers,
                                         max_blocks=a.max_blocks, keep_cells=a.keep_cells))
        except Exception as e:
            print(f"  COUNTY FAIL {d.name}: {e}", flush=True)
            allsum.append({"county": d.name, "error": str(e)})
        free = shutil.disk_usage(root).free / 1e9
        print(f"  {root.drive} free {free:.0f} GB", flush=True)
        cfree = shutil.disk_usage("C:\\").free / 1e9
        print(f"  C: free {cfree:.1f} GB", flush=True)
        if free < 15 or cfree < C_MIN_FREE_GB:
            print("  stopping: low disk (root < 15 GB or C: < 2 GB)", flush=True)
            break
    (root / "_derivatives_run_summary.json").write_text(json.dumps(allsum, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
