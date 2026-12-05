"""Design write-up v9 (2026-12-05): v8 plus five small fixes against the write-up rubric:
Venango County named; first and last date per track; how risk 1 is noticed; a reason for dropping
the exploratory findings; a link for Goodrich (2026).

Design write-up v8: v7 plus two edits from an outside reader (tracked changes in
Looking for Orphaned Wells from Orbit_HFS_Edits.docx, 2026-12-05, made on an older draft); the rest of
her edits were on sentences v7 had already rewritten.
  - para 2: the question "Does a well site show up in the signal at all?" replaced by why it would matter
  - L-band: "reaches" / "passes through" softened to "can"

Design write-up v7: v6 plus the consolidated reviewer revision brief (2026-12-05), in the author's voice.

v7 (2026-12-05): the user pasted a revision brief and asked for it in the write-up and product, in their voice.
Applied: scope (lidar exists; steel is calibration; fall 2027 and untouched blocks are confirmatory); 40 MHz cell
35-45 m2 and +7 to +9 dBsm clutter with the polarization each test targets; site-mode wording (HH/HV, no VV);
P05023->P05036 audit on buildings (first P05036 date in our stack is 23 Oct, not the brief's 21 Oct); HV noise
floor and ionosphere screens; datum chain (Geoid12B, ~33 m; already what _nisar_regeocode_lidar_9t.py does);
flattening in radar geometry merged into geocoding; power averaging; ring masking, paired block permutation,
pits against hollows; PS leveled on buildings, MiaplPy with noise-simulated cutoff; Ouchi (2004) is azimuth
sub-looks; stacking/DS/SBAS comparison; unwrapped vs wrapped closure; hillslopes as an artifact check; 3-class
labels; corner reflector needs; hypothetical mission physics (HH double bounce near Brewster, HH-VV phase,
swath/resolution trade); Section 7 maps the three oral requirements; Table 1 frames; ASF RSLC reference.
Not applied: tile IDs for the second and held-out blocks (not chosen yet, so not named). Canopy-height pad
stratification excluded, as the brief says. Inputs as v6.

Design write-up v6: v5 (methodology only) under the brief's six parts as section headings, plus the post-oral section.

Inputs : nisar/writeup/Looking for Orphaned Wells from Orbit_v3.docx   (user draft; read only: styles, title, Figure 1, Table 1)
         nisar/capstone-project-design-brief-1.pdf                    (design write-up: question, data, steps, checks,
                                                                       risks, plan, changes after the oral; 2-3 pages)
Output : nisar/writeup/Looking for Orphaned Wells from Orbit_v9.docx
Run    : python nisar/writeup/_make_orbit_design_v9.py

v6 revision (2026-12-04, later): back toward the 1 Dec talk. Table 2 is a plain Word grid table following the talk's
nine-step chain; "Getting the NISAR Data" covers ASF access, products, subset reads and the date limits; What Could Go Wrong
follows talk slide 9 (canopy decorrelation, terrain lighting as steel, too few dates, plus the three handled in the design).

v6 (2026-12-04): the user asked for the rubric layout: the six parts as headings and a short final section on what changed
after the oral and why. Text is v5's, with the rubric items v5 left implicit added (band reason, revisit, data link).

User request (2026-12-04): a new version that is methodology only, "not discussing what results we found, but how we would
approach this". v3 wording is kept wherever it describes method; v3's Results and Discussion are dropped. The three points
clarified at the oral (persistent scatterers, time series, a theoretical mission) each get their own subsection.
Expected-signal sizes are stated as design expectations. New references were checked against Crossref on 2026-12-04.
"""
import os
from pathlib import Path

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Inches

HERE = Path(__file__).resolve().parent
SRC = HERE / "Looking for Orphaned Wells from Orbit_v3.docx"
OUT = Path(os.environ.get("V9_OUT", HERE / "Looking for Orphaned Wells from Orbit_v9.docx"))

d = docx.Document(SRC)
body = d.element.body
kids = [k for k in body.iterchildren() if not k.tag.endswith("sectPr")]
txt = lambda el: "".join(t.text or "" for t in el.iter(qn("w:t")))
title, author = kids[0], kids[1]
fig = next(k for k in kids if k.findall(".//" + qn("w:drawing")))
figcap = next(k for k in kids if txt(k).startswith("Figure 1."))
table1 = next(k for k in kids if k.tag == qn("w:tbl"))
t1cap = next(k for k in kids if txt(k).startswith("Table 1."))
refhead = next(k for k in kids if txt(k).strip() == "References")
keep = {id(x) for x in (title, author, fig, figcap, table1, t1cap, refhead)}
for k in kids:
    if id(k) not in keep:
        body.remove(k)
for r in docx.text.paragraph.Paragraph(author, d).runs:
    r.text = r.text.replace("November 2026", "December 2026")


def place(el):
    refhead.addprevious(el)
    return el


def P(text):
    p = d.add_paragraph(text)
    return place(p._p)


def H1(text):
    return place(d.add_heading(text, level=1)._p)


def H2(text):
    return place(d.add_heading(text, level=2)._p)


def border(cell, sides, fill=None):
    tcPr = cell._tc.get_or_add_tcPr()
    if fill:
        sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), fill)
        tcPr.append(sh)
    b = OxmlElement("w:tcBorders")
    for s in sides:
        e = OxmlElement(f"w:{s}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:space"), "0"); e.set(qn("w:color"), "000000")
        b.append(e)
    tcPr.append(b)


def T(rows, widths):
    """Plain Word grid table: single black lines on every cell, grey bold header, 9 pt, kept on one page."""
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    t.autofit = False
    for i, row in enumerate(rows):
        t.rows[i]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for j, text in enumerate(row):
            c = t.cell(i, j)
            c.width = Inches(widths[j])
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.keep_with_next = True   # whole table and its caption stay together
            r = p.add_run(text)
            r.font.size = Pt(9)
            r.bold = i == 0
            border(c, ["top", "left", "bottom", "right"], fill="D9D9D9" if i == 0 else None)
    for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(w * 1440)))
    return place(t._tbl)


def CAP(label, text):
    p = d.add_paragraph()
    r = p.add_run(f"{label}. "); r.bold = True; r.font.size = Pt(9.5)
    r = p.add_run(text); r.font.size = Pt(9.5)
    p.paragraph_format.space_after = Pt(6)
    return place(p._p)


# ------------------------------------------------------------------ Introduction (question, site, expected signal)
H1("1. Question and Site")
P("Hundreds of thousands of oil and gas wells have been drilled into the hills of western Pennsylvania since the mid-1800s, "
  "and many thousands were abandoned with no records and no one to plug them (Pennsylvania Department of Environmental "
  "Protection [PA DEP], n.d.). Airborne lidar can see old well sites through the canopy, and western Pennsylvania already "
  "has it. But lidar is flown only every several years, and most oil country has none.")
P("NISAR, the joint NASA and ISRO radar satellite, passes over the same ground every 12 days on each track, about every "
  "6 days with ascending and descending passes combined (NASA Jet Propulsion Laboratory, 2025). Its data is free, and its "
  "24-centimeter L-band wave can pass through leaves to the ground underneath. If it can pick up well sites, it would be a cheap way "
  "to back up lidar surveys and well-plugging programs.")
P("Our question: can NISAR pick up repeatable signatures at known well sites, and tell them apart from terrain, canopy and moisture, so it could add to lidar for monitoring or stand in where there is no lidar? Visible steel calibrates the test; it is not what we expect to discover.")
P("Every radar image is covered in speckle, the random grain from the reflectors inside each pixel (Richards, 2009). Against it, a pit or pad should differ from its surroundings by only a few tenths of a dB: darker in HV all year where canopy is gone, darker in leaf-off HH without the bounce between trunks and ground, and slightly brighter in a damp pit. L-band always mixes ground, canopy and moisture, so signals this small need hundreds of sites pooled. Steel is the exception, mainly in HH and the HH/HV ratio. NISAR’s 40 MHz resolution cell covers about 35 to 45 m², coarser than its 5 m pixel spacing, so a forest cell at −8 dB holds about +7 to +9 dBsm of clutter, and the canopy takes several more dB off anything under it. Only large hardware facing the right way, like a tank battery or pumpjack, would stand out on its own, best in leaf-off.")

H2("The Site and What Is There")
P("This paper builds on an earlier lidar study (Goodrich, 2026), where old well sites stand out as pits, flat pads cut into the hillside, and the roads between them. The PA DEP records are a poor guide: on our training block in Venango County (nine tiles, 17TPF619593 to 17TPF622596), only 25% of DEP well points fall inside a drawn pad. So we drew the 506 pits and 650 pads by hand in QGIS, and those would be the targets.")

# ------------------------------------------------------------------ Data
H1("2. Data")
P("Our test area is the training block, a 4.5 × 4.5 km square of the 2019 Western Pennsylvania lidar (U.S. Geological Survey, 2020), with 1,068 PA DEP well records (PA DEP, 2026). From 20 June to 16 November 2026 NISAR made 32 acquisitions across three tracks (Table 1; track 90, 20 June–11 November; 162, 25 June–16 November; 26, 28 June–7 November), each repeating every 12 days (Alaska Satellite Facility [ASF], 2026a, 2026b; https://search.asf.alaska.edu). We use L-band because its 24 cm wave can reach the ground under leaves, where C- and X-band stop in the canopy. Over our site NISAR runs in its 40 MHz HH/HV mode, with no VV: HH is more sensitive to the ground and trunk-ground bounce, HV to the canopy. NISAR looks left, so the descending track sees slopes from the west and the ascending tracks from the east; a hillside facing the radar comes back bright.")
cap = docx.text.paragraph.Paragraph(figcap, d)
for r in cap.runs[2:]:
    r._r.getparent().remove(r._r)
cap.runs[1].text = ("Our own NISAR product over the training block, 4.5 km across. (a) Lidar bare-earth hillshade. (b) HV "
                    "mean backscatter, track 162, 8 summer 2026 dates, placed on the lidar ground with our geocoder. "
                    "Valleys line up with the lidar. Pixels are 5 m apart, but each radar cell is coarser (about 6 by 7 m).")
P("To check the radar we would also use leaf-off imagery (Google, 2026) to label hardware, and daily rain and snow from four nearby NOAA stations (National Centers for Environmental Information, 2026).")

H2("Getting the NISAR Data")
P("NISAR data are free from ASF with a NASA Earthdata login. We use the Level-2 GSLC, already on NASA’s 5-meter map, and the Level-1 RSLC in radar geometry, which we place on the lidar ourselves. A full frame is 22.6 GB, so we read only the blocks covering our square over HTTPS, about 40 MB per channel per date. We use only dates from June 2026 on: the early test release drifts 1 to 3 dB between dates, February to May 2026 is held back for reprocessing, and the instrument was off 27 July to 10 August. NASA switched from provisional (P05023) to validated (P05036) processing in late October, so we would check brightness and phase across it on buildings. We also drop pads within 3 dB of the HV noise floor and screen for L-band’s ionosphere ramps.")

H2("The Time Series We Need")
P("The steel test rests on how steady a pixel is from date to date, and steadiness from 8 dates is uncertain by about a quarter, against an eighth from 30 (Ferretti et al., 2001, used 34). We would want 20 to 30 usable dates per track, about a year of passes; tracks cannot be pooled, since each sees the ground from its own angle. Leaf-off ground without snow gives only about 7 passes per track per year, so 20 leaf-off dates would take about three years.")

# ------------------------------------------------------------------ Methodology
H1("3. Processing Steps")
H2("Placing the Radar on the Ground")
P("NASA’s images sit about 10 meters off our lidar, because its elevation model (Copernicus GLO-30) sits partway up the canopy (Jet Propulsion Laboratory, 2024) and a side-looking radar turns height error into sideways shift (Richards, 2009). So we place every image on the lidar ground with our own geocoder, converting NAD83 and NAVD88 heights to the WGS84 ellipsoid (about 33 m of geoid plus the datum shift). While geocoding we flatten the terrain in radar geometry (Small, 2011) and average dates in power before converting to dB. Flattening assumes bare ground, so we check forested control slopes for leftover tilt.")
H2("Measuring a Site")
P("Each feature is compared with a ring around it, 10 to 30 meters out for pits and 20 to 60 for pads, sharing its slope, canopy and view angle. With about 32 pads per km², rings run into neighbors, so every mapped pad, pit, road, pipeline and buffered DEP point is masked out of every ring and control. Controls are outline copies dropped several hundred meters away, matched on slope and canopy for hardware, with unmatched copies for plain landform contrast. Pits are tested directly against natural hollows of the same size, which also hold moisture. The swap test shuffles 500 m blocks, each site paired with its own controls; about 80 blocks push the uncertainty toward 0.1 dB, and we would try other block sizes.")

H2("Persistent Scatterers and Other Time-Series Methods")
P("For steel, we would use the persistent scatterer approach of Ferretti et al. (2001): a pixel that stays bright and steady over many dates, as metal should. The amplitude half levels dates on buildings, never the forest, whose seasons would make steady metal look unsteady; our square has almost none, so we read a window over buildings just outside it. It keeps pixels varying by less than a quarter of their mean and three robust standard deviations above the 250-meter local median, and a pad counts as a hit if one sits within 5 meters. The phase half runs MiaplPy on the lined-up radar-geometry stack against a reference pixel on a building (Hooper et al., 2004; Mirzaee et al., 2023), with a cutoff from noise simulated for the same number of snow-free dates. On open pads we add an along-track split-look check (Ouchi et al., 2004).")
P("Other methods suit other targets. Stacking power keeps steel bright and cuts speckle on pits, but cannot tell steady phase or motion. Distributed-scatterer processing pools similar pixels across every date pair (Ferretti et al., 2011), holding phase on cleared pads, and picks them adaptively so nearby hardware is not blurred. SBAS (Berardino et al., 2002) holds coherence over broad hillslopes with short pairs, but blurs points, and at L-band short pairs carry a soil-moisture bias (De Zan et al., 2015). Unwrapped three-pair loops catch MintPy’s unwrapping jumps; wrapped loops measure that bias (Table 2).")
T([["Step", "Tool", "Key choice"],
   ["1. Find and fetch", "ASF search; Python, HTTPS", "Our square (40 MB); June 2026 on; log version, snow"],
   ["2. Geocode, flatten", "Our geocoder, RSLC (Small, 2011)", "Lidar on WGS84 ellipsoid; flatten; average power"],
   ["3. Align and audit", "Lidar prediction; buildings", "All dates within 2.5 m; version jumps; slope tilt"],
   ["4. Rings and controls", "Python; lidar canopy, slope", "Slope and canopy matched; wells, roads masked"],
   ["5. Steel candidates", "Python (Ferretti et al., 2001)", "Leveled on buildings; steadiness < 0.25; 3 SD bright"],
   ["6. Phase steadiness", "MiaplPy (Mirzaee et al., 2023)", "Building reference; ionosphere; simulated cutoff"],
   ["7. Hillslope check", "MintPy (Yunjun et al., 2019)", "Loop closure; line-of-sight geometry; artifacts only"],
   ["8. Statistics", "Block swap test, 5,000 swaps", "Each track alone; block sizes; pits against hollows"]],
  [1.35, 2.05, 3.3])
CAP("Table 2", "Processing chain from download to answer, with the tool and the choices that matter most at each step.")

# ------------------------------------------------------------------ Checks
H1("4. How We Would Check the Result")
P("The key check is pads labeled blind to the radar as visible hardware, no visible hardware or uncertain, on dated leaf-off imagery. Buildings check the 2026 placement in Week 1; an L-band corner reflector would need about 2 m legs, one per look direction, on snow-free ground. A second lidar block with more natural hollows tests pits against wet dips. With settings frozen, dry fall 2027 dates and untouched blocks then give an independent test. The design fails if steady bright pixels are no more common at hardware pads than at controls, if hits cluster on cut banks, or if hillslope phase follows atmosphere or soil moisture rather than each track’s view of the slope. Six months of forested L-band cannot measure creep, so hillslopes are only an artifact check.")

H1("5. What Could Go Wrong")
P("Three risks are handled above: wet ground posing as season (NOAA rain), DEP position error (drawn pads) and placement error (the 2.5 m rule). The first of three more is canopy decorrelation: wind moving branches between passes scrambles L-band phase, worst on track 162, whose 47° view crosses the most canopy. We would see it as low coherence at controls too. The fallback is brightness tests, with phase only on pads and slopes.")
P("The second is terrain lighting posing as steel: a cut bank facing the radar is bright and steady, like metal. Hits clustering on cut banks, or the two west-looking tracks disagreeing, would show it; the fallback is slope-matched controls and flattening (Small, 2011).")
P("The third is too few dates: the steadiness cutoff assumes 20 to 30, snow and frost cut winter passes, and fall has two or three per track. We test dropping each date and require agreement across tracks. The split-look check needs one image, but halves along-track resolution (3 dB more clutter) and fires on trunks, so it stays on open pads.")

# ------------------------------------------------------------------ Plan and mission
H1("6. Plan")
P("The eight-week plan starts 4 January 2027 on one laptop, under 10 GB, using snow-free passes on tracks 26, 90 and 162. Weeks 1–2: download, geocode, flatten, check placement. Week 3: blind labels. Week 4: steel and power stacking. Week 5: phase linking. Week 6: hillslopes. Week 7: held-out blocks and hollows. Week 8: write-up.")

H2("A Mission Built for Finding Wells")
P("A hypothetical mission built for wells would keep L-band but use up to the 85 MHz L-band allocation, for about 3 m resolution across track, and all four polarizations. Over moist soil a casing bounces back more in HH than VV near the Brewster angle, and an HH–VV phase difference near 180° separates that double bounce from a bare slope. One-meter resolution along track needs a short antenna and a swath under about 10 km, so covering whole counties often means about 4 meters (5 to 6 dB less clutter than NISAR) or a small constellation. A flight could test this sooner: NASA’s UAVSAR has all four polarizations on repeat passes (Rosen et al., 2006), flown with lidar and P-band, which reaches deeper into canopy, though ESA’s BIOMASS cannot image North America (Quegan et al., 2019). No orbital radar sees a cut, buried casing; aeromagnetic surveys can (Saint-Vincent et al., 2020).")

H1("7. What Changed After the Oral")
P("The oral asked for three things the first version left implicit: (1) our persistent scatterer workflow (Section 3); (2) how stacking, distributed scatterers and SBAS handle each target, and how many dates we need (Sections 2–3); and (3) a hypothetical mission for wells (Section 6). We dropped our exploratory findings, as 8 to 12 dates per track cannot support them; this paper is method only.")

# ------------------------------------------------------------------ references
# Table 1: frame number beside each track (from the stack index: 26 -> 68, 90 -> 22, 162 -> 23)
FRAMES = {"26": "68", "90": "22", "162": "23"}
for tr in table1.findall(qn("w:tr"))[1:]:
    t0 = next(tr.iter(qn("w:t")))
    if t0.text.strip() in FRAMES:
        t0.text = f"{t0.text.strip()} ({FRAMES[t0.text.strip()]})"
for el in list(refhead.itersiblings()):
    if el.tag == qn("w:p"):
        body.remove(el)
REFS = [
    [("Alaska Satellite Facility. (2026a). ", 0), ("NISAR Level-1 range-Doppler single-look complex (RSLC) products, processing versions P05023 and P05036", 1), (" [Data set]. NASA Earthdata. https://search.asf.alaska.edu", 0)],
    [("Alaska Satellite Facility. (2026b). ", 0), ("NISAR Level-2 geocoded single-look complex (GSLC) products, processing versions P05023 and P05036", 1), (" [Data set]. NASA Earthdata. https://search.asf.alaska.edu", 0)],
    [("Berardino, P., Fornaro, G., Lanari, R., & Sansosti, E. (2002). A new algorithm for surface deformation monitoring based on small baseline differential SAR interferograms. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 40", 1), ("(11), 2375–2383. https://doi.org/10.1109/TGRS.2002.803792", 0)],
    [("De Zan, F., Zonno, M., & López-Dekker, P. (2015). Phase inconsistencies and multiple scattering in SAR interferometry. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 53", 1), ("(12), 6608–6616. https://doi.org/10.1109/TGRS.2015.2444431", 0)],
    [("Ferretti, A., Prati, C., & Rocca, F. (2001). Permanent scatterers in SAR interferometry. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 39", 1), ("(1), 8–20. https://doi.org/10.1109/36.898661", 0)],
    [("Ferretti, A., Fumagalli, A., Novali, F., Prati, C., Rocca, F., & Rucci, A. (2011). A new algorithm for processing interferometric data-stacks: SqueeSAR. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 49", 1), ("(9), 3460–3470. https://doi.org/10.1109/TGRS.2011.2124465", 0)],
    [("Goodrich, C. (2026). ", 0), ("Morphological characterization of orphaned oil and gas well pits using airborne LiDAR in western Pennsylvania", 1), (" [Unpublished manuscript]. University of Houston. https://clgoodrich.github.io/remote_sensing_class/", 0)],
    [("Google. (2026). ", 0), ("Google Earth Pro", 1), (" [Historical leaf-off imagery]. https://www.google.com/earth/", 0)],
    [("Hooper, A., Zebker, H., Segall, P., & Kampes, B. (2004). A new method for measuring deformation on volcanoes and other natural terrains using InSAR persistent scatterers. ", 0), ("Geophysical Research Letters, 31", 1), ("(23), L23611. https://doi.org/10.1029/2004GL021737", 0)],
    [("Jet Propulsion Laboratory. (2024). ", 0), ("Copernicus DEM for NISAR v1.2", 1), (" [Data set]. NASA ASF DAAC. https://doi.org/10.5067/NIDEM-1", 0)],
    [("Mirzaee, S., Amelung, F., & Fattahi, H. (2023). Non-linear phase linking using joined distributed and persistent scatterers. ", 0), ("Computers & Geosciences, 171", 1), (", 105291. https://doi.org/10.1016/j.cageo.2022.105291", 0)],
    [("NASA Jet Propulsion Laboratory. (2025). ", 0), ("NASA-ISRO SAR (NISAR) mission science users' handbook", 1), (" (2nd ed.). NASA/JPL-Caltech. https://doi.org/10.48577/jpl.UD4HV3", 0)],
    [("National Centers for Environmental Information. (2026). ", 0), ("Global Historical Climatology Network – Daily", 1), (" [Data set]. NOAA. https://www.ncei.noaa.gov/access/services/data/v1", 0)],
    [("Ouchi, K., Tamaki, S., Yaguchi, H., & Iehara, M. (2004). Ship detection based on coherence images derived from cross correlation of multilook SAR images. ", 0), ("IEEE Geoscience and Remote Sensing Letters, 1", 1), ("(3), 184–187. https://doi.org/10.1109/LGRS.2004.827462", 0)],
    [("Pennsylvania Department of Environmental Protection. (n.d.). ", 0), ("Abandoned and orphan wells in Pennsylvania", 1), (". Retrieved November 29, 2026, from https://www.pa.gov/en/agencies/dep/programs-and-services/oil-and-gas/legacy-wells.html", 0)],
    [("Pennsylvania Department of Environmental Protection. (2026). ", 0), ("Oil Gas Locations - Conventional Unconventional", 1), (" [Data set, April 2026 release]. Pennsylvania Spatial Data Access (PASDA). https://www.pasda.psu.edu/uci/DataSummary.aspx?dataset=1088", 0)],
    [("Quegan, S., Le Toan, T., Chave, J., Dall, J., Exbrayat, J.-F., Minh, D. H. T., Lomas, M., D’Alessandro, M. M., Paillou, P., Papathanassiou, K., Rocca, F., Saatchi, S., Scipal, K., Shugart, H., Smallman, T. L., Soja, M. J., Tebaldini, S., Ulander, L., Villard, L., & Williams, M. (2019). The European Space Agency BIOMASS mission: Measuring forest above-ground biomass from space. ", 0), ("Remote Sensing of Environment, 227", 1), (", 44–60. https://doi.org/10.1016/j.rse.2019.03.032", 0)],
    [("Richards, J. A. (2009). ", 0), ("Remote sensing with imaging radar", 1), (". Springer. https://doi.org/10.1007/978-3-642-02020-9", 0)],
    [("Rosen, P. A., Hensley, S., Wheeler, K., Sadowy, G., Miller, T., Shaffer, S., Muellerschoen, R., Jones, C., Zebker, H., & Madsen, S. (2006). UAVSAR: A new NASA airborne SAR system for science and technology research. In ", 0), ("2006 IEEE Conference on Radar", 1), (" (pp. 22–29). https://doi.org/10.1109/RADAR.2006.1631770", 0)],
    [("Saint-Vincent, P. M. B., Sams, J. I., Hammack, R. W., Veloski, G. A., & Pekney, N. J. (2020). Identifying abandoned well sites using database records and aeromagnetic surveys. ", 0), ("Environmental Science & Technology, 54", 1), ("(13), 8300–8309. https://doi.org/10.1021/acs.est.0c00044", 0)],
    [("Small, D. (2011). Flattening gamma: Radiometric terrain correction for SAR imagery. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 49", 1), ("(8), 3081–3093. https://doi.org/10.1109/TGRS.2011.2120616", 0)],
    [("U.S. Geological Survey. (2020). ", 0), ("PA_WesternPA_2019_D20", 1), (" [Lidar point cloud]. 3D Elevation Program. https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/PA_WesternPA_2019_D20/", 0)],
    [("Yunjun, Z., Fattahi, H., & Amelung, F. (2019). Small baseline InSAR time series analysis: Unwrapping error correction and noise reduction. ", 0), ("Computers & Geosciences, 133", 1), (", 104331. https://doi.org/10.1016/j.cageo.2019.104331", 0)],
]
rh = docx.text.paragraph.Paragraph(refhead, d)
rh.paragraph_format.page_break_before = True
for ref in REFS:
    p = d.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.4)
    p.paragraph_format.first_line_indent = Inches(-0.4)
    p.paragraph_format.space_after = Pt(2)
    for text, ital in ref:
        r = p.add_run(text); r.italic = bool(ital); r.font.size = Pt(10)

# AI disclosure, one line after the references (the brief asks for it; references sit outside the page limit)
p = d.add_paragraph()
p.paragraph_format.space_before = Pt(8)
r = p.add_run("AI use. "); r.bold = True; r.font.size = Pt(10)
r = p.add_run("Claude (Anthropic) assisted with processing code, figures and helping me edit this writeup down to something tolerable."); r.font.size = Pt(10)

# Bonus product: full-page figure on its own page after the references, so the 3-page body is untouched.
# Page made by nisar/code/s7_analysis/_nisar_product_page_9t.py (data, dates, processing and limits on the page).
PRODUCT_PNG = HERE / "nisar_product_page_9t.png"
p = d.add_paragraph()
p.paragraph_format.page_break_before = True
p.alignment = 1
p.add_run().add_picture(str(PRODUCT_PNG), width=Inches(6.4))
p = d.add_paragraph()
p.alignment = 1
r = p.add_run("Bonus product. "); r.bold = True; r.font.size = Pt(9)
r = p.add_run("Our NISAR color image of the training block (HH/HV ratio and total echo). Caption is on the page."); r.font.size = Pt(9)

# ------------------------------------------------------------------ layout only
FIG_SCALE = 0.95
for sec in d.sections:
    sec.left_margin = sec.right_margin = Inches(0.9)
d.styles["Normal"].paragraph_format.space_after = Pt(2.5)
d.styles["Heading 1"].paragraph_format.space_before = Pt(7)
d.styles["Heading 2"].paragraph_format.space_before = Pt(4)
for el in fig.iter():
    if el.tag in (qn("wp:extent"), "{http://schemas.openxmlformats.org/drawingml/2006/main}ext"):
        el.set("cx", str(int(int(el.get("cx")) * FIG_SCALE))); el.set("cy", str(int(int(el.get("cy")) * FIG_SCALE)))
# Figure 1 beside the first part of the Data paragraph, Table 1 under that text, in a borderless two-cell table
data_p = next(p for p in d.paragraphs if p.text.startswith("Our test area is the training block"))
full = data_p.text
cut = full.index("We use L-band because")
data_p.runs[0].text = full[:cut].rstrip()
rest = d.add_paragraph(full[cut:])
fig_w = 3.6 * FIG_SCALE + 0.1
text_w = 8.5 - 1.8 - fig_w
tbl = d.add_table(rows=1, cols=2)
data_p._p.addprevious(tbl._tbl)
tbl._tbl.addnext(rest._p)
borders = OxmlElement("w:tblBorders")
for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
    e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "nil"); borders.append(e)
tbl._tbl.tblPr.append(borders)
mar = OxmlElement("w:tblCellMar")
for side in ("left", "right"):
    e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), "0"); e.set(qn("w:type"), "dxa"); mar.append(e)
tbl._tbl.tblPr.append(mar)
for gc, w in zip(tbl._tbl.tblGrid.findall(qn("w:gridCol")), (text_w, fig_w)):
    gc.set(qn("w:w"), str(int(w * 1440)))
left, right = tbl.rows[0].cells
tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
left.width, right.width = Inches(text_w), Inches(fig_w)
for cell, els in ((left, [data_p._p, table1, t1cap]), (right, [fig, figcap])):
    empty = cell.paragraphs[0]._p
    for el in els:
        cell._tc.append(el)
    cell._tc.remove(empty)
data_p.paragraph_format.right_indent = Inches(0.15)
T1W = [0.62, 0.85, 0.6, 0.45, 0.45]
t1mar = OxmlElement("w:tblCellMar")
for side in ("left", "right"):
    e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), "40"); e.set(qn("w:type"), "dxa"); t1mar.append(e)
table1.find(qn("w:tblPr")).append(t1mar)
for gc, w in zip(table1.find(qn("w:tblGrid")).findall(qn("w:gridCol")), T1W):
    gc.set(qn("w:w"), str(int(w * 1440)))
for tr in table1.findall(qn("w:tr")):
    for tc, w in zip(tr.findall(qn("w:tc")), T1W):
        tcw = tc.find(qn("w:tcPr")).find(qn("w:tcW")); tcw.set(qn("w:w"), str(int(w * 1440))); tcw.set(qn("w:type"), "dxa")
for t0 in t1cap.iter(qn("w:t")):
    if "NISAR tracks over the training block" in (t0.text or ""):
        t0.text = t0.text.replace("NISAR tracks over the training block", "NISAR tracks over the training block (frame in parentheses; Inc. is the incidence angle)")
HEAD1 = {"Looks toward": "Look", "Incidence": "Inc."}
for t0 in table1.findall(qn("w:tr"))[0].iter(qn("w:t")):
    if (t0.text or "").strip() in HEAD1:
        t0.text = HEAD1[t0.text.strip()]
for r_ in table1.iter(qn("w:r")):       # 9 pt throughout, so Table 1 clears Figure 1's caption in Word
    rpr = r_.find(qn("w:rPr"))
    if rpr is None:
        rpr = OxmlElement("w:rPr"); r_.insert(0, rpr)
    for tag in ("w:sz", "w:szCs"):
        e = rpr.find(qn(tag))
        if e is None:
            e = OxmlElement(tag); rpr.append(e)
        e.set(qn("w:val"), "18")
for kn in list(t1cap.iter(qn("w:keepNext"))):
    kn.getparent().remove(kn)

d.save(OUT)
print("wrote", OUT)
