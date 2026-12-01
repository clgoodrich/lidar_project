# Archived: prediction and candidate-scoring work

Archived 2026-11-15 at the user's request. The present objective is to analyse known sites for NISAR markers.
Prediction, candidate ranking and discovery are outside it. Nothing here was deleted.

## What is here

- `code/` holds 17 scripts. They trained a gradient-boosted classifier to separate pits and pads from matched decoys, scored it by AUC, ran ablations and held-out tests, and swept the number of components.
- `results/9t/` and `results/613590/` hold the 98 CSV and JSON outputs of those scripts.
- `NISAR_PROCESS_AND_OUTCOMES_prediction_version_20261115.md` is the full process document as it stood before the archive, including the model, the +0.05 pass mark and the component sweep.

## Headline of the archived work

No design reached the +0.05 gain over lidar alone. The held-out pit test on 613590 gave -0.017 (95% interval -0.055 to +0.020). The component sweep (1 to 127 components) gave no gain at any count.

## What stayed in place

Per-band screening (`nisar/code/s5_eval/_nisar_feat_score_9t.py`, per-band AUC files in `nisar/results/<area>/`), the feature products and their rasters, the PCA of the bands, the seasonal pit and pad contrasts, the coherence events, the wet/dry check, the steel and slope-motion tests and the Sentinel-1 work. They measure contrasts at known sites.
`nisar/code/s5_eval/_nisar_feat_common.py` also stayed, because the feature scripts use it. It still holds the model helper `fit_predict`.

## Moves

Logged in `docs/MOVES.csv` under the phase `nisar_prediction_archive`. The ledger is `docs/_ledgers/nisar_prediction_archive_moves.csv`.
Reverse with `python tools/apply_moves.py --undo --phase nisar_prediction_archive`.

## Running an archived script

Each script adds `nisar/code/s5_eval` to the path, so it still imports the shared helpers.
Run from the repository root, for example `python nisar/archive/prediction/code/_nisar_feat_heldout_9t.py --slc`.
Reruns write to `nisar/results/<area>/`, not back into this folder.
The import of every script was checked after the move. Full reruns were not.

## Added 2026-11-30

- `NISAR_FINDINGS_prediction_20261027.md`, `NISAR_METHODS_prediction_20261026.md` and `nisar_status_brief_prediction.md` are the October records, kept as written. They use beta dates and NASA placement, so their numbers should not be quoted.
- The current documents reuse the names `nisar/docs/NISAR_FINDINGS.md` and `nisar/docs/NISAR_METHODS.md`.
- Moves logged under phase `nisar_docs_archive_20261130` (ledger `docs/_ledgers/nisar_docs_archive_20261130_moves.csv`).
