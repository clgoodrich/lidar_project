# Documentation index: the whole project

Start here. This is the lidar and NISAR project's table of contents. It moves no files; it only points to them.
Last updated: 2026-11-30.

## 1. Read these first

| Order | File | What it is |
|---|---|---|
| 1 | [`../README.md`](../README.md) | Repository front door: what the project is, current results, layout. |
| 2 | [`project_readout_full_20261129.md`](project_readout_full_20261129.md) | Most complete account: data, code, results, corrections, limits. Section 3 is the naming table; section 18 the change list. A dated snapshot. |
| 3 | [`lidar_methodology_brief.md`](lidar_methodology_brief.md) | Short dense brief, written to be handed to another model or reviewer. |
| 4 | [`lidar_methodology_appendix.md`](lidar_methodology_appendix.md) | Generated: every script and result file, with the run order in section 8. |
| 5 | [`area_naming_rule.md`](area_naming_rule.md) | Names for audience-facing text: training block, Tile 616591, the 613590 block. |

## 2. Living records (updated every pass)

| File | Purpose |
|---|---|
| [`analysis_log.md`](analysis_log.md) | Append-only, newest at top: every decision, parameter and run. |
| [`iterations/LEADERBOARD.md`](iterations/LEADERBOARD.md) | Every model result, apples to apples. Only the "ann712" cross-validation sections are current. |
| [`iterations/BACKLOG.md`](iterations/BACKLOG.md) | "Revisit later" list. Check before proposing new directions. |
| [`../literature/CITATIONS.md`](../literature/CITATIONS.md) | Master citation list, with PDFs in `literature/papers/`. |
| [`MOVES.csv`](MOVES.csv), [`reference_index.csv`](reference_index.csv) | File renames (reversible) and which file mentions which. |

## 3. Experiments: `iterations/` (61 files)

One write-up per experiment: goal, inputs, parameters, results, interpretation, reproduce command.

- Pits: `pit_unet_cv5_9t.md`, `pit_optimize.md`, `pit_07_maskrcnn.md`, `pit_08_yolo.md`, `pit_refinement_options.md`
- Pads: `pad_unet_cv5_9t.md`, `pad_05_maskrcnn.md`, `pad_06_yolo.md`
- Roads: `road_unet_1m.md`, `road_unet_1m_corrected.md`, `road_unet_1m_recall.md`, `drainage_unet_1m.md`, `road_refine.md`, `road_613590_out_of_domain_test.md`
- Thresholds and calibration: `threshold_sweeps_pit_pad_road_9t.md`, `operating_point_policy_sweep_pit_pad_9t.md`, `cv5_threshold_free_pr_and_calibration_pit_pad_9t.md`
- Ground and terrain: `smrf_ground_reclassification.md`, `ground_reclassification_pit_depth.md`, `rrim_visualization.md`, `linear_feature_channels.md`
- Transfer and expansion: `transfer_warren_prereg.md`, `lidar_pumpjack_pilot_warren.md`, `expansion_gameplan_feasibility.md`, `expansion_options_methods.md`
- Outputs for audiences: `agu_poster_filled.md` (poster), `talk_v21_remotesensing.md` (talk), `talk_15min_v20.md`
- Reviews: `outside_review_response_20261103.md`, `benchmark_context_what_counts_as_good.md`

## 4. Documentation-first set (project foundations)

`01_project_scope.md`, `02_data_dictionary_wells.md`, `03_las_inspection_report.md` (as of 2026-04-13), `04_feature_detection_design_spec.md`, `05_processing_pipeline.md`.

## 5. How to run things

[`RUNBOOK.md`](RUNBOOK.md), [`HOW_IT_WORKS.md`](HOW_IT_WORKS.md), [`script_map.md`](script_map.md), [`script_usage_audit.md`](script_usage_audit.md), [`road_unet_sweep_explained.md`](road_unet_sweep_explained.md).

## 6. Plans and reviews

[`plans/`](plans/) (start with `plans/README.md` and `EXPANSION_MASTER_PLAN.md`), [`ROADMAP.md`](ROADMAP.md) (carries a STATUS banner), and the repository-reorganization notes (`REFACTOR_*.md`, `REORGANIZATION_PLAN*.md`, `phase*_plan.md`, `handoff/`).

## 7. Products for audiences

| Product | Where |
|---|---|
| AGU poster, 44 x 44 in | [`../agu_poster/`](../agu_poster/) (`README.md`, builder `_make_agu_poster.py`, outputs `agu_poster_filled_44in.pptx`/`.pdf`) |
| Talk decks | [`presentation/`](presentation/) (`README.md`, `HOW_TO_BUILD_THE_TALK.md`) |
| Papers, FINESST, articles | [`publication/`](publication/), [`finesst/`](finesst/), [`articles/`](articles/) |
| Outside references | [`related/`](related/) (author-owned, never renamed) |

## 8. NISAR subproject (self-contained)

[`../nisar/README.md`](../nisar/README.md) is its own front door. Its docs are in `../nisar/docs/` (`NISAR_METHODS.md`, `NISAR_PROCESS_AND_OUTCOMES.md`), write-ups and decks in `../nisar/writeup/`, outputs in `../nisar/results/`, retired October records in `../nisar/archive/`.

## 9. Old records (kept, carry banners)

`development_history.md` and `methodology.md` describe the 2026-04 to 06 template-matching era. Precision values of 3 to 6% quoted before 2026-07-27 were a measurement bug; corrected values are 0.54 to 0.69.

## 10. Where the data lives

`data/<area>/{derived,models,results}` with areas `9t` (the training block), `613590`, `616593` and others; ground truth in `qgis/annotations/`. Never spell a data path in code; use `path_for`. Large files are gitignored (100 MB rule in `CLAUDE.md`).
