"""Build the plain-style scrolling web page of the 10-minute talk from the deck.
Input : docs/presentation/v21_remotesensing/RemoteSensing_option2_v21_10min.pptx
Output: C:/Users/colto/Documents/GitHub/remote_sensing_class/talk/index.html (archived talk page)
Run   : python docs/presentation/v21_remotesensing/_build_web_page.py
"""
import html, io, re
from pathlib import Path
from pptx import Presentation
from PIL import Image

D = Path(__file__).resolve().parent
DECK = D / "RemoteSensing_option2_v21_10min.pptx"
OUT = Path(r"C:/Users/colto/Documents/GitHub/remote_sensing_class/talk")  # archived 2026-12-04; the full site is built by v22_website/_build_site.py
ASSETS = OUT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

esc = lambda s: html.escape(s).replace("\x0b", "<br>")
slug = lambda s: re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:28]
BUL = re.compile(r"^[^\w\"'(\[]\s+")


def clean(t):
    return BUL.sub("", t.strip())


def trim(im, pad=14):
    """Crop the flat border around a figure so the content, not the margin, fills the width."""
    from PIL import ImageChops
    rgb = im.convert("RGB")
    bg = Image.new("RGB", rgb.size, rgb.getpixel((2, 2)))
    box = ImageChops.difference(rgb, bg).convert("L").point(lambda v: 255 if v > 14 else 0).getbbox()
    if not box:
        return im
    l, u, r, d = box
    return im.crop((max(0, l - pad), max(0, u - pad), min(im.width, r + pad), min(im.height, d + pad)))


def save_img(sh, name):
    im = Image.open(io.BytesIO(sh.image.blob))
    if im.width > 1800:
        im = im.resize((1800, round(im.height * 1800 / im.width)), Image.LANCZOS)
    big = len(sh.image.blob) > 1_200_000
    ext = "jpg" if big else "png"
    path = ASSETS / f"{name}.{ext}"
    im = trim(im)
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


import shutil, itertools
full = Presentation(D / "RemoteSensing_option2_v21.pptx")
pics = [sh for sh in full.slides[5].shapes if sh.shape_type == 13 and sh.width > 2_000_000]
sat = save_img(pics[0], "why_lidar_forest_aerial")
shutil.copy(D / "figures" / "why_lidar_ground_rrim.png", ASSETS / "why_lidar_ground_rrim.png")
hill = "assets/why_lidar_ground_rrim.png"
shutil.copy(D / "figures" / "label_overview_training_block.png", ASSETS / "label_overview_training_block.png")
# leaf-off Google Earth screenshot: drop the time-slider widget at the top, keep the watermark and imagery date
_ge = Image.open(D / "Screenshot 2026-12-01 193000.png").convert("RGB")
_ge = _ge.crop((0, 85, _ge.width, _ge.height))
_ge.save(D / "figures" / "leaf_off_google_earth_study_area.png")
_ge.save(ASSETS / "leaf_off_google_earth_study_area.jpg", quality=90)
Image.open(D.parents[2] / "agu_poster" / "figures" / "poster_hero_tileB_naip.png").convert("RGB").save(ASSETS / "conclusions_tile616591_window.jpg", quality=88)


def figure(src, cap, alt=""):
    # figure numbers are filled in afterwards, in reading order
    return f'<figure><img src="{src}" alt="{esc(alt or cap)}" loading="lazy"><figcaption>Figure @@N@@. {esc(cap)}</figcaption></figure>'


def bare(src, t):
    return f'<figure><img src="{src}" alt="{esc(t)}" loading="lazy"></figure>'


CAPS = {
    "The Problem": "An oil field in western Pennsylvania in the 1800s.",
    "Pipeline Overview": "Processing pipeline, from lidar to candidate polygons.",
    "Step 1: terrain derivatives": "Eleven views of one hillside. Blue borders mark the seven layers fed to the U-Net.",
    "Why we drew our own labels": "DEP well records plotted on a red relief image map (RRIM) from bare-earth lidar. Blue dots are records; the two yellow dashed rings mark records with no pit within 50 m.",
    "Measured pit morphology": "Measured pit shape. The median pit is 0.54 m deep, 15.3 m across the rim and 5.8 m across the floor.",
    "Preprocessing — the spatial block split": "The training block cut into 375 m squares. Each square is assigned whole to train, validation, test or unused.",
    "Model building — the network": "U-Net: seven terrain channels in, three classes out.",
    "Testing Tile": "Tile 616591 relative to the training block.",
    "Tile 616591 – Pits": "Tile 616591: hand-drawn pits and the model's pit probability.",
    "Tile 616591 – Pads": "Tile 616591: hand-drawn pads and the model's pad probability.",
    "Study Area": "Left: the 4.5 km Venango County lidar tile (training block) with DEP well records. Right: the study counties in Pennsylvania.",
}


def figs_for(t, imgs):
    if not imgs:
        return ""
    if t == "Study Area":   # the two maps side by side under one caption
        return ('<figure class="pair"><div>' + "".join(f'<img src="{i}" alt="{esc(t)}" loading="lazy">' for i in imgs) + '</div>'
                f'<figcaption>Figure @@N@@. {esc(CAPS[t])}</figcaption></figure>')
    return "".join(bare(i, t) for i in imgs[:-1]) + figure(imgs[-1], CAPS.get(t, t))


SIDE = ("Why we drew our own labels", "What we drew by hand", "Preprocessing — the spatial block split")


def side(sid, title, text, fig):
    """Text on the left, figure on the right, in a wide container."""
    return (f'<section id="{sid}" class="wide"><div class="side"><div class="st"><h2>{esc(title)}</h2>{text}</div>{fig}</div></section>')


def sec(sid, title, inner):
    return f'<section id="{sid}"><h2>{esc(title)}</h2>{inner}</section>'


STUDY = ('<p>Venango and McKean counties, western Pennsylvania, on the Appalachian Plateau: moderate to steep slopes, deeply incised stream valleys '
         'and heavy deciduous and mixed forest. The area has more than 150 years of coal, oil and gas extraction.</p>'
         '<p>Lidar is from the USGS 3D Elevation Program, quality level 2, flown leaf-off from November 2019 to March 2020 with a Leica ALS80 '
         'at 1,400 to 2,400 m above ground, about 2.7 ground points per m&sup2;. The bare-earth elevation model is gridded at 0.5 m.</p>'
         '<p>The training block is 4.5 &times; 4.5 km. Tile 616591 is 1.5 &times; 1.5 km and was not used in training.</p>')
DEFS = ('<p><i>Recall</i> is the share of the features we drew that the model found. For example, 61 of 62 drawn pits found is 98%.</p>'
        '<p><i>Precision</i> is the share of the features the model flagged that match something we drew. '
        'Flagged pits that match no drawing count against it, even if they are real.</p>')
def cmp(base, over, alt_base, alt_over, aspect, label):
    """Scroll/drag reveal: `base` shows from the left as the slider moves right; `over` is clipped away."""
    return (f'<div class="cmp" style="aspect-ratio:{aspect}"><img src="{base}" alt="{esc(alt_base)}" loading="lazy">'
            f'<img class="over" src="{over}" alt="{esc(alt_over)}" loading="lazy"><div class="bar"></div></div>'
            f'<input class="cmprange" type="range" min="0" max="100" value="0" aria-label="{esc(label)}">')


def slider_fig(task, noun):
    for k in ("rrim", "prob"):
        shutil.copy(D / "figures" / f"slider_{task}_{k}.png", ASSETS / f"slider_{task}_{k}.png")
    return (cmp(f"assets/slider_{task}_prob.png", f"assets/slider_{task}_rrim.png", f"Model {noun} probability", "Red relief image map", "1/1", f"Reveal the model's {noun} probability")
            + f'<p class="cap">Figure @@N@@. A 400 m window of Tile 616591: red relief image map and the model&rsquo;s {noun} probability (mean of the five fold models), with hand-drawn {noun}s outlined in yellow on the relief map. '
              'Drag the slider or scroll to move between them.</p>')


LIDAR = sec("why-lidar", "Why lidar?",
            '<p>Laser pulses find gaps in the leaves and reach the ground. Keeping only the ground returns gives a map of the bare earth beneath the trees. '
            'Roads, pads and collapse pits become visible; at 0.5 m resolution, features wider than about 1 m resolve.</p>'
            + cmp(hill, sat, "Red relief image map of the ground beneath the forest", "Aerial photograph of the same forest", "1192/883", "Reveal the lidar ground surface") +
            '<p class="cap">Figure @@N@@. The same location as an aerial photograph (forest canopy) and as a lidar red relief image map (the ground beneath). '
            'Drag the slider or scroll to move between them.</p>')
LABELS = side("what-we-drew", "What we drew by hand",
              '<p>Every pit, pad, road and drainage line in the training block was outlined by hand on bare-earth lidar.</p>',
              figure("assets/label_overview_training_block.png",
                     "Hand-drawn pits, pads, roads and drainage on the red relief image map, a 1.2 km window of the 4.5 km training block. "
                     "The block holds 650 pads, 506 pit outlines, 206 km of road and 45 km of drainage.", "Hand-drawn labels on the red relief image map"))
shutil.copy(D / "figures" / "nisar_polarizations_training_block.png", ASSETS / "nisar_polarizations_training_block.png")
EXTRA = sec("extra-checks", "Extra checks: optical and radar",
            '<p>Two side checks, neither used in the model.</p>'
            '<h3>Leaf-off optical imagery</h3>'
            '<p>With the canopy bare, pads, roads and pits are often visible in an ordinary aerial image, as in this Google Earth view from April 2014 with our hand-drawn roads in red and pits in white.</p>'
            + figure("assets/leaf_off_google_earth_study_area.jpg",
                     "Leaf-off imagery of the study area with hand-drawn roads (red) and pits (white). Imagery © Google Earth, 5 April 2014.",
                     "Google Earth leaf-off imagery with hand-drawn outlines")
            + '<h3>NISAR radar</h3>'
            '<p>We also checked the new NISAR L-band radar satellite over the training block (dates from June 2026). Averaged over hundreds of features, pits read about 0.2 dB brighter than matched control spots in summer, '
            'and pads about 0.13 dB darker in fall after leaf drop. These are small but hold under every control we tried. '
            'They are weak supporting evidence that the drawn features differ from their surroundings. NISAR cannot flag a single well, and some of the early signal turned out to be sunlit hillsides.</p>'
            + figure("assets/nisar_polarizations_training_block.png", "NISAR L-band over the training block, summer 2026 mean, 5 m. (a) HH. (b) HV. (c) Composite of HH, HV and their difference. Track 162, bar 1 km.", "NISAR HH, HV and composite"))
CONCLUSIONS = sec("conclusions", "Conclusions",
                  figure("assets/conclusions_tile616591_window.jpg",
                         "One 400 m window of Tile 616591, unseen in training. (a) Leaf-on aerial photograph (NAIP, June 2022, 0.6 m). "
                         "(b) Red relief image map from bare-earth lidar. (c) Pad probability with hand-drawn pads (yellow dashed). "
                         "(d) Pit probability with hand-drawn pits, shown from black to white at 0.5. Mean of the five fold models. Bar 100 m, north up.",
                         "Tile 616591 window: aerial photo, relief map, pad and pit probability")
                  + '<ol><li>In cross-validation on the training block, the models found 93% of hand-drawn pits while flagging 0.13% of the ground, '
                  '91% of pads and 98% of road segments.</li>'
                  '<li>On Tile 616591, which no model saw in training, they found 98% of pits and 88% of pads.</li>'
                  '<li>Lidar terrain layers and U-Nets can identify potential well-site features beneath forest canopy. Pits needed the smallest search area.</li>'
                  '<li>These are candidates, not confirmed wells. The results rest on one lidar survey and one annotator, with no field check.</li>'
                  '<li>Next steps are to field-check candidates, test transfer to other oil and gas fields, and look for links to methane emissions.</li></ol>')

parts, LIM, order = [], {}, []
for n, t, body, imgs, table, notes in sections:
    if t == "What it does not say":
        LIM["a"] = (n, body)
        continue
    if t == "What would move it next":
        ln, lb = LIM["a"]
        lb = lb.split("</p>", 1)[1]
        body = body.split("</p>", 1)[1]
        parts.append(EXTRA)
        order.append(("extra-checks", "Extra checks: optical and radar"))
        body = body.replace("</ul>", "<li>Test leaf-off optical imagery alongside lidar to characterize features</li></ul>", 1)
        parts.append(sec(f"s{ln}", "Limits and next steps", f'<h3>What this does not say</h3>{lb}<h3>What would move it next</h3>{body}'))
        order.append((f"s{ln}", "Limits and next steps"))
        parts.append(CONCLUSIONS)
        order.append(("conclusions", "Conclusions"))
        continue
    if table:
        sub, _, foot = body.partition("</p>")
        inner = f'{sub}</p>{DEFS}{table}<p class="cap">{foot.replace("<p>", "").replace("</p>", "")}</p>'
    elif t == "Study Area":
        inner = STUDY + figs_for(t, imgs)
    elif t in SIDE:
        if t == "Why we drew our own labels":
            shutil.copy(D / "figures" / "dep_records_rrim_training_block.png", ASSETS / "dep_records_rrim_training_block.png")
            imgs = ["assets/dep_records_rrim_training_block.png"]
        parts.append(side(f"s{n}", t, body, figs_for(t, imgs)))
        order.append((f"s{n}", t))
        if t == "Why we drew our own labels":
            parts.append(LABELS)
            order.append(("what-we-drew", "What we drew by hand"))
        continue
    elif t in ("Tile 616591 – Pits", "Tile 616591 – Pads"):
        noun = "pit" if t.endswith("Pits") else "pad"
        inner = body + slider_fig(noun, noun)
    else:
        inner = body + figs_for(t, imgs)
    parts.append(sec(f"s{n}", t, inner))
    order.append((f"s{n}", t))
    if t == "The Problem":
        parts.append(LIDAR)
        order.append(("why-lidar", "Why lidar?"))
    if t == "Why we drew our own labels":
        parts.append(LABELS)
        order.append(("what-we-drew", "What we drew by hand"))

cnt = itertools.count(1)
body_html = "".join(parts).replace('<figure><img src="assets/s05_step_1_terrain_derivatives_1.jpg"', '<figure class="wide"><img src="assets/s05_step_1_terrain_derivatives_1.jpg"')
body_html = re.sub(r"Figure @@N@@\.", lambda m: f"Figure {next(cnt)}.", body_html)
toc = "".join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in order)

CSS = """
body{margin:0;font:19px/1.6 Georgia,'Times New Roman',serif;color:#111;background:#fff}
header,main,footer{max-width:46rem;margin:0 auto;padding:0 1.25rem}
header{padding-top:4rem;padding-bottom:2rem} h1{font-size:2rem;line-height:1.25;font-weight:normal;margin:0 0 1rem}
.by{margin:0;color:#444} nav{margin:2rem 0 0} nav ol{columns:2;margin:.5rem 0 0;padding-left:1.4rem;font-size:.95rem} nav a{color:#111}
section{min-height:100vh;padding:4rem 0;border-top:1px solid #ccc} h2{font-size:1.5rem;font-weight:normal;margin:0 0 1rem;padding-bottom:.3rem;border-bottom:1px solid #111}
h3{font-size:1.05rem;font-weight:normal;font-style:italic;margin:1.4rem 0 .3rem}
p,li{margin:.6rem 0} figure{position:relative;left:50%;transform:translateX(-50%);width:min(64vw,1000px);margin:1.5rem 0;text-align:center} figure img{max-width:100%;max-height:59vh;height:auto}
figcaption{max-width:46rem;margin-left:auto;margin-right:auto}
figure.pair>div{display:grid;grid-template-columns:1fr 1fr;gap:.8rem;align-items:center} figure.pair img{max-height:55vh;width:100%;object-fit:contain}
section.wide{border-top:0} .side{position:relative;left:50%;transform:translateX(-50%);width:min(92vw,1250px);display:grid;grid-template-columns:5fr 6fr;gap:2.5rem;align-items:center;border-top:1px solid #ccc;padding-top:3rem}
.side figure{left:0;transform:none;width:auto;margin:0} .side figure img{max-height:68vh} .side .st h2{margin-top:0}
@media(max-width:900px){.side{grid-template-columns:1fr}}
figcaption,.cap{font-size:.9rem;color:#333;text-align:left;margin-top:.5rem}
table{border-collapse:collapse;width:100%;margin:1.2rem 0;font-size:.95rem} th{font-weight:normal;font-style:italic;border-top:1px solid #111;border-bottom:1px solid #111;padding:.4rem .6rem}
td{padding:.35rem .6rem;text-align:center} td:first-child,th:first-child{text-align:left} tr.band td{font-style:italic;text-align:left;padding-top:.8rem} table tr:last-child td{border-bottom:1px solid #111}
.cmp{position:relative;left:50%;transform:translateX(-50%);width:min(64vw,79vh,940px);margin:1.2rem 0 0;aspect-ratio:1192/883;overflow:hidden}
.cmp img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;max-height:none} .cmp .over{clip-path:inset(0 0 0 0)}
figure.wide{position:relative;left:50%;transform:translateX(-50%);width:min(94vw,90rem);margin:1.5rem 0} figure.wide img{max-height:none;width:100%;max-width:none} .cmp .bar{position:absolute;top:0;bottom:0;width:2px;background:#fff;left:0} .cmprange{width:min(64vw,79vh,940px);position:relative;left:50%;transform:translateX(-50%);margin:.6rem 0 0;display:block}
#refs p{font-size:.85rem;margin:.4rem 0;padding-left:1.5rem;text-indent:-1.5rem} footer{padding-bottom:3rem;color:#444;font-size:.85rem}
"""
JS = """
(function(){
  Array.prototype.forEach.call(document.querySelectorAll('.cmp'),function(c){
    var r=c.nextElementSibling,o=c.querySelector('.over'),b=c.querySelector('.bar'),user=false;
    function set(v){o.style.clipPath='inset(0 0 0 '+v+'%)';b.style.left=v+'%';r.value=v;}
    set(0);
    r.addEventListener('input',function(){user=true;set(+r.value);});
    function onscroll(){
      if(user)return; var q=c.getBoundingClientRect(),h=window.innerHeight;
      var p=1-Math.min(1,Math.max(0,(q.top+q.height*0.3-h*0.15)/(h*0.55)));
      set(Math.round(p*100)); }
    window.addEventListener('scroll',onscroll,{passive:true}); onscroll();
  });
})();
"""
TITLE = "Predicting orphaned oil and gas well sites from airborne lidar with machine learning in western Pennsylvania"
page = ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        f"<title>{TITLE}</title><style>{CSS}</style></head><body>"
        f"<header><h1>{TITLE}</h1><p class=\"by\">Colton Goodrich</p><p class=\"by\">University of Houston, Cullen College of Engineering</p><p class=\"by\">National Center for Airborne Laser Mapping (NCALM)</p>"
        f"<nav><b>Contents</b><ol>{toc}<li><a href=\"#refs\">References</a></li></ol></nav></header>"
        f"<main>{body_html}<section id=\"refs\"><h2>References</h2>{refs}</section></main>"
        "<footer>Features shown are candidates, not confirmed wells.</footer>"
        f"<script>{JS}</script></body></html>")
(OUT / "index.html").write_text(page, encoding="utf-8")
print("wrote", OUT / "index.html", len(parts), "sections")
