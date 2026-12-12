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
