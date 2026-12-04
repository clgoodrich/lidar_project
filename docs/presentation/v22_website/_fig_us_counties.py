"""Figures for the website's Scaling Up tab: where the 46 county derivative stacks are, and what four of them look like.

Inputs : I:/lidar/_derivatives_run_summary.json            (per-county provenance, one record per county)
         I:/lidar/<County>/derived/dem_<tag>.vrt           (extent of each county's stack)
         I:/lidar/<County>/derived/hillshade/*.tif         (1 m hillshade blocks)
         data/_source/reference/census_states/cb_2023_us_state_20m.shp  (US Census 2023 cartographic boundary, 1:20M)
Outputs: docs/presentation/v22_website/figures/scale_county_map_us.png
         docs/presentation/v22_website/figures/scale_hillshade_gallery_us.png
Run    : .venv/Scripts/python.exe docs/presentation/v22_website/_fig_us_counties.py

Colour: one series only (county dots, #1F5FA8 on light grey states), so there is no colour pair to separate.
Hillshades are greyscale. Point size encodes source tile count; the legend names three sizes.
"""
import json
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[3]
D = Path(__file__).resolve().parent / "figures"
D.mkdir(parents=True, exist_ok=True)
LIDAR = Path(r"I:/lidar")
BLUE = "#1F5FA8"

recs = json.loads((LIDAR / "_derivatives_run_summary.json").read_text())
pts = []
for r in recs:
    vrt = LIDAR / r["county"] / "derived" / f"dem_{r['tag']}.vrt"
    if not vrt.exists():
        continue
    with rasterio.open(vrt) as src:
        b = src.bounds
    tr = Transformer.from_crs(r["target_crs"], "EPSG:4326", always_xy=True)
    lon, lat = tr.transform((b.left + b.right) / 2, (b.bottom + b.top) / 2)
    pts.append((r["county"], lon, lat, r["source_tiles"], r["points_per_m2"]))
print(len(pts), "counties located")

states = gpd.read_file(ROOT / "data/_source/reference/census_states/cb_2023_us_state_20m.shp")
states = states[~states.STUSPS.isin(["AK", "HI", "PR"])].to_crs("EPSG:5070")
tr = Transformer.from_crs("EPSG:4326", "EPSG:5070", always_xy=True)

fig, ax = plt.subplots(figsize=(12, 7.2), dpi=170)
states.plot(ax=ax, color="#ECEEF0", edgecolor="#9AA1A8", linewidth=0.6)
xy = np.array([tr.transform(lon, lat) for _, lon, lat, _, _ in pts])
tiles = np.array([p[3] for p in pts])
size = 18 + 1.4 * tiles
ax.scatter(xy[:, 0], xy[:, 1], s=size, color=BLUE, edgecolor="white", linewidth=0.8, alpha=0.9, zorder=3)
for s, lab in ((10, "10 tiles"), (60, "60 tiles"), (200, "200 tiles")):
    ax.scatter([], [], s=18 + 1.4 * s, color=BLUE, edgecolor="white", label=lab)
ax.legend(title="Lidar tiles per county", loc="lower left", frameon=False, labelspacing=1.4, borderpad=1.2)
ax.set_axis_off()
ax.set_aspect("equal")
fig.tight_layout()
fig.savefig(D / "scale_county_map_us.png", bbox_inches="tight", facecolor="white")
print("wrote", D / "scale_county_map_us.png")

# four contrasting counties, the middle hillshade block of each
PICK = [("Ohio_Morgan", "Ohio, Morgan County"), ("Louisiana_Caddo", "Louisiana, Caddo Parish"),
        ("Texas_Pecos", "Texas, Pecos County"), ("Wyoming_Crook", "Wyoming, Crook County")]
fig, axs = plt.subplots(1, 4, figsize=(16, 4.6), dpi=150)
for ax, (c, label) in zip(axs, PICK):
    blocks = sorted((LIDAR / c / "derived" / "hillshade").glob("*.tif"))
    # pick the block with the most valid cells among the middle third, so the panel is full
    mid = blocks[len(blocks) // 3: 2 * len(blocks) // 3] or blocks
    best, arr = None, None
    for p in mid[:: max(1, len(mid) // 8)]:
        with rasterio.open(p) as src:
            a = src.read(1, masked=True)
        if best is None or a.count() > arr.count():
            best, arr = p, a
    lo, hi = np.percentile(arr.compressed(), [1, 99])
    ax.imshow(arr, cmap="gray", vmin=lo, vmax=hi, interpolation="nearest")
    ax.set_title(label, fontsize=12, loc="left")
    ax.plot([40, 290], [arr.shape[0] - 40] * 2, color="white", lw=4)
    ax.plot([40, 290], [arr.shape[0] - 40] * 2, color="black", lw=2)
    ax.text(165, arr.shape[0] - 60, "250 m", ha="center", color="black", fontsize=10,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
    ax.set_axis_off()
    print(c, best.name)
fig.tight_layout()
fig.savefig(D / "scale_hillshade_gallery_us.png", bbox_inches="tight", facecolor="white")
print("wrote", D / "scale_hillshade_gallery_us.png")
