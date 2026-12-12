# Tile 616591: DEP record distance check and class-site corrections (2026-12-09)

## Goal
Say how close pits on the unseen tile fall to DEP well records, and fix unsupported statements on the class site.

## Inputs
- `data/_source/reference/OilGasLocations_ConventionalUnconventional2026_04/` (EPSG:3857, reprojected to 6346)
- `data/613590/results/tile616591/pit_pred_ens_tile616591.gpkg` (118 pits), `pit_truth_scored_tile616591.gpkg` (62)

## Method
For each record in the tile, distance to the nearest pit polygon; radii 10 / 25 / 50 m. Chance: the same number of
uniform random points in the tile, 2,000 draws, seed 0. Repeated for DEP Orphan List + Abandoned List records only.

## Results (predicted pits)
| radius | all 184 records | chance mean (97.5%) | 29 orphan/abandoned | chance mean (97.5%) |
|---|---|---|---|---|
| 10 m | 9 (4.9%) | 2.7% (5.4%) | 4 (13.8%) | 2.7% (10.3%) |
| 25 m | 17 (9.2%) | 12.2% (16.8%) | 6 (20.7%) | 12.3% (24.1%) |
| 50 m | 72 (39.1%) | 38.7% (45.7%) | 14 (48.3%) | 38.9% (58.6%) |

Drawn pits are no higher than chance either (full numbers in the JSON).

## Interpretation
No association beyond chance overall (see the hypotheses below for why that need not mean the pits are unrelated to wells). The orphan/abandoned 10 m value is above the 97.5% chance level, but it is
4 records and one of six comparisons, so it is not evidence on its own. DEP records cannot confirm these candidates.

## Why pits and records may not line up: map georeferencing (user's hypothesis, 2026-12-09, untested)
Some DEP well locations may come from attempts to georeference large paper maps. A large sheet fitted to the ground
with few control points, or drawn at small scale, can put its wells well away from where they are. If so, a real
well pit could sit near, but not at, its record, which would weaken the distance check above without meaning the
pits are wrong. Nothing here confirms it: the export has not been checked for how each location was obtained.

Possible test: draw the vector from each record to its nearest drawn pit. Records taken from one map should show
offsets of similar direction and length (a shift or rotation); chance matches should point every way.

## What the drawn pits may be (working hypothesis, untested)
Many may be reserve (slush or mud) pits dug beside a well, or collapsed cellars, not the well bore itself
(`docs/project_readout_full_20261129.md` calls the pit class "collapsed cellar or slush pit"). A reserve pit sits
off the well, so it need not coincide with the record, and a well of any status could have had one. No field check
has been made, and no source here gives the size of early reserve pits (`docs/articles/early_well_parameters.md`).

## Open
- The site's Tile 616591 pad counts (142 predicted, 54% precision) use a 50 m2 minimum area
  (`_tile616591_model_613590.py`); cross-validation and `_tile616591_pr_613590.py` use 100 m2 (138, 55%).
- `remote_sensing_class/talk/index.html` (archived talk page) still carries the old 350,000, 77% and Riley text.

## Outputs and reproduce
- `data/613590/results/tile616591/pit_dep_distance_tile616591.json`, `fig_pr_curves_tile616591.png`
- `.venv/Scripts/python.exe notebooks/wellsight_v2/s5_eval/_tile616591_dep_distance_613590.py`
- `.venv/Scripts/python.exe notebooks/wellsight_v2/s5_eval/_tile616591_pr_figure_613590.py`
- `python docs/presentation/v23_website/_build_talk_site.py`
