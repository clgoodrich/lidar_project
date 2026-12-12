"""Check that a (re)built derivative stack still matches what the WellSight pit/pad U-Nets were trained on.

Use before and after editing the LAZ -> derivatives -> RRIM pipeline. The models read 7 channels (lrm_25, lrm_5, slope,
tpi_05, openness_pos, openness_neg, roughness_11) plus nothing else; the RRIM is NOT a model input.
Contract and definitions: docs/handoff/ml_input_contract_9t.md

Modes
  --write-reference   Hash and summarise the frozen 9t training rasters (data/9t/derived/05) into
                      docs/handoff/ml_input_contract_9t.json. Run once, before the edit. Refuses to overwrite.
  --dir D --suffix S  Compare rasters in D named <channel>_<S>.tif against the frozen 9t files: grid (CRS, transform,
                      shape, dtype, nodata), then pixel differences on the overlap. Rebuild 9t into a scratch dir to test:
    python notebooks/wellsight_v2/s1_build/_build_derivatives.py --tiles "data/_source/lidar/westernpa/USGS_LPC_PA_WesternPA_2019_D20_17TPF6[12][0-9]59[3-7].laz" \\
        --bbox 619500,4593000,624000,4597500 --res 0.5 --suffix 9t_05 --out-dir C:/tmp/rebuild_9t
    python tools/check_ml_input_contract.py --dir C:/tmp/rebuild_9t --suffix 9t_05
  The builder writes roughness_11 since 2026-12-09.
Exit code 1 if any channel is missing, on a different grid, or differs beyond --tol.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import from_bounds

ROOT = Path(__file__).resolve().parents[1]
REF_DIR = ROOT / "data/9t/derived/05"
REF_JSON = ROOT / "docs/handoff/ml_input_contract_9t.json"
CHANNELS = ["lrm_25", "lrm_5", "slope", "tpi_05", "openness_pos", "openness_neg", "roughness_11"]   # model band order
EXTRA = ["dem"]   # not a model input, but every channel is computed from it


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def stats(a):
    v = a[np.isfinite(a)]
    q = np.percentile(v, [1, 50, 99]) if v.size else [np.nan] * 3
    return dict(nan_pct=round(100 * (1 - v.size / a.size), 4), mean=float(v.mean()), sd=float(v.std()),
                p01=float(q[0]), p50=float(q[1]), p99=float(q[2]))


def describe(p):
    with rasterio.open(p) as r:
        a = r.read(1, masked=False).astype("float64")
        if r.nodata is not None:
            a[a == r.nodata] = np.nan
        return dict(file=str(p.relative_to(ROOT)).replace("\\", "/"), sha256=sha256(p), crs=r.crs.to_string(),
                    transform=list(r.transform)[:6], shape=[r.height, r.width], dtype=r.dtypes[0], nodata=r.nodata,
                    **stats(a))


def write_reference():
    if REF_JSON.exists():
        sys.exit(f"{REF_JSON} exists; the reference is frozen. Delete it by hand only if you mean to re-freeze.")
    ref = {"note": "frozen 9t 0.5 m training inputs; band order = CHANNELS", "channels": CHANNELS, "rasters": {}}
    for c in CHANNELS + EXTRA:
        ref["rasters"][c] = describe(REF_DIR / f"{c}_9t_05.tif")
        print(c, {k: ref["rasters"][c][k] for k in ("shape", "dtype", "nan_pct", "mean", "sd")}, flush=True)
    REF_JSON.write_text(json.dumps(ref, indent=2), encoding="utf-8")
    print("wrote", REF_JSON.relative_to(ROOT))


def compare(d, sfx, tol):
    ref = json.loads(REF_JSON.read_text(encoding="utf-8"))
    bad = 0
    for c in CHANNELS + EXTRA:
        new = Path(d) / f"{c}_{sfx}.tif"
        if not new.exists():
            print(f"{c:13s} MISSING  {new}")
            bad += c in CHANNELS
            continue
        R = ref["rasters"][c]
        with rasterio.open(new) as n, rasterio.open(ROOT / R["file"]) as o:
            grid = dict(crs=n.crs == o.crs, res=n.res == o.res, dtype=n.dtypes[0] == o.dtypes[0])
            if not all(grid.values()):
                print(f"{c:13s} GRID MISMATCH {grid}")
                bad += c in CHANNELS
                continue
            b = (max(n.bounds.left, o.bounds.left), max(n.bounds.bottom, o.bounds.bottom),
                 min(n.bounds.right, o.bounds.right), min(n.bounds.top, o.bounds.top))
            a1 = n.read(1, window=from_bounds(*b, n.transform)).astype("float64")
            a0 = o.read(1, window=from_bounds(*b, o.transform)).astype("float64")
            if n.nodata is not None:          # nodata -> NaN, so a change in where nodata falls is counted
                a1[a1 == n.nodata] = np.nan
            if o.nodata is not None:
                a0[a0 == o.nodata] = np.nan
        if a1.shape != a0.shape:
            print(f"{c:13s} OVERLAP SHAPE {a1.shape} vs {a0.shape} (grid not aligned)")
            bad += c in CHANNELS
            continue
        m = np.isfinite(a1) & np.isfinite(a0)
        diff = np.abs(a1 - a0)[m]
        nan_change = int((np.isfinite(a1) != np.isfinite(a0)).sum())
        mx = float(diff.max()) if diff.size else np.nan
        p99 = float(np.percentile(diff, 99)) if diff.size else np.nan
        ok = (mx <= tol) and nan_change == 0
        bad += (not ok) and c in CHANNELS
        print(f"{c:13s} {'OK  ' if ok else 'DIFF'} max|diff| {mx:.3e}  p99 {p99:.3e}  NaN-pattern changes {nan_change}  "
              f"overlap {a1.shape}  new mean/sd {np.nanmean(a1):.4f}/{np.nanstd(a1):.4f} (ref {R['mean']:.4f}/{R['sd']:.4f})")
    print("RESULT:", "all model channels match" if not bad else f"{bad} model channel(s) differ, missing or misaligned")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-reference", action="store_true")
    ap.add_argument("--dir")
    ap.add_argument("--suffix", default="9t_05")
    ap.add_argument("--tol", type=float, default=1e-6, help="max abs difference allowed (channel units)")
    a = ap.parse_args()
    if a.write_reference:
        return write_reference()
    if not a.dir:
        ap.error("--dir is required unless --write-reference")
    sys.exit(1 if compare(a.dir, a.suffix, a.tol) else 0)


if __name__ == "__main__":
    main()
