# The NISAR Work: Process and Outcomes

Colton Goodrich, University of Houston, 30 November 2026

## Introduction

Western Pennsylvania has been drilled for oil since 1859, and many of the old wells sit under forest with no reliable record of where they are. Our lidar work found their marks through the canopy. On our training block, nine lidar tiles from 17TPF619593 to 17TPF622596 in Venango County, we drew 506 pits and 650 well pads by hand, and our U-Net detectors find 90% of the pits and 77% of the pads at 10 false alarms per square kilometre. The trouble is that lidar is flown once. Our survey is from 2019, and flying it again is expensive.

NISAR, the joint NASA and Indian radar satellite, passes over the same ground every 12 days, and its data are free. Its L-band signal has a wavelength of about 24 centimetres, long enough to pass through leaves and come back from the ground underneath. So the question we set out to answer was simple: does a well site show up in that signal at all?

We decided to test this at known sites first. If the radar cannot see a marker where we know a well sits, we certainly cannot use that marker to find one we do not know about. Prediction, ranking candidates and discovery all come later, and only if a marker exists. This document walks through what we did, why we did it that way, and what came out of it.

Three rules held throughout. Only NISAR dates from 1 June 2026 onward were used for any result, and the rule is written into the code so that no script can pick an earlier date by accident. Only the training block was in scope, because it is the only area with hand-drawn pits and pads to test against. And every threshold had to have a stated source, so that nothing was tuned to the answer.

## What We Expected to See

Before running any test we worked out how large each signal would have to be, using our own data on the block rather than numbers from a paper. These sizes set the whole design.

Every radar image is covered in speckle, a random grain that comes from the many small reflectors inside each pixel. Even after averaging 8 to 12 dates, ground brightness on the block still spreads by about 2.3 dB around its local median. A pit or pad, on the other hand, should differ from its surroundings by only a few tenths of a dB. In simple terms, the signal we were looking for is about ten times smaller than the background scatter, so no single site could ever show it. We had to pool hundreds of sites and look for a consistent lean.

How small a lean could we detect? When we measured each feature against its surroundings, the per-site difference spread by about 0.9 dB for pits and 0.5 dB for pads. A test with 80% power at the usual 5% level needs a shift of about 2.8 standard errors, and using the median rather than the mean costs a factor of about 1.25. With 506 pits that comes to about 0.14 dB, and with roughly 645 pads that have a full ring of ground around them it comes to about 0.07 dB. Anything smaller than that would be lost.

Steel was the exception. A metal object such as a tank or a pumpjack should return a strong echo that stays steady from date to date. We set the bar at three robust standard deviations above the median brightness within 250 metres. On the block one robust standard deviation is 2.2 to 2.4 dB depending on the track, so the bar works out to 6.5 to 7.2 dB. Three standard deviations is the usual outlier rule, and only about 0.13% of pixels should pass it by chance.

For ground motion, one pair of dates carries about 6 mm of phase noise at a pit. To stand out, a pit or slope would have to move more than about twice that, roughly 12 mm in 12 days.

## Data

Table 1 lists the three NISAR tracks that cover the block. We used all of them rather than choosing among them. The one descending track looks east and the two ascending tracks look west, which matters because a slope facing the radar comes back bright while the same slope seen from the other side looks dark. A pit edge or a pad cut hidden from one direction can show from the other. The two ascending tracks also look at different angles, 39 and 47 degrees from vertical, so the steeper one sends the wave through more canopy. That difference turned out to matter later. More tracks also simply mean more dates, and dates were our main limit.

| Track | Direction of travel | Looks toward | Angle from vertical | Dates used | Summer | Fall |
|---|---|---|---|---|---|---|
| 26 | Southward | East | 41° | 8 | 4 | 2 |
| 90 | Northward | West | 39° | 12 | 8 | 2 |
| 162 | Northward | West | 47° | 12 | 8 | 3 |

Table 1: NISAR tracks over the training block, 20 June to 16 November 2026.

NISAR records two channels. HH is sent and received with the wave level to the ground and favours ground and objects. HV is sent level and received upright, and it favours tree canopy. There is no VV channel over North America. We downloaded the radar from NASA's Alaska Satellite Facility, and rather than pull each 22.6 GB file we read only the part over the block, about 40 MB per channel per date. That made every date affordable to fetch. We used NASA's map-ready images for the analysis and the raw images, before NASA placed them on a map, so that we could redo the placement ourselves.

Two dates were never used. On track 26, 22 July 2026 has no valid pixels, and 8 September 2026 does not line up with any other date of its track. There are also two gaps we cannot fill. NASA has not released anything over the block from February to May 2026, which is being held for reprocessing in 2027, and the instrument itself was off from 27 July to 10 August 2026.

Summer runs from 1 June to 30 September and fall from 21 October to 30 November. Leaves in western Pennsylvania turn in early October and drop in late October, so fall should be leaf-off, when L-band sees the ground best. Early October is half-leafed, so it sits in neither season. We fixed these windows before seeing any result from these dates, which keeps the choice from being tuned to the answer.

NASA also changed its processing software on 23 October. We measured the step at 0.27 to 0.38 dB, and it was the same over open ground and forest, so it is a flat shift that cancels when we subtract nearby ground in the same image.

To check our results we used the 2019 lidar for ground height, slope, tree cover and the drawn pits and pads, the state well records from the Pennsylvania Department of Environmental Protection, daily rain from four NOAA gauges near the block, and 2022 aerial photos.

## Methodology

### Placing the Radar on the Lidar Ground

The first thing we found was that NASA's images sat 8 to 12 metres off the lidar on every track. The offset always pointed away from the satellite and grew under taller trees, which is exactly what happens when the height map used to place the image sits too high. NASA's height map sits partway up the canopy in forest, and because the radar looks from the side, a height error moves each pixel sideways, even on flat ground. A pit is only a few 5 m pixels across, so at that error every test would be measuring the rim or the forest instead of the pit.

So we wrote our own placement code. It takes NASA's raw image and places each pixel on the lidar ground surface instead of NASA's height map. Before trusting it, we fed it NASA's own heights and checked that it reproduced NASA's image to within 0.02 of a pixel. Only then did we swap in the lidar. We converted the lidar heights to the satellite's height system first, lined up each date with the rest of its track, and lined up each track with a radar image simulated from the lidar slopes. A later review caught a 1.3 metre offset between the map coordinate systems of the lidar and the radar, and we removed it.

On the dates we use, 46 of 48 test blocks now agree with the lidar simulation to within 2.5 metres, which is half a pixel, so a target stays in its own pixel. The small shift of 2 to 4 metres we still had to apply on each track matches the delay that dry air adds to the signal, which gave us some confidence that it has a physical cause. The honest limit is that the check uses the same simulation that set the shifts, so it is not independent. There is no surveyed point on the block, and buildings could not do the job either, because almost none sit inside the lidar and the few that do are small and among trees.

We did not try to build a height map from the radar itself. Doing that needs repeat passes with good phase, and under forest the phase falls apart too quickly. The result would be off by metres, when the lidar already resolves pits and pads to about 10 centimetres.

### Measuring Each Site

Every site was measured on each track separately, and the tracks were combined at the end. Each track has its own viewing direction, angle and calibration, so blending them would mix those differences into the result and hide a track that disagreed.

For each feature we took its brightness minus the brightness of a ring of ground around it, 20 to 60 metres out for pads and 10 to 30 metres for pits. Brightness changes with slope, canopy and viewing angle by several dB, far more than a pit or pad could. The ring sits on the same hillside, under similar trees, seen from the same angle in the same image, so subtracting it cancels most of what is not the feature. It also cancels any calibration shift that moves the whole image at once.

Any patch of ground differs a little from its ring by chance, so we needed to know how big that chance difference is. For each feature we dropped control spots of the same shape 150 to 600 metres away, on ground with no mapped well, pit, pad or road. At first these were matched only on tree cover. That turned out to be a mistake, because a pad is a flat bench cut into a hillside and slope alone changes how bright the ground looks. So we re-picked the control spots to match each feature on both tree cover, within 0.15, and mean slope, within 5 degrees. The cost was that only 469 of the 650 pads had five matching spots, and the ones that dropped out are probably the steepest.

To test whether a feature really differs from its control spots, we used a shuffle test. Each feature and its control spots are treated as interchangeable, and we swap the labels at random 5,000 times. That shows how large a difference chance alone produces. Our first steel test had instead pooled all three tracks into one table and used a Fisher exact test, which assumes every count is independent. They were not, since one site appears on three tracks, and so the first p-values were overconfident. With only five control spots a result can also shift with which spots happen to be drawn, so we reran the brightness tests with 40 control spots per site. The pit and pad results held.

For season effects the real sample is the number of dates, not the number of sites, because every pad shares the same few fall dates and one wet date moves them all together. So we also scored each of the 32 dates on its own and compared it with rain the night before.

### Looking for Steel

Persistent-scatterer analysis has two steps. The first picks pixels whose echo stays strong and steady over many dates, usually a hard object. The second reads motion from their phase. We ran only the first, because the second needs about 20 dates per track.

A pixel counted as steady when the spread of its brightness over dates, divided by its mean, was under 0.25, the cutoff Ferretti, Prati and Rocca (2001) use. Pure speckle sits near 0.52. The pixel also had to clear the brightness bar described above. Before measuring steadiness we scaled each date to its track's median brightness, so that NASA's software change would not count as flicker. A drawn pad counted as hit when any such pixel fell inside it or within 5 metres.

Hillsides caused trouble here. A cut bank beside a pad is small, steep and faces the radar, so it reads as a bright, steady target, and the 250 metre background only removes broad slopes. So we used the lidar to work out, for each radar pixel, how much ground the radar collects compared with flat ground, and divided that out (Small, 2011). A slope facing the radar packs more ground into one pixel, so it comes back bright, and this correction removes that. Pixels hidden from the radar, 16% of the block, were dropped. Steel on the flat floor of a pad would survive the correction.

We also tried two filters meant to tell steel from bright forest. The first keeps only pixels with a high ratio of HH to HV, because a metal corner returns mostly the channel it was sent while canopy mixes them. The second splits each raw image into two halves of the radar's aperture and asks whether the two halves agree, because a single hard target looks the same in both while forest gives different speckle in each (Touzi et al., 1999).

We ran the same steel screen at the state well locations, with a 6 metre circle around each point.

### Checking the Pit Result Against Natural Hollows

Pits might read brighter simply because they are dips that hold water. To check, we searched the lidar for natural hollows of pit size and depth, at least 40 metres from any well and 20 metres from any pit, pad or road. We found 90 and scored 89 of them exactly as we scored the pits. If the hollows showed the same contrast, the pit signal would be about dips, not wells.

### Coherence and Motion

Coherence measures how alike the radar signal stays between two dates on the same track. Work on a pad, such as plugging or a rig visit, scrambles the surface and should drop it. For each pair of back-to-back dates we took a pad's coherence minus its ring, and flagged a drop as an event when only 1 in 100 control-spot pairs dropped that far.

For motion, we measured the phase in pits against their ring over 28 date pairs, and on steep slopes we compared tracks 90 and 162. Downslope creep has a clear signature. Because NISAR looks left, on these northward tracks the radar sits to the east, so creep must move east-facing slopes toward the radar and west-facing slopes away. If the sign does not flip with slope direction, it is not creep.

### Review

Two outside reviews and one adversarial review checked the work. The 8 to 12 metre placement error, the 1.3 metre map offset and the slope-matching gap all came out of review. Small radar contrasts are easy to fool yourself with, and we would rather be caught by a reviewer than by a reader.

## Testing the Early Test Images

NISAR's first images over the block, 11 dates from October 2025 to January 2026, came from NASA's early test processing. We first left them out because they were not fully calibrated, and because every fall and winter date was a test image while every summer date was not, so a season difference could have come from processing instead. Since comparing a feature with its ring cancels any shift that is the same across an image, we tested whether these dates could still be used for that kind of comparison.

They could not. Paired with the same track a year later, the 2026 images read brighter by 0.9 dB in HH and 2.1 dB in HV on average, and that step changed from pair to pair by 0.6 and 1.2 dB. Added to the steel screen, they cut the steady bright pixels from about 10,400 to about 200. When we compared same-season pairs a year apart, the steady targets were still there, but about one pixel away, so NASA's early placement was off. Even after we placed the test images on the lidar ourselves, steady targets read 1 to 3 dB dimmer than a year later, which alone breaks the steadiness rule, and the test images showed no pad signal at all. We concluded they are not usable in their current form.

## Results

### Pit and Pad Brightness

Table 2 gives the newest brightness results, with 40 control spots per site. The excess is each feature's brightness minus its ring, beyond the same measure at its control spots, so a negative value means darker.

| Feature | Channel and season | Excess (dB) | 95% range | p |
|---|---|---|---|---|
| Pits (506) | HV, summer | +0.21 | +0.13 to +0.28 | <0.001 |
| Pits | HH, summer | +0.03 | −0.09 to +0.14 | 0.45 |
| Pits | HH, fall | +0.01 | −0.14 to +0.14 | 0.90 |
| Pits | HV, fall | +0.11 | +0.01 to +0.18 | 0.06 |
| Pads (650) | HH, fall | −0.13 | −0.17 to −0.06 | <0.001 |
| Pads | HV, fall | −0.11 | −0.16 to −0.07 | <0.001 |
| Pads | HH, summer | +0.03 | −0.02 to +0.08 | 0.20 |

Table 2: Pit and pad brightness against matched control spots, 40 per site.

Two signals held under every control we tried, including slope matching, terrain correction, single tracks and 40 control spots. Pits read slightly brighter than their control spots in summer HV, staying between +0.16 and +0.21 dB. Pads read slightly darker in fall after leaf drop, staying between −0.12 and −0.15 dB. Both sit above the smallest shifts we could detect, though not by much, and fall rests on only 2 or 3 dates per track.

When we looked date by date, rain turned out to matter. Rain the night before brightened pads against the forest (Spearman correlation +0.63 across 32 dates), which makes sense, because bare pad soil wets at once and reflects more at L-band. The cleanest fall darkening, −0.29 dB on all ten dates from 29 September to 4 November, ran through a dry spell, and the rainy 7 November date flipped to +0.41 dB. With rain held equal, dry fall pads were still darker than dry summer pads (p 0.0004). In simple terms, the pad signal looks like about half wet ground and half leaf-off season. That fits the physics, since bare trunks in the ring give a strong trunk-to-ground bounce in fall and a cleared pad has no trunks. The dry spell was picked after looking, so those p-values describe rather than prove, and the real test is to predict dark pads on dry fall dates in 2027.

The 89 natural hollows read +0.09 dB in summer HV, with a range of −0.29 to +0.41. That sits between zero and the pit value and includes both, so we cannot yet say whether the pit signal marks wells or any wet dip. The 23 pits with flat, water-like floors did not differ from other pits (all p above 0.19), which with 23 sites is not surprising.

### Steel

Table 3 traces the steel result at drawn pads through each step.

| Screen | Pads | Control spots | p |
|---|---|---|---|
| First run, canopy-matched, pooled | 19.3% | 16.6% | 0.12 |
| Matched on slope | 19.6% | 14.1% | 0.0009 |
| Plus terrain correction | 12.6% | 10.1% | 0.065 |
| Plus HH-to-HV filter | 11.7% | 9.6% | 0.096 |

Table 3: Share of pads and of their control spots with a steady bright pixel nearby.

Matching on slope at first made pads look stronger, which surprised us. The reason is that matched control spots sit on hillsides too, but a pad's own cut bank is steeper and faces the radar. Once we divided out the terrain lighting, the pads' lead shrank from 5.5 to 2.5 percentage points. Most of what had looked like steel was the lit cut bank beside the pad. Tracks 90 and 162 look the same way, yet only track 162, the most oblique at 47 degrees, reversed (1.9% of pads against 3.7% of controls), which points to viewing angle rather than steel on the ground. Neither steel filter separated pads from their control spots. We ran about 20 steel tests in all, and only the raw slope-matched result survives a Bonferroni correction, which the terrain correction then removes.

At the state well locations, wells were hit no more often than their control spots (active wells 1.5% against 1.6%, plugged 0.4% against 1.4%, abandoned 1.7% against 0.7%). That test turned out to be uninformative rather than negative. Only 25% of the state well points fall inside a drawn pad, and the median point sits 36 metres from the pad edge, so a 6 metre circle around it mostly lands on forest beside the well.

There are good physical reasons a bare wellhead is hard to see even in the open. A 5 metre forest pixel already echoes about as strongly as a 4 square metre metal plate, so to stand out by 7 dB a target has to be about five times stronger again, more like a tank battery than a 20 centimetre casing. NISAR's channels also see upright pipes poorly, and plugged casings are often cut off or buried.

### Coherence and Motion

Pads lost coherence slightly more often than their control spots, 220 events against 182 expected at first (p 0.007). With slope-matched control spots it fell to 205 against 182 (p 0.056), which is borderline. With no dated record of work on the pads, vegetation, traffic and weather are all plausible causes.

Pit motion against the ring came to −0.24 mm, against about 5.6 mm of noise per pair, and soil moisture alone shifts L-band phase by that much. On steep slopes the two ascending tracks agreed only loosely (r 0.33), and slopes facing east, west and north or south all moved by −6 to −8 mm. Real creep would flip sign with slope direction, so this looks like a seasonal change in the air over the valleys, not creep.

## Discussion

### What the Numbers Mean

NISAR does not see well hardware at the drawn pads on our training block. What first looked like steel was mostly the lit faces of the hills the pads are cut into. The test at state well points could not tell either way, because the points sit too far from the wells. Two small signals do persist: pads read darker in fall and pits read brighter in summer HV. Averaged over hundreds of sites they are real, but they are far too small to point to a single pad and say there is a well on it.

### What Did Not Work

Several early results did not survive. Our first pad and pit scores were inflated because the control spots differed from the features in more than location, first in tree cover and then in slope. NASA's placement was 8 to 12 metres off, and fixing it removed an early pad darkening and a lead at abandoned wells. The first steel test pooled tracks into a test whose counts were not independent. A fall pit contrast of +0.25 dB came from the early test images and did not repeat on 2026 dates. Our first hit radius of 15 metres dated from before the lidar placement and is now 6 metres. And our first downloader missed NASA's standard collection, and with it late October and November.

### Limitations

We have 8 to 12 usable dates per track, and only 2 or 3 in fall, where persistent-scatterer screening usually wants 20 to 30. Placement has not been checked against a surveyed point. Only 469 of the 650 pads had five slope-matched control spots. There is no VV channel over North America, under leaves L-band phase can fall apart within 12 days, and the 2019 lidar may not show the ground as it is now. Most of all, nothing has been checked against hardware on the ground. We can say pads and pits differ from chance, but we cannot point to a pad and say it has a pumpjack on it.

## Future Work

The first priority is simply more NISAR dates on all three tracks. Each 12-day pass adds one per track at no cost, and the steel screen was built for 20 to 30. Next, a set of pads labelled with and without hardware from leaf-off aerial photos is the only way to test a steel detector against a known answer. A second lidar block with more natural hollows would settle whether the pit signal is about wells or dips. A corner reflector or surveyed point on the block would give an independent check of placement. Dry fall dates in 2027 will test the pad result, which we have stated in advance. Persistent-scatterer motion, the second step, can follow once about 20 dates per track exist.

## Conclusion

We asked whether NISAR's L-band radar shows anything at known well sites under the forest of western Pennsylvania, and the answer so far is a qualified no. Placing every image on the lidar ground, matching control spots on slope and removing terrain lighting stripped away what first looked like steel at the pads. What is left are two small, consistent contrasts at pads and pits that only show when hundreds of sites are pooled. With more dates, a hardware truth set and a second lidar block, those contrasts can be tested properly. Until then, lidar remains the tool that finds the wells.

## References

Alaska Satellite Facility (2026). NISAR data. https://search.asf.alaska.edu

Ferretti, A., Prati, C., and Rocca, F. (2001). Permanent scatterers in SAR interferometry. IEEE Transactions on Geoscience and Remote Sensing, 39(1), 8–20.

Pennsylvania Department of Environmental Protection (2026). Oil and gas well records, April 2026 export.

Small, D. (2011). Flattening gamma: Radiometric terrain correction for SAR imagery. IEEE Transactions on Geoscience and Remote Sensing, 49(8), 3081–3093.

Touzi, R., Lopes, A., Bruniquel, J., and Vachon, P. W. (1999). Coherence estimation for SAR imagery. IEEE Transactions on Geoscience and Remote Sensing, 37(1), 135–149.

U.S. Geological Survey (2020). 3DEP lidar, PA_WesternPA_2019_D20.
