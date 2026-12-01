# NISAR on the training block: methods, step by step, with the reason for each

Written 2026-11-30. This replaces the October methods record, which is archived at `nisar/archive/prediction/NISAR_METHODS_prediction_20261026.md`.
Results are in `nisar/docs/NISAR_FINDINGS.md`. The story version of both is `nisar/docs/NISAR_PROCESS_AND_OUTCOMES.md`.

Each step has four parts:
- **What** we did.
- **How**: the tool, script and settings.
- **Why** we did it that way.
- **Limit**: what the step cannot do.

---

## 0. Three rules that hold everywhere

| Rule | How it is enforced | Why |
|---|---|---|
| Only NISAR dates from 2026-06-01 onward enter a result | `DATE_FLOOR = "2026-06-01"` in `nisar/code/_nisar_area.py`. Earlier dates load only with the opt-in `--beta` switch, and those outputs are tagged `_beta` | The October 2025 to January 2026 images are NASA beta products with a different calibration. Every fall and winter date was beta and every summer date was not, so mixing them lets processing pose as season. Section 11 shows the test we ran on them |
| Only the training block is in scope | Area tag `9t` in every script and path | The block has the hand-drawn pits and pads. The other areas lack the truth needed to score a contrast |
| Every threshold has a stated source | Thresholds are listed with their source in section 7 and in the iteration docs | A cutoff fitted to the answer would make any result meaningless |

**The training block** is nine lidar tiles, 17TPF619593 to 17TPF622596. It is a 4.5 km square in Venango County, Pennsylvania (EPSG:6346 bounds 619500, 4593000 to 624000, 4597500). The ground is forested Appalachian Plateau, with steep incised valleys and about 150 years of oil drilling.

---

## 1. The question, and why it is framed this way

**What.** At known well sites on the training block, does NISAR show a repeatable contrast at pads, pits or steel that differs from nearby ground with no well?

**Why known sites.** A marker that does not show where we know a well sits cannot help find unknown ones. Prediction, ranking and discovery come after, and only if a marker exists. The October work tried prediction first. It failed for reasons we could not untangle, so it is archived (`nisar/archive/prediction/README.md`).

**Why radar at all.**
- Lidar finds pits and pads under the canopy. Our U-Net detectors find 90% of drawn pits and 77% of drawn pads at 10 false alarms per km².
- But lidar is flown once. The 2019 survey cannot show what changed after it.
- NISAR passes every 12 days at no cost.
- Its L-band wave is 24 cm long. That passes through leaves better than C-band (5.5 cm) or X-band (3 cm).

**The signals we expected, in units.**

| Feature | Expected signal | Physical reason |
|---|---|---|
| Pits | A few tenths of a dB; detectable shift about 0.14 dB (506 pits, per-pit spread 0.9 dB, 2.8 SE × 1.25) | Wet floor, open gap, banks that face the radar |
| Pads | A few tenths of a dB, detectable shift about 0.07 dB (645 pads, spread 0.5 dB); loss of coherence when work happens | Cleared, graded ground with no trunks; disturbance scrambles the surface |
| Steel | 6.5 to 7.2 dB above the local background (3 robust SD; 1 SD is 2.2 to 2.4 dB), steady over dates | Metal corners reflect strongly and the same way every pass |
| Motion | Over 12 mm in 12 days to stand out | Twice the phase noise of one pair, about 6 mm |

---

## 2. Data

### 2.1 Radar

| Item | Value | Why |
|---|---|---|
| Mission and band | NISAR (NASA-ISRO), L-band, 24 cm, centred at 1.239 GHz, 40 MHz bandwidth | Canopy penetration (section 1) |
| Polarisations | HH and HV | NISAR collects no VV over North America. HH favours ground and structures. HV favours canopy volume |
| Products | Level 2 GSLC (geocoded single-look complex, 5 m grid) and Level 1 RSLC (radar-geometry single-look complex) | We need phase as well as amplitude. RSLC is needed to redo the placement on lidar heights (section 3) |
| Dates used | 20 June to 16 November 2026, 32 acquisitions | Date rule (section 0) |
| Source | NASA ASF DAAC, found through NASA's catalogue (CMR); search at https://search.asf.alaska.edu | Public and free |

| Track | Pass | Radar looks toward | Incidence at the block | Dates used | Summer | Fall |
|---|---|---|---|---|---|---|
| 26 | Descending | East | 41° | 8 | 4 | 2 |
| 90 | Ascending | West | 39° | 12 | 8 | 2 |
| 162 | Ascending | West | 47° | 12 | 8 | 3 |

- **Why these tracks.** They are every NISAR track over the block. We did not choose among them.
- **Why both directions.** A slope facing the radar looks bright, and the same slope seen from the other side looks dark. A pit edge or pad cut hidden from one side can show from the other.
- **Why two ascending tracks.** Their angles differ by 8°. The steeper one passes through more canopy. More tracks also mean more dates.
- **Two dates are never used**, listed in `BAD_DATES`. On track 26, 2026-07-22 has no valid pixels, and 2026-09-08 matches no other date of its track at any shift.
- **Gaps we cannot fill.**
  - There is no public L-band over the block from February to May 2026. Those acquisitions are held for a reprocessing campaign that ASF places in 2027. A full catalogue search on 2026-11-24 confirmed it.
  - There is a permanent instrument gap from 27 July to 10 August 2026, per ASF.
- **Processor versions.** Every date to 2026-10-18 is provisional, processor version P05023. Every date from 2026-10-23 is standard, P05036, with a new calibration. Section 9.3 measures that step.

### 2.2 Reference data

| Data | Use | Why |
|---|---|---|
| USGS 3DEP lidar, PA_WesternPA_2019_D20, about 4.8 points per m² | Bare-earth ground for placement, slope, canopy cover, the terrain-lighting model, natural hollows | The best ground model under the forest, to about 10 cm |
| 506 pits and 650 pads drawn by hand on the lidar | The features we test | Drawn from lidar, not from DEP, so they mark real ground features |
| Pennsylvania DEP well records, April 2026 export (1,068 wells on the block: 617 active, 271 plugged, 174 abandoned or orphaned, 10 never drilled) | The steel test at well points; pad labels | The only public well list. Its positions are unreliable (section 7.4) |
| Annotated roads | Keeps control spots and natural hollows off roads | Roads are bright, graded and open, like pads |
| NOAA daily rain at Pleasantville, Titusville, Tionesta and Franklin | The rain check on pad brightness | Wet bare soil reflects more at L-band |
| NAIP aerial photos, June 2022, 0.6 m | Looking at what sits under bright targets | Free, public. Leaf-on, so it hides most pads |

### 2.3 Seasons

- **Summer** runs 1 June to 30 September. **Fall** runs 21 October to 30 November.
- **Why.** Leaves in western Pennsylvania turn in early October and drop in late October. Fall should be leaf-off, when L-band sees the ground best. Early October is half-leafed, so it sits in neither season.
- **Why set first.** The windows were fixed before any result from these dates was seen. That keeps the choice from being tuned to the answer.

---

## 3. Getting the data

**What.** We cut a small window around the block from each NASA file.

**How.**
- `nisar/code/s1_build/_fetch_nisar_gslc_window_9t.py` and `_fetch_nisar_rslc_window_9t.py`.
- The catalogue is queried in all three collections: beta, provisional and standard. The query needs no login.
- Each file is a 22.6 GB HDF5 image of a whole frame, in 512 × 512 compressed chunks. Only the chunks covering the block plus 200 m are read, with HTTPS range requests through Earthdata Login. That is about 40 MB per polarisation per date.
- Each window is saved as a 2-band complex image (HH, HV) with phase kept.
- When two frames cover the block on one date, the one with more valid pixels is kept. Windows under half valid are skipped.

**Why.** Reading only the needed chunks makes every date affordable. Whole files would need about 0.7 TB for 32 dates; the windows need under 2 GB.

**Mistake caught.** The first downloader searched only beta and provisional. It missed late October and November, which NASA publishes in the standard collection. Both downloaders now search all three.

---

## 4. Placing the radar on the lidar ground

**What.** NASA's images sat 8 to 12 m off the lidar. We re-placed every image on the lidar bare-earth ground.

**Why it was off.**
- The offset always pointed away from the satellite and grew under taller canopy.
- That is what a too-high elevation model produces. NASA's elevation model sits partway up the canopy in forest.
- The radar looks from the side, so a height error moves a pixel sideways, even on flat ground.

**Why it matters.** A pit is only a few 5 m pixels across. At 8 to 12 m off, a test measures the rim or the forest, not the pit.

**How.**
1. **Our own geocoder**, `nisar/code/s1_build/_nisar_regeocode_lidar_9t.py`, with orbit and geometry helpers in `_nisar_geometry.py`. It takes NASA's raw RSLC window and places each pixel using the lidar ground heights.
2. **Proved first.** Given NASA's own heights, it reproduces NASA's image to 0.02 pixel. Only then did we swap in the lidar.
3. **Heights.** Lidar heights are converted from NAVD88 to WGS84 ellipsoid height with NOAA Geoid12B first. Otherwise a geoid offset of about −33 m would be left for the alignment to absorb.
4. **Alignment.** Radar brightness is simulated from the lidar slope facing the satellite (`nisar/code/s5_eval/_nisar_lidar_sim_match_9t.py`). The simulation is cross-correlated with each image in 16 blocks per track, 48 in all. Each date is lined up with the rest of its track, and each track with the simulation.
5. **Datum fix.** A later review found that vector layers were moved to the radar grid by a PROJ route that applied no shift from NAD83(2011). They sat about 1.3 m off (−0.80 m east, +1.01 m north). They now route through ITRF2014.

**Pass rule.** A block agrees within 2.5 m, half a 5 m pixel, so a target stays in its own pixel. The rule was set in the plan, not fitted.

**Troposphere check.** Each track needed a 2 to 4 m range offset. `nisar/code/s7_analysis/_nisar_tropo_offset_check_9t.py` compares that with the delay dry air adds at each track's angle. They match to 0.7 m RMS, so the offset has a physical cause.

**Limit.**
- The check uses the same simulation that set the offsets, so it is not independent.
- No surveyed point or corner reflector exists on the block.
- Buildings cannot serve as a check: almost none sit inside the lidar, and those that do are small and among trees. That check was dropped on 2026-11-29.

**We did not build a NISAR elevation model.** A radar elevation model needs repeat-pass phase. Short baselines, fast phase loss under forest and water vapour would give metres of error. The lidar already resolves pits and pads to about 10 cm.

---

## 5. Scoring each track on its own

**What.** Each site's contrast is measured on each track separately. Tracks are combined per site at the end, and each track is also reported alone.

**Why.**
- Each track has its own viewing direction, angle and calibration.
- Blending tracks mixes those differences into the result, and it hides a track that disagrees.
- Phase only compares dates on one track.

---

## 6. Brightness contrast at pits and pads

### 6.1 The ring

**What.** Each feature's brightness minus a ring of ground around it. Pads use a 20 to 60 m ring and pits a 10 to 30 m ring.
- Pad rings stay 10 m clear of other pads. Pit rings stay 5 m clear of every pit and road.

**Why.** Brightness changes with slope, canopy and viewing angle by several dB, far more than a pit or pad could. The ring sits on the same hillside, under similar trees, seen from the same angle in the same image. Subtracting it cancels most of what is not the feature. It also cancels any calibration shift that moves the whole image at once.

### 6.2 Control spots matched on canopy and slope

**What.**
- For each feature, five control spots of the same shape are dropped 150 to 600 m away.
- They sit on ground with no mapped well, pit, pad or road.
- Each must match its feature on canopy cover (within 0.15) and mean lidar slope (within 5°).
- The **excess** is the feature's ring contrast minus the median of its control spots' ring contrasts. Code calls control spots decoys.

**Why control spots.** Any patch differs a little from its ring by chance. Control spots show how big that chance difference is.

**Why match on slope.** The first run matched on canopy only. A pad is a flat bench cut into a hill, and slope alone changes radar brightness. The early pad results could have come from that, not from the pad.

**Limit.** Only 469 of 650 pads had five slope-matched control spots. The ones that dropped out are likely the steepest. Road access is not matched.

### 6.3 The statistics

**What.**
- **Swap test.** Each feature and its control spots are treated as interchangeable. They are relabelled at random 5,000 times. That gives the spread chance alone produces and a two-sided p-value.
- **Interval.** A bootstrap over sites gives the 95% interval.
- **Stability check.** The brightness tests were rerun with 40 control spots per site.

**How.** `nisar/code/s5_eval/_nisar_gslc_stack_pad_pit_seasonal_9t.py` (`N_PERM = 5000`; `--decoys 40` writes the `_swap40` outputs).

**Why a swap test.** It keeps each feature paired with its own control spots. The first steel run pooled all tracks into one table and used a Fisher exact test, which treats every count as independent. They were not: one site appears on three tracks, and pad classes had different numbers of control spots. That made the first p-values overconfident.

**Why 40 controls.** With five, a result can shift with which spots happen to be drawn.

**Why pool hundreds of sites.** One site is lost in speckle. Only the median across hundreds can show a few tenths of a dB.

### 6.4 Date by date, and against rain

**What.** Each of the 32 dates was scored on its own, then compared with rain the night before.

**How.** `nisar/code/s5_eval/_nisar_pad_season_per_date_9t.py` and `_nisar_pad_weather_9t.py`. Rain is the median of the four NOAA gauges.

**Why.** Every pad shares the same few fall dates, so one wet date moves them all together. For a season effect the true sample is the number of dates, not the number of pads.

### 6.5 Natural hollows with no well

**What.**
- We searched the lidar for natural hollows of pit size and depth: floor at least 10 m².
- Each hollow sits at least 40 m from any well and 20 m from any pit, pad or road.
- We found 90 and scored 89, with matched control spots, exactly as for pits.

**How.** `nisar/code/s5_eval/_nisar_hollows_9t.py`.

**Why.** Pits might read brighter simply because they are dips that hold moisture. If well-free hollows show the same contrast, the pit signal is about dips, not wells.

### 6.6 Pool pits

**What.** A pool pit has at least half its floor flat with weak lidar returns. The rule was set before looking at the radar. 23 of 500 pits qualify.

**How.** `nisar/code/s5_eval/_nisar_pit_pool_9t.py`.

**Why.** Calm water reflects radar away, so a pool should read dark.

---

## 7. Steel: the persistent-scatterer screen

A persistent scatterer is a pixel whose echo stays strong and steady over many dates. Persistent-scatterer analysis has two steps. Step 1 picks steady, bright pixels. Step 2 reads motion from their phase. **Only step 1 was run**, because step 2 needs about 20 dates per track.

### 7.1 The two rules

| Rule | Value | Source |
|---|---|---|
| Steadiness: amplitude dispersion (standard deviation over mean, across dates) | under 0.25 | Ferretti, Prati and Rocca (2001). Pure speckle sits near 0.52 |
| Brightness above the median within 250 m | at least 3 robust SD per track: 7.2, 7.0 and 6.5 dB on tracks 26, 90 and 162 | The usual outlier rule. Three robust SD leaves about 0.13% of pixels by chance under a normal curve |

- **Why amplitude, not phase.** For strong targets the spread of amplitude tracks the spread of phase. Amplitude needs no unwrapping and works with 8 to 12 dates.
- **Why robust SD.** 1.4826 × the median absolute deviation equals the standard deviation for a normal curve, but a few bright targets do not inflate it.
- **Why 250 m.** Fifty pixels, more than twice the largest pad, so a pad cannot set its own background. It is smaller than the valley sides that change brightness.
- **Why not a fixed 6 dB.** It had no recorded reason.
- **Fixes from review (2026-11-26).** Steadiness uses the N−1 standard deviation; the N version was 7% low at 8 dates. Each date is scaled to its track's median brightness first, so the processor-version step does not count as unsteadiness.

**Limit.** The 0.25 cutoff was designed for about 30 dates. The block has 8 to 12 per track.

### 7.2 Steel at drawn pads

**What.**
- Each drawn pad gets a 5 m buffer.
- A pad is hit when any steady bright pixel falls inside it.
- Each pad is compared with its own slope- and canopy-matched control spots, by swap test.

**How.** `nisar/code/s5_eval/_nisar_steel_pads_v2_9t.py`. Results in `nisar/results/9t/v2/nisar_steel_pads_v2_tests_9t_slc.csv`.

**Why pads, not DEP points.** The drawn pad is where the well actually is. Section 7.4 shows DEP points are not.

### 7.3 Removing terrain lighting (terrain flattening, Small 2011)

**What.**
- From the lidar we simulate, for each radar pixel, how much ground area the radar collects compared with flat ground.
- A slope facing the radar packs more ground into one pixel and comes back bright.
- Each image's amplitude is divided by the square root of that area factor.
- Pixels in radar shadow or layover are dropped, 16% of the block.

**How.** `nisar/code/s5_eval/_nisar_flatten_gain_test_9t.py`, then the steel screen rerun.

**Why.** The 250 m background removes only broad slopes. A cut bank beside a pad is small, steep and faces the radar, so it reads as a bright, steady target. Flattening tells a lit slope from steel. Steel on the flat floor of a pad would survive the correction.

### 7.4 Steel at DEP well points

**What.** Wells are hit when a steady bright pixel sits within 6 m of the DEP point. Rates are compared with control spots by well status. Never-drilled permits are the negative control.

**How.** `nisar/code/s5_eval/_nisar_steel_9t.py`.

**Why 6 m.** A 3.5 m pixel half-diagonal plus 2.5 m placement tolerance. That is what the radar side can deliver.

**Why this test turned out uninformative.**
- We measured the distance from each of the 1,068 DEP points to the nearest drawn pad.
- Only 25% fall inside a pad. The median point is 36 m from the pad edge.
- Even active wells, which should have pads, sit a median 29 m away.
- So a 6 m circle around a DEP point mostly lands on forest beside the well. The test cannot show whether wellhead steel is there.

### 7.5 Two filters to tell steel from bright forest

| Filter | How | Why |
|---|---|---|
| HH/HV ratio | A pixel passes only if it is bright after flattening and its HH/HV ratio is in the block's top 10% (above 8 to 9 dB) | A metal corner returns mostly the polarisation it was sent. Forest canopy mixes it and raises HV |
| Sub-look coherence (Touzi et al., 1999) | Split each raw image's azimuth bandwidth into two halves, build an image from each, place both on the lidar, measure their agreement over all dates. `nisar/code/s7_analysis/_nisar_sublook_9t.py` | A single hard target reflects the same way across the whole aperture, so the halves agree. Ground and forest give independent speckle, so they disagree. It works per pixel and needs no long stack |
| Composite score | Flattened brightness, steadiness, HH/HV ratio and HH-HV coherence per pixel, scored by AUC against control spots | Combines the separate clues |

### 7.6 Multiple testing

About 20 steel tests were run. Each is reported, and a Bonferroni correction is applied across them.
**Why.** At 20 tests, one p below 0.05 is expected by chance.

---

## 8. Phase: coherence and motion

**Coherence** is how similar the signal is between two dates on one track. High means a stable surface.

### 8.1 Pad coherence

**What.**
- For each back-to-back date pair, a pad's coherence minus its ring, minus that pad's own median over pairs.
- A pair is an event when the drop is one only 1% of control-spot pairs reach.
- Swap test over whole time series: each permutation picks which of a pad and its five control spots is the pad, so shared dates and repeated pads sit inside the null.

**How.** `nisar/code/s5_eval/_nisar_pad_change_9t.py`. 5 × 5 window (25 m, 25 looks), 2,000 permutations.

**Why.** Work on a pad, such as plugging or a rig visit, scrambles the surface between passes.

**Limit.** Spatial correlation between neighbouring pads is not modelled. No dated well activity is available to check events against. Under deciduous forest L-band phase can lose stability within 12 days.

### 8.2 Pit motion

**What.** Interferometric phase in pits against their ring, over 28 pairs.
**How.** `nisar/code/s5_eval/_nisar_gslc_interferogram_pits_9t.py`, 3 × 3 window (15 m, 9 looks).
**Why.** A settling pit would move away from the radar.
**Limit.** The window is wider than most pits, so pit phase mixes with rim and forest. A 9-look estimator is biased upward, to about 0.3 for pure noise.

### 8.3 Slope motion

**What.** Line-of-sight motion on steep slopes, tracks 90 and 162, compared by slope aspect.
**How.** `nisar/code/s5_eval/_nisar_slope_motion_9t.py`.
**Why.** Slow creep can shear a casing. NISAR looks left, so on these ascending tracks the radar sits east and looks west. Downslope creep would move east-facing slopes toward the radar and west-facing slopes away, so the sign must flip with aspect.
**Mistake caught.** The script first assumed a right-looking radar. It now uses left-looking geometry.

---

## 9. Checks on the data itself

### 9.1 Optical greenness and leaf state

**What.** Radar contrasts compared with optical greenness and leaf state through the season.
**How.** `nisar/code/s5_eval/_nisar_leaf_state_9t.py`, `nisar/code/s7_analysis/_nisar_vs_optical_9t.py`.
**Why.** To confirm the season windows match the real leaf drop, and to see whether radar adds anything optical imagery does not.

### 9.2 Placement by date

Every date is checked against its own track after placement. A date that sits far from its track is dropped (2026-09-08, track 26).

### 9.3 The processor-version step

**What.** Each track has one date on each side of the P05023 to P05036 switch, 12 days apart. The step is the change across the switch minus the previous same-version 12-day change, measured over open ground and forest separately.
**How.** `nisar/code/s5_eval/_nisar_processor_step_9t.py`.
**Why.** The switch coincides with leaf drop. If the step differed between open ground and forest, it could fake a season contrast.

---

## 10. Outside review

Two outside reviews and one adversarial review checked the work (`nisar/reviews/`).
**Why.** Small radar contrasts are easy to fool yourself with.
The 8 to 12 m placement error, the 1.3 m datum error, the N−1 steadiness fix, the left-looking geometry and the slope-matching gap all came out of review.

---

## 11. Testing whether the beta dates could be used

**What.** Five tests on the 11 beta dates (October 2025 to January 2026), all run with `--beta`.

| Test | How | Why |
|---|---|---|
| 1. Is the beta error the same everywhere? | Pair each beta date with the same track a year later, within 5 days of the calendar date. Measure the step over open ground and forest, flat and steep ground, west and east | A step that is the same everywhere cancels in feature-minus-ring |
| 2. Pit and pad contrasts with beta seasons | Same scoring, NASA placement | To see whether beta agrees with 2026 |
| 3. Steel screen with beta dates added | Same screen, NASA placement | More dates would help the screen if they were consistent |
| 4. Season or beta? | Same-season pairs a year apart, so season cancels; compare steady targets | To find why the steel screen failed |
| 5. Beta placed on the lidar ground | Our geocoder on the beta RSLC windows | To remove placement as the cause |

**How.** `nisar/code/s7_analysis/_nisar_beta_gate_9t.py`, `_nisar_beta_year_pairs_9t.py`.

---

## 12. Software, data volume and computing

| Need | What we used |
|---|---|
| Software | Python 3 with numpy, scipy, h5py, rasterio, GDAL, geopandas, PROJ; our own geocoder; QGIS for review; PDAL and WhiteboxTools for the lidar products |
| Data volume | About 40 MB per polarisation per date for GSLC windows (466 MB for the first 100 windows); about 1.5 GB of RSLC windows; lidar derivatives for the block |
| Computing | One Windows laptop. No cloud processing; data is streamed from NASA's cloud by range requests |

---

## 13. Where each step lives

| Step | Script |
|---|---|
| Date rule, bad dates, area | `nisar/code/_nisar_area.py` |
| Download | `nisar/code/s1_build/_fetch_nisar_gslc_window_9t.py`, `_fetch_nisar_rslc_window_9t.py` |
| Placement | `nisar/code/s1_build/_nisar_regeocode_lidar_9t.py`, `_nisar_geometry.py`, `nisar/code/s5_eval/_nisar_lidar_sim_match_9t.py` |
| Troposphere check | `nisar/code/s7_analysis/_nisar_tropo_offset_check_9t.py` |
| Pit and pad brightness | `nisar/code/s5_eval/_nisar_gslc_stack_pad_pit_seasonal_9t.py` |
| Per date and rain | `nisar/code/s5_eval/_nisar_pad_season_per_date_9t.py`, `_nisar_pad_weather_9t.py` |
| Hollows | `nisar/code/s5_eval/_nisar_hollows_9t.py` |
| Pool pits | `nisar/code/s5_eval/_nisar_pit_pool_9t.py` |
| Steel at pads, flattening, filters | `nisar/code/s5_eval/_nisar_steel_pads_v2_9t.py`, `_nisar_flatten_gain_test_9t.py` |
| Sub-look | `nisar/code/s7_analysis/_nisar_sublook_9t.py` |
| Steel at DEP points | `nisar/code/s5_eval/_nisar_steel_9t.py` |
| Pad coherence | `nisar/code/s5_eval/_nisar_pad_change_9t.py` |
| Pit and slope motion | `nisar/code/s5_eval/_nisar_gslc_interferogram_pits_9t.py`, `_nisar_slope_motion_9t.py` |
| Processor step | `nisar/code/s5_eval/_nisar_processor_step_9t.py` |
| Beta tests | `nisar/code/s7_analysis/_nisar_beta_gate_9t.py`, `_nisar_beta_year_pairs_9t.py` |
| Citations | `literature/CITATIONS.md` (Ferretti et al. 2001; Small 2011; Touzi et al. 1999; De Zan et al. 2014) |
| Run log | `docs/analysis_log.md` |
