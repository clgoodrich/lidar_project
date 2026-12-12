# Knowledge and data ingest architecture for `wells pdf.pdf`

Drafted 2026-12-09. **Design only. Nothing in this document has been built, downloaded or changed in the repo.** Pace rule (memory): one increment at a time, stop and show. Increments are listed in section 8.

## 1. What the PDF is

`wells pdf.pdf` (repo root, 27.8 MB, 23 pages, untracked) is a **browser print of a Google Gemini chat**, printed 2026-12-09 14:01. It is not a dataset and not a paper. It holds four different kinds of content:

| Kind | Where in the PDF | Examples | Trust |
|---|---|---|---|
| A. AI-written domain explanation | first third, plus the Bradford section | Why 1960–85 Venango wells became orphans; how NDVI/NBR recover after a pad is cleared; Bradford five-spot pads | **Unverified.** Plausible, partly cited later |
| B. Design advice | middle third (one model, sub-classes, Landsat features) | One model, morphology sub-classes, macro-slope channel, stage-2 OBIA filter, Landsat features for candidates | **Engineering heuristic.** The chat itself says so (its section 3 and 6) |
| C. Named external datasets | after the design advice (hearths, AML, permits) | Carter 2021 charcoal hearths, Blue Mountain hearths, PA DEP AML inventory, mine permit locator, PHUMMIS | **Checkable.** Spot-checked below |
| D. A claim-to-source ledger the chat wrote about itself | last third | Dozens of claims with a citation each (count them when seeding), a "quarantine" table, and two self-corrections | **Citations are AI-written.** Only as good as each check |

Consequences, applied throughout:
1. The PDF is **never cited as a source**. It is stored as provenance for where ideas came from. Primary sources are cited (`literature/CITATIONS.md`).
2. Nothing from kinds A and B enters a script, a threshold or a paper until it has a ledger row with a verified primary source, or is tagged `unverified_hypothesis`.
3. The chat's own corrections are kept, not hidden: it first said reserve pits of 15,000 barrels at 15,000 ft (the OTA source says 3,600 barrels shallow, over 65,000 deep), and first gave hearth spacing as 25–60 m (Carter 2021 says 80–150 m).

### Spot checks done 2026-12-09 (web search only; nothing downloaded)
| Item | Result |
|---|---|
| Carter, Blackadar & Conner 2021, *Advances in Archaeological Practice*, charcoal hearths in and around State Game Lands | **Exists.** Mask R-CNN plus DBSCAN, 10–15 m hearths, 80–150 m spacing confirmed. Data are in two *Journal of Open Archaeology Data* papers (10.5334/joad.80 and joad.81) with Zenodo records. **Zenodo record numbers not confirmed.** |
| The chat's "52,884 predictions at confidence 0.7 or more" | **Not reconciled.** A search summary of the paper says "more than 20,000 hearths". Different counting units are possible. Open until the paper is read |
| PA DEP Abandoned Mine Land inventory (Sites, Polygons {2024}, Points {2024}) | **Exists** on PASDA (datasets 458, 459, 460) and as ArcGIS services. The "22,405 polygons" figure is not checked. DEP says it excludes mines permitted and closed after 1982 |
| Saint-Vincent et al. 2021, Oil Creek State Park abandoned wells | **Exists.** Already in the repo: `data/_source/reference/literature/saint_vincent_2021_oil_creek_state_park.pdf`. Journal is given as *J Environ Manage* 280:111856 in one place and *Environ Manage* 67(5) in another. Check the DOI before citing |
| Everything else (statutes, bonding sums, OTA volumes, LandTrendr statistics, windthrow volumes) | **Not checked.** Each becomes a ledger row at `unverified` |

## 2. Principles

1. **Knowledge and data are separate stores.** A claim lives in a ledger. A dataset lives in `data/_source/reference/`. A label lives in `qgis/annotations/`. They link by key, never by copy.
2. **Provenance on every row.** Every table row carries `source_key`, `retrieved`, and `trust_tier`.
3. **Frozen truth stays frozen.** The drawn pit, pad and road layers are not edited. New classes arrive as new layers.
4. **Candidates stay candidates.** A hearth, mine bench or Landsat anomaly changes a score or a class. It is never a confirmed well or a confirmed non-well.
5. **Fit what exists.** Use `config/paths.toml` keys (no path literals, Gate E), `data/_source/_download_ledger.csv`, `literature/CITATIONS.md`, the filename rule, the large-file rule, and the existing confuser codebook.

## 3. Layers

```
L0  KNOWLEDGE LEDGER      claims + sources + quarantine           docs/_ledgers/
L1  EXTERNAL REFERENCE    negatives, history, imagery, records    data/_source/reference/
L2  LABEL SCHEMA          feature classes + hard negatives        qgis/annotations/
L3  FEATURE STORE         per-candidate and per-pixel features    data/<area>/derived|results/
L4  MODELS / STAGE 2      detector, then candidate classifier     data/9t/models/, data/<area>/results/
L5  EVALUATION STRATA     era, terrain regime, domain             data/9t/results/ (reporting)
```

### L0. Knowledge ledger (new)
`docs/_ledgers/claims_ledger.csv`, one row per claim. Rows come from the PDF's section 6 table and the body.

| column | meaning |
|---|---|
| `claim_id` | `C001`… never reused |
| `claim_text` | one checkable sentence |
| `topic` | `lidar_method`, `pa_law`, `drilling_history`, `landform`, `optical_timeseries`, `dataset`, `ml_design` |
| `trust_tier` | `T1` primary (paper, statute, agency data), `T2` agency or secondary page, `T3` AI-asserted, unchecked, `T4` project hypothesis |
| `status` | `verified`, `partial`, `unverified_hypothesis`, `corrected`, `contradicted` |
| `source_key` | key into `literature/CITATIONS.md` (new keys added in the same change) |
| `locator` | page, section or URL fragment where the claim is |
| `checked_by`, `checked_on` | who and when. Blank means unchecked |
| `origin` | pointer back to the chat section, for example `wells_pdf:section6` |
| `used_by` | script or doc that depends on it. Empty means nothing depends on it |

Rules: a script constant that depends on a claim names its `claim_id` in a comment. `used_by` must be filled before status can be `verified`. Any claim with status other than `verified` or `partial` cannot appear in the manuscript.
Seeded statuses from the PDF itself: the two self-corrections are `corrected`; section 6 of the PDF goes in as `unverified_hypothesis` (1 m white boxes, Bradford bump-outs, the 1960–85 age of the 9t block, all ML cutoffs); everything else starts at `T3 / unverified`.

### L1. External reference data (new folders, same conventions as `dep_wells`, `wells_ny_dec`)
Each dataset gets a folder, a row in `data/_source/_download_ledger.csv`, a `README.md` (source URL, licence, CRS, date, field list), and a CITATIONS entry.

| folder | content | role | notes |
|---|---|---|---|
| `reference/neg_charcoal_hearths_pa/` | Carter 2021 predictions (points, confidence), training points; Blue Mountain hearths (Carter 2020, Open Context) | **hard negatives**, never an inference mask | Covers State Game Lands plus a 1 km buffer. **State Game Lands 72 is inside that coverage**, so its eight new tiles can be overlaid directly. Predictions are model output, not field truth |
| `reference/neg_mine_features_pa/` | DEP AML Polygons, Points, Sites; historic surface mine permit locator | **hard negatives** (strip benches, highwalls) | Excludes mines closed after 1982 and small uninventoried cuts; polygons are often whole permit tracts |
| `reference/hist_oil_maps/` | the maps in `docs/iterations/history_oil_maps_inventory_venango.md` | independent history | Not yet downloaded |
| `reference/hist_aerials/` | Penn Pilot 1939 and later (already at `data/_source/imagery/penn_pilot/`) | independent history | 22 of 69 1939 photos on disk |
| `reference/optical_landsat/` | **not stored.** Recipe only (see L3) | time series | Computed from Earth Engine or the USGS archive, stored as per-candidate tables, not rasters |
| `reference/dep_wells/` | existing | spud dates, status | Already holds `dep_wells_snapped_9tile.gpkg` and `venango_wells_all.gpkg`. Used to test the PDF's "1960–85" claim |

### L2. Label schema
Current drawn layers: `pad` (1,144), `pit_inside` (715), `pit_full` (848), `pit_wall`, `plat`, roads, drainage. Current confuser codes (`docs/iterations/confuser_codebook.md`): P, C, Q, K, R, H, B, X, U.

The PDF proposes pit, pad, roadside bump-out, lease road, plus hard negatives. Mapping, so there is **one** vocabulary and not two:

| PDF class | Already in the repo as | Action |
|---|---|---|
| Reserve / slush pit | `pit_inside`, `pit_full`, `pit_wall` | none |
| Distinct pad / bench | `pad`, `plat` | none |
| Roadside bump-out (pitless, McKean) | nothing | **Defer.** Only matters for McKean. Not labelled, not trained, until the interpretation is verified against DEP points or 1939 photos (PDF's own quarantine list) |
| Lease / woods road | `roads` | none |
| Charcoal hearth | confuser code `C` | add as a registry layer from Carter data, not hand-drawn |
| Strip-mine bench | confuser code `K` | add as a registry layer from the AML data |
| Passing turnout, landing | confuser code `R` | already planned |

New layers (separate files; the frozen truth is untouched): `qgis/annotations/hardneg_registry_pa.gpkg` with one layer per class `C`, `K`, `R`, and columns `neg_id`, `class_code`, `source_key`, `source_confidence`, `reviewed` (no / yes), `reviewer`, `area`, `geometry`. Anything with `reviewed = no` is a **candidate negative**, usable for error analysis but not for training until a person has looked at it, as the codebook already requires.

### L3. Feature store
Two new per-candidate feature families. Both are computed **inside or around a candidate polygon from the detector**, never as a standalone detector (the PDF says the same).

| family | features (proposed, all tunable) | source | status |
|---|---|---|---|
| Landsat trajectory | NBR and NDVI annual growing-season medoid, 1984 to present; minimum, recovery slope, 2015–2025 deficit against a 60–120 m ring; single-year cliff flag | USGS Collection 2 surface reflectance, CFMask, LandTrendr (Kennedy 2010) | Needs a full ledger entry first. Candidate polygons are 1–2 pixels at 30 m, so expect weak signal |
| Network context | degree-1 dead-end spur, distance to a pit, tier-lattice neighbours | existing road network, pit and pad detections | Already planned in `docs/plans/` stage-2 work |

Layout: `data/<area>/results/stage2/<name>_<area>.csv`, one row per candidate, columns `cand_id`, `source_run`, feature columns, `feature_set_version`. Per the filename rule, for example `lsat_nbr_trajectory_cands_9t.csv`.

### L4. Models and stage 2
No change to the detector. The PDF's "one model, not one per region" matches the current design. The Landsat and network features feed the **stage-2 pit+pad+road fusion** already on the tracker (`docs/plans/publication_remediation_tracker.md`), trained on candidates from the leak-free CV, evaluated on the four random blind tiles.

### L5. Evaluation strata
Add four columns to every per-detection results table so errors can be cut by cause: `era_class` (from DEP spud date, `1800-01-01` treated as missing, never as a date), `terrain_regime` (slope percentile), `nearest_neg_class` (C, K, R or none, within 25 m), `source_run`. Reported with the existing block-bootstrap intervals.

## 4. Where each PDF item lands

| PDF item | Destination | Status |
|---|---|---|
| Era and orphan-law narrative (1986 crash, 1985 cutoff, bonding) | L0 claims, `T3` | Verify against 58 Pa. C.S. 3203, 3225 and DEP guidance before any manuscript use |
| `1800-01-01` placeholder spud date | L0 claim; L5 rule | Check against the DEP reporting guide, then enforce in code |
| Age of the 9t block (about 1960–85) | L0 `unverified_hypothesis` | **Testable now** with `dep_wells_snapped_9tile.gpkg` spud dates |
| 1 m white boxes are frost boxes | L0 `unverified_hypothesis` | Needs leaf-off imagery or a site visit |
| Carter 2021 hearths, Blue Mountain hearths | L1 `neg_charcoal_hearths_pa` | Verify record numbers, read licence, then fetch |
| DEP AML polygons and points | L1 `neg_mine_features_pa` | Fetch from PASDA, check licence |
| Landsat NBR/NDVI features | L3 | Design only; needs a CITATIONS row and a pilot on 9t first |
| Sentinel-2 drought-stress features | L3 | **Not adopted.** The PDF itself says the pads are under one pixel |
| Bradford bump-outs, five-spot lattice | L0 quarantine; L2 deferred | Out of the Venango scope until verified |
| Macro-slope channel, wide tiles, class-balanced batches | `docs/iterations/BACKLOG.md` | Heuristic; test as an ablation, not a default |
| Penn Pilot 1939 aerials for checking sites | L1 `hist_aerials` | Already under way |
| Magnetometry (NETL, Veloski) | L0 claim; already in `CITATIONS.md` | Cited only |

## 5. Conflicts and cautions
- **The PDF and our data may disagree.** If the DEP spud dates over 9t do not cluster in 1960–85, the PDF's era story is wrong for this block. Test before relying on it.
- **Hearth data is model output.** Using Carter's 52,884 (or 20,000) predictions as negatives imports their false positives. Hence `reviewed = no` until a person checks.
- **AML polygons are not a mask.** They miss pre-1977 unpermitted benches, and covering a permit tract would blank real wells inside it.
- **The two images the chat says it generated are not in the extracted text and are not evidence.** Any description of what a Bradford or Venango pad "looks like" in the chat is illustration, not data.
- **Contains the user's own earlier chat prompts** (county names, project details). Keep the file out of anything that is published or sent to a third party.

## 6. Governance
- `wells pdf.pdf` is in the repo root and untracked. Suggested: move it to `data/_source/reference/literature/gemini_chat_wells_20261209.pdf` with `tools/apply_moves.py` (logged, reversible). `data/_source/**` is already git-ignored, which also keeps it out of the public repo. **Not done; needs your say.**
- Large-file audit after any fetch (CLAUDE.md command). None of the L1 folders is expected to pass 100 MB, but the Carter model files and tiles might.
- Each new CITATIONS row follows the rule: full citation, use, generated files, local PDF or `cite-only`.

## 7. Open questions for the user
1. Is the aim of this PDF to **harden the confuser classes** (hearths, mine benches), to **add Landsat features**, or to **import its literature**? The architecture supports all three, but the first increment differs.
2. Do you want the McKean/Bradford material in scope at all? As written it is out.
3. Is the ledger allowed to say "contradicted" about something the chat said, and should that go in the manuscript's limitations?

## 8. Suggested increments (each one stops for review)
1. **Claims ledger.** Create the CSV, seed one row per claim in the PDF's own ledger with the statuses above, add the new CITATIONS keys at `cite-only`. About 1 hour. No downloads.
2. **Test the 1960–85 claim** on the 9t DEP wells (spud-date histogram, placeholder handling). About 30 minutes.
3. **Fetch the DEP AML layers** for Venango, Clarion and Butler counties and overlay them on the 9t block and the four random tiles. Count how many known pads or pits fall in an AML polygon.
4. **Fetch Carter's hearth data** and overlay it on the eight State Game Lands 72 tiles. Review a sample of 50 by eye with the contact-sheet method in the confuser codebook.
5. **Landsat pilot** on 9t only: 1984–2025 NBR trajectories for the 650 drawn pads against the 60–120 m ring. Report whether it separates pads from random forest before building anything.

## 9. Results of increment 2: the "1960–85" era claim, tested 2026-12-09

Data: PA DEP Oil and Gas Locations, 2026-04 release (`data/_source/reference/dep_wells/oil_gas_locations.gpkg`), wells inside the 9t extent (EPSG:6346, x 619500–624000, y 4593000–4597500).

| measure | value |
|---|---|
| DEP wells inside 9t | 1,069 (1,052 oil) |
| spud date `1800-01-01` placeholder | 43 (exactly that date; no other year-1800 values) |
| real spud dates | 1,016, from 1956-11-20 to 2011-11-03 |
| spud 1960–1985 | **96.9%** (983 of 1,016) |
| by decade | 1956–59: 2 · 1960s: 135 · 1970s: 543 · 1980–84: 305 · 1985–89: 5 · 2000s: 26 · none before 1956 |
| peak years | 1973 (122), 1982 (119), 1979 (113), 1981 (99) |
| 1979–1984 | 418 of 1,016 (41%). The chat's "surge from 1979 to 1984" holds as one of two peaks; the early 1970s were as large |
| status | Active 617 · Plugged 271 · DEP Abandoned List 151 · DEP Orphan List 20 · Not Drilled 10 |

Ledger outcome:
- "The 9t block is a 1960–85 field": **partial.** True of the **documented** wells. The DEP database has no spud date before 1956 here, which matches the 1955 well law; any older, unrecorded wells would be missing from this table by construction, so it cannot rule them out.
- "DEP uses 1800-01-01 when the spud date is unknown": **consistent with the data** (43 wells carry exactly that date). The DEP reporting guide itself is still unread.
- Rule for code: treat `SPUD_DATE == 1800-01-01` as missing.
