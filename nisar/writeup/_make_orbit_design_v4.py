"""Design write-up v4: v3 with the fewest possible changes, adding what was clarified at the 1 December oral.

Inputs : nisar/writeup/Looking for Orphaned Wells from Orbit_v3.docx   (user draft; read only)
Output : nisar/writeup/Looking for Orphaned Wells from Orbit_v4.docx
Run    : python nisar/writeup/_make_orbit_design_v4.py

The user asked to change as little as possible from v3 (2026-12-04). Every v3 sentence is kept. Additions:
  1. Methodology, steel paragraph: what our persistent scatterers are (amplitude half only), and where distributed
     scatterers and SBAS fit.
  2. Future Work, first paragraph: the time series needed, and a theoretical mission.
  3. A short "What Changed After the Oral" section, which the capstone brief requires.
  4. Three references (Berardino 2002, Ferretti 2011, Hooper 2004), Crossref-checked 2026-12-04.
Layout only: Figure 1 set beside the placement paragraph so it keeps its size within 3 pages.
"""
import copy
from pathlib import Path

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

HERE = Path(__file__).resolve().parent
SRC = HERE / "Looking for Orphaned Wells from Orbit_v3.docx"
OUT = Path(__import__("os").environ.get("V4_OUT", HERE / "Looking for Orphaned Wells from Orbit_v4.docx"))
FIG_SCALE = 0.95
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

d = docx.Document(SRC)


def find(start):
    hits = [p for p in d.paragraphs if p.text.strip().startswith(start)]
    assert len(hits) == 1, start
    return hits[0]


def para_after(anchor, text, style=None):
    """New paragraph after `anchor`, with the anchor's paragraph properties."""
    new = copy.deepcopy(anchor._p)
    for el in list(new):
        if el.tag != qn("w:pPr"):
            new.remove(el)
    anchor._p.addnext(new)
    p = docx.text.paragraph.Paragraph(new, anchor._parent)
    if style:
        p.style = d.styles[style]
    p.add_run(text)
    return p


def h2_after(anchor, text):
    """Subheading after `anchor`, copied from v3's own Heading 2 'Placing the Radar on the Ground'."""
    h = copy.deepcopy(find("Placing the Radar on the Ground")._p)
    anchor._p.addnext(h)
    ts = list(h.iter(qn("w:t")))
    for t in ts:
        t.text = ""
    ts[0].text = text
    return docx.text.paragraph.Paragraph(h, anchor._parent)


# cut (user's choice, 2026-12-04): the "Can the Radar See the Ground?" subsection, and Le Toan (cited only there)
for start in ("Can the Radar See the Ground?", "We never measured penetration depth directly", "Le Toan, T., Beaudoin"):
    el = find(start)._p
    el.getparent().remove(el)

# 1. what our persistent scatterers are: own subsection after the steel paragraph
steel = find("For steel, we used the persistent scatterer approach")
h = h2_after(steel, "What Our Persistent Scatterers Are")
ps = para_after(steel, "")
h._p.addnext(ps._p)
ps.runs[0].text = (
    "The steel test is only the first, amplitude half of persistent-scatterer analysis. The second half checks that "
    "each pixel’s phase also stays steady once terrain, atmosphere and orbit error are removed (Hooper et al., 2004), "
    "and needs about 20 dates per track, so the steady pixels we found are candidates, not confirmed persistent "
    "scatterers. Distributed-scatterer processing combines every "
    "date pair over a patch of similar ground (Ferretti et al., 2011), which is what a cleared pad is. Small-baseline "
    "processing, or SBAS, averages neighboring pixels over short date pairs (Berardino et al., 2002). It suits regional "
    "motion but blurs a wellhead into the forest, so we used it only for slope motion.")

# 2. time series and mission: own subsections in Future Work
fw = find("First, more NISAR dates")
h_ts = h2_after(fw, "The Time Series We Need")
ts = para_after(fw, "")
h_ts._p.addnext(ts._p)
ts.runs[0].text = (
    "Steadiness from 8 dates is uncertain by about a quarter, against an eighth from 30, so we want 20 to 30 dates per "
    "track, about a year of passes. The forest is the tighter limit: leaf-off ground without snow lasts from late "
    "October to early December and late March through April, about 7 passes per track per year, so 20 leaf-off dates "
    "would take about three years.")
h_m = h2_after(ts, "A Mission Built for Finding Wells")
m = para_after(fw, "")
h_m._p.addnext(m._p)
m.runs[0].text = (
    "A mission built for wells would keep L-band but use the whole 85 MHz allocation, not NISAR’s 40 MHz, for about "
    "2.7 m resolution; add VV, which a vertical casing reflects best; and repeat every 4 to 6 days from both directions "
    "over oil and gas counties with lidar. Even then, a bare casing would sit near the forest clutter.")

def replace_text(start, text):
    """Replace a paragraph's text, keeping its paragraph and first-run formatting."""
    par = find(start)
    runs = par.runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


# trims (user's choice, 2026-12-04)
replace_text("Every radar image is covered in speckle",
    "Every radar image is covered in speckle, the random grain from the reflectors inside each pixel (Richards, 2009). "
    "A pit or a well pad might differ from its surroundings by only a few tenths of a dB, far less than that grain, so "
    "we pool our sites and look for consistent patterns. Steel from old well equipment is the exception, potentially "
    "returning a strong and steady echo.")
replace_text("The first run, which pooled tracks",
    "The first run, which pooled tracks, gave four leads: pads seemed to hold slightly more steel than control spots, "
    "lost coherence more often than chance, and were darker in fall, while pits were brighter in summer. But a well pad "
    "is a flat bench cut into a hill, and our control spots were matched on canopy but not on slope.")
replace_text("Matching on slope made the pads look better at first",
    "Matching on slope made the pads look better at first, but once the bright hillsides were divided out the pads’ "
    "lead shrank from 5.5 to 2.5 percentage points. Steel on the flat part of the pad would have survived the "
    "correction, so most of what we saw was a lit slope beside the pad; the residual could be cut-bank brightening "
    "the correction missed or a few pads with hardware. Only track 162, our most oblique, reverses, which points to "
    "incidence angle or canopy path. The hollows’ interval includes both zero and the pit value, so they cannot tell "
    "wells from dips.")
cap2 = find("Table 2. First run versus stricter controls")
cap2.runs[1].text = ("First run versus stricter controls. Steel: share of pads versus their control spots with a steady "
                     "bright pixel within 5 m. Coherence: pad date-pairs with an unusually large coherence drop, against "
                     "the number expected from control spots. dB rows: median feature-minus-ring brightness, beyond the "
                     "same for control spots. Ranges span the stricter variants.")
for r in cap2.runs[2:]:
    r._r.getparent().remove(r._r)
wdnw = find("Steel detection under the current project parameters")
for r in wdnw.runs:
    r.text = r.text.replace(" The 23 pits that hold water looked no different from other pits.", "")
# formatting only: side margins 1.0 -> 0.9 in, paragraph spacing 4 -> 2.5 pt
d.styles['Normal'].paragraph_format.space_after = docx.shared.Pt(2.5)
d.styles['Heading 1'].paragraph_format.space_before = docx.shared.Pt(7)
d.styles['Heading 2'].paragraph_format.space_before = docx.shared.Pt(4)
for sec in d.sections:
    sec.left_margin = sec.right_margin = docx.shared.Inches(0.9)
# formatting only: let the long Results table break across pages instead of leaving a gap
res_tbl = d.tables[1]._tbl
res_mar = OxmlElement("w:tblCellMar")
for side in ("left", "right"):
    e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), "40"); e.set(qn("w:type"), "dxa"); res_mar.append(e)
res_tbl.tblPr.append(res_mar)
for tr in res_tbl.findall(qn("w:tr"))[1:]:          # header row keeps its keep-with-next, so it never sits alone
    for el in list(tr.iter(qn("w:keepNext"))):
        el.getparent().remove(el)
# column widths that suit the text (inches): stricter-controls column is the longest
W = [1.3, 1.65, 2.55, 1.3]
for gc, w in zip(res_tbl.tblGrid.findall(qn("w:gridCol")), W):
    gc.set(qn("w:w"), str(int(w * 1440)))
for tr in res_tbl.findall(qn("w:tr")):
    for tc, w in zip(tr.findall(qn("w:tc")), W):
        tcw = tc.find(qn("w:tcPr")).find(qn("w:tcW"))
        tcw.set(qn("w:w"), str(int(w * 1440))); tcw.set(qn("w:type"), "dxa")
lim = find("Only 469 of the 650 pads had five slope-matched")
for r in lim.runs:
    r.text = r.text.replace("Only 469 of the 650 pads had five slope-matched control spots, and the ones that dropped out "
                            "are likely the steepest. ", "")
assert not lim.text.startswith("Only 469"), lim.text[:80]
for start in ("Hanley, J. A., & McNeil",):   # never cited in the text
    el = find(start)._p
    el.getparent().remove(el)

# 3. changes after the oral, after the conclusion
concl = find("NISAR shows no well hardware at the drawn pads")
oral = para_after(concl, "After the oral we added the subsections on persistent scatterers, the time series and a mission.")
heading = copy.deepcopy(find("Conclusion")._p)
concl._p.addnext(heading)
for t in heading.iter(qn("w:t")):
    t.text = ""
heading.findall(qn("w:r"))[-1].find(qn("w:t")).text = "What Changed After the Oral"


# 4. references, in alphabetical position, formatted like an existing entry
def ref_after(anchor_start, parts):
    a = find(anchor_start)
    new = copy.deepcopy(a._p)
    proto = new.findall(qn("w:r"))[0]
    for el in list(new):
        if el.tag != qn("w:pPr"):
            new.remove(el)
    for text, ital in parts:
        r = copy.deepcopy(proto)
        for el in list(r):
            if el.tag != qn("w:rPr"):
                r.remove(el)
        rpr = r.find(qn("w:rPr"))
        for i in rpr.findall(qn("w:i")):
            rpr.remove(i)
        if ital:
            rpr.insert(0, OxmlElement("w:i"))
        t = OxmlElement("w:t")
        t.set(XML_SPACE, "preserve")
        t.text = text
        r.append(t)
        new.append(r)
    a._p.addnext(new)


ref_after("Alaska Satellite Facility. (2026)", [
    ("Berardino, P., Fornaro, G., Lanari, R., & Sansosti, E. (2002). A new algorithm for surface deformation monitoring "
     "based on small baseline differential SAR interferograms. ", 0),
    ("IEEE Transactions on Geoscience and Remote Sensing, 40", 1),
    ("(11), 2375–2383. https://doi.org/10.1109/TGRS.2002.803792", 0)])
ref_after("Ferretti, A., Prati, C., & Rocca, F. (2001)", [
    ("Ferretti, A., Fumagalli, A., Novali, F., Prati, C., Rocca, F., & Rucci, A. (2011). A new algorithm for processing "
     "interferometric data-stacks: SqueeSAR. ", 0),
    ("IEEE Transactions on Geoscience and Remote Sensing, 49", 1),
    ("(9), 3460–3470. https://doi.org/10.1109/TGRS.2011.2124465", 0)])
ref_after("Goodrich, C. (2026)", [
    ("Hooper, A., Zebker, H., Segall, P., & Kampes, B. (2004). A new method for measuring deformation on volcanoes and "
     "other natural terrains using InSAR persistent scatterers. ", 0),
    ("Geophysical Research Letters, 31", 1),
    ("(23), L23611. https://doi.org/10.1029/2004GL021737", 0)])

# layout only: Figure 1 at its full v3 size or larger, set beside the Data paragraph
# (the Data paragraph, which describes the NISAR product the figure shows) in a borderless two-cell table, so the figure stays large without pushing the body past 3 pages
for el in d.element.body.iter():
    if el.tag in (qn("wp:extent"), "{http://schemas.openxmlformats.org/drawingml/2006/main}ext"):
        el.set("cx", str(int(int(el.get("cx")) * FIG_SCALE)))
        el.set("cy", str(int(int(el.get("cy")) * FIG_SCALE)))
place_p = find("Our test area is the training block")
# the paragraph is longer than the figure, so the part after "favors the canopy." continues full width below it
_full = place_p.text
_cut = _full.index("NISAR looks to the left of its flight path")
rest_p = para_after(place_p, _full[_cut:])
for r in place_p.runs[1:]:
    r._r.getparent().remove(r._r)
place_p.runs[0].text = _full[:_cut].rstrip()
fig_p = [p for p in d.paragraphs if p._p.findall(".//" + qn("w:drawing"))][0]
cap_p = find("Figure 1.")
fig_w = 3.6 * FIG_SCALE + 0.1
text_w = (d.sections[0].page_width - d.sections[0].left_margin - d.sections[0].right_margin) / 914400 - fig_w
tbl = d.add_table(rows=1, cols=2)
place_p._p.addprevious(tbl._tbl)
tblPr = tbl._tbl.tblPr
borders = OxmlElement("w:tblBorders")
for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
    e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "nil"); borders.append(e)
tblPr.append(borders)
mar = OxmlElement("w:tblCellMar")
for side, w in (("left", 0), ("right", 0)):
    e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), str(w)); e.set(qn("w:type"), "dxa"); mar.append(e)
tblPr.append(mar)
for gc, w in zip(tbl._tbl.tblGrid.findall(qn("w:gridCol")), (text_w, fig_w)):
    gc.set(qn("w:w"), str(int(w * 1440)))
left, right = tbl.rows[0].cells
left.width, right.width = docx.shared.Inches(text_w), docx.shared.Inches(fig_w)
for cell, paras in ((left, [place_p]), (right, [fig_p, cap_p])):
    empty = cell.paragraphs[0]._p
    for par in paras:
        cell._tc.append(par._p)
    cell._tc.remove(empty)
left.paragraphs[0].paragraph_format.right_indent = docx.shared.Inches(0.15)
# Table 1 and its caption go in the left cell too, under the text, so no full-width block is left to strand at a page end
t1cap = find("Table 1. NISAR tracks")
t1 = t1cap._p.getprevious()
assert t1.tag == qn("w:tbl")
left._tc.append(t1)
left._tc.append(t1cap._p)
T1W = [0.45, 0.8, 0.8, 0.65, 0.4]
for gc, w in zip(t1.tblGrid.findall(qn("w:gridCol")), T1W):
    gc.set(qn("w:w"), str(int(w * 1440)))
for tr in t1.findall(qn("w:tr")):
    for tc, w in zip(tr.findall(qn("w:tc")), T1W):
        tcw = tc.find(qn("w:tcPr")).find(qn("w:tcW"))
        tcw.set(qn("w:w"), str(int(w * 1440))); tcw.set(qn("w:type"), "dxa")
t1mar = OxmlElement("w:tblCellMar")
for side in ("left", "right"):
    e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), "40"); e.set(qn("w:type"), "dxa"); t1mar.append(e)
t1.tblPr.append(t1mar)
for kn in t1cap._p.iter(qn("w:keepNext")):
    kn.getparent().remove(kn)
right.paragraphs[0].paragraph_format.keep_with_next = True
find("References").paragraph_format.page_break_before = True   # references start their own page
d.save(OUT)
print("wrote", OUT)
