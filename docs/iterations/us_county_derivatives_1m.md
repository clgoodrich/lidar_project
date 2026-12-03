# US county lidar: 1 m derivative stacks (48 counties, 19 states)

**Status:** pilot passed 2026-12-03. Full run started 2026-12-03 (log `I:\lidar\_derivatives_run.log`). The per-county table at the bottom is filled in when the run finishes.

## Goal

Build the same 1 m terrain-derivative stack used on the PA blocks for every county in the new download at `I:\lidar\<State>_<County>\`. Why: these are the inputs any model or visual check needs before the PA-trained models can be tried in another county.

## Inputs and provenance

- `I:\lidar\<State>_<County>\*.laz`: USGS 3DEP lidar point cloud (LPC) tiles, 48 county folders, 2,639 tiles, 107 GB. All of them are public 3DEP data from `rockyweb.usgs.gov`.
- `I:\lidar\failed_downloads.txt`: 37 tiles that did not download (HTTP 429 and timeouts, mostly in Ohio). Those areas are holes in the stacks. Two `.laz.part` files in `Ohio_Noble` are skipped.
- Header probe, one tile per county, 2026-12-03:
  - Every county is LAS 1.4 point format 6, except McKenzie ND (LAS 1.2, point format 1).
  - Every county carries ground class 2.
  - The tiles use 13 source CRSs: UTM 11N to 15N, Conus Albers, and state plane in US survey feet (CO, IL, IN, KY, OH, OK, TN) or international feet (ND).
  - Three counties (Indiana_Spencer, Kansas_Labette, Kansas_Montgomery) are NAD83(HARN) with no EPSG code, only WKT.

## Method

Script: `notebooks/wellsight_v2/s1_build/_build_derivatives_us_counties.py`. It calls the canonical builder `notebooks/wellsight_v2/s1_build/_build_derivatives.py::build` unchanged for the maths.

1. **Target grid.** Each county goes to NAD83(2011) / UTM, using the zone of its centre (EPSG 6329+zone; 6346 = 17N). Why: the builder's kernels are in metres. Feet XY or feet Z would make the local relief model (LRM), the topographic position index (TPI) and openness incomparable with the PA stacks. The expansion configs already use per-area UTM (for example `config_3_5.json`, EPSG:6344).
2. **Split (stage A).** Each source tile is streamed once with laspy:
   - XY is reprojected with pyproj from the tile's own horizontal WKT.
   - Z is multiplied by the unit factor of the vertical CRS. Where the file has no vertical CRS (McKenzie ND), Z is assumed to be in the horizontal unit, which is the USGS convention.
   - Each point is written to the LAZ piece of every buffered 1 km cell it falls in, at `I:\lidar\<County>\_cells_utm\<E>_<N>\<tile>.laz`.

   Why: one read per tile. A 5 km tile is not decompressed again for each block.
3. **Blocks (stage B).** The grid is 1 km, aligned to multiples of 1,000 m. Each block merges its pieces (the cell plus a 30 m buffer) and runs `build()`:
   - 1 m resolution, triangulated (delaunay) DEM, the same parameters as the PA stacks, no per-block overview.
   - The result is cropped back to the cell, so neighbouring blocks join without seams. Why 30 m: the widest kernels reach 25 m (openness L = 25 m, TPI radius 25 m).
4. **Masks.**
   - Cells more than 25 m from any lidar return are set to nodata in every layer. This stops the DEM triangulation from drawing ramps across missing tiles or water with no returns.
   - Every layer is also set to nodata wherever the DEM is nodata. Why: WhiteboxTools tags -32768 as nodata but writes -9999 as a real value where its input DEM was empty. The pilot found this as a black band in the hillshade.
   - A cell with no valid DEM is recorded as `empty` and no files are written for it.
5. **Mosaic (stage C).** For each layer, `gdalbuildvrt` writes a county VRT. The script also writes a 4-panel overview PNG and `_PROVENANCE.json`.
   - The overview colour maps are gray, cividis, Greens and viridis. All four are sequential, so no red and green carry different meanings.
6. **Cleanup.** `_cells_utm` is deleted once a county completes with no failures. Why: C: has 24 GB free, and the data drive cannot hold the pieces plus the derivatives for every county at once. Use `--keep-cells` to keep them.
7. **Parallelism.** Up to 4 blocks run at once, fewer in dense counties. PDAL holds a whole block in RAM for the triangulated DEM, at about 110 bytes per point. The budget is about 20 GB.
   - It was 8 blocks and 40 GB until 2026-12-03. Under that setting, Windows' automatically sized pagefile on C: (`C:\pagefile.sys`) grew to 52.9 GB, and C: fell from 24 GB to 2.7 GB free.
   - Guard: a block will not start if C: has less than 2 GB free, and the run stops between counties under the same condition. A deferred block is rebuilt on the next run.
   - The full run is launched detached (`Start-Process`, `--workers 4`). It writes `I:\lidar\_derivatives_run.log` and `I:\lidar\_derivatives_run.err`.

Layers (20, the builder's standard set): `dem`, `dsm`, `chm`, `hillshade`, `slope`, `ground_density`, `intensity_ground`, `roughness_5`, `local_relief_10`, `lrm_3`, `lrm_5`, `lrm_11`, `lrm_25`, `tpi_05`, `tpi_15`, `tpi_25`, `tpi_grad_mag`, `tpi_grad_dir`, `openness_pos`, `openness_neg`.

## Outputs

These sit outside the repo, beside the source tiles:

- `I:\lidar\<County>\derived\<layer>\<layer>_<tag>_<E>_<N>.tif`: 1 km blocks. `<E>`,`<N>` is the block's south-west corner in UTM km. `<tag>` is the state code plus the county, for example `oh_morgan`.
- `I:\lidar\<County>\derived\<layer>_<tag>.vrt`: county mosaic. Open this one in QGIS.
- `I:\lidar\<County>\derived\overview_<tag>.png`
- `I:\lidar\<County>\derived\_PROVENANCE.json` (source CRS, unit factors, target EPSG, density, block counts, DEM Z range) and `_blocks.json` (one record per block).
- `I:\lidar\_derivatives_run_summary.json` and `I:\lidar\_derivatives_run.log`: the whole run.

## Pilot (bootstrap rule), 2026-12-03

The pilot ran 2 blocks per county in four counties. They were picked to cover every kind of CRS problem in the download.

| County | Source CRS | Z factor | Target | DEM Z (m) | Expected | Time |
|---|---|---|---|---|---|---|
| Kansas_Labette | NAD83(HARN) UTM 15N, no EPSG | 1 | 6344 | 249–271 | ~250–300 m upland | 0.7 min |
| NorthDakota_McKenzie | ND North (intl ft), LAS 1.2, no vertical CRS | 0.3048 | 6342 | 650–724 | ~600–800 m badlands | 0.7 min |
| Ohio_Morgan | Ohio South (US ft), ~70 pts/m² | 0.304801 | 6346 | 223–320 | ~200–330 m | 3.7 min |
| WestVirginia_Pleasants | Conus Albers | 1 | 6346 | 197–348 | ~180 m river to ~370 m ridges | 1.7 min |

"Expected" is the published elevation range of the county area, used only as a sanity check on the unit conversion. A missed feet-to-metres conversion would show up as a factor of 3.28.

- Ohio_Morgan blocks sit at about 39.5°N, 81.9°W, which is inside Morgan County. That confirms the XY reprojection.
- The overview PNGs show no seam at the 1 km block boundaries. They also show clean coverage edges, and pipelines and streams in the right places.
- Kansas_Labette cell 280_4119 holds only buffer points, because the county coverage ends at northing 4120 km. It is correctly recorded as `empty`.
- Disk use is about 46 MB per km² of derivatives, against about 340 MB per km² of temporary pieces for the dense Ohio_Morgan.

### What did not work

- **COPC per tile as stage A.** One 74M-point Kansas tile took more than 10 minutes and about 8 GB of RAM in `writers.copc`. The whole download would have taken more than 8 hours just for that step. It was replaced by the streaming laspy splitter, which handled the same tiles in 25 s.
- **Worker spawn.** `.venv/pyvenv.cfg` points at a base Python that has moved (`AppData\...\Python313` is now `C:\Python313`). As a result, `multiprocessing` could not start workers (WinError 3). The script sets `sys._base_executable = sys.executable` before any pool starts. The venv itself was not changed.

## Caveats

- HARN to NAD83(2011): pyproj may treat this as a null shift when no grid is installed. The error is decimetre-level, which does not matter at 1 m.
- Z for McKenzie ND is assumed to be in feet, because the file declares no vertical CRS. The 650–724 m result supports that assumption.
- The 37 failed tiles leave nodata holes. Re-downloading them and rerunning the county fills the holes, because only the missing blocks are rebuilt (resume).

## Reproduce

```bash
cd C:/Users/colto/Documents/GitHub/lidar_project
# pilot
.venv/Scripts/python.exe notebooks/wellsight_v2/s1_build/_build_derivatives_us_counties.py \
    --counties Ohio_Morgan,Kansas_Labette,NorthDakota_McKenzie,WestVirginia_Pleasants --max-blocks 2 --keep-cells
# full (resumable)
.venv/Scripts/python.exe -u notebooks/wellsight_v2/s1_build/_build_derivatives_us_counties.py > I:/lidar/_derivatives_run.log 2>&1
```

## Per-county results

Pending the full run.
