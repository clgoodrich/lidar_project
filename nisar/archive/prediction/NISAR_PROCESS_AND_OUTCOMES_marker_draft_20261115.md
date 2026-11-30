# The NISAR work in plain language

Written 2026-11-15, revised the same day. This is the one document to read if you want the whole story.
It adds no new analysis. Every number comes from the files listed at the end.

## 1. Objective and short version

**Objective.** At known sites, determine whether NISAR shows a repeatable marker associated with a well pad, pit or surface equipment.
We compare the mapped feature with its immediate surroundings and with nearby non-well locations.
The outcome is the strength and consistency of a measured contrast at those sites.
Prediction, candidate ranking and discovery are outside the present scope.

**Short version.**
- We found two small leads and several markers that did not hold up.
- The strongest lead is a small brightness contrast at 506 mapped pits. It is not yet tied to well sites in particular.
- A second, weaker lead is slightly more loss of signal stability at pads between passes.
- Pad brightness, steel, water and motion gave no marker.
- A Sentinel-1 C-band cross-check found no pit signal in coherence, motion or steady bright targets.
- NISAR did see a building clearly, so the measurement works on real structures.
- Earlier work also built classifiers to rank candidates. That work is archived (section 10) because it is outside the objective.

## 2. The markers we examined

| Potential marker | What was measured | Reading |
|---|---|---|
| **Pit backscatter** | Across 506 mapped pit rims, the pit-to-ring contrast exceeded the decoy-to-ring contrast by **0.25 dB in fall HH** (swap test p = 0.0002) and **0.19 dB in summer HV** (p = 0.0002). | **Strongest lead.** In fall the pits were slightly darker than their rings (-0.12 dB), but decoys were darker still (-0.39 dB). In summer HV pits were slightly brighter than their rings (+0.07 dB) and decoys were darker (-0.12 dB). So most of the excess is the decoys being dark, not the pits standing out. The direct summer-minus-fall change was not conclusive in either polarisation. |
| **Pad coherence loss** | Across 649 known pads, the corrected stack recorded **169 snow-free coherence-loss events against 136.4 expected** from decoys. The excess was **0.24 percentage points** per pad-pair observation (swap test p = 0.001). | **Secondary lead.** Returns became less stable between passes slightly more often at pads. No dated well activity explains the events. Vegetation disturbance, traffic and weather are plausible. Winter shows no excess (13 against 13.1). |
| **Pad brightness** | Across 650 pads the fall and summer HH contrasts relative to decoys were within 0.01 dB of zero. Winter HH showed -0.086 dB (p = 0.0016). | No persistent dark pad signature. The winter value is exploratory, because snow, ground state and processing level varied across the stack. |
| **Water, steel or motion** | Radar brightness overlapped across 8 wet-reference and 5 dry-reference pits. At Warren 3.9% of 684 well coordinates had a steady bright target nearby, against 5.2% of random locations. The corrected slope analysis flagged 0 of 15 coherent wells. | No confirmed marker. Water labels predated the radar. Equipment locations were uncertain. The motion test had no independently measured displacement. Under canopy at Warren, wells were less likely than random to have a steady target (2.2% against 5.3%, uncorrected p = 0.006). |

The table follows a summary from an outside check (Codex), which you pasted on 2026-11-15.
I re-read the pit, pad brightness and pad coherence numbers against `nisar/results/9t/` and they match. I did not re-check the 8 wet, 5 dry and 15 well counts.

**Limits that apply to every row**
- The decoys in these tests were the same shape as the feature, moved 150 to 600 m onto background. They were not matched to the feature's canopy cover, slope or road access. Part of the pit excess may come from that mismatch.
- The pit contrast is small. The 95% interval for fall HH runs from 0.10 to 0.43 dB.
- The data are beta and provisional, with calibration offsets between tracks.
- Position is inferred from lidar and not independently surveyed (section 4).

## 3. The data

| Item | What we used |
|---|---|
| Satellite | NISAR L-band, HH and HV polarisation, 5 m grid |
| Dates | 2025-10-28 to 2026-10-14 |
| Tracks | 26 (descending), 90 and 162 (ascending) |
| Main area | Tile 9t, Venango County, 4.5 km square |
| Second area | Tile 613590, used for the Sentinel-1 cross-check and the archived held-out test |
| Extra areas | Warren and McKean, for early checks |
| Truth | Pit and pad outlines you drew from lidar, and Pennsylvania DEP well records |
| Cross-check | Sentinel-1 C-band (5.5 cm), from NASA's OPERA archive |

Three facts about the data shape everything below.

- Some dates are beta (not fully calibrated) and some are provisional. Season and processing level are tangled.
- No scenes were released from 2026-01-20 to 2026-06-20.
- NASA plans validated reprocessing of the older dates in 2027.

## 4. The process, step by step

**Step 1. Get the data.** We cut small windows from huge NASA files with range reads. Each window was about 9 MB from a file of 22.6 GB.

**Step 2. Fix the position.** We inferred that NASA's product sat about 8 to 12 m off the lidar. That is about two radar pixels, which matters for a pit.
We never checked this against a surveyed point. Four things point to a real error.
- The shift points away from the satellite on all three tracks.
- All three geometries give the same height error, 8 to 10 m.
- The shift grows with canopy height (correlation 0.55 to 0.62).
- Our fix matched the predicted shift (correlation 0.82 to 0.90).

The cause is the elevation model NASA used. It sits partway up the canopy in forest.
We wrote our own geocoder, swapped in lidar heights, and solved the leftover shifts for each date and track.
We also tested where the radar echo sits. We put it at 0, 10, 25 and 50% of canopy height above the ground.
The best fit was 10%, about 1 to 2 m above the ground, not at the canopy top. A canopy-top surface fit worse.
After this, 46 of 48 blocks on 9t agreed with a lidar simulation to within 2.5 m. That used the 10% echo height. With bare earth it was 40 of 48. On 613590 it was 31 of 48.
This is agreement with a simulation that also set the track offsets. It is not an independent check of position.
The independent test, steady bright points at wells, found no clear peak.

**Step 3. Handle the three tracks.** A track is a fixed, repeating orbit path with its own viewing direction and angle.
Tracks 90 and 162 are ascending and track 26 is descending. Each has its own dates (14, 11 and 8 usable).
We placed all three on the same lidar grid and computed every measurement per track. We never merged them into one image.
Section 4a explains why.

**Step 4. Make the measurements.** We computed 346 radar bands for each site. Section 5 shows where they come from.
We also tried four speckle filters. Speckle is the grainy noise in radar images.

**Step 5. Compare each marker with its ring and its decoys.** This is the core of the work.
- A pit or pad is compared with a ring of ground around it. The ring is 10 to 30 m out for pits and 20 to 60 m out for pads, kept clear of other features and roads.
- Radar brightness is right-skewed, and a pit covers only about 8 pixels. That alone makes a pit look darker than its large ring.
- So each feature gets 5 decoys. A decoy is the same shape, moved 150 to 600 m onto background, with its own ring built the same way.
- The excess is the feature-minus-ring difference, minus the median decoy-minus-ring difference. Only the excess is evidence.
- A swap test and a Wilcoxon test give the p-values. Intervals come from bootstrapping the features.
- Our first trial had no decoys. It showed pits 2.4 dB darker than rings, and the same run showed open and closed canopy with identical change. Those cannot both be true. The effect was feature size.

**Step 6. Invite review.** Two outside reviews and one adversarial review checked the work. They found real mistakes. We fixed them and reran the tests. Section 8 lists them.

**Step 7. Cross-check with a second radar.** We repeated the main ideas with Sentinel-1 C-band, using your pit outlines. Section 7 covers it.

## 4a. Amplitude, phase and the three tracks

**Amplitude** is how bright each pixel is, in dB, for HH and HV.
Most of the bands come from it. Brightness, texture, dual-pol ratios, seasonal trend, bright and dark outliers and terrain-flattened brightness are all amplitude.
Every pad and pit score rests mainly on amplitude.

**Phase** was used in three places, and all three came out null or weak.
- Interferograms at pits. One date times the conjugate of the next date on the same track. Phase noise was about 7.5 mm per pit per pair, so any motion would need to exceed about 15 mm in 12 days.
- Coherence, which is how stable the signal is between dates. It fed the pad-change test and the coherence bands.
- The line-of-sight motion and height-residual bands. The Sentinel-1 interferograms used phase the same way.

We never ran persistent scatterer interferometry or a time-series deformation fit on NISAR. There are too few dates, and the data are beta or provisional.

**Why the tracks cannot be merged**
- Brightness depends on viewing direction. A slope facing the satellite is bright and the same slope seen from the other side is dark. Averaging blends two different measurements.
- Calibration differs by track. Per-track HV summer-versus-fall offsets range from +1.9 to +4.2 dB, which points to calibration and not season. An average would build that error in.
- Phase only works within a track. Interferometry subtracts two images taken from the same position. A different track has a different line of sight, so there is no valid subtraction.
- Dates do not line up between tracks. Seasonal change is measured inside one track, where terrain and angle cancel.

**What the tracks gave us**
- More dates. 33 in total, against at most 14 on one track.
- Cross-checks. A bright spot seen on all three tracks is not noise. The building at point 5 was one.

**What the tracks did to the data**
- Combining tracks was tested once, in archived scoring work on 9t pads. Ascending tracks alone scored 0.828, all tracks 0.815 and the descending track alone 0.667. We know of no test showing three tracks beat one.
- Each track is thin. Every feature rests on 8 to 14 dates, so each is noisy.
- Season and track are tangled. Beta dates (Oct 2025 to Jan 2026) and provisional dates (Jun to Oct 2026) fall unevenly across tracks. Track 90 has no clean leaf-off date. A comparison across seasons can mix in geometry and calibration.
- Cross-track contrasts rest on one descending track. We cannot tell a real direction effect from track 26's own calibration.
- Motion is measured along one line of sight only. A real change in another direction would be partly invisible.

## 5. Where the band count comes from, and what PCA says

**The count is arithmetic.** We wrote 13 scripts, each producing a handful of measures, and ran most of them once for each of the three tracks.
Seven dual-pol measures times three tracks gives 21 bands. Five texture measures times three gives 15. And so on.

| Product | Bands | Product | Bands |
|---|---|---|---|
| Amplitude statistics | 32 | Line-of-sight motion | 12 |
| Amplitude trend and season | 42 | Rain and freeze | 22 |
| Coherence | 43 | Spatial | 63 |
| Dual-pol | 21 | Sub-aperture | 15 |
| Events | 15 | Temporal | 43 |
| Geometry | 14 | Texture | 15 |
| Height residual | 9 | | |

These sum to 346. The scorer also holds 3 lidar controls and 2 road-context bands, which makes 351 scored.
Road context is circular and is excluded from every NISAR set.

**The 32 amplitude statistics.** The list was built from one hypothesis, that a pad is unnaturally flat.
So we took brightness (mean HH, mean HV, HV minus HH), its spread over dates, amplitude dispersion, and HH coherence at three date gaps with its decay.
That is 10 measures per track, 30 in all, plus 2 brightness differences between tracks.
Nothing says 32 is the right number. It is where the list ended. We never swept the number of bands.
The list is short because the data are small. There are about 33 dates, a pad or pit covers 4 to 9 pixels, and there are about 600 pads. Thousands of bands would be mostly noise.

**Does the count matter?** The marker contrasts in section 2 are single measurements, not combinations of bands, so they do not depend on the count.
A sweep over how many bands feed a classifier was run and is archived with the other prediction work (section 10).
The fixed list is a menu of measurements. It is not an optimised set.

**PCA (2026-11-15).** Principal component analysis finds the independent directions in a set of measurements.
We ran it on 60,000 random pixels of tile 9t. We used the 337 bands the scorer keeps, minus 3 that never varied. Each band was clipped at its 1st and 99th percentiles and standardised.
- The first component holds only 6.9% of the variance. The first five hold 22%.
- 26 components cover half the variance. 87 cover 80%, 127 cover 90%, 158 cover 95% and 212 cover 99%.
- A common summary, the participation ratio, gives an effective dimension of about 56.
- Each track alone needs 42 to 44 components for 90% of its roughly 100 to 110 bands.

So the bands are redundant, but not as redundant as we expected. About a third to a half of them carry something not already in the others, so there are roughly 100 to 130 real directions.
The main axes are physical. Component 1 is overall brightness across all tracks, including the ascending-minus-descending difference.
Component 2 is local texture on the two ascending tracks, mostly the spatial group (45% of its weight).
Component 3 is brightness on track 26 alone, which shows how much a single track's own level matters.
Events, rain and freeze, height residual and sub-aperture carry almost no weight in the first five components.

Limits. The sample is tile-wide, so forest dominates. It was not taken at pad or pit pixels. PCA finds variance, not whether a band marks a well site.
Files are in `nisar/results/9t/nisar_feat_pca_*_9t_slc.*` and `nisar/results/9t/figures/nisar_feat_pca_9t_slc.png`. The script is `nisar/code/s5_eval/_nisar_feat_pca_9t.py`.

## 6. What each marker idea showed

| Idea | Result | How we know |
|---|---|---|
| Steel is bright | No | Wells were no more likely than random ground to hold a steady bright spot (Warren 3.9% against 5.2%). The spots that repeat across tracks are buildings, bridges and graded yards. |
| A pad is a scar | No | A 0.3 dB darkening seen early vanished after the position fix. Corrected fall and summer pad contrasts are within 0.01 dB of zero. |
| Pits change with season | A lead | Pit excess of +0.25 dB HH in fall and +0.19 dB HV in summer. Between-season change tests were not conclusive. Speckle filtering shrinks the contrasts. |
| Pads lose stability | A weaker lead | 169 events against 136.4 expected. |
| Old wells move | No | Pit coherence excess +0.0001. None of 282 wells flagged for slope motion held up. |
| Wet pits are dark | No | Wet and dry overlap fully (+1.58 against +1.74 dB). Lidar intensity separated all 13 labelled pits. |

What the radar responds to. HV follows optical greenness far more than lidar canopy height (R squared 0.52 against 0.04).
In closed forest most raw HV is terrain lighting. Adding simulated terrain gain lifts the explained share from 0.07 to 0.57.
We did not split ground from canopy returns, so we cannot say where the energy comes from.

## 7. The Sentinel-1 cross-check (November 2026)

We asked whether a shorter wavelength (C-band) and a long record (2017 to 2026) would show what NISAR could not.
We used OPERA Sentinel-1 products, which are already aligned for interferometry.
Tests used your annotated pits, not DEP wells, because the pits are where the disturbance is.

| Test | Result |
|---|---|
| Interferograms of pits, Oct-Nov 2025, April 2025 and 2026, every April 2017 to 2026 | No pit signal. April 2025 on 9t showed -1.18 mm (p 0.003). It did not return in other years. Pooled over years it was -0.06 mm (range -0.31 to +0.12). |
| Coherence at pits against decoys | A small +0.011 on 9t. It traces to how decoys were drawn and to open ground. Pits under closed canopy match their own ring. 613590 shows none. |
| Small-metal bright-spot detector (CFAR) at wells | Wells hit 0.26% against 0.44% for random ground. |
| Same detector at 666 annotated pits | Pits 0.15% against decoys 0.60% at a 1 in a million false alarm level. |
| Steadiest pixel at pits | Same as decoys (0.385 against 0.380 in April). Only 9 pixels in the window passed the steady test. None were at wells. |
| X-band (finer, 3 cm) | None free over our areas. The nearest Umbra scenes are about 86 km away near North East, Pennsylvania. |

Bright pixels near pits mean rough or open disturbed ground. They do not mean steel.

Deformation by persistent scatterer interferometry is not feasible on NISAR until the 2027 reprocessing.
It is feasible on Sentinel-1 through NASA's displacement products. We expect a null at Venango, where the ground is stable.

## 8. Mistakes we caught

We list these because they changed the answer.
- Early pad and pit contrasts were inflated by feature size. Decoys fixed it.
- Early comparisons used decoys that differed from the features in more than location.
- We guessed the radar "follows the terrain", then that it "looks like trees". Neither held up.
- We read a ground-elevation effect in closed forest as stand type. The audit showed it was terrain lighting.
- In the optical test we masked thin cirrus, which removed most of September. We then subtracted a reflectance offset these scenes do not use. Both were fixed.
- The first Sentinel-1 interferogram counted pixels outside the burst as zero motion. Dropping them fixed it.
- The first bright-spot run put most hits on river banks. A water mask fixed it.
- A bad granule (2026-09-08, track 26) sat in the default stack. It was dropped everywhere.

An adversarial review on 2026-11-09 found ten problems and we fixed most on the same day.
Three remain. The dedupe comparison did not hold folds fixed. The wet and dry CSV generator is not in the repo. Position is not independently confirmed.

## 9. A check with a known answer

On 2026-11-13 you picked a spot (41.502787, -79.519712) and later told us it was a building.
We had read it as a graded yard, so this is a fair test of the radar.

- NISAR showed three pixels bright on all three tracks. The strongest was 17.7 dB above its surroundings. Its steadiness score was 0.09, well under the 0.25 steady cutoff.
- Sentinel-1 showed a bright streak just south-south-east of the point.
No pit or well site has come near that.
So the steady-bright-target test does fire on a real structure. A null at pits is about the pits.
A building is far bigger than a wellhead, so this does not show the test would catch small steel.

## 10. What this does and does not tell us, and what was archived

It tells us
- NISAR shows at most small, hard-to-attribute contrasts at pits and pads.
- A persistent dark pad signature is not supported.
- Steel, water and motion are not confirmed markers in these data.

It does not tell us
- That the pit contrast belongs to well sites. Non-well depressions have not been compared.
- Anything about the validated products. Those arrive in 2027.
- Anything about wells changed since 2019. The outlines come from lidar.

**Archived on 2026-11-15.** Earlier work built classifiers to rank candidates against decoys, scored them by AUC, set a +0.05 pass mark and swept the number of bands.
That is prediction, which is outside the present objective. We moved 17 scripts and 98 result files, 115 files in all, into `nisar/archive/prediction/`.
The full earlier version of this document is `nisar/archive/prediction/NISAR_PROCESS_AND_OUTCOMES_prediction_version_20261115.md`.
Nothing was deleted. The moves are logged in `docs/MOVES.csv` under the phase `nisar_prediction_archive` and can be reversed.
The per-band screening, feature rasters and sample tables stayed in place because they measure contrasts at known sites.
Headline from the archived work, for the record. The held-out pit test gave a gain of -0.017 over lidar alone (95% interval -0.055 to +0.020), and no component count changed that.

## 11. Next step

The pit contrast is the thing to test next.
- Rerun the pit and pad contrasts with decoys matched on canopy cover, slope and road access. This is a desk step.
- Compare pits with non-well depressions of similar vegetation and terrain. If they show the same contrast, the marker describes depressions in general. If it concentrates at well-associated pits, it is a well-site marker.
- In the field, record surveyed interior and rim positions, standing water and ground cover near a same-track radar date.
- Test whether the contrast stays centred on the pit, weakens when the footprint is shifted off it, and recurs across independent well-site complexes.
- A surveyed point such as a corner reflector would settle the position question.

Other open items. Validated reprocessing of older dates (2027). The unreleased spring 2026 scenes. A fine X-band scene from a paid archive.

## 12. Where to find the evidence

| Need | File |
|---|---|
| Start page | `nisar/README.md` |
| Full findings and tables | `nisar/docs/NISAR_FINDINGS.md` |
| How each number was made | `nisar/docs/NISAR_METHODS.md` |
| One page status | `nisar/writeup/nisar_project_status_brief.md` |
| One write-up per experiment | `nisar/docs/iterations/` |
| Seasonal pit and pad contrasts | `nisar/results/9t/nisar_gslc_stack_pad_pit_vs_decoy_summary_by_season_swap40_9t_slc_5m.csv` |
| Pad coherence events | `nisar/results/9t/nisar_pad_change_summary_9t_slc.json` |
| Wet and dry pits | `nisar/results/9t/nisar_pit_wet_dry_db_9t.csv` |
| Warren bright targets | `nisar/results/warren/nisar_bright_targets_summary_warren.json` |
| Slope motion | `nisar/results/9t/nisar_slope_motion_summary_9t_slc.json` |
| Independent review | `nisar/reviews/nisar_adversarial_20261109/REPORT.md` |
| Sentinel-1 write-ups | `nisar/sentinel1/docs/s1_ifg_pits_9t.md` and `nisar/sentinel1/docs/s1_metal_cfar_9t.md` |
| Site figures | `nisar/sentinel1/results/9t/sites/` |
| Archived prediction work | `nisar/archive/prediction/` |
| Scripts | `nisar/code/` and `nisar/sentinel1/code/` |

Glossary.

- **L-band, C-band, X-band.** Radar wavelengths of about 24 cm, 5.5 cm and 3 cm. Longer waves pass through leaves more easily.
- **HH, HV.** Transmit and receive polarisations. HV is cross-polarised and responds to volume scattering such as canopy.
- **Speckle.** Grainy noise from many small reflectors inside one pixel.
- **Coherence.** How similar the signal is between two dates. High means a stable surface.
- **Decoy.** A comparison spot of the same shape, placed on background away from any pad, pit or road.
- **CFAR.** A bright-spot detector that sets its threshold from the local background.
- **Steadiness (D_A).** Spread of a pixel's brightness over dates divided by its mean. Under 0.25 is steady. Pure speckle is about 0.53.
- **Excess.** A feature's contrast with its ring, minus the typical contrast of its decoys with their own rings. Only the excess counts as evidence.
- **Swap test.** Randomly swap the feature and decoy labels many times to see how often chance alone gives an excess this large.
- **Ring.** A band of ground around a pit or pad (10 to 30 m for pits, 20 to 60 m for pads).
