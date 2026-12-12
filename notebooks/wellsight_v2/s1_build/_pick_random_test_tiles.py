"""Draw random 1.5 km lidar tiles as blind test areas. No map, label, well record or model output is consulted
for the draw itself.

Frame: PA_WesternPA_2019_D20 LAZ tiles on disk, full 1.5 km squares, at least 1.5 km from the 9t training block,
outside the 613590 block, and holding no existing hand label (pits, pads or roads). Tiles are shuffled once with
a fixed seed. The first N are the test set and the rest is the replacement order.
A tile is replaced only for a lidar fault or because model output for it already existed, never for what is or
is not on it. PF610594 (draw 2) was excluded for old model output and PG610608 (draw 5) took its place. That edit
is in the CSV's role and note columns.

Output: data/_source/reference/random_test/random_test_tiles_westernpa.csv (refuses to overwrite)
Run: python notebooks/wellsight_v2/s1_build/_pick_random_test_tiles.py
"""
import struct
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/_source/reference/random_test/random_test_tiles_westernpa.csv"
SEED, N = 20261208, 4
BLOCK_9T = box(619500, 4593000, 624000, 4597500)
BLOCK_613590 = box(613500, 4590000, 618000, 4594500)


def main():
    if OUT.exists():
        raise SystemExit(f"already drawn, not redrawing: {OUT}")
    seen = {}
    for f in sorted((ROOT / "data/_source/lidar").rglob("*WesternPA_2019_D20*.laz")):
        seen.setdefault(f.name, f)
    rows = []
    for name, f in seen.items():
        b = f.open("rb").read(375)                          # LAS public header
        xmax, xmin, ymax, ymin = struct.unpack("<4d", b[179:211])
        n = struct.unpack("<Q", b[247:255])[0] if b[25] >= 4 else struct.unpack("<I", b[107:111])[0]
        x0, y0 = (round(v / 1500) * 1500 for v in (xmin, ymin))
        full = max(abs(xmin - x0), abs(ymin - y0), abs(xmax - x0 - 1500), abs(ymax - y0 - 1500)) < 20
        rows.append(dict(tile=f.stem.split("17T")[-1], xmin=x0, ymin=y0, xmax=x0 + 1500, ymax=y0 + 1500, full=full,
                         returns_per_m2=round(n / 2.25e6, 2), laz=f.relative_to(ROOT).as_posix(),
                         geometry=box(x0, y0, x0 + 1500, y0 + 1500)))
    t = gpd.GeoDataFrame(rows, crs=6346)
    ann = pd.concat([gpd.read_file(ROOT / f"qgis/annotations/{n}.shp").to_crs(6346)[["geometry"]]
                     for n in ("pit_inside", "pad", "roads")])
    ann = ann[ann.geometry.notna() & ~ann.geometry.is_empty]
    labelled = t.index.isin(gpd.sjoin(t, ann, predicate="intersects").index)
    ok = {"full tile": t.full, "1.5 km from 9t": t.distance(BLOCK_9T) >= 1500,
          "outside 613590": t.intersection(BLOCK_613590).area == 0, "no labels": ~labelled}
    keep = np.ones(len(t), bool)
    print(len(t), "tiles on disk")
    for k, v in ok.items():
        keep &= np.asarray(v)
        print(f"  after '{k}': {keep.sum()}")
    e = t[keep].sort_values("tile").reset_index(drop=True)
    e = e.iloc[np.random.default_rng(SEED).permutation(len(e))].reset_index(drop=True)
    e.insert(0, "draw_order", np.arange(1, len(e) + 1))
    e.insert(1, "role", np.where(e.draw_order <= N, "test", "replacement"))
    e["seed"] = SEED
    OUT.parent.mkdir(parents=True, exist_ok=True)
    e.drop(columns=["geometry", "full"]).to_csv(OUT, index=False)
    print(e.drop(columns=["geometry", "full", "seed"]).head(N + 2).to_string(), "\nwrote", OUT)


if __name__ == "__main__":
    main()
