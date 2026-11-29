"""Beta gate: is the beta -> provisional/standard step a plain gain over tile 9t?

Why: a feature-minus-ring contrast cancels a uniform gain, so beta dates (Oct 2025 - Jan 2026)
could serve relative comparisons IF their calibration error is uniform across the tile.
Test: for each beta fall/winter date, pair it with the same-track 2026 date nearest in day of
year. Measure the HH and HV step (dB of mean intensity) separately in strata that would expose
a non-uniform error: open vs forest (CHM), flat vs steep (slope), west vs east third (range).
Controls: same-processing pairs, both dates 2026 (provisional/standard) or both beta, spaced
about a year apart is impossible, so they are spaced 12-24 days. A cross pair "passes" a stratum
split when its split difference sits inside the range the controls show.
Reads NASA GSLC windows (both levels geocoded the same way); does NOT use DATE_FLOOR on purpose,
this is the check that decides whether that rule could be relaxed. No result here is a finding.
Run: python nisar/code/s7_analysis/_nisar_beta_gate_9t.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject, Resampling

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _nisar_area as A  # noqa: E402

idx = pd.read_csv(A.INDEX)
idx["date"] = pd.to_datetime(idx.date)
idx = idx[idx.valid_fraction >= 0.5]
idx = idx[~idx.apply(lambda r: (r.date.strftime("%Y-%m-%d"), int(r.track)) in A.BAD_DATES, axis=1)]
idx["doy"] = idx.date.dt.dayofyear
idx["beta"] = idx.collection == "beta"

ref = rasterio.open(A.GSLC / idx.file.iloc[0])
shape, tr, crs = ref.shape, ref.transform, ref.crs


def on_grid(path):
    out = np.full(shape, np.nan, "float32")
    with rasterio.open(path) as s:
        reproject(s.read(1).astype("float32"), out, src_transform=s.transform, src_crs=s.crs,
                  src_nodata=s.nodata, dst_transform=tr, dst_crs=crs, resampling=Resampling.average)
    return out


chm, slope = on_grid(A.lidar("chm")), on_grid(A.lidar("slope"))
col = np.broadcast_to(np.arange(shape[1]), shape)
STRATA = {
    "open": chm < 2, "forest": chm > 10,
    "flat": slope < 5, "steep": slope > 15,
    "west": col < shape[1] / 3, "east": col > 2 * shape[1] / 3,
}
SPLITS = [("forest", "open"), ("steep", "flat"), ("east", "west")]

cache = {}


def power(f):
    if f not in cache:
        with rasterio.open(A.GSLC / f) as s:
            z = s.read()
        p = (np.abs(z) ** 2).astype("float64")
        p[(p == 0) | ~np.isfinite(p)] = np.nan
        cache[f] = p
    return cache[f]


def steps(fa, fb):
    """dB step b-over-a in each stratum, both pols, plus split differences."""
    pa, pb = power(fa), power(fb)
    row = {}
    for k, pol in enumerate(("HH", "HV")):
        ok = np.isfinite(pa[k]) & np.isfinite(pb[k])
        for s, m in STRATA.items():
            mm = m & ok
            row[f"{pol}_{s}"] = 10 * np.log10(np.nanmean(pb[k][mm]) / np.nanmean(pa[k][mm]))
        row[f"{pol}_all"] = 10 * np.log10(np.nanmean(pb[k][ok]) / np.nanmean(pa[k][ok]))
        for a, b in SPLITS:
            row[f"{pol}_{a}-{b}"] = row[f"{pol}_{a}"] - row[f"{pol}_{b}"]
    return row


rows = []
late = idx[(idx.date >= "2026-06-01") & ~idx.beta]
for trk, g in idx.groupby("track"):
    bet = g[g.beta].sort_values("date")
    new = late[late.track == trk].sort_values("date")
    # cross pairs: beta date vs 2026 date nearest in day of year (fall 2026 is the only overlap)
    for _, b in bet.iterrows():
        d = (new.doy - b.doy).abs()
        d = d.where(d < 183, 366 - d)
        if d.min() > 20:
            continue
        n = new.loc[d.idxmin()]
        rows.append(dict(kind="cross", track=trk, a=b.date.date(), b=n.date.date(),
                         doy_gap=int(d.min()), **steps(b.file, n.file)))
    # controls: consecutive same-processing pairs, fall dates only (doy >= 270) to match season
    for grp, lab in ((bet, "beta-beta"), (new[new.doy >= 270], "2026-2026")):
        grp = grp.sort_values("date").reset_index(drop=True)
        for i in range(len(grp) - 1):
            a, b = grp.iloc[i], grp.iloc[i + 1]
            rows.append(dict(kind=lab, track=trk, a=a.date.date(), b=b.date.date(),
                             doy_gap=int((b.date - a.date).days), **steps(a.file, b.file)))

df = pd.DataFrame(rows)
out_dir = A.RESULTS
out_dir.mkdir(parents=True, exist_ok=True)
csv = out_dir / "nisar_beta_gate_steps_9t.csv"
df.to_csv(csv, index=False)

summ = {}
for pol in ("HH", "HV"):
    for a, b in SPLITS:
        c = f"{pol}_{a}-{b}"
        ctrl = df[df.kind != "cross"][c]
        cr = df[df.kind == "cross"][c]
        lo, hi = ctrl.min(), ctrl.max()
        summ[c] = dict(control_min=round(lo, 3), control_max=round(hi, 3),
                       control_sd=round(ctrl.std(), 3),
                       cross_mean=round(cr.mean(), 3), cross_sd=round(cr.std(), 3),
                       cross_outside=int(((cr < lo) | (cr > hi)).sum()), n_cross=int(cr.size))
    summ[f"{pol}_all_cross_mean"] = round(df[df.kind == "cross"][f"{pol}_all"].mean(), 3)
    summ[f"{pol}_all_cross_sd"] = round(df[df.kind == "cross"][f"{pol}_all"].std(), 3)
summ["n_pixels"] = {s: int(m.sum()) for s, m in STRATA.items()}
js = out_dir / "nisar_beta_gate_summary_9t.json"
js.write_text(json.dumps(summ, indent=1, default=str))
pd.set_option("display.width", 220)
print(df[["kind", "track", "a", "b", "doy_gap", "HH_all", "HV_all"]
         + [f"{p}_{a}-{b}" for p in ("HH", "HV") for a, b in SPLITS]].round(2).to_string())
print(json.dumps(summ, indent=1, default=str))
print("->", csv, "\n->", js)
