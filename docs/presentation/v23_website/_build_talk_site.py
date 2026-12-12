"""Build the class website: copy the five hand-written pages and rebuild their figures.

Page text : docs/presentation/v23_website/site_page_{background,method,results,limits,references}.html
            (edit these; background is published as index.html)
Inputs    : C:/Users/colto/Documents/GitHub/remote_sensing_class/talk/assets/, the v21 deck, agu_poster/,
            data/613590/results/tile616591/
Output    : C:/Users/colto/Documents/GitHub/remote_sensing_class/  (the five pages, img/ wiped and rebuilt,
            the AGU poster PDF). talk/ is left alone.
Run       : python docs/presentation/v23_website/_build_talk_site.py   (system Python: python-pptx)
"""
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
RESULTS = ROOT / "data/613590/results/tile616591"

if IMG.exists():
    shutil.rmtree(IMG)
IMG.mkdir(parents=True)


_deck = None


def _v21_pic(slide, k):
    global _deck
    if _deck is None:
        _deck = Presentation(V21)
    pics = [sh for sh in _deck.slides[slide - 1].shapes if sh.shape_type == 13]
    return pics[k].image.blob


def img(src, name, crop_bottom=0):
    """src: 'v21:<slide>_<k>' | 'talk:<file>' | 'poster:<file>' | 'res:<file>'. crop_bottom trims a footnote off the image."""
    kind, ref = src.split(":", 1)
    if kind == "v21":
        sl, k = ref.split("_")
        blob = _v21_pic(int(sl), int(k))
    else:
        blob = ({"talk": TALK, "poster": POSTER, "res": RESULTS}[kind] / ref).read_bytes()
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


# (source, name in img/, pixels cropped off the bottom)
FIGURES = [
    ('talk:s02_the_problem_1.png', 'problem_oilfield_1800s', 0),
    ('v21:4_0', 'problem_documented_wells_pa', 0),
    ('v21:5_0', 'problem_exposed_wellhead', 0),
    ('talk:why_lidar_ground_rrim.png', 'why_lidar_ground_rrim', 0),
    ('talk:why_lidar_forest_aerial.jpg', 'why_lidar_forest_aerial', 0),
    ('talk:s03_study_area_1.jpg', 'study_training_block_wells', 0),
    ('talk:s03_study_area_2.png', 'study_counties_pa', 0),
    ('talk:s04_pipeline_overview_1.png', 'method_pipeline', 0),
    ('talk:s05_step_1_terrain_derivatives_1.jpg', 'method_terrain_eleven', 0),
    ('v21:11_0', 'method_layer_slope', 0),
    ('v21:12_0', 'method_layer_roughness', 0),
    ('v21:13_0', 'method_layer_tpi', 0),
    ('v21:14_0', 'method_layer_lrm', 0),
    ('v21:15_0', 'method_layer_openness_pos', 0),
    ('v21:16_0', 'method_layer_openness_neg', 0),
    ('v21:17_0', 'method_layer_hillshade', 0),
    ('v21:19_0', 'method_layer_rrim', 0),
    ('v21:18_0', 'method_rrim_recipe', 0),
    ('poster:poster_channels_one_pit_9t.png', 'method_seven_channels_one_pit', 0),
    ('talk:dep_records_rrim_training_block.png', 'method_dep_records_rrim', 0),
    ('v21:8_0', 'method_dep_offsets_hillshade', 0),
    ('talk:label_overview_training_block.png', 'method_label_overview', 0),
    ('v21:21_0', 'method_drawn_roads', 0),
    ('v21:22_0', 'method_drawn_drainage', 0),
    ('v21:23_0', 'method_drawn_pads', 0),
    ('v21:24_0', 'method_drawn_pit_rims', 0),
    ('v21:25_0', 'method_drawn_pit_floors', 0),
    ('v21:27_0', 'method_rim_floor_matching', 0),
    ('talk:s07_measured_pit_morphology_1.png', 'method_pit_cross_section', 0),
    ('talk:s07_measured_pit_morphology_2.png', 'method_pit_plan', 0),
    ('talk:s08_preprocessing_the_spatial_bl_1.png', 'method_block_split', 0),
    ('poster:poster_cv_folds_pit_9t.png', 'method_cv_folds', 0),
    ('talk:s09_model_building_the_network_1.png', 'method_unet', 0),
    ('v21:31_0', 'method_pit_probability', 0),
    ('v21:32_0', 'method_pit_argmax', 0),
    ('talk:s10_testing_tile_1.png', 'results_tile616591_locator', 0),
    ('talk:slider_pit_prob.png', 'slider_pit_prob', 0),
    ('talk:slider_pit_rrim.png', 'slider_pit_rrim', 0),
    ('talk:slider_pad_prob.png', 'slider_pad_prob', 0),
    ('talk:slider_pad_rrim.png', 'slider_pad_rrim', 0),
    ('v21:36_0', 'results_tile616591_found', 0),
    ('res:fig_pr_curves_tile616591.png', 'results_tile616591_pr_curves', 0),
    ('talk:leaf_off_google_earth_study_area.jpg', 'results_leaf_off_google_earth', 0),
    ('talk:nisar_polarizations_training_block.png', 'results_nisar_polarizations', 0),
    ('v21:42_0', 'limits_pit_vs_nisar_pixel', 70),
    ('talk:conclusions_tile616591_window.jpg', 'limits_tile616591_four_panel', 0),
]
for src, name, crop in FIGURES:
    img(src, name, crop)

PAGES = {"background": "index", "method": "method", "results": "results", "limits": "limits",
         "references": "references"}
for source, page in PAGES.items():
    shutil.copyfile(HERE / f"site_page_{source}.html", OUT / f"{page}.html")
shutil.copyfile(ROOT / "agu_poster/agu_poster_filled_44in.pdf", OUT / "agu_poster_lidar_wells.pdf")
print(len(list(IMG.iterdir())), "images in", IMG)
