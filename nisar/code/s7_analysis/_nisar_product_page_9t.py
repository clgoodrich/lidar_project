"""Full-page figure of our NISAR product with its details, for the write-up's bonus product. Made 2026-12-04.

Why: the brief's bonus asks for one real SAR product over the site, made by us, whose caption names the data
and dates and says what the product shows and what limits it. The image-only page
(_nisar_product_sheet_9t.py) has no details; this page adds map furniture (grid, scale, north, flight and
look direction, dB scale), the lidar ground over the same square for comparison, and the details block.

Product: NISAR HV backscatter, track 162 ascending, mean of the 8 summer 2026 dates (25 Jun to 29 Sep),
each date placed by us on the 2019 lidar bare earth at 5 m. The mean is taken in power, then converted to dB
(_nisar_gslc_stack_pad_pit_seasonal_9t.py). Dates, frame, bandwidth and centre frequency are read from the
stack index below, not typed in.

Inputs
  nisar/derived/9t/nisar_slc_lidar_5m/nisar_hv_summer_2026_track162_9t_slc_5m.tif  (dB, EPSG:32617)
  nisar/derived/9t/nisar_slc_lidar_5m/nisar_slc_lidar_index_9t.csv                  (per-date metadata)
  data/9t/derived/1m/hillshade_9t_1m.tif                                            (EPSG:6346)
Writes
  nisar/docs/figures/nisar_product_page_9t.pdf   (8.5 x 11 in)
  nisar/docs/figures/nisar_product_page_9t.png   (300 dpi, for the Word document)
Run
  python nisar/code/s7_analysis/_nisar_product_page_9t.py
Colour: greyscale images, black and white furniture only; no categorical colours, so no colour pair to validate.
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
from rasterio.enums import Resampling
from rasterio.windows import from_bounds

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "nisar" / "code"))
import _nisar_fig_style as S  # noqa: E402
S.apply()

STK = ROOT / "nisar" / "derived" / "9t" / "nisar_slc_lidar_5m"
PROD = STK / "nisar_hv_summer_2026_track162_9t_slc_5m.tif"
INDEX = STK / "nisar_slc_lidar_index_9t.csv"
HILL = ROOT / "data" / "9t" / "derived" / "1m" / "hillshade_9t_1m.tif"
OUT = ROOT / "nisar" / "docs" / "figures" / "nisar_product_page_9t"
to_radar = Transformer.from_crs(6346, 32617, always_xy=True)

# ---------------------------------------------------------------- data
idx = pd.read_csv(INDEX)
use = idx[(idx.track == 162) & (idx.date >= "2026-06-01") & (idx.date <= "2026-09-30") & (~idx.bad_granule)]
use = use.sort_values("date")
assert len(use) == 8, f"expected 8 summer dates on track 162, found {len(use)}"
dates = pd.to_datetime(use.date)
date_txt = ", ".join(d.strftime("%-d %b") if sys.platform != "win32" else d.strftime("%#d %b") for d in dates) + " 2026"
bw_mhz = use.range_bandwidth_hz.iloc[0] / 1e6
f_ghz = use.centre_frequency_hz.iloc[0] / 1e9
frame = int(use.frame.iloc[0])
proc = sorted({g.split("_")[-5] for g in use.granule})          # processing version, e.g. P05023

with rasterio.open(HILL) as r:
    b = r.bounds
    hs = r.read(1, out_shape=(r.height // 4, r.width // 4), resampling=Resampling.average).astype(float)
x0, y0 = to_radar.transform(b.left, b.bottom)
x1, y1 = to_radar.transform(b.right, b.top)
with rasterio.open(PROD) as r:
    w = from_bounds(x0, y0, x1, y1, r.transform)
    hv = r.read(1, window=w, boundless=True, fill_value=np.nan)
    wt = r.window_transform(w)
ext = (wt.c, wt.c + wt.a * hv.shape[1], wt.f + wt.e * hv.shape[0], wt.f)   # UTM 17N metres
lo, hi = np.nanpercentile(hv, [2, 98])
size_km = (ext[1] - ext[0]) / 1000

# ---------------------------------------------------------------- page
fig = plt.figure(figsize=(8.5, 11))
fig.text(0.08, 0.965, "Our NISAR product: L-band HV backscatter over the training block, summer 2026",
         fontsize=13, weight="bold", ha="left")
fig.text(0.08, 0.947, "Venango County, Pennsylvania. Track 162 ascending, 8-date mean, placed on the 2019 lidar "
         "bare earth with our own geocoder, 5 m pixels.", fontsize=9.5, ha="left")

MAPW = 0.72
ax = fig.add_axes([0.08, 0.365, MAPW, MAPW * 8.5 / 11])
im = ax.imshow(hv, cmap="gray", vmin=lo, vmax=hi, extent=ext, interpolation="nearest")
ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3])
ticks_x = np.arange(np.ceil(ext[0] / 1000) * 1000, ext[1], 1000)
ticks_y = np.arange(np.ceil(ext[2] / 1000) * 1000, ext[3], 1000)
ax.set_xticks(ticks_x); ax.set_yticks(ticks_y)
ax.set_xticklabels([f"{t / 1000:.0f}" for t in ticks_x], fontsize=8)
ax.set_yticklabels([f"{t / 1000:.0f}" for t in ticks_y], fontsize=8)
ax.set_xlabel("Easting, km (UTM zone 17N, WGS84)", fontsize=8.5)
ax.set_ylabel("Northing, km", fontsize=8.5)
ax.grid(color="white", lw=0.3, alpha=0.35)

# scale bar, bottom left
sx, sy = ext[0] + 250, ext[2] + 250
ax.add_patch(plt.Rectangle((sx - 80, sy - 90), 1160, 330, color="white", alpha=0.85, lw=0))
ax.plot([sx, sx + 1000], [sy, sy], color="black", lw=3, solid_capstyle="butt")
ax.text(sx + 500, sy + 70, "1 km", ha="center", va="bottom", fontsize=8.5)

# north, flight and look arrows, top right
bx, by = ext[1] - 820, ext[3] - 700
ax.add_patch(plt.Rectangle((bx - 90, by - 230), 860, 880, color="white", alpha=0.85, lw=0))
ax.annotate("", xy=(bx + 100, by + 480), xytext=(bx + 100, by + 200),
            arrowprops=dict(arrowstyle="-|>", color="black", lw=1.2))
ax.text(bx + 100, by + 500, "N", ha="center", va="bottom", fontsize=8.5, weight="bold")
ax.annotate("", xy=(bx + 500, by + 480), xytext=(bx + 500, by + 200),
            arrowprops=dict(arrowstyle="-|>", color="black", lw=1.2, ls="--"))
ax.text(bx + 500, by + 500, "Flight", ha="center", va="bottom", fontsize=7.5)
ax.annotate("", xy=(bx + 60, by + 30), xytext=(bx + 700, by + 30),
            arrowprops=dict(arrowstyle="-|>", color="black", lw=1.8))
ax.text(bx + 340, by - 200, "Looks west, 47°", ha="center", va="bottom", fontsize=7.5)

cax = fig.add_axes([0.815, 0.365, 0.018, MAPW * 8.5 / 11])
cb = fig.colorbar(im, cax=cax)
cb.set_label("HV backscatter, 8-date mean (dB)", fontsize=8.5)
cb.ax.tick_params(labelsize=8)

# ---------------------------------------------------------------- lidar thumbnail + details
tax = fig.add_axes([0.07, 0.06, 0.25, 0.25 * 8.5 / 11])
tax.imshow(hs, cmap="gray", extent=(b.left, b.right, b.bottom, b.top),
           vmin=np.nanpercentile(hs, 2), vmax=np.nanpercentile(hs, 98))
S.map_axes(tax)
tax.text(0, 1.03, "Lidar bare-earth hillshade, 1 m,\nsame square, for comparison", transform=tax.transAxes,
         fontsize=8, va="bottom")

details = [
    ("Data", f"NISAR (NASA–ISRO) L-band, {f_ghz:.3f} GHz (24 cm wavelength), {bw_mhz:.0f} MHz range bandwidth, "
             f"HV polarization (sent horizontal, received vertical). Track 162 ascending, frame {frame}, about 47° "
             f"from vertical at the site. Level-1 radar-geometry images (RSLC), processing version "
             f"{', '.join(proc)}, from the Alaska Satellite Facility (search.asf.alaska.edu)."),
    ("Dates", f"{len(use)} passes on the 12-day repeat: {date_txt}. None from 27 Jul to 10 Aug, when the instrument was off."),
    ("What we did", "Read only the window over our square from each image. Placed each date on the 2019 "
                    "lidar bare earth with our own geocoder instead of NASA's elevation model, and checked "
                    "it against a radar image predicted from the lidar. Averaged the 8 dates in power, "
                    "then converted to dB."),
    ("What it shows", "The valleys and ridges line up with the lidar. Slopes facing the radar (east-facing) "
                      "come back bright and slopes facing away come back dark. HV mostly measures the canopy, "
                      "so the image is largely forest over terrain. Roads, pipelines and clearings read dark, because "
                      "without branches there is little HV return."),
    ("Limits", "Speckle and 5 m pixels hide anything under tens of meters: single pits and most pads cannot "
               "be seen by eye and must be pooled. Summer leaves are on. Slope brightness is not flattened "
               f"here. Only {len(use)} dates, and one viewing direction."),
]
y = 0.312
for head, body in details:
    lines = textwrap.wrap(body, 100)
    fig.text(0.36, y, head, fontsize=8.5, weight="bold", va="top")
    fig.text(0.36, y - 0.0155, "\n".join(lines), fontsize=8, va="top", linespacing=1.25)
    y -= 0.0155 + 0.0127 * len(lines) + 0.008

for ext_ in (".pdf", ".png"):
    fig.savefig(OUT.with_suffix(ext_), dpi=300)
plt.close(fig)
print(OUT.with_suffix(".pdf")); print(OUT.with_suffix(".png"))
