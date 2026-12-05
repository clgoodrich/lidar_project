# Project website (v23): cut back to the talk

**Date:** 2026-12-05
**Status:** built and pushed to `clgoodrich/remote_sensing_class`.

## Goal

The user asked us to cut the v22 ten-tab site back to what the 10-minute talk covers. Each slide keeps the extra explanation around it. The layout should look hand-made.

## What changed

- **Five pages, in slide order:**
  - `index.html`: problem, why lidar, study area
  - `method.html`: pipeline, derivatives, labels, morphology, split, network
  - `results.html`: testing tile, pits, pads, numbers, optical and NISAR
  - `limits.html`: limits, next steps, conclusions
  - `references.html`
- **Removed from v22:**
  - the data-quality tab (18° scan-angle cut, voids, corn rows, canopy-height empty cells)
  - Scaling Up (46 counties)
  - the 613590 block results
  - the U-Net++ comparison
  - the template-matching history
  - the What Did Not Work table
  - precision-recall curves
  - the terrain card gallery
  - the extra NISAR figures
  - the home-page stat tiles and tile links
- **Layout:**
  - one 46rem column, Georgia text, plain text menu
  - simple bordered figures that link to the full image
  - plain ruled tables
  - kept the two Tile 616591 sliders and the why-lidar slider
  - dropped the hero image, cards, callout boxes, accordions and lightbox
- **Numbers:** the v21 talk slides, unchanged.

## Second pass (same day): material from the 45-slide deck

The user clarified the request: keep the talk, and bring back the main details from the 45-slide deck it was cut from (`docs/presentation/v21_remotesensing/RemoteSensing_option2_v21.pptx`, cut by `_cut_10min.py`).

**Added back:**
- slide 2: what we did
- slide 4: abandoned vs orphaned, with the statewide well map
- slide 5: the wellhead and the hazards
- slide 8: DEP offsets on hillshade
- slides 11–19: each terrain layer as a grid, plus the RRIM recipe and why red
- slides 21–25 and 27: each annotation layer with its training-block counts, and rim–floor matching
- slides 30–32: U-Net levels, probability, and the cutoff
- slide 36: Tile 616591 predictions and single-model spread
- slides 40–42: further research (more ground, a better model, watching with NISAR)
- slides 44–45: QL2 tables, and literature parameters limited to the rows still in the method

**Left out:**
- slide 29: train, validation and test are red against green, which fails the colourblind rule. The poster's five-fold figure covers the same point.
- the slide 42 coherence numbers: pre-June 2026 beta data.
- the Permian lines in the slide 40 notes.
- the all-area counts in the speaker notes: the slide text gives training-block counts, and those are used.
- the slide 42 figure footnote, which had the internal area code: cropped off.

`img/` now holds 45 figures, 18 MB.

## Reproduce

```
python docs/presentation/v23_website/_build_talk_site.py
```
The builder wipes and rebuilds `remote_sensing_class/img/` (24 figures, 7 MB) and deletes the v22 page files. Then commit and push `remote_sensing_class`. The v22 builder is kept in `docs/presentation/v22_website/` but no longer run.
