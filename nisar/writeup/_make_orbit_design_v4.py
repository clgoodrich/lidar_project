"""Design write-up v4: rebuild "Looking for Orphaned Wells from Orbit" around the six parts of the CIVE 6359 capstone brief.

Inputs : nisar/writeup/Looking for Orphaned Wells from Orbit_v3.docx   (user draft; read only, used for styles, title and Figure 1)
         nisar/capstone-project-design-brief-1.pdf                    (the six required headings, 2-3 page limit, references extra)
         nisar/docs/NISAR_FINDINGS.md, nisar/docs/NISAR_METHODS.md     (every number below)
Output : nisar/writeup/Looking for Orphaned Wells from Orbit_v4.docx
Run    : python nisar/writeup/_make_orbit_design_v4.py

Why a rebuild and not an edit: the brief requires its six parts as section headings plus a "changes after the oral" section,
and v3 (Introduction / Data / Methodology / Results / Discussion) already filled 3 pages. v3 is never modified.
New references were checked against Crossref on 2026-12-04.
"""
import copy
from pathlib import Path

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Inches

HERE = Path(__file__).resolve().parent
SRC = HERE / "Looking for Orphaned Wells from Orbit_v3.docx"
OUT = HERE / "Looking for Orphaned Wells from Orbit_v4.docx"

d = docx.Document(SRC)
body = d.element.body
kids = [k for k in body.iterchildren() if not k.tag.endswith("sectPr")]
title, author, fig, figcap, refhead = kids[0], kids[1], kids[18], kids[19], kids[41]
keep = {id(title), id(author), id(fig), id(figcap), id(refhead)}
for k in kids:
    if id(k) not in keep:
        body.remove(k)

# author line: month of submission
for r in docx.text.paragraph.Paragraph(author, d).runs:
    r.text = r.text.replace("November 2026", "December 2026")


def place(el):
    refhead.addprevious(el)
    return el


def P(parts, size=None, after=None):
    """parts: str, or list of (text, bold) tuples."""
    p = d.add_paragraph()
    if isinstance(parts, str):
        parts = [(parts, False)]
    for text, bold in parts:
        r = p.add_run(text)
        r.bold = bold
        if size:
            r.font.size = Pt(size)
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    return place(p._p)


def H(text):
    return place(d.add_heading(text, level=1)._p)


def CAP(kind, text):
    p = d.add_paragraph()
    r = p.add_run(f"{kind}. ")
    r.bold = True
    r.font.size = Pt(9.5)
    r2 = p.add_run(text)
    r2.font.size = Pt(9.5)
    p.paragraph_format.space_after = Pt(6)
    return place(p._p)


def border(cell, sides):
    tcPr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for s in sides:
        e = OxmlElement(f"w:{s}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:space"), "0"); e.set(qn("w:color"), "1A1A1A")
        b.append(e)
    tcPr.append(b)


def T(rows, widths):
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    t.autofit = False
    for i, row in enumerate(rows):
        t.rows[i]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for j, txt in enumerate(row):
            c = t.cell(i, j)
            c.width = Inches(widths[j])
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            if i == 0:
                p.paragraph_format.keep_with_next = True
            r = p.add_run(txt)
            r.font.size = Pt(8.5)
            r.bold = i == 0
            if i == 0:
                border(c, ["top", "bottom"])
            elif i == len(rows) - 1:
                border(c, ["bottom"])
    grid = t._tbl.tblGrid
    for j, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[j] * 1440)))
    return place(t._tbl)


# ---------------------------------------------------------------- 1
H("1. Question and Site")
P([("Question. ", True), ("Can NISAR’s L-band radar detect the pits, pads and steel hardware of known oil and gas well "
   "sites under the forest of western Pennsylvania, well enough to justify searching for undocumented wells?", False)])
P("Thousands of wells in western Pennsylvania were abandoned with no one to plug them and no record of where they "
  "are (PA DEP, n.d.). Lidar finds their pits and pads through the canopy (Goodrich, 2026), but surveys are costly and "
  "rarely repeated; NISAR passes every 12 days per track, free (NASA JPL, 2025). Our site is the training block, a 4.5 × 4.5 km square in Venango County (lidar tiles 17TPF619593 "
  "to 17TPF622596): steep, incised valleys under closed deciduous forest, with 506 hand-drawn pits, 650 drawn pads and "
  "1,068 DEP well records. Only 25% of the DEP points fall inside a drawn pad (median 36 m from its edge), so the "
  "drawn features are the targets.")
P([("Expected signal. ", True),
   ("We expect backscatter differences between a feature and the ground around it, not motion. ", False),
   ("Pads: ", True),
   ("about 0.1 to 0.3 dB darker than the forest around them in dry, leaf-off HH, because a cleared pad lacks the "
    "trunk–ground double bounce of the trees. Our first pass measured −0.13 dB (95% interval −0.17 to −0.06) over "
    "650 pads. ", False),
   ("Pits: ", True), ("about 0.2 dB brighter in summer HV (measured +0.21 dB, +0.13 to +0.28, over 506 pits). ", False),
   ("Steel: ", True),
   ("a pixel that stays bright and steady across dates, a persistent scatterer. A 5 × 5 m forest pixel at −8 dB holds "
    "about +6 dBsm of clutter, so a target must reach roughly +13 to +16 dBsm to stand 7 dB above it: a tank battery "
    "or a large pumpjack, not a bare casing. ", False),
   ("Motion: ", True),
   ("none expected; our pit interferograms gave −0.24 mm against 5 to 6 mm of noise per date pair.", False)])
P([("Why L-band. ", True),
   ("The 24 cm wavelength passes through leaves to the ground and trunks, which C- and X-band do not (Le Toan et al., "
    "1992). Pit and pad signals are tenths of a dB against about 2.3 dB of speckle per pixel after 8 to 12 dates (Richards, "
    "2009), so they must be pooled over hundreds of sites; only steel could stand out at one site.", False)])

# ---------------------------------------------------------------- 2
H("2. Data")
P([("Radar. ", True),
   ("NISAR (NASA–ISRO), L-band at 1.239 GHz with 40 MHz bandwidth, HH and HV; NISAR collects no VV over North "
    "America. We use the Level-2 geocoded single-look complex product (GSLC, 5 m grid) for brightness and phase, and "
    "the Level-1 RSLC product to place images on lidar ground. All three tracks over the block are used "
    "(Table 1): 32 acquisitions from 20 June to 16 November 2026, a 12-day repeat on each track and about 6 days with "
    "all three combined, from the Alaska Satellite Facility (ASF, 2026; https://search.asf.alaska.edu). Earlier beta "
    "products, off by 1 to 2 dB, are not used.", False)])
T([["Track", "Pass", "Looks toward", "Incidence", "Dates (summer / fall)"],
   ["26", "Descending", "East", "41°", "8 (4 / 2)"],
   ["90", "Ascending", "West", "39°", "12 (8 / 2)"],
   ["162", "Ascending", "West", "47°", "12 (8 / 3)"]], [0.8, 1.2, 1.2, 1.0, 1.8])
CAP("Table 1", "NISAR tracks over the training block, 20 June to 16 November 2026. Summer is June to September; fall "
    "is 21 October to 30 November, after leaf drop. The remaining dates fall in early October, while leaves turn.")
place(fig)
for ext in list(fig.iter(qn('wp:extent'))) + list(fig.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}ext')):
    ext.set('cx', str(int(int(ext.get('cx')) * 0.72))); ext.set('cy', str(int(int(ext.get('cy')) * 0.72)))
place(figcap)
cap = docx.text.paragraph.Paragraph(figcap, d)
for r in cap.runs[1:]:
    r.text = ""
cap.runs[1].text = ("Bonus product, made by us. (a) Lidar bare-earth hillshade of the training block, 4.5 km across "
                    "(USGS, 2020). (b) NISAR GSLC HV mean backscatter, track 162, eight summer 2026 dates (June to "
                    "September), placed on the lidar ground with our own geocoder. Valleys and ridges line up, so the "
                    "placement works. Limits: speckle hides anything under tens of meters in one mean image, and "
                    "summer HV is dominated by leaves.")
P([("Supporting data. ", True),
   ("The 2019 Western Pennsylvania lidar (USGS, 2020) gives the bare-earth ground for placement and terrain "
    "correction; the pits and pads were drawn by hand from it in QGIS. DEP well locations come from PASDA (PA DEP, "
    "2026). Leaf-off imagery (Google, 2026) is used to label pads with and without visible hardware. Daily rain and "
    "snow come from four NOAA GHCN-Daily stations within a few kilometers (NOAA NCEI, 2026).", False)])
P([("The time series this design needs. ", True),
   ("The amplitude test for a persistent scatterer is amplitude dispersion: the spread of a pixel’s brightness "
    "across dates divided by its mean. Estimated from N dates, that spread is itself uncertain by roughly "
    "1/√(2(N−1)): about 27% at 8 dates, 21% at 12 and 13% at 30. Ferretti et al. (2001) used 34 dates. We therefore "
    "plan for 20 to 30 usable dates per track over at least a year, which the 12-day repeat supplies in 8 to 12 "
    "months. Tracks cannot be merged into one phase series, since each has its own "
    "geometry. The forest sets a tighter limit: leaf-off ground without snow lasts roughly from late October to early December and "
    "from late March through April, about 7 passes per track per year, so a 20-date leaf-off stack takes about three "
    "years. Our fall data hold 2 or 3 dates per track.", False)])

# ---------------------------------------------------------------- 3
H("3. Processing Steps")
P([("What we mean by persistent scatterers. ", True),
   ("Persistent-scatterer interferometry has two halves (Ferretti et al., 2000, 2001; Hooper et al., 2004). The "
    "amplitude half picks pixels whose brightness barely changes. The phase half confirms that their phase also stays "
    "steady once terrain, atmosphere and orbit error are removed. Our first pass ran only the amplitude half, because "
    "8 to 12 dates are too few for the phase half, so the pixels it found are candidates, not confirmed scatterers. "
    "Table 2 adds the phase half and two related methods. Distributed-scatterer processing (Ferretti et al., 2011) "
    "finds patches of similar ground and combines all their date pairs into one steady phase per date, called phase "
    "linking (Ansari et al., 2018). A cleared pad, about 70 pixels of grass and soil inside forest, is exactly such a "
    "patch. Small-baseline processing (SBAS; Berardino et al., 2002) averages neighboring pixels and uses only short "
    "date pairs. It suits regional motion, but averaging blurs a wellhead into the forest, and at L-band short pairs "
    "carry a soil-moisture phase bias (De Zan et al., 2015), so we use it only to check slopes and atmosphere. Pits, a few "
    "pixels across, suit none of the three and stay a brightness test.", False)])
T([["Step", "Tool", "Key choice"],
   ["1. Download GSLC and RSLC windows", "Our Python scripts (ASF search)",
    "Search all three ASF collections; drop dates before 1 June 2026"],
   ["2. Place on lidar ground", "Our geocoder on the lidar DEM",
    "Lidar ground, not GLO-30 (JPL, 2024), which sits in the canopy: 8–12 m shifts"],
   ["3. Level and flatten", "Python; terrain flattening (Small, 2011)",
    "Scale dates to the track median (removes a −0.3 dB processor step); divide out slope lighting"],
   ["4. Pit and pad brightness", "Python; matched swap test, 5,000 relabelings",
    "Rings 10–30 m (pits) and 20–60 m (pads); controls matched on canopy and slope"],
   ["5. Persistent-scatterer candidates", "Python",
    "Dispersion under 0.25 and at least 3 robust SD above the 250 m median, per track"],
   ["6. Polarimetric candidates", "Python (Navarro-Sanchez et al., 2010)",
    "The HH/HV mix that makes each pixel steadiest"],
   ["7. Phase steadiness, persistent and distributed", "MiaplPy (Mirzaee et al., 2023)",
    "Temporal-coherence threshold; pad pixels must group with the pad, not forest"],
   ["8. Slope and atmosphere check", "MintPy SBAS (Yunjun et al., 2019)",
    "12–36-day pairs; stable reference; creep must flip sign with aspect"],
   ["9. Pads against controls", "Python; swap test, sites held out by block",
    "Each track scored on its own; Bonferroni correction across all steel tests"]],
  [1.9, 2.0, 2.6])
CAP("Table 2", "Processing chain from download to answer. Steps 1 to 5 and 9 ran in our first pass; steps 6 to 8 "
    "are added by this design.")

# ---------------------------------------------------------------- 4
H("4. How We Would Check the Result")
P([("Independent checks. ", True),
   ("First, pads labeled with and without visible hardware from leaf-off imagery, drawn without looking at the radar; "
    "this is the only known answer a steel detector can be tested against. Second, a corner reflector at a surveyed "
    "point, which checks the placement (so far tested only against simulated radar, with 46 of 48 blocks within "
    "2.5 m) and gives a target of known brightness. Third, a second lidar block with more natural hollows: the 89 "
    "well-free hollows here read +0.09 dB in summer HV (95% interval −0.29 to +0.41), between zero and the pit value, "
    "so they cannot yet tell wells from wet dips. Fourth, a test stated before the data "
    "exist: pads should read darker than their controls on dry dates from September to November 2027.", False)])
P([("Results that would show the design fails. ", True),
   ("Steady bright pixels no more common at hardware pads than at controls after terrain flattening; candidates on "
    "the cut bank rather than the pad floor; or phase-confirmed scatterers no more common at pads than at controls. "
    "Our first pass already "
    "tripped the second warning. Matching controls on slope raised the pads’ lead to 5.5 percentage points (19.6% of "
    "469 pads against 14.1% of their controls held a steady bright pixel), and flattening cut it to 2.5 points "
    "(12.6% against 10.1%). Most of the apparent steel was a lit hillside.", False)])

# ---------------------------------------------------------------- 5
H("5. What Could Go Wrong")
T([["Risk", "How we would notice", "What we would do instead"],
   ["Too few dates, especially leaf-off",
    "Candidates change when one date is dropped; controls already hit 10 to 17% of the time",
    "Pool tracks for brightness only; sub-look coherence, which needs no long stack (Touzi et al., 1999); wait for "
    "2027 leaf-off dates"],
   ["Leaves and soil moisture decorrelate or bias the phase",
    "Low temporal coherence (track 162 is coherent over 39% of the block); per-date pad contrast follows rain "
    "(Spearman +0.63 over 32 dates)",
    "Score dry dates separately; phase linking over all pairs, not short pairs; leaf-off subsets"],
   ["Terrain lighting and placement mimic steel",
    "Pad lead shrinks after flattening; tracks disagree (track 162, at 47°, reverses); corner reflector offset",
    "Lidar placement and flattening; ascending and descending tracks must agree; count only pad-floor pixels"]],
  [1.6, 2.5, 2.4])
CAP("Table 3", "Three risks at the training block, each drawn from what the first pass showed.")
P("Behind all three sits a signal that may be below the noise: a 20 cm casing 1 m high returns roughly +4 dBsm, "
  "under the clutter of one forest pixel. If Section 4’s checks fail, the design falls back to pooled pit and pad "
  "brightness, which marks well-site ground, not hardware.")

# ---------------------------------------------------------------- 6
H("6. Plan")
P([("Eight weeks from 4 January 2027, ", True),
   ("on the archive up to then (about 12 dates on track 26, 16 on tracks 90 and 162). Week 1 (4–8 Jan): download, "
    "rebuild the date ledger, place on lidar ground. Week 2 (11–15 Jan): leveling, flattening, snow checks. Week 3 "
    "(18–22 Jan): label pads with and without hardware from leaf-off imagery, blind to the radar. Week 4 (25–29 Jan): "
    "persistent-scatterer and polarimetric candidates. Week 5 (1–5 Feb): MiaplPy phase linking. Week 6 (8–12 Feb): "
    "MintPy slope and atmosphere check; install the corner reflector. Week 7 (15–19 Feb): pads against controls, "
    "held-out blocks, drop-one-date tests. Week 8 (22–26 Feb): write-up, and state the fall 2027 dry-date test in "
    "advance.", False)])
P([("Needs. ", True),
   ("About 40 MB per polarization per date of GSLC windows plus RSLC windows, under 10 GB in all, on a laptop, "
    "with Python, our geocoder, MiaplPy, MintPy and QGIS.", False)])
P([("A mission built for this problem. ", True),
   ("A mission built for well sites would "
    "keep L-band for the canopy but use the full 85 MHz L-band allocation (1215–1300 MHz) instead of 40 MHz, giving "
    "about 1.8 m slant-range and 2.7 m ground-range resolution at 40°, with spotlight imaging to about 1 m along "
    "track; the allocation caps L-band ground resolution near there. It would collect all four polarizations, so VV "
    "can test a vertical casing directly and the HH–VV phase difference can separate a pipe–ground corner from a lit "
    "slope. It would repeat every 4 to 6 days from ascending and descending orbits, doubling leaf-off dates to about "
    "14 per track per year and keeping phase steady under leaves, and would target oil and gas counties that already "
    "have lidar, for two or more years, with corner reflectors for calibration. Its 2.7 × 1 m pixels cut the forest "
    "clutter to about −4 dBsm, so a target needs about +3 to +6 dBsm: tank batteries and pumpjacks clearly, a bare "
    "casing only marginally. No radar can see a casing that has been cut and buried.", False)])

# ---------------------------------------------------------------- 7
H("7. What Changed After the Oral")
P("In the oral on 1 December we clarified three points, now stated in the write-up: what our persistent scatterers "
  "are, amplitude candidates only, with the phase step, distributed scatterers and SBAS placed in the chain "
  "(Section 3); the time series the design needs (Section 2); and a theoretical mission for compact targets under "
  "forest, which separates what NISAR cannot do from what radar cannot do (Section 6).")

# ---------------------------------------------------------------- references
for el in list(body.iterchildren()):
    pass
REFS = [
    [("Alaska Satellite Facility. (2026). ", 0), ("NISAR Level-2 geocoded single-look complex (GSLC) and Level-1 RSLC products, processing versions P05023 and P05036", 1), (" [Data set]. NASA Earthdata. https://search.asf.alaska.edu", 0)],
    [("Ansari, H., De Zan, F., & Bamler, R. (2018). Efficient phase estimation for interferogram stacks. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 56", 1), ("(7), 4109–4125. https://doi.org/10.1109/TGRS.2018.2826045", 0)],
    [("Berardino, P., Fornaro, G., Lanari, R., & Sansosti, E. (2002). A new algorithm for surface deformation monitoring based on small baseline differential SAR interferograms. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 40", 1), ("(11), 2375–2383. https://doi.org/10.1109/TGRS.2002.803792", 0)],
    [("De Zan, F., Zonno, M., & López-Dekker, P. (2015). Phase inconsistencies and multiple scattering in SAR interferometry. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 53", 1), ("(12), 6608–6616. https://doi.org/10.1109/TGRS.2015.2444431", 0)],
    [("Ferretti, A., Prati, C., & Rocca, F. (2000). Nonlinear subsidence rate estimation using permanent scatterers in differential SAR interferometry. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 38", 1), ("(5), 2202–2212. https://doi.org/10.1109/36.868878", 0)],
    [("Ferretti, A., Prati, C., & Rocca, F. (2001). Permanent scatterers in SAR interferometry. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 39", 1), ("(1), 8–20. https://doi.org/10.1109/36.898661", 0)],
    [("Ferretti, A., Fumagalli, A., Novali, F., Prati, C., Rocca, F., & Rucci, A. (2011). A new algorithm for processing interferometric data-stacks: SqueeSAR. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 49", 1), ("(9), 3460–3470. https://doi.org/10.1109/TGRS.2011.2124465", 0)],
    [("Goodrich, C. (2026). ", 0), ("Morphological characterization of orphaned oil and gas well pits using airborne LiDAR in western Pennsylvania", 1), (" [Unpublished manuscript]. University of Houston.", 0)],
    [("Google. (2026). ", 0), ("Google Earth Pro", 1), (" [Historical leaf-off imagery]. https://www.google.com/earth/", 0)],
    [("Hooper, A., Zebker, H., Segall, P., & Kampes, B. (2004). A new method for measuring deformation on volcanoes and other natural terrains using InSAR persistent scatterers. ", 0), ("Geophysical Research Letters, 31", 1), ("(23), L23611. https://doi.org/10.1029/2004GL021737", 0)],
    [("Jet Propulsion Laboratory. (2024). ", 0), ("Copernicus DEM for NISAR v1.2", 1), (" [Data set]. NASA ASF DAAC. https://doi.org/10.5067/NIDEM-1", 0)],
    [("Le Toan, T., Beaudoin, A., Riom, J., & Guyon, D. (1992). Relating forest biomass to SAR data. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 30", 1), ("(2), 403–411. https://doi.org/10.1109/36.134089", 0)],
    [("Mirzaee, S., Amelung, F., & Fattahi, H. (2023). Non-linear phase linking using joined distributed and persistent scatterers. ", 0), ("Computers & Geosciences, 171", 1), (", 105291. https://doi.org/10.1016/j.cageo.2022.105291", 0)],
    [("NASA Jet Propulsion Laboratory. (2025). ", 0), ("NASA-ISRO SAR (NISAR) mission science users' handbook", 1), (" (2nd ed.). NASA/JPL-Caltech. https://doi.org/10.48577/jpl.UD4HV3", 0)],
    [("National Centers for Environmental Information. (2026). ", 0), ("Global Historical Climatology Network – Daily, stations US1PAVN0036, USC00368888, USC00368873, USC00363028", 1), (" [Data set]. NOAA. https://www.ncei.noaa.gov/access/services/data/v1", 0)],
    [("Navarro-Sanchez, V. D., Lopez-Sanchez, J. M., & Vicente-Guijalba, F. (2010). A contribution of polarimetry to satellite differential SAR interferometry: Increasing the number of pixel candidates. ", 0), ("IEEE Geoscience and Remote Sensing Letters, 7", 1), ("(2), 276–280. https://doi.org/10.1109/LGRS.2009.2033013", 0)],
    [("Pennsylvania Department of Environmental Protection. (n.d.). ", 0), ("Abandoned and orphan wells in Pennsylvania", 1), (". Retrieved November 29, 2026, from https://www.pa.gov/en/agencies/dep/programs-and-services/oil-and-gas/legacy-wells.html", 0)],
    [("Pennsylvania Department of Environmental Protection. (2026). ", 0), ("Oil Gas Locations - Conventional Unconventional", 1), (" [Data set, April 2026 release]. Pennsylvania Spatial Data Access (PASDA). https://www.pasda.psu.edu/uci/DataSummary.aspx?dataset=1088", 0)],
    [("Richards, J. A. (2009). ", 0), ("Remote sensing with imaging radar", 1), (". Springer. https://doi.org/10.1007/978-3-642-02020-9", 0)],
    [("Small, D. (2011). Flattening gamma: Radiometric terrain correction for SAR imagery. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 49", 1), ("(8), 3081–3093. https://doi.org/10.1109/TGRS.2011.2120616", 0)],
    [("Touzi, R., Lopes, A., Bruniquel, J., & Vachon, P. W. (1999). Coherence estimation for SAR imagery. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 37", 1), ("(1), 135–149. https://doi.org/10.1109/36.739146", 0)],
    [("U.S. Geological Survey. (2020). ", 0), ("PA_WesternPA_2019_D20", 1), (" [Lidar point cloud]. 3D Elevation Program. https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/PA_WesternPA_2019_D20/", 0)],
    [("Yunjun, Z., Fattahi, H., & Amelung, F. (2019). Small baseline InSAR time series analysis: Unwrapping error correction and noise reduction. ", 0), ("Computers & Geosciences, 133", 1), (", 104331. https://doi.org/10.1016/j.cageo.2019.104331", 0)],
]
# the references heading starts a new page, so references sit outside the 3-page body
rh = docx.text.paragraph.Paragraph(refhead, d)
rh.paragraph_format.page_break_before = True
for r in rh.runs:
    r.bold = True
for ref in REFS:
    p = d.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.4)
    p.paragraph_format.first_line_indent = Inches(-0.4)
    p.paragraph_format.space_after = Pt(2)
    for text, ital in ref:
        r = p.add_run(text)
        r.italic = bool(ital)
        r.font.size = Pt(10)

p = d.add_paragraph()
p.paragraph_format.space_before = Pt(8)
r = p.add_run("AI use. "); r.bold = True; r.font.size = Pt(10)
r = p.add_run("Claude (Anthropic) assisted with processing code, figures and editing of this write-up."); r.font.size = Pt(10)
d.save(OUT)
print("wrote", OUT)
