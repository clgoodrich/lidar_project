# Looking for Orphaned Wells from Orbit: NISAR L-Band Radar at Known Well Sites in Western Pennsylvania

Colton Goodrich, University of Houston, November 2026

## Introduction

Our lidar work showed that old well sites leave clear marks on the ground. Pads, pits, and access roads are all visible once the canopy is stripped away. However, a lidar survey is flown once, and flying it again is expensive. NISAR, the joint NASA and ISRO radar satellite, passes over the same ground every 12 days, and its data are free. Its L-band signal has a wavelength of about 24 centimeters, long enough to pass through leaves and bounce off the ground underneath. Does a well site show up in that signal at all?

We decided to test this at sites we already know before trying to find anything new. If the radar cannot see a marker at a known well, we certainly cannot use that marker to find an unknown one. Our test area is tile 9t in Venango County, a 4.5 × 4.5 km lidar tile with 506 mapped pits, 650 mapped pads, and 1,068 Pennsylvania Department of Environmental Protection (PA DEP) well records.

Every radar image is covered in speckle, a random grain from the many small reflectors inside each pixel. Even after averaging 8 to 12 dates, ground brightness still varies by about 2.3 dB (one robust standard deviation) around its local median, while a pit or pad is expected to differ from its surroundings by only a few tenths of a dB. In simple terms, the signal we are looking for is about ten times smaller than the background scatter. The only way around this is to pool hundreds of sites and look for a consistent lean. Steel is the exception, since a wellhead, casing, or tank was expected to return a strong, steady echo several dB brighter than the ground around it.

## Data

We used every usable NISAR date over the tile from 20 June to 16 November 2026, which comes to 32 acquisitions across three tracks (Table 1). Each has two polarizations at 5-meter spacing. HH is transmitted and received horizontally and favors the ground, while HV is transmitted horizontally and received vertically and favors the canopy. NISAR looks to the left of its flight path, so on the descending track it sits west of the tile and sees slopes from the west, while on the two ascending tracks it sees them from the east. A hillside facing the radar comes back bright, and the same hillside seen from the other side comes back dark. NASA also changed its processor in late October; because every measurement subtracts nearby ground from the same image, a uniform calibration shift cancels.

Table 1. NISAR tracks over tile 9t.

| Track | Pass | Looks toward | Incidence | Dates |
|---|---|---|---|---|
| 26 | Descending | East | 41° | 8 |
| 90 | Ascending | West | 39° | 12 |
| 162 | Ascending | West | 47° | 12 |

### Can the Radar See the Ground?

We never measured penetration directly, but three things in our data point the same way. When we lined the radar up against the lidar terrain, the hills and valleys matched best with the reflecting surface at about a tenth of canopy height, roughly 2 meters up in these stands. Ground under closed canopy is also barely brighter than open ground (AUC 0.50 to 0.56, where 0.5 means no difference), although most "open" pixels on 9t are small gaps still influenced by surrounding trees. Likewise, the summer-to-fall change under closed canopy was no different from the change over open ground (AUC 0.48 to 0.52). This fits the physics. Leaves are a few centimeters across, so the 24-centimeter wave passes them, while trunks and branches scatter it all year. The radar does reach the ground, but every pixel also carries trunk echo that dilutes a small change on the surface.

## Methodology

### Placing the Radar on the Ground

NASA's images did not line up with our lidar; they were off by 8 to 12 meters. NASA places each pixel using a global elevation model that sits partway up the canopy rather than on the ground. Because the radar views the ground from the side, a height error shifts a pixel horizontally by that error divided by the tangent of the incidence angle, on flat ground as well as on slopes. A pit is only a few pixels wide, so at that offset we would have been measuring rims and forest. We wrote our own geocoder that places every image on the lidar ground surface, and a later review caught and fixed a second, 1.3-meter error from a datum mismatch.

### Measuring a Site

Each feature is compared with a ring of ground around it, 10 to 30 meters out for pits and 20 to 60 meters out for pads. The ring captures the surrounding slope, canopy, and viewing angle, so subtracting it removes most of what is not the feature. We then do the same at five control spots, copies of the outline dropped 150 to 600 meters away on ground with no mapped well features. If pads are really different, they should lean further from their rings than the control spots do. For seasonal effects we scored each date separately, since a single rainy day moves every pad at once.

For steel we used the persistent scatterer approach of Ferretti et al. (2001). A persistent scatterer is a pixel whose echo stays bright and steady over many dates, which is how steel behaves and how forest does not. We kept pixels that were steady (amplitude varying by less than a quarter of its mean) and bright (three robust standard deviations above the 250-meter local median). A pad or well counted as a hit if one of these pixels sat within 6 meters of it.

### Tightening the Controls

The first run gave four results worth chasing: pads seemed to hold slightly more steel than control spots, pads lost coherence more often than chance, pads were darker in fall, and pits were brighter in summer. The pad results made us suspicious of our control spots. A well pad is a flat bench cut into a hill, and our control spots were matched on canopy but not on slope, which alone changes how bright the ground looks.

So we rebuilt the test in three ways. First, we re-picked the control spots to match each pad on both canopy and slope. Second, we used the lidar terrain to predict how brightly each pixel is lit and divided that out, which removes the bright faces of hills. Third, we scored each track on its own, since the tracks differ in look direction and incidence angle. We also tried two filters meant to separate steel from bright forest: the HH/HV ratio, since steel returns mostly like-polarized energy, and sub-look coherence, since a single hard target stays coherent across parts of the radar bandwidth while forest does not.

The pit result raised its own question. Pits might be brighter in summer simply because they are dips that hold moisture. To check, we searched the lidar for natural hollows of the same size and depth well away from any well, pit, pad, or road, and found 90.

## Results

Table 2. First run versus stricter controls. Ranges give the spread across the stricter variants (slope-matched, terrain-corrected, per track).

| Test | First run | Stricter controls | Reading |
|---|---|---|---|
| Steel at pads | 19.3% vs 16.6%, *p* = 0.12 | Slope-matched 19.6% vs 14.1%, *p* = 0.0009; terrain-corrected 12.6% vs 10.1%, *p* = 0.065 | Gap mostly from lit slopes; small residual |
| Steel by track | Pooled | Tracks 26 and 90 favor pads; track 162 (47°) reverses | Depends on incidence angle |
| Pad coherence | 220 vs 182 drops, *p* = 0.007 | 205 vs 182, *p* = 0.056 | Borderline |
| Pads, fall HH | −0.15 dB | −0.12 to −0.13 dB | Persists |
| Pits, summer HV | +0.16 dB | +0.16 to +0.21 dB | Persists |
| Hollows, summer HV | Not tested | +0.09 dB (95% CI −0.29 to +0.41) | Cannot separate from pits or zero |

Matching on slope made the pads look better at first. Once the bright hillsides were divided out, the gap shrank from 5.5 to 2.5 percentage points. Steel on the flat part of a pad would have survived that correction, so most of what we saw was the lit slope beside the pad. The residual is borderline, about as strong as the coherence result, and could be cut-bank brightening the correction missed or a few pads with hardware. The track split points the same way. Tracks 90 and 162 look in the same direction, yet only 162, the most oblique track, reverses, which points to an incidence-angle or canopy-path effect rather than steel on the surface.

Pad coherence fell to borderline, while both seasonal effects persisted. The hollows landed between zero and the pit value, with a 95% confidence interval wide enough to include both, so the test could not tell us whether the pit signal is about wells or about dips.

## Discussion

### What Did Not Work

Steel detection did not work at pads or at DEP wells, and neither filter found anything. The DEP-point test could not rule out wellhead steel on its own, because DEP points sit a median 36 meters from the nearest mapped pad edge, far outside the 6-meter hit radius. The building check we hoped would confirm our placement also failed, since 8 of the 9 usable buildings sit outside the lidar coverage.

### Limitations

Only 469 of the 650 pads had five slope-matched control spots, and the ones that dropped out are likely the steepest. NISAR collects no VV polarization over North America, and a vertical casing couples weakly to HH. The stack is also short, 8 to 12 dates per track, below the 20 to 30 dates usually used for persistent-scatterer screening. Most importantly, nothing here has been checked against hardware on the ground. We can say pads and pits differ from chance, but we cannot point to a pad and say it has a pumpjack on it.

## Future Work

The biggest gap is a labeled set of pads with and without hardware from leaf-off aerial imagery, so a steel detector can be tested against a known answer. A second lidar tile would supply enough natural hollows to settle the pit question. A corner reflector, a metal target at a known position, would check our placement. Dry dates in fall 2027 would tell us how much of the pad darkening is season and how much is wet ground.

## Conclusion

NISAR does not see well hardware on tile 9t. What first looked like steel at pads was mostly the bright faces of the hills they are cut into. Two signals did persist under every control we tried: pads read darker in fall and pits read brighter in summer. Whether the pit signal belongs to wells or to any wet dip in the ground is still open.

## References

Ferretti, A., Prati, C., & Rocca, F. (2001). Permanent scatterers in SAR interferometry. *IEEE Transactions on Geoscience and Remote Sensing*, 39(1), 8–20.
