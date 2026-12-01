"""Build the scrolling web page of the 10-minute talk from the deck.
Input : docs/presentation/v21_remotesensing/RemoteSensing_option2_v21_10min.pptx
Output: C:/Users/colto/Documents/GitHub/remote_sensing_class/index.html and assets/*
Run   : python docs/presentation/v21_remotesensing/_build_web_page.py
"""
import html, io, re
from pathlib import Path
from pptx import Presentation
from PIL import Image

D = Path(__file__).resolve().parent
DECK = D / "RemoteSensing_option2_v21_10min.pptx"
OUT = Path(r"C:/Users/colto/Documents/GitHub/remote_sensing_class")
ASSETS = OUT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)
for old in ASSETS.glob("*"):
    old.unlink()

esc = lambda s: html.escape(s).replace("\x0b", "<br>")
slug = lambda s: re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:28]
BUL = re.compile(r"^[^\w\"'(\[]\s+")


def clean(t):
    return BUL.sub("", t.strip())


def save_img(sh, name):
    im = Image.open(io.BytesIO(sh.image.blob))
    if im.width > 1800:
        im = im.resize((1800, round(im.height * 1800 / im.width)), Image.LANCZOS)
    big = len(sh.image.blob) > 1_200_000
    ext = "jpg" if big else "png"
    path = ASSETS / f"{name}.{ext}"
    if big:
        im.convert("RGB").save(path, quality=85)
    else:
        im.save(path)
    return f"assets/{path.name}"


def paras_html(tf, skip=0):
    out, ul = [], False
    for para in tf.paragraphs[skip:]:
        raw = para.text
        if not raw.strip():
            continue
        isb = bool(BUL.match(raw.strip()))
        if isb and not ul:
            out.append("<ul>"); ul = True
        if not isb and ul:
            out.append("</ul>"); ul = False
        out.append(f"<li>{esc(clean(raw))}</li>" if isb else f"<p>{esc(clean(raw))}</p>")
    if ul:
        out.append("</ul>")
    return "\n".join(out)


prs = Presentation(DECK)
sections, refs = [], ""
for n, s in enumerate(prs.slides, 1):
    boxes = [sh for sh in s.shapes if sh.shape_type == 17 and sh.text_frame.text.strip()]
    if n == 1:
        continue
    named = [b for b in boxes if b.name == "TextBox 1"]
    title_box = named[0] if named else boxes[0]
    skip = 0 if named else 1          # title shares its box with the body
    title = clean(title_box.text_frame.paragraphs[0].text).replace(chr(11), " ")
    notes = s.notes_slide.notes_text_frame.text.strip() if s.has_notes_slide else ""
    if title == "References":
        refs = "\n".join(f"<p>{esc(p.text.strip())}</p>" for b in boxes if b is not title_box for p in b.text_frame.paragraphs if p.text.strip())
        continue
    body, imgs, table = [], [], ""
    if skip:
        body.append(paras_html(title_box.text_frame, 1))
    for b in boxes:
        if b is title_box:
            continue
        body.append(paras_html(b.text_frame))
    for k, sh in enumerate(s.shapes):
        if sh.shape_type == 13 and sh.top < 5_800_000 and sh.height > 700_000:
            imgs.append(save_img(sh, f"s{n:02d}_{slug(title)}_{len(imgs) + 1}"))
        if sh.has_table:
            rows = []
            for i, r in enumerate(sh.table.rows):
                cells = [c.text for c in r.cells]
                if i > 0 and not any(cells[1:]):
                    rows.append(f'<tr class="band"><td colspan="5">{esc(cells[0])}</td></tr>')
                else:
                    tag = "th" if i == 0 else "td"
                    rows.append("<tr>" + "".join(f"<{tag}>{esc(c)}</{tag}>" for c in cells) + "</tr>")
            table = "<table>" + "".join(rows) + "</table>"
    sections.append((n, title, "\n".join(body), imgs, table, notes))

# table slide: body holds subtitle and footnote around the table
from pptx.util import Emu
full = Presentation(D / "RemoteSensing_option2_v21.pptx")
lid = full.slides[5]
pics = [sh for sh in lid.shapes if sh.shape_type == 13 and sh.width > 2_000_000]
sat = save_img(pics[0], "why_lidar_forest_aerial")
hill = save_img(pics[1], "why_lidar_ground_hillshade")
LIDAR = (
    '<section id="why-lidar" class="stack"><h2>Why lidar?</h2>'
    '<div class="text"><p>Laser pulses find gaps in the leaves and reach the ground.</p>'
    '<ul><li>Keep only the ground returns and you have a map of the bare earth beneath the trees.</li>'
    '<li>Roads, pads and collapse pits become visible. At 0.5 m resolution, features wider than about 1 m resolve.</li></ul></div>'
    '<div class="cmp" id="cmp"><img class="under" src="' + hill + '" alt="Lidar hillshade of the ground beneath the forest">'
    '<img class="over" id="cmpover" src="' + sat + '" alt="Aerial photograph of the same forest">'
    '<span class="tag tl">Lidar: the ground beneath</span><span class="tag tr">Aerial photo: forest canopy</span>'
    '<div class="bar" id="cmpbar"></div></div>'
    '<input id="cmprange" type="range" min="0" max="100" value="0" aria-label="Reveal the lidar ground surface">'
    '<p class="foot">Same location. Drag the slider right, or scroll down: the forest peels back to show the ground.</p></section>')
LABELS = (
    '<section id="what-we-drew" class="stack"><h2>What we drew by hand</h2>'
    '<div class="text"><p>Every pit, pad, road and drainage line in the training block was outlined by hand on bare-earth lidar.</p></div>'
    '<div class="figs"><img src="assets/label_overview_training_block.png" alt="Hand-drawn pits, pads, roads and drainage on bare-earth hillshade" loading="lazy"></div>'
    '<p class="foot">One 1.2 km window of the 4.5 km training block. The block holds 650 pads, 506 pit outlines, 206 km of road and 45 km of drainage.</p></section>')
import shutil
shutil.copy(D / "figures" / "label_overview_training_block.png", ASSETS / "label_overview_training_block.png")
toc = "".join(f'<a href="#s{n}">{esc(t)}</a>' for n, t, *_ in sections)
parts = []
CONCLUSIONS = (
    '<section id="conclusions" class="stack"><h2>Conclusions</h2><div class="concl">'
    '<div class="big"><span>93%</span>of hand-drawn pits found in cross-validation, flagging 0.13% of the ground</div>'
    '<div class="big"><span>98%</span>of pits found on Tile 616591, a tile no model saw in training</div>'
    '<div class="big"><span>91% / 88%</span>of pads found in cross-validation / on Tile 616591</div>'
    '<div class="big"><span>98%</span>of road segments found, on held-out ground in the training block</div></div>'
    '<ul class="after"><li>Lidar terrain layers and U-Nets can identify potential well-site features beneath forest canopy. Pits needed the smallest search area.</li>'
    '<li>These are candidates, not confirmed wells: one lidar survey, one annotator, no field check.</li>'
    '<li>Next: field-check candidates, test transfer to other oil and gas fields, and look for links to methane emissions.</li></ul></section>')
EXTRA = {"The Problem": LIDAR, "Why we drew our own labels": LABELS}
toc = toc.replace('<a href="#s3">Study Area</a>', '<a href="#why-lidar">Why lidar?</a><a href="#s3">Study Area</a>')
DEFS = (
    '<div class="defs"><div><b>Recall</b>: of the features we drew, the share the model found. 61 of 62 drawn pits found is 98%.</div>'
    '<div><b>Precision</b>: of the features the model flagged, the share that match something we drew. Flagged pits that match no drawing count against it, even if they are real.</div></div>')
STUDY = (
    '<dl class="facts">'
    '<dt>Where</dt><dd>Venango and McKean counties, western Pennsylvania</dd>'
    '<dt>Terrain</dt><dd>Appalachian Plateau: moderate to steep slopes, deeply incised stream valleys, heavy deciduous and mixed forest</dd>'
    '<dt>History</dt><dd>More than 150 years of coal, oil and gas extraction</dd>'
    '<dt>Lidar</dt><dd>USGS 3DEP, quality level 2, flown leaf-off Nov 2019 to Mar 2020 with a Leica ALS80 at 1,400 to 2,400 m above ground, about 2.7 ground points per m&sup2;</dd>'
    '<dt>Surface</dt><dd>Bare-earth elevation model gridded at 0.5 m from the ground-classified points</dd>'
    '<dt>Training</dt><dd>Training block, 4.5 &times; 4.5 km</dd>'
    '<dt>Testing</dt><dd>Tile 616591, 1.5 &times; 1.5 km, unseen in training</dd></dl>')
LIMITS = {}
toc = re.sub(r'<a href="#s\d+">What would move it next</a>', '<a href="#conclusions">Conclusions</a>', toc)
toc = re.sub(r'<a href="#(s\d+)">What it does not say</a>', r'<a href="#">Limits and next steps</a>', toc)
for n, t, body, imgs, table, notes in sections:
    figs = "".join(f'<img src="{i}" alt="{esc(t)} figure {k + 1}" loading="lazy">' for k, i in enumerate(imgs))
    if t == "What it does not say":
        LIMITS["limits"] = (n, body); continue
    if t == "What would move it next":
        ln, lb = LIMITS["limits"]
        lb = lb.split("</p>", 1)[1]            # drop the lead-in line ("Four limits, stated plainly")
        body = body.split("</p>", 1)[1]        # drop "What comes next"
        parts.append(f'<section id="s{ln}" class="stack"><h2>Limits and next steps</h2><div class="two">'
                     f'<div class="card"><h3>What this does not say</h3>{lb}</div><div class="card"><h3>What would move it next</h3>{body}</div></div></section>')
        parts.append(CONCLUSIONS)
        continue
    nbody = body.count("<li>") + body.count("<p>")
    cls = "split" if imgs and nbody >= 3 and not table else "stack"
    inner = f'<div class="text">{body}</div>' if body and not table else ""
    if t == "Study Area":
        inner = STUDY
        cls = "split"
    if table:
        sub, _, foot = body.partition("</p>")  # first paragraph is the subtitle
        inner = f'{sub}</p>{DEFS}{table}<div class="foot">{foot}</div>'
    det = ""
    if False:
        det = "<details><summary>Speaker notes</summary>" + "".join(f"<p>{esc(x)}</p>" for x in notes.split("\n\n") if x.strip()) + "</details>"
    parts.append(f'<section id="s{n}" class="{cls}"><h2>{esc(t)}</h2><div class="row">{inner}<div class="figs">{figs}</div></div>{det}</section>')
    if t in EXTRA:
        parts.append(EXTRA[t])

page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Morphological characterization of orphaned oil and gas well pits using remote sensing</title>
<style>
:root{{--red:#C8102E;--ink:#141A1F;--mute:#545C63;--line:#e3e5e7}}
*{{box-sizing:border-box}} body{{margin:0;font:18px/1.55 system-ui,Segoe UI,Calibri,sans-serif;color:var(--ink);background:#fff}}
header{{background:var(--red);color:#fff;padding:3rem 1.5rem 2.2rem}} header div{{max-width:1100px;margin:auto}}
header h1{{margin:0 0 .6rem;font-size:clamp(1.6rem,3.4vw,2.4rem);line-height:1.2;font-weight:600}}
header p{{margin:.1rem 0;opacity:.95}}
nav{{position:sticky;top:0;background:#fff;border-bottom:1px solid var(--line);padding:.5rem 1.5rem;overflow-x:auto;white-space:nowrap;z-index:5}}
nav a{{color:var(--mute);text-decoration:none;font-size:.82rem;margin-right:1rem}} nav a:hover{{color:var(--red)}}
main{{max-width:1100px;margin:auto;padding:0 1.5rem}}
section{{min-height:100vh;display:flex;flex-direction:column;justify-content:center;padding:4rem 0;border-bottom:1px solid var(--line)}}
h2{{color:var(--red);font-size:1.7rem;margin:0 0 1rem;font-weight:600}}
.split .row{{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:2rem;align-items:start}}
@media(max-width:800px){{.split .row{{grid-template-columns:1fr}}}}
.figs img{{width:100%;height:auto;display:block;margin:0 0 1rem;border:1px solid var(--line)}}
ul{{padding-left:1.2rem}} li{{margin:.35rem 0}} p{{margin:.5rem 0}}
.text p:first-child{{font-weight:600}}
table{{border-collapse:collapse;width:100%;margin:1rem 0;font-size:1.05rem}}
th{{background:var(--red);color:#fff;font-weight:600;padding:.55rem .8rem}} td{{padding:.5rem .8rem;border-bottom:1px solid var(--line);text-align:center}}
td:first-child{{text-align:left}} th:first-child{{text-align:left}} tr.band td{{background:#eee;font-weight:600;text-align:left}}
.foot{{color:var(--mute);font-size:.9rem}}
.facts{{display:grid;grid-template-columns:7.5rem 1fr;gap:.7rem 1rem;margin:0;font-size:1rem}} .facts dt{{color:var(--red);font-weight:600}} .facts dd{{margin:0;padding-bottom:.7rem;border-bottom:1px solid var(--line)}}
.defs{{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin:.8rem 0}} .defs div{{background:#f5f6f7;border-left:4px solid var(--red);padding:.7rem 1rem;font-size:.98rem}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:1.5rem}} .card{{background:#f5f6f7;border-top:4px solid var(--red);padding:1rem 1.3rem}} .card h3{{margin:.2rem 0 .6rem;font-size:1.15rem}}
.concl{{display:grid;grid-template-columns:repeat(2,1fr);gap:1rem;margin:1rem 0}} .big{{background:#f5f6f7;padding:1rem 1.3rem;border-left:4px solid var(--red)}} .big span{{display:block;font-size:2.2rem;font-weight:700;color:var(--red);line-height:1.1}}
@media(max-width:800px){{.defs,.two,.concl{{grid-template-columns:1fr}}}}
.stack .figs img{{max-height:70vh;object-fit:contain;margin-left:auto;margin-right:auto}}
.stack .text{{max-width:60rem}}
.cmp{{position:relative;width:100%;max-width:880px;margin:1rem auto 0;aspect-ratio:1192/883;overflow:hidden;border:1px solid var(--line);background:#222}}
.cmp img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;margin:0;border:0}}
.cmp .over{{clip-path:inset(0 0 0 0)}} .cmp .bar{{position:absolute;top:0;bottom:0;width:3px;background:#fff;box-shadow:0 0 6px #0008;left:0}}
.tag{{position:absolute;top:10px;padding:.2rem .6rem;background:#000a;color:#fff;font-size:.8rem;border-radius:3px}} .tl{{left:10px}} .tr{{right:10px}}
#cmprange{{width:100%;max-width:880px;display:block;margin:.8rem auto 0;accent-color:var(--red)}}
details{{margin-top:1rem;color:var(--mute);font-size:.95rem}} summary{{cursor:pointer;color:var(--red)}}
#refs p{{font-size:.85rem;color:var(--mute);margin:.4rem 0}} footer{{padding:2rem 1.5rem;text-align:center;color:var(--mute);font-size:.85rem}}
</style></head><body>
<header><div><h1>Morphological characterization of orphaned oil and gas well pits using remote sensing in western Pennsylvania</h1>
<p>Colton Goodrich</p><p>University of Houston, Cullen College of Engineering</p></div></header>
<nav>{toc}<a href="#refs">References</a></nav>
<main>
{"".join(parts)}
<section id="refs"><h2>References</h2>{refs}</section>
</main>
<footer>Built from the 10-minute talk deck. Features are candidates, not confirmed wells.</footer>
<script>
(function(){{
  var r=document.getElementById('cmprange'),o=document.getElementById('cmpover'),b=document.getElementById('cmpbar'),c=document.getElementById('cmp'),user=false;
  function set(v){{o.style.clipPath='inset(0 0 0 '+v+'%)';b.style.left=v+'%';r.value=v;}}
  set(0);
  r.addEventListener('input',function(){{user=true;set(+r.value);}});
  function onscroll(){{
    if(user)return; var q=c.getBoundingClientRect(),h=window.innerHeight;
    var p=1-Math.min(1,Math.max(0,(q.top+q.height*0.3-h*0.15)/(h*0.55)));
    set(Math.round(p*100)); }}
  window.addEventListener('scroll',onscroll,{{passive:true}}); onscroll();
}})();
</script>
</body></html>"""
(OUT / "index.html").write_text(page, encoding="utf-8")
print("wrote", OUT / "index.html", len(sections), "sections", len(list(ASSETS.glob("*"))), "images")
