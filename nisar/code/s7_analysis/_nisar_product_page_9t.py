"""Full-page figure of our NISAR product for the write-up's bonus product. Made 2026-12-04, redone the same day.

Why: the brief's bonus asks for one real SAR product over the site, made by us, whose caption names the data
and dates and says what the product shows and what limits it. The user asked for a plainer page (no lidar
thumbnail, no boxed notes) and a colour composite instead of a single grey channel.

Product: dual-pol colour image, track 162 ascending, summer 2026 (8 dates, 25 Jun to 29 Sep).
  hue        = HH/HV ratio: HH minus HV, in dB, of the 8-date mean amplitudes (blue low, grey, orange high)
  brightness = total echo, 10 log10(A_HH^2 + A_HV^2) of the mean amplitudes
  white      = HV within 3 dB of the about -25 dB noise floor (ratio there is only a lower limit)
2026-12-05 (later): RGB (HH, HV, ratio) replaced by hue/brightness per the reviewer brief, so the page
carries no red-green pair; key shows the 2-98% stretch limits in dB.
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
Colour: diverging blue-grey-orange hue with brightness; validated all pairs (see the palette comment below).
Caption readings checked on 2026-12-05: median ratio 6.9 dB in the brightest 20% of pixels (by total) against
3.8 dB in the darkest 20%, so bright radar-facing slopes lean orange and dark open ground is not orange.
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


# ---------------------------------------------------------------- colour: hue = HH/HV ratio, brightness = total
# Diverging blue -> grey -> orange for the ratio (two hues and a neutral midpoint), brightness from the total
# echo. Palette check: dataviz validate_palette.js "#1F5FA8,#8E959B,#D97706" --mode light --pairs all
# (2026-12-05): worst all-pairs CVD dE 15.0 protan (orange vs grey), tritan 18.1, normal 16.9; all >= 3:1.
# Its only FAIL is the chroma floor on the grey, which is the intended neutral midpoint. Blue and orange are
# the repo's validated lost/found pair. Masked pixels are white, which the brightness scale never reaches.
BLUE, GREY, ORANGE = "#1F5FA8", "#8E959B", "#D97706"
from matplotlib.colors import LinearSegmentedColormap, to_rgb   # noqa: E402
ramp = LinearSegmentedColormap.from_list("ratio", [BLUE, GREY, ORANGE])
NOISE_FLOOR_DB, NOISE_MARGIN_DB = -25.0, 3.0      # NISAR HV noise-equivalent sigma0 requirement, about -25 dB

ratio = hh - hv                                     # HH/HV of the 8-date mean amplitudes, dB
total = 10 * np.log10(mean_amp[0] ** 2 + mean_amp[1] ** 2)
noisy = hv < NOISE_FLOOR_DB + NOISE_MARGIN_DB
n_noisy = int(np.nansum(noisy)); share_noisy = n_noisy / np.isfinite(hv).sum()
r_lo, r_hi = np.nanpercentile(ratio, [2, 98])
t_lo, t_hi = np.nanpercentile(total, [2, 98])
V_MIN = 0.25                                        # darkest brightness, so hue stays readable


def colour(rat, tot):
    h = np.clip((rat - r_lo) / (r_hi - r_lo), 0, 1)
    v = V_MIN + (1 - V_MIN) * np.clip((tot - t_lo) / (t_hi - t_lo), 0, 1)
    return ramp(h)[..., :3] * v[..., None]


img = colour(ratio, total)
img[noisy | ~np.isfinite(ratio)] = 1.0
print(f"ratio 2-98%: {r_lo:.1f} to {r_hi:.1f} dB; total 2-98%: {t_lo:.1f} to {t_hi:.1f} dB; "
      f"HV within 3 dB of floor: {n_noisy} px ({share_noisy:.2%})")

# ---------------------------------------------------------------- page
fig = plt.figure(figsize=(8.5, 11))
fig.text(0.10, 0.958, "NISAR dual-polarization image of the training block, summer 2026",
         fontsize=12.5, weight="bold", ha="left")

ax = fig.add_axes([0.10, 0.315, 0.80, 0.80 * 8.5 / 11])
ax.imshow(img, extent=ext, interpolation="nearest")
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

# colour key with the actual stretch limits
kax = fig.add_axes([0.745, 0.115, 0.155, 0.13])
rr, tt = np.meshgrid(np.linspace(r_lo, r_hi, 120), np.linspace(t_lo, t_hi, 120))
kax.imshow(colour(rr, tt), origin="lower", extent=(r_lo, r_hi, t_lo, t_hi), aspect="auto")
kax.set_xticks([r_lo, r_hi]); kax.set_xticklabels([f"{r_lo:.1f}", f"{r_hi:.1f}"], fontsize=7.5)
kax.set_yticks([t_lo, t_hi]); kax.set_yticklabels([f"{t_lo:.1f}", f"{t_hi:.1f}"], fontsize=7.5)
kax.set_xlabel("HH/HV ratio (dB)", fontsize=8)
kax.set_ylabel("HH + HV (dB)", fontsize=8)
kax.set_title("Key", fontsize=8.5, loc="left")

mask_txt = (f"White marks the {share_noisy:.1%} of pixels where HV is within 3 dB of the noise floor "
            f"(about −{abs(NOISE_FLOOR_DB):.0f} dB); there, the ratio is only a lower limit."
            if n_noisy else
            f"No pixel here has HV within 3 dB of the noise floor (about −{abs(NOISE_FLOOR_DB):.0f} dB), so none is masked.")
caption = (
    f"Figure. Color image we made from NISAR L-band radar ({f_ghz:.3f} GHz, {bw_mhz:.0f} MHz bandwidth) over "
    f"the training block in Venango County, Pennsylvania. Color is the HH/HV ratio, from blue (low) through "
    f"grey to orange (high), and brightness is the total echo (HH plus HV added in linear units, then converted to dB). We used blue and orange instead of red and green so the image still reads for people with red-green color blindness. HH is sent and received horizontal; "
    f"HV is sent horizontal and received vertical. Both are amplitudes from NISAR's calibrated (beta nought) "
    f"images, and no phase or coherence is used. The ratio is HH minus HV (in dB) of the {len(use)}-date mean "
    f"amplitudes, not an average of each date's ratio. The key gives the stretch: 2nd to 98th percentile of "
    f"each. Dates: {len(use)} passes on track 162 (ascending, frame {frame}, looking west at about 47° from "
    f"vertical), {date_txt}; none from 27 Jul to 10 Aug, when the instrument was off. We used the Level-1 RSLC "
    f"images (version {', '.join(proc)}) from the Alaska Satellite Facility, placed each date on the 2019 USGS "
    f"lidar ground surface with our own geocoder, and averaged the amplitudes. Our analysis averages power "
    f"instead, which reads about 1 dB higher everywhere. Most of the forest sits mid-scale, so it reads grey "
    f"with speckle of both colors. Slopes facing the radar are brighter and more orange, because HH rises on "
    f"them faster than HV. Ponds, fields and roads are dark, because both channels drop where there is no "
    f"canopy. {mask_txt} Limits: pixels are 5 m apart, but each radar "
    f"cell covers about 35 to 45 m² of ground and speckle adds noise on top, so single pits and most pads "
    f"cannot be seen by eye; leaves are on; slope brightness is not corrected; one look direction, {len(use)} dates."
)
fig.text(0.10, 0.272, "\n".join(textwrap.wrap(caption, 92)), fontsize=8.6, va="top", linespacing=1.33)

for ext_ in (".pdf", ".png"):
    fig.savefig(OUT.with_suffix(ext_), dpi=300)
plt.close(fig)
print(OUT.with_suffix(".pdf")); print(OUT.with_suffix(".png"))
