"""DEP well records on RRIM (differential openness), training block. Replaces the hillshade version.
Window: fixed 600 m square (20 records, 2 with no hand-drawn pit within 50 m).
Palette (no red/green pair): wells #1A3CFF with white edge, no-pit rings #FFE000 dashed with black outline.
Not run through the all-pairs validator; second encoding is shape (dot vs dashed ring) plus legend labels.
Run: python docs/presentation/v21_remotesensing/_fig_dep_records_rrim.py
Out: docs/presentation/v21_remotesensing/figures/dep_records_rrim_training_block.png"""
import numpy as np, rasterio, geopandas as gpd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from shapely.geometry import box
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
r = rasterio.open(ROOT / "data/9t/derived/05/rrim_openness_9t_05.tif"); b = r.bounds
w = gpd.read_file(ROOT / "data/_source/reference/dep_wells/venango_wells_all.gpkg").to_crs(r.crs)
w = w[w.within(box(*b))]
a = gpd.read_file(ROOT / "qgis/annotations/pit_full.shp").to_crs(r.crs); a = a[a.within(box(*b))]
orph = w[w.WELL_STATU == "DEP Orphan List"]
lone = orph[[a.geometry.distance(g).min() > 50 for g in orph.geometry]]
Z = 600
x0, y0 = 622250.0, 4596050.0   # 600 m window holding 20 DEP records, 2 of them with no pit within 50 m (chosen for a readable count)
x1, y1 = x0 + Z, y0 + Z
win = rasterio.windows.from_bounds(x0, y0, x1, y1, r.transform)
img = np.moveaxis(r.read(window=win), 0, -1)
zw = w[w.within(box(x0, y0, x1, y1))]; zl = lone[lone.within(box(x0, y0, x1, y1))]
fig, ax = plt.subplots(figsize=(8, 8), dpi=150)
ax.imshow(img, extent=[x0, x1, y0, y1], origin="upper")
ax.scatter(zw.geometry.x, zw.geometry.y, c="#1A3CFF", s=90, edgecolors="white", linewidths=1.2, zorder=3)
for g in zl.geometry:
    ax.add_patch(plt.Circle((g.x, g.y), 40, fill=False, ec="#FFE000", lw=2.6, ls="--", zorder=5,
                            path_effects=[pe.Stroke(linewidth=4.6, foreground="black"), pe.Normal()]))
ax.plot([x0 + 30, x0 + 130], [y0 + 30, y0 + 30], color="white", lw=3, path_effects=[pe.Stroke(linewidth=5, foreground="black"), pe.Normal()])
ax.text(x0 + 80, y0 + 42, "100 m", color="white", ha="center", fontsize=11, path_effects=[pe.withStroke(linewidth=3, foreground="black")])
ax.legend(handles=[Line2D([0], [0], marker="o", color="w", markerfacecolor="#1A3CFF", markersize=10, ls="None", label=f"DEP well records ({len(zw)})"),
                   Line2D([0], [0], marker="o", color="#FFE000", markerfacecolor="none", markersize=13, markeredgewidth=2, ls="None", label=f"No pit visible ({len(zl)})")],
          loc="upper right", fontsize=12, framealpha=0.92)
ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_xticks([]); ax.set_yticks([])
plt.tight_layout(pad=0.3)
out = ROOT / "docs/presentation/v21_remotesensing/figures/dep_records_rrim_training_block.png"
fig.savefig(out, facecolor="white"); print(out, "wells", len(zw), "no-pit", len(zl), "window", x0, y0)
