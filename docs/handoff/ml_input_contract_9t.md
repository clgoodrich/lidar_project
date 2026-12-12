# What the models need from the derivative builder

Frozen 2026-12-09 from the 9t training rasters. Numbers: `docs/handoff/ml_input_contract_9t.json`.
Check any rebuild with:

```bash
python tools/check_ml_input_contract.py --dir <derived dir> --suffix <suffix>
```

## Model input
7 bands, float32, 0.5 m, EPSG:6346, in this order (`_dl.DEFAULT_CHANNELS`):

| band | channel | how it is computed |
|---|---|---|
| 1 | `lrm_25` | DEM minus 25-cell moving mean (`uniform_filter`) |
| 2 | `lrm_5` | DEM minus 5-cell moving mean |
| 3 | `slope` | degrees, 5x5 Florinsky fit (WhiteboxTools 2.4.0 method) |
| 4 | `tpi_05` | DEM minus 5 m disk mean |
| 5 | `openness_pos` | Yokoyama, 8 directions, L = 25 m |
| 6 | `openness_neg` | same |
| 7 | `roughness_11` | 11x11 standard deviation, **unshifted float32** sums |

## Do not change without retraining
- `roughness_11` carries float32 cancellation noise that the models learned. `roughness_11_clean` is written beside it
  for a future retrain and is not interchangeable with it.
- `slope` is not Horn 3x3.
- Units are cells for `lrm_*`, so 1 m data is not the same input as 0.5 m data.

The RRIM is for viewing only. Nothing in `--extras` is a model input.
