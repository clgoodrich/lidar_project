"""Cut v21 (45 slides) to a 10-minute talk: title + 14 content slides + references.
Run: python docs/presentation/v21_remotesensing/_cut_10min.py
Output: docs/presentation/v21_remotesensing/RemoteSensing_option2_v21_10min.pptx"""
from pathlib import Path
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
D = Path(__file__).resolve().parent
KEEP = [1, 3, 7, 9, 10, 20, 26, 28, 30, 33, 34, 35, 37, 38, 39, 43]   # v21 slide numbers
p = Presentation(D / "RemoteSensing_option2_v21.pptx")
lst = p.slides._sldIdLst
ids = list(lst)
for i, sid in enumerate(ids, 1):
    if i not in KEEP:
        p.part.drop_rel(sid.rId)
        lst.remove(sid)

# spatial block split (v21 slide 28): training-block wording and a short script
def find(prefix):
    return [x for x in p.slides if any(sh.has_text_frame and sh.text_frame.text.startswith(prefix) for sh in x.shapes)][0]
s28 = find("Preprocessing")
for sh in s28.shapes:
    if sh.has_text_frame:
        for para in sh.text_frame.paragraphs:
            for r in para.runs:
                r.text = r.text.replace("The tile is cut into a 12x12 grid.", "The training block is cut into a 12x12 grid of 375 m squares.")
s28.notes_slide.notes_text_frame.text = "\n\n".join([
    "Why the scores are honest.",
    "The training block is cut into a regular 12 by 12 grid of 375 m squares. Whole squares go to training or testing, never individual pits.",
    "Splitting pit by pit would put a training pit 30 m from a test pit, on the same hillside in the same light. "
    "The model would be recognizing the hillside, not the pit, and the score would look excellent and mean nothing.",
    "We train five models. Each holds one group of squares back and is scored only on those, so every pit is scored once, by a model that never saw it.",
    "If asked: the grid is regular so nobody chose the boundaries, and the draw is random from a fixed seed. It is one draw, "
    "but what protects the result is that the pieces are blocks of ground, not pits."])

# network slide (v21 slide 30): short script for the 10-minute talk
s30 = find("Model building")
s30.notes_slide.notes_text_frame.text = "\n\n".join([
    "The network: a U-Net.",
    "Seven terrain layers go in. For every half-meter cell it returns one probability per class. It is U-shaped because it zooms out to see a hollow on a hillside, then zooms back in to place the edge.",
    "Pits cover about 0.2% of the ground, so a model that says not a pit everywhere is 99.8% correct. A focal loss fixes that: it counts background a twentieth as much as pit floor or rim, and it shrinks the penalty on easy pixels so training concentrates on the hard ones near pit edges.",
    "We train on 128 m cut-outs centered near annotated pits, shifted by up to 30 m so the model learns what a pit looks like rather than that the answer is in the middle. Cut-outs never reach into the held-out blocks."])

# pit morphology slide (v21 slide 26): figure regenerated with "training-block medians" in place of the internal tile name
s26 = find("Measured pit morphology")
for sh in s26.shapes:
    if sh.shape_type == 13 and abs(sh.width / sh.height - 1560 / 840) < 0.08:
        part = s26.part.related_part(sh._element.blipFill.blip.rEmbed)
        part._blob = (D.parents[1] / "presentation" / "figures_30to45min" / "v6" / "median_pit_plan_view_9t_05.png").read_bytes()

# title slide: prediction framing instead of "morphological characterization"
_tb = [sh for sh in p.slides[0].shapes if sh.name == "TextBox 2"][0]
_runs = _tb.text_frame.paragraphs[0].runs
for _r, _t in zip(_runs, ["Predicting Orphaned Oil and Gas Well Sites from Airborne", "Lidar with Machine Learning in Western Pennsylvania", "", ""]):
    _r.text = _t

# 'What the numbers say' (v21 slide 37) as a table
ROWS = [("", "Recall", "Recall at IoU 0.5", "Precision", "Flagged"),
        ("Training block, cross-validation", "", "", "", ""),
        ("Pits (503)", "93%", "82%", "63%", "0.13%"),
        ("Pads (650)", "91%", "77%", "59%", "10%"),
        ("Roads (735 segments)", "98%", "—", "—", "5.0%"),
        ("Tile 616591, never trained on", "", "", "", ""),
        ("Pits (62)", "98%", "94%", "52%", "0.14%"),
        ("Pads (86)", "88%", "67%", "54%", "11%")]
RED, GREY, DARK = RGBColor(0x88, 0x18, 0x17), RGBColor(0xEE, 0xEE, 0xEE), RGBColor(0x14, 0x1A, 0x1F)
s = [x for x in p.slides if any(sh.has_text_frame and sh.text_frame.text.startswith("What the numbers say") for sh in x.shapes)][0]
for sh in s.shapes:
    if sh.name == "TextBox 2":
        sh._element.getparent().remove(sh._element)
gt = s.shapes.add_table(len(ROWS), 5, Emu(1371600), Emu(1800000), Emu(9448800), Emu(3040000))
tb = gt.table
tb.first_row = False
for j, w in enumerate([3600000, 1300000, 1900000, 1300000, 1348800]):
    tb.columns[j].width = Emu(w)
for i, row in enumerate(ROWS):
    tb.rows[i].height = Emu(380000)
    band = row[1] == "" and i > 0
    for j, v in enumerate(row):
        c = tb.cell(i, j)
        c.text = v
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        c.fill.solid()
        c.fill.fore_color.rgb = RED if i == 0 else (GREY if band else RGBColor(255, 255, 255))
        for para in c.text_frame.paragraphs:
            para.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            for r in para.runs:
                r.font.name, r.font.size, r.font.bold = "Calibri", Pt(18), band
                r.font.color.rgb = RGBColor(255, 255, 255) if i == 0 else DARK
    if band:
        tb.cell(i, 0).merge(tb.cell(i, 4))
sub = s.shapes.add_textbox(Emu(1371600), Emu(1300000), Emu(9448800), Emu(400000))
sub.text_frame.text = "Every score is on ground the models did not train on"
for r in sub.text_frame.paragraphs[0].runs:
    r.font.name, r.font.size, r.font.color.rgb = "Calibri", Pt(22), DARK
note = s.shapes.add_textbox(Emu(1371600), Emu(4880000), Emu(9448800), Emu(650000))
note.text_frame.word_wrap = True
note.text_frame.text = ("Precision may be underestimated in both areas, because some unlabelled predictions could be real features. "
                        "Roads: 40 m segments, no precision. Flagged is the share of ground above the cutoff.")
for r in note.text_frame.paragraphs[0].runs:
    r.font.name, r.font.size, r.font.color.rgb = "Calibri", Pt(14), RGBColor(0x54, 0x5C, 0x63)
for sh in s.shapes:
    if sh.has_text_frame and sh.text_frame.text.startswith("What the numbers say"):
        sh.text_frame.text = "What the numbers say"
        for r in sh.text_frame.paragraphs[0].runs:
            r.font.name, r.font.size, r.font.color.rgb = "Calibri", Pt(34.5), RGBColor(0x88, 0x18, 0x17)
out = D / "RemoteSensing_option2_v21_10min.pptx"
p.save(out)
print("saved", out, len(p.slides), "slides", round(out.stat().st_size / 1e6, 1), "MB")
