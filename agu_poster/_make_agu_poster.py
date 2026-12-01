"""AGU poster, 44 x 44 in, built on the user's UH template frame. The template is never edited.

Input   agu_poster/AGU_poster.pptx           user template (56 x 45 in, UH Cullen College frame)
        agu_poster/figures/*.png             built by agu_poster/_make_poster_figures.py
Output  agu_poster/agu_poster_wireframe_44in.pptx   grey blocks say what goes where
        agu_poster/agu_poster_filled_44in.pptx      the filled poster: figures, captions, text (--mockup)
        agu_poster/agu_poster_outline_44in.pptx     figures placed, every text slot a [stand-in] (--outline)

Layout follows the poster-design evidence in poster_agu_layout_draft.md section 10:
one main-finding sentence in large type above the hero (Silver et al. 2025 RCT, key-concept recall),
every section led by a figure, headings written as statements, methods and validation kept on the page
(Oronje et al. 2022; Bentsen and Ostergaard 2025), about 350 to 500 words.

Each section is a stack of blocks laid top to bottom: ("fig", key, height, wireframe note) or ("text", body).
"|" in body text starts a new paragraph.

Run
    python agu_poster/_make_agu_poster.py            # wireframe
    python agu_poster/_make_agu_poster.py --mockup   # with figures
    python agu_poster/_make_agu_poster.py --outline  # figures, stand-in text
"""
from __future__ import annotations

import argparse
import io
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = HERE / "AGU_poster.pptx"
FIGS = HERE / "figures"
OUT_WIRE = HERE / "agu_poster_wireframe_44in.pptx"
OUT_MOCK = HERE / "agu_poster_filled_44in.pptx"
OUT_OUTLINE = HERE / "agu_poster_outline_44in.pptx"
PAGE = 44.0
WHITE, GREY = RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0x2B, 0x2F, 0x36)
INK = RGBColor(0x2B, 0x2F, 0x36)         # charcoal body text
UH_RED = RGBColor(0xC0, 0x00, 0x00)
FIG_FILL = RGBColor(0xF2, 0xF2, 0xF2)
RULE = RGBColor(0xBF, 0xBF, 0xBF)

# grid (inches). No box outlines and no page border: white space separates sections.
X0, X1, GAP = 1.0, 43.0, 0.8
CW = (X1 - X0 - 2 * GAP) / 3
C1, C2, C3 = X0, X0 + CW + GAP, X0 + 2 * (CW + GAP)
HEAD = (0.8, 5.6)          # header band top, height (the one solid block of UH red)
BODY_TOP, BODY_BOT = 7.2, 39.6
FOOT_TOP, FOOT_BOT = 40.5, 43.6
ABS_H = 1.9
HERO_H = 6.9               # hero figure height, figure is 27.6 x 9.4 in
LOWER = BODY_TOP + 2.7 + ABS_H + 0.1 + HERO_H + 0.9     # top of the col 2 / col 3 sections under the hero

HEAD_PT, BODY_PT, CAP_PT = 50, 28, 24
HEAD_H = 1.05              # one-line statement heading at 54 pt
LINE = BODY_PT * 1.2 / 72  # body line height, in
CHARS = 74                 # body characters per line across one column at 44 pt (Calibri, measured)

TITLE = "Detecting orphaned oil and gas wells under forest canopy with airborne lidar and U-Nets"
ABSTRACT = ("Orphaned oil and gas wells can leak methane, and many in western Pennsylvania are undocumented. We trained U-Net models on terrain layers from leaf-off USGS lidar to find the pits, pads and access roads "
            "associated with historic well sites beneath forest. In cross-validation on a 4.5 km training block, the models detected 93% of hand-labelled pits and 91% of pads, and pit predictions flagged 0.13% of the ground. "
            "On a separate tile unseen in training they detected 98% of pits and 88% of pads. Results rest on one lidar survey and one annotator, and the features have not been field-verified.")
TAKEAWAY = "Lidar finds 93% of well pits under forest while flagging 0.13% of ground (98% on an unseen tile)"

FIG_FILES = {
    "intro": FIGS / "poster_pa_wells_locator.png",
    "signs": FIGS / "poster_signs_gallery_9t.png",
    "hero": FIGS / "poster_hero_tileB_naip.png",
    "valid": FIGS / "poster_cv_folds_pit_9t.png",
    "transfer": FIGS / "poster_pred_tile616591.png",
    "errors": FIGS / "poster_errors_9t.png",
}

# Numbered captions in reading order. Scale and data source are stated for every map.
CAPS = {
    "hero": ("Figure 1.", "One 400 m window of Tile 616591, unseen in training. (a) Leaf-on aerial photograph (NAIP, June 2022, 0.6 m). "
             "(b) Red relief image map from bare-earth lidar. (c) Pad probability with hand-drawn pads (yellow dashed). "
             "(d) Pit probability with hand-drawn pits (blue), shown from black 0 to white 0.5. Mean of the five fold models. Bar 100 m, north up."),
    "intro": ("Figure 2.", "Documented orphan and abandoned wells (yellow points) in western Pennsylvania, on a "
              "satellite base map. North is up. Source: Pennsylvania DEP records."),
    "signs": ("Figure 3.", "Hand-drawn labels on a red relief image map (Chiba et al. 2008). From left to right: pit (blue), pad (yellow) and road (white). "
              "A pit is a bowl with a raised rim, a pad is the flat work area and a road is the track to it. Panels are 60, 180 and 180 m wide."),
    "valid": ("Figure 5.", "Spatial cross-validation on 375 m blocks. Blue blocks are held out, grey blocks train the model, white blocks are unused."),
    "transfer": ("Figure 4.", "Northern 750 m of Tile 616591, unseen in training. (a) Red relief image map with hand-drawn pads (yellow dashed) "
                 "and pits (blue). (b) Pads and pits predicted by the five fold models at the training-block cutoffs. Bar 250 m."),
    "errors": ("Figure 6.", "Three 50 m windows from held-out ground in the training block. (a) Found pit. (b) Missed pit. "
               "(c) Model pit with no hand label, which counts against precision. Blue fill is the model pit, blue outline the hand-drawn pit floor. Bars 10 m."),
}


SECTIONS = [
    ("Why orphan wells stay hidden", C1, BODY_TOP, [
        ("fig", "intro", 2.5, "Map of Pennsylvania documented orphan wells"),
        ("text", "Hazard. Thousands of undocumented wells in western Pennsylvania can leak methane and brine.|"
                 "Why current data fall short. Canopy hides about half of the pads from satellites (Ramachandran et al. 2024), "
                 "and legacy well coordinates can be off by tens to hundreds of metres.|"
                 "Prior lidar work. NETL traces trails and access roads to well sites from free state lidar across Pennsylvania, New York, "
                 "Kentucky, West Virginia and Ohio (Gorantla et al. 2024). A 2017 drone survey of 1860s wells at Pioneer Run "
                 "found an open well bore from an unnatural depression in the relief image (Sams et al., n.d.).|"
                 "Approach. Map the terrain features associated with historic well sites (pits, pads and access roads) from leaf-off USGS 3DEP lidar, "
                 "with trained U-Nets, and test on ground they have not seen."),
    ]),
    ("Data", C1, None, [
        ("fig", "signs", 2.7, "Pit, pad, road on RRIM"),
        ("text", "We used USGS 3DEP lidar (Heidemann 2020) from the western Pennsylvania survey, project PA_WesternPA_2019_D20, flown leaf-off between Nov 2019 and Mar 2020, with about 2.6 ground points per m2. "
                 "A 4.5 km × 4.5 km training block of nine tiles (17TPF619593 to 17TPF622596) was used for training and cross-validation. "
                 "A separate 1.5 km × 1.5 km tile, Tile 616591 (17TPF616591), about 1.5 km west of the block, was reserved for testing.|"
                 "Ground returns were triangulated (Delaunay) and gridded to a 0.5 m bare-earth model. Seven terrain layers were derived: relief at two window sizes (12.5 m and 2.5 m), slope, topographic position, "
                 "positive and negative openness (Yokoyama et al. 2002), and roughness.|"
                 "We manually outlined 503 pits and 650 pads in the training block and 62 pits and 86 pads in Tile 616591, without using Pennsylvania DEP well records."),
    ]),
    ("Testing Tile", C1, None, [
        ("text", "Tile 616591 shares no ground with the training block. The five fold models ran on it without retuning. "
                 "It was chosen because it had the most hand-drawn pads in the region (86), so it may not represent typical ground. "),
        ("fig", "transfer", 2.3, "Predictions on Tile 616591"),
    ]),
    ("Methods", C2, LOWER, [
        ("spec", None, 1.5, None),
        ("text", "We trained a separate four-level U-Net (Ronneberger et al. 2015, 7.8 million parameters) for pits, pads and roads from the terrain layers. "
                 "Models used focal loss (Lin et al. 2017, gamma 2), flips and rotations, and AdamW (1e-3, 40 epochs, batch 16, 8 for pads). "
                 "The road model included drainage as a separate class.|"
                 "The larger 26 million parameter U-Net++ gave little improvement in pit IoU (0.561 versus 0.559), suggesting that added model complexity alone may not improve performance."),
    ]),
    ("Validation and transfer", C2, None, [
        ("fig", "valid", 0.75, "Five test sets of 375 m blocks"),
        ("text", "We used five-fold spatial cross-validation with 375 m blocks, split by block and never by well. An inner validation set selected the epoch and the F2-based probability threshold "
                 "(F2 weights recall four times as heavily as precision); the held-out fold was used for neither. The five trained models were then applied to the test tile without retuning."),
    ]),
    ("Conclusions", C2, None, [
        ("text", "Lidar terrain layers and U-Nets can identify potential well-site features beneath forest canopy. "
                 "Pits showed high recall and required the smallest flagged search area in this study.|"
                 "Limits. Results are limited to one lidar survey and one annotator, and the predicted features have not been field-verified.|"
                 "Next. Field-check candidates, test transfer to other oil and gas fields, and investigate relationships with methane emissions."),
    ]),
    ("Results", C3, LOWER, [
        ("table", None, 4.3, None),
        ("fig", "errors", 2.8, "Found, missed, unlabelled"),
        ("text", "In spatial cross-validation, the models detected 93% of labelled pits and 91% of labelled pads at an IoU of 0.3. Pit predictions flagged 0.13% of evaluated ground. Average precision was 0.82 for pits and 0.75 for pads.|"
                 "On the independent Tile 616591, the ensemble detected 61 of 62 labelled pits (98%) and 76 of 86 labelled pads (88%). At IoU 0.5, recall was 94% for pits and 67% for pads. "
                 "Differences in how pad boundaries are drawn may contribute to the lower pad score.|"
                 "Measured precision may be underestimated, because some unmatched predictions could be real features absent from the labels.|"
                 "Roads were not labelled on the test tile. In cross-validation the road model detected 98% of 735 held-out road segments while flagging 5.0% of evaluated ground."),
    ]),
]
# Results table: ann712 CV5, F2 threshold per fold, IoU 0.3 (docs/iterations/LEADERBOARD.md, 2026-09-17).
# Roads: recall_clean at thr 0.20 on 735 held-out segments; road precision is not object-scored, so it is left blank.
TABLE = [("", "Recall at IoU ≥ 0.3", "Precision", "Recall at IoU ≥ 0.5", "Flagged"),
         ("Pits, training block", "93%", "63%", "82%", "0.13%"),
         ("Pads, training block", "91%", "59%", "77%", "10%"),
         ("Roads, training block", "98%", "\u2014", "\u2014", "5.0%"),
         ("Pits, Tile 616591", "98%", "\u226552%", "94%", "0.14%"),
         ("Pads, Tile 616591", "88%", "\u226554%", "67%", "11%")]
TABLE_NOTE = ("Table 1. Training block: five-fold cross-validation (503 pits, 650 pads, 735 road segments). Tile 616591: unseen in training, "
              "five-model ensemble (62 pits, 86 pads). A detection matches a hand outline when intersection over union (IoU) "
              "is at least 0.3. Flagged is the share of scored ground above the cutoff. Precision is the share of detections matching a hand outline (a lower bound), not the average precision in the text. "
              "Roads: 40 m segments, cutoff 0.20, no precision.")
SPEC_NOTE = ("Model settings for each sign: cell size, training patch width, network classes and focal loss weight of each class.")
SPEC = [("Sign", "Grid, patch", "Classes", "Focal weights"),
        ("Pits", "0.5 m, 128 m", "background, floor, rim", "0.05, 0.475, 0.475"),
        ("Pads", "0.5 m, 192 m", "background, pad", "0.15, 0.85"),
        ("Roads", "1 m, 256 m", "background, road, drainage", "0.10, 0.72, 0.25")]
# --outline: stand-in text per section, (heading, [one entry per text block]). Space is kept at the real
# text's height so the layout matches the mockup.
OUTLINE = [
    ("[Heading: why the problem matters]",
     ["[Background: what orphan wells are and why they matter]|[Prior work here: satellite and lidar "
      "studies, then the question]"]),
    ("[Heading: why lidar]", ["[Data: lidar source, area, flight dates, terrain layers built]"]),
    ("[Heading: what a well leaves behind]", ["[Signs: describe pit, pad and road. Number of hand labels]"]),
    ("[Heading: the model]", ["[Method: model type, outputs, cutoff, how roads differ]"]),
    ("[Heading: how it was tested]", ["[Validation: blocks, test sets, match rule, road test set]"]),
    ("[Heading: main result]", ["[Results: what the numbers say, where it is weak and why]"]),
    ("[Heading: implications]", ["[Implications here]|[Limits here]|[Next steps here]"]),
]
OUTLINE_TABLE = [TABLE[0]] + [(r[0], "[xx%]", "[xx%]", "[xx%]", "[xx%]") for r in TABLE[1:]]

HERO_CAPTION = CAPS["hero"][1]


def named(slide, name):
    return [s for s in slide.shapes if s.name == name]


def place(shape, x, y, w, h):
    shape.left, shape.top, shape.width, shape.height = Inches(x), Inches(y), Inches(w), Inches(h)


def text_height(text, size=BODY_PT, chars=CHARS):
    """Rough height of wrapped body text in a column, in inches."""
    k = chars * BODY_PT / size
    lines = sum(max(1, -(-len(p) // int(k))) for p in text.split("|"))
    paras = len(text.split("|"))
    return lines * size * 1.2 / 72 + (paras - 1) * size * 0.4 / 72


def text_box(slide, x, y, w, h, text, size, color, bold=False, italic=False, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, lead=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(text.split("|")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(size * 0.4)
        if lead and i == 0:
            r0 = p.add_run()
            r0.text = lead + " "
            r0.font.size, r0.font.bold, r0.font.italic, r0.font.name = Pt(size), False, False, "Georgia"
            r0.font.color.rgb = color
        r = p.add_run()
        r.text = line
        r.font.size, r.font.bold, r.font.italic, r.font.name = Pt(size), False, italic, "Georgia"
        r.font.color.rgb = color
    return tb


def load_image(path: Path):
    """Downscale to at most 4000 px on the long side and return JPEG or PNG bytes plus the pixel size."""
    im = Image.open(path).convert("RGB")
    im.thumbnail((4000, 4000))
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    buf.seek(0)
    return buf, im.size


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mockup", action="store_true", help="place the built figures")
    ap.add_argument("--outline", action="store_true", help="figures placed, every text slot a stand-in")
    args = ap.parse_args()
    outline = args.outline
    mock = args.mockup or outline

    prs = Presentation(str(SRC))
    prs.slide_width = prs.slide_height = Inches(PAGE)
    s = prs.slides[0]
    band, logo = named(s, "Rectangle 7")[0], named(s, "Picture 59")[0]
    keep = {band._element, logo._element}
    for sh in list(s.shapes):
        if sh._element not in keep:
            sh._element.getparent().remove(sh._element)

    place(band, 0.0, 0.0, PAGE, HEAD[0] + HEAD[1])      # full-bleed band, no outer border
    lw, lh = logo.width / 914400, logo.height / 914400
    place(logo, X0, (HEAD[0] + HEAD[1] - lh) / 2, lw, lh)
    tx = X0 + lw + 0.8
    text_box(s, tx, HEAD[0] + 0.3, X1 - tx, 3.0, "[Poster title]" if outline else TITLE, 88, WHITE, bold=True)
    text_box(s, tx, HEAD[0] + 3.5, X1 - tx, 1.0, "[Authors]" if outline else "Colton Goodrich and Craig Glennie", 50, WHITE)
    text_box(s, tx, HEAD[0] + 4.5, X1 - tx, 0.8,
             "[Affiliation]" if outline else "Cullen College of Engineering, University of Houston", 38, WHITE)

    def rect(x, y, w, h, color):
        r = s.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
        r.fill.solid(); r.fill.fore_color.rgb = color
        r.line.fill.background()
        r.shadow.inherit = False
        return r

    def real_table(x, y, rows, widths, rh, big_pt, head_pt):
        """A real PowerPoint table: no fill, no bold, rules under the header and under the last row."""
        from pptx.oxml.ns import qn
        from lxml import etree
        gf = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(sum(widths)), Inches(rh * len(rows)))
        tbl = gf.table
        tblPr = tbl._tbl.tblPr
        for k in ("firstRow", "bandRow"):
            tblPr.set(k, "0")
        sid = tblPr.find(qn("a:tableStyleId"))
        if sid is None:
            sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
        sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"      # No Style, No Grid
        for c, w in enumerate(widths):
            tbl.columns[c].width = Inches(w)
        for r, row in enumerate(rows):
            tbl.rows[r].height = Inches(rh)
            for c, cell in enumerate(row):
                ce = tbl.cell(r, c)
                ce.fill.background()
                ce.vertical_anchor = MSO_ANCHOR.MIDDLE
                ce.margin_left = ce.margin_right = Inches(0.08)
                ce.margin_top = ce.margin_bottom = 0
                tf = ce.text_frame
                tf.word_wrap = True
                para = tf.paragraphs[0]
                para.alignment = PP_ALIGN.LEFT if (c == 0 or len(rows[0]) == 4) else PP_ALIGN.CENTER
                run = para.add_run()
                run.text = cell
                run.font.size = Pt(head_pt if r == 0 else big_pt)
                run.font.bold, run.font.name = False, "Georgia"
                run.font.color.rgb = GREY if r == 0 else INK
                if r in (0, len(rows) - 1):
                    tcPr = ce._tc.get_or_add_tcPr()
                    ln = etree.SubElement(tcPr, qn("a:lnB"), w="19050")
                    sf = etree.SubElement(ln, qn("a:solidFill"))
                    etree.SubElement(sf, qn("a:srgbClr"), val="808080")
                    tcPr.insert(0, ln)
        return gf

    def figure(key, x, y, w, h, note, size=36):
        """Place the figure, then its numbered caption. Returns the caption height in inches."""
        figure_img(key, x, y, w, h, note, size)
        if key in CAPS and not outline:
            lead, cap = CAPS[key]
            ch = text_height(lead + " " + cap, CAP_PT)
            text_box(s, x, y + h + 0.08, w, ch + 0.1, cap, CAP_PT, GREY, lead=lead)
            return ch + 0.15
        return 0.0

    def figure_img(key, x, y, w, h, note, size=36):
        """Grey block in the wireframe. In the mockup, the figure fitted inside the area, top-centred."""
        if mock and FIG_FILES.get(key, Path("-")).exists():
            buf, (pw, ph) = load_image(FIG_FILES[key])
            scale = min(w / pw, h / ph)
            fw, fh = pw * scale, ph * scale
            s.shapes.add_picture(buf, Inches(x + (w - fw) / 2), Inches(y), Inches(fw), Inches(fh))
            return
        rect(x, y, w, h, FIG_FILL)
        text_box(s, x + 0.5, y, w - 1.0, h, note, size, GREY, italic=True, align=PP_ALIGN.CENTER,
                 anchor=MSO_ANCHOR.MIDDLE)

    # thin grey rules break the page up without boxing anything in
    rw = 0.04
    rect(X0, FOOT_TOP - 0.45, X1 - X0, rw, RULE)
    rect(C2 - GAP / 2 - rw / 2, BODY_TOP, rw, BODY_BOT - BODY_TOP, RULE)
    rect(C3 - GAP / 2 - rw / 2, LOWER, rw, BODY_BOT - LOWER, RULE)

    # main finding, the one line a passer-by reads in 3 s; then the hero and its caption
    text_box(s, C2, BODY_TOP, X1 - C2, 2.6, "[Main finding in one sentence]" if outline else TAKEAWAY, 84, INK, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    abs_y = BODY_TOP + 2.7
    if not outline:
        text_box(s, C2, abs_y, X1 - C2, ABS_H, ABSTRACT, BODY_PT, INK, lead="Abstract.")
    hero_y = abs_y + ABS_H + 0.1
    figure_img("hero", C2, hero_y, X1 - C2, HERO_H,
           "Hero figure. Aerial, relief map, pad probability, pit probability, one 400 m window", 40)
    text_box(s, C2, hero_y + HERO_H + 0.05, X1 - C2, 0.6,
             "[Hero caption: what the map shows and where]" if outline else CAPS["hero"][1], CAP_PT, GREY,
             lead=None if outline else CAPS["hero"][0])

    words = len(TAKEAWAY.split()) + len(HERO_CAPTION.split())
    col_end = {C1: BODY_TOP - 0.7, C2: LOWER - 0.7, C3: LOWER - 0.7}
    for si, (head, x, y, blocks) in enumerate(SECTIONS):
        stand_texts = iter(OUTLINE[si][1])
        y = col_end[x] + 0.45 if y is None else y      # stack under the previous section in the column
        text_box(s, x, y, CW, HEAD_H, OUTLINE[si][0] if outline else head, HEAD_PT, INK, anchor=MSO_ANCHOR.BOTTOM)
        words += len(head.split())
        rule_y = y + HEAD_H + 0.12
        rect(x, rule_y, CW, 0.05, UH_RED)
        top = rule_y + 0.4
        nxt = [b[0] for b in blocks][1:] + [None]
        for bi, (kind, key_or_text, h, note) in enumerate([(b[0], b[1], b[2] if len(b) > 2 else None,
                                                            b[3] if len(b) > 3 else None) for b in blocks]):
            if kind == "fig":
                ch = figure(key_or_text, x, top, CW, h, note)
                top += h + ch + 0.1
                if nxt[bi] == "text" and not outline:      # a thin rule and a clear gap set the caption apart from the body text
                    rect(x, top + 0.12, CW, 0.025, RULE)
                    top += 0.45
            elif kind == "spec":
                real_table(x, top, SPEC, [1.5, 3.0, 4.9, CW - 9.4], h / len(SPEC), 24, 24)
                text_box(s, x, top + h + 0.15, CW, 1.2,
                         "[Table note: define each column]" if outline else SPEC_NOTE, 24, GREY,
                         lead=None if outline else "Table 1.")
                top += h + 1.1
            elif kind == "table":
                nc = len(TABLE[0])
                rh = (h - 0.9) / len(TABLE)
                real_table(x, top, OUTLINE_TABLE if outline else TABLE, [5.4] + [(CW - 5.4) / (nc - 1)] * (nc - 1), rh, 34, 28)
                text_box(s, x, top + h + 0.2, CW, 2.4,
                         "[Table note: define each column]" if outline else TABLE_NOTE[9:], 24, GREY,
                         lead=None if outline else "Table 2.")
                top += h + 2.7
            else:
                th = text_height(key_or_text)
                text_box(s, x, top, CW, th + 0.2, next(stand_texts) if outline else key_or_text, BODY_PT,
                         GREY if outline else INK, italic=outline)
                words += len(key_or_text.replace("|", " ").split())
                top += th + 0.3
        col_end[x] = top - 0.3
        if top - 0.3 > BODY_BOT + 0.05:
            print(f"WARNING: section '{head}' runs to y {top:.1f} in, past the body bottom {BODY_BOT}")

    # footer
    REFS = [
        "Chiba, T., Kaneta, S., & Suzuki, Y. (2008). Red relief image map: New visualization method for three-dimensional data. International Archives of the Photogrammetry, Remote Sensing and Spatial Information Sciences, 37(B2), 1071–1076.",
        "Gorantla, V. R., Sams, J., Reeder, M., & Pekney, N. (2024). Extended application of state LiDAR datasets in locating orphaned wells in the Appalachian region [Poster]. AGU Fall Meeting. NETL.",
        "Heidemann, H. K. (2018, rev. 2020). Lidar base specification. U.S. Geological Survey Techniques and Methods, book 11, chap. B4. https://doi.org/10.3133/tm11B4",
        "Lin, T.-Y., Goyal, P., Girshick, R., He, K., & Dollár, P. (2017). Focal loss for dense object detection. Proceedings of the IEEE International Conference on Computer Vision, 2980–2988.",
        "Ramachandran, N., Irvin, J., Omara, M., Gautam, R., Meisenhelder, K., Rostami, E., et al. (2024). Deep learning for detecting and characterizing oil and gas well pads in satellite imagery. Nature Communications, 15, 7036. https://doi.org/10.1038/s41467-024-50334-9",
        "Ronneberger, O., Fischer, P., & Brox, T. (2015). U-Net: Convolutional networks for biomedical image segmentation. In Medical Image Computing and Computer-Assisted Intervention (MICCAI 2015), Lecture Notes in Computer Science (Vol. 9351, pp. 234–241).",
        "Saint-Vincent, P. M. B., Sams, J. I., Mundia-Howe, M., Reeder, M. D., Veloski, G. A., & Pekney, N. J. (2021). Historic and modern approaches for discovery of abandoned wells for methane emissions mitigation in Oil Creek State Park, Pennsylvania. Journal of Environmental Management, 280, 111856.",
        "Sams, J. I., Mundia-Howe, M., Veloski, G. A., & Hammack, R. W. (n.d.). LiDAR mapping of 1860s’ oil fields along Pioneer Run, Oil Creek State Park, Titusville, Pennsylvania [Poster]. NETL. https://www.osti.gov/biblio/1569995",
        "Yokoyama, R., Shirasawa, M., & Pike, R. J. (2002). Visualizing topography by openness: A new application of image processing to digital elevation models. Photogrammetric Engineering & Remote Sensing, 68(3), 257–265.",
    ]
    ACK = ("Lidar from the USGS 3D Elevation Program, project PA_WesternPA_2019_D20. Well records from the Pennsylvania Department of Environmental Protection. "
           "Aerial photograph in Figure 1: USDA Farm Service Agency, National Agriculture Imagery Program (NAIP), June 2022.")
    RW = 32.6
    for head, x, w, note in (("References", X0, RW, None), ("Acknowledgements", X0 + RW + 0.8, X1 - X0 - RW - 0.8, ACK)):
        text_box(s, x, FOOT_TOP - 0.1, w, 0.8, head, 40, INK)
        rect(x, FOOT_TOP + 0.75, w, 0.05, UH_RED)
        if head == "References":
            cw = (w - 1.8) / 4
            for ci, grp in enumerate((REFS[0:3], REFS[3:5], REFS[5:7], REFS[7:9])):
                text_box(s, x + ci * (cw + 0.6), FOOT_TOP + 1.0, cw, FOOT_BOT - FOOT_TOP - 0.95,
                         "[References here]" if outline else "|".join(grp), 14, INK)
        else:
            text_box(s, x, FOOT_TOP + 1.0, w, FOOT_BOT - FOOT_TOP - 0.95, "[Data credits here]" if outline else note, 22, INK)

    out = OUT_OUTLINE if outline else OUT_MOCK if mock else OUT_WIRE
    prs.save(str(out))
    print(out, f"body words {words}")


if __name__ == "__main__":
    main()
