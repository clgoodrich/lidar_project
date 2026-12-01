"""One-page PDF with only our NISAR product image over the Venango County training block. Made 2026-11-30.

Why: the user wanted a standalone page showing just the SAR product (no text): NISAR HV summer mean,
track 162, 8 dates 25 Jun to 29 Sep 2026, placed by us on the lidar ground. Grayscale.

Inputs
  nisar/derived/9t/nisar_slc_lidar_5m/nisar_hv_summer_2026_track162_9t_slc_5m.tif  (dB, EPSG:32617)
  data/9t/derived/1m/hillshade_9t_1m.tif  (EPSG:6346; only its bounds, to cut the same square)
Writes
  nisar/docs/figures/nisar_product_sheet_9t.pdf
Run
  python nisar/code/s7_analysis/_nisar_product_sheet_9t.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.windows import from_bounds

ROOT = Path(__file__).resolve().parents[3]
STK = ROOT / "nisar" / "derived" / "9t" / "nisar_slc_lidar_5m"
HILL = ROOT / "data" / "9t" / "derived" / "1m" / "hillshade_9t_1m.tif"
OUT = ROOT / "nisar" / "docs" / "figures" / "nisar_product_sheet_9t.pdf"
to_radar = Transformer.from_crs(6346, 32617, always_xy=True)

with rasterio.open(HILL) as r:
    b = r.bounds
x0, y0 = to_radar.transform(b.left, b.bottom)
x1, y1 = to_radar.transform(b.right, b.top)
with rasterio.open(STK / "nisar_hv_summer_2026_track162_9t_slc_5m.tif") as r:
    rv = r.read(1, window=from_bounds(x0, y0, x1, y1, r.transform), boundless=True, fill_value=np.nan)
lo, hi = np.nanpercentile(rv, [2, 98])

fig = plt.figure(figsize=(8.5, 11))
ax = fig.add_axes([0.04, 0.5 - 0.92 * 8.5 / 11 / 2, 0.92, 0.92 * 8.5 / 11])
ax.imshow(rv, cmap="gray", vmin=lo, vmax=hi, interpolation="nearest", aspect="auto")
ax.axis("off")
fig.savefig(OUT)
print(OUT)
