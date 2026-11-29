"""Tile 616591 figures for the v21 talk (Tile 616591 = tile 17TPF616591, 1.5 km, unseen in training; training block = nine tiles, 17TPF619593 to 17TPF622596).
Writes, to docs/presentation/v21_remotesensing/figures/:
  tileB_locator_areaA.png      Training block and Tile 616591 footprints
  tileB_pits_rrim_vs_prob.png  relief map, then pit probability with hand-drawn pits (blue), 400 m window
  tileB_pads_rrim_vs_prob.png  relief map, then pad probability with hand-drawn pads (yellow dashed), same window
Probabilities are the five-fold-model mean from data/613590/results/tile616591. Blue and yellow only (colourblind-safe).
Run: python docs/presentation/v21_remotesensing/_build_tileB_figs_v21.py
"""
import geopandas as gpd, rasterio, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import PowerNorm
from matplotlib.patches import Rectangle
from rasterio.windows import from_bounds
R = "data/613590/results"; D = f"{R}/tile616591"
OUT = "docs/presentation/v21_remotesensing/figures"
T = (616500, 4591500, 618000, 4593000)
A = (619500, 4593000, 624000, 4597500)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 16})

# locator
fig, ax = plt.subplots(figsize=(11, 6), dpi=150)
for b, n, c in ((A, "Training block\n4.5 km, training and\ncross-validation", "#1F5FA8"), (T, "Tile 616591\n1.5 km, testing only", "#D97706")):
    ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc="none", ec=c, lw=3))
    if n.startswith("Tile"):
        ax.text((b[0] + b[2]) / 2, b[1] - 150, n, ha="center", va="top", fontsize=17, color="black")
    else:
        ax.text((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, n, ha="center", va="center", fontsize=17, color="black")
ax.set_xlim(614500, 625000); ax.set_ylim(4589800, 4598500); ax.set_aspect("equal")
ax.set_xlabel("Easting (m), EPSG:6346"); ax.set_ylabel("Northing (m)")
ax.ticklabel_format(useOffset=False, style="plain"); ax.tick_params(labelsize=12)
fig.tight_layout(); fig.savefig(f"{OUT}/tileB_locator_areaA.png"); plt.close(fig)

# window with the most hand-drawn pads and pits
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
def ens(n):
    with rasterio.open(f"{D}/{n}_prob_ens_tile616591.tif") as r:
        return r.read(1, window=from_bounds(*b, r.transform))
def make(task, truth, col, ls, lw, norm, ticks, label, name):
    p = ens(task)
    fig, axs = plt.subplots(1, 2, figsize=(12, 6.3), dpi=150)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.98, bottom=0.2, wspace=0.04)
    ext = (x0, x1, y0, y1)
    axs[0].imshow(rrim, extent=ext, interpolation="bilinear")
    im = axs[1].imshow(p, cmap="gray", norm=norm, extent=ext, interpolation="nearest")
    gg = truth.cx[x0:x1, y0:y1]
    gg.boundary.plot(ax=axs[1], color=col, linewidth=lw, linestyle=ls)
    for i, a in enumerate(axs):
        a.set_xlim(x0, x1); a.set_ylim(y0, y1); a.set_xticks([x0 + 100, x0 + 300])
        a.set_yticks([y0 + 100, y0 + 300] if i == 0 else [])
        a.ticklabel_format(useOffset=False, style="plain"); a.tick_params(labelsize=12)
        a.text(0.03, 0.97, "(" + "ab"[i] + ")", transform=a.transAxes, va="top", fontsize=20, bbox=dict(fc="white", ec="none", pad=2))
    axs[0].set_ylabel("Northing (m)"); fig.text(0.53, 0.115, "Easting (m), EPSG:6346", ha="center", fontsize=13)
    cax = fig.add_axes([0.56, 0.05, 0.38, 0.03])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal", ticks=ticks); cb.ax.tick_params(labelsize=12); cb.set_label(label, fontsize=13)
    a = axs[0]; sx, sy = x0 + 20, y0 + 20
    a.add_patch(Rectangle((sx - 8, sy - 8), 150, 45, fc="white", ec="none", zorder=5))
    a.add_patch(Rectangle((sx, sy), 50, 7, fc="black", ec="black", zorder=6)); a.add_patch(Rectangle((sx + 50, sy), 50, 7, fc="white", ec="black", zorder=6))
    a.text(sx, sy + 12, "0", fontsize=12, zorder=6); a.text(sx + 100, sy + 12, "100 m", fontsize=12, zorder=6, ha="center")
    a.annotate("", xy=(x1 - 25, y1 - 22), xytext=(x1 - 25, y1 - 75), arrowprops=dict(arrowstyle="-|>", color="white", lw=2.5, mutation_scale=22))
    a.text(x1 - 25, y1 - 82, "N", ha="center", va="top", fontsize=18, color="white")
    fig.savefig(f"{OUT}/{name}"); plt.close(fig)
make("pit", pitT, "#1F5FA8", "-", 1.4, PowerNorm(1.0, vmin=0, vmax=0.5), [0, 0.25, 0.5], "Pit probability (white at 0.5 and above)", "tileB_pits_rrim_vs_prob.png")
make("pad", padT, "#F2C500", "--", 2.0, PowerNorm(1.0, vmin=0, vmax=1), [0, 0.5, 1], "Pad probability", "tileB_pads_rrim_vs_prob.png")
print("window", b)
