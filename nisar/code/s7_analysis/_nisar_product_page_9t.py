"""Full-page figure of our NISAR product for the write-up's bonus product. Made 2026-12-04, redone the same day.

Why: the brief's bonus asks for one real SAR product over the site, made by us, whose caption names the data
and dates and says what the product shows and what limits it. The user asked for a plainer page (no lidar
thumbnail, no boxed notes) and a colour composite instead of a single grey channel.

Product: dual-pol false colour, track 162 ascending, summer 2026 (8 dates, 25 Jun to 29 Sep).
  red   = HH mean amplitude, dB (20 log10 of the mean |s|)
  green = HV mean amplitude, dB
  blue  = HH - HV in dB (the HH/HV ratio)
2026-12-05: switched from the season-mean power rasters to mean amplitude at the user's request. The page
reads the 8 per-date complex images itself (nisar_slc_lidar_<date>_t162A_9t.tif, bands HH and HV, each placed
on the 2019 lidar bare earth at 5 m by _nisar_regeocode_lidar_9t.py). |s| is beta-nought amplitude (NISAR
RSLC/GSLC are delivered calibrated to beta0; hyp3-docs.asf.alaska.edu/nisar-docs/gslc/); no sigma0/gamma0
conversion, no noise subtraction. Averaging amplitude sits about 1 dB below averaging power for speckled
data (factor pi/4); the offset is nearly uniform and the 2-98% stretch removes it from the picture.
Each channel is stretched 2nd-98th percentile over the square. Dates, frame, bandwidth and frequency are read
from the stack index.

Inputs
  nisar/derived/9t/nisar_slc_lidar_5m/nisar_slc_lidar_<date>_t162A_9t.tif  (complex HH, HV; EPSG:32617)
  nisar/derived/9t/nisar_slc_lidar_5m/nisar_slc_lidar_index_9t.csv                    (per-date metadata)
  data/9t/derived/1m/hillshade_9t_1m.tif                                              (bounds only)
Writes
  nisar/writeup/nisar_product_page_9t.pdf   (8.5 x 11 in)
  nisar/writeup/nisar_product_page_9t.png   (300 dpi, for the Word document)
Run
  python nisar/code/s7_analysis/_nisar_product_page_9t.py
Colour: a continuous RGB composite of three measured channels, not categories, so there is no categorical
colour pair to validate. The caption describes colours by what they mean and every reading is also tied to
brightness, so it does not depend on telling red from green.
"""
import sys
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.windows import from_bounds

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "nisar" / "code"))
import _nisar_fig_style as S  # noqa: E402
S.apply()

STK = ROOT / "nisar" / "derived" / "9t" / "nisar_slc_lidar_5m"
INDEX = STK / "nisar_slc_lidar_index_9t.csv"
HILL = ROOT / "data" / "9t" / "derived" / "1m" / "hillshade_9t_1m.tif"
OUT = ROOT / "nisar" / "writeup" / "nisar_product_page_9t"
to_radar = Transformer.from_crs(6346, 32617, always_xy=True)

# ---------------------------------------------------------------- data
idx = pd.read_csv(INDEX)
use = idx[(idx.track == 162) & (idx.date >= "2026-06-01") & (idx.date <= "2026-09-30") & (~idx.bad_granule)]
use = use.sort_values("date")
assert len(use) == 8, f"expected 8 summer dates on track 162, found {len(use)}"
dates = pd.to_datetime(use.date)
fmt = "%#d %b" if sys.platform == "win32" else "%-d %b"
date_txt = ", ".join(d.strftime(fmt) for d in dates) + " 2026"
bw_mhz = use.range_bandwidth_hz.iloc[0] / 1e6
f_ghz = use.centre_frequency_hz.iloc[0] / 1e9
frame = int(use.frame.iloc[0])
proc = sorted({g.split("_")[-5] for g in use.granule})          # processing version, e.g. P05023

with rasterio.open(HILL) as r:
    b = r.bounds
x0, y0 = to_radar.transform(b.left, b.bottom)
x1, y1 = to_radar.transform(b.right, b.top)


# Mean amplitude per channel, straight from the 8 per-date complex images (band 1 HH, band 2 HV).
# 0 is the writer's "no sample" value, so it becomes NaN and never enters a mean.
amp_sum = amp_n = None
for f in use.file:
    with rasterio.open(STK / f) as r:
        w = from_bounds(x0, y0, x1, y1, r.transform)
        a = r.read(window=w, boundless=True, fill_value=0)
        wt = r.window_transform(w)
    good = (a != 0) & np.isfinite(a)
    amp = np.where(good, np.abs(a), 0.0)
    amp_sum = amp if amp_sum is None else amp_sum + amp
    amp_n = good.astype(int) if amp_n is None else amp_n + good
with np.errstate(divide="ignore", invalid="ignore"):
    mean_amp = np.where(amp_n > 0, amp_sum / amp_n, np.nan)
    hh, hv = 20 * np.log10(mean_amp[0]), 20 * np.log10(mean_amp[1])   # amplitude in dB
ext = (wt.c, wt.c + wt.a * hh.shape[1], wt.f + wt.e * hh.shape[0], wt.f)   # UTM 17N metres


def stretch(a):
    lo, hi = np.nanpercentile(a, [2, 98])
    return np.clip((a - lo) / (hi - lo), 0, 1)


rgb = np.dstack([stretch(hh), stretch(hv), stretch(hh - hv)])
rgb[~np.isfinite(rgb)] = 1.0

# ---------------------------------------------------------------- page
fig = plt.figure(figsize=(8.5, 11))
fig.text(0.10, 0.958, "NISAR dual-polarization image of the training block, summer 2026",
         fontsize=12.5, weight="bold", ha="left")

ax = fig.add_axes([0.10, 0.315, 0.80, 0.80 * 8.5 / 11])
ax.imshow(rgb, extent=ext, interpolation="nearest")
ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3])
ticks_x = np.arange(np.ceil(ext[0] / 1000) * 1000, ext[1], 1000)
ticks_y = np.arange(np.ceil(ext[2] / 1000) * 1000, ext[3], 1000)
ax.set_xticks(ticks_x); ax.set_yticks(ticks_y)
ax.set_xticklabels([f"{t / 1000:.0f}" for t in ticks_x], fontsize=8)
ax.set_yticklabels([f"{t / 1000:.0f}" for t in ticks_y], fontsize=8)
ax.set_xlabel("Easting (km, UTM 17N)", fontsize=8.5)
ax.set_ylabel("Northing (km)", fontsize=8.5)

# plain scale bar and north arrow
sx, sy = ext[0] + 250, ext[2] + 250
ax.plot([sx, sx + 1000], [sy, sy], color="white", lw=3, solid_capstyle="butt")
ax.text(sx + 500, sy + 60, "1 km", ha="center", va="bottom", fontsize=9, color="white")
nx, ny = ext[1] - 300, ext[3] - 650
ax.annotate("", xy=(nx, ny + 400), xytext=(nx, ny), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.2))
ax.text(nx, ny + 430, "N", ha="center", va="bottom", fontsize=9, color="white", weight="bold")

caption = (
    f"Figure. False-colour image we made from NISAR L-band radar ({f_ghz:.3f} GHz, {bw_mhz:.0f} MHz bandwidth) "
    f"over the training block in Venango County, Pennsylvania. Red is HH amplitude (sent "
    f"and received horizontal) and green is HV amplitude (sent horizontal, received vertical): how strong the "
    f"radar echo is in each polarization, from NISAR's calibrated (beta nought) images. No phase or coherence "
    f"is used. Blue is the HH/HV ratio (HH minus HV in dB). Each channel is the average of {len(use)} passes on track 162 (ascending, frame {frame}, looking west at "
    f"about 47° from vertical): {date_txt}. There are no passes from 27 Jul to 10 Aug, when the instrument was "
    f"off. We used the Level-1 RSLC images (version {', '.join(proc)}) from the Alaska Satellite Facility, "
    f"placed each date on the 2019 USGS lidar ground surface with our own geocoder at 5 m, and averaged the "
    f"amplitudes before converting to dB. Forest shows as yellow-green, where both HH and HV are strong. Open fields, ponds, roads and "
    f"pipelines show as dark blue and purple: with no canopy, HV drops and the HH/HV ratio takes over. Slopes facing the radar are "
    f"brighter than slopes facing away. Limits: speckle and 5 m pixels hide single pits and most well pads, so "
    f"those have to be averaged over many sites; leaves are on; slope brightness is not corrected; and this is "
    f"one look direction from {len(use)} dates."
)
fig.text(0.10, 0.272, "\n".join(textwrap.wrap(caption, 112)), fontsize=9, va="top", linespacing=1.35)

for ext_ in (".pdf", ".png"):
    fig.savefig(OUT.with_suffix(ext_), dpi=300)
plt.close(fig)
print(OUT.with_suffix(".pdf")); print(OUT.with_suffix(".png"))
