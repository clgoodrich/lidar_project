# Slide Companion: NISAR at Known Well Sites

Background for each slide of the 1 December 2026 talk (nisar_final_talk_slides_9t.pptx). For every value and process on a slide, this explains what it is, how we got it and why we did it that way. The material comes from NISAR_PROCESS_AND_OUTCOMES.

## Slide 1. Title

**What the project is.** We asked whether NISAR, a radar satellite, shows anything at oil and gas well sites that we already know about from lidar. We test known sites first because a marker that does not show where we know a well sits cannot help find wells we do not know about. Prediction and discovery come later, and only if a marker exists.

## Slide 2. Question, Site and Expected Signal

**Training block.** Nine lidar tiles, named 17TPF619593 to 17TPF622596 after their map grid squares, forming a 4.5 km square in Venango County near 41.50° N, 79.54° W. It is the only area where we drew pits and pads by hand, so it is the only area where we can test against known features. Repo folders call it 9t.

**Pads and pits.** A pad is the cleared, graded ground around a well. A pit is the dug hollow beside it. We drew 650 pads and 506 pits on the 2019 lidar.

**1,068 DEP well records.** The Pennsylvania Department of Environmental Protection list of wells inside the block, April 2026 export: 617 active, 271 plugged, 174 abandoned or orphaned and 10 permitted but never drilled. Their positions are poor. Only 25% fall inside a drawn pad, and the median point is 36 m from the nearest pad edge. Even active wells, which should have pads, sit a median 29 m away.

**U-Net detectors, 90% and 77%.** Our lidar models from the earlier project. Tested by five-fold spatial cross-validation (the block is cut into five areas, and each is tested by a model trained on the other four), they find 90% of the drawn pits and 77% of the drawn pads while allowing 10 false alarms per square kilometre.

**Why radar.** Lidar is flown once; ours is from 2019. NISAR passes every 12 days at no cost. Its L-band wave is 24 cm long, which passes through leaves better than C-band (5.5 cm) or X-band (3 cm).

**dB.** Decibels, a log scale of echo strength. +3 dB is twice the echo power, +10 dB is ten times, and +0.1 dB is about 2% more.

**Expected signal for pits and pads: a few tenths of a dB.** Every radar image is covered in speckle, a random grain from the many small reflectors in each pixel. Even after averaging 8 to 12 dates, ground brightness on the block spreads by about 2.3 dB around its local median. A pit or pad was expected to differ from its surroundings by only a few tenths of a dB, about ten times smaller than that spread. So no single site can show it, and hundreds have to be pooled.

**0.14 dB and 0.07 dB: the smallest shift we can reliably detect.** It is the smallest shift our test would catch most of the time, given how much single sites scatter and how many we pool. It comes from four pieces.

First, how much one site scatters. For each pit we measured pit minus ring, minus the same at its control spots. Across pits that number has a standard deviation of about 0.9 dB. For pads it is about 0.5 dB, because pads are bigger and average out more speckle. A single site is hopeless: a 0.2 dB effect is buried in 0.9 dB of scatter.

Second, pooling shrinks the uncertainty. The uncertainty of an average, its standard error, is the scatter divided by the square root of the number of sites. For pits that is 0.9 divided by the square root of 506, or 0.040 dB. For pads it is 0.5 divided by the square root of 645, or 0.020 dB.

Third, how many standard errors a shift must be. To keep false alarms at 5% (two-sided), a shift must sit 1.96 standard errors from zero to count as significant. To catch a real shift 80% of the time (80% power), it needs another 0.84 standard errors. Together that is 2.8 standard errors.

Fourth, the median. We use the median rather than the mean because a few odd sites cannot throw it off. The price is that a median is noisier: for bell-shaped data its standard error is about 1.25 times larger (the square root of π/2).

Putting it together, pits give 0.040 × 2.8 × 1.25, about 0.14 dB, and pads give 0.020 × 2.8 × 1.25, about 0.07 dB. If pits really were 0.14 dB brighter, we would have about an 80% chance of finding it significant. A smaller real effect could still show, but less reliably, and one much smaller would mostly be missed.

How the results compare: pits came out at +0.21 dB and pads at −0.13 dB, both above their thresholds, so the test had enough sites to see them. The 89 hollows have far fewer sites, so their threshold is much larger. That is why their +0.09 dB, with a range of −0.29 to +0.41, cannot tell "like pits" from "nothing".

One caveat: this is a design-stage estimate. The final tests used the shuffle test with 40 control spots per site, so the real power differs a little, but it is the same size.

**Steel: 6.5 to 7.2 dB.** A metal object should give a strong echo that stays steady. The bar is three robust standard deviations above the median brightness within 250 m. One robust standard deviation on the block is 2.2 to 2.4 dB depending on the track, so three is 6.5 to 7.2 dB. Three standard deviations is the usual outlier rule; only about 0.13% of pixels pass it by chance. A robust standard deviation is 1.4826 times the median absolute deviation; it equals the ordinary standard deviation for a bell curve but is not inflated by a few very bright targets.

**Motion: 12 mm in 12 days.** One pair of dates carries about 6 mm of phase noise at a pit. A pit or slope would have to move about twice that to stand out.

**The figure (our SAR product, the bonus item).** Left: lidar hillshade, the bare ground lit from one side. Right: NISAR HV brightness on track 162, averaged over 8 summer dates (25 June to 29 September 2026) after we placed each image on the lidar ground ourselves. The valleys match, which shows L-band reaches the ground under the trees. Its limits are that slope lighting dominates and speckle hides anything smaller than tens of metres.

## Slide 3. Data

**Tracks.** A track is one fixed orbit path that repeats every 12 days. Three tracks cover the block, and we used all of them rather than choosing.

**Direction of travel and look direction.** Track 26 travels south (a descending pass) and looks east. Tracks 90 and 162 travel north (ascending) and look west. NISAR always looks to its left. A slope facing the radar comes back bright, and the same slope seen from the other side comes back dark, so a pit edge or pad cut hidden from one direction can show from the other.

**Viewing angle from vertical (41°, 39°, 47°).** Also called the incidence angle. The steeper the angle, the longer the path through canopy and the more cut banks light up.

**Why two northward tracks.** They look the same way but at 39° and 47°. That difference let us see later that a steel result split by viewing angle, which pointed to geometry rather than steel. Each track also adds a date every 12 days, and dates were our main limit. On slopes the two tracks also checked each other.

**Dates (8, 12, 12; 32 in all).** Every usable date from 20 June to 16 November 2026. Summer, 1 June to 30 September, has 4 to 8 per track. Fall, 21 October to 30 November, has only 2 or 3. Leaves in western Pennsylvania drop in late October, so fall should be leaf-off. Early October is half-leafed and sits in neither season. The windows were fixed before any result was seen, so they were not tuned to the answer.

**Two dates dropped.** On track 26, 22 July has no valid pixels and 8 September does not line up with any other date of its track.

**Gaps.** Nothing has been released over the block for February to May 2026; NASA is holding it for reprocessing in 2027. The instrument was off from 27 July to 10 August 2026.

**HH and HV.** The two channels NISAR records over North America. HH is sent and received with the wave level to the ground; it favours ground and objects. HV is sent level and received upright; it favours tree canopy, which scrambles the wave's orientation. There is no VV channel here, which matters for upright pipes (slide 8).

**Map-ready and un-mapped images.** NASA provides images already placed on a map (Level 2 geocoded single-look complex, GSLC, 5 m pixels) and un-mapped images still in the radar's own slanted geometry (Level 1 RSLC). We used the map-ready ones for analysis and the un-mapped ones to redo the placement ourselves (slide 4). Neither is truly raw: the rawest product, Level 0, is the recorded echoes before any image is formed, and we never used it.

**Download size.** Each NASA file is 22.6 GB for a whole frame. We read only the chunks over the block, about 40 MB per channel per date, under 2 GB in all.

**Date rule.** Only dates from 1 June 2026 are used, and the rule is written into the code so no script can pick an earlier date by accident.

**Early test (beta) images, left out.** NISAR's first 11 dates over the block, October 2025 to January 2026, came from NASA's early test processing. We tested whether they could be used and they could not. Compared with the same track and date a year later, the 2026 images read 0.9 dB brighter in HH and 2.1 dB brighter in HV on average, and that gap changed from pair to pair by 0.6 and 1.2 dB. Steady targets in the test images also sat about one pixel off. Even after we placed them on the lidar ourselves, steady targets read 1 to 3 dB dimmer than a year later, which breaks the steel screen, and they showed no pad signal.

**Software update, 23 October.** NASA changed its processing version. We measured the step at 0.27 to 0.38 dB darker, the same over open ground and forest, so it is a flat shift. It cancels when we subtract the ring of ground around each feature in the same image.

**Check data.** The 2019 lidar (USGS, about 4.8 points per m²) gives ground height, slope, tree cover and the drawn features. State well records give well positions and status. Four NOAA rain gauges near the block (Pleasantville, Titusville, Tionesta, Franklin) give daily rain. 2022 aerial photos (NAIP, 0.6 m) let us look at what sits under bright targets.

## Slide 4. Placing the Radar on the Lidar Ground

**The 8 to 12 m offset.** NASA's map-ready images sat 8 to 12 m off the lidar on every track. The offset always pointed away from the satellite and grew under taller trees. That is what a height map that sits too high produces: NASA's height map sits partway up the canopy in forest, and because the radar looks from the side, a height error moves each pixel sideways, even on flat ground. A pit is only a few 5 m pixels across, so at that error every test would measure the rim or the forest.

**Our placement code.** It takes NASA's un-mapped Level 1 image and places each pixel on the lidar ground instead of NASA's height map. We proved it first: given NASA's own heights, it reproduces NASA's image to within 0.02 of a pixel. Only then did we swap in the lidar.

**Height conversion.** Lidar heights are measured from sea level; the satellite uses height above a mathematical ellipsoid. We converted with NOAA's Geoid12B model first. Otherwise a 33 m offset would be left for the alignment to absorb.

**1.3 m map offset.** A later review found that our well and pad outlines had been moved onto the radar grid by a route that skipped a shift between two versions of the North American map datum. They sat about 1.3 m off (0.80 m west, 1.01 m north). We fixed the route.

**46 of 48 blocks within 2.5 m.** We simulate what the radar should see from the lidar slopes, then compare it with each image in 16 blocks per track, 48 in all. A block passes if it agrees within 2.5 m, half a 5 m pixel, so a target stays in its own pixel. The rule was set in advance. The typical remaining offset is 1.0 to 1.4 m.

**2 to 4 m shift and air delay.** Each track still needed a 2 to 4 m shift along the radar's line of sight. Dry air slows the signal by a predictable amount that depends on the viewing angle, and our shifts match that delay to within 0.7 m. That gives the shift a physical cause instead of an arbitrary fudge.

**Limit.** The check uses the same simulation that set the shifts, so it is not independent. There is no surveyed point or corner reflector on the block. Buildings could not serve: almost none sit inside the lidar, and the few that do are small and among trees. The one known building has a steady bright pixel 2.5 m away.

**Canopy values.** These are AUC values: the chance that a pixel from one group is brighter than one from the other, where 0.5 means no difference. A closed-canopy pixel is brighter than an open one with a chance of 0.50 to 0.56, so trees add little brightness. The summer-to-fall change in HV does not follow canopy (0.48 to 0.52), because leaves are a few centimetres across and the wave is 24 cm, so leaves are nearly transparent. Radar landforms also matched the lidar best with the surface at 10% of canopy height (we tried 0, 10, 25 and 50%), so the echo comes from near the ground. The catch is that trunks and branches still echo into the same pixel and blur small ground contrasts.

**No radar height map.** Making one needs repeat passes with stable phase. Under forest the phase falls apart too quickly and the result would be off by metres, when the lidar is good to about 10 cm.

## Slide 5. Processing

**Step 1, fetch.** Catalogue search for every NISAR file touching the block, then read only the chunks we need. Only dates from 1 June 2026.

**Step 2, place on lidar ground.** See slide 4. This is the choice that matters most in the whole chain.

**Step 3, align.** Each date is lined up with the rest of its track, and each track with the lidar-predicted image, with the 2.5 m pass rule.

**Step 4, compare each feature with the ground around it.** Feature brightness minus a ring of ground around it, on each track separately. See slide 6.

**Step 5, control spots.** Copies of each feature's outline placed on nearby ground with no well, matched on tree cover and slope. See slide 6.

**Step 6, terrain flattening (Small, 2011).** A slope facing the radar packs more ground into one pixel and comes back bright. From the lidar we compute, for each radar pixel, how much ground it covers compared with flat ground, and divide that out. Pixels hidden from the radar, in shadow or folded over (layover), are dropped; that is 16% of the block's pixels. This matters because a cut bank beside a pad is small, steep and faces the radar, so it looks like a bright, steady target. Steel on the flat floor of a pad would survive the correction; a lit bank would not.

**Step 7, search for steel.** The persistent-scatterer screen, step one of a standard method (Ferretti, Prati and Rocca, 2001). A pixel must be steady: the spread of its brightness over dates, divided by its mean, under 0.25. Pure speckle sits near 0.52. It must also be 6.5 to 7.2 dB above the median within 250 m (slide 2). The 250 m is fifty pixels, more than twice the largest pad, so a pad cannot set its own background. Each date is scaled to its track's median brightness first, so the software update does not count as flicker. Step two of the method reads motion from these pixels and needs about 20 dates per track, so we did not run it.

**Step 8, coherence and motion.** Coherence is how alike the signal stays between two dates on the same track, from 0 (nothing alike) to 1. It is averaged over a small window: 5 × 5 pixels (25 m) for pads and 3 × 3 (15 m) for pits. For slope motion we average more heavily and keep only pixels with coherence of at least 0.45.

**Step 9, statistics.** A shuffle (swap) test. Each feature and its control spots are treated as interchangeable, and the labels are swapped at random 5,000 times to see how often chance alone gives a difference this large. That gives the p-value. A bootstrap (resampling the sites with replacement) gives the 95% range. For season and rain, each date counts once, because every pad shares the same dates.

**Why a shuffle test, not the first test.** The first steel test pooled all three tracks into one table and used a Fisher exact test, which assumes every count is independent. They were not, since one site appears on three tracks, so the first p-values were overconfident.

## Slide 6. How Each Site Is Measured

**The figure.** One pad, 300 m across: lidar relief beside the radar from both directions. By eye the pad is lost in speckle, which is why we pool hundreds of sites.

**Ring.** Brightness changes with slope, canopy and viewing angle by several dB, far more than a pit or pad could. A ring of ground 20 to 60 m around a pad, or 10 to 30 m around a pit, sits on the same hillside under similar trees, seen from the same angle in the same image. Subtracting it cancels most of what is not the feature, and any shift that moves the whole image. Pad rings stay 10 m clear of other pads; pit rings 5 m clear of pits and roads.

**Control spots.** Any patch differs a little from its ring by chance; control spots measure how much. For each feature, copies of its outline are placed 150 to 600 m away on ground with no mapped well, pit, pad or road. They must match the feature on tree cover within 0.15 (on a 0 to 1 scale) and on mean slope within 5°. The excess is the feature's value minus the median of its control spots.

**Why match on slope.** The first run matched on tree cover only. A pad is a flat bench cut into a hillside, and slope alone changes radar brightness, so the early pad results could have come from where pads sit rather than what is on them. The cost of matching: only 469 of 650 pads had five matching spots, and the ones lost are probably the steepest.

**40 control spots.** With five, a result can shift depending on which spots are drawn. We reran the brightness tests with 40 per site and the pit and pad results held.

**Natural hollows (89).** Pits might read brighter just because they are dips that hold water. We found 90 natural hollows of pit size and depth in the lidar, at least 40 m from any well and 20 m from any pit, pad or road, and scored 89 exactly like pits. If they matched the pits, the pit signal would be about dips, not wells.

**Rain check.** Each of the 32 dates was scored on its own and compared with rain the night before, because one wet date moves every pad together.

**Water-filled pits (23).** Pits with at least half the floor flat and weak lidar returns, a sign of water in 2019, defined before looking at the radar. Calm water reflects radar away, so they should read dark. 23 of 500 qualify.

**Pit motion (28 date pairs).** Phase in each pit against its ring. A settling pit would move away from the radar.

**Slope creep.** Because NISAR looks left, on the northward tracks the radar sits east of the ground. Downslope creep would move east-facing slopes toward the radar and west-facing slopes away, so a real creep signal must flip sign with slope direction.

## Slide 7. Results

**p.** The chance of seeing a difference this large if the features were no different from their control spots. Small p means chance alone rarely does this.

**Steel at state well points: 1.5% vs 1.6%.** 1.5% of 618 active wells had a steady bright pixel within 6 m of the state's point, against 1.6% of their control spots (p 0.86). Plugged: 0.4% vs 1.4%. Abandoned: 1.7% vs 0.7%. The 6 m radius is half a pixel diagonal (3.5 m) plus the 2.5 m placement tolerance. This test is uninformative rather than negative: the points sit a median 36 m from their pads, so the 6 m circle mostly lands on forest beside the well.

**Steel at drawn pads.** The share of pads with a steady bright pixel inside the pad or within 5 m, against the same share at their control spots.
- First run, control spots matched on tree cover only: 19.3% of pads vs 16.6% (p 0.12).
- Control spots also matched on slope: 19.6% of 469 pads vs 14.1% (p 0.0009). Pads looked stronger, because matched spots sit on hillsides too but a pad's own cut bank is steeper and faces the radar.
- Slope lighting removed: 12.6% vs 10.1% (p 0.065). The pads' lead fell from 5.5 to 2.5 percentage points, so most of what looked like steel was the lit cut bank.
- What is left is borderline. It could be cut-bank lighting the correction missed, or a few pads with hardware.

**Pad coherence: 205 vs 182.** For each pair of back-to-back dates we took the pad's coherence minus its ring, minus that pad's own usual value. An event is a drop further than 99 of every 100 control-spot pairs. Across 18,200 pad date pairs there were 205 events against 182 expected from control spots (p 0.056); the first run gave 220 against 182 (p 0.007). Borderline, and there is no dated record of work on pads to compare with.

**Pad brightness: −0.13 dB.** Pad minus ring, beyond the same at control spots, in fall HH: pads 0.13 dB darker (95% range −0.17 to −0.06, p below 0.001). Summer shows nothing. Physically, bare trunks in the fall ring give a strong bounce between trunk and ground in HH, and a cleared pad has no trunks.

**Dry −0.29 dB, rainy +0.41 dB, correlation +0.63.** Date by date, rain the night before brightens pads against forest: the rank (Spearman) correlation between overnight rain and pad brightness over 32 dates is +0.63, where 1 would be perfect agreement. Bare pad soil wets at once and reflects more. The ten dates from 29 September to 4 November were all dry and all negative, median −0.29 dB. Rainy 7 November (2.7 mm that night) flipped to +0.41 dB. With rain held equal, dry fall pads are still darker than dry summer pads (p 0.0004). So the pad signal is roughly half wet ground and half leaf-off season. The dry window was picked after looking, so its p-value describes rather than proves; the real test is dry fall dates in 2027.

**Pit brightness: +0.21 dB.** Same measure, summer HV: pits 0.21 dB brighter (95% range +0.13 to +0.28). A clean gap in the canopy would lower HV, so likely causes are shrubs or rough edges around old pits, bounce between pit banks and trunks, or a pit wall facing the radar.

**Hollows: +0.09 dB.** The 89 natural hollows read +0.09 dB (95% range −0.29 to +0.41). That sits between zero and the pit value and includes both, so we cannot yet say whether the pit signal marks wells or any wet dip.

**Water-filled pits.** No measure separated the 23 from other pits (all p above 0.19). Twenty-three sites cannot separate a few tenths of a dB from chance, and a pool in 2019 may not be one now.

**Pit motion: −0.24 mm.** Over 28 pairs, against about 5.6 mm of noise in one pair. Soil moisture alone shifts L-band phase this much, so this is not evidence of sinking.

**Slopes: −6 to −8 mm, correlation 0.33.** On steep slopes tracks 90 and 162 agree only loosely (0.33). Slopes facing east, west and north-south all moved −6 to −8 mm. Creep would flip sign, so this fits a seasonal change in the air over the valleys.

## Slide 8. Checks

**The rule.** A signal is rejected if it follows slope, rain, the software update, state well position error or a single track rather than the feature.

**Slope-matched controls.** Weakened the coherence lead (p 0.007 to 0.056) but raised the uncorrected steel result (19.6% vs 14.1%), because of the cut banks.

**Terrain flattening.** Cut the steel lead from 5.5 to 2.5 percentage points (slide 5, step 6).

**Each track alone.** After flattening, the share of pads vs control spots with a steady bright pixel was 6.4% vs 4.6% on track 26, 6.2% vs 3.5% on track 90 (p 0.007) and 1.9% vs 3.7% on track 162 (p 0.99). Tracks 90 and 162 look the same way, yet only 162, the steepest at 47°, reversed. That points to viewing angle, not steel.

**Natural hollows.** Slides 6 and 7: +0.09 dB, unsettled.

**Two steel filters.** The HH-to-HV ratio keeps pixels in the block's top 10% for that ratio (above 8 to 9 dB), because metal returns mostly the channel it was sent while canopy mixes them: 11.7% of pads vs 9.6% of control spots (p 0.096). The split-image (sub-look) test makes two images from the two halves of the radar's aperture and measures how well they agree; steel looks alike in both, forest does not (Touzi et al., 1999). Its score separated pads from control spots no better than chance (AUC 0.505, where 0.5 means no difference).

**About 20 steel tests.** With that many, one p below 0.05 is expected by chance. Only the uncorrected slope-matched result passes a Bonferroni correction (dividing 0.05 by the number of tests), and flattening removes it.

**NASA software changes.** The 23 October step is even over forest and open ground, so it cancels. The early test images were rejected (slide 3).

**Air delay.** Slide 4: the 2 to 4 m shifts match dry-air delay.

**Why small steel hides.** A 5 m forest pixel at about −8 dB already echoes as strongly as a 4 m² flat metal plate facing the radar (+6 dBsm, decibels relative to one square metre). To stand out by 7 dB, about five times stronger, a target needs +13 to +16 dBsm, roughly a 1.5 to 2 m corner reflector or a tank battery. A 15 to 20 cm casing 1 m high falls short unless it forms a clean corner with the ground. An upright pipe also couples weakly with HH, and there is no VV. Plugged casings are often cut off or buried, and pumpjacks move between passes, which breaks steadiness.

**Could hardware still be there.** Yes, on a few pads. Control spots are hit 10 to 17% of the time because a pad covers about 70 pixels, so a real 3 to 6% hardware rate would be buried. Leaf-on photos show equipment on only 3 or 4 of 60 open pads.

## Slide 9. What Could Go Wrong

**Canopy decorrelation.** Under leaves, L-band phase scrambles within 12 days, so coherence collapses. Track 162 stays coherent over only 39% of the block's area. That is why most tests use brightness instead of phase.

**Terrain lighting posing as steel.** Noticed because hits clustered on cut banks facing the radar and the steepest track reversed. Handled with slope-matched control spots and terrain flattening.

**Too few dates.** The steadiness cutoff was designed for about 20 to 30 dates; we have 8 to 12 per track and 2 or 3 in fall. We report the limit and keep collecting.

**Wet ground posing as season.** Noticed because per-date pad brightness follows rain. Handled by splitting dates by rain; dry fall pads are still darker. A dry-fall 2027 test is stated in advance.

**State well position error.** Only 25% of points fall inside a drawn pad. Handled by scoring steel on drawn pads.

**Placement error.** Would show as blocks failing the 2.5 m rule. Handled with our own placement code; a corner reflector would give an independent check.

## Slide 10. Plan, Needs and Next Steps

**The weeks.** 5 October: first downloads, found the 8 to 12 m offset. 12 October: wrote and verified the placement code. 19 October: fixed review defects, 40-control check. 26 October: corrected scoring, compared with optical greenness and leaf state. 2 November: outside reviews, checkpoint deck. 9 November: checkpoint talk, Sentinel-1 cross-check, question narrowed to known sites. 16 November: date rule in code, standard-collection November dates added. 23 November: datum and steadiness fixes, processor and rain checks, slope-matched controls, terrain flattening, split-image test, hollows, air-delay check.

**Mistakes we caught along the way.** Control spots matched only on tree cover; NASA placement 8 to 12 m off; the 1.3 m map offset; a pooled Fisher test; steadiness computed with the wrong standard deviation (N instead of N−1, 7% low at 8 dates); the slope script assuming a right-looking radar; a fall pit contrast of +0.25 dB that came from the early test images; a 15 m hit radius set before lidar placement, now 6 m; and a downloader that missed late October and November.

**Next steps and why.** More NISAR dates, because the steel screen needs 20 to 30 and each pass adds one per track for free. Pads labelled with and without hardware from leaf-off photos, the only way to test a steel detector against a known answer. A second lidar block with more hollows, to settle the pit question. A corner reflector, to check placement independently. Dry fall dates in 2027, to test the pad result stated in advance. Persistent-scatterer motion once about 20 dates per track exist.

**Needs.** Under 2 GB of data, one Windows laptop, Python, GDAL, PROJ, QGIS, our placement code and a free NASA Earthdata login.

**Bottom line.** NISAR does not see well hardware at the drawn pads. Pads and pits differ slightly from the forest when averaged over hundreds of sites, but the radar cannot yet point to one pad and say there is steel on it.

## Oral Questions

**Why L-band and not C- or X-band?** The site is closed hardwood forest. The 24 cm wave passes through leaves: leaf change does not follow canopy (0.48 to 0.52) and landforms match best at 10% of canopy height. C-band (5.5 cm) and X-band (3 cm) scatter mostly from the upper canopy and lose coherence quickly. The trade-off is no VV over North America, and a 5 m pixel still mixes trunk and branch clutter with any small target.

**How big is the signal compared with the noise, and over what time?** Ground brightness spreads about 2.3 dB even after averaging, and one date pair has about 5.6 mm of phase noise. Our contrasts are 0.13 to 0.21 dB, or −0.29 dB for dry fall pads, so they only show when 500 to 650 sites are pooled over 8 to 12 passes from June to November 2026. Steel would need a target of +13 to +16 dBsm. The steadiness screen needs 20 to 30 dates, 8 to 12 months at a 12-day revisit.

**Which step is most likely to fail, and how would you notice?** Placement: the block comparison with the lidar-predicted image would fail the 2.5 m rule, as NASA's placement did. Or terrain lighting posing as steel: hits on lit cut banks and a single track reversing, as happened before flattening.

**What result would show the design does not work?** A contrast that disappears once controls are matched on slope or the terrain is flattened; one that follows rain rather than season; the same sign on slopes facing opposite ways, which is what ruled out creep; or one that matches the well-free hollows, which is still open for pits.

**What would a second track, a second sensor or ground data add?** We already use all three tracks; opposite look directions show hidden slopes, and the 39° vs 47° comparison exposed the angle effect. Ground or aerial truth is most valuable now: leaf-off photos or field checks of which pads hold hardware, and a surveyed corner reflector. Sentinel-1 (C-band, VV and VH) covers the unreleased February to May 2026 gap and gives VV, which suits upright casings in the open, though it sees through canopy much less.

## References

Ferretti, A., Prati, C., and Rocca, F. (2001). Permanent scatterers in SAR interferometry. IEEE Transactions on Geoscience and Remote Sensing, 39(1), 8–20.

Small, D. (2011). Flattening gamma: Radiometric terrain correction for SAR imagery. IEEE Transactions on Geoscience and Remote Sensing, 49(8), 3081–3093.

Touzi, R., Lopes, A., Bruniquel, J., and Vachon, P. W. (1999). Coherence estimation for SAR imagery. IEEE Transactions on Geoscience and Remote Sensing, 37(1), 135–149.
