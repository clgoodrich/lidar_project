# Talk Notes: NISAR at Known Well Sites

Final talk, 1 December 2026. Slides: nisar_final_talk_slides_9t.pptx. Target length 7:30; reach slide 7 by about 4:15.

## Slide 1. Title (0:15)

- NISAR L-band radar at known oil and gas well sites in Venango County.
- The question is whether radar adds anything to our lidar map of pits and pads.

## Slide 2. Question, Site and Expected Signal (0:55)

Points to make:
- We test at known sites first. A marker that does not show where we know a well sits cannot help us find unknown ones.
- The site is our training block: nine lidar tiles, 4.5 km square, near 41.50° N, 79.54° W. It is forest and steep valleys with about 150 years of drilling.
- Lidar finds pits and pads under the canopy, but it was flown once, in 2019. NISAR passes every 12 days at no cost.
- L-band is a 24 cm wave and passes through leaves better than shorter radar.
- The expected sizes come from our own data and set the design.
- Pits and pads: a few tenths of a dB. Ground brightness spreads by about 2.3 dB even after averaging, so one site is invisible. The per-site excess spreads by 0.9 dB for pits and 0.5 dB for pads, so pooling 506 pits can detect about 0.14 dB and 645 pads about 0.07 dB (2.8 standard errors for 80% power at 5%, times 1.25 for the median).
- Steel: 6.5 to 7.2 dB above nearby ground. That is 3 robust standard deviations of ground brightness, 2.2 to 2.4 dB each. Only about 0.13% of pixels pass by chance.
- Motion: over 12 mm in 12 days, twice the 6 mm phase noise of one date pair.
- The figure is our SAR product: HV backscatter from track 162, 8 summer dates, which we placed on the lidar ground and averaged. The valleys match the lidar. Terrain lighting dominates, and speckle hides anything under tens of metres.

Numbers: 650 pads and 506 pits drawn by hand; 1,068 state (DEP) well records. Our U-Nets find 90% of the drawn pits and 77% of the drawn pads while allowing 10 false alarms per km². Only 25% of the 1,068 state well points fall inside a drawn pad.

Possible questions:
- Why not use the DEP points? They sit a median 36 m from the drawn pad, and even active wells are a median 29 m off.
- Why known sites rather than prediction? We tried prediction in October. The scores came from location and optimistic cross-validation, so we set it aside.

## Slide 3. Data (0:55)

Points to make:
- These are all three NISAR tracks over the block. We did not choose among them.
- We use both look directions because a slope that is bright from one side is dark from the other. A pit edge or pad cut hidden from one direction can show from the other.
- We use NASA's map-ready images (GSLC) for analysis, and the raw images before NASA placed them on a map (RSLC), so we could redo the placement on the lidar ourselves.
- Only dates from 1 June 2026 are used, and the rule is enforced in code.
- NASA updated its processing software on 23 October (not on the slide, say it). It made images 0.27 to 0.38 dB darker, the same over forest and open ground, so it cancels when we subtract the ring of ground around each feature.
- NASA's early test (beta) images, October 2025 to January 2026, are left out. Their brightness is off by 1 to 3 dB compared with the same date a year later, and the error changes from date to date, even after we place them on the lidar.
- HH and HV: HH is sent and received level and favours ground and objects; HV is sent level, received upright, and favours canopy. NISAR has no VV channel over North America (not on the slide, say it).
- Check data: lidar, DEP wells, NOAA rain gauges and NAIP photos.

Why two ascending tracks:
- We did not pick them. Tracks 26, 90 and 162 are every NISAR track over the block.
- Tracks 90 and 162 both look west but at different angles, 39° and 47°. The steeper track sends the wave through more canopy and lights cut banks differently. That difference turned out to matter. After terrain correction only track 162 reversed the steel lead at pads, so the split follows angle, which points to geometry rather than steel.
- Each track adds a date every 12 days, and dates are our main limit.
- The two tracks also check each other. In the slope test they agreed at r = 0.33, and the motion had the same sign on every slope direction. Creep would flip sign, so that ruled it out.

Numbers: track 26 travels south (descending), views at 41° from vertical, 8 dates; track 90 travels north (ascending), 39°, 12 dates; track 162 north, 47°, 12 dates. 32 dates from 20 June to 16 November, with only 2 or 3 fall dates per track. Software update made images 0.27 to 0.38 dB darker. 2026 images read brighter than the same date's test image a year earlier by 0.9 dB in HH and 2.1 dB in HV on average, and that gap varies by 0.6 and 1.2 dB (standard deviation) from pair to pair.

Possible questions:
- Why no spring 2026? It has not been released. ASF is holding February to May for reprocessing in 2027.
- Which dates were dropped? 22 July, with no valid pixels, and 8 September, which matches no other date. Both are on track 26.
- Why these season windows? Leaves drop in late October. Early October is half-leafed, so it sits in neither season. The windows were fixed before any test.

## Slide 4. Placing the Radar on the Lidar Ground (0:50)

Points to make:
- NASA's images sat 8 to 12 m off the lidar, always away from the satellite and more under taller trees.
- That is what an elevation model partway up the canopy does to a side-looking radar.
- A pit is a few 5 m pixels wide, so at that error we would be measuring the rim or the forest.
- We wrote our own placement code. Given NASA's own heights it reproduces NASA's image to within 0.02 of a pixel, so we trusted it. Then we gave it the lidar ground.
- A review caught a 1.3 m offset between the lidar's and the radar's map coordinate systems, which is now removed.
- On canopy: trees add little brightness, and leaf change does not follow canopy. L-band reaches the ground, but trunks dilute small contrasts.

Numbers: each track was split into 16 blocks, 48 in all; 46 of the 48 agree with a radar image predicted from the lidar to within 2.5 m, half a pixel, and the typical offset is 1.0 to 1.4 m. Each track still needed a 2 to 4 m shift, which matches the delay dry air adds to the signal to within 0.7 m. Canopy: the chance that a forest pixel is brighter than an open one is 0.50 to 0.56, where 0.5 means no difference; for the summer-to-fall change in HV it is 0.48 to 0.52, so leaf drop barely matters.

Possible questions:
- Is the placement independently checked? No. The check uses the same lidar simulation, and there is no surveyed point on the block. A corner reflector is a next step.
- Why not use buildings? Almost none sit inside the lidar, and those that do are small and among trees. The one known building passes, with a steady pixel 2.5 m away.
- Why not build a radar elevation model? Short baselines and fast phase loss under forest would give metres of error. The lidar is good to about 10 cm.

## Slide 5. Processing (0:50)

Points to make:
- One step per line, with the tool and the one choice that matters most.
- The biggest choice is step 2: the lidar ground instead of NASA's elevation model.
- Steps 5 and 6 changed the steel result: control spots matched on slope, and dividing out terrain lighting.
- Step 9 keeps each feature paired with its own controls. For season effects the date is the sample, not the site.

Numbers: about 40 MB per channel per date, read from 22.6 GB files, under 2 GB of data in all. Control spots are 150 to 600 m away, with tree cover within 0.15 (on a 0 to 1 scale) and slope within 5° of the feature. A pixel counts as steady when the spread of its brightness over dates, divided by its mean, is under 0.25 (Ferretti 2001); pure speckle sits near 0.52. It must also be 3 robust standard deviations (6.5 to 7.2 dB) brighter than the median within 250 m. 16% of the block's pixels are hidden from the radar and dropped.

Possible questions:
- Why a swap test? The first steel test pooled the tracks into a Fisher test whose counts were not independent. The swap test keeps each feature paired with its controls.
- Why 3 robust SD? It is the usual outlier rule, and only about 0.13% of pixels pass by chance. A fixed 6 dB had no stated reason.

## Slide 6. How Each Site Is Measured (0:50)

Points to make:
- By eye the pad is lost in speckle, so one site tells us nothing.
- We take the feature minus a ring of ground around it. That cancels slope, canopy and viewing angle.
- Then we subtract the same measure at matched control spots, 40 per site for brightness.
- Each test has a physical reason and a check: pits against natural hollows, pads against rain, steel after removing terrain lighting, and motion against the sign flip that creep must show.

Numbers: the ring is 20 to 60 m out for pads and 10 to 30 m for pits. 89 natural hollows with no well; 23 pits with flat, water-like floors; 28 date pairs for pit motion.

Possible questions:
- Why 40 controls? With five, a result can shift with the draw. The pit and pad results held at 40.
- What counts as a coherence event? A date pair where a pad's coherence dropped further than 99 of every 100 control-spot pairs did.

## Slide 7. Results (1:00)

Points to make:
- Steel at DEP points is uninformative, not negative. The points sit a median 36 m from their pads, far outside the 6 m circle.
- Steel at drawn pads: matching controls on slope first made pads look stronger. Dividing out terrain lighting cut the lead from 5.5 to 2.5 points. Most of what looked like steel was the lit cut bank beside the pad.
- Coherence fell to borderline once the controls matched slope.
- Two brightness signals hold. Pads are darker in fall. Date by date, rain brightens them, and on dry dates fall pads are still darker than summer, so it is about half wet ground and half leaf-off season. Pits are brighter in summer HV, but natural hollows sit between zero and the pit value, so the link to wells is not settled.
- There are too few pool pits to tell. The motion results are moisture and atmosphere, not creep.

Numbers (p is the chance of a difference this large if the features were no different from their control spots):
- Steel at state well points: 1.5% of 618 active wells against 1.6% of their control spots had a steady bright pixel within 6 m. Plugged wells 0.4% against 1.4%; abandoned 1.7% against 0.7%.
- Steel at drawn pads, share with a steady bright pixel: first run 19.3% of pads against 16.6% of control spots (p 0.12); control spots matched on slope, 19.6% of 469 pads against 14.1% (p 0.0009); slope lighting removed, 12.6% against 10.1% (p 0.065).
- Coherence: date pairs where a pad dropped further than 99% of control-spot pairs. First run 220 at pads against 182 expected (p 0.007); slope-matched 205 against 182 (p 0.056).
- Pad brightness, pad minus its ring beyond the same at control spots: −0.13 dB in fall HH (pads darker; likely range −0.17 to −0.06). On the 10 dry dates from 29 September to 4 November, −0.29 dB on every one; on rainy 7 November, +0.41 dB. Rank correlation between overnight rain and pad brightness across 32 dates: +0.63. Dry fall against dry summer pads: p 0.0004.
- Pit brightness, same measure: +0.21 dB in summer HV (pits brighter; likely range +0.13 to +0.28). 89 natural hollows with no well: +0.09 dB (−0.29 to +0.41).
- Pit motion against its ring: −0.24 mm, against 5.6 mm of noise in one date pair. On steep slopes tracks 90 and 162 agree only loosely (correlation 0.33), and slopes facing east, west and north-south all moved −6 to −8 mm.

Possible questions:
- Why did slope matching make steel look stronger? Matched controls sit on hillsides too, but a pad's own cut bank is steeper and faces the radar.
- What about multiple testing? We ran about 20 steel tests. Only the raw slope-matched result passes a Bonferroni correction, and flattening removes it.
- Why is the pad darker in fall? Bare trunks in the ring give strong trunk-ground double bounce in HH, and a pad has no trunks.
- Why might pits be brighter in HV? Shrubs or rough edges around old pits, bounce between banks and trunks, or a wall facing the radar. A clean gap would lower HV.
- Why only 469 pads? Of 650 pads, 469 had five slope-matched controls. The ones lost are likely the steepest.

## Slide 8. Checks (0:55)

Points to make:
- The rule: a signal is rejected if it follows slope, rain, processor version, DEP error or a single track rather than the feature.
- Slope matching weakened coherence but raised raw steel. Flattening is what cut the steel lead.
- Tracks 90 and 162 both look west, yet only 162 reverses. It is the most oblique at 47°, which points to geometry, not steel.
- Neither steel filter found anything at pads. One keeps pixels with a high HH-to-HV ratio, because metal returns mostly the channel it was sent; the other splits each image into two halves of the radar aperture, because steel looks alike in both and forest does not.
- Small steel hides because a 5 m forest pixel already echoes as strongly as a 4 m² metal plate (+6 dBsm). To stand out by 7 dB, about five times stronger, a target needs +13 to +16 dBsm: a tank or building, not a well pipe. NISAR's channels also see upright pipes poorly, and there is no VV.

Numbers: share of pads against control spots with a steady bright pixel after removing slope lighting, by track: track 26 6.4% against 4.6%, track 90 6.2% against 3.5% (p 0.007), track 162 1.9% against 3.7% (p 0.99). With the HH-to-HV filter: 11.7% of pads against 9.6% of control spots (p 0.096). Split-image score: the chance a pad scores higher than one of its control spots is 0.505, where 0.5 means no difference.

Possible questions:
- What is sub-look? Two images made from halves of the radar aperture. A hard target looks alike in both; forest gives different speckle in each.
- Could hardware still be there? Yes, on a few pads. Controls are hit 10 to 17% of the time, so a 3 to 6% hardware rate would be buried.

## Slide 9. What Could Go Wrong (0:45)

Points to make:
- Canopy decorrelation: phase scrambles under leaves within 12 days, so most tests use amplitude.
- Terrain lighting posing as steel: we caught it from hits on lit cut banks and the steep track reversing, and fixed it with slope matching and flattening.
- Too few dates: we have 8 to 12 per track where the steadiness rule was built for 20 to 30. We state the limit and keep collecting.
- We also hit three more: rain, DEP position and placement. Each has its own check.

Numbers: track 162 stays coherent over only 39% of the block's area. The pads' lead over control spots in steady bright pixels fell from 5.5 to 2.5 percentage points.

Possible question:
- What would you do differently? Match controls on slope from the start, and score steel on drawn pads rather than DEP points.

## Slide 10. Plan, Needs and Next Steps (0:35)

Points to make:
- Eight weeks. The last week was the biggest: outside review led to the datum fix, slope matching and terrain flattening.
- Next steps, in order: more NISAR dates, which arrive free every 12 days; hardware labels from leaf-off photos, the only way to test a steel detector against a known answer; a second lidar block for more hollows; a corner reflector to check placement; dry fall dates in 2027, a test stated in advance; and persistent-scatterer motion at about 20 dates per track.
- Needs: under 2 GB of data, one laptop, Python, GDAL, PROJ, QGIS, our geocoder and an Earthdata login.
- The AI disclosure is on the slide.

Closing line if asked for the bottom line: NISAR does not see well hardware at the drawn pads. Pads and pits differ slightly from the forest when averaged over hundreds of sites, but it cannot yet point to one pad and say there is steel on it.

## Oral Questions

Why L-band and not C- or X-band?
- The site is closed hardwood forest. The 24 cm L-band wave passes through leaves. Leaf change does not follow canopy (AUC 0.48 to 0.52), and radar landforms match the lidar best with the surface near 10% of canopy height.
- C-band (5.5 cm) and X-band (3 cm) scatter mostly from the upper canopy and lose coherence quickly.
- The trade-off: NISAR collects only HH and HV over North America, with no VV, so vertical pipes couple weakly. A 5 m pixel still mixes about +6 dBsm of trunk and branch clutter with any small target.

How big is the signal compared with the noise, and over what time?
- Ground brightness spreads by about 2.3 dB around its local median even after averaging 8 to 12 dates, and phase noise in one date pair is about 5.6 mm.
- Our pit and pad contrasts (feature minus ring, beyond control spots) are 0.13 to 0.21 dB, or −0.29 dB for pads on dry fall dates. They are invisible at one site and only show when we pool 500 to 650 sites over 8 to 12 passes from June to November 2026.
- For steel, passing 3 robust SD (6.5 to 7.2 dB) needs a target of about +13 to +16 dBsm, a building or tank battery rather than a bare casing.
- The steadiness screen needs 20 to 30 dates, which is about 8 to 12 months at a 12-day revisit.

Which step is most likely to fail at this site, and how would you notice?
- Placement. NASA's height map sits partway up the canopy and shifts pixels 8 to 12 m away from the radar. We noticed it by comparing each image with a radar image predicted from the lidar, block by block, which failed our 2.5 m rule. We fixed it by placing the raw images on the lidar ground ourselves, and 46 of 48 blocks now pass.
- Terrain lighting posing as steel, or rain posing as season. We noticed because pad hits clustered on cut banks facing the radar and track 162 reversed. Removing slope lighting cut the pads' lead from 5.5 to 2.5 percentage points (12.6% of pads against 10.1% of control spots, p 0.065).

What result would show the design does not work?
- A contrast that disappears once controls are matched on slope or the terrain is flattened.
- A contrast that follows rain rather than season. Rain on 7 November flipped the pad contrast to +0.41 dB.
- The same sign on slopes facing opposite ways. This is what ruled out creep: east, west and north-south slopes all moved −6 to −8 mm, which fits a layered atmosphere.
- A contrast that matches well-free hollows. Hollows read +0.09 dB against +0.21 dB for pits, so this one is still open.

What would a second track, a second sensor or ground data add?
- More tracks: we already use all three. Opposite look directions show slopes hidden from the other pass. Comparing track 90 (39°) with track 162 (47°) exposed an incidence-angle effect; track 162 stays coherent over only 39% of the block's area and reversed at pads (1.9% of pads against 3.7% of control spots).
- Ground or aerial truth is the most valuable now: leaf-off imagery or field checks to tag pads that actually hold hardware, since DEP points are a median 36 m from their pads and their status may be stale. A surveyed corner reflector would give an independent placement check.
- A second sensor: Sentinel-1 (C-band, VV and VH) covers the unreleased February to May 2026 gap and gives VV, which suits vertical casings in the open, though it penetrates canopy much less.

## Mistakes We Caught

- NASA placement was 8 to 12 m off; we wrote our own geocoder.
- Controls matched only on canopy; we added slope matching.
- A pooled Fisher test; replaced with a swap test.
- A 1.3 m datum shift; fixed after review.
- Steadiness used N instead of N−1; fixed.
- The slope script assumed a right-looking radar; it now uses left-looking geometry.
- A fall pit contrast of +0.25 dB came from beta dates; withdrawn.
- The downloader missed the standard collection; fixed.
