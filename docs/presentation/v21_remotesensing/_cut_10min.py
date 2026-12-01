"""Cut v21 (45 slides) to a 10-minute talk: title + 11 content slides + references.
Run: python docs/presentation/v21_remotesensing/_cut_10min.py
Output: docs/presentation/v21_remotesensing/RemoteSensing_option2_v21_10min.pptx"""
from pathlib import Path
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
D = Path(__file__).resolve().parent
KEEP = [1, 3, 9, 10, 20, 30, 33, 34, 35, 37, 38, 39, 43]   # v21 slide numbers
p = Presentation(D / "RemoteSensing_option2_v21.pptx")
lst = p.slides._sldIdLst
ids = list(lst)
for i, sid in enumerate(ids, 1):
    if i not in KEEP:
        p.part.drop_rel(sid.rId)
        lst.remove(sid)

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
