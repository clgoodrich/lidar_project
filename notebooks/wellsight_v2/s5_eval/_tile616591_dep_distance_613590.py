"""Tile 616591: how close are the drawn and predicted pits to DEP well records?

For every DEP record (2026-04 statewide export) and every pit polygon the five-model
ensemble predicted (and every drawn pit), the distance between the record point and the
nearest polygon. The same is done for random points in the tile, because with this many
records and pits some will be close by chance alone.

Out: data/613590/results/tile616591/pit_dep_distance_tile616591.json
Run: .venv/Scripts/python.exe notebooks/wellsight_v2/s5_eval/_tile616591_dep_distance_613590.py
"""
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "data/613590/results/tile616591"
DEP = ROOT / ("data/_source/reference/OilGasLocations_ConventionalUnconventional2026_04/"
              "OilGasLocations_ConventionalUnconventional2026_04.shp")
TILE = (616500.0, 4591500.0, 618000.0, 4593000.0)      # EPSG:6346
RADII = (10, 25, 50)
EDGE_M = 100.0          # pits this close to the edge may have their record outside the tile
DRAWS = 2000


def compare(wells, statuses) -> dict:
    if statuses:
        wells = wells[wells["WELL_STATU"].isin(statuses)]
    in_tile = wells[wells.within(box(*TILE))]
    near = wells[wells.within(box(*TILE).buffer(500))]
    rng = np.random.default_rng(0)
    out = {"dep_export": DEP.name, "crs": "EPSG:6346", "tile": TILE,
           "dep_records_in_tile": int(len(in_tile)),
           "dep_well_status_in_tile": in_tile["WELL_STATU"].value_counts().to_dict(),
           "sets": {}}
    for label, name in (("predicted", "pit_pred_ens"), ("drawn", "pit_truth_scored")):
        pits = gpd.read_file(RES / f"{name}_tile616591.gpkg").to_crs(6346)
        union = pits.union_all()
        d_well = in_tile.distance(union).to_numpy()
        inner = pits[pits.centroid.within(box(*TILE).buffer(-EDGE_M))]
        d_pit = np.array([near.distance(g).min() for g in inner.geometry])
        # chance: the same number of random points as there are records
        chance = {r: [] for r in RADII}
        for _ in range(DRAWS):
            xy = rng.uniform((TILE[0], TILE[1]), (TILE[2], TILE[3]), (len(in_tile), 2))
            d = gpd.GeoSeries(gpd.points_from_xy(*xy.T), crs=6346).distance(union).to_numpy()
            for r in RADII:
                chance[r].append((d <= r).mean())
        out["sets"][label] = {
            "n_pits": int(len(pits)), "n_pits_inner": int(len(inner)),
            "records_with_pit_within_m": {r: int((d_well <= r).sum()) for r in RADII},
            "records_share": {r: float((d_well <= r).mean()) for r in RADII},
            "chance_share_mean": {r: float(np.mean(chance[r])) for r in RADII},
            "chance_share_p975": {r: float(np.quantile(chance[r], 0.975)) for r in RADII},
            "pits_with_record_within_m": {r: int((d_pit <= r).sum()) for r in RADII},
            "median_pit_to_record_m": float(np.median(d_pit)),
        }
    return out


def main() -> None:
    wells = gpd.read_file(DEP).to_crs(6346)
    out = compare(wells, None)
    out["orphan_and_abandoned_only"] = compare(wells, ["DEP Orphan List", "DEP Abandoned List"])
    out["statewide_status"] = wells["WELL_STATU"].value_counts().to_dict()
    (RES / "pit_dep_distance_tile616591.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
