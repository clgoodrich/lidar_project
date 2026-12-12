"""Where do the leak-free pad model's false positives sit? A check before training
a pad model with roads as negatives (2026-12-12).

Each fold's out-of-fold pad probability raster (unet_cv5_iso) is polygonised at its
F2 cutoff exactly as in _wp1_rescore_pit_pad_9t.py (min area 100 m2, centroid in
the held-out footprint, greedy 1:1 at IoU >= 0.3). Each unmatched prediction gets
one class, checked in this order:
  near_pad   touches a drawn pad (merged or offset outline, not a new object)
  road       >= 30 % of its area lies within ROAD_HALF_W of a drawn road line
  drainage   >= 30 % of its area lies within ROAD_HALF_W of a drawn drainage line
  other      none of the above
Matched predictions get the same road-area share, for comparison: real pads have
roads running into them, so the share alone does not mark a false positive.

Outputs (data/9t/results/wp1_rescore/):
  pad_fp_road_overlap_9t.csv      one row per prediction
  pad_fp_road_summary_9t.json     counts by class, pooled over folds

Run: python notebooks/wellsight_v2/s5_eval/_pad_fp_on_roads_9t.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import DERIV_9T, path_for, read_layer, normalize_ids  # noqa: E402
from _wp1_rescore_pit_pad_9t import polygonize, iou_pairs, match, ANN, MOD, OUT, CRS  # noqa: E402

ROAD_HALF_W = 4.0      # m; lease roads here are about 3-6 m wide
SHARE = 0.30
TAU = 0.30


def main():
    d = MOD / "pad" / "unet_cv5_iso"
    fa = normalize_ids(pd.read_csv(MOD / "pad" / "unet_cv5" / "pad_cv5_fold_assignment_9t.csv"))
    fa = fa.dropna(subset=["block_id"]).astype({"block_id": int, "fold": int})
    fold_of = fa.groupby("block_id").fold.first().to_dict()
    blocks = gpd.read_file(DERIV_9T / "pad_blocks_9t.gpkg", layer="blocks").to_crs(CRS).astype({"block_id": int})
    thr_tab = pd.read_csv(d / "pad_cv5_per_fold_9t.csv")
    pads = read_layer(ANN, "pad").to_crs(CRS)[["pad_id", "geometry"]].dissolve(by="pad_id").reset_index()
    gt_all = pads.merge(fa[["pad_id", "block_id", "fold"]], on="pad_id", how="inner")
    road_buf = read_layer(ANN, "roads").to_crs(CRS).buffer(ROAD_HALF_W).union_all()
    drain_buf = read_layer(ANN, "drainage").to_crs(CRS).buffer(ROAD_HALF_W).union_all()
    all_pads = pads.geometry.union_all()

    rows = []
    for k in range(5):
        held = [b for b, f in fold_of.items() if f == k]
        foot = blocks[blocks.block_id.isin(held)].geometry.union_all()
        with rasterio.open(d / f"fold{k}" / f"pad_prob_cvfold{k}_9t_05.tif") as r:
            prob, tf = r.read(1).astype(np.float32), r.transform
        thr = float(thr_tab[(thr_tab.fold == k) & (thr_tab.objective == "f2")].iloc[0].prob_threshold)
        allp = polygonize(prob, tf, thr, 100.0)
        pred = allp[allp.geometry.centroid.within(foot)].reset_index(drop=True)
        gt = gt_all[gt_all.fold == k].reset_index(drop=True)
        m = match(iou_pairs(gt, pred), len(gt), len(pred), pred["score"].to_numpy(), TAU, "greedy")
        hit = {p for _, p in m}
        for j, g in enumerate(pred.geometry):
            rs = g.intersection(road_buf).area / g.area
            ds = g.intersection(drain_buf).area / g.area
            if j in hit:
                cls = "tp"
            elif g.intersects(all_pads):
                cls = "near_pad"
            elif rs >= SHARE:
                cls = "road"
            elif ds >= SHARE:
                cls = "drainage"
            else:
                cls = "other"
            rows.append(dict(fold=k, thr=thr, cls=cls, area_m2=g.area, score=float(pred.score[j]),
                             road_share=rs, drain_share=ds, x=g.centroid.x, y=g.centroid.y))
        print(f"fold {k} thr {thr:.2f} pred {len(pred)} tp {len(hit)}", flush=True)

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "pad_fp_road_overlap_9t.csv", index=False)
    fp = df[df.cls != "tp"]
    summ = dict(
        meta=dict(script="notebooks/wellsight_v2/s5_eval/_pad_fp_on_roads_9t.py", run="2026-12-12",
                  models="pad unet_cv5_iso, F2 cutoff per fold", road_half_width_m=ROAD_HALF_W,
                  share_cutoff=SHARE, iou=TAU),
        n_pred=len(df), n_tp=int((df.cls == "tp").sum()), n_fp=len(fp),
        fp_by_class={c: int(n) for c, n in fp.cls.value_counts().items()},
        fp_share_by_class={c: float(n / len(fp)) for c, n in fp.cls.value_counts().items()},
        median_road_share=dict(tp=float(df[df.cls == "tp"].road_share.median()), fp=float(fp.road_share.median())),
        any_road_contact=dict(tp=float((df[df.cls == "tp"].road_share > 0).mean()), fp=float((fp.road_share > 0).mean())),
    )
    (OUT / "pad_fp_road_summary_9t.json").write_text(json.dumps(summ, indent=2))
    print(json.dumps(summ, indent=2))


if __name__ == "__main__":
    main()
