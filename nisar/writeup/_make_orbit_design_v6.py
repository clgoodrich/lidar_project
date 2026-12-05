"""Design write-up v6: v5 (methodology only) under the brief's six parts as section headings, plus the post-oral section.

Inputs : nisar/writeup/Looking for Orphaned Wells from Orbit_v3.docx   (user draft; read only: styles, title, Figure 1, Table 1)
         nisar/capstone-project-design-brief-1.pdf                    (design write-up: question, data, steps, checks,
                                                                       risks, plan, changes after the oral; 2-3 pages)
Output : nisar/writeup/Looking for Orphaned Wells from Orbit_v6.docx
Run    : python nisar/writeup/_make_orbit_design_v6.py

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
OUT = Path(os.environ.get("V6_OUT", HERE / "Looking for Orphaned Wells from Orbit_v6.docx"))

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
P("Hundreds of thousands of oil and gas wells have been drilled into the hills and mountains of western Pennsylvania "
  "since the mid-1800s. Many thousands of those were untracked, undocumented, and abandoned. This left them with no one "
  "to plug them or even any records of where they are located (Pennsylvania Department of Environmental Protection "
  "[PA DEP], n.d.). Airborne lidar can see them through the canopy. Knowing the location of these wells is important in "
  "potentially monitoring for groundwater contamination and methane leakage. But running lidar surveys is "
  "time-consuming and expensive.")
P("NISAR, the joint NASA and ISRO radar satellite, however, passes over the same ground every 12 days on each track, "
  "and with ascending and descending passes combined, about every 6 days (NASA Jet Propulsion Laboratory, 2025). Its "
  "data is free, and the L-band signal has a wavelength of 24 centimeters, long enough to pass through leaves and bounce "
  "off the ground underneath. Does a well site show up in the signal at all?")
P("Our question: can NISAR detect the pits, pads and steel hardware of known well sites under the forest of western Pennsylvania reliably enough to justify searching for wells nobody has recorded? We would start at annotated locations, because if the radar cannot see a marker at a known location, it cannot be trusted to find an unknown one.")
P("Every radar image is covered in speckle, the random grain from the reflectors inside each pixel (Richards, 2009), and against it we expect a pit or a pad to differ from its surroundings by only a few tenths of a dB: a cleared pad should read darker after leaf drop, lacking the bounce between trunks and ground that the forest gives, and a pit may read brighter where its banks and damp floor scatter more. Signals that small can only be seen by pooling hundreds of sites. Steel is the exception: a 5 × 5 m forest pixel holds about +6 dBsm of clutter, so a tank battery or large pumpjack returning +13 to +16 dBsm would stand out on its own as a strong, steady echo. A bare casing would not.")

H2("The Site and What Is There")
P("This paper builds on an earlier lidar study (Goodrich, 2026). On bare-earth lidar, old well sites stand out as pits, flat pads cut into the hillside, and the roads and drainage between them. The PA DEP well records are a poor guide: on our training block (nine tiles, 17TPF619593 to 17TPF622596), only 25% of DEP well points fall inside a drawn pad, and the median point sits 36 meters from the nearest pad edge. So we drew the 506 pits and 650 pads by hand in QGIS, and those features, rather than the DEP points, would be the targets.")

# ------------------------------------------------------------------ Data
H1("2. Data")
P("Our test area is the training block, a 4.5 × 4.5 km square of the 2019 Western Pennsylvania lidar (U.S. Geological Survey, 2020), with 1,068 PA DEP well records (PA DEP, 2026). We would use every NISAR date available; from the 20th of June to 16th November 2026 that comes to 32 acquisitions across three tracks (Table 1), repeating every 12 days on each track, from the Alaska Satellite Facility (ASF, 2026; https://search.asf.alaska.edu). We use L-band because its 24 cm wave reaches the ground under leaves, where C- and X-band stop in the canopy. Each image has two polarizations at 5-meter spacing: HH favors the ground and HV the canopy; over North America NISAR records no VV. NISAR looks to the left of its flight path, so the descending track sees slopes from the west and the two ascending tracks from the east; a hillside facing the radar comes back bright.")
cap = docx.text.paragraph.Paragraph(figcap, d)
for r in cap.runs[2:]:
    r._r.getparent().remove(r._r)
cap.runs[1].text = ("Our own NISAR product over the training block, 4.5 km across. (a) Lidar bare-earth hillshade. (b) HV "
                    "mean backscatter, track 162, 8 summer 2026 dates, placed on the lidar ground with our geocoder. "
                    "Valleys line up with the lidar; speckle hides anything under tens of meters.")
P("To check the radar we would also use leaf-off imagery (Google, 2026) to label pads with and without visible hardware, and daily rain and snow from four NOAA stations nearby (National Centers for Environmental Information, 2026).")

H2("Getting the NISAR Data")
P("NISAR data are free from the Alaska Satellite Facility with a NASA Earthdata login. We use two products: the Level-2 geocoded single-look complex (GSLC), already on NASA’s 5-meter map, with phase as well as brightness, and the Level-1 radar-geometry product (RSLC), which we place on the lidar ourselves. A full frame is 22.6 GB, so we read over HTTPS only the compressed blocks covering our square, about 40 MB per channel per date. Access also limits the series. We use only dates from June 2026 on: NASA’s early test release (October 2025 to January 2026) drifts in brightness by 1 to 3 dB from date to date, the February to May 2026 L-band data are held back for reprocessing in 2027, and the instrument was off from 27 July to 10 August. NASA’s 23 October processor change (P05023 to P05036) shifts calibration evenly, which subtracting nearby ground cancels.")

H2("The Time Series We Need")
P("The steel test rests on how steady a pixel is from date to date, and steadiness measured from 8 dates is itself uncertain by about a quarter, against an eighth from 30 (Ferretti et al., 2001, used 34). We would want 20 to 30 usable dates on each track, about a year of NISAR passes. Tracks cannot be pooled, since each sees the ground from its own angle. The forest is the tighter limit: leaf-off ground without snow lasts only from late October to early December and from late March through April, about 7 passes per track per year, so 20 leaf-off dates would take about three years.")

# ------------------------------------------------------------------ Methodology
H1("3. Processing Steps")
H2("Placing the Radar on the Ground")
P("NASA’s images sit around 10 meters off our lidar, because they are placed on a global elevation model (Copernicus GLO-30) that sits partway up the canopy (Jet Propulsion Laboratory, 2024), and a radar viewing from the side shifts a pixel sideways by any height error (Richards, 2009). Our pits are only a few pixels wide, so we place every image on the lidar ground surface with our own geocoder and fix the datum mismatch.")
H2("Measuring a Site")
P("Each feature is compared with a ring of ground around it, 10 to 30 meters out for pits and 20 to 60 meters for pads. The ring shares the feature’s slope, canopy and view angle, so subtracting it cancels most brightness unrelated to the feature. We would do the same at control spots, copies of the outlines dropped several hundred meters away. A pad is a flat bench cut into a hill, so its control spots must match it on slope as well as canopy, and we would divide out how brightly the lidar terrain is lit (Small, 2011). Because pits might be brighter simply as hollows that hold moisture, we would also measure natural hollows of the same size away from any well.")

H2("What Our Persistent Scatterers Are")
P("For steel, we would use the persistent scatterer approach of Ferretti et al. (2001): a pixel that stays bright and steady over many dates, as exposed metal well equipment should. The search has two halves. The amplitude half keeps pixels that are steady (amplitude varying by less than a quarter of its mean) and bright (three robust standard deviations above the 250-meter local median), and a pad counts as a hit if one sits within 5 meters of it. These are only candidates. The phase half checks that a candidate’s phase also stays steady once terrain, atmosphere and orbit error are removed (Hooper et al., 2004), and needs about 20 dates per track. We would also check that a candidate agrees across two halves of the radar bandwidth, as a single hard target should (Ouchi et al., 2004).")
P("Distributed-scatterer processing links every date pair over a patch of similar ground into one phase per date (Ferretti et al., 2011), which suits a cleared pad. Small-baseline processing (SBAS; Berardino et al., 2002) averages neighbors over short pairs; it blurs a wellhead into the forest, and at L-band short pairs carry a soil-moisture bias (De Zan et al., 2015), so we would use it only for hillslopes. Pits are too small for all three and stay a brightness test (Table 2).")
T([["Step", "Tool", "Key choice"],
   ["1. Find and fetch", "ASF search; Python, HTTPS", "Our square only (40 MB, not 22.6 GB); June 2026 on"],
   ["2. Place on lidar", "Our geocoder, Level-1 RSLC", "Lidar ground, not GLO-30; fix the 1.3 m datum offset"],
   ["3. Align", "Radar predicted from lidar", "Every date and track within 2.5 m, half a pixel"],
   ["4. Ring and controls", "Python; lidar canopy, slope", "Controls matched on slope and canopy"],
   ["5. Flatten terrain", "Lidar terrain (Small, 2011)", "Divide out lit slopes; drop shadow and layover"],
   ["6. Steel candidates", "Python (Ferretti et al., 2001)", "Dates leveled; steadiness < 0.25; 3 robust SD bright"],
   ["7. Phase steadiness", "MiaplPy (Mirzaee et al., 2023)", "Temporal-coherence threshold, each track alone"],
   ["8. Hillslope check", "MintPy (Yunjun et al., 2019)", "Creep must change sign with slope aspect"],
   ["9. Statistics", "Swap test, 5,000 relabelings", "Each track alone; each date counts once for rain"]],
  [1.35, 2.05, 3.3])
CAP("Table 2", "Processing chain from download to answer, with the tool and the one choice that matters most at each step.")

# ------------------------------------------------------------------ Checks
H1("4. How We Would Check the Result")
P("The key check is pads labeled with and without visible hardware on leaf-off imagery, blind to the radar. A corner reflector would check placement, a second lidar block with more natural hollows would tell whether a pit signal marks wells or any wet dip, and dry dates from September to November 2027 give a test stated in advance: pads should read darker than their controls. The design fails if steady bright pixels are no more common at pads with hardware than at controls after flattening, if candidates sit on cut banks rather than pad floors, or if ground motion has the same sign on every slope aspect (the atmosphere).")

H1("5. What Could Go Wrong")
P("Six risks are specific to this site. Three are handled in the design: wet ground posing as season (scored against NOAA rain), DEP position error (drawn lidar pads instead) and placement error (the 2.5 m rule). The other three shape it. The first is canopy decorrelation: wind moving leaves and branches between passes scrambles L-band phase. We would see coherence collapse within one repeat, worst on track 162, whose 47° view crosses the most canopy; the fallback is brightness tests, with phase only on pads and slopes.")
P("The second is terrain lighting posing as steel. A cut bank facing the radar is bright and steady, like metal. We would notice it if steel hits cluster on cut banks rather than pad floors, or if the two west-looking tracks disagree; the fallback is controls matched on slope and terrain flattening (Small, 2011).")
P("The third is too few dates. The steadiness cutoff was built for 20 to 30 dates, and fall rests on two or three per track. We would notice it if the steady pixels change when any one date is dropped; the fallback is the bandwidth-split test, which works on a single image.")

# ------------------------------------------------------------------ Plan and mission
H1("6. Plan")
P("The plan runs eight weeks from 4 January 2027 on one laptop and under 10 GB of data, with about 12 dates on track 26 and 16 on tracks 90 and 162. Weeks 1–2: download, place, level and flatten the new dates. Week 3: hardware labels, blind to the radar. Week 4: steel candidates. Week 5: phase steadiness and distributed scatterers. Week 6: hillslopes and corner reflector. Week 7: pads against controls on held-out blocks. Week 8: write-up.")

H2("A Mission Built for Finding Wells")
P("A mission built for wells would keep L-band for the canopy but use the whole 85 MHz that L-band radar is allowed, instead of NISAR’s 40 MHz, for about 2.7-meter resolution across track and 1 meter along it. It would collect all four polarizations, adding the VV that a vertical casing reflects best, and repeat every 4 to 6 days from both look directions, doubling the leaf-off dates, over oil and gas counties that already have lidar. Smaller pixels cut forest clutter to about −4 dBsm, enough for tank batteries and pumpjacks. A flight could test this sooner: an airborne radar like NASA’s UAVSAR, which records all four polarizations on repeated passes (Rosen et al., 2006), flown with lidar, plus P-band, whose 70 cm wave ignores leaves. P-band must fly: it may not image North America from orbit (Quegan et al., 2019). No radar sees a cut, buried casing; aeromagnetic surveys can (Saint-Vincent et al., 2020).")

H1("7. What Changed After the Oral")
P("The oral showed three things the design left implicit, so each now has a subsection: our persistent scatterers, the time series we need, and a mission built for wells. We also dropped our first-pass findings, so the paper describes method only.")

# ------------------------------------------------------------------ references
for el in list(refhead.itersiblings()):
    if el.tag == qn("w:p"):
        body.remove(el)
REFS = [
    [("Alaska Satellite Facility. (2026). ", 0), ("NISAR Level-2 geocoded single-look complex (GSLC) products, processing versions P05023 and P05036", 1), (" [Data set]. NASA Earthdata. https://search.asf.alaska.edu", 0)],
    [("Berardino, P., Fornaro, G., Lanari, R., & Sansosti, E. (2002). A new algorithm for surface deformation monitoring based on small baseline differential SAR interferograms. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 40", 1), ("(11), 2375–2383. https://doi.org/10.1109/TGRS.2002.803792", 0)],
    [("De Zan, F., Zonno, M., & López-Dekker, P. (2015). Phase inconsistencies and multiple scattering in SAR interferometry. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 53", 1), ("(12), 6608–6616. https://doi.org/10.1109/TGRS.2015.2444431", 0)],
    [("Ferretti, A., Prati, C., & Rocca, F. (2001). Permanent scatterers in SAR interferometry. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 39", 1), ("(1), 8–20. https://doi.org/10.1109/36.898661", 0)],
    [("Ferretti, A., Fumagalli, A., Novali, F., Prati, C., Rocca, F., & Rucci, A. (2011). A new algorithm for processing interferometric data-stacks: SqueeSAR. ", 0), ("IEEE Transactions on Geoscience and Remote Sensing, 49", 1), ("(9), 3460–3470. https://doi.org/10.1109/TGRS.2011.2124465", 0)],
    [("Goodrich, C. (2026). ", 0), ("Morphological characterization of orphaned oil and gas well pits using airborne LiDAR in western Pennsylvania", 1), (" [Unpublished manuscript]. University of Houston.", 0)],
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
PRODUCT_PNG = HERE.parent / "docs" / "figures" / "nisar_product_page_9t.png"
p = d.add_paragraph()
p.paragraph_format.page_break_before = True
p.alignment = 1
p.add_run().add_picture(str(PRODUCT_PNG), width=Inches(6.4))
p = d.add_paragraph()
p.alignment = 1
r = p.add_run("Bonus product. "); r.bold = True; r.font.size = Pt(9)
r = p.add_run("Our own NISAR product over the training block, made from the data listed on the page."); r.font.size = Pt(9)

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
T1W = [0.45, 0.8, 0.8, 0.65, 0.4]
t1mar = OxmlElement("w:tblCellMar")
for side in ("left", "right"):
    e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), "40"); e.set(qn("w:type"), "dxa"); t1mar.append(e)
table1.find(qn("w:tblPr")).append(t1mar)
for gc, w in zip(table1.find(qn("w:tblGrid")).findall(qn("w:gridCol")), T1W):
    gc.set(qn("w:w"), str(int(w * 1440)))
for tr in table1.findall(qn("w:tr")):
    for tc, w in zip(tr.findall(qn("w:tc")), T1W):
        tcw = tc.find(qn("w:tcPr")).find(qn("w:tcW")); tcw.set(qn("w:w"), str(int(w * 1440))); tcw.set(qn("w:type"), "dxa")
for kn in list(t1cap.iter(qn("w:keepNext"))):
    kn.getparent().remove(kn)

d.save(OUT)
print("wrote", OUT)
