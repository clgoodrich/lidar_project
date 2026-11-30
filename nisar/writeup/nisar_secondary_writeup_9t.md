# Looking for Orphaned Wells from Orbit: NISAR L-Band Radar at Known Well Sites in Western Pennsylvania

Colton Goodrich, University of Houston, November 2026

## Introduction

Hundreds of thousands of oil and gas wells have been drilled in Pennsylvania since 1859, and many thousands of abandoned wells, often undocumented and under forest, have no one left to plug them (Pennsylvania Department of Environmental Protection [PA DEP], n.d.). Airborne lidar sees their marks through the canopy, but a survey is flown once, and flying it again is expensive. NISAR, the joint NASA and ISRO radar satellite, passes over the same ground every 12 days, and its data are free (NASA Jet Propulsion Laboratory, 2025). Its L-band signal has a wavelength of about 24 centimeters, long enough to pass through leaves and bounce off the ground underneath. Does a well site show up in that signal at all?

We decided to test this at known sites first. If the radar cannot see a marker at a known well, we certainly cannot use that marker to find an unknown one.

Every radar image is covered in speckle, a random grain from the many small reflectors inside each pixel (Richards, 2009). Even after averaging 8 to 12 dates, ground brightness still varies by about 2.3 dB (one robust standard deviation) around its local median, while a pit or pad is expected to differ from its surroundings by only a few tenths of a dB. In simple terms, the signal we are looking for is about ten times smaller than the background scatter. So we pool hundreds of sites and look for a consistent lean. Steel was the exception, expected to return a strong, steady echo several dB above the ground.

## Previous Work

This paper builds on our earlier lidar study (Goodrich, 2026). On a bare-earth lidar model, old well sites stand out as pits, flat pads cut into the hillside, and the roads between them. The PA DEP well records are a poor guide to these features. On our training block (nine tiles, 17TPF619593 to 17TPF622596), only 25% of DEP well points fall inside a drawn pad, and the median point sits 36 meters from the nearest pad edge.

So we drew pits and pads by hand in QGIS from shaded-relief and slope images. The 506 drawn pits there are shallow: the median outline is about 15 meters across and its dip about 0.4 meters deep. Our current detectors are U-Net neural networks that outline pits and pads directly on lidar terrain images. Tested by five-fold spatial cross-validation on the site and allowing 10 false alarms per square kilometer, they found 90% of drawn pits and 77% of drawn pads. Those hand-drawn features, rather than DEP points, are the targets here, and the lidar also supplies the ground height used to place the radar.

## Data

The training block, where this paper is set, is a 4.5 × 4.5 km square of the 2019 Western Pennsylvania lidar (U.S. Geological Survey, 2020) in President Township, Venango County, centered at 41.50° N, 79.54° W. It holds 506 drawn pits, 650 drawn pads, and 1,068 PA DEP well records (PA DEP, 2026). We used every usable NISAR date over the site from 20 June to 16 November 2026, which comes to 32 acquisitions across three tracks (Table 1), downloaded from the Alaska Satellite Facility (ASF, 2026). Each has two polarizations at 5-meter spacing. HH is transmitted and received horizontally and favors the ground, while HV is transmitted horizontally and received vertically and favors the canopy. NISAR looks to the left of its flight path, so on the descending track it sits west of the tile and sees slopes from the west, while on the two ascending tracks it sees them from the east. A hillside facing the radar comes back bright, and dark from the other side. NASA also changed its processor in late October (ASF, 2026); because every measurement subtracts nearby ground from the same image, a uniform calibration shift cancels.

Table 1. NISAR tracks over the training block.

| Track | Pass | Looks toward | Incidence | Dates |
|---|---|---|---|---|
| 26 | Descending | East | 41° | 8 |
| 90 | Ascending | West | 39° | 12 |
| 162 | Ascending | West | 47° | 12 |

### Can the Radar See the Ground?

We never measured penetration directly, but three things in our data point the same way. When we lined the radar up against the lidar terrain, the hills and valleys matched best with the reflecting surface at about a tenth of canopy height, roughly 2 meters up in these stands. Ground under closed canopy is also barely brighter than open ground: the chance that a closed-canopy pixel outshines an open one (AUC) is 0.50 to 0.56, where 0.5 means no difference (Hanley & McNeil, 1982), although most "open" pixels at the site are small gaps still influenced by surrounding trees. Likewise, the summer-to-fall change under closed canopy was no different from the change over open ground (AUC 0.48 to 0.52, same measure). This fits the physics. Leaves are a few centimeters across, so the 24-centimeter wave passes them, while trunks and branches scatter it all year (Le Toan et al., 1992). The radar does reach the ground, but every pixel also carries trunk echo that dilutes a small change on the surface.

## Methodology

### Placing the Radar on the Ground

NASA's images did not line up with our lidar; they were off by 8 to 12 meters. NASA places each pixel using a global elevation model built from Copernicus GLO-30 that sits partway up the canopy rather than on the ground (Jet Propulsion Laboratory, 2024). Because the radar views the ground from the side, a height error shifts a pixel horizontally by that error divided by the tangent of the incidence angle, on flat ground as well as on slopes (Richards, 2009). A pit is only a few pixels wide, so at that offset we would have been measuring rims and forest. We wrote our own geocoder that places every image on the lidar ground surface, and a later review caught and fixed a second, 1.3-meter error from a datum mismatch.

### Measuring a Site

Each feature is compared with a ring of ground around it, 10 to 30 meters out for pits and 20 to 60 meters out for pads. The ring captures the surrounding slope, canopy, and viewing angle, so subtracting it removes most of what is not the feature. We then do the same at five control spots, copies of the outline dropped 150 to 600 meters away on ground with no mapped well features. If pads are really different, they should lean further from their rings than the control spots do. For seasonal effects we scored each date separately, since a single rainy day moves every pad at once. Differences are tested with a matched swap test: each feature and its controls are treated as interchangeable, and 5,000 random relabelings give the chance distribution and a two-sided p-value. Intervals are 95% bootstrap intervals over features.

For steel we used the persistent scatterer approach of Ferretti et al. (2001). A persistent scatterer is a pixel whose echo stays bright and steady over many dates, which is how steel behaves and how forest does not. Ferretti et al. used about 30 dates or more for this screen. We kept pixels that were steady (amplitude varying by less than a quarter of its mean) and bright (three robust standard deviations above the 250-meter local median). A pad or well counted as a hit if one of these pixels sat within 6 meters of it.

### Tightening the Controls

The first run, which pooled tracks and used a Fisher exact test for steel, gave four results worth chasing: pads seemed to hold slightly more steel than control spots, pads lost coherence more often than chance, pads were darker in fall, and pits were brighter in summer. The pad results made us suspicious of our control spots. A well pad is a flat bench cut into a hill, and our control spots were matched on canopy but not on slope, which alone changes how bright the ground looks.

So we rebuilt the test in three ways. First, we re-picked the control spots to match each pad on both canopy and slope. Second, we used the lidar terrain to predict how brightly each pixel is lit and divided that out, which removes the bright faces of hills (Small, 2011). Third, we scored each track on its own, since the tracks differ in look direction and incidence angle. We also tried two filters meant to separate steel from bright forest: the HH/HV ratio, since steel returns mostly like-polarized energy, and sub-look coherence, since a single hard target stays coherent across parts of the radar bandwidth while forest does not (Touzi et al., 1999).

The pit result raised its own question. Pits might be brighter in summer simply because they are dips that hold moisture. To check, we searched the lidar for natural hollows of the same size and depth well away from any well, pit, pad, or road, and found 90.

## Results

Table 2. First run versus stricter controls. Steel: share of pads versus their control spots with a steady bright pixel within 5 m. Coherence: pad date-pairs with an unusually large coherence drop, against the number expected from control spots. dB rows: median brightness of feature minus ring, beyond the same for control spots. Ranges span the stricter variants.

| Test | First run | Stricter controls | Reading |
|---|---|---|---|
| Steel at pads | 19.3% vs 16.6%, *p* = 0.12 | Slope-matched 19.6% vs 14.1%, *p* = 0.0009; terrain-corrected 12.6% vs 10.1%, *p* = 0.065 | Gap mostly from lit slopes; small residual |
| Steel by track | Pooled | Tracks 26 and 90 favor pads; track 162 (47°) reverses | Depends on incidence angle |
| Pad coherence | 220 vs 182 drops, *p* = 0.007 | 205 vs 182, *p* = 0.056 | Borderline |
| Pads, fall HH | −0.15 dB | −0.12 to −0.13 dB | Persists |
| Pits, summer HV | +0.16 dB | +0.16 to +0.21 dB | Persists |
| Hollows, summer HV | Not tested | +0.09 dB (95% CI −0.29 to +0.41) | Cannot separate from pits or zero |

Matching on slope made pads look better at first, with a steady bright pixel near 19.6% of pads against 14.1% of control spots; dividing out the bright hillsides cut that to 12.6% against 10.1%. Steel on the flat part of a pad would have survived that correction, so most of what we saw was the lit slope beside the pad. The residual is borderline and could be cut-bank brightening the correction missed or a few pads with hardware. The track split points the same way. Tracks 90 and 162 look in the same direction, yet only 162, the most oblique track, reverses, which points to an incidence-angle or canopy-path effect rather than steel on the surface.

The hollows' interval includes both zero and the pit value, so they cannot tell wells from dips.

## Discussion

### What Did Not Work

Steel detection did not work at pads or at DEP wells, and neither filter found anything. The DEP-point test could not rule out wellhead steel on its own, because DEP points sit far outside the 6-meter hit radius (see Previous Work). The building check we hoped would confirm our placement also failed, since only 2 of the 18 buildings we marked sit inside the lidar coverage, and neither stood out clearly enough to locate.

### Limitations

Only 469 of the 650 pads had five slope-matched control spots, and the ones that dropped out are likely the steepest. NISAR collects no VV polarization over North America, and a vertical casing couples weakly to HH. The stack is also short, 8 to 12 dates per track, below the 20 to 30 dates usually used for persistent-scatterer screening. Most importantly, nothing here has been checked against hardware on the ground. We can say pads and pits differ from chance, but we cannot point to a pad and say it has a pumpjack on it.

## Future Work

The biggest gap is a labeled set of pads with and without hardware from leaf-off aerial imagery, so a steel detector can be tested against a known answer. A second lidar tile would supply enough natural hollows to settle the pit question. A corner reflector, a metal target at a known position, would check our placement. Dry dates in fall 2027 would tell us how much of the pad darkening is season and how much is wet ground.

## Conclusion

NISAR does not see well hardware on the training block. What first looked like steel at pads was mostly the bright faces of the hills they are cut into. Two signals did persist under every control we tried: pads read darker in fall and pits read brighter in summer. Whether the pit signal belongs to wells or to any wet dip in the ground is still open.

## References

Alaska Satellite Facility. (2026). *NISAR Level-2 geocoded single-look complex (GSLC) products, processing versions P05023 and P05036* [Data set]. NASA Earthdata. https://www.earthdata.nasa.gov/data/platforms/space-based-platforms/nisar

Ferretti, A., Prati, C., & Rocca, F. (2001). Permanent scatterers in SAR interferometry. *IEEE Transactions on Geoscience and Remote Sensing*, 39(1), 8–20. https://doi.org/10.1109/36.898661

Goodrich, C. (2026). *Morphological characterization of orphaned oil and gas well pits using airborne LiDAR in western Pennsylvania* [Unpublished manuscript]. University of Houston.

Hanley, J. A., & McNeil, B. J. (1982). The meaning and use of the area under a receiver operating characteristic (ROC) curve. *Radiology*, 143(1), 29–36.

Jet Propulsion Laboratory. (2024). *Copernicus DEM for NISAR v1.2* [Data set]. NASA ASF DAAC. https://doi.org/10.5067/NIDEM-1

Le Toan, T., Beaudoin, A., Riom, J., & Guyon, D. (1992). Relating forest biomass to SAR data. *IEEE Transactions on Geoscience and Remote Sensing*, 30(2), 403–411. https://doi.org/10.1109/36.134089

NASA Jet Propulsion Laboratory. (2025). *NASA-ISRO SAR (NISAR) mission science users' handbook* (2nd ed.). NASA/JPL-Caltech. https://doi.org/10.48577/jpl.UD4HV3

Pennsylvania Department of Environmental Protection. (n.d.). *Abandoned and orphan wells in Pennsylvania*. Retrieved November 29, 2026, from https://www.pa.gov/en/agencies/dep/programs-and-services/oil-and-gas/legacy-wells.html

Pennsylvania Department of Environmental Protection. (2026). *Oil Gas Locations - Conventional Unconventional* [Data set, April 2026 release]. Pennsylvania Spatial Data Access (PASDA). https://www.pasda.psu.edu/uci/DataSummary.aspx?dataset=1088

Richards, J. A. (2009). *Remote sensing with imaging radar*. Springer. https://doi.org/10.1007/978-3-642-02020-9

Small, D. (2011). Flattening gamma: Radiometric terrain correction for SAR imagery. *IEEE Transactions on Geoscience and Remote Sensing*, 49(8), 3081–3093. https://doi.org/10.1109/TGRS.2011.2120616

Touzi, R., Lopes, A., Bruniquel, J., & Vachon, P. W. (1999). Coherence estimation for SAR imagery. *IEEE Transactions on Geoscience and Remote Sensing*, 37(1), 135–149. https://doi.org/10.1109/36.739146

U.S. Geological Survey. (2020). *PA_WesternPA_2019_D20* [Lidar point cloud]. 3D Elevation Program. https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/PA_WesternPA_2019_D20/

## Addendum: Why We Left Out the Beta Dates

NISAR's first images over the site, 11 dates from October 2025 to January 2026, came from NASA's early beta processing, and we tested whether they could still be used for relative comparisons. They cannot in their current form, for three reasons. First, their brightness is off by about 1 dB in HH and 2 dB in HV, and the error changes from date to date, so no season can be compared with another. Second, NASA placed them 2 to 4.6 meters off on the ground, about one pixel, which scrambles small targets; even after we placed them on the lidar ground ourselves, bright steady targets still read 1 to 3 dB dimmer than a year later, enough to fail the steadiness test. Third, the relative contrasts disagree with the later dates: pads read no darker than their surroundings in beta fall, against −0.13 dB in fall 2026. Every beta date is also a year earlier and mostly winter, so ground change and processing cannot be told apart.
