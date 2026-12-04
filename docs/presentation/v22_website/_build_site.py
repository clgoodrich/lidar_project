"""Build the full project website: ten tabbed pages from the v19 deck, the v21 talk, the AGU poster,
the NISAR write-up and the US county derivative run.

Inputs : docs/presentation/v19_maps_and_plain_results/WellSight_Presentation v19.pptx   (94-slide deck; figures are pulled from it)
         C:/Users/colto/Documents/GitHub/remote_sensing_class/talk/assets/              (v21 talk figures, newest versions)
         agu_poster/figures/, nisar/writeup/figures/, docs/presentation/v22_website/figures/
Output : C:/Users/colto/Documents/GitHub/remote_sensing_class/
             index.html problem.html data.html terrain.html labels.html model.html
             results.html beyond.html scaling.html next.html references.html
             img/   (every figure, resized)
         The old talk page stays at remote_sensing_class/talk/ (built by v21_remotesensing/_build_web_page_plain.py).
Run    : python docs/presentation/v22_website/_build_site.py     (system Python: python-pptx lives there)

Text rules: no internal project name; "training block" (repo 9t), "the 613590 block", "Tile 616591";
every percentage names what it is a share of; captions sit below figures.
Numbers: newest leaderboard values as used in the v21 talk (2026-12-01); 613590 values from v19.
"""
import html
import io
import re
import shutil
from pathlib import Path

from PIL import Image
from pptx import Presentation

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = Path(r"C:/Users/colto/Documents/GitHub/remote_sensing_class")
IMG = OUT / "img"
IMG.mkdir(parents=True, exist_ok=True)
TALK = OUT / "talk" / "assets"
V19 = ROOT / "docs/presentation/v19_maps_and_plain_results/WellSight_Presentation v19.pptx"
POSTER = ROOT / "agu_poster/figures"
NISAR = ROOT / "nisar/writeup/figures"
V22 = HERE / "figures"

# ---------------------------------------------------------------- images
_v19 = None


def _v19_pics():
    """Every picture in the v19 deck, in slide order, keyed 's<slide>_<k>' (groups walked)."""
    global _v19
    if _v19 is None:
        _v19 = {}
        for n, s in enumerate(Presentation(V19).slides, 1):
            k = [0]

            def walk(shapes):
                for sh in shapes:
                    if sh.shape_type == 6:
                        walk(sh.shapes)
                    elif sh.shape_type == 13:
                        _v19[f"s{n:02d}_{k[0]}"] = sh.image.blob
                        k[0] += 1
            walk(s.shapes)
    return _v19


def _save(im, name, big):
    if im.width > 2000:
        im = im.resize((2000, round(im.height * 2000 / im.width)), Image.LANCZOS)
    if big:
        p = IMG / f"{name}.jpg"
        im.convert("RGB").save(p, quality=86, optimize=True)
    else:
        p = IMG / f"{name}.png"
        im.save(p, optimize=True)
    return f"img/{p.name}"


_done = {}


def img(src, name):
    """src: 'v19:s34_0' | 'talk:<file>' | 'poster:<file>' | 'nisar:<file>' | 'v22:<file>'. Returns the page-relative path."""
    if name in _done:
        return _done[name]
    kind, ref = src.split(":", 1)
    if kind == "v19":
        blob = _v19_pics()[ref]
    else:
        base = {"talk": TALK, "poster": POSTER, "nisar": NISAR, "v22": V22}[kind]
        blob = (base / ref).read_bytes()
    im = Image.open(io.BytesIO(blob))
    big = len(blob) > 900_000 or im.format == "JPEG"
    _done[name] = _save(im, name, big)
    return _done[name]


# ---------------------------------------------------------------- html helpers
esc = html.escape


def P(*ps):
    return "".join(f"<p>{p}</p>" for p in ps)


def UL(*items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def FIG(src, cap, cls=""):
    return (f'<figure class="{cls}"><img src="{src}" alt="{esc(re.sub("<[^>]+>", "", cap))}" loading="lazy">'
            f'<figcaption><b>Figure @@N@@.</b> {cap}</figcaption></figure>')


def PAIR(srcs, cap, cls="pair"):
    ims = "".join(f'<img src="{s}" alt="" loading="lazy">' for s in srcs)
    return f'<figure class="{cls}"><div class="row n{len(srcs)}">{ims}</div><figcaption><b>Figure @@N@@.</b> {cap}</figcaption></figure>'


def GAL(cards, cols=3):
    """cards: (src, title, question, text). A grid of image cards; each card carries its own caption."""
    out = []
    for src, title, q, text in cards:
        out.append(f'<div class="card"><img src="{src}" alt="{esc(title)}" loading="lazy"><div class="cb">'
                   f'<h4>{title}</h4>' + (f'<p class="q">{q}</p>' if q else "") + f'<p>{text}</p></div></div>')
    return f'<div class="gal c{cols}">' + "".join(out) + "</div>"


def SIMPLE(text):
    return f'<div class="simple"><span>In simple terms</span><p>{text}</p></div>'


def NOTE(text, cls="note"):
    return f'<div class="{cls}">{text}</div>'


def STATS(items):
    return '<div class="stats">' + "".join(
        f'<div class="stat"><div class="num">{n}</div><div class="lab">{l}</div></div>' for n, l in items) + "</div>"


def DETAILS(summary, inner):
    return f'<details><summary>{summary}</summary><div class="dbody">{inner}</div></details>'


def SEC(title, inner, sid=None, lead=""):
    sid = sid or re.sub(r"[^a-z0-9]+", "-", re.sub("<[^>]+>", "", title).lower()).strip("-")[:40]
    ld = f'<p class="lead">{lead}</p>' if lead else ""
    return f'<section id="{sid}"><h2>{title}</h2>{ld}{inner}</section>'


def SIDE(text, fig):
    return f'<div class="side"><div>{text}</div>{fig}</div>'


def TABLE(head, rows, cap=""):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = ""
    for r in rows:
        if isinstance(r, str):
            b += f'<tr class="band"><td colspan="{len(head)}">{r}</td></tr>'
        else:
            b += "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>"
    c = f'<p class="tcap"><b>Table @@T@@.</b> {cap}</p>' if cap else ""
    return f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>{c}'


def CMP(base, over, label, aspect="1/1"):
    return (f'<div class="cmpw"><div class="cmp" style="aspect-ratio:{aspect}"><img src="{base}" alt="" loading="lazy">'
            f'<img class="over" src="{over}" alt="" loading="lazy"><div class="bar"></div></div>'
            f'<input class="cmprange" type="range" min="0" max="100" value="50" aria-label="{esc(label)}"></div>')


# ---------------------------------------------------------------- pages
PAGES = [
    ("index", "Home"), ("problem", "Problem"), ("data", "Data"), ("terrain", "Terrain"), ("labels", "Labels"),
    ("model", "Model"), ("results", "Results"), ("beyond", "Beyond Lidar"), ("scaling", "Scaling Up"),
    ("next", "Next Steps"), ("references", "References"),
]
TITLE = "Finding Orphaned Oil and Gas Wells with Airborne Lidar"
SUB = "Predicting orphaned well sites beneath forest canopy in western Pennsylvania, from bare-earth lidar and machine learning"
content = {}

# ---------- Home
content["index"] = dict(
    hero=(img("v19:s37_2", "home_hero_roads_rrim"),),
    body=
    SEC("What this project does",
        P("Pennsylvania drilled the first American oil wells in the 1800s, with no rule that anyone write down where. "
          "Thousands of those wells were later abandoned, and many now have no responsible owner and no usable location. "
          "They leak methane and brine, and they are hidden under a century of forest regrowth.",
          "We used airborne lidar, which sees through the leaves to the ground, to look for the marks a drilling site leaves in the dirt: "
          "the collapse <b>pit</b> over the old wellbore, the flat <b>pad</b> cut for the rig, and the <b>access road</b> that led to it. "
          "We drew those features by hand on one 4.5 km block of Venango County, trained a U-Net (a neural network that labels every map cell) to find them, "
          "and tested it on ground it never saw.")
        + SIMPLE("A computer learned what an old well site looks like in the shape of the ground, then found 93% of the pits we had drawn in cross-validation, "
                 "and 61 of 62 pits on a tile it had never seen. Every detection is a candidate, not a confirmed well."),
        "about")
    + SEC("Headline numbers",
          STATS([("93%", "of 503 hand-drawn pits found in the training block (cross-validation, 467 found)"),
                 ("0.13%", "of the training block's ground flagged as pit, the area a person would need to check"),
                 ("98%", "of 62 pits found on Tile 616591, which no model saw in training (61 found)"),
                 ("46", "US oil and gas counties with lidar terrain layers built, ready for the same models")])
          + P('<span class="small">Every percentage is against features we drew by hand, not field visits. '
              "Found means the model's outline overlaps the drawn one by at least 30% (intersection over union, IoU, of 0.30). Details on the "
              '<a href="results.html">Results</a> tab.</span>'),
          "numbers")
    + SEC("Explore the project",
          '<div class="tiles">' + "".join(
              f'<a class="tile" href="{p}.html"><img src="{s}" alt="" loading="lazy"><b>{t}</b><span>{d}</span></a>' for p, t, d, s in [
                  ("problem", "The Problem", "Why there are wells nobody can find, and why lidar can help.", img("v19:s02_0", "problem_oilfield_1800s")),
                  ("data", "The Data", "What the survey delivered, and the ground it threw away.", img("v19:s17_0", "data_voids_after_returns_added")),
                  ("terrain", "Terrain Layers", "Eleven ways of looking at one hillside.", img("v19:s33_0", "terrain_rrim")),
                  ("labels", "Hand Labels", "What we drew, and what a pit actually measures.", img("talk:label_overview_training_block.png", "labels_overview_training_block")),
                  ("model", "The Model", "The spatial split, the U-Net and how it commits to an answer.", img("talk:s08_preprocessing_the_spatial_bl_1.png", "model_block_split")),
                  ("results", "Results", "Scores on held-out blocks and on two areas no model saw.", img("v19:s62_0", "results_pit_panel_training_block")),
                  ("beyond", "Beyond Lidar", "Leaf-off photographs and the NISAR radar satellite.", img("poster:poster_optical_vs_lidar_9t.png", "beyond_optical_vs_rrim")),
                  ("scaling", "Scaling Up", "Terrain layers for 46 oil and gas counties across the US.", img("v22:scale_county_map_us.png", "scale_county_map_us")),
                  ("next", "Next Steps", "Limits, what did not work, and what would move it next.", img("v19:s70_0", "results_613590_road_network")),
              ]) + "</div>",
          "explore")
    + SEC("The original talk",
          P('This site expands a 10-minute class talk. The talk page is kept, unchanged, at <a href="talk/">talk/</a>.'), "talk"),
    cap="Background: old access roads worn into the forest floor, a 300 m window of the training block. Red relief image map from bare-earth lidar.",
)

# ---------- Problem
content["problem"] = dict(
    lead="Pennsylvania has hundreds of thousands of old wells, and for many of them nobody knows where they are.",
    body=
    SEC("A boom with no paperwork",
        SIDE(P("Drilling in Pennsylvania started in the mid-1800s. At its peak the state produced about 77% of the world's oil.",
               "There was no regulation. When a well stopped paying, the operator walked away, and that was legal.",
               "More than 350,000 wells are documented statewide. The number actually drilled is higher, because for most of that period nobody had to write it down."),
             FIG(img("v19:s02_0", "problem_oilfield_1800s"), "An oil field in western Pennsylvania in the 1800s. Derricks stood a few metres apart.")))
    + SEC("Abandoned and orphaned are not the same",
          TABLE(["", "Abandoned well", "Orphaned well"],
                [["Definition", "No production, extraction or injection for the past 12 months", "Abandoned before 1985"],
                 ["Equipment", "None on site; treated as a dry well", "Not operated by the current owner"],
                 ["Who pays", "The operator", "Nobody. The current owner never benefited, so the cost falls to the public"]],
                "Pennsylvania DEP categories. Orphaned is the harder one, because there is no responsible operator left.")
          + FIG(img("v19:s03_0", "problem_documented_wells_pa"), "Documented wells in western Pennsylvania (yellow) on satellite imagery. Each dot is a DEP well record.", "mid"))
    + SEC("Why it matters",
          SIDE(UL("Escaping gas, including methane, a strong greenhouse gas (Kang et al., 2014)",
                  "Brine and oil that can reach groundwater",
                  "An open hole in the woods is a physical hazard",
                  "More than 35,000 such wells; the 2021 Infrastructure Act set aside $4.7 billion for plugging them",
                  "<b>The biggest obstacle is finding them.</b> They are decades old and sit under dense forest canopy"),
               FIG(img("v19:s04_0", "problem_exposed_wellhead"), "An exposed wellhead in overgrown brush. Photograph: Scott Detrow / StateImpact Pennsylvania, 2012.")))
    + SEC("The records do not line up with the ground",
          SIDE(P("The Pennsylvania Department of Environmental Protection (DEP) keeps the state well list. Where records exist, they are often in the wrong place.",
                 "Coordinates recorded before about 1990 were read off paper plat maps, with 50 to 200 m of error. Some records have no terrain feature under them at all, "
                 "and many clear pits have no record.")
               + SIMPLE("The state's list cannot be the answer key. A model trained on it would learn to reproduce bad coordinates. So we drew our own labels."),
               FIG(img("talk:dep_records_rrim_training_block.png", "problem_dep_records_rrim"),
                   "DEP well records (blue dots) on a red relief image map of bare-earth lidar. The two yellow dashed rings mark records with no pit within 50 m.")))
    + SEC("Why lidar?",
          P("Lidar is a laser flown on an aircraft. It fires pulses and times each return, which gives a distance and so a height. "
            "Some pulses find gaps in the leaves and reach bare dirt. Keep only those and you have a map of the ground under the forest.")
          + CMP(img("talk:why_lidar_ground_rrim.png", "why_lidar_ground_rrim"), img("talk:why_lidar_forest_aerial.jpg", "why_lidar_forest_aerial"),
                "Drag to compare aerial photograph and lidar ground", "1192/883")
          + '<p class="cap"><b>Figure @@N@@.</b> The same place as an aerial photograph (forest canopy) and as a lidar red relief image map (the ground beneath). Drag the slider.</p>')
    + SEC("Study area",
          P("Venango and McKean counties sit on the Appalachian Plateau: moderate to steep slopes, deeply cut stream valleys, and dense deciduous and mixed forest, "
            "over more than 150 years of coal, oil and gas extraction.")
          + PAIR([img("talk:s03_study_area_1.jpg", "study_training_block_wells"), img("talk:s03_study_area_2.png", "study_counties_pa")],
                 "Left: the 4.5 km training block in Venango County with DEP well records. Right: the study counties in Pennsylvania.")
          + TABLE(["Item", "Value"],
                  [["Lidar source", "USGS 3D Elevation Program (3DEP), quality level 2 (QL2)"],
                   ["Flown", "Leaf-off, November 2019 to March 2020, Leica ALS80, 1,400 to 2,400 m above ground"],
                   ["Ground density", "About 2.7 ground points per m&sup2;"],
                   ["Elevation model", "Bare earth gridded at 0.5 m"],
                   ["Training block", "4.5 &times; 4.5 km, nine 1.5 km tiles"],
                   ["Test areas", "The 613590 block (nine tiles) and Tile 616591 inside it, both west of the training block"]],
                  "Survey and study-area summary. QL2 is a USGS grade that sets a minimum point density and accuracy.")),
)

# ---------- Data
content["data"] = dict(
    lead="Before training anything, we checked what the survey actually delivered. Nearly half of it had no label, and the ground under the swath edges had been thrown away.",
    body=
    SEC("Nearly half the cloud had no label",
        SIDE(P("The delivery holds 113.5 million points over ten map squares. Every point is supposed to carry a class saying what it hit. "
               "43.7% of them are class 1, <i>unassigned</i>: the survey never said.",
               "Sorting those unlabelled points by height above the ground answers most of it. 56% are high in the canopy. "
               "But 33% sit right on the ground: ground returns that were never called ground.",
               '<span class="small">Height bins are the USGS 3DEP Lidar Base Specification vegetation classes: low 0.15 to 2 m, medium 2 to 5 m, high 5 to 60 m.</span>'),
             FIG(img("v19:s10_0", "data_unlabelled_by_height"), "Where the 49.6 million unlabelled points sit, as a share of all unlabelled points, binned by height above the ground surface.")))
    + SEC("One property differed: the scan angle",
          SIDE(P("We compared 5.6 million of those ground-level points against real ground points. All of them are the last return of their pulse, and three quarters are the only return. "
                 "That is the signature of a ground hit.",
                 "One thing differs. Their median scan angle, how far off straight-down the laser pointed, is 18.6&deg;, against 9.4&deg; for the points called ground."),
               FIG(img("v19:s11_0", "data_scan_angle_cone"), "The aircraft looking down. Returns inside the blue cone were kept as ground; returns in the outer wedges were discarded.")))
    + SEC("Nothing past 18&deg; was called ground",
          P("We plotted how often a return that reached the ground was labelled ground, against scan angle. From 0 to about 13&deg; it is 97 to 98%. It tapers to 88% by 17.5&deg;. "
            "At 18.5&deg; and beyond it is zero.")
          + FIG(img("v19:s13_0", "data_ground_rate_vs_angle"), "Share of ground-reaching returns classified as ground, by scan angle. The Venango March 2020 flights (blue) drop to zero at 18&deg;; McKean (red-brown) tapers smoothly.", "mid")
          + SIMPLE("It is not a slow decline, it is a wall. A clean vertical edge at a round number is a setting in someone's software, not physics.")
          + P("The discarded returns are not worse data. Checked against ground from neighbouring flight lines, they came back at 6.5 to 6.7 cm root-mean-square error, against 7.0 to 9.9 cm for the wide-angle returns the survey kept. "
              "Both are inside the 10 cm the specification allows.")
          + FIG(img("v19:s14_0", "data_cut_by_flight_block"), "The cut by flight block. Only the March 2020 Venango block has it; McKean 2019 and Venango November 2019 do not.", "mid"))
    + SEC("What the cut cost",
          P("Red marks every cell with no ground measurement. The red runs in stripes along the swath edges: the 18&deg; cut drawn on a map.")
          + '<div class="tri">'
          + FIG(img("v19:s15_0", "data_voids_delivered"), "The ground surface as delivered. 13.8% of the ground the laser reached has no measurement.")
          + FIG(img("v19:s16_0", "data_discarded_ground_returns"), "Only the discarded returns: 13.7 million ground measurements inside the training block, in the same stripes.")
          + FIG(img("v19:s17_0", "data_voids_after_returns_added"), "Both together. Cells with no measurement fall from 13.8% to 8.2%; 2.9 million of 7.1 million holes close.")
          + "</div>"
          + P("The holes that stay open sit under canopy thick enough that no pulse reached the ground at any angle.")
          + FIG(img("v19:s18_0", "data_profile_before_after"), "One line across the ground, drawn twice. Top: survey ground only, 32% of the line has no ground under it. Bottom: discarded returns added back, 2%.", "mid"))
    + SEC("Does putting them back change the surface?",
          SIDE(P("Only where it had nothing to stand on.",
                 "Where the vendor already had ground (44.4 million cells at 0.5 m), the median change is +0.000 m and only 0.2% of cells move more than 10 cm. "
                 "Where a hole was filled (2.9 million cells), the median change is &minus;0.005 m and 20% move more than 10 cm.")
               + NOTE("<b>Not in the model yet.</b> Every detection result on this site uses the vendor's ground classification alone. This section is a finding about the delivery and a measured opportunity, not a change to the method."),
               FIG(img("v19:s21_0", "data_surface_change_hist"), "New surface minus old, in metres. Blue: cells that already had ground. Orange: cells that were filled.")))
    + SEC("Corn rows: stripes in ground the survey did measure",
          P("A second artefact shows up as fine diagonal stripes, which we called corn rows. They run at 78&deg;, the bearing of the lines the scanner draws on the ground, "
            "and they appear in every layer built from shape.")
          + PAIR([img("v19:s39_0", "data_cornrows_rrim"), img("v19:s40_0", "data_cornrows_four_layers")],
                 "Left: corn rows in a 240 m red relief image map. Right: the same window in hillshade, local relief, negative openness and slope.")
          + DETAILS("How big are they, and what can be done about them?",
                    UL("Bearing 79.3&deg; from nine rows drawn by hand, against 78&deg; predicted by the scanner geometry and 79&deg; from a Fourier transform of the raster. Three independent measurements, one degree apart.",
                       "Rows sit 3.35 m apart and stand under a centimetre tall: 0.91 cm across the hand-drawn rows, 0.70 cm on a cross-strike profile. A pit is a dish about half a metre deep.",
                       "They matter because their spacing, 3.35 m, is the width of the pit rims we look for, and the layers the model reads measure shape, not height.",
                       "OpenTopography, which distributes the data, says the striping is in the raw data and offers two remedies: a coarser grid, or local gridding.")
                    + FIG(img("v19:s44_0", "data_cornrows_local_gridding"), "The two remedies. Triangulated surface (left) against local gridding in a 1.5 m disc (right). Local gridding smoothed heights but roughened shape: every tree grew a starburst.")
                    + P("A coarser 1 m grid helped partly. Local gridding made it worse. We kept the triangulated surface. No cause has been proven; three explanations were tested and all three failed.")))
    + SEC("Empty cells in canopy height",
          SIDE(P("Canopy height (top surface minus ground) showed its own stripes. These were cells where no return came back at all: 3.22% of the window at 0.5 m, 0.00% at 1 m.",
                 "The cause is cell size, not the laser. A half-metre cell can fall between two scan lines and catch nothing. A one-metre cell always catches a return. Nothing was filled in."),
               FIG(img("v19:s25_0", "data_chm_empty_cells"), "Canopy height at 0.5 m (left, empty cells orange) and at 1 m (right)."))),
)

# ---------- Terrain
T = [("s23_0", "Slope", "How steep is it?", "Flat is dark, steep is bright. A pit is a flat floor ringed by steep walls, so it reads as a bright ring with a dark centre."),
     ("s26_0", "Roughness", "Is it bumpy?", "How much the surface wobbles over a short distance. Rubble and broken slopes are rough; a silted pit floor is smooth."),
     ("s27_0", "Topographic position (TPI)", "Is it higher or lower than its neighbours?", "Ridge tops come out positive and hollows negative. A pit is a small patch of strong negative."),
     ("s28_0", "Local relief (LRM)", "Are there small bumps?", "Smooth the landscape heavily and subtract it. Hills and valleys cancel; what survives is the small, man-made stuff."),
     ("s29_0", "Positive openness", "Does it stick out?", "How much open sky you can see from a point, in every direction. High on ridges, low in ditches."),
     ("s30_0", "Negative openness", "Is it down inside something?", "How enclosed a point is. Standing in a pit, almost the whole view is blocked. The single most useful layer for pits."),
     ("s31_0", "Hillshade", "What if a sun shone on it?", "A fake sun throws shadows to make shape readable. Not data, a rendering. Features lined up with the sun wash out."),
     ("s33_0", "Red relief image map (RRIM)", "Can we see shape without a fake sun?", "Red carries slope; brightness carries openness. Shape reads equally well from every direction (Chiba et al., 2008)."),
     ("s24_0", "Canopy height", "How tall is what grows here?", "Top surface minus ground. Built, but not yet fed to any model.")]
content["terrain"] = dict(
    lead="A terrain layer, or derivative, asks one question about the shape of the ground at every point and draws the answer as an image. No single one separates a pit from everything else, so the model reads several at once.",
    body=
    SEC("Eleven ways of looking at one hillside",
        FIG(img("talk:s05_step_1_terrain_derivatives_1.jpg", "terrain_overview_eleven"),
            "The same hillside in eleven layers. Blue borders mark the seven layers fed to the U-Net: local relief, slope, topographic position, both openness layers and roughness.", "wide"))
    + SEC("The layers one by one",
          P("All panels show the same window of the training block. Each card names the question the layer answers.")
          + GAL([(img(f"v19:{k}", f"terrain_{re.sub('[^a-z]+', '_', t.lower()).strip('_')}"), t, q, x) for k, t, q, x in T], 3))
    + SEC("How a red relief image map is built",
          SIDE(P("Hillshade invents a sun direction, so any feature lined up with that direction washes out. The red relief image map (RRIM) uses no sun at all.",
                 "It combines slope, shown as red saturation, with the difference between positive and negative openness, shown as brightness. "
                 "Almost every map on this site is an RRIM, so it is worth reading once:")
               + UL("<b>Teal</b>: the ground curves down, like a valley, a road bed or a pit floor",
                    "<b>Bright yellow-white</b>: it curves up, like a rim or a ridge",
                    "<b>Grey</b>: flat", "<b>Red</b>: steep"),
               FIG(img("v19:s32_0", "terrain_rrim_recipe"), "The RRIM recipe: openness and slope layers combined into one image.")))
    + SEC("What the model sees around one pit",
          FIG(img("poster:poster_channels_one_pit_9t.png", "terrain_seven_channels_one_pit"),
              "The seven input channels around one pit: local relief at 25 m and 5 m, slope, topographic position, positive and negative openness, roughness.", "wide")
          + DETAILS("Where the window sizes come from",
                    TABLE(["Parameter", "Value", "Source"],
                          [["TPI radii", "5 / 15 / 25.5 m", "Weiss (2001); De Reu et al. (2013)"],
                           ["LRM windows", "5 to 51 cells", "Hesse (2010); Bofinger et al. (2006)"],
                           ["Roughness kernel", "11 &times; 11", "Riley et al. (1999)"],
                           ["Openness radius", "25 m", "Yokoyama et al. (2002)"]],
                          "Literature-grounded layer parameters. Each tuneable value has a citation rather than a guess."))),
)

# ---------- Labels
content["labels"] = dict(
    lead="Because the state records do not line up with the ground, every training label was drawn by hand on bare-earth lidar.",
    body=
    SEC("How small these features are",
        FIG(img("v19:s34_0", "labels_zoom_tile_to_pit"), "The training block zoomed from the whole 4.5 km tile (left) to 1 km, 250 m and a single 50 m pit (right). The white box in each view is the next view.", "wide")
        + P("A pit is about 15 m across on a tile 4,500 m across. That is why nobody finds these by looking at the whole map."))
    + SEC("What the eye has to find",
        P("These are real features from the training block with nothing drawn on them.")
        + GAL([(img("v19:s35_2", "labels_typical_pit"), "A pit", "", "A teal floor inside a bright rim. About 15 m across the rim and half a metre deep: a dish, not a hole. This is the pit closest to the median size and depth. View 50 m across."),
               (img("v19:s36_2", "labels_typical_pad"), "A pad", "", "A flat, smooth patch cut into the hillside, about 40 m across: room for a rig, a tank and a truck. Harder to see than a pit, because a flat patch is not unusual on its own. View 90 m."),
               (img("v19:s37_2", "labels_typical_roads"), "Roads", "", "Narrow teal grooves with a bright edge, worn into the ground. Bold roads are easy; faint roads are most of the problem. View 300 m.")], 3)
        + SIDE(P("Put together, the three tell the story. The road comes in at the top and curves to the bottom right. The pad is the flat loop on its left. "
                 "The pit is the bright ring just below the centre, at the lower edge of the pad.")
               + SIMPLE("Roads lead to pads. Pads hold pits. A person finds well sites this way, and so do the models."),
               FIG(img("v19:s38_0", "next_well_site_all_three"), "One well site, 150 m across: the median-area pad among the 229 pads that hold a pit and touch a road. Nothing is drawn on the map."))
        )
    + SEC("What we drew",
          FIG(img("talk:label_overview_training_block.png", "labels_overview_training_block"),
              "Hand-drawn pits, pads, roads and drainage on the red relief image map, a 1.2 km window of the training block.", "mid")
          + TABLE(["Layer", "Count in the training block", "Size"],
                  [["Pit rims (outer edge)", "506 outlines", "Median 183 m&sup2;; middle 80% between 121 and 267 m&sup2;"],
                   ["Pit floors (flat bottom)", "503 floors", "Median 26 m&sup2;; a floor is 15% of its rim's area, the rest is wall"],
                   ["Pads", "650 pads, 1.15 km&sup2; in total", "Median 1,645 m&sup2;; middle 80% between 1,029 and 2,614 m&sup2;"],
                   ["Roads", "1,358 lines, 206.1 km", "Median line 106 m; plus 61 lines, 7.0 km, drawn as not-road"],
                   ["Drainage", "594 lines, 45.0 km", "Cut into 1,791 segments, median 21 m"]],
                  "Hand annotation in the training block. Medians and ranges are per feature."))
    + SEC("The layers, mapped",
          GAL([(img("v19:s49_0", "labels_pit_rims_map"), "Pit rims", "", "506 outlines, 96,600 m&sup2; in total."),
               (img("v19:s50_0", "labels_pit_floors_map"), "Pit floors", "", "503 floors, 14,700 m&sup2;. Drawn separately because a floor is flat and a wall is sloped."),
               (img("v19:s48_0", "labels_pads_map"), "Pads", "", "650 pads. Average 1,771 m&sup2;."),
               (img("v19:s46_0", "labels_roads_map"), "Roads", "", "206.1 km of road inside the training block."),
               (img("v19:s47_0", "labels_drainage_map"), "Drainage", "", "45.0 km. Not a target: drawn so the road model learns that a stream is not a road.")], 3))
    + SEC("Measured pit shape",
          P("Measured over the 503 pits with both a rim and a floor: 0.54 m deep at the median, 15.3 m across the rim, 5.8 m across the floor. "
            "Half a metre of depth spread over fifteen metres of width.")
          + FIG(img("talk:s07_measured_pit_morphology_1.png", "labels_pit_cross_section"), "Cross-section of the median pit, true scale, from the measured morphology.", "wide")
          + SIDE(SIMPLE("A pit is a wide, shallow dish with a small flat bottom. That is why cell size and vertical accuracy matter so much, "
                        "and why the model is taught rim and floor as two separate things."),
                 FIG(img("talk:s07_measured_pit_morphology_2.png", "labels_median_pit_plan"), "The median pit from above. Blue: outer rim. Orange: floor.")))
    + SEC("Matching rims to floors",
          SIDE(P("Each pit was drawn twice, once as a floor and once as a rim, with nothing in the file linking the two. Code paired each floor with the rim it overlaps most.",
                 "Across all areas: 712 floors and 723 rims gave 586 pairs. The rest are pits where only one of the two was ever drawn. "
                 "Six layers were drawn by hand; everything else, including pit walls and pairings, is derived by code and can be re-derived and checked."),
               FIG(img("v19:s52_0", "labels_drawn_vs_derived"), "What a person drew (left) and what code derives from it (right)."))),
)

# ---------- Model
content["model"] = dict(
    lead="One set of labels, one honest score. The split decides whether a result means anything, so it comes before the network.",
    body=
    SEC("The spatial block split",
        SIDE(P("The training block is cut into a 12 &times; 12 grid of 375 m squares. Whole squares are dealt to training, validation or test. Individual pits are never split.",
               "Splitting pit by pit would put a training pit 30 m from a test pit, on the same hillside in the same light. The model would be recognising the hillside, and the score would look excellent and mean nothing.")
             + UL("<b>Train (about 70% of pits)</b>: the only data the model learns from",
                  "<b>Validation (about 15%)</b>: used to decide when to stop and which probability cut-off to use",
                  "<b>Test (about 15%)</b>: nobody looks until the end; scored once")
             + P('<span class="small">The deal is random from a fixed seed, balanced on the number of features rather than area, so the three piles are comparable. '
                 "Pits, pads and roads all share the same assignment, so no square is test ground for one task and training ground for another.</span>"),
             FIG(img("talk:s08_preprocessing_the_spatial_bl_1.png", "model_block_split"), "The training block cut into 375 m squares, each assigned whole to train, validation, test or unused.")))
    + SEC("Five folds, every pit scored once",
          P("To score every feature, the squares are split into five groups. Five models are trained; each trains on three groups, tunes on one and is scored on the last. "
            "Every pit is scored exactly once, by a model that never saw it.")
          + FIG(img("poster:poster_cv_folds_pit_9t.png", "model_cv_folds"), "The five held-out block sets of the pit split. Blue squares are the test blocks of each fold.", "wide"))
    + SEC("The network",
          SIDE(P("A U-Net: seven terrain layers in, one probability per class out, for every half-metre cell. It is U-shaped because it zooms out to take in context, "
                 "then back in to place edges precisely.",
                 "It is a standard, widely used architecture (Ronneberger et al., 2015), not a custom design."),
               FIG(img("talk:s09_model_building_the_network_1.png", "model_unet_diagram"), "U-Net: seven terrain channels in, three classes out (background, pit floor, pit wall)."))
          + DETAILS("Training details: loss, patches and jitter",
                    UL("<b>Focal cross-entropy loss.</b> Pits cover about 0.2% of the ground, so a model that says not-a-pit everywhere is 99.8% correct. "
                       "Class weights (0.05 background, 0.475 floor, 0.475 wall) and a focusing term (&gamma; = 2.0) make it spend its effort on the hard cells near pit edges.",
                       "<b>Patches.</b> Training uses 256-pixel cut-outs at 0.5 m, 128 m on the ground, centred on annotated pits.",
                       "<b>Jitter.</b> Each patch centre is shifted by up to 30 m, so the pit is not always dead centre and the network cannot learn 'the answer is in the middle'. "
                       "A shifted patch is clipped to the training squares so it cannot reach into a held-out fold.")))
    + SEC("A probability, then a decision",
          PAIR([img("v19:s59_0", "model_pit_probability"), img("v19:s60_0", "model_pit_argmax")],
               "Left: pit-floor probability for every half-metre cell, from 0 (white) to 1 (dark blue). Right: the cells above the cut-off, floor in yellow and wall in cyan.")
          + P("The model returns a probability, not a yes or no. A cut-off turns it into candidates. Lowering the cut-off catches more real pits and more junk; raising it is cleaner and misses more.",
              "We set the cut-off per fold on the validation squares with the F2 score, which weights finding a feature twice as heavily as avoiding a false flag."))
    + SEC("Would a bigger network help?",
          TABLE(["Network", "Pits (IoU)", "Pads (IoU)"],
                [["Plain U-Net", "0.559", "0.555"],
                 ["U-Net++ on a pretrained ResNet-34", "0.561", "0.608"]],
                "Pixel overlap between predicted and drawn area at 1 m, mean of five folds. Same folds, channels, loss and 40 epochs; only the network changed. Fold-to-fold spread for pits is 0.020.")
          + P("For pits, three times the parameters bought 0.002, inside the noise. For pads, the gain of 0.053 is larger than the spread and worth another look.")
          + SIMPLE("For pits, the limit is the data and the labels, not the network."))
    + SEC("Where we started",
          P("The first version of the pipeline did not use a U-Net. It matched pit-shaped templates against the terrain to generate candidates, "
            "described each candidate with hand-built shape features, and scored them with an ensemble classifier. "
            "We retired it in favour of the U-Net, which learns shape directly from the labelled pixels and returns an outline rather than a point.")),
)

# ---------- Results
content["results"] = dict(
    lead="Every score here is on ground the models did not train on: held-out squares of the training block, the 613590 block, and Tile 616591.",
    body=
    SEC("How we score a detector",
        SIDE(UL("<b>Found (recall)</b>: of the features drawn by hand, the share the model flagged. 61 of 62 drawn pits found is 98%.",
                "<b>Matched (precision)</b>: of everything the model flagged, the share that sits on a drawn feature. An extra flag may still be real, just never drawn, so this is a floor.",
                "<b>Flagged area</b>: the share of the map above the cut-off, the ground a person would have to check.")
             + P('<span class="small">A flag counts as found when it overlaps the drawn outline by at least 30% (IoU &ge; 0.30). We also report the stricter IoU &ge; 0.50.</span>'),
             FIG(img("v19:s61_0", "results_scoring_schematic"), "Found, missed and extra. Dashed rings are the answer key; blue blobs inside a ring are found; empty red rings are missed; orange blobs with no ring are extra flags.")))
    + SEC("The numbers",
          TABLE(["", "Found", "Found at IoU 0.5", "Matched", "Flagged area"],
                ["Training block, five-fold cross-validation",
                 ["Pits (503)", "93% (467)", "82%", "63%", "0.13%"],
                 ["Pads (650)", "91% (593)", "77%", "59%", "10%"],
                 ["Roads (735 segments)", "98% (722)", "&ndash;", "&ndash;", "5.0%"],
                 "Tile 616591, never trained on",
                 ["Pits (62)", "98% (61)", "94%", "52%", "0.14%"],
                 ["Pads (86)", "88% (76)", "67%", "54%", "11%"]],
                "Detection scores. Found and matched count whole features; flagged area is the share of all ground above the cut-off. "
                "Roads are cut into 40 m segments and scored only where their whole road was held out; no matched figure. "
                "Matched may be underestimated in both areas, because some unlabelled flags could be real features.")
          + STATS([("93%", "of 503 pits found, flagging 0.13% of the ground"), ("91%", "of 650 pads found, flagging 10%"), ("98%", "of 735 withheld road segments found")]))
    + SEC("Pits",
          FIG(img("v19:s62_0", "results_pit_panel_training_block"), "Pit probability beside the terrain in the training block. Each bright dot on the right is a place the model thinks holds a pit floor. Probability from black (0) to white (1).", "wide")
          + P("Pits are the strongest result: nearly every drawn pit found, from a fifth of a percent of the map. When more pits were annotated between runs, the matched share went up, "
              "which is what you would expect if many extra flags are real pits nobody drew. That is a likely reading, not a proven one.")
          + FIG(img("poster:poster_errors_9t.png", "results_pit_errors"), "Three kinds of outcome on held-out ground: (a) found, (b) missed, (c) flagged with nothing drawn, which may be an undrawn pit.", "wide"))
    + SEC("Pads",
          FIG(img("v19:s63_0", "results_pad_panel_training_block"), "Pad probability beside the terrain in the training block.", "wide")
          + P("The pad model finds pads about as well as the pit model finds pits, but it flags a tenth of the map. A pit is a shape nature rarely makes; a flat patch of ground is common, "
              "so the pad model has more look-alikes to reject."))
    + SEC("Roads and drainage",
          PAIR([img("v19:s64_0", "results_road_panel_training_block"), img("v19:s65_0", "results_drainage_panel_training_block")],
               "Left: road probability. Right: drainage probability. Both in the training block, beside the terrain.")
          + P("Roads are the easiest target. A road is long and connected, so a short stretch missed in one place shows up in the next. 42.6 of 43.1 km of withheld road was recovered (98.8%).",
              "Drainage is not a target. It is a class the road model learns to reject; teaching it is what stopped the road model calling every stream a road."))
    + SEC("Ranked candidates",
          SIDE(P("Ranking every candidate by confidence and sweeping the cut-off gives a precision-recall curve. Average precision, the area under that curve, is 0.82 for pits and 0.75 for pads on held-out ground."),
               FIG(img("poster:poster_pr_curves_heldout_9t.png", "results_pr_curves"), "Precision against recall on held-out blocks, IoU 0.30. Pits in orange, pads in blue.")))
    + SEC("Tile 616591: ground no model saw",
          SIDE(P("Tile 616591 is a 1.5 km tile in the 613590 block, west of the training block. No model saw any part of it. We drew 62 pits and 86 pads there and ran the five fold models unchanged, averaged.",
                 "Pits: 61 of 62 found (98%), 94% at the stricter IoU 0.5, flagging 0.14% of the tile. Pads: 76 of 86 (88%)."),
               FIG(img("talk:s10_testing_tile_1.png", "results_tile616591_locator"), "Tile 616591 relative to the training block."))
          + '<div class="two">'
          + '<div>' + CMP(img("talk:slider_pit_prob.png", "slider_pit_prob"), img("talk:slider_pit_rrim.png", "slider_pit_rrim"), "Reveal pit probability")
          + '<p class="cap"><b>Figure @@N@@.</b> A 400 m window of Tile 616591: relief map with hand-drawn pits in yellow, and the model\'s pit probability. Drag the slider.</p></div>'
          + '<div>' + CMP(img("talk:slider_pad_prob.png", "slider_pad_prob"), img("talk:slider_pad_rrim.png", "slider_pad_rrim"), "Reveal pad probability")
          + '<p class="cap"><b>Figure @@N@@.</b> The same window with hand-drawn pads and the model\'s pad probability.</p></div></div>'
          + FIG(img("talk:conclusions_tile616591_window.jpg", "results_tile616591_four_panel"),
                "One 400 m window of Tile 616591. (a) Leaf-on aerial photograph (NAIP, June 2022). (b) Red relief image map. (c) Pad probability with hand-drawn pads. (d) Pit probability with hand-drawn pits.", "wide"))
    + SEC("The 613590 block",
          P("Before Tile 616591, we ran the same models over the whole 613590 block, where pits were drawn but pads and drainage were not. Cut-offs stayed as chosen in the training block; retuning here would be fitting to the test.")
          + STATS([("91%", "of 153 drawn pits found, mean of five models (range 127 to 146), against 93% at home"),
                   ("76%", "of the hand-drawn road length covered at cut-off 0.50"),
                   ("83%", "of the road the model drew is real road")])
          + PAIR([img("v19:s70_0", "results_613590_road_network"), img("v19:s71_0", "results_613590_roads_vs_tiger")],
                 "Left: the road network the model drew on the 613590 block, 231.4 km in 3,693 segments, raw output at cut-off 0.30. Right: the same against the US Census TIGER road layer (blue), which lists 40 km.")
          + SIMPLE("The model finds about six times more road than the public map. TIGER lists roads people drive today; these are access tracks cut a century ago, which is the road network that leads to a forgotten well.")
          + P('<span class="small">This is not a regional generalisation test: same county, same 2019&ndash;2020 survey, same flight block, similar terrain. It shows the models move to new ground, not to a new survey.</span>')),
)

# ---------- Beyond lidar
content["beyond"] = dict(
    lead="Two side checks, neither used in the model: ordinary aerial photographs taken with the leaves off, and the new NISAR radar satellite.",
    body=
    SEC("Leaf-off optical imagery",
        P("With the canopy bare, pads, roads and pits are often visible in an ordinary aerial image. Leaf-on, the same ground is a green blanket.")
        + FIG(img("poster:poster_optical_vs_lidar_9t.png", "beyond_optical_vs_rrim"), "The same ground as a leaf-on aerial photograph (left) and a lidar red relief image map (right).", "wide")
        + FIG(img("talk:leaf_off_google_earth_study_area.jpg", "beyond_leaf_off_google_earth"),
              "Leaf-off imagery of the study area with hand-drawn roads (red) and pits (white). Imagery &copy; Google Earth, 5 April 2014.", "mid")
        + P("Leaf-off photographs are free and frequent, so they could confirm or date features the lidar finds. We have not yet tested them alongside lidar in a model."))
    + SEC("NISAR radar",
          P("NISAR is a NASA&ndash;ISRO satellite carrying an L-band radar, which partly penetrates vegetation. It covers the same ground every 12 days. "
            "We used dates from June 2026 onward over the training block.")
          + FIG(img("talk:nisar_polarizations_training_block.png", "beyond_nisar_polarizations"),
                "NISAR L-band over the training block, summer 2026 mean, 5 m cells. (a) HH. (b) HV. (c) Composite of HH, HV and their difference.", "wide")
          + SIDE(P("<b>It cannot find a pit.</b> A pit floor is about 6 m across; one NISAR backscatter pixel is 10 m and one displacement pixel is 80 m. That is geometry, and no processing fixes it."),
                 FIG(img("nisar:nisar_pit_vs_pixel_9t.png", "beyond_pit_vs_pixel"), "A pit against one NISAR pixel (5 m) and one Sentinel-1 pixel (10 m).")))
    + SEC("What NISAR showed",
          UL("Averaged over hundreds of features, pits read about <b>0.21 dB brighter</b> than matched control spots in summer HV (95% interval +0.13 to +0.28 dB, 506 pits).",
             "Pads read about <b>0.13 dB darker</b> in fall HH, after leaf drop (95% interval &minus;0.17 to &minus;0.06 dB, 650 pads).",
             "Both hold under every control we tried: slope-matched controls, terrain flattening, per-track scoring and 40 control spots per site.",
             "NISAR does not see well hardware at the drawn pads. What first looked like steel was mostly the sunlit faces of the hills the pads are cut into.",
             "Whether the pit signal belongs to wells or to any wet dip is still open; natural hollows sit between zero and the pit value.")
          + SIMPLE("The radar sees that pits and pads differ a little from the forest around them, when you average hundreds. It cannot point to one pad and say there is steel on it.")
          + FIG(img("nisar:nisar_same_pit_three_sensors_9t.png", "beyond_same_pit_three_sensors"), "The same 100 m square through three sensors: aerial photograph, lidar hillshade, Sentinel-1 C-band and NISAR L-band.", "wide")
          + SIDE(P("Radar brightness over the tile follows vegetation type more than canopy structure. That is part of why the feature signals are small."),
                 FIG(img("nisar:nisar_what_radar_follows_9t.png", "beyond_what_radar_follows"), "Share of NISAR HV variation explained by optical vegetation, by lidar canopy and terrain, and by both, across the whole tile and by canopy cover.")))
    + SEC("Where radar could help",
          P("Radar cannot find wells, but it can watch them. Settlement over a failing well is an 80 m question, which is the size of a displacement pixel. "
            "A long candidate list from lidar could be ranked by whether the ground is moving, and radar covers ground that has no lidar yet.")
          + NOTE("<b>Main limit:</b> 8 to 12 dates per track, and only 2 or 3 in fall. The tests were designed for 20 to 30.")),
)

# ---------- Scaling
content["scaling"] = dict(
    lead="The models were built on one county. To test them anywhere else, the same terrain layers have to exist there first. We built them for 46 oil and gas counties across 19 states.",
    body=
    SEC("46 counties, 19 states",
        FIG(img("v22:scale_county_map_us.png", "scale_county_map_us"),
            "Counties with 1 m lidar terrain layers built from USGS 3DEP point clouds. Dot size is the number of source lidar tiles. The large Ohio dots are dense recent surveys.", "wide")
        + STATS([("2,636", "USGS lidar tiles read"), ("2,390", "1 km blocks built, 0 failed"), ("20", "layers per block, the same as the training block"), ("107 GB", "of source point clouds")]))
    + SEC("How the layers were built",
          UL("Each county's tiles were reprojected to its NAD83(2011) UTM zone and split into 1 km cells with a 30 m buffer, so slopes and openness are correct at block edges.",
             "Every block was run through the same builder that made the training block's layers, at 1 m: elevation, surface and canopy height, hillshade, slope, roughness, local relief at four scales, topographic position at three radii, and both openness layers.",
             "Units were checked county by county. Several surveys are in US feet; a missed conversion would put elevations about 3.28 times too high. The ranges match each county's terrain: 58 to 102 m on the Red River plain in Caddo, Louisiana; 1,271 to 1,351 m in the Black Hills foothills of Crook, Wyoming.",
             "327 grid blocks were empty: edges of a county's coverage with no ground inside. They are not failures.")
          + NOTE("<b>Known gap:</b> one Ohio (Licking County) source tile is truncated and unreadable. Its area is empty until the tile is downloaded again."))
    + SEC("Four of them",
          FIG(img("v22:scale_hillshade_gallery_us.png", "scale_hillshade_gallery_us"),
              "1 km hillshades from four counties at 1 m. Ohio: forested hills. Louisiana: rows of round pads and pits in the Caddo field. Texas: open Permian flats. Wyoming: Black Hills foothills.", "wide")
          + P("The Caddo panel shows why this is worth doing: dozens of round pads, the same footprint as in Pennsylvania, on very different ground. "
              "These are layers only. No model has been run on them yet, and each new area will need some hand labels to score against.")),
)

# ---------- Next
content["next"] = dict(
    lead="What the results do not say, what we tried that failed, and what would move the work forward.",
    body=
    SEC("What this does not say",
        UL("Nothing here is a confirmed well. No field visit, no records check. Every detection is a candidate.",
           "One annotator drew everything, so the ground truth carries one person's judgment, and every matched figure is measured against it.",
           "Matched may be underestimated in both test areas: some unlabelled flags could be real features.",
           "Two areas in one county, from one survey, is not evidence of regional generalisation."))
    + SEC("What did not work",
          TABLE(["What we tried", "What happened", "What we took from it"],
                [["Training on DEP well coordinates", "Records sit 50 to 200 m off the pits, or on nothing", "Draw labels by hand on the lidar"],
                 ["Template matching and an ensemble classifier", "A first pass: candidate points scored on hand-built shape features", "Replaced by U-Net segmentation, which learns shape from the labels and returns outlines"],
                 ["Instance segmentation (Mask R-CNN)", "Best validation loss at epoch 1, then climbed: 45.9 million parameters overfit on the training block's labels", "Kept the semantic U-Net"],
                 ["A bigger network for pits", "0.559 to 0.561 IoU with three times the parameters", "Pits are limited by data and labels"],
                 ["Local gridding to remove corn rows", "Smoother heights, rougher shape; starbursts on every tree", "Kept the triangulated surface at 1 m"],
                 ["Road training on more blocks", "The model became under-confident and missed more road", "Fixed recall by re-weighting the road class instead"],
                 ["NISAR as a steel detector", "The bright spots were sunlit hillsides", "Report only averaged pit and pad signals"]],
                "Approaches we tried and set aside."))
    + SEC("What would move it next",
          '<ol class="steps">'
          "<li><b>Field-check a sample of candidates.</b> Turns recall against hand labels into a real rate.</li>"
          "<li><b>A second annotator on a subset.</b> Measures the single-annotator bias, which nothing else can.</li>"
          "<li><b>Finish annotating the 613590 block</b>, so precision can be measured there.</li>"
          "<li><b>A tile from a different survey.</b> The real generalisation test; the 46-county layers make this possible.</li>"
          "<li><b>Cut the pad model's flagged area.</b> Recall is fine; the 10% of ground it asks someone to check is not.</li>"
          "<li><b>Feed the model more than shape.</b> Canopy height and return intensity are built and reach no model yet.</li>"
          "<li><b>Train in the look-alikes.</b> Ponds, cellars and quarry scrapes as a negative class, rather than filtered out afterwards.</li>"
          "<li><b>Put the discarded wide-angle ground back</b> and measure what it does to detection.</li>"
          "<li><b>Tie detections to methane.</b> Rank candidates by measured emissions or ground motion.</li></ol>")
    + SEC("Conclusions",
          '<ol class="concl">'
          "<li>In cross-validation on the training block, the models found 93% of hand-drawn pits while flagging 0.13% of the ground, 91% of pads and 98% of road segments.</li>"
          "<li>On Tile 616591, which no model saw in training, they found 98% of pits and 88% of pads.</li>"
          "<li>Lidar terrain layers and U-Nets can identify likely well-site features beneath forest canopy. Pits needed the smallest search area.</li>"
          "<li>These are candidates, not confirmed wells. The results rest on one lidar survey and one annotator, with no field check.</li>"
          "<li>Terrain layers for 46 more oil and gas counties are built, ready for the next test.</li></ol>"),
)

# ---------- References
REFS = [
    "ASPRS. (2019). LAS specification 1.4-R15. American Society for Photogrammetry and Remote Sensing.",
    "Bofinger, J., Kurz, S., &amp; Schmidt, S. (2006). Aerial survey and systematic evaluation of LiDAR data. In <i>From Space to Place</i>, BAR International Series 1568, 71&ndash;76.",
    "Chiba, T., Kaneta, S., &amp; Suzuki, Y. (2008). Red relief image map: New visualization method for three dimensional data. <i>International Archives of the Photogrammetry, Remote Sensing and Spatial Information Sciences</i>, 37(B2), 1071&ndash;1076.",
    "De Reu, J., et al. (2013). Application of the topographic position index to heterogeneous landscapes. <i>Geomorphology</i>, 186, 39&ndash;49.",
    "Doneus, M. (2013). Openness as visualization technique for interpretative mapping of airborne lidar derived digital terrain models. <i>Remote Sensing</i>, 5(12), 6427&ndash;6442.",
    "Hesse, R. (2010). LiDAR-derived local relief models: A new tool for archaeological prospection. <i>Archaeological Prospection</i>, 17(2), 67&ndash;72.",
    "Kang, M., et al. (2014). Direct measurements of methane emissions from abandoned oil and gas wells in Pennsylvania. <i>PNAS</i>, 111(51), 18173&ndash;18177.",
    "Lin, T.-Y., Goyal, P., Girshick, R., He, K., &amp; Doll&aacute;r, P. (2017). Focal loss for dense object detection. <i>ICCV</i>, 2980&ndash;2988.",
    "OpenTopography. Frequently asked questions: linear &ldquo;corduroy&rdquo; artifacts in DEMs. https://opentopography.org",
    "Pennsylvania DEP. (2023). Orphan and abandoned well plugging program. PA DEP Bureau of Oil and Gas Planning and Program Management.",
    "Riley, S. J., DeGloria, S. D., &amp; Elliot, R. (1999). A terrain ruggedness index that quantifies topographic heterogeneity. <i>Intermountain Journal of Sciences</i>, 5(1&ndash;4), 23&ndash;27.",
    "Ronneberger, O., Fischer, P., &amp; Brox, T. (2015). U-Net: Convolutional networks for biomedical image segmentation. <i>MICCAI</i>, 234&ndash;241.",
    "U.S. Census Bureau. (2023). Cartographic boundary files: States, 1:20,000,000. TIGER/Line road features.",
    "USGS. (2025). Lidar base specification (rev. A). U.S. Geological Survey.",
    "USGS 3D Elevation Program (3DEP) lidar point clouds, Pennsylvania and 19 other states. U.S. Geological Survey.",
    "Weiss, A. D. (2001). Topographic position and landforms analysis. ESRI User Conference, San Diego.",
    "Yokoyama, R., Shirasawa, M., &amp; Pike, R. J. (2002). Visualizing topography by openness. <i>Photogrammetric Engineering and Remote Sensing</i>, 68(3), 257&ndash;265.",
    "NASA/ISRO NISAR mission. L-band SAR products, June 2026 onward. NASA Alaska Satellite Facility DAAC.",
]
content["references"] = dict(
    lead="Sources for the data, methods and layer parameters used on this site.",
    body=SEC("References", '<ol class="refs">' + "".join(f"<li>{r}</li>" for r in sorted(REFS)) + "</ol>")
    + SEC("Data credits", UL("Lidar: USGS 3D Elevation Program.", "Well records: Pennsylvania Department of Environmental Protection.",
                             "Aerial imagery: USDA NAIP; Google Earth (leaf-off, 2014).", "Radar: NASA/ISRO NISAR; ESA Copernicus Sentinel-1.",
                             "Wellhead photograph: Scott Detrow / StateImpact Pennsylvania (2012).")),
)

# ---------------------------------------------------------------- style + script
CSS = """
:root{--ink:#16202b;--mute:#5b6672;--line:#dfe3e8;--bg:#f6f7f9;--acc:#1F5FA8;--acc2:#D97706;--card:#fff}
*{box-sizing:border-box}
body{margin:0;font:17px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;color:var(--ink);background:var(--bg)}
a{color:var(--acc)}
.top{position:sticky;top:0;z-index:20;background:rgba(255,255,255,.96);backdrop-filter:blur(6px);border-bottom:1px solid var(--line)}
.top .in{max-width:76rem;margin:0 auto;padding:.55rem 1.25rem;display:flex;align-items:center;gap:1.2rem;flex-wrap:wrap}
.brand{font-weight:700;font-size:1rem;color:var(--ink);text-decoration:none;white-space:nowrap}
.brand span{color:var(--acc)}
nav.tabs{display:flex;gap:.15rem;flex-wrap:wrap;margin-left:auto}
nav.tabs a{padding:.42rem .7rem;border-radius:7px;text-decoration:none;color:var(--mute);font-size:.92rem;font-weight:500}
nav.tabs a:hover{background:var(--bg);color:var(--ink)}
nav.tabs a.on{background:var(--acc);color:#fff}
.menu{display:none;margin-left:auto;background:none;border:1px solid var(--line);border-radius:7px;padding:.35rem .7rem;font-size:.95rem}
@media(max-width:980px){.menu{display:block} nav.tabs{display:none;width:100%} nav.tabs.open{display:flex}}
.hero{position:relative;color:#fff;background:#0f1a26}
.hero img{width:100%;height:min(62vh,560px);object-fit:cover;display:block;opacity:.72}
.hero .txt{position:absolute;inset:auto 0 0 0;padding:2.5rem 1.25rem 2.2rem;background:linear-gradient(transparent,rgba(8,14,22,.88))}
.hero .txt>div{max-width:76rem;margin:0 auto}
.hero h1{font-size:clamp(1.8rem,3.6vw,3rem);line-height:1.15;margin:0 0 .6rem;max-width:52rem}
.hero p{margin:0;max-width:50rem;font-size:1.08rem;color:#dfe7f0}
.hero .by{margin-top:.9rem;font-size:.92rem;color:#b9c6d4}
.hero .hc{font-size:.8rem;color:#9fb0c2;margin-top:.5rem}
.phead{background:#fff;border-bottom:1px solid var(--line)}
.phead>div{max-width:76rem;margin:0 auto;padding:2.6rem 1.25rem 2rem}
.phead .k{color:var(--acc);font-weight:600;font-size:.85rem;letter-spacing:.06em;text-transform:uppercase}
.phead h1{margin:.2rem 0 .5rem;font-size:clamp(1.7rem,3vw,2.4rem);line-height:1.2}
.phead p{margin:0;color:var(--mute);max-width:52rem;font-size:1.08rem}
main{max-width:76rem;margin:0 auto;padding:1rem 1.25rem 3rem}
section{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:2rem 2.2rem;margin:1.6rem 0;scroll-margin-top:5rem}
@media(max-width:700px){section{padding:1.3rem 1.1rem}}
h2{margin:0 0 1rem;font-size:1.5rem;line-height:1.25}
h2::before{content:"";display:block;width:2.4rem;height:4px;border-radius:2px;background:var(--acc);margin-bottom:.7rem}
p.lead{color:var(--mute);margin-top:-.4rem}
section>p,section>ul,.side>div>p,.side>div>ul{max-width:46rem}
li{margin:.35rem 0}
figure{margin:1.4rem 0;text-align:center}
figure img{max-width:100%;height:auto;border-radius:8px;cursor:zoom-in;max-height:75vh}
figure.mid img{max-width:min(100%,52rem)}
figure.wide img{width:100%;max-width:64rem;max-height:none}
figcaption,.cap{font-size:.88rem;color:var(--mute);text-align:left;margin:.55rem auto 0;max-width:52rem}
.side{display:grid;grid-template-columns:5fr 6fr;gap:2.2rem;align-items:center}
.side figure{margin:0}
@media(max-width:900px){.side{grid-template-columns:1fr}}
.pair .row{display:grid;gap:.9rem;align-items:center}
.pair .row.n2{grid-template-columns:1fr 1fr}
.pair .row img{width:100%;max-height:70vh;object-fit:contain;border-radius:8px;cursor:zoom-in}
@media(max-width:800px){.pair .row.n2{grid-template-columns:1fr}}
.tri{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem}
.tri figure{margin:.5rem 0}
.two{display:grid;grid-template-columns:1fr 1fr;gap:1.5rem}
@media(max-width:900px){.tri,.two{grid-template-columns:1fr}}
.gal{display:grid;gap:1.1rem;margin:1.2rem 0}
.gal.c3{grid-template-columns:repeat(3,1fr)} .gal.c2{grid-template-columns:repeat(2,1fr)}
@media(max-width:900px){.gal.c3,.gal.c2{grid-template-columns:1fr 1fr}} @media(max-width:560px){.gal.c3,.gal.c2{grid-template-columns:1fr}}
.card{border:1px solid var(--line);border-radius:12px;overflow:hidden;background:#fff;display:flex;flex-direction:column}
.card img{width:100%;aspect-ratio:1/1;object-fit:cover;cursor:zoom-in;background:#eef0f3}
.card .cb{padding:.8rem 1rem 1rem}
.card h4{margin:0 0 .2rem;font-size:1.02rem}
.card p{margin:.2rem 0;font-size:.9rem;color:var(--mute)}
.card p.q{color:var(--acc);font-weight:600;font-style:italic}
.simple{border-left:4px solid var(--acc2);background:#fdf6ec;border-radius:0 10px 10px 0;padding:.9rem 1.2rem;margin:1.3rem 0;max-width:52rem}
.simple span{font-size:.78rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#9a5300}
.simple p{margin:.25rem 0 0}
.note{border:1px solid #c9d8ea;background:#f1f6fc;border-radius:10px;padding:.8rem 1.1rem;margin:1.2rem 0;font-size:.95rem;max-width:52rem}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(13rem,1fr));gap:1rem;margin:1.2rem 0}
.stat{background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:1.1rem 1.2rem}
.stat .num{font-size:2.3rem;font-weight:700;color:var(--acc);line-height:1.1}
.stat .lab{font-size:.9rem;color:var(--mute);margin-top:.35rem}
.small{font-size:.88rem;color:var(--mute)}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(15rem,1fr));gap:1rem}
.tile{display:flex;flex-direction:column;border:1px solid var(--line);border-radius:12px;overflow:hidden;text-decoration:none;color:var(--ink);background:#fff;transition:transform .15s,box-shadow .15s}
.tile:hover{transform:translateY(-3px);box-shadow:0 8px 22px rgba(20,40,70,.12)}
.tile img{width:100%;height:9.5rem;object-fit:cover}
.tile b{padding:.75rem 1rem 0} .tile span{padding:.2rem 1rem 1rem;font-size:.9rem;color:var(--mute)}
.tw{overflow-x:auto}
table{border-collapse:collapse;width:100%;margin:1.2rem 0 .3rem;font-size:.94rem}
th{text-align:left;background:var(--bg);border-bottom:2px solid var(--ink);padding:.55rem .7rem;font-weight:600}
td{padding:.5rem .7rem;border-bottom:1px solid var(--line);vertical-align:top}
tr.band td{background:#eef3f9;font-weight:600;color:var(--acc)}
.tcap{font-size:.88rem;color:var(--mute);margin:.3rem 0 1rem;max-width:52rem}
details{border:1px solid var(--line);border-radius:10px;margin:1.2rem 0;background:#fbfcfd}
summary{cursor:pointer;padding:.8rem 1.1rem;font-weight:600;color:var(--acc)}
.dbody{padding:0 1.2rem 1rem}
ol.steps li,ol.concl li{margin:.6rem 0;max-width:50rem}
ol.refs li{margin:.5rem 0;font-size:.93rem;max-width:56rem}
.cmpw{margin:1.2rem auto 0;max-width:46rem}
.cmp{position:relative;overflow:hidden;border-radius:8px}
.cmp img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.cmp .bar{position:absolute;top:0;bottom:0;width:3px;background:#fff;box-shadow:0 0 6px rgba(0,0,0,.5);left:50%}
.cmprange{width:100%;margin:.6rem 0 0;accent-color:var(--acc)}
.pn{display:flex;justify-content:space-between;gap:1rem;margin:2rem 0 0}
.pn a{flex:1;border:1px solid var(--line);background:#fff;border-radius:12px;padding:1rem 1.2rem;text-decoration:none;color:var(--ink)}
.pn a:hover{border-color:var(--acc)} .pn small{display:block;color:var(--mute)} .pn .nx{text-align:right}
footer{border-top:1px solid var(--line);background:#fff}
footer div{max-width:76rem;margin:0 auto;padding:1.5rem 1.25rem;font-size:.88rem;color:var(--mute)}
dialog{border:0;padding:0;background:transparent;max-width:96vw;max-height:94vh}
dialog::backdrop{background:rgba(8,12,18,.88)}
dialog img{max-width:96vw;max-height:94vh;display:block;border-radius:6px;cursor:zoom-out}
"""
JS = """
(function(){
  var m=document.querySelector('.menu'),t=document.querySelector('nav.tabs');
  if(m)m.addEventListener('click',function(){t.classList.toggle('open');});
  document.querySelectorAll('.cmpw').forEach(function(w){
    var o=w.querySelector('.over'),b=w.querySelector('.bar'),r=w.querySelector('.cmprange');
    function set(v){o.style.clipPath='inset(0 0 0 '+v+'%)';b.style.left=v+'%';}
    set(+r.value); r.addEventListener('input',function(){set(+r.value);});
  });
  var d=document.createElement('dialog'),di=document.createElement('img');d.appendChild(di);document.body.appendChild(d);
  d.addEventListener('click',function(){d.close();});
  document.querySelectorAll('figure img, .card img').forEach(function(i){
    i.addEventListener('click',function(){di.src=i.src;di.alt=i.alt;d.showModal();});
  });
})();
"""


def page(key, label):
    c = content[key]
    nav = "".join(f'<a href="{p}.html" class="{"on" if p == key else ""}">{t}</a>' for p, t in PAGES)
    if key == "index":
        head = (f'<div class="hero"><img src="{c["hero"][0]}" alt="Old access roads on a red relief image map">'
                f'<div class="txt"><div><h1>{TITLE}</h1><p>{SUB}</p>'
                '<p class="by">Colton Goodrich &middot; University of Houston, Cullen College of Engineering &middot; National Center for Airborne Laser Mapping (NCALM)</p>'
                f'<p class="hc">{c["cap"]}</p></div></div></div>')
    else:
        idx = [p for p, _ in PAGES].index(key)
        head = f'<div class="phead"><div><div class="k">{idx:02d} &middot; {label}</div><h1>{label}</h1><p>{c["lead"]}</p></div></div>'
    body = c["body"]
    n = iter(range(1, 999))
    body = re.sub(r"Figure @@N@@\.", lambda m: f"Figure {next(n)}.", body)
    t = iter(range(1, 99))
    body = re.sub(r"Table @@T@@\.", lambda m: f"Table {next(t)}.", body)
    keys = [p for p, _ in PAGES]
    i = keys.index(key)
    pn = '<div class="pn">'
    if i > 0:
        pn += f'<a href="{keys[i-1]}.html"><small>&larr; Previous</small>{PAGES[i-1][1]}</a>'
    if i < len(keys) - 1:
        pn += f'<a class="nx" href="{keys[i+1]}.html"><small>Next &rarr;</small>{PAGES[i+1][1]}</a>'
    pn += "</div>"
    title = TITLE if key == "index" else f"{label} | {TITLE}"
    return ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>{title}</title><meta name=\"description\" content=\"{esc(SUB)}\"><style>{CSS}</style></head><body>"
            f'<header class="top"><div class="in"><a class="brand" href="index.html">Orphaned Wells <span>&middot;</span> Lidar</a>'
            f'<button class="menu" aria-label="Menu">Menu</button><nav class="tabs">{nav}</nav></div></header>'
            f"{head}<main>{body}{pn}</main>"
            '<footer><div>Features shown are candidates, not confirmed wells. Lidar: USGS 3DEP. Well records: Pennsylvania DEP. '
            'The original class talk is at <a href="talk/">talk/</a>.</div></footer>'
            f"<script>{JS}</script></body></html>")


for key, label in PAGES:
    (OUT / f"{key}.html").write_text(page(key, label), encoding="utf-8")
    print("wrote", OUT / f"{key}.html")
print(len(_done), "images in", IMG)
