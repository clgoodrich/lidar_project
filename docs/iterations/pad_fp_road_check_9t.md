# Pad false positives: how many sit on roads? (2026-12-12)

**Goal.** Before building a second-stage pad verifier that learns to reject roads, measure how many of the leak-free pad model's false positives (FPs) are on roads. If few are, a road-aware second stage cannot help much.

**Inputs.**
- Out-of-fold pad probability rasters: `data/9t/models/pad/unet_cv5_iso/fold{k}/pad_prob_cvfold{k}_9t_05.tif`.
- Each fold's F2 cutoff.
- Drawn pads, roads and drainage from `qgis/annotations/annotations_proj.gpkg`.

**Method.**
- Predictions are polygonised exactly as in `_wp1_rescore_pit_pad_9t.py`: minimum area 100 m², centroid inside the held-out blocks, greedy 1:1 matching at IoU 0.3.
- Each unmatched prediction gets the first class that applies:
  1. `near_pad`: it touches a drawn pad, so it is an offset or merged outline rather than a new object.
  2. `road`: at least 30% of its area lies within 4 m of a drawn road line. 4 m is about half the width of a lease road.
  3. `drainage`: the same test against drawn drainage lines.
  4. `other`: none of the above.

**Results.** 1,026 predictions, 579 matched, 447 FPs.

| FP class | n | share of the 447 FPs |
|---|---|---|
| road (≥30% of area on a road) | 129 | 29% |
| other | 272 | 61% |
| near_pad (offset outline) | 45 | 10% |
| drainage | 1 | 0.2% |

- Of the 272 `other` FPs, 74% touch a road and 62% have more than 10% of their area on one.
- In total, about 298 of the 447 FPs (67%) are road-associated: the 129 `road` FPs plus about 169 `other` FPs with more than 10% on a road.
- 92% of true pads also touch a road. This is why a fixed road-overlap filter would remove real pads, and why the road cue has to be learned.

**Interpretation.**
- Most pad FPs are on or along roads. This supports the user's view that a wide road and a pad are hard to tell apart, and a second stage trained with roads as negatives targets the largest FP group.
- Ceiling on precision, assuming no true pads are lost (precision = matched predictions divided by all predictions):
  - All road-associated FPs removed: 579 / 728 = 0.80.
  - Only the 129 clear `road` FPs removed: 579 / 897 = 0.65.
  - Current precision is 0.564.
- The `other` FPs are larger than the `road` ones (median 1,313 m² against 820 m²). Some may be landings, or pads that were never drawn. Checking them by eye would settle which.

**Outputs.**
- `data/9t/results/wp1_rescore/pad_fp_road_overlap_9t.csv`: one row per prediction, with class, area, score, road share, drainage share and centroid.
- `data/9t/results/wp1_rescore/pad_fp_road_summary_9t.json`

**Reproduce.** `python notebooks/wellsight_v2/s5_eval/_pad_fp_on_roads_9t.py`
