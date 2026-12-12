"""Precision-recall figure for the class site: Tile 616591, five-model ensemble, pits and pads.

Reads the curves and metrics written by _tile616591_pr_613590.py (nothing is recomputed).
Out: data/613590/results/tile616591/fig_pr_curves_tile616591.png
Run: .venv/Scripts/python.exe notebooks/wellsight_v2/s5_eval/_tile616591_pr_figure_613590.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RES = Path(__file__).resolve().parents[3] / "data/613590/results/tile616591"
# dataviz validate_palette.js --pairs all, light, white surface (2026-12-09): all checks pass.
# Line style is the second encoding, so the two curves never rest on colour alone.
STYLE = {0.3: ("#1F5FA8", "-", "overlap 0.3"), 0.5: ("#D97706", "--", "overlap 0.5")}


def main() -> None:
    curves = pd.read_csv(RES / "pit_pad_pr_curves_tile616591.csv")
    metrics = pd.read_csv(RES / "pit_pad_pr_metrics_tile616591.csv")
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.3), sharey=True)
    for ax, task, title in zip(axes, ("pit", "pad"), ("Pits (62 drawn)", "Pads (86 drawn)")):
        m = metrics[(metrics.task == task) & (metrics.models == "original")
                    & (metrics.run == "ensemble")].iloc[0]
        for iou, (colour, line, label) in STYLE.items():
            c = curves[(curves.task == task) & (curves.models == "original")
                       & (curves.run == "ensemble") & np.isclose(curves.iou, iou)]
            ap = m[f"ap_iou{int(iou * 100)}"]
            ax.plot(c.recall, c.precision, line, color=colour, lw=2, label=f"{label}, AP {ap:.2f}")
        ax.plot(m.recall_iou30, m.precision_iou30, "o", ms=9, color="#222222", mec="white", mew=2,
                zorder=5, label="cutoff used (overlap 0.3)")
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("Recall")
        ax.set_xlim(0, 1.02)
        ax.set_ylim(0, 1.02)
        ax.grid(color="#e3e3e3", lw=0.8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(loc="lower left", fontsize=8.5, frameon=False)
    axes[0].set_ylabel("Precision (lower bound)")
    fig.tight_layout()
    fig.savefig(RES / "fig_pr_curves_tile616591.png", dpi=180)
    print("wrote", RES / "fig_pr_curves_tile616591.png")


if __name__ == "__main__":
    main()
