"""How the geomorphon flatness angle changes what the known 9t pits are called.

Runs WhiteboxTools geomorphons on the 9t 0.5 m DEM at 0 and 1 degree (search
25 m) and reports the share of pit centroids, and of all cells, in concave forms
(hollow, footslope, valley, pit). 9t only, so the blind tiles stay untouched.

Interpreter: repo .venv. Output: data/9t/results/diagnostics/geomorph_flat_angle_pits_9t.csv
"""
import csv
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
import whitebox

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "notebooks/wellsight_v2"))
from _common import make_profile, read_tif

CONCAVE = (7, 8, 9, 10)      # hollow, footslope, valley, pit
SEARCH_M = 25.0

dem_path = ROOT / "data/9t/derived/05/dem_9t_05.tif"
with rasterio.open(dem_path) as ds:
    transform, crs, res, bounds = ds.transform, ds.crs, ds.res[0], ds.bounds
dem = read_tif(dem_path)
pits = gpd.read_file(ROOT / "qgis/annotations/pit_inside.shp").to_crs(crs)
pts = pits.geometry[pits.geometry.notna() & ~pits.geometry.is_empty].centroid
pts = pts.cx[bounds.left:bounds.right, bounds.bottom:bounds.top]
rows = ((bounds.top - pts.y.to_numpy()) / res).astype(int)
cols = ((pts.x.to_numpy() - bounds.left) / res).astype(int)

table = []
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    prof = make_profile(width=dem.shape[1], height=dem.shape[0], transform=transform, crs=crs)
    for key in ("compress", "predictor", "num_threads"):
        prof.pop(key)
    with rasterio.open(td / "dem.tif", "w", **prof) as ds:
        ds.write(np.where(np.isnan(dem), -9999.0, dem).astype(np.float32), 1)
    wbt = whitebox.WhiteboxTools()
    wbt.set_working_dir(str(td))
    wbt.set_verbose_mode(False)
    for deg in (0.0, 1.0):
        out = td / f"g{int(deg)}.tif"
        rc = wbt.geomorphons(str(td / "dem.tif"), str(out), search=int(round(SEARCH_M / res)),
                             threshold=deg, fdist=0, skip=0, forms=True)
        if rc != 0:
            raise RuntimeError("geomorphons failed")
        g = read_tif(out)
        at = g[rows, cols]
        table.append(dict(flat_deg=deg, pits=len(at), pits_concave=int(np.isin(at, CONCAVE).sum()),
                          pits_form_pit=int((at == 10).sum()),
                          cells_concave_pct=round(100 * float(np.isin(g, CONCAVE).mean()), 2),
                          cells_form_pit_pct=round(100 * float((g == 10).mean()), 3)))

dest = ROOT / "data/9t/results/diagnostics/geomorph_flat_angle_pits_9t.csv"
dest.parent.mkdir(parents=True, exist_ok=True)
with open(dest, "w", newline="") as f:
    w = csv.DictWriter(f, table[0])
    w.writeheader()
    w.writerows(table)
for r in table:
    print(r)
print("wrote", dest)
