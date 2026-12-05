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

## Reproduce

```
python docs/presentation/v23_website/_build_talk_site.py
```
The builder wipes and rebuilds `remote_sensing_class/img/` (24 figures, 7 MB) and deletes the v22 page files. Then commit and push `remote_sensing_class`. The v22 builder is kept in `docs/presentation/v22_website/` but no longer run.
