# US county lidar: 1 m derivative stacks (46 counties, 19 states)

**Status:** complete 2026-12-03. All 46 county folders on `I:\lidar` have derivative stacks: 2,390 blocks built, 327 empty, 0 failed. One source tile in Ohio_Licking is unreadable (see Per-county results). Log: `I:\lidar\_derivatives_run.log`.

## Goal

Build the same 1 m terrain-derivative stack used on the PA blocks for every county in the new download at `I:\lidar\<State>_<County>\`. Why: these are the inputs any model or visual check needs before the PA-trained models can be tried in another county.

## Inputs and provenance

- `I:\lidar\<State>_<County>\*.laz`: USGS 3DEP lidar point cloud (LPC) tiles, 46 county folders and 2,636 tiles on `I:`, 107 GB. Before the move, the count on `H:` was recorded as 48 folders and 2,639 tiles. The difference was not traced, because `H:` is no longer mounted. All of them are public 3DEP data from `rockyweb.usgs.gov`.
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

The data moved from `H:\lidar` to `I:\lidar` partway through, on 2026-12-03. The run was interrupted once for a restart and resumed. Counties finished before the interruption kept their outputs.

Column meanings:
- **EPSG**: the target NAD83(2011) UTM code.
- **pts/m²**: source points per square metre, from the tile headers.
- **ok**: 1 km blocks built.
- **empty**: blocks in the grid with no valid DEM inside the cell. These are edges of the county coverage and are not failures.
- **DEM Z**: the minimum and maximum ground elevation over all blocks, in metres. Use it as a check on the unit conversion: a missed feet conversion would read about 3.28 times too high.
- **min**: wall-clock minutes for the county's last run. Counties that resumed show only the time for the remainder.

| County | Tiles | EPSG | pts/m² | ok | empty | failed | DEM Z (m) | min |
|---|---|---|---|---|---|---|---|---|
| Arizona_Apache | 18 | 6341 | 6.33 | 43 | 26 | 0 | 1780–1810 | 2.2 |
| Arkansas_Ouachita | 16 | 6344 | 6.34 | 36 | 28 | 0 | 52–95 | 8.8 |
| California_LosAngeles | 37 | 6340 | 17.21 | 41 | 28 | 0 | 53–244 | 17.6 |
| Colorado_Phillips | 43 | 6342 | 4.66 | 44 | 0 | 0 | 1113–1139 | 8.7 |
| Illinois_Cumberland | 87 | 6345 | 9.27 | 44 | 0 | 0 | 105–205 | 12.6 |
| Indiana_Spencer | 21 | 6345 | 5.26 | 63 | 0 | 0 | 118–167 | 10.5 |
| Kansas_Labette | 4 | 6344 | 3.04 | 100 | 44 | 0 | 231–303 | 17.8 |
| Kansas_Montgomery | 4 | 6344 | 3.91 | 100 | 44 | 0 | 219–317 | 18.9 |
| Kentucky_Clinton | 18 | 6345 | 5.48 | 57 | 0 | 0 | 165–332 | 9.0 |
| Kentucky_Cumberland | 23 | 6345 | 7.7 | 68 | 0 | 0 | 167–348 | 13.3 |
| Kentucky_Daviess | 17 | 6345 | 6.98 | 53 | 0 | 0 | 118–179 | 10.3 |
| Kentucky_Estill | 16 | 6346 | 5.69 | 54 | 4 | 0 | 191–437 | 8.3 |
| Kentucky_Green | 19 | 6345 | 8.38 | 55 | 0 | 0 | 158–264 | 12.2 |
| Kentucky_Lee | 23 | 6346 | 7.61 | 71 | 1 | 0 | 228–409 | 12.4 |
| Kentucky_Magoffin | 19 | 6346 | 7.95 | 58 | 3 | 0 | 261–432 | 11.6 |
| Kentucky_Ohio | 23 | 6345 | 10.0 | 68 | 0 | 0 | 121–205 | 15.8 |
| Kentucky_Powell | 19 | 6346 | 7.35 | 58 | 1 | 0 | 220–415 | 10.3 |
| Louisiana_Caddo | 36 | 6344 | 50.83 | 36 | 28 | 0 | 58–102 | 44.3 |
| Missouri_Jackson | 16 | 6344 | 5.32 | 36 | 28 | 0 | 235–321 | 8.7 |
| NewMexico_Eddy | 16 | 6342 | 3.66 | 36 | 28 | 0 | 1125–1243 | 8.4 |
| NewMexico_Lea | 20 | 6342 | 3.33 | 56 | 7 | 0 | 949–1004 | 9.3 |
| NewYork_Allegany | 17 | 6346 | 9.24 | 49 | 11 | 0 | 510–769 | 11.9 |
| NewYork_Cattaraugus | 20 | 6346 | 9.51 | 56 | 7 | 0 | 464–737 | 13.8 |
| NorthDakota_McKenzie | 26 | 6342 | 2.8 | 55 | 4 | 0 | 594–738 | 7.6 |
| Ohio_Athens | 202 | 6346 | 20.28 | 43 | 1 | 0 | 184–296 | 14.7 |
| Ohio_Columbiana | 202 | 6346 | 13.93 | 41 | 0 | 0 | 320–377 | 11.7 |
| Ohio_Jefferson | 203 | 6346 | 19.52 | 40 | 0 | 0 | 212–410 | 13.6 |
| Ohio_Licking (1 tile unreadable) | 203 | 6346 | 17.14 | 42 | 0 | 0 | 245–380 | 12.8 |
| Ohio_Monroe | 204 | 6346 | 21.22 | 43 | 0 | 0 | 223–368 | 15.2 |
| Ohio_Morgan | 197 | 6346 | 66.89 | 45 | 0 | 0 | 194–327 | 52.1 |
| Ohio_Noble | 201 | 6346 | 20.38 | 42 | 0 | 0 | 201–355 | 15.8 |
| Ohio_Perry | 197 | 6346 | 22.14 | 43 | 1 | 0 | 189–325 | 16.7 |
| Ohio_Washington | 180 | 6346 | 19.82 | 42 | 0 | 0 | 196–344 | 16.9 |
| Oklahoma_Creek | 16 | 6343 | 3.49 | 49 | 0 | 0 | 217–302 | 9.9 |
| Oklahoma_Kay | 18 | 6343 | 4.03 | 53 | 3 | 0 | 325–371 | 13.0 |
| Oklahoma_Muskogee | 20 | 6344 | 2.87 | 62 | 1 | 0 | 165–208 | 12.3 |
| Oklahoma_Nowata | 21 | 6344 | 3.53 | 58 | 11 | 0 | 196–237 | 12.7 |
| Oklahoma_Okmulgee | 17 | 6344 | 2.86 | 55 | 1 | 0 | 176–218 | 10.4 |
| Oklahoma_Pawnee | 16 | 6343 | 5.99 | 49 | 0 | 0 | 220–316 | 14.2 |
| Oklahoma_Rogers | 16 | 6344 | 3.46 | 49 | 0 | 0 | 194–263 | 10.8 |
| Oklahoma_Tulsa | 52 | 6344 | 17.95 | 42 | 3 | 0 | 174–291 | 22.1 |
| Oklahoma_Washington | 16 | 6344 | 3.45 | 50 | 2 | 0 | 200–239 | 11.0 |
| Tennessee_Fentress | 17 | 6345 | 9.56 | 66 | 1 | 0 | 211–538 | 20.8 |
| Texas_Pecos | 17 | 6342 | 3.42 | 48 | 10 | 0 | 729–759 | 12.1 |
| WestVirginia_Pleasants | 27 | 6346 | 19.25 | 41 | 0 | 0 | 183–352 | 19.8 |
| Wyoming_Crook | 36 | 6342 | 4.82 | 50 | 1 | 0 | 1271–1351 | 11.5 |

Totals: 46 counties, 2,636 tiles, 2,390 blocks built, 327 empty, 0 failed.

- **Ohio_Licking:** `I:\lidar\Ohio_Licking\USGS_LPC_OH_Statewide_Phase2_2020_B20_BS20080733.laz` (7.5 MB) fails in laspy with `IoError: failed to fill whole buffer`. It is most likely truncated in download. The area under it is nodata, and `_cells_utm` is kept for this county so it can be rerun. Fix: re-download the tile, then run `--counties Ohio_Licking`. Only the affected blocks rebuild.
- Elevation ranges match each county's terrain. Examples: the Red River plain in Caddo LA at 58–102 m, the Pecos TX plains at 729–759 m, and the Black Hills foothills in Crook WY at 1,271–1,351 m. None of them looks like an unconverted feet value.
- The densest counties set the run time. Ohio_Morgan at 67 pts/m² took 52 min, and Louisiana_Caddo at 51 pts/m² took 44 min. Both were capped at 3 or fewer parallel blocks by the memory budget.
