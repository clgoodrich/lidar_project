"""Single-panel images for the web page's scroll-reveal comparison on Tile 616591 (same 400 m window as _build_tileB_figs_v21.py).
Writes to docs/presentation/v21_remotesensing/figures/: slider_{pit,pad}_{rrim,prob}.png
Hand-drawn outlines are on the relief (RRIM) panel only, thin yellow with a thin black edge (pits solid, pads dashed). Yellow only, colourblind-safe.
Probability is the five-fold-model mean from data/613590/results/tile616591.
Run: python docs/presentation/v21_remotesensing/_fig_tile616591_slider_panels.py"""
import geopandas as gpd, rasterio, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib.colors import PowerNorm
from matplotlib.patches import Rectangle
from rasterio.windows import from_bounds
R = "data/613590/results"; D = f"{R}/tile616591"
OUT = "docs/presentation/v21_remotesensing/figures"
T = (616500, 4591500, 618000, 4593000)
tr = lambda n: gpd.read_file(f"{D}/{n}_tile616591.gpkg")
padT, pitT = tr("pad_truth_scored"), tr("pit_truth_scored")
S = 400; best = None
for x0 in range(T[0], T[2] - S + 1, 25):
    for y0 in range(T[1], T[3] - S + 1, 25):
        n = len(padT.cx[x0:x0 + S, y0:y0 + S]) + len(pitT.cx[x0:x0 + S, y0:y0 + S])
        if best is None or n > best[0]: best = (n, (x0, y0, x0 + S, y0 + S))
b = best[1]; x0, y0, x1, y1 = b
with rasterio.open(f"{R}/rrim/rrim_tile616591_613590.tif") as r:
    rrim = np.moveaxis(r.read(window=from_bounds(*b, r.transform)), 0, -1)
def prob(n):
    with rasterio.open(f"{D}/{n}_prob_ens_tile616591.tif") as r:
        return r.read(1, window=from_bounds(*b, r.transform))
def outlines(ax, gdf, ls):
    for g in gdf.cx[x0:x1, y0:y1].boundary:
        for ln in ([g] if g.geom_type == "LineString" else list(g.geoms)):
            xs, ys = ln.xy
            ax.plot(xs, ys, color="#FFE000", lw=1.1, ls=ls, path_effects=[pe.Stroke(linewidth=2.4, foreground="black"), pe.Normal()])
def panel(img, gdf, ls, name, cmap=None, norm=None, furniture=False):
    fig = plt.figure(figsize=(8, 8), dpi=150); ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    ax.imshow(img, extent=(x0, x1, y0, y1), cmap=cmap, norm=norm, interpolation="nearest" if cmap else "bilinear")
    if furniture:
        outlines(ax, gdf, ls)   # outlines on the relief panel only

        sx, sy = x0 + 20, y0 + 20
        ax.add_patch(Rectangle((sx - 8, sy - 8), 150, 45, fc="white", ec="none", zorder=5))
        ax.add_patch(Rectangle((sx, sy), 50, 7, fc="black", ec="black", zorder=6)); ax.add_patch(Rectangle((sx + 50, sy), 50, 7, fc="white", ec="black", zorder=6))
        ax.text(sx, sy + 12, "0", fontsize=12, zorder=6); ax.text(sx + 100, sy + 12, "100 m", fontsize=12, zorder=6, ha="center")
        ax.annotate("", xy=(x1 - 25, y1 - 22), xytext=(x1 - 25, y1 - 75), arrowprops=dict(arrowstyle="-|>", color="white", lw=2.5, mutation_scale=22))
        ax.text(x1 - 25, y1 - 82, "N", ha="center", va="top", fontsize=18, color="white")
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
    fig.savefig(f"{OUT}/{name}"); plt.close(fig)
for task, gdf, ls, norm in [("pit", pitT, "-", PowerNorm(1.0, vmin=0, vmax=0.5)), ("pad", padT, "--", PowerNorm(1.0, vmin=0, vmax=1))]:
    panel(rrim, gdf, ls, f"slider_{task}_rrim.png", furniture=True)
    panel(prob(task), gdf, ls, f"slider_{task}_prob.png", cmap="gray", norm=norm)
print("window", b)
