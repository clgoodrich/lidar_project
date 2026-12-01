# NISAR on the training block: findings, what they mean, and why we believe them

Written 2026-11-30. This replaces the October findings record, which is archived at `nisar/archive/prediction/NISAR_FINDINGS_prediction_20261027.md`.
How each test works is in `nisar/docs/NISAR_METHODS.md`. Section numbers like "Methods 7.3" point there.

All results use NISAR dates from 2026-06-01 onward on the training block: nine lidar tiles, 17TPF619593 to 17TPF622596, in Venango County. Every number names its result file in section 12.

---

## 1. The answer in short

- **NISAR does not see well hardware at the drawn pads.** What first looked like steel was mostly the lit faces of the hills the pads are cut into.
- **The steel test at DEP well points could not tell either way.** The points sit a median 36 m from their pads, far outside the 6 m search circle.
- **Two small signals hold under every control we tried.**
  - Pits read about 0.2 dB brighter than their control spots in summer HV.
  - Pads read about 0.13 dB darker in fall HH, after leaf drop.
- **Whether the pit signal belongs to wells or to any wet dip is still open.** Natural hollows sit between zero and the pit value.
- **The main limit is dates.** We have 8 to 12 per track and 2 or 3 in fall. The steel screen was built for 20 to 30.

In simple terms: the radar sees that pits and pads differ a little from the forest around them, when you average hundreds of them. It cannot point to one pad and say there is steel on it.

---

## 2. Placement: the foundation everything else rests on

| Check | Result | File |
|---|---|---|
| NASA's images against the lidar | 8 to 12 m off, always away from the satellite, larger under taller canopy | `nisar/results/9t/nisar_lidar_sim_match_summary_coregabs_k010_9t.json` |
| Our geocoder with NASA's heights | Reproduces NASA's image to 0.02 pixel | same |
| Our images against the lidar simulation | 46 of 48 blocks within 2.5 m; median block offset 1.0 to 1.4 m per track | same |
| Range offset against dry-air delay | 2 to 4 m per track, matching to 0.7 m RMS | `nisar/code/s7_analysis/_nisar_tropo_offset_check_9t.py` output |
| Known building at 41.502787, −79.519712 (UTM 623545 E, 4595631 N) | A steady bright pixel 2.5 m away on track 162 | `nisar/results/9t/nisar_steel_summary_9t_slc.json` |

**What it means.** A target now stays in its own pixel. Fixing the placement removed an early pad darkening and an abandoned-well lead, both of which had come from measuring the wrong ground.

**Why we believe it.** The geocoder was proved on NASA's own heights before the lidar went in, and the leftover offset has a physical cause (dry air).

**Why it is not settled.** The check uses the same simulation that set the offsets. One building passes, but a building is far bigger than a wellhead and sits in the open. No surveyed point exists on the block.

---

## 3. Pit and pad brightness

Excess: the median of each feature's brightness minus its ring, beyond the same at its control spots. Negative means darker. Swap test, 40 control spots per site.

| Feature | Measure | Excess (dB) | 95% interval | Swap p |
|---|---|---|---|---|
| Pits (506) | Summer HV | **+0.21** | +0.13 to +0.28 | <0.001 |
| Pits | Summer HH | +0.03 | −0.09 to +0.14 | 0.45 |
| Pits | Fall HH | +0.01 | −0.14 to +0.14 | 0.90 |
| Pits | Fall HV | +0.11 | +0.01 to +0.18 | 0.06 |
| Pads (650) | Fall HH | **−0.13** | −0.17 to −0.06 | <0.001 |
| Pads | Fall HV | **−0.11** | −0.16 to −0.07 | <0.001 |
| Pads | Summer HH | +0.03 | −0.02 to +0.08 | 0.20 |
| Pads | Summer minus fall, HH | +0.17 | +0.10 to +0.21 | <0.001 |

**How stable these are.** Across the first run, slope-matched control spots, terrain flattening, per-track scoring and 40 control spots:
- pads in fall HH stay at −0.12 to −0.15 dB;
- pits in summer HV stay at +0.16 to +0.21 dB.

**What the pit signal may be.**
- A clean canopy gap would lower HV, not raise it. So a gap alone does not explain it.
- Likely causes are shrubs or rough canopy edges around old pits, bounce between pit banks and trunks, or a pit wall that faces the radar.

**What the pad signal may be.**
- In fall, bare trunks in the ring give strong trunk-ground double bounce in HH. A cleared pad has no trunks, so it reads darker.
- That fits the season: summer shows no pad contrast.

**Limit.** Every contrast is a few tenths of a dB, far below what one site can show against speckle. They are pooled evidence, not a per-site marker. Fall rests on 2 or 3 dates per track.

### 3.1 Date by date, and rain

| Dates | n | Median pad excess, HH (dB) |
|---|---|---|
| Summer | 19 | −0.00 (dates scatter ±0.08) |
| 29 Sep to 4 Nov | 10 | −0.29, all 10 negative, all 3 tracks |
| 7 to 16 Nov | 3 | +0.08 (7 Nov is +0.41) |

| Rain check | Result |
|---|---|
| Rain the night before against per-date excess, all dates | Spearman +0.63 (32 dates) |
| Summer wet (≥ 1 mm) against dry | +0.06 against −0.05 dB, p 0.004 |
| 29 Sep to 4 Nov | All 10 dates under 1 mm the night before |
| 7 Nov | 2.7 mm that night, 10 mm over 3 days |
| Dry fall against dry summer | −0.29 against −0.05 dB, p 0.0004 |

**What it means.**
- Wet ground brightens pads against forest. Bare soil wets at once and reflects more at L-band.
- The clean fall darkening ran through a dry spell, and the 7 Nov reversal is a rain date.
- With rain held equal, fall pads are still darker by about 0.24 dB.
- So the pad pattern is roughly half wet ground, half season.

**Limit.** The 29 Sep to 4 Nov window was picked after looking, so its p-values describe rather than prove. Gauges are a few km away and report daily, not at pass time.
**Test stated in advance.** Pads should read dark on dry dates in September to November 2027.

### 3.2 Natural hollows

The 89 well-free hollows read **+0.09 dB** in summer HV (95% interval −0.29 to +0.41).

**What it means.** That sits between zero and the pit value and includes both. With 89 hollows the test cannot tell whether the pit signal marks wells or any wet dip. A second lidar block with more hollows would settle it.

### 3.3 Pool pits

23 of 500 pits qualify as pool pits. No measure separates them from other pits (all p above 0.19).
**Why no answer.** With 23 sites, a few tenths of a dB cannot be told from chance. The lidar is from 2019, so a pool then may not be a pool now.

---

## 4. Steel at drawn pads

Share of pads, and of their matched control spots, with a steady bright pixel within the pad plus 5 m.

| Screen | Pads | Control spots | p |
|---|---|---|---|
| First run, pooled, canopy-matched (Fisher test) | 19.3% | 16.6% | 0.12 |
| Slope-matched, any track (469 pads) | 19.6% | 14.1% | 0.0009 |
| Plus terrain flattening, any track | 12.6% | 10.1% | 0.065 |
| Plus HH/HV filter, any track | 11.7% | 9.6% | 0.096 |
| Sub-look coherence score | AUC 0.505 | | 0.26 |
| Composite score | AUC 0.48 | | 0.74 |

AUC is the chance that a pad scores higher than one of its control spots. 0.5 means the score cannot tell them apart.

**By track, after flattening.**

| Track | Pads | Control spots | p |
|---|---|---|---|
| 26 | 6.4% | 4.6% | 0.067 |
| 90 | 6.2% | 3.5% | 0.007 |
| 162 | 1.9% | 3.7% | 0.99 |

**What happened, in order.**
1. Matching control spots on slope made pads look *stronger*: a 5.5-point lead, p 0.0009. Slope-matched controls sit on hillsides too, but the pad's own cut bank is steeper and faces the radar.
2. Dividing out terrain lighting cut the lead to 2.5 points. Most of what looked like steel was the lit cut bank beside the pad. Steel on the flat pad floor would have survived that correction.
3. Neither filter meant to separate steel from forest separated pads from control spots.
4. Tracks 90 and 162 look in the same direction, yet only 162, the most oblique at 47°, reverses. That points to an incidence-angle or canopy-path effect, not steel on the surface.
5. About 20 steel tests were run. Only the raw slope-matched result passes a Bonferroni correction, and flattening removes it.

**What it means.** The residual is borderline. It could be cut-bank lighting the correction missed, or a few pads with hardware. The data rule out "most pads hold a steady bright target". They do not rule out "a few pads with large equipment do".

**Why a few could hide.** Control spots are hit about 10 to 17% of the time, because a pad covers about 70 pixels. Leaf-on photos show equipment on only 3 or 4 of 60 open pads. A real 3 to 6% hardware rate would be buried under that background.

---

## 5. Steel at DEP well points: uninformative

| Well group | Wells | Hit, any track | Control spots | p |
|---|---|---|---|---|
| Active | 618 | 1.5% | 1.6% | 0.86 |
| Plugged | 271 | 0.4% | 1.4% | 0.23 |
| Abandoned | 173 | 1.7% | 0.7% | 0.18 |

**Why uninformative, not negative.**

| DEP group | Wells | Inside a drawn pad | Median distance to pad edge |
|---|---|---|---|
| All | 1,068 | 25% | 36 m |
| Active | 616 | 33% | 29 m |
| Plugged | 271 | 18% | 43 m |
| DEP abandoned list | 151 | 10% | 47 m |

- The 6 m circle around a DEP point mostly lands on forest beside the well.
- So the test checks DEP points, not wellheads. The drawn-pad test (section 4) is the one that counts.

---

## 6. Why a wellhead is hard to see, even in the open

1. **Too weak against the forest.** A 5 × 5 m forest pixel at about −8 dB holds about +6 dBsm of clutter. Passing the 6.5 to 7.2 dB rule needs a target of roughly +13 to +16 dBsm, about a 1.5 to 2 m corner reflector or a tank battery. A 15 to 20 cm casing 1 m high falls short unless it forms a clean corner with the ground.
2. **Wrong polarisation for a pipe.** NISAR collects HH and HV over North America, not VV. A vertical pipe couples weakly with HH.
3. **No steel left.** Plugged casings are cut or buried. Pumpjacks move between passes, which breaks steadiness.
4. **Trees block the view.** Leaf drop can make a real target under canopy look unsteady.
5. **Too few dates.** The 0.25 steadiness cutoff was designed for about 30.

The data cannot yet tell causes 3 to 5 apart.

---

## 7. Pad coherence

| Control spots | Pad pairs | Events | Expected from control spots | Swap p |
|---|---|---|---|---|
| Canopy only (first run) | 18,172 | 220 | 182 | 0.007 |
| Canopy and slope | 18,200 | 205 | 182 | 0.056 |

**What it means.** Pads lose coherence slightly more often than control spots, but with slope-matched controls the result is borderline. 46% of first-run events fell on pads with an active DEP well, against 35% of all pads. No dated well activity exists to test that. Vegetation, traffic and weather are all plausible.

---

## 8. Motion

| Test | Result | What it means |
|---|---|---|
| Pit interferograms, 28 pairs | Pit against ring −0.24 mm HH (95% interval −0.43 to −0.02) | Not motion. One pair's noise is about 5.6 mm, and soil moisture alone shifts L-band phase this much (De Zan et al., 2014) |
| Slope motion, tracks 90 and 162 | Agreement r = 0.33 (0.20 to 0.45). Steep slopes move −5.9 mm facing east, −8.1 mm facing west, −8.0 mm facing north or south | Not creep. Creep must flip sign with aspect, and it does not. One sign everywhere fits a summer-to-fall change in a layered atmosphere over the valleys |

Track 162 is coherent over only 39% of the block, and only 257 pixels pass the coherence rule on both tracks.

---

## 9. Data checks

### 9.1 Processor version

| Track | HH step, all pixels | Open ground | Closed forest |
|---|---|---|---|
| 26 | −0.38 dB | −0.39 | −0.39 |
| 162 | −0.27 dB | −0.28 | −0.26 |
| 90 | not measurable (18 Oct is itself 1.0 dB dark) | | |

**What it means.** The step is the same over open ground and forest, so it is a flat gain change. It cancels in every feature-minus-ring contrast, and per-date scaling removes it from steadiness. The fall pad darkening also runs across the switch, so it is not the switch.

### 9.2 Beta dates: not usable

| Test | Result |
|---|---|
| 1. Beta against 2026, same date a year apart | 2026 brighter by HH +0.9 dB (SD 0.6) and HV +2.1 dB (SD 1.2), varying by date. Open against forest is uniform (HH −0.05, HV −0.02 dB) |
| 2. Contrasts with beta seasons (NASA placement) | Pads darker in every season. Pits brighter only in beta HH (fall +0.23 dB) |
| 3. Steel with beta added (NASA placement) | Steady bright pixels fell from about 10,400 to about 200; wells 0 to 0.3% hits |
| 4. Season or beta? | At steady 2026 targets, beta read 5.5 to 7.7 dB dimmer. The brightest beta pixel within 15 m matched to 0.2 dB. Targets are there, about one pixel away |
| 5. Beta on the lidar ground | Shifts of 2 to 4.6 m. Steady targets still 1 to 3 dB dimmer (track 90 1.0, track 162 1.3 to 2.0, track 26 3.1). Beta shows no pad signal (fall +0.04, winter −0.04 dB) |

**Decision.** Not usable in their current form. Brightness is off by 1 to 2 dB with a date-varying error. Steady targets read 1 to 3 dB off even on the lidar, which breaks the steel screen. Their pad contrast disagrees with 2026. And every beta date is a year earlier and mostly winter, so ground change and processing cannot be told apart.

---

## 10. What did not work, and what we learned from it

| What | What went wrong | What we changed |
|---|---|---|
| October prediction design | Scores of 0.71 to 0.88 came from location, optimistic cross-validation and mismatched sample sizes | Archived. The question became contrasts at known sites |
| NASA placement | 8 to 12 m off under canopy | Our own geocoder on lidar ground |
| Canopy-only control spots | Pads sat on different slopes from their controls | Matched on canopy and slope |
| Pooled Fisher test | Counts were not independent across tracks | Matched swap test |
| Datum | Vectors 1.3 m off the radar grid | Routed through ITRF2014 |
| Steadiness | N standard deviation, 7% low at 8 dates | N−1, with per-date scaling |
| Slope motion | Assumed a right-looking radar | Left-looking geometry; now read as atmosphere |
| 15 m hit radius | Set before lidar placement | 6 m |
| Downloader | Missed the standard collection, so late October and November | Searches all three collections |
| Fall pit contrast of +0.25 dB | Came from beta dates | Withdrawn |
| Building placement check | Labels from processing were never reviewed; almost no buildings sit inside the lidar | Dropped 2026-11-29 |
| Strongest-40 target labels | Assigned by eye, never reviewed by the project lead | Not used as evidence |

---

## 11. Limits, needs and next steps

**Limits.**
- 8 to 12 dates per track, 2 or 3 in fall.
- Placement is not checked against a surveyed point.
- Only 469 of 650 pads had five slope-matched control spots. Road access is not matched.
- No VV polarisation over North America.
- L-band phase can lose stability under leaves within 12 days.
- The 2019 lidar may not show the ground as it is now.
- Nothing has been checked against hardware on the ground.

| Next step | Why |
|---|---|
| Keep collecting NISAR dates on all three tracks (first priority) | The steel screen was built for 20 to 30 dates; each 12-day pass adds one per track at no cost |
| Pads labelled with and without hardware from leaf-off imagery | The only way to test a steel detector against a known answer |
| A second lidar block with more natural hollows | Settles whether pit brightness marks wells or dips |
| A corner reflector or surveyed point | An independent placement check |
| Dry fall dates in 2027 | Tests the season half of the pad result, stated before the data exist |
| Persistent-scatterer motion | Needs about 20 dates per track |

**Withdrawn from earlier versions** (dates before June 2026 or areas outside the training block): the fall HH pit contrast of +0.25 dB, winter pad brightness and coherence, the 8 wet and 5 dry reference pits, the 346-band feature set and its PCA, 613590 / Warren / McKean results, and the Sentinel-1 cross-check on 2017 to 2026 dates.

---

## 12. Result files

| Result | File |
|---|---|
| Placement | `nisar/results/9t/nisar_lidar_sim_match_summary_coregabs_k010_9t.json` |
| Pit and pad brightness, matched and 40-control | `nisar/results/9t/v2/nisar_gslc_stack_pad_pit_vs_decoy_summary_by_season_matched_9t_slc_5m.csv`, `..._swap40_9t_slc_5m.csv` |
| Per date and rain | `nisar/results/9t/nisar_pad_season_per_date_9t_slc.csv`, `nisar/results/9t/nisar_pad_weather_per_date_9t.csv` |
| Hollows | `nisar/results/9t/v2/nisar_gslc_stack_pad_pit_vs_decoy_summary_by_season_hollows_floor10_matched_9t_slc_5m.csv` |
| Pool pits | `nisar/results/9t/nisar_pit_pool_radar_9t.csv` |
| Steel at pads | `nisar/results/9t/v2/nisar_steel_pads_v2_tests_9t_slc.csv` |
| Sub-look | `nisar/results/9t/v2/nisar_sublook_summary_9t.json` |
| Steel at DEP points | `nisar/results/9t/nisar_steel_summary_9t_slc.json` |
| DEP distance to pads | `nisar/results/9t/nisar_dep_well_pad_distance_9t.gpkg` |
| Pad coherence | `nisar/results/9t/v2/nisar_pad_change_matched_summary_9t_slc.json` |
| Motion | `nisar/results/9t/nisar_gslc_interferogram_pits_vs_decoys_win3_9t_slc_5m_summary.json`, `nisar/results/9t/nisar_slope_motion_summary_9t_slc.json` |
| Processor step | `nisar/results/9t/nisar_processor_step_summary_9t_slc.json` |
| Beta tests | `nisar/results/9t/*_beta*` |
