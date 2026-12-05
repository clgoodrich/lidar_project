"""Build the class website around the 10-minute talk: the talk's slides in order, each with the
explanation that did not fit on the slide. Replaces the v22 ten-tab site (2026-12-05, user request:
"cut out the details irrelevant to the presentation"; the data-quality, scaling-up, 613590-block and
architecture-comparison material is gone). Plain, hand-built look: one column, serif text, text links.

Inputs : C:/Users/colto/Documents/GitHub/remote_sensing_class/talk/assets/   (v21 talk figures)
         docs/presentation/v21_remotesensing/RemoteSensing_option2_v21.pptx  (the 45-slide deck the talk was cut from;
             its dropped slides come back here: definitions, DEP offsets, each terrain layer, each annotation layer,
             rim-floor matching, probability and cutoff, Tile 616591 found, further research, appendix tables.
             Left out: slide 29 (train/val/test in red and green, fails the colourblind rule) and the slide 42
             coherence numbers (pre-June 2026 beta data). Permian lines in the notes are not used.)
         agu_poster/figures/  (five folds, seven channels around one pit)
Output : C:/Users/colto/Documents/GitHub/remote_sensing_class/
             index.html method.html results.html limits.html references.html
             img/  (wiped and rebuilt, so only figures in use are left)
         The v22 pages (problem, data, terrain, labels, model, beyond, scaling, next) are deleted.
         talk/ is left alone.
Run    : python docs/presentation/v23_website/_build_talk_site.py   (system Python: python-pptx)

Numbers are the ones on the v21 talk slides (2026-12-01). Area names: "training block", "Tile 616591".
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
TALK = OUT / "talk" / "assets"
V21 = ROOT / "docs/presentation/v21_remotesensing/RemoteSensing_option2_v21.pptx"   # the 45-slide deck the talk was cut from
POSTER = ROOT / "agu_poster/figures"

if IMG.exists():
    shutil.rmtree(IMG)
IMG.mkdir(parents=True)
for old in ["problem", "data", "terrain", "labels", "model", "beyond", "scaling", "next"]:
    (OUT / f"{old}.html").unlink(missing_ok=True)


_deck = None


def _v21_pic(slide, k):
    global _deck
    if _deck is None:
        _deck = Presentation(V21)
    pics = [sh for sh in _deck.slides[slide - 1].shapes if sh.shape_type == 13]
    return pics[k].image.blob


def img(src, name, crop_bottom=0):
    """src: 'v21:<slide>_<k>' | 'talk:<file>' | 'poster:<file>'. crop_bottom trims a footnote off the image."""
    kind, ref = src.split(":", 1)
    if kind == "v21":
        sl, k = ref.split("_")
        blob = _v21_pic(int(sl), int(k))
    else:
        blob = ({"talk": TALK, "poster": POSTER}[kind] / ref).read_bytes()
    im = Image.open(io.BytesIO(blob))
    fmt = im.format
    if crop_bottom:
        im = im.crop((0, 0, im.width, im.height - crop_bottom))
    if im.width > 1800:
        im = im.resize((1800, round(im.height * 1800 / im.width)), Image.LANCZOS)
    if fmt == "JPEG" or len(blob) > 900_000:
        p = IMG / f"{name}.jpg"
        im.convert("RGB").save(p, quality=85, optimize=True)
    else:
        p = IMG / f"{name}.png"
        im.save(p, optimize=True)
    return f"img/{p.name}"


esc = html.escape


def P(*ps):
    return "".join(f"<p>{p}</p>" for p in ps)


def UL(*items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def FIG(src, cap, w=""):
    st = f' style="max-width:{w}"' if w else ""
    return (f'<figure><a href="{src}"><img src="{src}" alt="{esc(re.sub("<[^>]+>", "", cap))}"{st}></a>'
            f"<figcaption>Figure @@N@@. {cap}</figcaption></figure>")


def TWO(a, b, cap):
    return (f'<figure><div class="two"><a href="{a}"><img src="{a}" alt=""></a><a href="{b}"><img src="{b}" alt=""></a></div>'
            f"<figcaption>Figure @@N@@. {cap}</figcaption></figure>")


def SLIDE(base, over, cap, aspect="1/1"):
    return (f'<figure><div class="cmp" style="aspect-ratio:{aspect}"><img src="{base}" alt="">'
            f'<img class="over" src="{over}" alt=""><div class="bar"></div></div>'
            f'<input class="rng" type="range" min="0" max="100" value="50" aria-label="slider">'
            f"<figcaption>Figure @@N@@. {cap}</figcaption></figure>")


def GRID(items):
    """items: (src, caption). A plain grid of small figures, each with its own caption."""
    cells = "".join(f'<figure><a href="{s}"><img src="{s}" alt=""></a><figcaption>{c}</figcaption></figure>' for s, c in items)
    return f'<div class="grid">{cells}</div>'


def TABLE(head, rows, cap):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = ""
    for r in rows:
        if isinstance(r, str):
            b += f'<tr><td colspan="{len(head)}"><i>{r}</i></td></tr>'
        else:
            b += "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>"
    return f'<table><tr>{h}</tr>{b}</table><p class="cap">Table @@T@@. {cap}</p>'


def H(title, sid):
    return f'<h2 id="{sid}">{title}</h2>'


# ------------------------------------------------------------------ pages
PAGES = [("index", "Background"), ("method", "Method"), ("results", "Results"),
         ("limits", "Limits and conclusions"), ("references", "References")]
TITLE = "Predicting orphaned oil and gas well sites from airborne lidar with machine learning in western Pennsylvania"
body = {}

body["index"] = (
    '<p class="intro">These pages go with my 10-minute talk for the remote sensing class. They follow the slides in order. '
    "Under each one is the part I did not have time to say: where the numbers come from, why we made each choice, and what the figures show. "
    'The talk page itself is still at <a href="talk/">talk/</a>.</p>'
    + P("In short, what we did:")
    + UL("Drew the pits (inside and outside edge), pads, roads and drainage by hand on bare-earth lidar.",
         "Trained U-Net models on one block and used them to predict in an area next to it they had never seen.",
         "Tested the new NISAR radar data (L-band) as a side check.")
    + H("The problem", "problem")
    + FIG(img("talk:s02_the_problem_1.png", "problem_oilfield_1800s"), "An oil field in western Pennsylvania in the 1800s.", "34rem")
    + P("The first American oil wells were drilled in Pennsylvania in the mid-1800s. At its peak the state produced about 77% of the world's oil.",
        "There was no real regulation. When a well stopped paying, the operator walked away, and that was legal. "
        "More than 350,000 wells are documented statewide, and the number actually drilled is higher, because for most of that time nobody had to write it down.",
        "The Pennsylvania Department of Environmental Protection (DEP) splits old wells into two groups. "
        "An <i>abandoned</i> well has not produced for 12 months, and its operator still has to plug it. "
        "An <i>orphaned</i> well was abandoned before 1985 and has no responsible operator left, so the cost of plugging it falls on the public.",
        "Unplugged wells leak methane, a strong greenhouse gas (Kang et al., 2014), and can let brine and oil reach groundwater. "
        "The 2021 Infrastructure Act set aside $4.7 billion to plug them. The hard part is finding them. Most are decades old and sit under forest that has grown back over them.")
    + FIG(img("v21:4_0", "problem_documented_wells_pa"), "Documented wells in western Pennsylvania (yellow) on satellite imagery. Each dot is a DEP well record.")
    + "<h3>What does an orphaned well look like?</h3>"
    + FIG(img("v21:5_0", "problem_exposed_wellhead"), "An exposed wellhead in overgrown brush. Photograph: Scott Detrow / StateImpact Pennsylvania, 2012.", "30rem")
    + P("Sometimes it is a pipe sticking out of the brush, like this one. More often it is nothing you can see from the air: a dip in the ground under the trees. "
        "There are more than 35,000 of these wells in Pennsylvania, and they are hazardous: gas escapes, they pollute groundwater, and an open casing is easy to trip in.")
    + H("Why lidar?", "lidar")
    + P("Lidar is a laser on an aircraft. It fires pulses at the ground and times each return, which gives a distance and so a height. "
        "Some pulses find gaps in the leaves and reach the dirt. If we keep only those ground returns, we get a map of the bare earth under the trees. "
        "Roads, pads and collapse pits show up on it. At 0.5 m cells, features wider than about 1 m can be resolved.")
    + SLIDE(img("talk:why_lidar_ground_rrim.png", "why_lidar_ground_rrim"), img("talk:why_lidar_forest_aerial.jpg", "why_lidar_forest_aerial"),
            "The same place as an aerial photograph (forest canopy) and as a lidar red relief image map (the ground beneath). Drag the slider.", "1192/883")
    + H("Study area", "study")
    + P("Venango and McKean counties sit on the Appalachian Plateau: moderate to steep slopes, deeply cut stream valleys, and dense deciduous and mixed forest. "
        "The area has more than 150 years of coal, oil and gas extraction behind it.",
        "All of the training and cross-validation is in one 4.5 by 4.5 km block in Venango County (nine 1.5 km lidar tiles). "
        "Tile 616591, a 1.5 km tile to the west, is the test tile, and no model trained on it.")
    + TWO(img("talk:s03_study_area_1.jpg", "study_training_block_wells"), img("talk:s03_study_area_2.png", "study_counties_pa"),
          "Left: the 4.5 km training block in Venango County with DEP well records. Right: the study counties in Pennsylvania.")
    + TABLE(["", ""],
            [["Lidar", "USGS 3D Elevation Program (3DEP), quality level 2 (QL2)"],
             ["Flown", "Leaf-off, November 2019 to March 2020, Leica ALS80, 1,400 to 2,400 m above ground"],
             ["Ground points", "About 2.7 per m&sup2;"],
             ["Elevation model", "Bare earth, 0.5 m cells"]],
            "The survey. QL2 is a USGS grade that sets a minimum point density and vertical accuracy (USGS, 2025).")
    + P("What QL2 asks for, next to what we measured. The left table is what a QL2 collection typically looks like, not the logged values for this flight.")
    + '<div class="tables">'
    + "<div>" + TABLE(["Parameter", "Typical value"],
            [["Sensor", "Leica ALS80"], ["Laser", "Nd:YAG, 1064 nm (near infrared)"], ["Pulse rate", "200 to 400 kHz"],
             ["Flying height", "1,400 to 2,400 m above ground"], ["Airspeed", "100 to 130 knots"], ["Swath width", "750 to 1,500 m"],
             ["Swath overlap", "30 to 60%"], ["Footprint", "0.25 to 0.50 m across"], ["Beam divergence", "0.22 to 0.30 mrad"],
             ["Platform", "Fixed-wing (e.g. Cessna Caravan)"]],
            "Typical 3DEP QL2 collection.") + "</div><div>"
    + TABLE(["QL2 requirement", "Value"],
            [["Nominal pulse spacing", "&le; 0.71 m"], ["Point density", "&ge; 2.0 pts/m&sup2;"], ["DEM cell size", "1.0 m"],
             ["Vertical accuracy", "RMSE &le; 0.10 m"], ["Relative accuracy", "&le; 0.06 m (smooth ground)"], ["Returns per pulse", "&ge; 3"],
             ["Season", "Leaf-off preferred, snow-free required"], ["Format", "LAS 1.4, point formats 6 to 10"],
             ["<b>Our ground density</b>", "<b>About 2.7 ground pts/m&sup2;</b>"]],
            "QL2 requirements (USGS, 2025). Our ground-point density alone is above the 2.0 minimum for all points.")
    + "</div></div>"
)

LAYER_FIGS = [
    (11, "slope", "<b>Slope.</b> How steep is it? Flat is dark, steep is bright. A pit is a flat floor ringed by steep walls, so it shows as a bright ring around a dark center."),
    (12, "roughness", "<b>Roughness.</b> Is it bumpy? How much the surface wobbles over a short distance (Riley et al., 1999). A silted pit floor is smooth."),
    (13, "tpi", "<b>Topographic position (TPI).</b> Is it higher or lower than its neighbors? (Weiss, 2001). Ridges are positive, hollows negative; a pit is a small patch of strong negative."),
    (14, "lrm", "<b>Local relief (LRM).</b> Are there odd bumps? The panel title's 25 is the window in cells, so 12.5 m. The ground minus a smoothed copy of itself (Hesse, 2010). Hills cancel and the small man-made stuff is left."),
    (15, "openness_pos", "<b>Positive openness.</b> Does it stick out? How much sky a point can see (Yokoyama et al., 2002). High on ridges, low in ditches."),
    (16, "openness_neg", "<b>Negative openness.</b> Is it down inside something? How enclosed a point is. Standing in a pit, most of the view is blocked. The single most useful layer for pits."),
    (17, "hillshade", "<b>Hillshade.</b> What if a sun shone on it? Shadows from a fake sun. Easy for the eye, but not data, and not given to the model."),
    (19, "rrim", "<b>Red relief image map (RRIM).</b> Shape without a fake sun (Chiba et al., 2008). Red is slope, brightness is openness."),
]

LAYERS = [
    ("Slope", "how steep each cell is. A pit is a flat floor ringed by steep walls, so it shows as a bright ring around a dark centre."),
    ("Roughness", "how much the surface wobbles over a short distance (Riley et al., 1999). A silted pit floor is smooth."),
    ("Topographic position (TPI)", "whether a cell is higher or lower than its neighbors (Weiss, 2001). A pit is a small patch of strongly negative values."),
    ("Local relief (LRM)", "the ground minus a heavily smoothed copy of itself (Hesse, 2010). Hills cancel out and small man-made shapes are left."),
    ("Positive and negative openness", "how much sky a cell can see, and how enclosed it is (Yokoyama et al., 2002). Standing in a pit, most of the view is blocked. Negative openness turned out to be the most useful single layer for pits."),
    ("Hillshade", "a fake sun casting shadows. Easy to read, but features lined up with the sun wash out. Not given to the model."),
    ("Red relief image map (RRIM)", "slope as red and openness as brightness, with no sun (Chiba et al., 2008). Most maps on these pages are RRIMs: teal is a dip, bright yellow-white is a rim or ridge, red is steep."),
]

body["method"] = (
    H("Pipeline overview", "pipeline")
    + FIG(img("talk:s04_pipeline_overview_1.png", "method_pipeline"), "Processing pipeline, from lidar to candidate outlines.")
    + P("The whole method in one line: bare-earth lidar, seven terrain layers at 0.5 m, labels drawn by hand, a split by area instead of by feature, "
        "a U-Net for each feature type, five-fold cross-validation, a probability cutoff, and candidate outlines. Tile 616591 is held back for the end.")
    + H("Step 1: terrain derivatives", "derivatives")
    + FIG(img("talk:s05_step_1_terrain_derivatives_1.jpg", "method_terrain_eleven"),
          "Eleven views of one hillside. Blue borders mark the seven layers fed to the U-Net.")
    + P("A derivative asks one question about the shape of the ground at every cell and draws the answer as an image. "
        "No single one separates a pit from everything else, so the model reads seven at once. "
        "Here they are one at a time, all on the same small window of the training block (scale bar 50 m), with the question each one answers.")
    + GRID([(img(f"v21:{sl}_0", f"method_layer_{nm}"), c) for sl, nm, c in LAYER_FIGS])
    + P("The red relief image map needs one more word, since most maps on these pages are RRIMs. "
        "Hillshade invents a sun direction, so anything lined up with that direction washes out. The RRIM uses no sun. "
        "It puts slope in as red and the difference between positive and negative openness in as brightness, so shape reads the same from every direction (Chiba et al., 2008). "
        "Teal is a dip (a valley, road bed or pit floor), bright yellow-white is a rim or ridge, grey is flat, red is steep.",
        "Why red? It has a long, obvious ramp from white to full color, and Chiba found it gave the strongest 3D impression. "
        "Slope (how red) and shape (how bright) stay separate to the eye, and red sits cleanly on top of ordinary topographic maps.")
    + FIG(img("v21:18_0", "method_rrim_recipe"), "How a red relief image map is built: positive and negative openness are differenced for brightness, and slope is added as red.")
    + FIG(img("poster:poster_channels_one_pit_9t.png", "method_seven_channels_one_pit"),
          "The seven input layers around one pit: local relief with 12.5 m and 2.5 m windows (labelled 25 and 5, the window in cells), slope, topographic position, positive and negative openness, roughness.")
    + P("Window sizes come from the literature rather than guesses: TPI radii of 5, 15 and 25.5 m (Weiss, 2001; De Reu et al., 2013), "
        "local relief windows of 5 to 51 cells (Hesse, 2010), an 11 by 11 roughness kernel (Riley et al., 1999), and a 25 m openness radius (Yokoyama et al., 2002).")
    + TABLE(["Parameter", "Value", "Source"],
            [["DEM cell size", "0.5 m", "Hesse (2010); Doneus (2013)"],
             ["TPI radii", "5 / 15 / 25.5 m", "Weiss (2001); De Reu et al. (2013)"],
             ["Local relief windows", "5 to 51 cells", "Hesse (2010); Bofinger et al. (2006)"],
             ["Roughness kernel", "11 &times; 11 cells", "Riley et al. (1999)"],
             ["Openness radius", "25 m", "Yokoyama et al. (2002)"]],
            "Layer settings and where each came from.")
    + H("Why we drew our own labels", "labels")
    + FIG(img("talk:dep_records_rrim_training_block.png", "method_dep_records_rrim"),
          "DEP well records (blue dots) on a red relief image map from bare-earth lidar. The two yellow dashed rings mark records with no pit within 50 m.", "36rem")
    + P("The obvious answer key would be the state's well list. It doesn't work. "
        "Coordinates recorded before about 1990 were read off paper plat maps, and they can be 50 to 200 m off. "
        "Some records have no pit under them at all, and many clear pits have no record.",
        "A model trained on those points would learn to reproduce bad coordinates. So every label was drawn by hand on the lidar instead.")
    + FIG(img("v21:8_0", "method_dep_offsets_hillshade"),
          "A closer look on hillshade: DEP well records (red dots) and the pits we could see (white stars). Many dots sit off the pits, and some pits have no dot.", "34rem")
    + P("One terrain layer is not enough either. Local relief and topographic position on their own also light up natural hollows, which is why the model reads seven.")
    + H("What we drew by hand", "drawn")
    + FIG(img("talk:label_overview_training_block.png", "method_label_overview"),
          "Hand-drawn pits, pads, roads and drainage on the red relief image map, a 1.2 km window of the 4.5 km training block.", "36rem")
    + P("Each layer separately, with the numbers for the whole training block. The maps show a window of it.")
    + GRID([(img("v21:21_0", "method_drawn_roads"),
             "<b>Roads.</b> 206.1 km in the training block, 1,358 lines, median 106 m and mean 152 m long. Plus 61 lines (7.0 km) drawn as <i>not</i> road: things that look like roads and are not, so the model learns to reject them."),
            (img("v21:22_0", "method_drawn_drainage"),
             "<b>Drainage.</b> 45.0 km, training block only. 594 lines cut into 1,791 training segments (median 21 m). 27.5 km stream, 1.9 km short channels, 15.6 km unlabeled. Not a target: from above a ditch looks like a road, and the road model kept mixing them up."),
            (img("v21:23_0", "method_drawn_pads"),
             "<b>Pads.</b> 650 pads, 1.15 km&sup2; in total. Median 1,645 m&sup2; (about 40 m on a side), mean 1,771 m&sup2;; the middle 80% fall between 1,029 and 2,614 m&sup2;."),
            (img("v21:24_0", "method_drawn_pit_rims"),
             "<b>Pit rims (outside).</b> 506 outlines, 96,600 m&sup2;. Median 183 m&sup2;, mean 191 m&sup2;; middle 80% between 121 and 267 m&sup2;. 503 pair with a floor, giving 81,500 m&sup2; of measurable wall."),
            (img("v21:25_0", "method_drawn_pit_floors"),
             "<b>Pit floors (inside).</b> 503 floors, 14,700 m&sup2;. Median 26 m&sup2;, mean 29 m&sup2;; middle 80% between 14 and 47 m&sup2;. A floor is only 15% of its rim's area; the rest is wall."),
            (img("v21:27_0", "method_rim_floor_matching"),
             "<b>Matching rims to floors.</b> Each pit was drawn twice, and nothing linked the two drawings. Code paired each floor with the rim it overlaps most: 503 floors and 506 rims gave 503 pairs, leaving 4 rims with no floor.")])
    + P("Rim and floor are drawn as separate layers because they look completely different to the laser: one is flat and the other is sloped. "
        "The wall between them is where most of the shape information is.")
    + H("Measured pit morphology", "morphology")
    + FIG(img("talk:s07_measured_pit_morphology_1.png", "method_pit_cross_section"), "Cross-section of the median pit, true scale.")
    + FIG(img("talk:s07_measured_pit_morphology_2.png", "method_pit_plan"), "The median pit from above. Blue: outer rim. Orange: floor.", "34rem")
    + P("Measured over the 503 pits that have both a rim and a floor: 0.54 m deep at the median, 15.3 m across the rim, 5.8 m across the floor. "
        "That is half a meter of depth spread over fifteen meters, so a pit is a shallow dish, not a hole.",
        "This is why cell size and vertical accuracy matter so much, and why the model learns the floor and the wall as two separate classes.")
    + H("Preprocessing: the spatial block split", "split")
    + FIG(img("talk:s08_preprocessing_the_spatial_bl_1.png", "method_block_split"),
          "The training block cut into 375 m squares. Each square is assigned whole to train, validation, test or unused.", "32rem")
    + P("The training block is cut into a 12 by 12 grid of 375 m squares. Whole squares go to training, validation or testing. Individual pits are never split.",
        "If we split pit by pit, a training pit could sit 30 m from a test pit, on the same hillside in the same light. "
        "The model would be recognizing the hillside, and the score would look great and mean nothing.",
        "To score every feature, the squares are dealt into five groups. Five models are trained. Each one trains on three groups, "
        "uses one to pick when to stop and where to set the cutoff, and is scored on the last. Every pit is scored exactly once, by a model that never saw it. "
        "Pits, pads and roads share the same squares, so no square is test ground for one and training ground for another.")
    + FIG(img("poster:poster_cv_folds_pit_9t.png", "method_cv_folds"), "The five held-out sets of squares. Blue squares are the test blocks of each fold.")
    + H("Model building: the network", "network")
    + FIG(img("talk:s09_model_building_the_network_1.png", "method_unet"), "U-Net: seven terrain layers in, three classes out (background, pit floor, pit wall).", "40rem")
    + P("The network is a U-Net (Ronneberger et al., 2015), a standard design, not a custom one. "
        "Seven terrain layers go in, and for every half-meter cell it returns one probability per class. "
        "It is U-shaped because it zooms out to see a hollow on a hillside, then zooms back in to place the edge.",
        "Pits cover about 0.2% of the ground, so a model that says \"no pit\" everywhere is 99.8% correct and useless. "
        "A focal loss (Lin et al., 2017) fixes that. It counts background at 0.05 against 0.475 each for floor and wall, and spends most of its effort on the hard cells near pit edges.",
        "Training uses 128 m patches (256 cells) around drawn pits. Each patch center is shifted by up to 30 m, so the pit is not always in the middle, "
        "and a shifted patch is clipped so it can't reach into a held-out square.",
        "The network works in levels. The top level holds 32 filtered copies of the image (channels), and each level down doubles that (32, 64, 128, 256) while halving the image size, then it climbs back up.")
    + H("What the model outputs, and committing to an answer", "output")
    + TWO(img("v21:31_0", "method_pit_probability"), img("v21:32_0", "method_pit_argmax"),
          "Left: pit-floor probability for every half-meter cell, 0 (white) to 1 (dark blue). Right: what the model commits to, floor in yellow and wall in cyan.")
    + P("The model does not say yes or no. It gives a probability for every half-meter cell: 0.9 is very sure, 0.1 is barely. "
        "That is more useful than a verdict, because it leaves the decision about how cautious to be until afterwards.",
        "A cutoff turns it into an answer. Above it, a cell becomes part of a candidate; below it, nothing. "
        "Lowering the cutoff catches more real pits and more junk. Raising it is cleaner and misses more. "
        "There is no correct setting, only the one that suits what happens next. "
        "We set it on the validation squares with the F2 score, which counts finding a feature twice as much as avoiding a false flag.")
)

body["results"] = (
    H("Testing tile", "testing")
    + FIG(img("talk:s10_testing_tile_1.png", "results_tile616591_locator"), "Tile 616591 relative to the training block.", "36rem")
    + P("Everything up to here was trained and cross-validated on the training block. Tile 616591 is 1.5 km west of it, and no model saw any part of it. "
        "We picked it because it had the most hand-drawn pads in that area: 86 pads and 62 pits.",
        "All five fold models ran on it unchanged, with the cutoffs from the training block, and their probabilities were averaged. "
        "Changing the cutoffs here would have meant tuning to the test.")
    + H("Tile 616591: pits", "pits")
    + SLIDE(img("talk:slider_pit_prob.png", "slider_pit_prob"), img("talk:slider_pit_rrim.png", "slider_pit_rrim"),
            "A 400 m window of Tile 616591: the red relief image map with hand-drawn pits outlined in yellow, and the model's pit probability (mean of the five fold models, black 0 to white 0.5). Drag the slider.")
    + P("The models found 61 of the 62 drawn pits (98%), and 94% at the stricter overlap test explained below. They flagged 0.14% of the tile.",
        "Precision is 52%. It may be underestimated, because some of the flags with no drawing under them could be real pits we did not draw.")
    + H("Tile 616591: pads", "pads")
    + SLIDE(img("talk:slider_pad_prob.png", "slider_pad_prob"), img("talk:slider_pad_rrim.png", "slider_pad_rrim"),
            "The same window with hand-drawn pads outlined in yellow, and the model's pad probability (black 0 to white 1). Drag the slider.")
    + P("The models found 76 of the 86 drawn pads (88%), and 67% at the stricter test. Precision is 54%, possibly underestimated for the same reason.",
        "Pads score lower on the strict test because where a pad ends and a wide road begins is a judgment call. The model often finds the pad but draws the edge somewhere else.")
    + H("Tile 616591: what was found", "found")
    + FIG(img("v21:36_0", "results_tile616591_found"),
          "The northern 750 m of Tile 616591. (a) Red relief image map with hand-drawn pads (yellow dashed) and pits. (b) Pads and pits predicted by the five fold models.")
    + UL("Pits: 118 predicted against 62 drawn, recall 98% at a cutoff of 0.41. The five single models average 96% (standard deviation 2 points), so the averaged models are not hiding one lucky model.",
         "Pads: 142 predicted against 86 drawn, recall 88% at a cutoff of 0.54. Single models average 86% (standard deviation 1 point).",
         "Precision (52% pits, 54% pads) may be underestimated: some of the extra predictions could be real features nobody drew.")
    + H("What the numbers say", "numbers")
    + P("Every score here is on ground the models did not train on. How to read them:")
    + UL("<b>Recall</b> is the share of the features we drew that the model found. 61 of 62 drawn pits found is 98%.",
         "<b>Precision</b> is the share of the model's flags that match something we drew. A flag that matches no drawing counts against it, even if it is real.",
         "<b>Found</b> means the model's outline overlaps the drawn one by at least 30% (intersection over union, IoU, of 0.3). The stricter column uses 0.5.",
         "<b>Flagged</b> is the share of all the ground above the cutoff, which is the area a person would have to go and check.")
    + TABLE(["", "Recall", "Recall at IoU 0.5", "Precision", "Flagged"],
            ["Training block, cross-validation",
             ["Pits (503)", "93%", "82%", "63%", "0.13%"],
             ["Pads (650)", "91%", "77%", "59%", "10%"],
             ["Roads (735 segments)", "98%", "&ndash;", "&ndash;", "5.0%"],
             "Tile 616591, never trained on",
             ["Pits (62)", "98%", "94%", "52%", "0.14%"],
             ["Pads (86)", "88%", "67%", "54%", "11%"]],
            "Detection scores. Roads are cut into 40 m segments and scored only where the whole road was held out, so there is no precision for them. "
            "Precision may be underestimated in both areas.")
    + P("Pits are the strongest result: nearly every drawn pit found, from about a tenth of a percent of the map. "
        "Pads are found about as often, but the pad model flags a tenth of the ground. A pit is a shape nature rarely makes, while a flat patch of ground is common, "
        "so the pad model has many more look-alikes to sort out.")
    + H("Extra checks: optical and radar", "extra")
    + P("Two side checks. Neither one is used in the model.")
    + "<h3>Leaf-off optical imagery</h3>"
    + FIG(img("talk:leaf_off_google_earth_study_area.jpg", "results_leaf_off_google_earth"),
          "Leaf-off imagery of the study area with hand-drawn roads (red) and pits (white). Imagery &copy; Google Earth, 5 April 2014.")
    + P("With the leaves down, pads, roads and some pits can be seen in an ordinary aerial photo like this one. "
        "Leaf-off photos are free and taken often, so they could help confirm or date what the lidar finds. We have not tried them in the model yet.")
    + "<h3>NISAR radar</h3>"
    + FIG(img("talk:nisar_polarizations_training_block.png", "results_nisar_polarizations"),
          "NISAR L-band over the training block, summer 2026 mean, 5 m. (a) HH. (b) HV. (c) Composite of HH, HV and their difference. Track 162, bar 1 km.")
    + P("NISAR is a new NASA and Indian Space Research Organisation (ISRO) radar satellite. Its L-band signal partly gets through vegetation, and it passes over the same ground every 12 days. "
        "We used dates from June 2026 on.",
        "Averaged over hundreds of features, pits read about 0.2 dB brighter than matched control spots in summer, and pads about 0.13 dB darker in fall after the leaves drop. "
        "These are small, but they held under every control we tried. They are weak support that the drawn features really differ from the ground around them.",
        "NISAR cannot flag a single well. A pit floor is about 6 m across, smaller than the radar's ground cell, "
        "and some of what first looked like a signal at pads turned out to be sunlit hillsides.")
)

body["limits"] = (
    H("What this does not say", "limits")
    + UL("Nothing here is a confirmed well. There was no field visit and no records check, so every detection is a candidate.",
         "One person drew every label, so the scores are measured against one person's judgment.",
         "Precision may be underestimated in the training block and Tile 616591, because some unlabelled detections could be real.",
         "Two areas in one county, from one survey, are not evidence that this works across the region.")
    + H("What would move it next", "next")
    + UL("Field-check a sample of candidates. That turns recall against hand labels into a real rate.",
         "Try the method in other oil and gas fields, with a different lidar survey.",
         "Tie detections to methane emissions, so candidates can be ranked by how much they leak.",
         "Test leaf-off optical imagery next to the lidar to describe the features better.")
    + "<h3>More ground</h3>"
    + UL("More of Pennsylvania. McKean County is QL1, about twice the point density, and we already have it. It is also a cleaner delivery: "
         "the vendor's 18&deg; scan-angle cut, which throws away ground returns at the swath edges, hits 6 of 7 Venango tiles and 0 of 7 McKean tiles. "
         "So the striping we fought belongs to one flight block, not to lidar.",
         "Older fields. 8,054 of the 20,108 Venango wells in the DEP export carry a placeholder drilling date, not a real one, and another 1,553 have none at all. "
         "The wells with the worst records are the old shallow ones this method is for.")
    + "<h3>A better model</h3>"
    + UL("The models see seven bare-earth layers and nothing else. Canopy height and return intensity are already built, and neither reaches a model yet, "
         "so the network only ever sees shape, never vegetation or surface material.",
         "Add a class for the look-alikes (ponds, cellars, quarry scrapes) and train it in, instead of filtering them out afterwards.",
         "Each of these is a new input layer or a label change on the same split, not a new network.")
    + "<h3>Watching what we found</h3>"
    + FIG(img("v21:42_0", "limits_pit_vs_nisar_pixel", crop_bottom=70),
          "A pit is a third of one NISAR pixel. Four drawn pits (mean 32 m&sup2;) on 0.5 m lidar, with the 10 m NISAR image grid and one 80 m by 80 m ground-motion (InSAR) pixel. 200 m window in the training block.", "36rem")
    + P("Lidar says where the wells are. NISAR cannot find a pit: a pit floor is about 6 m across, one image pixel is 10 m and one ground-motion pixel is 80 m, and no processing changes that.",
        "What it could do is watch the candidates. It is free and covers the same ground every 12 days, so it could check whether the ground over a candidate is settling, "
        "move those wells to the top of a visit list, and cover ground with no lidar yet, to show where flying a survey is worth the money. "
        "Snow, freeze and thaw, and summer canopy all degrade the signal, so it needs leaf-off, snow-free pairs. This is a direction, not a result.")
    + H("Conclusions", "conclusions")
    + FIG(img("talk:conclusions_tile616591_window.jpg", "limits_tile616591_four_panel"),
          "One 400 m window of Tile 616591, unseen in training. (a) Leaf-on aerial photograph (NAIP, June 2022, 0.6 m). "
          "(b) Red relief image map from bare-earth lidar. (c) Pad probability with hand-drawn pads (yellow dashed). "
          "(d) Pit probability with hand-drawn pits, black to white at 0.5. Mean of the five fold models. Bar 100 m, north up.")
    + "<ol>"
      "<li>In cross-validation on the training block, the models found 93% of hand-drawn pits while flagging 0.13% of the ground, 91% of pads and 98% of road segments.</li>"
      "<li>On Tile 616591, which no model saw in training, they found 98% of pits and 88% of pads.</li>"
      "<li>Lidar terrain layers and U-Nets can pick out likely well-site features under forest canopy. Pits needed the smallest search area.</li>"
      "<li>These are candidates, not confirmed wells. The results rest on one lidar survey and one annotator, with no field check.</li>"
      "</ol>"
)

REFS = [
    "ASPRS. (2019). LAS specification 1.4-R15. American Society for Photogrammetry and Remote Sensing.",
    "Bofinger, J., Kurz, S., &amp; Schmidt, S. (2006). Aerial survey and systematic evaluation of LiDAR data. In <i>From Space to Place</i>, BAR International Series 1568, 71&ndash;76.",
    "Chiba, T., Kaneta, S., &amp; Suzuki, Y. (2008). Red relief image map: New visualization method for three dimensional data. <i>International Archives of the Photogrammetry, Remote Sensing and Spatial Information Sciences</i>, 37(B2), 1071&ndash;1076.",
    "De Reu, J., et al. (2013). Application of the topographic position index to heterogeneous landscapes. <i>Geomorphology</i>, 186, 39&ndash;49.",
    "Doneus, M. (2013). Openness as visualization technique for interpretative mapping of airborne lidar derived digital terrain models. <i>Remote Sensing</i>, 5(12), 6427&ndash;6442.",
    "Hesse, R. (2010). LiDAR-derived local relief models: A new tool for archaeological prospection. <i>Archaeological Prospection</i>, 17(2), 67&ndash;72.",
    "Kang, M., et al. (2014). Direct measurements of methane emissions from abandoned oil and gas wells in Pennsylvania. <i>PNAS</i>, 111(51), 18173&ndash;18177.",
    "Lin, T.-Y., Goyal, P., Girshick, R., He, K., &amp; Doll&aacute;r, P. (2017). Focal loss for dense object detection. <i>ICCV</i>, 2980&ndash;2988.",
    "Pennsylvania DEP. (2023). Orphan and abandoned well plugging program. PA DEP Bureau of Oil and Gas Planning and Program Management.",
    "Riley, S. J., DeGloria, S. D., &amp; Elliot, R. (1999). A terrain ruggedness index that quantifies topographic heterogeneity. <i>Intermountain Journal of Sciences</i>, 5(1&ndash;4), 23&ndash;27.",
    "Ronneberger, O., Fischer, P., &amp; Brox, T. (2015). U-Net: Convolutional networks for biomedical image segmentation. <i>MICCAI</i>, 234&ndash;241.",
    "USGS. (2025). Lidar base specification (rev. A). U.S. Geological Survey.",
    "Weiss, A. D. (2001). Topographic position and landforms analysis. ESRI User Conference, San Diego.",
    "Yokoyama, R., Shirasawa, M., &amp; Pike, R. J. (2002). Visualizing topography by openness. <i>Photogrammetric Engineering and Remote Sensing</i>, 68(3), 257&ndash;265.",
]
body["references"] = (
    H("References", "refs") + '<ol class="refs">' + "".join(f"<li>{r}</li>" for r in sorted(REFS)) + "</ol>"
    + H("Data and image credits", "credits")
    + UL("Lidar: USGS 3D Elevation Program.", "Well records: Pennsylvania Department of Environmental Protection.",
         "Aerial imagery: USDA NAIP (2022); Google Earth leaf-off (2014).", "Radar: NASA/ISRO NISAR, from the Alaska Satellite Facility.",
         "Wellhead photograph: Scott Detrow / StateImpact Pennsylvania (2012).")
)

# ------------------------------------------------------------------ style
CSS = """
body{margin:0;background:#fbfaf7;color:#222;font:18px/1.6 Georgia,"Times New Roman",serif}
.wrap{max-width:46rem;margin:0 auto;padding:1.5rem 1.2rem 3rem}
header h1{font-size:1.55rem;line-height:1.3;margin:1rem 0 .3rem;font-weight:normal}
header .by{margin:0;color:#555;font-size:.95rem}
nav{margin:1rem 0 0;padding:.5rem 0;border-top:1px solid #bbb;border-bottom:1px solid #bbb;font-size:.95rem}
nav a{color:#1F5FA8;margin-right:1.1rem;text-decoration:none}
nav a:hover{text-decoration:underline}
nav b{margin-right:1.1rem;font-weight:bold}
a{color:#1F5FA8}
h2{font-size:1.3rem;margin:2.4rem 0 .6rem;font-weight:bold}
h3{font-size:1.05rem;margin:1.6rem 0 .4rem}
p.intro{font-style:italic;color:#444}
figure{margin:1.3rem 0}
figure img{display:block;max-width:100%;height:auto;margin:0 auto;border:1px solid #ccc}
figcaption,.cap{font-size:.85rem;color:#555;margin:.4rem 0 0;font-family:Arial,Helvetica,sans-serif;line-height:1.45}
.two{display:flex;gap:.6rem;align-items:center}
.two a{flex:1} .two img{width:100%}
table{border-collapse:collapse;margin:1rem 0 0;font-size:.9rem;font-family:Arial,Helvetica,sans-serif}
td,th{border:1px solid #bbb;padding:.3rem .55rem;text-align:left;vertical-align:top}
th{background:#eee}
ol.refs li{margin:.4rem 0;font-size:.92rem}
.cmp{position:relative;overflow:hidden;border:1px solid #ccc;max-width:36rem;margin:0 auto}
.cmp img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;border:0}
.cmp .bar{position:absolute;top:0;bottom:0;width:2px;background:#fff;left:50%}
.rng{display:block;width:100%;max-width:36rem;margin:.4rem auto 0}
.pn{margin-top:2.5rem;font-size:.95rem;display:flex;justify-content:space-between}
footer{margin-top:2rem;padding-top:.6rem;border-top:1px solid #bbb;font-size:.82rem;color:#666}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:.8rem 1rem;margin:1rem 0}
.grid figure{margin:0} .grid figcaption{font-size:.78rem}
.tables{display:flex;gap:1.2rem;align-items:flex-start;flex-wrap:wrap}
.tables>div{flex:1;min-width:16rem}
@media(max-width:600px){.two{flex-direction:column}.grid{grid-template-columns:1fr 1fr}}
"""
JS = """
document.querySelectorAll('figure').forEach(function(f){
  var r=f.querySelector('.rng'); if(!r) return;
  var o=f.querySelector('.over'), b=f.querySelector('.bar');
  function set(v){o.style.clipPath='inset(0 0 0 '+v+'%)'; b.style.left=v+'%';}
  set(50); r.addEventListener('input',function(){set(+r.value);});
});
"""


def page(key, label):
    nav = "".join(f"<b>{t}</b>" if p == key else f'<a href="{p}.html">{t}</a>' for p, t in PAGES)
    nav += '<a href="talk/">Talk page</a>'
    b = body[key]
    n = iter(range(1, 999))
    b = re.sub(r"Figure @@N@@\.", lambda m: f"Figure {next(n)}.", b)
    t = iter(range(1, 99))
    b = re.sub(r"Table @@T@@\.", lambda m: f"Table {next(t)}.", b)
    keys = [p for p, _ in PAGES]
    i = keys.index(key)
    pn = '<div class="pn"><span>'
    if i > 0:
        pn += f'&larr; <a href="{keys[i-1]}.html">{PAGES[i-1][1]}</a>'
    pn += "</span><span>"
    if i < len(keys) - 1:
        pn += f'<a href="{keys[i+1]}.html">{PAGES[i+1][1]}</a> &rarr;'
    pn += "</span></div>"
    title = TITLE if key == "index" else f"{label} - {TITLE}"
    return ("<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>{title}</title>\n<style>{CSS}</style>\n</head>\n<body>\n<div class=\"wrap\">\n"
            f"<header><h1>{TITLE}</h1>"
            "<p class=\"by\">Colton Goodrich, University of Houston, Cullen College of Engineering, "
            "and the National Center for Airborne Laser Mapping (NCALM)</p></header>\n"
            f"<nav>{nav}</nav>\n{b}\n{pn}\n"
            "<footer>Features shown are candidates, not confirmed wells. Lidar from USGS 3DEP; well records from Pennsylvania DEP.</footer>\n"
            f"</div>\n<script>{JS}</script>\n</body>\n</html>\n")


for key, label in PAGES:
    (OUT / f"{key}.html").write_text(page(key, label), encoding="utf-8")
    print("wrote", OUT / f"{key}.html")
print(len(list(IMG.iterdir())), "images in", IMG)
