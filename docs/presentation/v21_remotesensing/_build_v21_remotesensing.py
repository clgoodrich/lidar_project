"""Build the v21 talk: the contents of 'WellSight_Presentation - shortened.pptx' in the RemoteSensing_option2 format
(white slide, red band and UH logo along the foot, Calibri), with numbers and figures brought up to the current data
(the AGU poster: Training block = training area, Tile 616591 = 17TPF616591 unseen in training).

Inputs : docs/presentation/RemoteSensing_option2.pptx (format, title slide, overview slide)
         docs/presentation/WellSight_Presentation - shortened.pptx (content)
         docs/presentation/v21_remotesensing/figures/*.png, agu_poster/figures/poster_pred_tile616591.png
Output : docs/presentation/v21_remotesensing/RemoteSensing_option2_v21.pptx
Run    : python docs/presentation/v21_remotesensing/_build_v21_remotesensing.py
Dropped: shortened slides 1 (title, replaced by the template title), 35 and 36 (roads and drainage on old tile 613590;
         Tile 616591 holds no road or drainage labels) and the template's slide 3 (its pipeline and results bullets are now
         the Pipeline Overview and 'What the numbers say' slides).
"""
import copy, io, re
from pathlib import Path
from pptx import Presentation
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
PD = ROOT / "docs" / "presentation"
FIG = PD / "v21_remotesensing" / "figures"
POSTER_FIG = ROOT / "agu_poster" / "figures"
TPL, SRC = PD / "RemoteSensing_option2.pptx", PD / "WellSight_Presentation - shortened.pptx"
OUT = PD / "v21_remotesensing" / "RemoteSensing_option2_v21.pptx"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
LIMIT = int(6.0 * 914400)   # content must end above the red band
DROP = {1, 35, 36}
BULLET = "•  "

tpl, src = Presentation(TPL), Presentation(SRC)
blank = next(l for l in tpl.slide_layouts if l.name == "Blank")
band_src = [sh for sh in tpl.slides[1].shapes if sh.name in ("Rectangle 5", "Rectangle 7", "Picture 1")]
band_els = [(sh._element, sh.part) for sh in band_src]


def retarget_images(new, dst, src_part):
    for node in new.iter():
        for att in (R + "embed", R + "link"):
            rid = node.get(att)
            if rid:
                _, nid = dst.part.get_or_add_image_part(io.BytesIO(src_part.related_part(rid).blob))
                node.set(att, nid)


def clone_into(dst, sp_tree, src_part):
    for el in sp_tree:
        if el.tag.endswith("}nvGrpSpPr") or el.tag.endswith("}grpSpPr"):
            continue
        new = copy.deepcopy(el)
        retarget_images(new, dst, src_part)
        dst.shapes._spTree.append(new)


def add_band(dst):
    for el, part in band_els:
        new = copy.deepcopy(el)
        retarget_images(new, dst, part)
        dst.shapes._spTree.append(new)


def recolor(slide):
    for node in slide._element.iter(A + "srgbClr"):
        v = node.get("val").upper()
        if v == "0096C7":
            node.set("val", "881817")
        elif v == "1F5FA8":
            node.set("val", "881817")
        elif v == "F7F8F6":
            node.set("val", "FFFFFF")


def text_frames(sh):
    if sh.has_text_frame:
        yield sh.text_frame
    if sh.has_table:
        for r in sh.table.rows:
            for c in r.cells:
                yield c.text_frame


def replace_text(slide, old, new):
    n = 0
    for sh in slide.shapes:
        for tf in text_frames(sh):
            for p in tf.paragraphs:
                hit = False
                for r in p.runs:
                    if old in r.text:
                        r.text = r.text.replace(old, new)
                        hit = n = hit or True
                if not hit and old in p.text and p.runs:
                    p.runs[0].text = p.text.replace(old, new)
                    for r in p.runs[1:]:
                        r.text = ""
                    n = True
    return n


def shape(slide, name):
    return next(s for s in slide.shapes if s.name == name)


def set_par(slide, name, idx, text):
    p = shape(slide, name).text_frame.paragraphs[idx]
    p.runs[0].text = text
    for r in p.runs[1:]:
        r.text = ""


def drop_par(slide, name, idx):
    p = shape(slide, name).text_frame.paragraphs[idx]._p
    p.getparent().remove(p)


def swap_picture(slide, path):
    pic = next(s for s in slide.shapes if s.shape_type == 13)
    l, t, w, h = pic.left, pic.top, pic.width, pic.height
    im = Image.open(path)
    ar = im.width / im.height
    nw, nh = (int(h * ar), h) if w / h > ar else (w, int(w / ar))
    with open(path, "rb") as fh:
        _, rid = slide.part.get_or_add_image_part(fh)
    pic._element.xpath(".//a:blip")[0].set(R + "embed", rid)
    for sr in pic._element.xpath(".//a:srcRect"):
        sr.getparent().remove(sr)
    pic.left, pic.top, pic.width, pic.height = l + (w - nw) // 2, t + (h - nh) // 2, nw, nh


_NOTES_BODY = next(x for x in tpl.slides[0].notes_slide.placeholders if x.placeholder_format.type == 2)._element


def set_notes(slide, text):
    ns = slide.notes_slide
    if ns.notes_text_frame is None:  # the template's notes master has no placeholders, so borrow one from its slide 1
        ns.shapes._spTree.append(copy.deepcopy(_NOTES_BODY))
    ns.notes_text_frame.text = text


def scale_fonts(slide, k, floor=800):
    for node in slide._element.iter():
        if node.tag in (A + "rPr", A + "defRPr", A + "endParaRPr") and node.get("sz"):
            node.set("sz", str(max(floor, int(int(node.get("sz")) * k))))


TEXT_SCALE = {38: 1.15}
SHRINK = {6: 0.85}


def fit(slide, text_only, num=None):
    """Move the content above the red band: drop the old footer line, shrink uniformly, centre."""
    for s in list(slide.shapes):
        if s.has_text_frame and s.text_frame.text.startswith("Colton Goodrich"):
            s._element.getparent().remove(s._element)
    body = list(slide.shapes)
    if not body:
        return
    if text_only:
        scale_fonts(slide, TEXT_SCALE.get(num, 1.3))
        return
    bottom = max(s.top + s.height for s in body)
    k = min(1.0, LIMIT / bottom)
    if k >= 1.0:
        if num in SHRINK:
            scale_fonts(slide, SHRINK[num])
        return
    for s in body:
        s.left, s.top, s.width, s.height = int(s.left * k), int(s.top * k), int(s.width * k), int(s.height * k)
        if s.has_table:
            for r in s.table.rows:
                r.height = int(r.height * k)
    scale_fonts(slide, max(k, 0.85) * SHRINK.get(num, 1.0))
    left = min(s.left for s in body)
    right = max(s.left + s.width for s in body)
    spare = (tpl.slide_width - (right - left)) // 2 - left
    if spare > 0:
        for s in body:
            s.left += spare


# --- the template's slide 3 goes (its pipeline and results bullets live on in the slides below)
ids = tpl.slides._sldIdLst
sid = list(ids)[2]
tpl.part.drop_rel(sid.rId)
ids.remove(sid)

made, notes = {}, {}
for i, s in enumerate(src.slides, 1):
    if i in DROP:
        continue
    d = tpl.slides.add_slide(blank)
    for ph in list(d.placeholders):
        ph._element.getparent().remove(ph._element)
    clone_into(d, s.shapes._spTree, s.part)
    made[i] = d
    notes[i] = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
    set_notes(d, notes[i])

# --- numbers and figures brought up to the current data (slide numbers are those of the shortened deck)
d = made[5]
replace_text(d, "1 m resolution captures features >2 m diameter", "0.5 m resolution captures features >1 m across")
set_notes(d, notes[5].replace("1 m resolution", "0.5 m resolution").replace("about 2 m across", "about 1 m across"))

d = made[6]
replace_text(d, "USGS 3DEP LiDAR (2018-2020), QL2 quality level", "USGS 3DEP LiDAR, QL2, flown leaf-off Nov 2019 to Mar 2020")
replace_text(d, "~4 pts/m", "~2.7 ground pts/m")
replace_text(d, "DEM gridded at 1 m from ground-classified points", "Bare-earth DEM gridded at 0.5 m from ground-classified points")
replace_text(d, "Study tiles cover 4.5 x 4.5 km each", "The training block is 4.5 x 4.5 km (training); Tile 616591 is 1.5 x 1.5 km (testing)")
n6 = (notes[6].replace("flown 2018 to 2020", "flown leaf-off from November 2019 to March 2020")
      .replace("about 4 points per square meter", "about 2.7 ground points per square meter after ground classification")
      .replace("The DEM is gridded at 1 m", "The DEM is gridded at 0.5 m")
      .replace("each tile\ncovers 4.5 by 4.5 km", "The training block covers 4.5 by 4.5 km and Tile 616591 1.5 by 1.5 km"))
set_notes(d, n6)

swap_picture(made[8], FIG / "pipeline_diagram_areaA.png")
set_notes(made[8], "The whole method as one diagram, updated to the current data.\n\n"
          "Lidar from the USGS 3DEP survey, flown leaf-off Nov 2019 to Mar 2020, 2.7 ground points per square meter. "
          "Seven terrain layers at 0.5 m. Hand-drawn labels. Spatial blocks, never individual pits. "
          "A U-Net per sign, five-fold cross-validation, a cutoff, candidate outlines. Tile 616591 is never trained on.")

d = made[32]
set_par(d, "TextBox 1", 0, "Testing Tile")
set_par(d, "TextBox 2", 0, "Everything so far was trained and cross-validated on the training block. Tile 616591, 1.5 km west, was never seen by any model.")
swap_picture(d, FIG / "tileB_locator_areaA.png")
set_notes(d, "The training block (4.5 km square, nine tiles, 17TPF619593 to 17TPF622596) holds all training and cross-validation. "
          "Tile 616591 (1.5 km, tile 17TPF616591) is 1.5 km west and is used only for testing. The two do not overlap, so nothing leaks between them.\n\n"
          "Tile 616591 was chosen as the tile with the most hand-drawn pads in that region: 86 pads and 62 pits. "
          "All five fold models run on it with the training-block cutoffs and the training-block normalisation, nothing retuned.\n\n"
          "Same county, same 2019 survey, so this is a test on new ground, not on a different region.")

d = made[33]
set_par(d, "TextBox 1", 0, "Tile 616591 – Pits")
set_par(d, "TextBox 3", 0, "62 pits drawn, never trained on  ·  recall 98% (61 of 62)  ·  94% at IoU 0.5  ·  precision 52%, possibly underestimated")
swap_picture(d, FIG / "tileB_pits_rrim_vs_prob.png")
set_notes(d, "Pit results on Tile 616591, a 400 m window with hand-drawn pits in blue.\n\n"
          "The five-model ensemble finds 61 of the 62 drawn pits (98%) at intersection over union 0.3, and 94% at 0.5. "
          "Pit probability is shown from black 0 to white 0.5.\n\n"
          "Precision is 52%, and may be underestimated, because some unlabelled detections may be real pits we did not draw. The cutoff flags 0.14% of the tile.\n\nThe models never saw this tile.")

d = made[34]
set_par(d, "TextBox 1", 0, "Tile 616591 – Pads")
set_par(d, "TextBox 3", 0, "86 pads drawn, never trained on  ·  recall 88% (76 of 86)  ·  67% at IoU 0.5  ·  precision 54%, possibly underestimated")
swap_picture(d, FIG / "tileB_pads_rrim_vs_prob.png")
set_notes(d, "Pad results on Tile 616591, same 400 m window, hand-drawn pads dashed yellow. Pad probability runs from black 0 to white 1.\n\n"
          "The ensemble finds 76 of the 86 drawn pads (88%) at intersection over union 0.3, and 67% at 0.5. "
          "Where a pad ends and a wide road begins is an arbitrary line, so pad edges differ from ours even when the pad is found.\n\n"
          "Precision is 54%, and may be underestimated for the same reason. The cutoff flags 11% of the tile.")

d = made[37]
set_par(d, "TextBox 1", 0, "Tile 616591 – what was found")
set_par(d, "TextBox 1", 1, "Five models that never saw this tile, run at the training-block cutoffs, nothing retuned")
set_par(d, "TextBox 1", 2, BULLET + "Pits: 118 predicted against 62 drawn, recall 98%, single models average 96% (SD 2 points)")
set_par(d, "TextBox 1", 3, BULLET + "Pads: 142 predicted against 86 drawn, recall 88%, single models average 86% (SD 1 point)")
set_par(d, "TextBox 1", 4, BULLET + "Precision may be underestimated (52% pits, 54% pads): some unlabelled detections could be real")
drop_par(d, "TextBox 1", 5)
swap_picture(d, POSTER_FIG / "poster_pred_tile616591.png")
pic = next(s for s in d.shapes if s.shape_type == 13)
ar = pic.width / pic.height
pic.width, pic.height = int(10.5 * 914400), int(10.5 * 914400 / ar)
pic.left, pic.top = int((13.333 - 10.5) / 2 * 914400), int(3.2 * 914400)
set_notes(d, "Northern 750 m of Tile 616591. Left: red relief map with hand-drawn pads (yellow dashed) and pits (blue). "
          "Right: pads and pits predicted by the five fold models.\n\n"
          "Ensemble pits: cutoff 0.41, 118 predicted, 62 drawn, recall 0.984 at IoU 0.3, 0.935 at IoU 0.5, precision 0.517. "
          "Per-model mean recall 0.961, SD 0.022.\n\n"
          "Ensemble pads: cutoff 0.54, 142 predicted, 86 drawn, recall 0.884 at IoU 0.3, 0.674 at IoU 0.5, precision 0.535. "
          "Per-model mean recall 0.863, SD 0.014.\n\nSource: data/613590/results/tile616591/summary_tile616591.json.")

d = made[38]
set_par(d, "TextBox 2", 0, "Pits and pads scored on blocks they never saw, and on Tile 616591, which they never saw at all")
set_par(d, "TextBox 2", 1, BULLET + "Pits – cross-validation on the training block recovered 467 of 503 drawn pits, 93%; precision 63%")
set_par(d, "TextBox 2", 2, BULLET + "Pads – 593 of 650, 91%; precision 59%")
set_par(d, "TextBox 2", 3, BULLET + "Roads – 722 of 735 fully withheld segments, 98%, flagging 5.0% of the ground")
set_par(d, "TextBox 2", 4, BULLET + "Tile 616591, never trained on: pits 98% (61 of 62), pads 88% (76 of 86)")
set_par(d, "TextBox 2", 5, BULLET + "Tile 616591 flags 0.14% of the ground for pits and 11% for pads; precision is 52% and 54% and may be underestimated, measured against what one person drew")
set_notes(d, "The numbers, in plain terms, from the AGU poster.\n\n"
          "Pits: found 467 of the 503 drawn pits in the training block cross-validation, 93%, precision 63%. Pads: 593 of 650, 91%, precision 59%. "
          "Roads: 722 of 735 whole-road-withheld segments, 98%, flagging 5% of the ground. Roads are scored on the training block only.\n\n"
          "Tile 616591: 98% of pits and 88% of pads, at the training-block cutoffs, with nothing retuned. Recall at IoU 0.5 is 94% for pits and 67% for pads. "
          "One tile, not a region.\n\nResist ranking the three signs by flagged area: pits are small, pads broad, roads run everywhere.")

d = made[39]
set_par(d, "TextBox 2", 0, "Four limits, stated plainly")
set_par(d, "TextBox 2", 3, BULLET + "Precision may be underestimated in the training block and Tile 616591: some unlabelled detections could be real")
tb = shape(d, "TextBox 2").text_frame
tb._txBody.append(copy.deepcopy(tb.paragraphs[3]._p))
p = tb.paragraphs[4]
p.runs[0].text = BULLET + "Two areas in one county is not evidence of regional generalization"
for r in p.runs[1:]:
    r.text = ""
set_notes(d, "Nothing here is a confirmed well: no field visit, no records check. Everything is a candidate.\n\n"
          "One annotator drew all the labels, so every score is measured against one person's judgment. "
          "Precision may be underestimated in both areas, because some unlabelled predictions could be real features.\n\n"
          "Roads and drainage are scored on the training block only. Tile 616591 holds no road or drainage labels.\n\n"
          "Two areas in one county, from one 2019 survey, is not evidence of regional generalization.")

d = made[40]
set_par(d, "TextBox 2", 0, "What comes next")
set_par(d, "TextBox 2", 1, BULLET + "Further field checking – turns recall into a real rate")
set_par(d, "TextBox 2", 2, BULLET + "Extend the method to other oil and gas fields")
set_par(d, "TextBox 2", 3, BULLET + "Tie detections to methane emissions")
drop_par(d, "TextBox 2", 4)
set_notes(d, "Three next steps: further field checking of candidates, which converts recall from a rate against hand-drawn labels "
          "into a real rate; extending the method to other oil and gas fields; and tying detections to methane emissions.")

# appendix tables: values that changed
for i in (45, 46):
    if i in made:
        replace_text(made[i], "~4 pts/m", "~2.7 ground pts/m")
        replace_text(made[i], "Our measured density", "Our measured ground density")
        replace_text(made[i], "DEM resolution", "DEM resolution")
if 46 in made:
    for sh in made[46].shapes:
        if sh.has_table and sh.table.cell(1, 0).text == "DEM resolution":
            sh.table.cell(1, 1).text_frame.paragraphs[0].runs[0].text = "0.5 m"

# --- house style: Training block naming, colours, red band, fit above the band
for i, d in made.items():
    for sh in d.shapes:
        for tf in text_frames(sh):
            for p in tf.paragraphs:
                for r in p.runs:
                    if re.search(r"\b9t\b", r.text):
                        r.text = re.sub(r"\b9t\b", "the training block", r.text).replace("the the ", "the ").replace("on 613590", "on the 613590 block").replace("inside the tile", "inside the training block")
    nt = d.notes_slide.notes_text_frame
    nt.text = re.sub(r"\b9t\b", "the training block", nt.text).replace("the the ", "the ").replace("on 613590", "on the 613590 block").replace("inside the tile", "inside the training block")
    recolor(d)
    fit(d, all(s.shape_type != 13 and not s.has_table for s in d.shapes), i)
    add_band(d)

tpl.save(str(OUT))
print("saved", OUT, len(tpl.slides), "slides")
