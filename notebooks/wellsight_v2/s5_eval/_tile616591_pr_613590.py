"""Tile 616591: single fold models against the five-model ensemble, with AP, PR / FROC and FP per km2.

Answers the review's ensemble confound. Nothing is tuned on the tile. Post-processing is the CV scripts':
min area 4 m2 pits, 100 m2 pads (the first tile script, `_tile616591_model_613590.py`, used 50 m2 for pads).
Model sets: original (unet_cv5) and isolated (no training window touches held-out or inner-val blocks).
All of them trained on 9t only, so the tile is unseen by both. Only the cutoffs inherit the 9t leak.

Ranked AP: blobs at a fixed low proposal cutoff (0.35 pits, 0.525 pads, the medians of the 9t recall-driven proposal cutoffs), ranked by mean probability, greedy
1:1 at IoU 0.3 / 0.5, VOC envelope. Ensemble cutoff = mean of the five fold F2 cutoffs. There is no
out-of-fold ensemble on 9t (each block has one model that never saw it), so the ensemble cutoff cannot be
calibrated without tile labels. The fold-model mean is the number comparable with CV.

The tile may not be fully drawn, so precision and AP are lower bounds and FP per km2 an upper bound.
Outputs: data/613590/results/tile616591/{pit_pad_pr_metrics,pit_pad_pr_curves}_tile616591.csv
Run: python notebooks/wellsight_v2/s5_eval/_tile616591_pr_613590.py
"""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _dl import DEVICE, UNet, predict_array  # noqa: E402
from _tile616591_model_613590 import OUT, PAD_M, T, read_feats  # noqa: E402
from _wp1_rescore_pit_pad_9t import MOD, SETS, TASKS, iou_pairs, match, polygonize  # noqa: E402

KM2 = (T[2] - T[0]) * (T[3] - T[1]) / 1e6
NET = {"pit": (3, 256, 128), "pad": (2, 384, 192)}
PROPOSAL = {"pit": 0.35, "pad": 0.525}


def ranked(gt, pred, tau):
    """AP (VOC envelope) and the curve, walking down the score-ranked list."""
    sc = pred["score"].to_numpy()
    hit = {p for _, p in match(iou_pairs(gt, pred), len(gt), len(pred), sc, tau, "greedy")}
    o = np.argsort(-sc, kind="stable")
    tp = np.cumsum([i in hit for i in o])
    n = np.arange(1, len(o) + 1)
    rec, pre = tp / len(gt), tp / n
    env = np.maximum.accumulate(pre[::-1])[::-1]
    return float(np.sum(np.diff(np.r_[0, rec]) * env)), rec, pre, (n - tp) / KM2, sc[o]


def main():
    feats, _ = read_feats()
    i, tf = int(PAD_M / 0.5), rasterio.transform.from_origin(T[0], T[3], 0.5, 0.5)
    rows, curves = [], []
    for (task, mset), (sub, csv, _) in SETS.items():
        ncls, patch, ov = NET[task]
        gt = gpd.read_file(OUT / f"{task}_truth_scored_tile616591.gpkg")   # 62 / 86, as scored; pad.shp in git is older
        th = pd.read_csv(MOD / task / sub / csv)
        th = th[th.objective == "f2"].set_index("fold").prob_threshold
        probs = []
        for k in range(5):
            ck = torch.load(MOD / task / sub / f"fold{k}" / "best.pt", map_location=DEVICE, weights_only=False)
            m = UNet(in_ch=len(ck["channels"]), n_classes=ncls, base=32).to(DEVICE)
            m.load_state_dict(ck["state_dict"])
            m.eval()
            probs.append(predict_array(m, feats, np.asarray(ck["mu"], np.float32), np.asarray(ck["sd"], np.float32),
                                       patch=patch, overlap=ov, n_classes=ncls, hann=True)[1][i:-i, i:-i])
        runs = [(f"fold{k}", p, float(th[k])) for k, p in enumerate(probs)]
        runs.append(("ensemble", np.mean(probs, 0).astype(np.float32), float(th.mean())))
        for name, p, thr in runs:
            pred = polygonize(p, tf, thr, TASKS[task]["min_area"])
            pairs, sc = iou_pairs(gt, pred), pred["score"].to_numpy()
            tp = {t: len(match(pairs, len(gt), len(pred), sc, t, "hungarian")) for t in (0.3, 0.5)}
            prop = polygonize(p, tf, PROPOSAL[task], TASKS[task]["min_area"])
            ap = {}
            for t in (0.3, 0.5):
                ap[t], r, pr, fp, s = ranked(gt, prop, t)
                curves.append(pd.DataFrame(dict(task=task, models=mset, run=name, iou=t, score=s, recall=r,
                                                precision=pr, fp_per_km2=fp)))
            rows.append(dict(task=task, models=mset, run=name, thr=thr, n_gt=len(gt), n_pred=len(pred),
                             recall_iou30=tp[0.3] / len(gt), recall_iou50=tp[0.5] / len(gt),
                             precision_iou30=tp[0.3] / len(pred), fp_per_km2=(len(pred) - tp[0.3]) / KM2,
                             ap_iou30=ap[0.3], ap_iou50=ap[0.5], ground_flagged=float((p >= thr).mean())))
            print(rows[-1], flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "pit_pad_pr_metrics_tile616591.csv", index=False)
    pd.concat(curves).to_csv(OUT / "pit_pad_pr_curves_tile616591.csv", index=False)
    num = ["recall_iou30", "recall_iou50", "precision_iou30", "fp_per_km2", "ap_iou30", "ap_iou50", "ground_flagged"]
    f = df[df.run != "ensemble"].groupby(["task", "models"])[num]
    print(f.mean().round(3).to_string(), "\nSD\n", f.std().round(3).to_string())
    print(df[df.run == "ensemble"].round(3).to_string())


if __name__ == "__main__":
    main()
