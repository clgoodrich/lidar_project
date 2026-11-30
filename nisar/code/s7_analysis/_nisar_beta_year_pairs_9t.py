"""Steel steadiness across year-apart, same-season pairs: is beta itself the problem?

Why: adding all beta dates wiped out the steady bright targets, but those dates are mostly winter,
so season and processing were mixed. Here every pair is same track, same season, a year apart
(<= 5 days of day-of-year): beta fall 2025 vs fall 2026. Season cancels; processing does not.
Targets: steady bright pixels found on post-June dates only (same rule as _nisar_steel_9t.py:
D_A < 0.25, >= 3 robust SD above the 250 m median). For each pair, the pair dispersion of those
pixels (|A1-A2| / (A1+A2), dates scaled to a common tile median) is compared with
  * 2026-2026 pairs 12 days apart (fall), same pixels: processing identical, little time;
  * all valid pixels in the same pair: what non-steel ground does.
If beta is fine, steel pixels stay steady across the year pair and stand apart from ground.
Relaxed-rule run (user 2026-11-29); no finding.
Run: python nisar/code/s7_analysis/_nisar_beta_year_pairs_9t.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from scipy.ndimage import median_filter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _nisar_area as A  # noqa: E402

idx = pd.read_csv(A.INDEX)
idx["date"] = pd.to_datetime(idx.date)
idx = idx[idx.valid_fraction >= 0.5]
idx = idx[~idx.apply(lambda r: (r.date.strftime("%Y-%m-%d"), int(r.track)) in A.BAD_DATES, axis=1)]
idx["doy"] = idx.date.dt.dayofyear


def amp(f):
    with rasterio.open(A.GSLC / f) as s:
        a = np.abs(s.read(1)).astype("float32")
    a[~np.isfinite(a) | (a <= 0)] = np.nan
    return a


rows, summ = [], {}
for trk, g in idx.groupby("track"):
    post = g[(g.date >= "2026-06-01") & (g.collection != "beta")].sort_values("date")
    S = np.stack([amp(f) for f in post.file])
    ok = np.all(np.isfinite(S), 0)
    med = np.array([np.nanmedian(s[ok]) for s in S])
    S *= (np.median(med) / med)[:, None, None]
    mA = S.mean(0)
    da = S.std(0, ddof=1) / mA
    mdb = 10 * np.log10(np.where(ok, (S ** 2).mean(0), np.nan))
    br = mdb - median_filter(np.where(ok, mdb, np.nanmedian(mdb)), size=51)
    b = br[ok]
    cut = 3 * 1.4826 * np.median(np.abs(b - np.median(b)))
    sbt = ok & (da < 0.25) & (br >= cut)
    ref = np.median(med)
    summ[int(trk)] = dict(n_post_dates=len(post), sbt_pixels=int(sbt.sum()))

    def pair(fa, fb, kind, da_, db_):
        a1, a2 = amp(fa), amp(fb)
        v = ok & np.isfinite(a1) & np.isfinite(a2)
        a1 *= ref / np.nanmedian(a1[v]); a2 *= ref / np.nanmedian(a2[v])
        d = np.abs(a1 - a2) / (a1 + a2)
        m = sbt & v
        rows.append(dict(track=int(trk), kind=kind, a=da_, b=db_, n_sbt=int(m.sum()),
                         sbt_disp_median=float(np.median(d[m])), ground_disp_median=float(np.median(d[v])),
                         sbt_share_under_0p125=float((d[m] < 0.125).mean()),
                         sbt_ratio_db_median=float(np.median(20 * np.log10(a2[m] / a1[m])))))

    beta = g[g.collection == "beta"]
    late = g[(g.date >= "2026-06-01") & (g.collection != "beta")]
    for _, r in beta.iterrows():
        d = (late.doy - r.doy).abs()
        if d.min() <= 5:
            n = late.loc[d.idxmin()]
            pair(r.file, n.file, "beta_vs_year_later", str(r.date.date()), str(n.date.date()))
    fall = late[late.doy >= 270].sort_values("date").reset_index(drop=True)
    for i in range(len(fall) - 1):
        pair(fall.file[i], fall.file[i + 1], "2026_vs_12d_later", str(fall.date[i].date()), str(fall.date[i + 1].date()))

df = pd.DataFrame(rows)
out = A.RESULTS / f"nisar_beta_year_pairs_steel_9t{'_slc' if A.STACK == 'slc' else ''}.csv"
df.to_csv(out, index=False)
g = df.groupby("kind")[["sbt_disp_median", "ground_disp_median", "sbt_share_under_0p125", "sbt_ratio_db_median"]].median()
summ["by_kind_median"] = g.round(3).to_dict()
(out.with_suffix(".json")).write_text(json.dumps(summ, indent=1))
pd.set_option("display.width", 200)
print(df.round(3).to_string()); print(g.round(3)); print(json.dumps({k: v for k, v in summ.items() if k != "by_kind_median"}))
print("->", out)
