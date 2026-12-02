"""Why-lidar figure: red relief image map of the same ground as the aerial photo (docs/figures/region_with_trees.png).
Extent comes from docs/figures/region_without_trees.pgw (0.5 m RRIM resampled to the photo's 1192 x 883 pixels).
Output: docs/presentation/v21_remotesensing/figures/why_lidar_ground_rrim.png
Run: python docs/presentation/v21_remotesensing/_fig_why_lidar_rrim.py"""
from pathlib import Path
import numpy as np, rasterio
from rasterio.windows import from_bounds
from PIL import Image
ROOT = Path(__file__).resolve().parents[3]
px, x0, ytop, W, H = 1.44241837248326843, 620584.83010918623767793, 4595697.17650226503610611, 1192, 883
b = (x0 - px / 2, ytop + px / 2 - H * px, x0 - px / 2 + W * px, ytop + px / 2)
with rasterio.open(ROOT / "data/9t/derived/05/rrim_openness_9t_05.tif") as r:
    a = r.read(window=from_bounds(*b, r.transform), out_shape=(3, H, W), resampling=rasterio.enums.Resampling.average)
out = ROOT / "docs/presentation/v21_remotesensing/figures/why_lidar_ground_rrim.png"
Image.fromarray(np.moveaxis(a, 0, -1)).save(out); print("saved", out)
