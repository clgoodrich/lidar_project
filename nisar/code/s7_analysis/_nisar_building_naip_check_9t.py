"""NAIP chips + 15 m circles so the user can review the 'building' labels in QGIS.

Why: the 9 bright targets classed as buildings (2026-11-25) were labelled from NAIP chips and never
reviewed by the user. This writes the same imagery (NAIP 2022-06, 0.6 m, Planetary Computer, the
source _nisar_naip_chips_9t.py used) as one 400 m GeoTIFF per point, plus a 15 m circle layer.
The points are radar pixel centres, not building positions; the circle is the "is there a building
near this" zone (5 m pixel half-diagonal + up to ~12 m NASA placement error outside the lidar tile).
Run: python nisar/code/s7_analysis/_nisar_building_naip_check_9t.py
"""
import json
import urllib.request
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import transform_bounds

ROOT = Path(__file__).resolve().parents[3]
R = ROOT / "nisar" / "results" / "9t"
OUT = R / "naip_building_chips"
OUT.mkdir(exist_ok=True)
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
HALF = 200.0

pts = gpd.read_file(R / "nisar_building_checks_points_9t.gpkg", layer="buildings")
circ = pts.copy()
circ["geometry"] = pts.buffer(15.0)
circ.to_file(R / "nisar_building_checks_points_9t.gpkg", layer="circles_15m", driver="GPKG")

tok = json.load(urllib.request.urlopen("https://planetarycomputer.microsoft.com/api/sas/v1/token/naip"))["token"]
for _, p in pts.iterrows():
    x, y = p.geometry.x, p.geometry.y
    box = (x - HALF, y - HALF, x + HALF, y + HALF)
    ll = transform_bounds("EPSG:32617", "EPSG:4326", *box)
    q = f"{STAC}?collections=naip&bbox={','.join(f'{v:.6f}' for v in ll)}&datetime=2022-06-01/2022-06-30&limit=10"
    feats = json.load(urllib.request.urlopen(q))["features"]
    srcs = [rasterio.open("/vsicurl/" + f["assets"]["image"]["href"] + "?" + tok) for f in feats]
    crs = srcs[0].crs
    b = transform_bounds("EPSG:32617", crs, *box)
    arr, tf = merge(srcs, bounds=b, indexes=[1, 2, 3])
    f = OUT / f"naip_2022_building_{p.chip}_9t.tif"
    with rasterio.open(f, "w", driver="GTiff", height=arr.shape[1], width=arr.shape[2], count=3,
                       dtype=arr.dtype, crs=crs, transform=tf, compress="deflate", photometric="RGB") as d:
        d.write(arr)
    print(p.chip, f.name, feats[0]["properties"].get("datetime"), arr.shape)
