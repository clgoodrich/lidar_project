# Project website (v22): the full project as a tabbed site

**Date:** 2026-12-04
**Status:** built and pushed to `clgoodrich/remote_sensing_class`.

## Goal

The professor asked for the project as a web page. The user asked for the full project, based on the original ~100-slide deck plus what we found since, as a real website with tabs and lots of graphics. The 10-minute talk page that was there before is archived, not deleted.

## Approach

- **Chosen:** a Python builder that writes plain multi-page static HTML (one file per tab, shared top menu, inline CSS and JS). It extends the existing talk-page builder. It runs on GitHub Pages as-is and needs no new tools.
- **Not chosen:** a site generator (Jekyll or MkDocs), which adds a toolchain for little gain; one long page with JavaScript tabs, which breaks links to a section.

## Sources

| Source | Used for |
|---|---|
| `docs/presentation/v19_maps_and_plain_results/WellSight_Presentation v19.pptx` (94 slides, 2026-09-23) | Structure, text and most figures. Images pulled straight from the pptx by slide and order. |
| `remote_sensing_class/talk/assets/` (v21 talk, 2026-12-01) | Newest versions of the study area, terrain overview, morphology, block split, network, Tile 616591 sliders and four-panel figure, DEP records, NISAR polarisations, leaf-off Google Earth. |
| `agu_poster/figures/` | Seven-channel strip, CV folds, error strip, PR curves, optical vs RRIM. |
| `nisar/writeup/figures/`, `nisar/docs/NISAR_FINDINGS.md` | NISAR figures and the findings summary (2026-11-30). |
| `docs/iterations/us_county_derivatives_1m.md`, `I:\lidar\_derivatives_run_summary.json` | Scaling Up tab. |

**Numbers.** Detection scores are the newest ones, as used in the v21 talk: training-block CV pits 93% (467 of 503), 0.13% flagged; pads 91% (593 of 650), 10%; roads 98% (722 of 735), 5.0%; Tile 616591 pits 98% (61 of 62), pads 88% (76 of 86). The 613590 block numbers are v19's (pits 139 of 153 on average; roads 76% covered, 83% correct; 231.4 km vs TIGER 40 km). Study-area density and DEM cell follow v21 (2.7 ground pts/m², 0.5 m), which supersede v19's "~4 pts/m², 1 m".

## Figures left out, and why

- v19 s56 (held-out blocks), s57 (shared split), s68 (locator), s51_1 (median pit): "9t" baked into the image. v21 replacements are used instead where they exist.
- v19 s93 (613590 roads found/missed): red against green for different meanings, which fails the colourblind rule.
- NISAR figures with "9t" in the title (site map, steel hit rates).

## New figures

Script: `docs/presentation/v22_website/_fig_us_counties.py`
- `docs/presentation/v22_website/figures/scale_county_map_us.png`: county centres from each county's DEM VRT, on US Census 2023 1:20M states. One colour (`#1F5FA8`), size = source tile count, so there is no colour pair to validate.
- `docs/presentation/v22_website/figures/scale_hillshade_gallery_us.png`: one 1 km hillshade block each from Ohio_Morgan, Louisiana_Caddo, Texas_Pecos, Wyoming_Crook; greyscale, 1st to 99th percentile stretch.

New reference data: `data/_source/reference/census_states/cb_2023_us_state_20m.*` (US Census Bureau cartographic boundary, downloaded 2026-12-04).

## Output

`C:/Users/colto/Documents/GitHub/remote_sensing_class/`
- `index.html problem.html data.html terrain.html labels.html model.html results.html beyond.html scaling.html next.html references.html`
- `img/` (77 figures, about 30 MB)
- `talk/index.html`, `talk/assets/`: the archived talk page. Its builder `docs/presentation/v21_remotesensing/_build_web_page_plain.py` now writes to `talk/`.

Features: sticky tab bar (collapses to a Menu button under 980 px), hero image on Home, stat tiles, image-card galleries, click-to-enlarge lightbox, drag sliders, collapsible detail, previous/next links, numbered figures and tables with captions below.

## Checks done

- Headless Chrome screenshots of Home, Results, Terrain, Data and Scaling Up at 1440 px.
- No missing image paths.
- No "WellSight", "9t", "Area A" or "Tile B" in page text (the only grep hits are the CSS selectors `.tile b` and `textarea`).

## Reproduce

```
.venv/Scripts/python.exe docs/presentation/v22_website/_fig_us_counties.py   # needs I:\lidar mounted
python docs/presentation/v22_website/_build_site.py                          # system Python (python-pptx)
```
Then commit and push `remote_sensing_class`.
