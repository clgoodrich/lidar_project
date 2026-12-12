"""WP1 re-score: Hungarian vs greedy 1:1 matching, fold spread, block-bootstrap CIs,
FP/km2, ground flagged, and the CV area table. Pits and pads, 9t, ann712 5-fold.

Nothing is retrained or re-tuned. Each fold's out-of-fold probability raster and
its inner-val-selected cutoff (F1 and F2 rows of *_cv5_per_fold_9t.csv) are
read frozen. Polygonization is identical to the CV scripts: connected
components of P >= thr, score = mean P in blob, min area 4 m2 (pit) / 100 m2
(pad), predictions kept if their centroid lies in the held-out block footprint.

Matching
  greedy     the CV scripts' rule: pairs with IoU >= tau, taken in order of
             prediction score, both sides struck off (already 1:1).
  hungarian  scipy linear_sum_assignment maximising (IoU >= tau) * (1 + IoU),
             i.e. the most matches at tau, ties broken by total IoU.

Model sets
  original   unet_cv5. Training windows could reach held-out ground (leaky).
  isolated   whole-window isolation. Pits unet_iso_cv5 (also fold-local
             normalisation), pads unet_cv5_iso (global normalisation).
Blobs are never clipped. The first version masked the raster to the held-out
footprint + buffer first, which cut pad blobs and added one false match
(594 for 593 of 650). Features go to their manifest block in the bootstrap.

Outputs (data/9t/results/wp1_rescore/):
  pit_pad_match_per_fold_9t.csv   one row per task x objective x fold x matcher x tau
  pit_pad_match_summary_9t.json   pooled, mean+-sd, median[IQR], 95% block bootstrap
  cv_area_by_fold_9t.csv          km2 train / inner-val / held-out / unscored per fold

Run: python notebooks/wellsight_v2/s5_eval/_wp1_rescore_pit_pad_9t.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize, shapes
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment
from shapely.geometry import shape

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import DERIV_9T, path_for, read_layer, normalize_ids  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
ANN = path_for("truth") / "annotations_proj.gpkg"
MOD = path_for("models")
OUT = ROOT / "data/9t/results/wp1_rescore"
CRS = "EPSG:6346"
SPLITS = OUT / "splits/cv_splits_future_9t_v1.json"
TAUS = (0.3, 0.5)
B = 2000

TASKS = {
    "pit": dict(layer="pit_inside", idcol="pit_inside_id", blocks="pit_blocks_9t.gpkg", min_area=4.0),
    "pad": dict(layer="pad", idcol="pad_id", blocks="pad_blocks_9t.gpkg", min_area=100.0),
}
# (task, set) -> model dir, per-fold csv, raster name
SETS = {
    ("pit", "original"): ("unet_cv5", "pit_cv5_per_fold_9t.csv", "pit_prob_floor_cvfold{k}_9t_05.tif"),
    ("pit", "isolated"): ("unet_iso_cv5", "pit_iso_cv5_per_fold_9t.csv", "pit_prob_floor_isofold{k}_9t_05.tif"),
    ("pad", "original"): ("unet_cv5", "pad_cv5_per_fold_9t.csv", "pad_prob_cvfold{k}_9t_05.tif"),
    ("pad", "isolated"): ("unet_cv5_iso", "pad_cv5_per_fold_9t.csv", "pad_prob_cvfold{k}_9t_05.tif"),
}


def polygonize(prob, tf, thr, min_area):
    mask = prob >= thr
    lbl, n = ndi.label(mask)
    if n == 0:
        return gpd.GeoDataFrame({"score": []}, geometry=[], crs=CRS)
    means = ndi.mean(prob, labels=lbl, index=np.arange(1, n + 1))
    rows = []
    for geom, v in shapes(lbl.astype(np.int32), mask=mask, transform=tf):
        g = shape(geom)
        if int(v) >= 1 and g.area >= min_area:
            rows.append({"score": float(means[int(v) - 1]), "geometry": g})
    return gpd.GeoDataFrame(rows, geometry="geometry", crs=CRS) if rows else \
        gpd.GeoDataFrame({"score": []}, geometry=[], crs=CRS)


def iou_pairs(gt, pred):
    out = []
    if not len(gt) or not len(pred):
        return out
    sidx = pred.sindex
    for gi, g in enumerate(gt.geometry):
        for pj in sidx.intersection(g.bounds):
            p = pred.geometry.iloc[pj]
            inter = g.intersection(p).area
            if inter > 0:
                out.append((gi, int(pj), inter / (g.area + p.area - inter)))
    return out


def match(pairs, n_gt, n_pred, scores, tau, how):
    """Return list of (gi, pj) matched pairs at IoU >= tau."""
    cand = [(g, p, i) for g, p, i in pairs if i >= tau]
    if how == "greedy":
        ug, up, m = set(), set(), []
        for g, p, i in sorted(cand, key=lambda c: -scores[c[1]]):
            if g in ug or p in up:
                continue
            ug.add(g); up.add(p); m.append((g, p))
        return m
    if not cand:
        return []
    W = np.zeros((n_gt, n_pred))
    for g, p, i in cand:
        W[g, p] = 1.0 + i
    r, c = linear_sum_assignment(-W)
    return [(g, p) for g, p in zip(r, c) if W[g, p] > 0]


def block_of(points, blocks):
    j = gpd.sjoin(gpd.GeoDataFrame(geometry=points, crs=CRS), blocks[["block_id", "geometry"]],
                  how="left", predicate="within")
    j = j[~j.index.duplicated()]
    return j.block_id.to_numpy()


def summarise(vals):
    a = np.asarray(vals, float)
    q1, med, q3 = np.percentile(a, [25, 50, 75])
    return dict(mean=float(a.mean()), sd=float(a.std(ddof=1)), median=float(med),
                q1=float(q1), q3=float(q3), min=float(a.min()), max=float(a.max()))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, area_rows, units, summary = [], [], [], {}
    for (task, mset), (sub, csv, ras) in SETS.items():
        c, d = TASKS[task], MOD / task / sub
        # held-out folds are the same in every set; the original fold map is the reference
        fa = normalize_ids(pd.read_csv(MOD / task / "unet_cv5" / f"{task}_cv5_fold_assignment_9t.csv"))
        fa = fa.dropna(subset=["block_id"]).astype({"block_id": int, "fold": int})
        fold_of = fa.groupby("block_id").fold.first().to_dict()
        blocks = gpd.read_file(DERIV_9T / c["blocks"], layer="blocks").to_crs(CRS).astype({"block_id": int})
        thr_tab = pd.read_csv(d / csv)
        gt_all = read_layer(ANN, c["layer"]).to_crs(CRS)[[c["idcol"], "geometry"]].dissolve(by=c["idcol"]).reset_index()
        gt_all = gt_all.merge(fa[[c["idcol"], "block_id", "fold"]], on=c["idcol"], how="inner")
        km2 = blocks.set_index("block_id").geometry.area / 1e6
        for k in range(5):
            held = sorted(b for b, f in fold_of.items() if f == k)
            foot = blocks[blocks.block_id.isin(held)].geometry.union_all()
            with rasterio.open(d / f"fold{k}" / ras.format(k=k)) as r:
                prob, tf = r.read(1).astype(np.float32), r.transform
            inh = rasterize([(foot, 1)], out_shape=prob.shape, transform=tf, fill=0, dtype="uint8").astype(bool)
            vals = prob[inh & (prob >= 0)]
            gt = gt_all[gt_all.fold == k].reset_index(drop=True)
            gb = gt.block_id.to_numpy()
            for obj in ("f1", "f2"):
                q = thr_tab[(thr_tab.fold == k) & (thr_tab.objective == obj)].iloc[0]
                thr = float(q.prob_threshold)
                allp = polygonize(prob, tf, thr, c["min_area"])
                pred = allp[allp.geometry.centroid.within(foot)].reset_index(drop=True)
                pb = block_of(pred.geometry.centroid, blocks)
                pairs, sc = iou_pairs(gt, pred), pred["score"].to_numpy()
                for how in ("greedy", "hungarian"):
                    for tau in TAUS:
                        m = match(pairs, len(gt), len(pred), sc, tau, how)
                        key = dict(task=task, models=mset, objective=obj, matcher=how, tau=tau, fold=k)
                        tp, area = len(m), float(km2[held].sum())
                        rows.append(dict(**key, thr=thr, n_gt=len(gt), n_pred=len(pred), tp=tp, recall=tp / len(gt),
                                         precision=tp / max(len(pred), 1), fp=len(pred) - tp, km2=area,
                                         fp_per_km2=(len(pred) - tp) / area, ground_flagged=float((vals >= thr).mean()),
                                         recall_as_run=q[f"recall_iou{int(tau * 100)}"]))
                        tg = pd.Series([gb[g] for g, _ in m]).value_counts()
                        tpd = pd.Series([pb[p] for _, p in m]).value_counts()
                        ng, npd = pd.Series(gb).value_counts(), pd.Series(pb).value_counts()
                        units += [dict(**key, km2=km2[b], n_gt=ng.get(b, 0), tp_gt=tg.get(b, 0),
                                       n_pred=npd.get(b, 0), tp_pred=tpd.get(b, 0)) for b in held]
                print(task, mset, k, obj, f"thr {thr:.2f} pred {len(pred)} gt {len(gt)}", flush=True)
            del prob, inh, vals

    for task, folds in json.loads(SPLITS.read_text())["tasks"].items() if SPLITS.exists() else []:
        km = (gpd.read_file(DERIV_9T / TASKS[task]["blocks"], layer="blocks").astype({"block_id": int})
              .set_index("block_id").geometry.area / 1e6)
        for k, ro in folds["folds"].items():
            a = {n: float(km[ro[n]].sum()) for n in ("held_out", "inner_val", "train")}
            area_rows.append(dict(task=task, fold=int(k), **{f"km2_{n}": v for n, v in a.items()},
                                  km2_no_features=float(km.sum() - sum(a.values()))))
    pd.DataFrame(area_rows).to_csv(OUT / "cv_area_by_fold_9t.csv", index=False)

    df, bu = pd.DataFrame(rows), pd.DataFrame(units)
    df.to_csv(OUT / "pit_pad_match_per_fold_9t.csv", index=False)
    by = ["task", "models", "objective", "matcher", "tau"]
    for key, g in df.groupby(by):
        u = bu[(bu[by] == list(key)).all(axis=1)]
        rng = np.random.default_rng(20261208)      # same block draws for every row of a task: paired
        S = np.zeros((B, 5))
        for f in range(5):
            x = u[u.fold == f][["n_gt", "tp_gt", "n_pred", "tp_pred", "km2"]].to_numpy(float)
            S += x[rng.integers(0, len(x), (B, len(x)))].sum(1)
        bs = dict(recall=S[:, 1] / S[:, 0], precision=S[:, 3] / S[:, 2], fp_per_km2=(S[:, 2] - S[:, 3]) / S[:, 4])
        summary["|".join(map(str, key))] = dict(
            pooled=dict(recall=g.tp.sum() / g.n_gt.sum(), precision=g.tp.sum() / g.n_pred.sum(), tp=int(g.tp.sum()),
                        n_gt=int(g.n_gt.sum()), n_pred=int(g.n_pred.sum()), fp_per_km2=g.fp.sum() / g.km2.sum(),
                        ground_flagged=(g.ground_flagged * g.km2).sum() / g.km2.sum()),
            ci95_block_bootstrap={m: np.percentile(v, [2.5, 97.5]).tolist() for m, v in bs.items()},
            across_folds={m: summarise(g[m]) for m in ("recall", "precision", "fp_per_km2", "ground_flagged")})
        summary["|".join(map(str, key))]["_bs"] = bs
    diffs = {}
    for k, v in summary.items():                   # paired isolated minus original
        if "|isolated|" in k and "greedy" in k:
            o = summary[k.replace("isolated", "original")]
            diffs[k] = {m: [float(v["pooled"][m] - o["pooled"][m]),
                            *np.percentile(v["_bs"][m] - o["_bs"][m], [2.5, 97.5]).tolist()] for m in v["_bs"]}
    for v in summary.values():
        del v["_bs"]
    meta = dict(script="notebooks/wellsight_v2/s5_eval/_wp1_rescore_pit_pad_9t.py", run="2026-12-08",
                bootstrap=f"B={B}, 375 m held-out blocks resampled within each fold, seed 20261208")
    (OUT / "pit_pad_match_summary_9t.json").write_text(
        json.dumps(dict(meta=meta, results=summary, isolated_minus_original_diff_ci95=diffs), indent=2, default=float))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
