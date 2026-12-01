# The NISAR work in plain language

Written 2026-11-15. Rewritten 2026-11-23 and again 2026-11-29, when the second round of tests (27 Nov) and the beta-date tests (29 Nov) were folded in. Updated 2026-11-30: DEP-point steel rates now taken from `nisar_steel_summary_9t_slc.json` (the 26 Nov rerun), and section 1 now explains where each expected value comes from. Earlier versions are in git history.

Three rules are in force.
- Only NISAR dates from 2026-06-01 onward are used for any result. Section 5 explains why, and what we found when we tested the earlier dates.
- Only the training block is in scope: nine lidar tiles, 17TPF619593 to 17TPF622596, in Venango County. Repo folders call it `9t`.
- Every persistent-scatterer threshold has a stated source.

Each step says what we did, how, and why. Every number comes from the files listed in section 13.

## 1. Objective

At known sites on the training block, find out whether NISAR shows a repeatable marker tied to a well pad, a pit or surface equipment.
We compare each mapped feature with its own surroundings and with nearby spots that hold no mapped feature.
The outcome is the strength and consistency of a measured contrast.
Prediction, candidate ranking and discovery are outside the present scope.

*Why known sites first.* A marker that does not show where we know a well sits cannot help find unknown ones.

*Why radar at all.* Lidar finds pits and pads under the canopy, but it is flown once. NISAR passes every 12 days at no cost. Its L-band wave (24 cm) passes through leaves better than shorter radar.

**Expected signal, and where each number comes from.** None of these is taken from a paper. Each comes from our own data on the block, measured before the tests were run.

| Feature | Expected signal | Where the number comes from |
|---|---|---|
| Pits | A few tenths of a dB. The test can detect a shift of about 0.14 dB | After averaging 8 to 12 dates, ground brightness still spreads by about 2.3 dB around its local median, so one pit is invisible. Pooled, the per-pit excess spreads by about 0.9 dB. With 506 pits the smallest shift the test can find is 2.8 standard errors (80% power at a 5% two-sided test) times 1.25 (for using the median): about 0.14 dB |
| Pads | A few tenths of a dB. The test can detect about 0.07 dB | Same calculation. The per-pad excess spreads by about 0.5 dB, and there are about 645 pads with a full ring |
| Steel | At least 6.5 to 7.2 dB above the ground within 250 m, and steady over dates | Three robust standard deviations of brightness above the local median. On the block one robust SD is 2.2 to 2.4 dB, depending on the track. Three SD is the usual outlier rule: only about 0.13% of pixels pass by chance |
| Motion | More than about 12 mm in 12 days | Twice the phase noise of one interferogram pair at a pit, about 6 mm. A full colour cycle of phase is also 12 mm of motion toward or away from the satellite |

*Why work these out first.* They set the design. A contrast of a few tenths of a dB is about ten times smaller than the background spread, so single sites cannot show it, and hundreds have to be pooled.

## 2. The data

| Item | What we use |
|---|---|
| Satellite | NISAR L-band, HH and HV polarisation, 5 m grid |
| Area | The training block, a 4.5 km square |
| Truth | 506 pits and 650 pads drawn from lidar, inner pit rims, Pennsylvania DEP well records |
| Dates | 2026-06-20 to 2026-11-16, 32 dates |

**Tracks over the training block.**

| Track | Pass | Radar looks toward | Angle from vertical | Usable dates |
|---|---|---|---|---|
| 26 | Descending | East | 41° | 8 |
| 90 | Ascending | West | 39° | 12 |
| 162 | Ascending | West | 47° | 12 |

*Why these tracks.* They are every NISAR track that covers the block. We did not pick among them.

*Why both directions.* A slope facing the radar looks bright and the same slope seen from the other side looks dark. A pit edge or pad cut can hide from one side and show from the other.

*Why two ascending tracks.* Their angles differ by 8°. The steeper one passes through more canopy. More tracks also give more dates.

**Which dates.**
- Only dates from 2026-06-01 onward are used. The rule is enforced in code (`DATE_FLOOR` in `nisar/code/_nisar_area.py`), so no script picks an earlier date unless it is run with the opt-in `--beta` switch, whose outputs are all tagged `_beta`.
- NASA labels dates from June to October 2026 provisional. From 2026-10-23 it publishes them in a standard collection under a new processor version. Our downloads search both.
- Two dates are never used. 2026-07-22 on track 26 has no valid pixels. 2026-09-08 on track 26 sits far from where the rest of its track puts the ground.
- Eleven earlier beta dates exist, October 2025 to January 2026. Section 5 covers why they are left out.

**Seasons.** Summer runs 2026-06-01 to 09-30. Fall runs 2026-10-21 to 11-30.

| Track | Summer dates | Fall dates |
|---|---|---|
| 26 | 4 | 2 |
| 90 | 8 | 2 |
| 162 | 8 | 3 |

*Why these windows.* Leaves in western Pennsylvania turn in early October and drop in late October. Fall should mean leaf-off, when L-band sees the ground best. Early October is half-leafed, so it is in neither season.
*Why set them first.* The windows were fixed before any result from these dates was seen. That keeps the choice from being tuned to the answer.

## 3. Amplitude and phase

**Amplitude** is how strong the echo is, in dB. It depends on roughness, slope, moisture and metal.
It drives the pit and pad brightness tests, the steel test and the water test.
*Why.* A pit or pad changes the surface, so amplitude is where a marker would show first.

**Phase** is where in its cycle the wave returns. Between two dates on one track it measures tiny changes in distance.
It drives the coherence test at pads and the motion tests.
*Why.* Work on a pad scrambles the surface between passes. A settling pit or slope would move.

Phase only compares dates on the same track. Under deciduous forest L-band phase can lose stability within 12 days. That is why most tests are built on amplitude.

## 4. The process, step by step

**Step 1. Get the data.** We cut a small window around the block from each NASA file with range reads. A window is tens of megabytes from a file of 22.6 GB.
*Why.* Reading only the needed chunks makes every date affordable to fetch.

**Step 2. Place the radar on the lidar ground.** NASA's images sat 8 to 12 m off the lidar.
The cause is the elevation model NASA used, which sits partway up the canopy in forest. The radar looks from the side, so a height error moves a pixel sideways.
- We wrote our own geocoder. It takes NASA's raw radar window and places each pixel using the lidar ground heights instead of NASA's elevation model.
- Before trusting it, we checked that with NASA's own heights it reproduces NASA's image (to 0.02 pixel).
- We then lined each date up with the others on its track, and each track up with a radar image simulated from the lidar terrain.
- A later review found a 1.3 m datum mismatch in the height conversion, and it was fixed.

On the dates we use, 46 of 48 blocks agree with the lidar simulation to within 2.5 m.
*Why.* A pit is only a few 5 m pixels across. At 8 to 12 m a test measures the rim or the forest.
*Limit.* The check uses a simulation that also set the track offsets. It is not a surveyed point.

**We did not build a NISAR elevation model.** The lidar is the reference the radar is placed on.
*Why.* A radar elevation model needs repeat-pass phase. The orbit's short baselines, fast phase loss under forest and water vapour would give metres of error. Lidar already resolves pits and pads to about 10 cm.

**Step 3. Score each track on its own.** Each site's contrast is measured on each track separately. The tracks are then combined per site, and each track is also reported alone.
*Why.* Each track has its own viewing direction, angle and calibration. Blending them would mix those differences into the result, and it hides a track that disagrees. Phase only works within a track.

**Step 4. Measure each site against its ring.** Take the feature's brightness minus a ring of ground around it. Pads use a 20 to 60 m ring and pits a 10 to 30 m ring.
*Why.* Brightness changes with slope, canopy and viewing angle by several dB, far more than a pit or pad could. The ring sits on the same hillside, under similar trees, seen from the same angle in the same image. Subtracting it cancels most of what is not the feature. It also cancels any calibration shift that moves the whole image at once.

**Step 5. Compare with control spots matched on canopy and slope.**
- For each feature, five control spots of the same shape are dropped 150 to 600 m away, on ground with no mapped well, pit, pad or road.
- Each control spot must match its feature on canopy cover (within 0.15) and mean lidar slope (within 5°).
- The excess is the feature's contrast minus the median of its control spots.

*Why control spots.* Any patch differs a little from its ring by chance. Control spots show how big that chance difference is.
*Why match on slope.* The first run matched on canopy only. A pad is a flat bench cut into a hill, and slope alone changes how bright the ground looks. Our early pad results could have come from that.
*Limit.* Only 469 of the 650 pads had five slope-matched control spots. The ones that dropped out are likely the steepest.

**Step 6. Test with a matched swap test.**
- Each feature and its five control spots are treated as interchangeable.
- We relabel them at random 5,000 times. That gives the spread chance alone produces, and a two-sided p-value.
- A bootstrap over sites gives the 95% interval.

*Why a swap test.* It keeps each feature paired with its own control spots. The first run pooled all tracks into one table and used a Fisher exact test, which treats every count as independent. They were not: one site appears on three tracks, and pad classes had different numbers of control spots. That made the first p-values overconfident.
*Stability check.* With only 5 control spots, a result can shift with which spots are drawn. We reran the brightness tests with 40 control spots per site. The pit and pad results held (section 6).

**Step 7. Divide out how brightly the terrain is lit (terrain flattening, Small 2011).**
- From the lidar we simulate, for each radar pixel, how much ground area the radar collects compared with flat ground. A slope facing the radar packs more ground into one pixel and comes back bright.
- Each image's amplitude is divided by the square root of that area factor. Pixels in radar shadow or layover are dropped (16% of the block).

*Why.* The 250 m background median used by the steel test removes only broad slopes. A cut bank beside a pad is small and steep and faces the radar, so it reads as a bright, steady target. Flattening tells a lit slope from steel. Steel on the flat floor of a pad would survive the correction.

**Step 8. Try two filters meant to separate steel from bright forest.**
- *HH/HV ratio.* A pixel passes only if it is bright after flattening and its HH/HV ratio is in the block's top 10% (above 8 to 9 dB). *Why:* a metal corner returns mostly the polarisation it was sent, while forest canopy mixes it and raises HV.
- *Sub-look coherence (Touzi et al., 1999).* We split each raw image's azimuth bandwidth into two halves, build an image from each half, place both on the lidar ground, and measure how well the two agree over all dates. *Why:* a single hard target reflects the same way across the whole aperture, so the halves agree. Ground and forest give independent speckle in each half, so they disagree. It works on single pixels and needs no long stack.
- We also built a composite score per pixel from flattened brightness, steadiness, the HH/HV ratio and HH-HV coherence over dates.

**Step 9. Check the pit result against hollows with no well.**
Pits might read brighter simply because they are dips that hold moisture. We searched the lidar for natural hollows of pit size and depth: floor at least 10 m², at least 40 m from any well and 20 m from any pit, pad or road. We found 90 and scored 89, with matched control spots, exactly as for pits.
*Why.* If hollows show the same contrast, the pit signal is about dips, not wells.

**Step 10. Invite review.** Two outside reviews and one adversarial review checked the work. The 8 to 12 m placement error, the 1.3 m datum error and the slope-matching gap all came out of review.
*Why.* Small radar contrasts are easy to fool yourself with.

## 5. Testing whether the beta dates could be used

NISAR's first images over the block, 11 dates from October 2025 to January 2026, came from NASA's early beta processing.
They were first excluded because they are not fully calibrated, and because every fall and winter date was beta while every summer date was not. A seasonal difference could then come from processing instead of season.
A comparison within one image (feature minus ring) cancels a calibration shift that is the same everywhere, so we tested whether the beta dates could still serve such relative comparisons. All of these runs use the `--beta` switch; none changes a result in section 6.

**Test 1. Is the beta error the same everywhere?** We paired each beta date with the same track a year later, within 5 days of the same calendar date. For each pair we measured the brightness step separately over open ground and forest, flat and steep ground, and the west and east of the block.
- The 2026 image reads brighter than its beta partner by HH +0.9 dB and HV +2.1 dB on average, and that step differs from pair to pair (standard deviation 0.6 dB in HH, 1.2 dB in HV). Comparing one season with another is ruled out.
- Open against forest is uniform (HH −0.05 dB, HV −0.02 dB).
- Track 162 tilts 0.3 to 0.7 dB from west to east in HV, and steep ground reads about 0.2 dB lower in HH. Over a 30 m ring the tilt is about 0.005 dB, so it would cancel.

**Test 2. Pit and pad contrasts with beta seasons added (NASA placement).** Pads read darker in every season. Pits read brighter only in beta HH (fall +0.23 dB), not on 2026 dates.

**Test 3. Steel screen with beta dates added (NASA placement).** Steady bright pixels fell from about 10,400 to about 200, and wells dropped to 0 to 0.3% hits.

**Test 4. Why steel failed: season or beta?** We compared only same-season pairs a year apart, so season cancels. At steady bright pixels found on the 2026 dates, the beta image read 5.5 to 7.7 dB dimmer. Taking the brightest beta pixel within 15 m instead matched the 2026 brightness to within 0.2 dB. The targets are there, about one pixel away. NASA's beta placement was off.

**Test 5. Beta placed on the lidar ground.** We ran our own geocoder on the beta raw windows. They needed shifts of 2 to 4.6 m in slant range. Afterwards every date sat within 0.3 m of its track.
- Steady targets still read 1 to 3 dB dimmer than a year later (track 90 1.0, track 162 1.3 to 2.0, track 26 3.1). That alone fails the steadiness cutoff, so the steel screen still finds nothing at wells.
- On this stack the 2026 dates reproduce section 6: pads −0.13 dB in fall, pits +0.19 dB in summer HV.
- Beta shows no pad signal (fall +0.04 dB, winter −0.04 dB). Pits read +0.31 dB brighter in beta fall HH and show nothing in winter.

**Decision.** The beta dates are not usable in their current form.
- Their brightness is off by 1 to 2 dB and the error changes by date.
- Even placed on the lidar, steady targets read 1 to 3 dB off, which breaks the steel screen.
- Their pad contrast disagrees with 2026.
- Every beta date is a year earlier and mostly winter, so ground change and processing cannot be told apart.

## 6. Results on the training block

### Pit and pad brightness

Excess: the median of each feature's brightness minus its ring, beyond the same measure at its control spots. Negative means darker. Swap test with 40 control spots per site.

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

- Across the first run, slope-matched control spots, terrain flattening and per-track scoring, pads in fall HH stay at −0.12 to −0.15 dB and pits in summer HV at +0.16 to +0.21 dB.
- Pits are slightly brighter than their control spots in summer HV. Fall shows no clear pit contrast.
- Pads are slightly darker than their control spots in fall, after leaf drop. Summer shows no pad contrast.
- Fall rests on 2 or 3 dates per track.

**Hollows.** The 89 hollows read +0.09 dB in summer HV (95% interval −0.29 to +0.41). That sits between zero and the pit value and includes both. With 89 hollows the test cannot tell whether the pit signal marks wells or any wet dip.

### Pad coherence

For each pair of back-to-back dates, a pad's coherence minus its ring, minus that pad's own median over pairs.
A pair is an event when the drop is one only 1% of control-spot pairs reach.

| Control spots | Pad pairs | Events | Expected from control spots | Swap p |
|---|---|---|---|---|
| Canopy only (first run) | 18,172 | 220 | 182 | 0.007 |
| Canopy and slope | 18,200 | 205 | 182 | 0.056 |

Pads lose coherence slightly more often than control spots, but with slope-matched controls the result is borderline. No dated well activity is available to explain it. Vegetation, traffic and weather are plausible.

### Steel at pads

Share of pads, and of their matched control spots, with a steady bright pixel within the pad plus 5 m.

| Screen | Pads | Control spots | Swap p |
|---|---|---|---|
| First run, pooled, canopy-matched (Fisher test) | 19.3% | 16.6% | 0.12 |
| Slope-matched, any track | 19.6% | 14.1% | 0.0009 |
| Plus terrain flattening, any track | 12.6% | 10.1% | 0.065 |
| Plus HH/HV filter, any track | 11.7% | 9.6% | 0.096 |
| Sub-look coherence score | AUC 0.505 | | 0.26 |
| Composite score | AUC 0.48 | | 0.74 |

The two score rows are not hit rates. AUC is the chance that a pad scores higher than one of its control spots; 0.5 means the score cannot tell them apart.

By track, after flattening: track 26 6.4% vs 4.6% (p = 0.067), track 90 6.2% vs 3.5% (p = 0.007), track 162 1.9% vs 3.7% (p = 0.99).

- Matching on slope made pads look better at first: 19.6% of pads had a steady bright pixel within 5 m, against 14.1% of their control spots. Once the lit hillsides were divided out, that fell to 12.6% against 10.1%. The pads' lead shrank from 5.5 to 2.5 percentage points. Most of what looked like steel was the lit cut bank beside the pad.
- The residual is borderline. It could be cut-bank brightening the correction missed, or a few pads with hardware.
- Tracks 90 and 162 look in the same direction, yet only 162, the most oblique, reverses. That points to an incidence-angle or canopy-path effect rather than steel on the surface.
- Neither filter separated pads from control spots. Twenty tests were run; only the raw slope-matched any-track result passes a Bonferroni correction, and flattening removes it.

### Steel at DEP well points (uninformative)

| Rule | Value | Source |
|---|---|---|
| Steadiness (spread over mean of brightness) | under 0.25 | Ferretti, Prati and Rocca 2001. Pure speckle sits near 0.52 |
| Brightness above the 250 m median | at least 3 robust SD per track | The usual outlier rule. 1 SD is 2.2 to 2.4 dB, so 6.5 to 7.2 dB |
| Hit radius | 6 m | 3.5 m pixel half-diagonal plus 2.5 m placement |

*Why 3 SD.* Brightness above the 250 m median is centred on 0 dB. Three robust SD leaves about 0.13% of pixels by chance under a normal curve. A fixed 6 dB had no recorded reason.
*Why 6 m.* That is what the radar side can deliver. Error in DEP well coordinates is not included because it cannot be measured here.

| Well group | Wells | Hit, any track | Control spots | p |
|---|---|---|---|---|
| Active | 618 | 1.5% | 1.6% | 0.86 |
| Plugged | 271 | 0.4% | 1.4% | 0.23 |
| Abandoned | 173 | 1.7% | 0.7% | 0.18 |

**This test is uninformative, not negative.** Wells sit at chance, but only 25% of DEP points fall inside a drawn pad and the median point is 36 m from the pad edge, far outside the 6 m radius. The circle around a DEP point mostly lands on forest beside the well, so this test cannot show whether wellhead steel is there. The tests on drawn pads are the ones that count.
*Limit.* The steadiness cutoff was designed for about 30 dates. The block has 8 to 12 per track.

**A check with a known answer.** A building marked at 41.502787, −79.519712 has a steady bright pixel 2.5 m away on track 162. A building is far bigger than a wellhead, so this does not show the test would catch small steel.

### Pool pits

A pool pit has at least half its floor flat with weak lidar returns, set before looking at the radar. 23 of 500 pits qualify.
No measure separates pool pits from other pits (all p above 0.19). With 23 pool pits, a difference of a few tenths of a dB cannot be told from chance. The lidar is from 2019, so a pool then may not be a pool now.

### Motion

| Test | Result |
|---|---|
| Pit interferograms, 28 pairs | Pit motion against ring −0.24 mm HH (95% interval −0.43 to −0.02). A single pair's noise is about 5.6 mm. |
| Slope motion, tracks 90 and 162 | Agreement r = 0.33 (0.20 to 0.45) across all slopes. Track 162 is coherent over only 39% of the block. |

A pit would have to move far more than a millimetre to stand out from 5 to 7 mm of noise per pair.

## 7. What it adds up to

- NISAR does not see well hardware at the drawn pads on the training block. The test at DEP well points could not tell, because the points sit too far from the wells.
- What first looked like steel at pads was mostly the lit faces of the hills they are cut into.
- Two signals persist under every control we tried: pads read darker in fall, and pits read brighter in summer HV.
- Whether the pit signal belongs to wells or to any wet dip is still open.

## 8. Mistakes we caught

- Early pad and pit scores were inflated. Control spots differed from targets in more than location, first in canopy, then in slope.
- NASA's placement was 8 to 12 m off. Fixing it removed an early pad darkening and an abandoned-well lead.
- A 1.3 m datum mismatch remained after our own placement. Review caught it.
- The first steel test pooled tracks and used a Fisher test whose counts were not independent. The swap test replaced it.
- Two statistics were not true window moments. The fix moved the headline by 0.005 dB or less.
- A fall pit contrast of +0.25 dB came from beta dates. It does not repeat on 2026 dates.
- The hit radius of 15 m dated from before lidar placement. It is now 6 m.
- The download searched only the beta and provisional collections and missed late October and November. Both downloaders now search the standard collection.

## 9. Limitations

- 8 to 12 usable dates per track, and 2 or 3 fall dates. Persistent-scatterer screening usually uses 20 to 30.
- Placement is not checked against a surveyed point.
- Only 469 of 650 pads had five slope-matched control spots.
- NISAR collects no VV polarisation over North America, and a vertical casing couples weakly to HH.
- L-band phase can lose stability under leaves within 12 days.
- The 2019 lidar may not show the ground as it is now.
- Nothing has been checked against hardware on the ground. We can say pads and pits differ from chance, but we cannot point to a pad and say it has a pumpjack on it.

## 10. What we need, and next steps

| Step | Why |
|---|---|
| Keep collecting NISAR dates on all three tracks | 8 to 12 dates per track and 2 or 3 fall dates are too few. The steel screen was built for 20 to 30, persistent-scatterer step 2 needs about 20 on one track, and a snow-free winter would add the missing leaf-off season. Each 12-day pass adds a date per track at no cost |
| Pads labelled with and without hardware from leaf-off aerial imagery | Tests a steel detector against a known answer |
| A second lidar block with more natural hollows | Settles whether the pit signal is about wells or dips |
| A corner reflector or surveyed point on the block | Placement is checked only against a lidar-simulated radar image; buildings cannot do it here, because almost none sit inside the lidar and those that do are small and among trees |
| Dry fall dates in 2027 | Separates season from wet ground in the pad darkening |
| Possible: a Sentinel-1 cross-check at pits | A real ground marker should show on an independent radar |

## 11. Withdrawn from earlier versions

These used dates before June 2026 or areas outside the training block, so they are not findings.
- The fall HH pit contrast (+0.25 dB) and its interval.
- Winter pad brightness and winter coherence.
- The 8 wet and 5 dry reference pits.
- The 346-band PCA. The bands were built on all dates.
- Results from the 613590 block, Warren and McKean.
- The Sentinel-1 cross-check. It used dates from 2017 to 2026.

## 12. Glossary

- **HH, HV.** Transmit and receive polarisations. HV responds to canopy volume.
- **Speckle.** Grainy noise from many small reflectors inside one pixel.
- **Coherence.** How similar the signal is between two dates. High means a stable surface.
- **Control spot.** A spot of the same shape as the feature, 150 to 600 m away, matched on canopy and slope. A comparison, not training data. Code calls it a decoy.
- **Excess.** Feature-minus-ring contrast, minus the same for control spots.
- **Steadiness.** Spread of a pixel's brightness over dates divided by its mean.
- **Robust SD.** 1.4826 × the median absolute deviation. It equals the standard deviation for a normal curve and ignores a few extreme pixels.
- **Terrain flattening.** Dividing out how much ground each pixel collects, so lit slopes stop looking bright.
- **Sub-look.** An image made from part of the radar bandwidth.
- **Beta.** NASA's early processing, October 2025 to January 2026.

## 13. Where to find the evidence

| Need | File |
|---|---|
| Date rule and `--beta` switch | `nisar/code/_nisar_area.py` |
| Placement | `nisar/code/s1_build/_nisar_regeocode_lidar_9t.py`, `nisar/results/9t/nisar_lidar_sim_match_summary_coregabs_k010_9t.json` |
| Pit and pad brightness, matched and 40-control | `nisar/results/9t/v2/nisar_gslc_stack_pad_pit_vs_decoy_summary_by_season_matched_9t_slc_5m.csv`, `..._swap40_9t_slc_5m.csv` |
| Hollows | `nisar/results/9t/v2/nisar_gslc_stack_pad_pit_vs_decoy_summary_by_season_hollows_floor10_matched_9t_slc_5m.csv` |
| Pad coherence | `nisar/results/9t/v2/nisar_pad_change_matched_summary_9t_slc.json` |
| Steel at pads, flattening, filters | `nisar/code/s5_eval/_nisar_steel_pads_v2_9t.py`, `nisar/results/9t/v2/nisar_steel_pads_v2_tests_9t_slc.csv` |
| Terrain flattening test | `nisar/code/s5_eval/_nisar_flatten_gain_test_9t.py` |
| Sub-look coherence | `nisar/code/s7_analysis/_nisar_sublook_9t.py`, `nisar/results/9t/v2/nisar_sublook_summary_9t.json` |
| Steel at wells | `nisar/code/s5_eval/_nisar_steel_9t.py`, `nisar/results/9t/nisar_steel_summary_9t_slc.json` |
| Beta tests | `nisar/code/s7_analysis/_nisar_beta_gate_9t.py`, `_nisar_beta_year_pairs_9t.py`; `nisar/results/9t/*_beta*` |
| Pool pits | `nisar/results/9t/nisar_pit_pool_radar_9t.csv` |
| Motion | `nisar/results/9t/nisar_gslc_interferogram_pits_vs_decoys_win3_9t_slc_5m_summary.json`, `nisar/results/9t/nisar_slope_motion_summary_9t_slc.json` |
| Citations | `literature/CITATIONS.md` (Ferretti et al. 2001; Small 2011; Touzi et al. 1999) |
| Run log | `docs/analysis_log.md` |
