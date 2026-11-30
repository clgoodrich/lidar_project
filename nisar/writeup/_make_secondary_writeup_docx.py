"""Build nisar_secondary_writeup_9t.docx from the .md beside it (the .md is the source).

Report look: Times New Roman, black headings, booktabs tables (rules only),
rows that cannot split, tables kept together, page numbers in the footer.
Handles '# ', '## ', '### ' headings, pipe tables, *italic* spans, paragraphs.
Run: python nisar/writeup/_make_secondary_writeup_docx.py
"""
import re
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Inches, RGBColor

HERE = Path(__file__).resolve().parent
MD = HERE / "nisar_secondary_writeup_9t.md"
OUT = HERE / "nisar_secondary_writeup_9t.docx"
FONT = "Times New Roman"
BLACK, GREY = RGBColor(0x1A, 0x1A, 0x1A), RGBColor(0x44, 0x44, 0x44)

d = docx.Document()
sec = d.sections[0]
sec.left_margin = sec.right_margin = Inches(1)
sec.top_margin = sec.bottom_margin = Inches(0.8)


def set_font(style, size, bold=False, italic=False, color=BLACK):
    f = style.font
    f.name, f.size, f.bold, f.italic, f.color.rgb = FONT, Pt(size), bold, italic, color
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(k), FONT)
    for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rf.attrib.pop(qn(k), None)


st = d.styles["Normal"]
set_font(st, 10.5)
st.paragraph_format.space_after = Pt(4)
st.paragraph_format.line_spacing = 1.08
for name, size, it, before, after in (("Title", 15, False, 0, 2),
                                      ("Heading 1", 11.5, False, 8, 2),
                                      ("Heading 2", 10.5, True, 5, 1)):
    s = d.styles[name]
    set_font(s, size, bold=True, italic=it)
    pf = s.paragraph_format
    pf.space_before, pf.space_after, pf.keep_with_next = Pt(before), Pt(after), True
# Title style carries a blue bottom border by default; drop it
tp = d.styles["Title"].element.get_or_add_pPr()
for b in tp.findall(qn("w:pBdr")):
    tp.remove(b)


def add_runs(p, text, size=None):
    for k, part in enumerate(re.split(r"\*([^*]+)\*", text)):
        if part:
            r = p.add_run(part)
            r.italic = k % 2 == 1
            if size:
                r.font.size = Pt(size)


def border(el, sides, tag):
    pr = el.get_or_add_tcPr() if tag == "tc" else el
    bd = OxmlElement("w:tcBorders")
    for side in sides:
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:val"), "single"), e.set(qn("w:sz"), "4"), e.set(qn("w:color"), "1A1A1A")
        bd.append(e)
    pr.append(bd)


def rule_below(p):
    ppr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single"), b.set(qn("w:sz"), "6"), b.set(qn("w:space"), "4")
    b.set(qn("w:color"), "1A1A1A")
    bdr.append(b)
    ppr.append(bdr)


# footer page number
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run()
for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    if kind:
        e = OxmlElement("w:fldChar")
        e.set(qn("w:fldCharType"), kind)
    else:
        e = OxmlElement("w:instrText")
        e.text = txt
    r._r.append(e)
r.font.size, r.font.color.rgb, r.font.name = Pt(9), GREY, FONT

lines = MD.read_text(encoding="utf-8").splitlines()
i, refs, after_title = 0, False, False
while i < len(lines):
    ln = lines[i]
    if ln.startswith("### "):
        d.add_heading(ln[4:], level=2)
    elif ln.startswith("## "):
        h = d.add_heading(ln[3:], level=1)
        if ln.startswith(("## References", "## Addendum")):
            h.paragraph_format.page_break_before = True   # references and addendum sit outside the 3-page body
    elif ln.startswith("# "):
        p = d.add_paragraph(ln[2:], style="Title")
        after_title = True
    elif ln.startswith("!["):   # ![caption](path): figure, then a "Figure N." caption below it
        cap, path = re.match(r"!\[(.*)\]\((.*)\)", ln).groups()
        pic = d.add_paragraph()
        pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pic.paragraph_format.keep_with_next = True
        pic.paragraph_format.space_after = Pt(0)
        pic.add_run().add_picture(str((HERE / path).resolve()), width=Inches(3.6))
        p = d.add_paragraph()
        lab, _, rest = cap.partition(". ")
        p.add_run(lab + ". ").bold = True
        add_runs(p, rest)
        for run in p.runs:
            run.font.size = Pt(9.5)
        p.paragraph_format.space_after = Pt(4)
    elif ln.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            cells = [c.strip() for c in lines[i].strip("|").split("|")]
            if not set("".join(cells)) <= set("-: "):
                rows.append(cells)
            i += 1
        t = d.add_table(rows=len(rows), cols=len(rows[0]))
        t.style = "Normal Table"
        n = len(rows)
        for ri, row in enumerate(rows):
            trpr = t.rows[ri]._tr.get_or_add_trPr()
            trpr.append(OxmlElement("w:cantSplit"))
            for c, txt in enumerate(row):
                cell = t.cell(ri, c)
                p = cell.paragraphs[0]
                add_runs(p, txt, 9)
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.keep_with_next = True   # captions sit below tables (user, 2026-11-29)
                for run in p.runs:
                    run.bold = ri == 0
                sides = (["top", "bottom"] if ri == 0 else []) + (["bottom"] if ri == n - 1 else [])
                if sides:
                    border(cell._tc, sides, "tc")
        sp = d.add_paragraph()
        sp.paragraph_format.space_after = Pt(0)
        sp.paragraph_format.line_spacing = 0.6
        sp.paragraph_format.keep_with_next = True
        continue
    elif ln.strip():
        p = d.add_paragraph()
        if after_title:
            add_runs(p, ln)
            for run in p.runs:
                run.font.size, run.font.color.rgb = Pt(10), GREY
            p.paragraph_format.space_after = Pt(8)
            rule_below(p)
            after_title = False
        elif ln.startswith("Table "):
            lab, _, rest = ln.partition(". ")
            p.add_run(lab + ". ").bold = True
            add_runs(p, rest)
            for run in p.runs:
                run.font.size = Pt(9.5)
            p.paragraph_format.space_after = Pt(6)
        elif refs:
            add_runs(p, ln, 10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.left_indent = Inches(0.4)
            p.paragraph_format.first_line_indent = Inches(-0.4)
        else:
            add_runs(p, ln)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if ln.startswith("## "):
        refs = ln.startswith("## References")   # addendum after the references is body text again
    i += 1
d.save(OUT)
print("->", OUT)
