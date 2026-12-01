# Talk notes: NISAR at known well sites, 1 December 2026

Speaker notes for `nisar/writeup/nisar_final_talk_slides_9t.pptx`, sorted by slide.
Source: `nisar/docs/NISAR_PROCESS_AND_OUTCOMES.md`, `nisar/docs/NISAR_FINDINGS.md`, `nisar/docs/NISAR_METHODS.md`.
Target 7:30. Be at slide 7 by about 4:15.

Each slide has:
- **Say**: the points to make, in order.
- **Numbers**: the ones to have ready.
- **If asked**: likely questions and short answers.

---

## Slide 1. Title (0:15)

**Say**
- NISAR L-band radar at known oil and gas well sites in Venango County.
- The question is whether radar adds anything to our lidar map of pits and pads.

---

## Slide 2. Question, site and expected signal (0:55)

**Say**
- We test at known sites first. A marker that does not show where we know a well sits cannot help find unknown ones.
- The site is our training block: nine lidar tiles, 4.5 km square, near 41.50° N, 79.54° W. It is forest, steep valleys and about 150 years of drilling.
- Lidar finds pits and pads under the canopy, but it is flown once, in 2019. NISAR comes back every 12 days for free.
- L-band is a 24 cm wave. It passes through leaves better than shorter radar.
- Expected sizes set the design:
  - pits and pads 0.1 to 0.5 dB, so hundreds of sites must be pooled;
  - steel 6.5 to 7.2 dB above its surroundings and steady;
  - motion over 12 mm in 12 days to beat 5 to 7 mm of noise per pair.
- **Point to the figure: this is our SAR product, the bonus item.** HV backscatter, track 162, 8 summer dates, which we re-placed on the lidar ground and averaged. The valleys match the lidar. Terrain lighting dominates, and speckle hides anything under tens of metres.

**Numbers**
- 650 pads and 506 pits drawn by hand; 1,068 DEP wells.
- U-Nets: 90% of pits, 77% of pads at 10 false alarms per km².
- Only 25% of DEP points fall inside a drawn pad.

**If asked**
- *Why not just use DEP points?* They sit a median 36 m from the drawn pad. Active wells are a median 29 m off.
- *Why known sites, not prediction?* We tried prediction in October. The scores came from location and optimistic cross-validation, so it was archived.

---

## Slide 3. Data (0:55)

**Say**
- All three NISAR tracks over the block. We did not choose among them.
- Both look directions, because a slope bright from one side is dark from the other.
- Two ascending tracks differ by 8° of incidence. The steeper one passes more canopy.
- GSLC images for analysis; RSLC images to redo the placement on lidar.
- Dates from 1 June 2026 only. The rule is in code.
- The processor changed on 23 October. The step is the same over forest and open ground, so it cancels against the ring.
- Beta dates left out: brightness off 1 to 3 dB, changing by date, even after placing them on lidar.
- Check data: lidar, DEP wells, NOAA rain, NAIP photos.

**Numbers**
- Tracks 26 (descending, 41°, 8 dates), 90 (ascending, 39°, 12), 162 (ascending, 47°, 12). 32 dates, 20 June to 16 November.
- Fall: 2 or 3 dates per track.
- Processor step −0.27 to −0.38 dB.
- Beta-to-2026 step: HH +0.9 dB (SD 0.6), HV +2.1 dB (SD 1.2).

**If asked**
- *Why no spring 2026?* Not released. ASF holds February to May for reprocessing in 2027.
- *Which two dates dropped?* 22 July (no valid pixels) and 8 September (matches no other date), both track 26.
- *Why the season windows?* Leaves drop in late October. Early October is half-leafed, so it is in neither. Windows were fixed before any test.

---

## Slide 4. Placement (0:50)

**Say**
- NASA's images sat 8 to 12 m off the lidar, always away from the satellite, worse under taller trees.
- That is what an elevation model partway up the canopy does to a side-looking radar.
- A pit is a few 5 m pixels wide. At that error we measure the rim or the forest.
- We wrote our own geocoder. With NASA's heights it reproduces NASA's image to 0.02 pixel. Then we gave it the lidar ground.
- A review caught a 1.3 m datum shift, now removed.
- Canopy: trees add little brightness, and leaf change does not follow canopy. L-band reaches the ground, but trunks dilute small contrasts.

**Numbers**
- 46 of 48 blocks within 2.5 m (half a pixel). Median 1.0 to 1.4 m.
- Range offsets 2 to 4 m match dry-air delay to 0.7 m RMS.
- Canopy AUC 0.50 to 0.56; summer-to-fall HV change AUC 0.48 to 0.52.

**If asked**
- *Is placement independently checked?* No. The check uses the same lidar simulation. No surveyed point exists. A corner reflector is a next step.
- *Why not buildings?* Almost none sit inside the lidar, and those that do are small and among trees. One building passes: a steady pixel 2.5 m away.
- *Why no radar elevation model?* Short baselines and fast phase loss under forest would give metres of error. Lidar is about 10 cm.

---

## Slide 5. Processing (0:50)

**Say**
- One step per line, with the tool and the one choice that matters.
- Biggest choice: step 2, lidar ground instead of NASA's elevation model.
- Steps 5 and 6 changed the steel result: slope-matched control spots, and dividing out terrain lighting.
- Step 9 keeps each feature paired with its own controls. For season effects, the date is the sample, not the site.

**Numbers**
- About 40 MB per polarisation per date, from 22.6 GB files. Under 2 GB in all.
- Control spots: 150 to 600 m away, canopy within 0.15, slope within 5°.
- Steadiness under 0.25 (Ferretti 2001); brightness 3 robust SD above the 250 m median.
- 16% of the block dropped as shadow or layover.

**If asked**
- *Why a swap test?* The first steel test pooled tracks into a Fisher test whose counts were not independent. The swap test keeps the pairing.
- *Why 3 robust SD?* The usual outlier rule. About 0.13% of pixels pass by chance. A fixed 6 dB had no reason.

---

## Slide 6. How each site is measured (0:50)

**Say**
- By eye the pad is lost in speckle. One site tells us nothing.
- Feature minus a ring of ground around it. That cancels slope, canopy and viewing angle.
- Then minus the same at matched control spots: 40 per site for brightness.
- Each test has a physical reason and a check:
  - pits against natural hollows;
  - pads against rain;
  - steel after removing terrain lighting;
  - motion against the sign flip creep must show.

**Numbers**
- Rings: pads 20 to 60 m, pits 10 to 30 m.
- 89 hollows; 23 pool pits; 28 pit interferogram pairs.

**If asked**
- *Why 40 controls?* With five, a result can shift with the draw. The pit and pad results held at 40.
- *Why does coherence use the 1% tail?* An event is a drop that only 1% of control-spot pairs reach.

---

## Slide 7. Results (1:00)

**Say**
- **Steel at DEP points: uninformative, not negative.** The points sit a median 36 m from their pads, far outside the 6 m circle.
- **Steel at drawn pads.** Slope matching first made pads look *stronger*. Dividing out terrain lighting cut the lead from 5.5 to 2.5 points. Most of what looked like steel was the lit cut bank beside the pad.
- **Coherence** fell to borderline once controls matched slope.
- **Two brightness signals hold.**
  - Pads darker in fall. Date by date, rain brightens them. On dry dates fall pads are still darker than summer. So about half wet ground, half leaf-off season.
  - Pits brighter in summer HV. Natural hollows sit between zero and the pit value, so the well link is not settled.
- Pool pits too few. Motion is moisture and atmosphere, not creep.

**Numbers**
- DEP active wells 1.5% vs 1.6% of controls.
- Pads 19.3 vs 16.6% (p 0.12) → slope-matched 19.6 vs 14.1% (p 0.0009) → flattened 12.6 vs 10.1% (p 0.065).
- Coherence 220 vs 182 (p 0.007) → 205 vs 182 (p 0.056).
- Pads fall HH −0.13 dB (−0.17 to −0.06). Dry 29 Sep to 4 Nov −0.29 dB on all 10 dates; rainy 7 Nov +0.41 dB. Rain Spearman +0.63. Dry fall vs dry summer p 0.0004.
- Pits summer HV +0.21 dB (+0.13 to +0.28). Hollows +0.09 dB (−0.29 to +0.41).
- Pits −0.24 mm vs 5.6 mm noise. Slopes r 0.33, same sign on every aspect.

**If asked**
- *Why did slope matching make steel look stronger?* Matched controls sit on hillsides too, but a pad's own cut bank is steeper and faces the radar.
- *Multiple testing?* About 20 steel tests. Only the raw slope-matched result passes Bonferroni, and flattening removes it.
- *Why is the pad darker in fall?* Bare trunks in the ring give strong trunk-ground double bounce in HH. A pad has no trunks.
- *Why might pits be brighter in HV?* Shrubs or rough edges around old pits, bounce between banks and trunks, or a wall facing the radar. A clean gap would lower HV.
- *Only 469 pads matched?* Of 650. The ones lost are likely the steepest.

---

## Slide 8. Checks (0:55)

**Say**
- **The rule:** a signal is rejected if it follows slope, rain, processor version, DEP error or a single track rather than the feature.
- Slope matching weakened coherence but raised raw steel. Flattening is what cut the steel lead.
- Tracks 90 and 162 look the same way, west, yet only 162 reverses. It is the most oblique, 47°. That points to geometry, not steel.
- Neither steel filter (HH/HV, sub-look) found anything at pads.
- Why small steel hides: a forest pixel holds about +6 dBsm of clutter. Clearing the rule needs +13 to +16 dBsm, a tank or building. HH couples weakly to a vertical pipe, and there is no VV.

**Numbers**
- By track after flattening: 26 6.4 vs 4.6%; 90 6.2 vs 3.5% (p 0.007); 162 1.9 vs 3.7% (p 0.99).
- HH/HV 11.7 vs 9.6% (p 0.096); sub-look AUC 0.505; composite AUC 0.48.

**If asked**
- *What is sub-look?* Two images from halves of the radar aperture. A hard target looks alike in both; forest gives different speckle in each.
- *Could hardware still be there?* Yes, on a few pads. Controls are hit 10 to 17% of the time, so a 3 to 6% hardware rate would be buried.

---

## Slide 9. What could go wrong (0:45)

**Say**
- Three main risks at this site:
  - **Canopy decorrelation.** Phase scrambles under leaves within 12 days, so most tests use amplitude.
  - **Terrain lighting as steel.** Caught by hits on lit cut banks and the steep track reversing. Fixed with slope matching and flattening.
  - **Too few dates.** 8 to 12 per track where the steadiness rule was built for 20 to 30. We state the limit and keep collecting.
- Three more we hit: rain, DEP position, placement. Each has its own check.

**Numbers**
- Track 162 coherent over only 39% of the block.
- Lead 5.5 → 2.5 points.

**If asked**
- *What would you do differently?* Match controls on slope from the start, and score steel on drawn pads, not DEP points.

---

## Slide 10. Plan, needs, next steps (0:35)

**Say**
- Eight weeks. The last week was the biggest: outside review led to the datum fix, slope matching and terrain flattening.
- Next, in order:
  1. more NISAR dates, free every 12 days;
  2. hardware labels from leaf-off photos, the only way to test a steel detector against a known answer;
  3. a second lidar block for more hollows;
  4. a corner reflector to check placement;
  5. dry fall dates in 2027, a test stated in advance;
  6. persistent-scatterer motion at about 20 dates per track.
- Needs: under 2 GB of data, one laptop, Python, GDAL, PROJ, QGIS, our geocoder, an Earthdata login.
- AI disclosure is on the slide.

**If asked**
- *Bottom line?* NISAR does not see well hardware at the drawn pads. Pads and pits differ slightly from the forest when averaged over hundreds. It cannot yet point to one pad and say there is steel on it.

---

## Mistakes caught (for questions)

- NASA placement 8 to 12 m off → our geocoder.
- Canopy-only controls → slope matching.
- Pooled Fisher test → swap test.
- 1.3 m datum shift → fixed after review.
- Steadiness used N, not N−1 → fixed.
- Slope script assumed right-looking radar → left-looking now.
- Fall pit contrast +0.25 dB came from beta dates → withdrawn.
- Downloader missed the standard collection → fixed.
