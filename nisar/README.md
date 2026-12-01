# NISAR radar work: start here

This folder holds all of the NISAR work in one place. It also holds the Sentinel-1 cross-check made in November 2026.
Everything here was moved from other folders on 2026-11-13. Nothing was deleted.

## The question

At known sites, does NISAR show a repeatable marker associated with a well pad, pit or surface equipment?
We compare each mapped feature with its surroundings and with decoys. The outcome is the strength and consistency of a measured contrast.
Prediction, candidate ranking and discovery are outside the present scope.

## The answer so far

Updated 2026-11-30. Training block (nine tiles, 17TPF619593 to 17TPF622596), June 2026 onward only.

- **Pits read brighter in summer HV**: +0.21 dB above their surrounding ring, beyond the same at control spots (95% interval +0.13 to +0.28). Well-free hollows give +0.09 dB (−0.29 to +0.41), so a well link is not shown. The old +0.25 dB fall HH figure came from beta dates and is withdrawn.
- **Pads read darker in fall HH**: −0.13 dB.
- **Steel at pads**: 19.6% vs 14.1% of slope-matched controls (p 0.0009), falling to 12.6% vs 10.1% (p 0.065) after terrain correction. Mostly lit slopes; borderline residual.
- **Pad coherence**: 205 drops vs 182 expected (p 0.056). Borderline.
- **Steel at DEP well points**: uninformative, because DEP points sit a median 36 m from their pads.
- **Placement**: 46 of 48 blocks within 2.5 m of the lidar.
- **Beta dates (Oct 2025 – Jan 2026)**: tested 29 Nov, not usable in their current form.
- **No marker**: motion (atmosphere, not creep), pool pits.
- The Sentinel-1 C-band cross-check found no pit signal in coherence, motion or steady bright targets.
- The classifier and candidate-scoring work was archived on 2026-11-15 (`nisar/archive/prediction/`).

## Read these first

0. `nisar/docs/NISAR_PROCESS_AND_OUTCOMES.md`. The whole story in plain language.
1. `nisar/writeup/nisar_secondary_writeup_9t.md` (.docx, .pdf). The 3-page write-up.
2. `nisar/docs/nisar_technical_writeup_9t.md` and `nisar/docs/nisar_pipeline_spec_9t.md`. Technical detail and every number.
3. `docs/iterations/nisar_branch2_secondary_9t.md`. The 26–29 Nov tests, including beta.
- Current methods and findings, in full detail: `nisar/docs/NISAR_METHODS.md`, `nisar/docs/NISAR_FINDINGS.md` (rewritten 2026-11-30).
- Older, prediction-era (October), archived: `nisar/archive/prediction/NISAR_FINDINGS_prediction_20261027.md`, `NISAR_METHODS_prediction_20261026.md`, `nisar_status_brief_prediction.md`.
4. `nisar/reviews/nisar_adversarial_20261109/REPORT.md`. An independent adversarial review, and what was fixed.

## What is in the folder

| Folder | What it holds |
|---|---|
| `code/` | Every NISAR script. `_nisar_area.py` sets the paths. `s1_build/` fetches and geocodes the data. `s5_eval/` runs the tests. `s6_review/` and `s7_analysis/` make review and cross-section products. `nisar_reflectors/` is a framework that was never run. |
| `results/<area>/` | Every output. CSV, JSON, figures and GeoPackages. Areas are `9t`, `613590`, `warren` and `mkf` (McKean). |
| `derived/<area>/` | The large rasters and the date indexes. Git-ignored and rebuilt by the scripts. About 11 GB. |
| `docs/` | The findings, the methods and one write-up per experiment in `docs/iterations/`. |
| `writeup/` | The checkpoint slide decks, their figures and the plain-language explainers. |
| `reviews/` | The independent audits and the slide-revision notes. |
| `qgis/` | A QGIS project draping the radar on the lidar. |
| `archive/prediction/` | Archived classifier and candidate-scoring scripts, results and the earlier process document. Outside the present objective. |
| `sentinel1/` | The Sentinel-1 C-band cross-check. `code/`, `results/<area>/`, `docs/` and `source/` (raw downloads, git-ignored, about 5 GB). |

## How the scripts work

- Every script is named for what it does. Output names carry the area tag, for example `_9t` or `_613590`.
- Scripts take `--area 613590`, `--area warren` or `--area mkf`. The default is 9t.
- `--slc` switches to the stack re-placed on lidar heights. This is the stack used for the corrected results.
- Run from the repository root. For example `python nisar/code/s5_eval/_nisar_pol_season_canopy_9t.py --slc`.
- Each script's opening comment says what it reads and what it writes. `docs/iterations/` has the reproduce command for each experiment.
- Checked 2026-11-13. Three scripts were rerun after the move and reproduced their saved outputs exactly. The fourth, `_nisar_steel_9t.py`, wrote different date counts, because its saved results predate the 2026-10-26 bad-date fix. The saved files were kept and the script needs a deliberate rerun.

## What lives outside this folder

The scripts read these shared inputs from the rest of the repository.

- The lidar derivatives under `data/<area>/derived/1m/`. Elevation, canopy height and hillshade.
- The annotations in `qgis/annotations/`. Pits, pads and roads.
- The well records in `data/_source/reference/dep_wells/`.
- The shared helper `notebooks/wellsight_v2/_common.py`. `_nisar_area.py` adds it to the path.

## Old paths

One older document still names the previous locations. It is `docs/analysis_log.md`.
That log is an append-only record, so its paths were left as written.
Every move is listed in `docs/MOVES.csv` under the phase `nisar_folder`. Use the old path column to find the new one.
The full list of 134 moves is also in `docs/_ledgers/nisar_folder_moves.csv`.
