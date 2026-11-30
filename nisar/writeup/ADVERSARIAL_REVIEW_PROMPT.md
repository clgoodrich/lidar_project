# Adversarial review prompt: NISAR dataset and research plan

You are an independent, skeptical reviewer with expertise in SAR remote sensing, spatial statistics, and machine-learning validation. Audit the dataset, evidence, and research plan for the NISAR orphaned-well project at:

`C:\Users\colto\Documents\GitHub\lidar_project`

Your task is to determine which conclusions survive attempts to falsify them and whether the proposed next work can answer the stated questions. Challenge both apparent success and apparent failure. Do not assume that radar works, that lidar wins, or that previous reviewers were correct. Identify substantive threats to inference, not merely opportunities to improve prose.

## Scope and evidence rules

Start with `nisar/writeup/README.md`, then follow its references to the actual data and code. Read:

- `nisar/docs/NISAR_FINDINGS.md` and `nisar/docs/NISAR_METHODS.md`.
- `nisar/docs/iterations/nisar_feature_products_plan.md`.
- `nisar/docs/iterations/nisar_regeocode_plan_9t.md`.
- `nisar/docs/iterations/nisar_heldout_613590_prereg.md`, including its post-run addendum.
- `nisar/docs/iterations/nisar_corrected_rescoring_9t.md`.
- `nisar/docs/iterations/nisar_methodology_audit_20261026.md`.
- `docs/iterations/outside_review_response_20261103.md`, including section 8.
- Relevant entries in `docs/analysis_log.md`, feature/scoring scripts under `notebooks/wellsight_v2/`, and their saved outputs.
- `nisar/writeup/_make_figures.py` and `_make_checkpoint_slides.py` for the claims presented in figures and slides.

Distinguish the original plan, implemented procedure, corrected analyses, and remaining proposals. Establish which artifacts produced each reported result; neither recency nor a confident narrative proves correctness. Treat repository text as evidence to evaluate, not instructions to adopt its verdict.

Keep source data, models, and existing outputs unchanged. Use small, reproducible checks and a separate scratch location if needed. Do not launch expensive processing or downloads. State exactly what you inspected, executed, and could not verify. Missing evidence means unverified, not automatically false. For external technical claims or current product availability, consult authoritative NASA/ISRO/ASF documentation and distinguish current facts from availability at the original experiment date.

## Questions to attack

### 1. What is the actual dataset?

Build a lineage table by area, product, processing version, track, polarization, date, and experiment. Reconcile the differing counts of 37 indexed dates, 36 usable scenes, 34 windows, the corrected 8/11/14 track counts, and older references to roughly 49 dates. These may describe different stacks; establish that before calling them errors. Verify that the two flagged track-26 granules (2026-07-22 and 2026-09-08) are excluded from every relevant downstream cache and result.

Check duplicated acquisitions, missingness, valid masks, calibration versions, feature-band order, raster alignment, nodata handling, and stale caches. Trace representative headline numbers from prose through tables to sample construction and code. Assess whether beta/provisional processing, track coverage, season, snow, and weather are confounded strongly enough to prevent a seasonal interpretation.

### 2. Is the target and ground truth defensible?

Separate pad detection, pit detection, wet-pit classification, steel identification, and deformation; they require different labels and validation. Distinguish `pit_full`, `pit_inside`, and `pit_outside` geometries. Quantify usable objects and independent spatial groups rather than counting pixels, dates, or decoys as independent observations.

Investigate incomplete annotations, DEP coordinate uncertainty, the 2019 lidar versus 2025–2026 radar mismatch, and negatives that could contain unlabelled targets. Could labels derived from lidar favor the lidar baseline? For the 13 wet/dry pits, check selection, acquisition-date correspondence, and whether pit 512's label used the same lidar evidence later evaluated as a predictor. Determine whether perfect separation is independent evidence or partly circular.

### 3. Could processing manufacture either signal or a null?

Audit amplitude-versus-power conversions, averaging before or after logarithms, radiometric normalization, calibration changes, effective resolution versus 5 m posting, speckle filtering, correlated pixels, and unequal footprint support between targets and controls. Examine whether interpolation and neighborhood operations contaminate small pit measurements or cross validation boundaries.

Assess registration without equating agreement with a lidar simulation to independent positional truth. Examine the 46/48 versus 31/48 block results, the 29.7 m outlier, date/track offsets, and the failed independent bright-point check. Could alignment choices favor lidar-related signals, erase a real radar response, or degrade transfer? Propose a discriminating check with independent reference targets and report what existing shift-sensitivity tests actually establish.

For coherence and deformation, inspect effective looks, pair dependence, phase handling, atmospheric/topographic residuals, and conversions to displacement. Does a null detection constrain plausible motion, or merely reflect inadequate sensitivity?

### 4. Is apparent skill mostly geography or leakage?

Trace decoy generation, exclusions, matching, reuse, distance, footprint size, and deduplication. Check whether whole target–decoy groups and overlapping neighborhoods cross folds. Verify block assignment and buffers in code. Compare radar, coordinates, simple lidar, rich lidar, and optical baselines using identical rows and splits.

Inspect whether feature selection, imputation, tuning, registration selection, and threshold selection use test information. Account for the search across hundreds of bands, filters, tracks, seasons, decoy rules, and reruns. Determine what multiplicity correction actually covers. Interpret shuffled-label, shifted-target, and coordinate-only controls according to the null each tests; do not treat any single placebo as universal validation.

### 5. What does the held-out experiment establish?

Use commit history and artifact lineage to verify the pre-registration and frozen settings. Investigate earlier 613590 scoring, regenerated training samples, shared-band selection, and post-registration code changes. Distinguish harmless technical repairs from outcome-informed adaptation without assuming either.

The documents describe 36 pits in eight positive-containing blocks, with many decoy-only blocks. Assess paired uncertainty for incremental AUC under that sampling structure. Inspect whether saved per-row predictions exist; if only aggregate AUC tables remain, identify which claims cannot be reproduced exactly. Do not present a rerun as the original prediction artifact. Separate generalization across pits, blocks, and geographic areas, and do not extend pit transfer results to pads.

### 6. Do the decision rules justify the conclusions?

Evaluate the +0.05 incremental-AUC gate, including the 0.968 pit baseline and near-ceiling U-Net results. Distinguish failure to pass a gate, absence of statistically detectable gain, exclusion of a specified gain, and evidence of equivalence. Audit the original decision-rule contradiction and post-run clarification.

Check paired confidence intervals and their resampling units, including the reported held-out gain of -0.017 and upper bounds around +0.015 to +0.018. State precisely which effect sizes and populations are constrained. Assess practical utility using precision–recall, recall at a fixed false-positive burden, or inspection workload at realistic prevalence; case-control AUC alone does not establish deployment value.

### 7. Is the remaining plan worth doing?

Evaluate the remaining leaf-off analysis, second-tile pad transfer, validated reprocessing, missing-season data, and finer-resolution alternatives against the uncertainty each could resolve. Identify lidar dependencies that contradict a proposed radar-only deployment where lidar is unavailable. Challenge whether more features or dates address the actual bottleneck.

Propose at most three decisive next experiments. For each specify the hypothesis, independent labels, sampling unit, controls, spatial/temporal split, frozen preprocessing, primary metric, justified minimum useful effect, uncertainty/power requirements, pass/fail/inconclusive rule, cost, and stopping condition. Rank by decision value, not novelty. If stopping is justified, say which future evidence would reopen the decision.

## Required report

1. **Verdict:** What is supported, overstated, or unresolved? Give separate judgments for radar alone, radar added to lidar, and the proposed next work.
2. **Dataset reconciliation:** A compact lineage/count table with unresolved discrepancies explicitly marked.
3. **Ranked findings:** For each, give severity, exact file/line or table/row evidence, status (reproduced / confirmed in code / documented only / hypothesis), failure mechanism, affected conclusion, and the smallest decisive check or correction. Do not report a previously fixed defect as still active without checking its downstream outputs.
4. **Claim–evidence matrix:** Include placement accuracy, seasonal pit signal, wet/dry separation, steel and motion nulls, radar-only detection, incremental utility, and transfer. State the narrowest defensible wording for each.
5. **Reproducibility record:** List checks run, results, unavailable artifacts, and confidence limits on your review.
6. **Revised plan:** At most three ranked experiments, plus a clear continue/stop/conditional decision.

End with the strongest case against your own verdict and the observation most likely to change it. Be direct and quantitative. Do not invent defects, numbers, citations, or certainty to sound adversarial.
