"""Figure for the talk web page: what we drew by hand, on bare-earth hillshade, training block.
Palette: pits #1A3CFF, pads #FFE000, roads #FFFFFF (the poster's overlay colours), drainage #FF2BD6 dashed (magenta, no red/green pair;
roads solid and drainage dashed so the two lines differ by more than colour). Not run through the all-pairs validator.
Inputs : data/9t/derived/05/hillshade_9t_05.tif ; qgis/annotations/{pit_full,pad,roads,drainage}.shp
Output : docs/presentation/v21_remotesensing/figures/label_overview_training_block.png
Run    : python docs/presentation/v21_remotesensing/_fig_label_overview.py
"""
from pathlib import Path
import numpy as np, geopandas as gpd, rasterio
from rasterio.windows import from_bounds
from shapely.geometry import box
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs/presentation/v21_remotesensing/figures/label_overview_training_block.png"
A = ROOT / "qgis/annotations"
PIT, PAD, ROAD, DRAIN = "#1A3CFF", "#FFE000", "#FFFFFF", "#FF2BD6"
BLOCK = box(619500, 4593000, 624000, 4597500)


def load(name, crs=None):
    g = gpd.read_file(A / f"{name}.shp")
    g = g[g.geometry.notna() & ~g.geometry.is_empty]
    if g.crs is None:
        g = g.set_crs(6346)
    elif g.crs.to_epsg() != 6346:
        g = g.to_crs(6346)
    return g[g.intersects(BLOCK)].copy()


pits, pads, roads, drain = (load(n) for n in ("pit_full", "pad", "roads", "drainage"))
print("in block:", len(pits), "pits,", len(pads), "pads,", len(roads), "roads,", len(drain), "drainage")

# 1.2 km window with the most pits + pads (roads and drainage present)
best, W = None, 1200
pc = pits.geometry.centroid
for x in range(619500, 624000 - W + 1, 150):
    for y in range(4593000, 4597500 - W + 1, 150):
        b = box(x, y, x + W, y + W)
        n = pc.within(b).sum() + pads.geometry.centroid.within(b).sum()
        dl = drain.intersection(b).length.sum()
        n = n + dl / 40            # favour windows that also hold plenty of drainage
        if roads.intersects(b).any() and dl > 500 and (best is None or n > best[0]):
            best = (n, x, y)
_, x0, y0 = best
x1, y1 = x0 + W, y0 + W
print("window", x0, y0, "features", best[0])

with rasterio.open(ROOT / "data/9t/derived/05/hillshade_9t_05.tif") as r:
    hs = r.read(1, window=from_bounds(x0, y0, x1, y1, r.transform), out_shape=(1800, 1800)).astype(float)
    full = r.read(1, out_shape=(600, 600)).astype(float)

fig = plt.figure(figsize=(12, 12.7), dpi=170)
fig.patch.set_facecolor("#2B2F36")
ax = fig.add_axes([0.0, 0.0, 1, 12 / 12.7])
ax.imshow(hs, cmap="gray", extent=(x0, x1, y0, y1), origin="upper", vmin=np.percentile(hs, 1), vmax=np.percentile(hs, 99))
win = box(x0, y0, x1, y1)
clip = lambda g: g[g.intersects(win)]
roads_w = clip(roads); drain_w = clip(drain)
roads_w.plot(ax=ax, color=ROAD, lw=3.0, zorder=3)
drain_w.plot(ax=ax, color=DRAIN, lw=2.6, linestyle=(0, (4, 2.5)), zorder=3)
clip(pads).plot(ax=ax, facecolor="none", edgecolor=PAD, lw=3.0, zorder=4)
clip(pits).plot(ax=ax, facecolor=PIT, edgecolor=PIT, alpha=0.9, lw=1.2, zorder=5)
ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.axis("off")
# scale bar
ax.add_patch(Rectangle((x0 + 40, y0 + 30), 250, 70, fc="white", ec="none", zorder=8))
ax.plot([x0 + 60, x0 + 260], [y0 + 48, y0 + 48], color="k", lw=6, zorder=9, solid_capstyle="butt")
ax.text(x0 + 160, y0 + 72, "200 m", ha="center", va="bottom", fontsize=15, zorder=9)
# legend
h = [Patch(fc=PIT, ec=PIT, label="Pits"), Patch(fc="none", ec=PAD, lw=3, label="Pads"),
     Line2D([0], [0], color=ROAD, lw=3.5, label="Roads"),
     Line2D([0], [0], color=DRAIN, lw=3, ls=(0, (4, 2.5)), label="Drainage")]
fig.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, 0.995), ncol=4, fontsize=15, frameon=False, labelcolor="white", handlelength=2.2, columnspacing=1.6)
# inset locator
ins = fig.add_axes([0.745, 0.02, 0.23, 0.21])
ins.imshow(full, cmap="gray", extent=(619500, 624000, 4593000, 4597500), origin="upper")
ins.add_patch(Rectangle((x0, y0), W, W, fc="none", ec="#FFE000", lw=2.5))
ins.set_xticks([]); ins.set_yticks([])
for s in ins.spines.values():
    s.set_edgecolor("white"); s.set_linewidth(3)
ins.set_title("Training block, 4.5 km", fontsize=13, color="white", backgroundcolor="#2B2F36", pad=-2, y=0.0)
OUT.parent.mkdir(exist_ok=True)
fig.savefig(OUT, dpi=170)
print("saved", OUT)
