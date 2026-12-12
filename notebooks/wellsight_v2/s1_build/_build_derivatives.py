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
