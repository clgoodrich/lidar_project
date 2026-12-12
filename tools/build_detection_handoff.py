"""Build docs/handoff/lidar_rrim_to_detection_pipeline.md: everything after the terrain rasters (feature stack, labels,
spatial split, U-Net training, inference, scoring) in one file for an outside reviewer.
Companion to docs/handoff/lidar_laz_to_rrim_pipeline.md (tools/build_laz_rrim_handoff.py).

Narrative, numbers and run commands are written here; code sections are pasted VERBATIM from the scripts the project runs.
Re-run after any change to those scripts.   Run: python tools/build_detection_handoff.py
"""
import argparse
import datetime as dt
import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/handoff/lidar_rrim_to_detection_pipeline.md"
P1 = "expansions/0_prerequisites/p1_splits_manifests/src"
SOURCES = [
    ("A. Feature stack (7 channels) for 9t: ARCHIVED script that produced the stack in use", "notebooks/wellsight_v2/s1_build/archive/_stack_features.py"),
    ("B1. Pit labels, 375 m block grid, per-pit manifest", "notebooks/wellsight_v2/s2_labels/_build_pit_dataset_v2.py"),
    ("B2. Pad and road labels on the same block grid", "notebooks/wellsight_v2/s2_labels/_build_pad_road_dataset.py"),
    ("C1. Leak-free split: shared library", f"{P1}/_split_core_lib_9t.py"),
    ("C2. Leak-free split: writes the frozen split file", f"{P1}/_split_future_write_9t.py"),
    ("C3. Leak-free split: sampler leakage test and isolated-window rules", f"{P1}/_split_sampler_leakage_9t.py"),
    ("D1. Deep-learning core: U-Net, focal loss, samplers, training loop, sliding-window inference", "notebooks/wellsight_v2/_dl.py"),
    ("D2. Shared helpers (v2): paths, layers, I/O", "notebooks/wellsight_v2/_common.py"),
    ("E1. Pit trainer, original 5-fold CV (constants imported by E2)", "notebooks/wellsight_v2/s3_train/_pit_unet_cv5.py"),
    ("E2. Pit trainer, leak-free (isolated windows, split file, fold-local normalisation)", f"{P1}/_pit_unet_iso_train_9t.py"),
    ("E3. Pad trainer, leak-free windows (own folds, global normalisation)", "notebooks/wellsight_v2/s3_train/_pad_unet_iso_cv5.py"),
    ("F. Inference on a new tile (rebuilds the 7-channel stack)", "notebooks/wellsight_v2/s4_infer/_predict_on_tile.py"),
    ("G1. Scoring: polygonise, 1:1 matching, block bootstrap, original vs leak-free", "notebooks/wellsight_v2/s5_eval/_wp1_rescore_pit_pad_9t.py"),
    ("G2. Independent tile 616591: single folds vs ensemble, ranked AP", "notebooks/wellsight_v2/s5_eval/_tile616591_pr_613590.py"),
    ("G3. Tile 616591 feature read and original scoring (imported by G2)", "notebooks/wellsight_v2/s5_eval/_tile616591_model_613590.py"),
]

HEAD = """# WellSight detection pipeline: from terrain rasters to scored detections

Generated {date} by `tools/build_detection_handoff.py` from git commit `{commit}`{dirty}. **Do not edit by hand**; re-run the builder.
Companion to `docs/handoff/lidar_laz_to_rrim_pipeline.md` (download → DEM → derivatives → RRIM). Code sections at the end are
verbatim copies of the scripts the project runs. Written for an outside agent to review.

## 0. Scope and one correction to a common assumption
**The RRIM is not a model input.** It is a visualisation for people. The detectors read a 7-channel stack of raw terrain
derivatives (section 2). Everything below starts from the derivative rasters written by `_build_derivatives.py`.

Targets: **reserve pits** (sunken basin + berm, about 12–16 m across) and **well pads** (levelled clearings) of oil wells, mostly
drilled 1960–85 (PA DEP records over the training block), under forest in Venango County, Pennsylvania.

## 1. Areas and truth
| area | role | extent |
|---|---|---|
| `9t` | training and 5-fold CV | 4.5 km × 4.5 km, EPSG:6346 x 619500–624000, y 4593000–4597500, 0.5 m |
| Tile 616591 (inside block 613590) | independent test, never trained on | x 616500–618000, y 4591500–4593000 |
| 606605, 610608, 613602, 616597 | blind test tiles, drawn at random 2026-12-08 (seed 20261208) | not yet labelled |

Truth = hand-drawn polygons, `qgis/annotations/` (EPSG:4326 on disk, reprojected on read): `pit_inside` (pit floor), `pit_full` /
`pit_wall`, `pad`, roads. In 9t: 503 pit floors in 115 pit-bearing blocks, 650 pads in 129 pad-bearing blocks (the CV truth sets).
Truth is one annotator; unmatched detections are not necessarily false (undocumented wells exist), so precision is a lower bound.

## 2. Feature stack (section A)
7 float32 channels at 0.5 m, in this order: `lrm_25`, `lrm_5`, `slope`, `tpi_05`, `openness_pos`, `openness_neg`, `roughness_11`.
Written as one multi-band GeoTIFF (`data/9t/derived/05/features_pit_9t_05.tif`); both pit and pad models read it.
Normalisation: per-channel mean/sd. The original models used one global set from training blocks; the leak-free pit models fit
mean/sd per fold on 5,000 training windows and store them in the checkpoint. Inference always uses the checkpoint's mean/sd.
**Reviewer note:** the script that built the 9t stack is in `archive/`; new tiles are stacked by `_predict_on_tile.py` (section F).

## 3. Labels and spatial blocks (sections B, C)
- Pit labels: 0 background, 1 floor (`pit_inside`), 2 wall (`pit_wall`). Pad labels: 0 background, 1 pad.
- 9t is cut into a 12 × 12 grid of **375 m blocks**. Every pit, pad and road takes the split of the block it sits in.
- 5-fold CV is **by block** (pits 115 blocks, pads 129). In each fold, 20% of the non-held-out blocks are inner validation.
- The **leak-free split file** (`data/9t/results/wp1_rescore/splits/cv_splits_future_9t_v1.json`, hash checked and stored in each
  checkpoint) is read, never rebuilt.

## 4. Models and training (sections D, E)
| | pits | pads |
|---|---|---|
| network | U-Net, 4 down / 4 up, base 32 channels, conv-BN-ReLU blocks | same |
| classes | 3 (bg, floor, wall) | 2 (bg, pad) |
| patch | 256 px (128 m) | 384 px (192 m) |
| loss | focal cross-entropy (Lin 2017), α = (0.05, 0.475, 0.475), γ = 2 | α = (0.15, 0.85), γ = 2 |
| optimiser | AdamW, lr 1e-3, weight decay 1e-4, cosine decay, AMP | same |
| batch / epochs | 16 / 40 | 8 / 40 |
| sampling | windows centred on a feature ± 30 m jitter, plus random backgrounds; D4 flips/rotations | ± 40 m |
| best epoch | highest inner-validation IoU score | same |
| cutoffs | F1- and F2-optimal probability on inner validation, per fold | same |

**The leak and its fix.** The original sampler constrained only the window *centre*, so 19–24% of pit windows and 31–36% of pad
windows reached held-out or inner-validation ground. The leak-free trainers reject any window that touches those blocks
(`IsolatedSampler`). The leak-free **pit** trainer also uses the frozen split file and fold-local normalisation (buffer 0 m,
5,000 normalisation windows, torch seed 20261208 + fold). The leak-free **pad** trainer isolates windows but keeps its own fold
assignment and the global normalisation: a remaining small leak.

## 5. Inference and post-processing (sections F, G)
- Sliding window over the tile, patch-sized windows with overlap, Hann-weighted blending on test tiles. The 9t out-of-fold mosaic
  used uniform averaging (an inconsistency found in the audit).
- Pit score = floor probability. Threshold at the fold's cutoff, connected components → polygons, drop pits < 4 m² and
  pads < 100 m². Score per polygon = mean probability.
- Ensemble on a test tile = mean of the five fold models' probabilities; its cutoff = mean of the five fold cutoffs (uncalibrated).

## 6. Scoring (section G)
- One-to-one matching of predicted to drawn polygons at IoU ≥ 0.3 (also 0.5). Greedy by score; Hungarian gives identical counts.
- Recall, precision, false positives per km², share of ground flagged.
- 95% intervals: **block bootstrap** over 375 m blocks, B = 2000; paired bootstrap for model differences.
- Threshold-free: ranked average precision (VOC envelope) from low-cutoff proposals.

## 7. Current results (leak-free models; full table in `docs/iterations/LEADERBOARD.md`)
| | recall @IoU 0.3 [95% CI] | precision | FP/km² |
|---|---|---|---|
| pits, 9t CV, F2 cutoff | 0.924 [0.904, 0.944] | 0.656 | 15.1 |
| pads, 9t CV, F2 cutoff | 0.891 [0.861, 0.918] | 0.564 | 24.6 |
| pits, Tile 616591, single fold mean / ensemble | 0.926 / 0.952 | 0.546 (ens.) | 21.8 (ens.) |
| pads, Tile 616591, single fold mean / ensemble | 0.819 / 0.826 | 0.555 (ens.) | 25.3 (ens.) |

## 8. Run commands
```bash
python notebooks/wellsight_v2/s2_labels/_build_pit_dataset_v2.py --dry-run          # refuses to reassign the split without --force
python expansions/0_prerequisites/p1_splits_manifests/src/_pit_unet_iso_train_9t.py \\
    --splits data/9t/results/wp1_rescore/splits/cv_splits_future_9t_v1.json --buffer-m 0 --norm-windows 5000 --epochs 40
python notebooks/wellsight_v2/s3_train/_pad_unet_iso_cv5.py --folds 5 --epochs 40
python notebooks/wellsight_v2/s5_eval/_wp1_rescore_pit_pad_9t.py
python notebooks/wellsight_v2/s5_eval/_tile616591_pr_613590.py
```

## 9. Known issues an outside reviewer should check
1. Pad leak-free training still uses global normalisation and its own folds (section 4).
2. Ensemble cutoff on test tiles is the mean of fold cutoffs, not calibrated.
3. 9t out-of-fold blending (uniform) differs from test-tile blending (Hann).
4. The feature-stack builder for 9t is archived; there is no single maintained stacking script used by both training and inference.
5. **`roughness_11` channel mismatch risk.** The 9t training channel is the DEM standard deviation in an **11 × 11-cell window**
   (5.5 m at 0.5 m; checked 2026-12-09: correlation 0.94 and mean ratio 0.96 against a recomputed 11 × 11 std, versus 0.87 / 2.03
   for 5 × 5). The current derivative builder writes only `roughness_5` (5 × 5). `_predict_on_tile.py` looks for `roughness_11` at
   0.5 m and only falls back to `roughness_5` for 1 m suffixes. Any 0.5 m tile built with the current builder therefore lacks the
   training channel; substituting `roughness_5` would feed values about half the size the models learned.
6. One annotator; no inter-annotator agreement yet. Pads are drawn more consistently than pit walls.
7. Unmatched detections include undocumented wells, so precision and FP/km² are bounds, not exact.
8. Stage 2 (pit + pad + road fusion, candidate re-scoring) is planned, not built.

## 10. Code (verbatim)
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default=None, help="git commit to read the scripts from (default: the files on disk now)")
    a = ap.parse_args()
    if a.ref:
        commit = subprocess.run(["git", "rev-parse", "--short", a.ref], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        when = subprocess.run(["git", "log", "-1", "--format=%ad", "--date=short", a.ref], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        dirty = f" (scripts read from that commit, dated {when}; working-tree changes after it are NOT included)"
        out = OUT.with_name(f"{OUT.stem}_{commit}{OUT.suffix}")
    else:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        changed = subprocess.run(["git", "status", "--porcelain", "--"] + [s for _, s in SOURCES], cwd=ROOT,
                                 capture_output=True, text=True).stdout.rstrip()  # rstrip: lstrip ate the first status column, so l[3:] lost a letter
        dirty = (" plus uncommitted changes in: " + ", ".join(f"`{l[3:]}`" for l in changed.splitlines())) if changed else ""
        out = OUT
    parts = [HEAD.format(date=dt.date.today().isoformat(), commit=commit, dirty=dirty)]
    for title, rel in SOURCES:
        if a.ref:
            r = subprocess.run(["git", "show", f"{a.ref}:{rel}"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
            if r.returncode:
                parts.append(f"\n### {title}\n`{rel}`: **not in commit {commit}** (created later).\n")
                continue
            src = r.stdout
        else:
            src = (ROOT / rel).read_text(encoding="utf-8")
        sha = hashlib.sha1(src.encode()).hexdigest()[:10]
        parts.append(f"\n### {title}\n`{rel}` ({len(src.splitlines())} lines, sha1 {sha})\n\n```python\n{src.rstrip()}\n```\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(parts), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size / 1e3:.0f} kB)")

if __name__ == "__main__":
    main()
