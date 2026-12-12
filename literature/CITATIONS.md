# WellSight Literature & Citations

Master list of every paper/method reference that a WellSight design decision is
based on. **Rule (see `CLAUDE.md`): any time we act on the literature, add a row
here** — full citation, what it is, what we used it for, the file(s) it drove,
and a local PDF copy in `literature/papers/` when obtainable.

Local copies live in `C:\Users\colto\Documents\GitHub\lidar_project\literature\papers\`.
"cite-only" = paper is paywalled/bot-walled and could not be downloaded; the URL
is the source of record.

## Quick index

| Key | Year | Topic | Used for (WellSight) | Generated file(s) | Local PDF |
|---|---|---|---|---|---|
| Yokoyama et al. | 2002 | Topographic openness | `openness_pos/neg` channels | `notebooks/wellsight_v2/s1_build/_build_derivatives.py` | cite-only |
| Chiba et al. | 2008 | Red Relief Image Map (RRIM) | `diff_openness` channel + RRIM viz products | `notebooks/wellsight_v2/s1_build/_make_rrim.py`; `diff_openness_*` in `notebooks/wellsight_v2/s1_build/_build_extra_channels.py` | ✓ `chiba_2008_red_relief_image_map.pdf` |
| Auld-Thomas (blog) | 2022 | "Simple Red Relief" (LRM-base RRIM) | RRIM variant (LRM as base layer) | `notebooks/wellsight_v2/s1_build/_make_rrim.py` | ✓ `auldthomas_2022_simple_red_relief.pdf` |
| Hesse | 2010 | LiDAR Local Relief Model (LRM) | `lrm_{3,5,11,25}` channels | `notebooks/wellsight_v2/s1_build/_build_derivatives.py` | cite-only |
| Sofia, Marinello & Tarolli | 2014 | SLLAC (slope local autocorrelation length) | `sllac_len`, `sllac_aniso` channels | `notebooks/wellsight_v2/s1_build/_build_extra_channels.py` | cite-only |
| Frangi et al. | 1998 | Multiscale vesselness (Hessian) | `frangi_lrm`, `frangi_slresid` channels | `notebooks/wellsight_v2/s1_build/_build_extra_channels.py` | cite-only |
| Sato et al. | 1998 | Multi-scale line filter (tubeness) | `ridge_sato` channel | `notebooks/wellsight_v2/s1_build/_build_extra_channels.py` | cite-only |
| Steger | 1998 | Unbiased curvilinear-structure detector | `ridge_orient` (Steger-family ridge/orientation) | `notebooks/wellsight_v2/s1_build/_build_extra_channels.py` | ✓ `steger_1998_curvilinear_detector.pdf` |
| Ferraz, Mallet & Chehata | 2016 | Forest-road detection from lidar (elongated planar model + graph gap-linking) | Motivates `slope_residual`, `rough_aniso`; blueprint for the planned gap-linking pass | `_build_extra_channels.py` + future road linker | cite-only |
| Batra et al. | 2019 | Orientation learning for road connectivity | Orientation field for gap-linking | `ridge_orient` in `_build_extra_channels.py` + future linker | ✓ `batra_2019_road_connectivity_cvpr.pdf` |
| Shit et al. | 2021 | clDice topology-preserving loss | `ClDiceFocal` road-segmentation loss | `notebooks/wellsight_v2/s3_train/_road_sweep_202607.py`; `cldice`/`cldice_mkf` `road_prob` rasters | ✓ `cldice_shit_2021.pdf` |
| Savitzky & Golay | 1964 | Least-squares polynomial smoothing/differentiation | 2D SavGol quadratic residual (detrends slope+curvature) | `savgol_resid_*` in `_build_extra_channels.py` | ✓ `savitzky_golay_1964.pdf` |
| Wood | 1996 | Multiscale quadratic-surface DEM geomorphometry | Basis for local quadratic land-surface fitting (SavGol residual, curvature) | `savgol_resid_*`, `profile_curv` in `_build_extra_channels.py` | cite-only |
| Soille | 2004 | Mathematical morphology (top-hat transform) | White/black top-hat cut/fill bench channels | `tophat_white/black` in `_build_extra_channels.py` | cite-only |
| Guo et al. | 2017 | Temperature scaling / calibration | **Adopted 2026-09-23** — pixel-level Platt fit on logit(p) (temperature + bias) for pit/pad CV5 | `docs/iterations/pit_refinement_options.md`; `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json` | ✓ `guo_2017_calibration_temperature_scaling.pdf` |
| Mukhoti et al. | 2020 | Focal loss is under-confident | *Candidate* — diagnosis of low pit probabilities | `docs/iterations/pit_refinement_options.md` | ✓ `mukhoti_2020_calibrating_focal_loss.pdf` |
| Wang et al. | 2019 | Test-time augmentation | *Candidate* — D4 TTA at pit inference | `docs/iterations/pit_refinement_options.md` | ✓ `wang_2019_test_time_augmentation.pdf` |
| Salehi et al. | 2017 | Tversky loss | *Candidate* — recall-weighted region term | `docs/iterations/pit_refinement_options.md` | ✓ `salehi_2017_tversky_loss.pdf` |
| Abraham & Khan | 2019 | Focal Tversky loss | *Candidate* — small/hard pit floors | `docs/iterations/pit_refinement_options.md` | ✓ `abraham_2019_focal_tversky_loss.pdf` |
| Kervadec et al. | 2019 | Boundary loss | *Candidate* — extreme foreground imbalance | `docs/iterations/pit_refinement_options.md` | ✓ `kervadec_2019_boundary_loss.pdf` |
| Hu et al. | 2019 | Topology loss (Betti numbers) | *Candidate* — Betti-0 anti-fragmentation, the pit analogue of clDice | `docs/iterations/pit_refinement_options.md` | ✓ `hu_2019_topology_preserving_segmentation.pdf` |
| Stucki et al. | 2024 | Efficient Betti matching | *Candidate* — makes the Betti-0 loss tractable | `docs/iterations/pit_refinement_options.md` | ✓ `stucki_2024_efficient_betti_matching.pdf` |
| Fiorucci et al. | 2022 | IoU is the wrong measure for small discrete objects; centroid-based measures | **Adopted** — replaced the pit/pad IoU sweep with centroid matching in the AGU abstract | `notebooks/wellsight_v2/s5_eval/_cv5_centroid_precision_pit_pad_9t.py`; `_match_rules_pit_pad_9t.py`; `agu_poster/agu_abstract_2026.md` | cite-only |
| Lidberg et al. | 2024 | Hunting pits from national ALS with U-Net; centroid scoring | **Adopted** — the closest published analogue; its recall/precision/F1 protocol is now ours, and its Table 1 is our comparison band | `docs/iterations/centroid_matching_pit_pad_9t.md` | ✓ `lidberg_2024_hunting_pits_als_deep_learning.pdf` |
| Suh et al. | 2021 | U-Net on lidar for relict charcoal hearths | *Candidate* — closest published analogue; motivates VAT/SVF channels | `docs/iterations/pit_refinement_options.md` | cite-only |
| Richards | 2009 | Remote Sensing with Imaging Radar (Springer), ch. 3 imaging geometry | Slant-range, layover, foreshortening and shadow conditions in the SAR geometry simulator | `notebooks/wellsight_v2/s7_analysis/_build_sar_geometry_simulator_613590.py`; `data/613590/results/sar_geometry/sar_geometry_simulator_layover_foreshortening_shadow_800m_613590_2m.html` | cite-only |
| Small | 2011 | Flattening gamma: radiometric terrain correction for SAR imagery (IEEE TGRS 49(8):3081) | Illuminated-area weighting and layover/shadow handling in the simulated backscatter | same as Richards 2009 | cite-only |
| JPL / NASA | 2024 | NISAR DEM v1.2 (Copernicus GLO-30 2023_1 on the WGS84 ellipsoid), doi:10.5067/NIDEM-1 | The exact heights NASA used for the GSLC, used in check V1 of the NISAR re-placement | `nisar/code/s1_build/_nisar_regeocode_lidar_9t.py`; `nisar/derived/9t/nisar_dem/DEM_N41_00_W080_00_C01.tif` | data; README and licence beside the tile |
| ISCE3 developers | 2024 | ISCE3 InSAR Scientific Computing Environment (software), github.com/isce-framework/isce3 | Conventions reproduced in the NISAR re-placement: zero-Doppler geometry, Doppler deramp/reramp around sinc interpolation, 6 x 6 spline "biquintic" DEM interpolation | `nisar/code/s1_build/_nisar_geometry.py` | cite-only (software) |
| Fattahi, Agram & Simons | 2017 | Network-based enhanced spectral diversity for TOPS time series (IEEE TGRS 55(2):777) | **Adopted 2026-10-13** — one offset per date solved by least squares from every date pair, to line up the NISAR dates of each 9t track | `nisar/code/s1_build/_nisar_geometry.py`; `nisar/code/s1_build/_nisar_regeocode_lidar_9t.py`; `nisar/results/9t/nisar_slc_date_offsets_9t.csv` | ✓ `fattahi_2017_network_esd_tops_coregistration.pdf` (author copy) |
| NGS / IOGP EPSG | 2014–2016 | EPSG:8970 ITRF2014 to NAD83(2011) (time-dependent Helmert) and NOAA NGS GEOID12B | Lidar NAVD88 heights to the radar's ellipsoid and frame (2026-10-12), and the radar-to-lidar grid offset removed in check V3 (2026-10-13) | `nisar/code/s1_build/_nisar_regeocode_lidar_9t.py`; `nisar/code/s5_eval/_nisar_lidar_sim_match_9t.py` | data / standard |
| Zakšek, Oštir & Kokalj | 2011 | Sky-View Factor | **Adopted 2026-12-09** as an optional layer (not a model input) | `notebooks/wellsight_v2/s1_build/_build_derivatives.py`; `svf_<area>.tif` | cite-only (open access, not downloaded) |
| Jasiewicz & Stepinski | 2013 | Geomorphons landform classes | **Adopted 2026-12-09** as an optional layer | `notebooks/wellsight_v2/s1_build/_build_derivatives.py`; `geomorphons_<area>.tif` | cite-only |
| Lindsay | 2016 | Hybrid breach and fill of depressions | **Adopted 2026-12-09** for the optional `dem_breached` layer | `notebooks/wellsight_v2/s1_build/_build_derivatives.py`; `dem_breached_<area>.tif` | cite-only |
| Florinsky | 2016 | Third-order 5x5 partial derivatives of a DEM | The `slope` model channel (method inherited from WhiteboxTools) | `notebooks/wellsight_v2/s1_build/_build_derivatives.py` (`slope_florinsky`) | cite-only (book) |
| Guyot et al. | 2018 | Multi-visualization CNN for buried structures | *Candidate* — supports the channel-stack approach | `docs/iterations/pit_refinement_options.md` | cite-only |
| Verschoof-van der Vaart & Lambers | 2019 | WODAN, R-CNN on lidar | Benchmark context | `docs/iterations/benchmark_context_what_counts_as_good.md` | cite-only |
| Verschoof-van der Vaart & Lambers | 2022 | Evaluation measures; curated-vs-random test gap | **The cherry-picking argument** — curated test regions inflate 20–50 pts | `docs/iterations/benchmark_context_what_counts_as_good.md` | cite-only |
| Gallwey et al. | 2019 | Historic mining pits, transfer learning | Benchmark comparand for the pit U-Net (F1 ~0.87) | `docs/iterations/benchmark_context_what_counts_as_good.md` | cite-only |
| Archaeoscape | 2024 | ALS archaeology benchmark dataset | Cited as existing; **no numbers quoted** (PDF would not extract) | `docs/iterations/benchmark_context_what_counts_as_good.md` | ✓ `archaeoscape_2024_als_archaeology_benchmark.pdf` |
| Wiedemann et al. | 1998 | Empirical evaluation of road extraction: completeness / correctness / quality on a buffer match | **Adopted** — the scoring triple for the 613590 out-of-domain road test | `notebooks/wellsight_v2/s5_eval/_score_road_pred_vs_roads_shp_613590.py` | cite-only |
| Schreiber & Schmitz | 1996 | IAAFT surrogate data (keeps spectrum AND value distribution) | Null model for the 9t change-patch reliability cutoff | `notebooks/wellsight_v2/s7_analysis/_icp_change_classify_9t.py`; `data/_experiments/icp/change_9t/_classify_9t_singleicp.json` | ✓ `schreiber_schmitz_1996_iaaft_improved_surrogate_data.pdf` |
| Everingham et al. | 2010 | PASCAL VOC: average precision with the precision envelope | **Adopted** — threshold-free AP for pit/pad CV5 model comparison | `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json` | ✓ `everingham_2010_pascal_voc_average_precision.pdf` |
| Chakraborty | 1989 | FROC: detection recall against false positives per unit | **Adopted** — recall vs FP/km² curve for pit/pad CV5 | `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json` | cite-only |
| Platt | 1999 | Sigmoid (logistic) calibration of classifier scores | **Adopted** — Platt calibration of blob and pixel scores, fit on inner val | `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json` | ✓ `platt_1999_probabilistic_outputs_svm.pdf` |
| Zadrozny & Elkan | 2002 | Isotonic-regression calibration | **Adopted** — isotonic calibration of blob scores, fit on inner val | `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json` | ✓ `zadrozny_elkan_2002_isotonic_calibration.pdf` |
| Niculescu-Mizil & Caruana | 2005 | When Platt vs isotonic calibration works | Why both calibrators are compared, and why isotonic needs more data | `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json` | ✓ `niculescu_mizil_caruana_2005_predicting_good_probabilities.pdf` |
| Naeini, Cooper & Hauskrecht | 2015 | Expected calibration error (ECE) | **Adopted** — ECE on held-out blobs and pixels | `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json` | ✓ `naeini_2015_bayesian_binning_ece.pdf` |
| Angelopoulos et al. | 2022 | Conformal risk control | **Adopted** — recall-guarantee policy in the Phase 3 sweep | `notebooks/wellsight_v2/s5_eval/_operating_point_policy_sweep_pit_pad_9t.py`; `data/9t/results/operating_point/policy_sweep_cost_budget_conformal_fbeta_heldout_cv5_iou0p30_pit_pad_9t.csv` | ✓ `angelopoulos_2022_conformal_risk_control.pdf` |
| Elkan | 2001 | Cost-sensitive decision threshold p* = C_FP/(C_FP+C_FN) | **Adopted** — cost-ratio policy in the Phase 3 sweep | `notebooks/wellsight_v2/s5_eval/_operating_point_policy_sweep_pit_pad_9t.py`; `data/9t/results/operating_point/policy_sweep_cost_budget_conformal_fbeta_heldout_cv5_iou0p30_pit_pad_9t.csv` | ✓ `elkan_2001_foundations_cost_sensitive_learning.pdf` |
| Ramachandran et al. | 2024 | Well pads from satellite imagery, Permian and Denver | Optical comparison, poster intro | `agu_poster/_make_agu_poster.py` | ✓ `ramachandran_2024_well_pads_satellite_dl.pdf` |
| Saint-Vincent et al. | 2021 | Oil Creek abandoned wells, records plus lidar | Prior work, poster | `agu_poster/_make_agu_poster.py` | ✓ `data/_source/reference/literature/saint_vincent_2021_oil_creek_state_park.pdf` |
| Sams, Mundia-Howe, Veloski & Hammack (NETL poster) | 2018 (PDF made 2018-01-19, drone flight May 2017) | Pioneer Run drone lidar, 1860s oil field; open well bore found from an unnatural depression in the relief image | Prior work, poster intro and References | `agu_poster/_make_agu_poster.py` | ✓ `data/_source/reference/literature/saint_vincent_2019_pioneer_run_lidar_conference.pdf` |
| Reeder et al. (NETL) | 2023? | Procedure for locating wells | Background | none | ✓ `data/_source/reference/literature/netl_2023_reeder_procedure_locating_wells.pdf` |
| Gorantla, Sams, Reeder & Pekney (NETL, AGU Fall Meeting, PDF made 2024-12-17) | 2024 | State lidar DEM and hillshade workflow tracing trails and access roads to well sites across PA, NY, KY, WV, OH | Prior work, poster intro and References | `agu_poster/_make_agu_poster.py` | ✓ `data/_source/reference/literature/netl_2024_gorantla_state_lidar_orphan_wells_agu.pdf` |
| Saint-Vincent et al. | 2020 | Records plus aeromagnetic surveys | Background | none | ✓ `data/_source/reference/literature/saint_vincent_2020_database_aeromagnetic.pdf` |

---

## Detailed entries

### Derivative builder, 2026-12-09
Added with the builder rework. The three DOIs were checked against Crossref on 2026-12-09; no PDFs downloaded yet.
- **Zakšek, K., Oštir, K., & Kokalj, Ž. (2011).** "Sky-view factor as a relief visualization technique." *Remote Sensing* 3(2), 398–415. doi:10.3390/rs3020398. Used for the optional `svf` layer.
- **Jasiewicz, J., & Stepinski, T. F. (2013).** "Geomorphons — a pattern recognition approach to classification and mapping of landforms." *Geomorphology* 182, 147–156. doi:10.1016/j.geomorph.2012.11.005. Used for the optional `geomorphons` layer.
- **Lindsay, J. B. (2016).** "Efficient hybrid breaching-filling sink removal methods for flow path enforcement in digital elevation models." *Hydrological Processes* 30(6), 846–857. doi:10.1002/hyp.10648. Used for the optional `dem_breached` layer.
- **Florinsky, I. V. (2016).** *Digital Terrain Analysis in Soil Science and Geology*, 2nd ed. Academic Press. The 5x5 formulas behind WhiteboxTools slope, reproduced in `slope_florinsky` (matches WhiteboxTools 2.4.0 output exactly on 9t). Not checked against the book itself.

### Yokoyama, Shirasawa & Pike 2002 — Topographic openness
- **Citation:** Yokoyama, R., Shirasawa, M., Pike, R.J. (2002). "Visualizing topography by openness: A new application of image processing to digital elevation models." *Photogrammetric Engineering & Remote Sensing* 68(3): 257–265.
- **About:** Positive/negative openness — angular measure of how enclosed a point is, looking out to a distance L over 8 azimuths. Convex forms → high positive openness; concave (channels, cuts) → high negative openness. Illumination-independent.
- **Used for:** The `openness_pos` / `openness_neg` terrain channels (8-direction Yokoyama, L = 25 cells) — 2 of the 7 road-model input channels.
- **Generated:** `notebooks/wellsight_v2/s1_build/_build_derivatives.py` (`openness()` function).
- **Source:** https://scispace.com/papers/visualizing-topography-by-openness-a-new-application-of-1e2fefq450 — cite-only (ASPRS paywall).

### Chiba, Kaneta & Suzuki 2008 — Red Relief Image Map (RRIM)
- **Citation:** Chiba, T., Kaneta, S., Suzuki, Y. (2008). "Red Relief Image Map: New Visualization Method for Three-Dimensional Data." *Int. Archives of Photogrammetry, Remote Sensing and Spatial Information Sciences* 37(B2): 1071–1076.
- **About:** Composite terrain visualization = red-chroma slope × brightness from differential openness (positive − negative). Steep = vivid red, ridges bright, channels/cuts dark; illumination-independent.
- **Used for:** The `diff_openness` channel (openness_pos − openness_neg, the RRIM brightness base) and the RRIM viewing products.
- **Generated:** RRIM builder `notebooks/wellsight_v2/s1_build/_make_rrim.py` (`rrim_openness_<area>_<res>.tif` under `data/<area>/derived/<res>/`); `diff_openness_*.tif` in `notebooks/wellsight_v2/s1_build/_build_extra_channels.py`.
- **Local PDF:** `literature/papers/chiba_2008_red_relief_image_map.pdf`.

### Auld-Thomas 2022 — "A Recipe for Simple Red Relief" (methods note)
- **Citation:** Ancient Maya Settlement project (Auld-Thomas et al.), "A Recipe for Simple Red Relief," 2022-02-12 (technical blog / methods note, not peer-reviewed).
- **About:** A simplified RRIM that swaps Chiba's differential-openness base for a Local Relief Model base — cheaper to compute, similar linear-feature legibility.
- **Used for:** The LRM-base RRIM variant.
- **Generated:** `notebooks/wellsight_v2/s1_build/_make_rrim.py --simple` (`rrim_simple_<area>_<res>.tif` under `data/<area>/derived/<res>/`).
- **Source:** https://ancientmayasettlement.com/2022/02/12/a-recipe-for-simple-red-relief/
- **Local PDF:** `literature/papers/auldthomas_2022_simple_red_relief.pdf`.

### Hesse 2010 — LiDAR Local Relief Model (LRM)
- **Citation:** Hesse, R. (2010). "LiDAR-derived Local Relief Models – a new tool for archaeological prospection." *Archaeological Prospection* 17(2): 67–72. doi:10.1002/arp.374
- **About:** LRM = DEM minus a smoothed (low-pass) DEM, isolating small shallow features (sunken roads, earthworks, terraces) independent of illumination angle.
- **Used for:** The `lrm_{3,5,11,25}` multi-scale channels (road-model inputs `lrm_5`, `lrm_25`).
- **Generated:** `notebooks/wellsight_v2/s1_build/_build_derivatives.py`.
- **Source:** https://onlinelibrary.wiley.com/doi/abs/10.1002/arp.374 — cite-only (Wiley paywall).

### Sofia, Marinello & Tarolli 2014 — SLLAC
- **Citation:** Sofia, G., Marinello, F., Tarolli, P. (2014). "A new landscape metric for the identification of terraced sites: The Slope Local Length of Auto-Correlation (SLLAC)." *ISPRS Journal of Photogrammetry and Remote Sensing* 96: 123–133.
- **About:** Anthropogenic earthworks (terraces, roads) leave an *organized* topographic signature. SLLAC measures the length over which the slope field stays auto-correlated in a direction; natural terrain is noisy (short length), engineered surfaces are persistent (long, directional).
- **Used for:** The `sllac_len` / `sllac_aniso` channels. **Note:** our implementation is a documented 4-direction *approximation* of the method, not a faithful reproduction of the paper's normalized-cross-correlation formulation.
- **Generated:** `notebooks/wellsight_v2/s1_build/_build_extra_channels.py` (`ch_sllac`).
- **Source:** https://www.sciencedirect.com/science/article/abs/pii/S0924271614001786 — cite-only (Elsevier paywall).

### Frangi et al. 1998 — Multiscale vesselness
- **Citation:** Frangi, A.F., Niessen, W.J., Vincken, K.L., Viergever, M.A. (1998). "Multiscale vessel enhancement filtering." *MICCAI 1998*, LNCS 1496: 130–137.
- **About:** Hessian eigenvalue filter that responds to elongated (tubular) structures across scales; returns a vesselness magnitude per pixel.
- **Used for:** `frangi_lrm`, `frangi_slresid` — enhancing linear road/trail treads as dark ridges. Via `skimage.filters.frangi`.
- **Generated:** `notebooks/wellsight_v2/s1_build/_build_extra_channels.py` (`ch_frangi`).
- **Source:** https://research.manchester.ac.uk/en/publications/multiscale-vessel-enhancement-filtering/ — cite-only.

### Sato et al. 1998 — Multi-scale line filter (tubeness)
- **Citation:** Sato, Y., et al. (1998). "Three-dimensional multi-scale line filter for segmentation and visualization of curvilinear structures in medical images." *Medical Image Analysis* 2(2): 143–168.
- **About:** Hessian-based line-enhancement filter (tubeness); companion to Frangi, different eigenvalue combination.
- **Used for:** `ridge_sato` channel. Via `skimage.filters.sato`.
- **Generated:** `notebooks/wellsight_v2/s1_build/_build_extra_channels.py` (`ch_ridge`).
- **Source:** Medical Image Analysis — cite-only (Elsevier paywall).

### Steger 1998 — Unbiased detector of curvilinear structures
- **Citation:** Steger, C. (1998). "An unbiased detector of curvilinear structures." *IEEE TPAMI* 20(2): 113–125. doi:10.1109/34.659930
- **About:** Scale-space line model that extracts sub-pixel line position, width, and **orientation** without the bias Gaussian smoothing introduces on asymmetric profiles.
- **Used for:** `ridge_orient` — the per-pixel along-ridge orientation field (Steger-family; we compute the Hessian orientation directly). This orientation field is what enables the planned connectivity/gap-linking step.
- **Generated:** `notebooks/wellsight_v2/s1_build/_build_extra_channels.py` (`ch_ridge`).
- **Local PDF:** `literature/papers/steger_1998_curvilinear_detector.pdf`.

### Ferraz, Mallet & Chehata 2016 — Forest road detection from lidar
- **Citation:** Ferraz, A., Mallet, C., Chehata, N. (2016). "Large-scale road detection in forested mountainous areas using airborne topographic lidar data." *ISPRS Journal of Photogrammetry and Remote Sensing* 112: 23–36.
- **About:** Models forest roads as *planar elongated features with relief variation in the orthogonal direction*; detects candidates then uses graph/least-cost linking + a road-geometry model to prune false positives. Closest published analog to our problem (under-canopy forest roads at scale).
- **Used for:** Motivates the `slope_residual` (low-slope tread) and `rough_aniso` (smooth-along/rough-across) channels; blueprint for the planned orientation-guided gap-linking pass (the principled version of the least-cost-path reconnect we previously reverted).
- **Generated:** informs `_build_extra_channels.py` + a future road-linking script (not yet built).
- **Source:** https://www.sciencedirect.com/science/article/abs/pii/S0924271615002609 ; open landing (bot-walled): https://hal.science/hal-02375998 — cite-only.

### Batra et al. 2019 — Orientation learning for road connectivity
- **Citation:** Batra, A., Singh, S., Pang, G., Basu, S., Jawahar, C.V., Paluri, M. (2019). "Improved Road Connectivity by Joint Learning of Orientation and Segmentation." *CVPR 2019*: 10385–10393.
- **About:** Jointly predicts road segmentation **and** per-pixel orientation; the orientation head yields topologically connected, less-fragmented road masks.
- **Used for:** Justifies producing an orientation field (`ridge_orient`) to drive gap-linking; candidate future direction (joint orientation head on the road U-Net).
- **Generated:** `ridge_orient` in `_build_extra_channels.py` + future linker.
- **Local PDF:** `literature/papers/batra_2019_road_connectivity_cvpr.pdf`.

### Shit et al. 2021 — clDice topology-preserving loss
- **Citation:** Shit, S., et al. (2021). "clDice – a Novel Topology-Preserving Loss Function for Tubular Structure Segmentation." *CVPR 2021*. arXiv:2003.07311.
- **About:** Similarity measure on the intersection of masks with their morphological skeleta; the differentiable soft-clDice preserves connectivity/topology, benchmarked on vessels, neurons, and **roads**.
- **Used for:** The `ClDiceFocal` loss (focal + w·(1−soft_clDice)) used to train the road U-Net — the current best road model.
- **Generated:** `notebooks/wellsight_v2/s3_train/_road_sweep_202607.py`; `cldice` and `cldice_mkf` `road_prob` rasters under `data/derivatives/tiles/9t/road_sweep_202607/`.
- **Local PDF:** `literature/papers/cldice_shit_2021.pdf`.

### Savitzky & Golay 1964 — Least-squares polynomial smoothing
- **Citation:** Savitzky, A., Golay, M.J.E. (1964). "Smoothing and Differentiation of Data by Simplified Least Squares Procedures." *Analytical Chemistry* 36(8): 1627–1639.
- **About:** Local polynomial (Savitzky-Golay) regression — smooths a signal by fitting a low-order polynomial in a moving window, preserving peak shape and width that plain averaging flattens.
- **Used for:** The 2D SavGol **quadratic residual** channels. Fitting `a+bx+cy+dx²+ey²+fxy` and subtracting removes the local slope *and* curvature, so only departures from a smooth hillslope (anthropogenic benches) survive. Fixes the curvature contamination of the LRM unsharp mask (`DEM − focal_mean` leaks ~`(σ²/2)·∇²z`).
- **Generated:** `notebooks/wellsight_v2/s1_build/_build_extra_channels.py` (`ch_savgol`, `_sg2d_kernel`).
- **Provenance note:** the bench-detection *application* recipe (quadratic residual + top-hat on detrended elevation, slope-normal frame) was proposed by the user's Claude agent; this paper is the underlying smoothing method.
- **Local PDF:** `literature/papers/savitzky_golay_1964.pdf`.

### Wood 1996 — Multiscale quadratic-surface DEM geomorphometry
- **Citation:** Wood, J. (1996). "The Geomorphological Characterisation of Digital Elevation Models." Ph.D. Thesis, University of Leicester, 466 pp.
- **About:** Parameterises DEMs by fitting quadratic surfaces over a *range of window sizes* and taking first/second derivatives, characterising landform at any scale rather than a fixed 3×3.
- **Used for:** Methodological basis for the local quadratic land-surface fit behind the SavGol residual and multiscale approach; also underpins profile curvature.
- **Generated:** `notebooks/wellsight_v2/s1_build/_build_extra_channels.py` (`ch_savgol`, multiscale stack).
- **Source:** https://lra.le.ac.uk/handle/2381/34503 ; https://figshare.le.ac.uk/articles/thesis/10152368 — cite-only (466-pp thesis).

### Soille 2004 — Mathematical morphology (top-hat)
- **Citation:** Soille, P. (2004). *Morphological Image Analysis: Principles and Applications*, 2nd ed. Springer.
- **About:** Standard reference for grayscale morphology. The white top-hat (`f − opening(f)`) isolates bright structures smaller than the structuring element; the black/bottom top-hat (`closing(f) − f`) isolates dark ones.
- **Used for:** The `tophat_white` (fill lip) and `tophat_black` (cut) bench channels, run on the SavGol residual with a disk SE just wider than the tread. The offset white/black pair is a selective bench signature.
- **Generated:** `notebooks/wellsight_v2/s1_build/_build_extra_channels.py` (`ch_tophat`).
- **Source:** Springer (book) — cite-only.

---

## Pit U-Net refinement survey (2026-07-27)

Surveyed in response to two review observations on `pit_prob_floor.tif` — pit
probabilities lower than expected, and fragmented/partial floors. **These are
candidates, not yet implemented.** The survey, the ranking, and the reasoning
tying each paper to a specific symptom live in
`docs/iterations/pit_refinement_options.md`, which is the file these citations
generated. Move each entry's "Generated" field to the real code path when the
change is actually made.

### Guo, Pleiss, Sun & Weinberger 2017 — Temperature scaling
- **Citation:** Guo, C., Pleiss, G., Sun, Y., Weinberger, K.Q. (2017). "On Calibration of Modern Neural Networks." *Proc. ICML 2017*, PMLR 70: 1321–1330. arXiv:1706.04599.
- **About:** Modern deep nets are badly miscalibrated. Fitting a single scalar temperature `T` on a validation set and dividing the logits by it before softmax fixes most of it. Monotonic, so accuracy and ranking are untouched.
- **Candidate use:** Put `pit_prob_floor` on a calibrated scale so a stated threshold means what a reader assumes, and so thresholds transfer between tiles. Explicitly cannot change recall at a re-tuned threshold.
- **Generated:** `docs/iterations/pit_refinement_options.md` (Fix A). **Used 2026-09-23.** Only the floor-class probability was saved per fold, so the full softmax temperature cannot be fitted. A Platt fit on logit(p) is used instead. Its slope is 1/T and its intercept is a bias term. See `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json`.
- **Local PDF:** `literature/papers/guo_2017_calibration_temperature_scaling.pdf`.

### Mukhoti, Kulharia, Sanyal, Golodetz, Torr & Dokania 2020 — Focal loss and calibration
- **Citation:** Mukhoti, J., Kulharia, V., Sanyal, A., Golodetz, S., Torr, P.H.S., Dokania, P.K. (2020). "Calibrating Deep Neural Networks using Focal Loss." *Advances in Neural Information Processing Systems 33 (NeurIPS 2020)*. arXiv:2002.09437.
- **About:** Focal-loss models calibrate better than cross-entropy models, and the mechanism is that focal loss is empirically **under-confident**, offsetting overfitting-induced over-confidence.
- **Candidate use:** Explains symptom 1 directly. Our pit U-Net trains on `FocalCE` with `gamma=2.0` and no region term, so compressed peak probabilities are the documented behaviour of the chosen loss, not evidence of weak pit signal.
- **Generated:** `docs/iterations/pit_refinement_options.md` (symptom 1 diagnosis).
- **Local PDF:** `literature/papers/mukhoti_2020_calibrating_focal_loss.pdf`.

### Wang, Li, Aertsen, Deprest, Ourselin & Vercauteren 2019 — Test-time augmentation
- **Citation:** Wang, G., Li, W., Aertsen, M., Deprest, J., Ourselin, S., Vercauteren, T. (2019). "Aleatoric uncertainty estimation with test-time augmentation for medical image segmentation with convolutional neural networks." *Neurocomputing* 338: 34–45. arXiv:1807.07356.
- **About:** Predict over transformed copies of the input, invert each transform, aggregate. Improves segmentation accuracy and yields an aleatoric uncertainty estimate for free.
- **Candidate use:** D4 TTA at inference. Our inputs are nadir terrain rasters with no canonical orientation, so the equivariance assumption holds exactly. Should lift confidence on true pits while suppressing direction-dependent artifacts such as swath seams. Targets both symptoms.
- **Generated:** `docs/iterations/pit_refinement_options.md` (Fix B).
- **Local PDF:** `literature/papers/wang_2019_test_time_augmentation.pdf`.

### Salehi, Erdogmus & Gholipour 2017 — Tversky loss
- **Citation:** Salehi, S.S.M., Erdogmus, D., Gholipour, A. (2017). "Tversky loss function for image segmentation using 3D fully convolutional deep networks." *MLMI 2017*, LNCS 10541: 379–387. arXiv:1706.05721.
- **About:** Generalises Dice with tunable `alpha`/`beta` on false positives and false negatives, letting precision and recall be traded explicitly in the loss.
- **Candidate use:** Add a region term to the pit loss with `beta > alpha` to buy recall, and restore the incentive to saturate confident pixels that pure focal removes.
- **Generated:** `docs/iterations/pit_refinement_options.md` (Fix C).
- **Local PDF:** `literature/papers/salehi_2017_tversky_loss.pdf`.

### Abraham & Khan 2019 — Focal Tversky loss
- **Citation:** Abraham, N., Khan, N.M. (2019). "A Novel Focal Tversky Loss Function with Improved Attention U-Net for Lesion Segmentation." *IEEE ISBI 2019*: 683–687. arXiv:1810.07842.
- **About:** Focal modulation on top of Tversky, concentrating gradient on hard, small regions. Reported strong on small-lesion delineation.
- **Candidate use:** Same slot as Tversky. Pit floors are small and hard, which is the regime this targets.
- **Generated:** `docs/iterations/pit_refinement_options.md` (Fix C).
- **Local PDF:** `literature/papers/abraham_2019_focal_tversky_loss.pdf`.

### Kervadec, Bouchtiba, Desrosiers, Granger, Dolz & Ben Ayed 2019 — Boundary loss
- **Citation:** Kervadec, H., Bouchtiba, J., Desrosiers, C., Granger, E., Dolz, J., Ben Ayed, I. (2019). "Boundary loss for highly unbalanced segmentation." *Proc. MIDL 2019*, PMLR 102: 285–296. arXiv:1812.07032.
- **About:** A distance metric on contours rather than regions. Integrating over the interface avoids the ill-conditioning of region integrals when foreground is a tiny fraction of the image.
- **Candidate use:** Pit floors are well under 1% of the 9t tile (4.33 ha at thr 0.20, 0.214%), which is the imbalance regime this was built for. Complements a region term rather than replacing it.
- **Generated:** `docs/iterations/pit_refinement_options.md` (cause 2c).
- **Local PDF:** `literature/papers/kervadec_2019_boundary_loss.pdf`.

### Hu, Fuxin, Samaras & Chen 2019 — Topology-preserving segmentation
- **Citation:** Hu, X., Fuxin, L., Samaras, D., Chen, C. (2019). "Topology-Preserving Deep Image Segmentation." *Advances in Neural Information Processing Systems 32 (NeurIPS 2019)*.
- **About:** A differentiable loss built on persistent homology that forces the prediction to match the ground truth's Betti numbers. Betti-0 counts connected components, Betti-1 counts holes.
- **Candidate use:** The pit-shaped counterpart to what clDice did for roads. clDice targets tubular skeleton connectivity and is wrong for blobs. A Betti-0 penalty encodes "one annotated pit is one component", which is exactly the fragmentation symptom.
- **Generated:** `docs/iterations/pit_refinement_options.md` (cause 2b).
- **Local PDF:** `literature/papers/hu_2019_topology_preserving_segmentation.pdf`.

### Stucki, Paetzold, Shit, Menze & Bauer 2024 — Betti matching
- **Citation:** Stucki, N., Paetzold, J.C., Shit, S., Menze, B., Bauer, U. (2024). "Efficient Betti Matching Enables Topology-Aware 3D Segmentation via Persistent Homology." arXiv:2407.04683.
- **About:** Makes persistent-homology topology losses tractable at practical image sizes, which was the main barrier to using Hu et al. 2019 in production.
- **Candidate use:** The implementation route if the Betti-0 loss is pursued.
- **Generated:** `docs/iterations/pit_refinement_options.md` (cause 2b).
- **Local PDF:** `literature/papers/stucki_2024_efficient_betti_matching.pdf`.

### Suh, Anderson, Ouimet, Johnson & Witharana 2021 — Relict charcoal hearths from lidar with U-Net
- **Citation:** Suh, J.W., Anderson, E., Ouimet, W., Johnson, K.M., Witharana, C. (2021). "Mapping Relict Charcoal Hearths in New England Using Deep Convolutional Neural Networks and LiDAR Data." *Remote Sensing* 13(22): 4630. doi:10.3390/rs13224630.
- **About:** U-Net over airborne-lidar derivatives to find relict charcoal hearths, which are small circular platform features under closed forest canopy in the northeastern US. Best F1 95.5% in localised test regions, 86% at town scale. Slope, hillshade and VAT were the best-performing input rasters. Accuracy was higher in deciduous forest on slopes above 15 degrees.
- **Candidate use:** Closest published analogue to WellSight — same region type, same canopy problem, same small-circular-feature target, same architecture. Motivates testing VAT and sky-view factor as channels.
- **Caveat:** must be redundancy-checked against existing channels before use, the same test that caused RRIM to be rejected as a model input.
- **Generated:** `docs/iterations/pit_refinement_options.md` ("Channels we do not have").
- **Source:** https://doi.org/10.3390/rs13224630 — cite-only (MDPI blocks automated download).

### Fiorucci, Verschoof-van der Vaart, Soleni, Le Saux & Traviglia 2022 — new evaluation measures
- **Citation:** Fiorucci, M., Verschoof-van der Vaart, W.B., Soleni, P., Le Saux, B., Traviglia, A. (2022). "Deep Learning for Archaeological Object Detection on LiDAR: New Evaluation Measures and Insights." *Remote Sensing* 14(7): 1694. doi:10.3390/rs14071694.
- **About:** Argues Intersection-over-Union is inadequate for small discrete archaeological objects, because a few pixels of boundary disagreement on a feature metres across dominates the overlap ratio and scores a correctly located object as a miss. Proposes centroid-based and pixel-based measures instead.
- **WellSight used it for:** Replacing the pit/pad IoU-strictness sweep with centroid matching. Our existing `containment` / `locate` columns were already this criterion under another name; this paper is why they became the reported metric rather than a side column. IoU is retained for roads, where outline overlap is the right measure.
- **Generated:** `docs/iterations/centroid_matching_pit_pad_9t.md`; `notebooks/wellsight_v2/s5_eval/_cv5_centroid_precision_pit_pad_9t.py`; `notebooks/wellsight_v2/s5_eval/_match_rules_pit_pad_9t.py`; the results paragraph of `agu_poster/agu_abstract_2026.md` (v14 onward).
- **Source:** https://doi.org/10.3390/rs14071694 — cite-only (MDPI blocks automated download).

### Lidberg, Westphal, Brax, Sandström & Östlund 2024 — hunting pits from ALS
- **Citation:** Lidberg, W., Westphal, F., Brax, C., Sandström, C., Östlund, L. (2024). "Detection of Hunting Pits using Airborne Laser Scanning and Deep Learning." *Journal of Field Archaeology* 49(6): 395–405. doi:10.1080/00934690.2024.2364428.
- **About:** U-Net over topographical indices from Swedish national ALS (1–2 pts/m²) to map 2,519 hunting pits across 1,275 km². Best model F1 0.76, recall 70%, precision 85%, on profile curvature from a 0.5 m DEM. Evaluation quotes Fiorucci et al. 2022 directly: *"A centroid-based approach described by Fiorucci and colleagues (2022) was used to calculate the number of true positive, false positive, and false negative predicted hunting pits."* No IoU is used anywhere.
- **WellSight used it for:** The closest published analogue to our pit task — small circular depressions, forest canopy, ALS, U-Net, 0.5 m vs 1 m DEM. Its protocol (recall / precision / F1 from centroid matching) is now ours, and its Table 1 is the band we compare into. Our centroid F1 of 0.75–0.81 sits alongside their 0.76 at roughly 3x their point density.
- **Generated:** `docs/iterations/centroid_matching_pit_pad_9t.md`; comparison band in `docs/iterations/benchmark_context_what_counts_as_good.md`.
- **Local PDF:** `literature/papers/lidberg_2024_hunting_pits_als_deep_learning.pdf` (open access via SLU Epsilon).

### Zakšek, Oštir & Kokalj 2011 — Sky-View Factor
- **Citation:** Zakšek, K., Oštir, K., Kokalj, Ž. (2011). "Sky-View Factor as a Relief Visualization Technique." *Remote Sensing* 3(2): 398–415. doi:10.3390/rs3020398.
- **About:** Portion of visible sky above a point. Illumination-independent, and unlike hillshade it does not suppress features aligned with the light azimuth. A VAT component.
- **Candidate use:** Candidate new channel. Related to our `openness_pos` but not identical, so it needs an explicit correlation check against it before a training run is spent.
- **Generated:** `docs/iterations/pit_refinement_options.md` ("Channels we do not have").
- **Source:** https://doi.org/10.3390/rs3020398 — cite-only (MDPI blocks automated download).

### Verschoof-van der Vaart & Lambers 2019 — WODAN, R-CNN on lidar
- **Citation:** Verschoof-van der Vaart, W.B., Lambers, K. (2019). "Learning to Look at LiDAR: The Use of R-CNN in the Automated Detection of Archaeological Objects in LiDAR Data from the Netherlands." *Journal of Computer Applications in Archaeology* 2(1): 31–40. doi:10.5334/jcaa.32.
- **About:** Faster R-CNN workflow (WODAN) for barrows, Celtic fields and charcoal kilns in Dutch lidar.
- **Used for:** Benchmark context in `docs/iterations/benchmark_context_what_counts_as_good.md`.
- **Source:** https://doi.org/10.5334/jcaa.32 — cite-only (download endpoint returned non-PDF).

### Verschoof-van der Vaart & Lambers 2022 — Evaluation measures, and the curated-vs-random test gap
- **Citation:** Verschoof-van der Vaart, W.B., Lambers, K. (2022). "Deep Learning for Archaeological Object Detection on LiDAR: New Evaluation Measures and Insights." *Remote Sensing* 14(7): 1694. doi:10.3390/rs14071694.
- **About:** Argues there is no standard evaluation protocol for buried-feature detection and proposes centroid-based and pixel-based measures encoding how an archaeologist actually judges a detection. Reports WODAN2.0 at ~70% on a small non-random test set and **~50% barrows, ~46% Celtic fields, ~18% charcoal kilns on a large random test set.**
- **Used for:** The central cherry-picking argument. This is the strongest published evidence that a curated test region inflates these scores by 20–50 points, and it is why WellSight's held-out-blocks-inside-the-training-tile numbers are treated as an upper bound.
- **Generated:** `docs/iterations/benchmark_context_what_counts_as_good.md`.
- **Source:** https://doi.org/10.3390/rs14071694 — cite-only (MDPI blocks automated download).

### Archaeoscape 2024 — ALS archaeology benchmark dataset
- **Citation:** Archaeoscape: Bringing Aerial Laser Scanning Archaeology to the Deep Learning Era (2024). arXiv:2412.05203.
- **About:** Large open ALS archaeology dataset with benchmarked segmentation baselines, framed around detecting subtle human-made structures under dense canopy.
- **Used for:** Cited as evidence that standardised benchmarks for this task now exist. **No numbers quoted from it** — the PDF would not text-extract cleanly and the baselines were not verified.
- **Generated:** `docs/iterations/benchmark_context_what_counts_as_good.md`.
- **Local PDF:** `literature/papers/archaeoscape_2024_als_archaeology_benchmark.pdf`.

### Gallwey et al. 2019 — Historic mining pits by transfer learning
- **Citation:** Gallwey, J., Eyre, M., Tonkins, M., Coggan, J. (2019). "Bringing Lunar LiDAR Back Down to Earth: Mapping Our Industrial Heritage through Deep Transfer Learning." *Remote Sensing* 11(17): 1994. doi:10.3390/rs11171994.
- **About:** Fine-tunes a crater-detection network (DeepMoon) onto lidar DTM to segment historic mining pits, reporting F1 up to ~0.87.
- **Used for:** Benchmark comparand for the WellSight pit U-Net.
- **Source:** https://doi.org/10.3390/rs11171994 — cite-only (MDPI blocks automated download).

### Guyot, Hubert-Moy & Lorho 2018 — Combined detection and segmentation of archaeological structures
- **Citation:** Guyot, A., Hubert-Moy, L., Lorho, T. (2018). "Combined Detection and Segmentation of Archeological Structures from LiDAR Data Using a Deep Learning Approach." *Journal of Computer Applications in Archaeology* 1(1): 1–10. doi:10.5334/jcaa.64.
- **About:** Feeds a multi-visualization lidar derivative stack to a CNN for buried structures under forest.
- **Candidate use:** Supporting evidence for the multi-visualization channel-stack approach we already use, and for adding VAT-family layers.
- **Generated:** `docs/iterations/pit_refinement_options.md` ("Channels we do not have").
- **Source:** https://doi.org/10.5334/jcaa.64 — cite-only (download endpoint returned non-PDF).

### Wiedemann et al. 1998 — Empirical evaluation of automatically extracted road axes
- **Citation:** Wiedemann, C., Heipke, C., Mayer, H., Jamet, O. (1998). "Empirical Evaluation of Automatically Extracted Road Axes." In *Empirical Evaluation Techniques in Computer Vision*, IEEE Computer Society Press, pp. 172-187.
- **About:** Defines the standard evaluation protocol for road extraction. Extracted and reference road axes are matched inside a buffer of width rho, then scored as completeness (matched reference length / total reference length), correctness (matched extracted length / total extracted length), and quality (comp * corr / (comp - comp*corr + corr)), a single figure that penalises both misses and false road.
- **Used for:** The scoring triple for the 613590 out-of-domain road test. Buffer rho = 5 m, matching the tolerance already used by `_road_threshold_products_9t.py` on 9t. Correctness is measured on predicted PIXELS rather than extracted line length, because a probability raster has no honest line length; it is labelled `correctness_px` in every output so the deviation from the paper stays visible.
- **Generated:** `notebooks/wellsight_v2/s5_eval/_score_road_pred_vs_roads_shp_613590.py`; `data/derivatives/eval_613590_roads/road_score_vs_roads_shp_613590_1m.csv`.
- **Source:** https://www.researchgate.net/publication/2378378 — cite-only (conference volume, no open PDF).

### Axelsson 2000 — Progressive TIN densification, the ground filter this delivery used
- **Citation:** Axelsson, P. (2000). "DEM Generation from Laser Scanner Data Using Adaptive TIN Models." *International Archives of Photogrammetry and Remote Sensing* 33(B4): 111-118.
- **About:** The progressive TIN densification ground filter. A sparse TIN is seeded on the lowest point in each cell of a coarse grid, then points are added iteratively if their distance to the enclosing triangle facet and their angle to the nearest facet vertex both fall under thresholds that tighten as the surface converges. It is the algorithm behind TerraScan's ground routine, LAStools `lasground`, and the family PDAL's SMRF and PMF belong to, so it is almost certainly what produced class 2 in the USGS 3DEP delivery.
- **Used for:** Framing the failure mode tested in the pit-depth experiment. The seed grid is coarser than a well pit, so a pit that never earns a seed can be spanned by the TIN, leaving genuine floor returns below the surface and unclassified. **The test found this is NOT happening in this delivery** — ground density inside annotated pit floors is 92% of the surrounding ring, and none of 216 floors is empty of class 2. The citation is retained because it is what made the hypothesis worth testing and what the negative result is stated against.
- **Generated:** `notebooks/wellsight_v2/s7_analysis/_reclaim_ground_pit_depth_experiment.py`; `docs/iterations/ground_reclassification_pit_depth.md`; `data/9t/results/ground_reclassification/`.
- **Source:** https://www.isprs.org/proceedings/XXXIII/congress/part4/110_XXXIII-part4.pdf — cite-only (ISPRS archive, no local copy retained).

### Pingel, Clarke & McBride 2013 — SMRF, the ground filter we ran ourselves
- **Citation:** Pingel, T.J., Clarke, K.C., McBride, W.A. (2013). "An improved simple morphological filter for the terrain classification of airborne LIDAR data." *ISPRS Journal of Photogrammetry and Remote Sensing* 77: 21-30. doi:10.1016/j.isprsjprs.2012.12.002.
- **About:** The Simple Morphological Filter. A minimum-elevation surface is rasterised at `cell` resolution, opened with a linearly growing window up to `window`, and a cell is called ground when its elevation sits within a threshold that grows with the local `slope` — `threshold + slope * window_size * cell`. Holes in the provisional surface are filled by inpainting, then the original points are compared against it. Its argument against the TIN-densification family is that it needs one primary parameter (`slope`) rather than a coupled set, so the result is stable across terrain rather than tuned per site. It is implemented as PDAL `filters.smrf`.
- **Used for:** Reclassifying ground ourselves on two Venango tiles with no scan-angle rule, to measure what the vendor's 18-degree cut cost. Parameters `cell` 1.0, `slope` 0.35, `window` 18.0, `threshold` 0.5, `scalar` 1.25, `ignore Classification[7:7]`. The paper's stability claim was checked rather than assumed: sweeping `slope` over 0.15-0.70 moves the recovered-point count by 0.9% and vendor agreement by 0.06%, so 0.35 was taken as the middle of a flat curve. Result: 1.45 M and 1.62 M points recovered per tile, DEM void rate 15.99% -> 9.97% and 12.36% -> 6.27%, with movement confined to cells the vendor had no ground in (0.3% of previously-covered cells differ by more than 10 cm).
- **Generated:** `notebooks/wellsight_v2/s7_analysis/_smrf_reclassify_ground.py`; `docs/iterations/smrf_ground_reclassification.md`; `data/9t/results/smrf_ground/`; `docs/presentation/figures_30to45min/1_data_qa/smrf_ground/`.
- **Source:** https://doi.org/10.1016/j.isprsjprs.2012.12.002 — cite-only (Elsevier, paywalled).

### USGS 2020 — 3DEP Lidar Base Specification
- **Citation:** Heidemann, H.K. (2018, rev. 2020). "Lidar Base Specification." *U.S. Geological Survey Techniques and Methods*, book 11, chap. B4, version 2020 rev. A. doi:10.3133/tm11B4.
- **About:** The acquisition and deliverable standard every USGS 3DEP dataset is flown and processed to. Defines the Quality Levels (QL1 ~8 pts/m2, QL2 ~2 pts/m2 nominal), the required vertical accuracy (non-vegetated vertical accuracy RMSEz <= 10 cm for QL1 and QL2, 19.6 cm at 95% confidence), the ASPRS classification codes a delivery must use, and the convention that vegetation is split low / medium / high at 2 m and 5 m above ground.
- **Used for:** Two things. The ASPRS 3 / 4 / 5 height bands used to reclassify the 43.7% of returns the PA WesternPA 2019 D20 delivery leaves unassigned. And the RMSEz <= 10 cm bar the excluded wide-angle returns were measured against -- they come in at 0.065-0.067 m, inside spec, which is what makes the vendor's 18-degree ground-classification cut unjustifiable rather than merely conservative.
- **Generated:** `notebooks/wellsight_v2/s7_analysis/_classify_nonground_returns_9t.py`; `notebooks/wellsight_v2/s7_analysis/_are_excluded_returns_accurate.py`; `notebooks/wellsight_v2/s7_analysis/_scan_angle_cliff_across_acquisitions.py`; `docs/iterations/nonground_classification_and_scan_angle_cut.md`.
- **Source:** https://doi.org/10.3133/tm11B4 — cite-only (USGS publication, not retained locally).


### RIEGL VQ-1560 series — the sensor that flew 9t, and why its scan lines are straight
- **Citation:** RIEGL Laser Measurement Systems GmbH. "RIEGL VQ-1560i / VQ-1560 II" dual-channel airborne laser scanning system — datasheet and scan-pattern description ("cross-fire").
- **About:** A dual-channel airborne scanner built on a **rotating polygon mirror wheel**, not an oscillating mirror. Each channel lays down *straight, parallel* scan lines. The two channels' line sets are tilted 28 degrees against each other (plus and minus 14) with a forward/backward look of plus and minus 8 degrees at the swath edge, which RIEGL markets as the "cross-fire" pattern and presents as giving an even ground distribution that is invariant to terrain height. The datasheet explicitly contrasts the wheel — tilted straight scan lines, optimum interleaving independent of acquisition parameters — against oscillating-mirror systems, which produce interleaving zig-zag or sinusoidal scans and are "prone to unfavorable phase conditions".
- **Used for:** Identifying the scanner behind the PA WesternPA 2019 D20 delivery (header `generating_software` is "QSI LiDAR Suite"; the sensor is not named in the LAS header) and, through that, correcting the explanation of the CHM corn rows. It settles three things the delivered file alone could not: the lines are straight and parallel rather than a zig-zag, so there is **no turnaround and no phase relationship between successive lines**; two channels are interleaved in the returns, which is what made `scan_angle` appear to reverse and produced a spurious "oscillating mirror, 54.3 Hz" reading; and the roughly 8-degree offset measured between the scan-line bearing (78.0 deg) and across-track (85.8 deg) matches the datasheet's forward/backward look. The corn rows lie **along the scan lines** — 79.0 deg measured on the NoData mask against 78.0 deg measured on the ground point pattern.
- **Generated:** `notebooks/wellsight_v2/s7_analysis/_measure_scanner_geometry_9t.py`; `data/9t/results/nonground_classification/scanner_geometry_9t.json`; `docs/presentation/viewers/why_the_corn_rows.html`; corrections to `_test_corduroy_is_scan_geometry_9t.py`, `_test_corduroy_vs_vendor_cut_9t.py`, `_build_chm_nodata_cross_section_9t.py`, `_build_chm_nodata_row_vs_ground_9t.py`.
- **Source:** http://www.riegl.com/products/airborne-scanning/riegl-vq-1560-ii/ — cite-only (manufacturer datasheet). Sensor identification supplied by the user from the manufacturer's published scan-pattern description; it is not recorded in the LAS header, so it is an attribution from the specification rather than a measurement.


### Schreiber & Schmitz 1996 — IAAFT surrogates, the null for 9t change patches
- **Citation:** Schreiber, T. & Schmitz, A. (1996). "Improved Surrogate Data for Nonlinearity Tests." *Physical Review Letters* 77(4): 635-638. doi:10.1103/PhysRevLett.77.635. arXiv:chao-dyn/9909041.
- **About:** The iterative amplitude-adjusted Fourier transform (IAAFT). A surrogate is built by alternating two steps. One imposes the data's Fourier amplitude spectrum, which fixes the autocorrelation. The other rank-remaps the values onto the data's own sorted values, which fixes the distribution. The result keeps both and scrambles everything else.
- **Used for:** The Monte-Carlo null behind the per-patch reliability cutoff in the 9t 2006-08 → 2019 change classification (2026-09-23). It replaced a Gaussian-smoothed noise field whose smoothing was grid-searched and pinned at the grid floor. A plain phase-randomised surrogate was tried first and rejected. It makes the values Gaussian, and the DoD's artifacts are heavy-tailed, so it produced zero noise patches and a meaningless cutoff.
- **Generated:** `notebooks/wellsight_v2/s7_analysis/_icp_change_classify_9t.py`; `data/_experiments/icp/change_9t/_classify_9t_singleicp.json`; `change_class_reliable_9t_singleicp_2m.tif`; `dod_9t_singleicp_nonerosional_reliable_2m.tif`; `docs/iterations/icp_change_9t.md` Part 4.
- **Source:** https://arxiv.org/abs/chao-dyn/9909041 — local copy `literature/papers/schreiber_schmitz_1996_iaaft_improved_surrogate_data.pdf`.


## Operating-point plan, Phases 1–2 (added 2026-09-23)

All of these drive `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`. Results are in `docs/iterations/cv5_threshold_free_pr_and_calibration_pit_pad_9t.md`.

### Everingham, Van Gool, Williams, Winn & Zisserman 2010 — PASCAL VOC average precision
- **Citation:** Everingham, M., Van Gool, L., Williams, C.K.I., Winn, J., Zisserman, A. (2010). "The PASCAL Visual Object Classes (VOC) Challenge." *International Journal of Computer Vision* 88: 303–338. doi:10.1007/s11263-009-0275-4.
- **About:** The benchmark that fixed how detection is scored. AP is the area under the precision-recall curve. Precision at each recall is replaced by the best precision at that recall or higher.
- **Used for:** The threshold-free AP that compares pit and pad CV5 models. Our curve comes from a cutoff sweep, not one ranked list. Blobs merge and split as the cutoff moves.
- **Generated:** `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json`; `data/9t/results/operating_point/figures/pr_curve_heldout_cv5_iou0p30_iou0p50_pit_pitsmrf_pad_9t.png`.
- **Source:** http://host.robots.ox.ac.uk/pascal/VOC/pubs/everingham10.pdf — local copy `literature/papers/everingham_2010_pascal_voc_average_precision.pdf`.

### Chakraborty 1989 — FROC analysis
- **Citation:** Chakraborty, D.P. (1989). "Maximum likelihood analysis of free-response receiver operating characteristic (FROC) data." *Medical Physics* 16(4): 561–568. doi:10.1118/1.596358.
- **About:** Detection tasks where a reader can mark any number of locations. The curve plots the share of true lesions found against false marks per image.
- **Used for:** Recall against false positives per km² of held-out ground. The Phase 3 review-budget policy reads its cutoff from this curve.
- **Generated:** `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json`; `data/9t/results/operating_point/figures/froc_recall_vs_fp_per_km2_heldout_cv5_iou0p30_iou0p50_pit_pitsmrf_pad_9t.png`.
- **Source:** https://doi.org/10.1118/1.596358 — cite-only (Wiley paywall, 403).

### Platt 1999 — sigmoid calibration
- **Citation:** Platt, J.C. (1999). "Probabilistic Outputs for Support Vector Machines and Comparisons to Regularized Likelihood Methods." In Smola, A., Bartlett, P., Schölkopf, B., Schuurmans, D. (eds.), *Advances in Large Margin Classifiers*, MIT Press, 61–74.
- **About:** Fits a two-parameter logistic curve that maps raw scores to probabilities, on held-back data.
- **Used for:** Calibrating blob scores and pixel probabilities. It is fit on inner val and checked on held-out.
- **Generated:** `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json`; `data/9t/results/operating_point/figures/reliability_object_level_heldout_cv5_raw_platt_isotonic_pit_pit_smrf_pad_9t.png`; `data/9t/results/operating_point/figures/reliability_pixel_level_heldout_cv5_raw_platt_pit_pad_9t.png`.
- **Source:** preprint at https://home.cs.colorado.edu/~mozer/Teaching/syllabi/6622/papers/Platt1999.pdf — local copy `literature/papers/platt_1999_probabilistic_outputs_svm.pdf` (preprint, not the book chapter).

### Zadrozny & Elkan 2002 — isotonic calibration
- **Citation:** Zadrozny, B., Elkan, C. (2002). "Transforming Classifier Scores into Accurate Multiclass Probability Estimates." *Proc. KDD 2002*, 694–699. doi:10.1145/775047.775151.
- **About:** Isotonic regression as a calibrator. It fits any monotone step function, so it assumes no curve shape.
- **Used for:** The second blob-score calibrator, beside Platt.
- **Generated:** `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json`; `data/9t/results/operating_point/figures/reliability_object_level_heldout_cv5_raw_platt_isotonic_pit_pit_smrf_pad_9t.png`.
- **Source:** http://www.cs.columbia.edu/~djhsu/coms4771-f25/handouts/zadrozny2002kdd.pdf — local copy `literature/papers/zadrozny_elkan_2002_isotonic_calibration.pdf`.

### Niculescu-Mizil & Caruana 2005 — Platt versus isotonic
- **Citation:** Niculescu-Mizil, A., Caruana, R. (2005). "Predicting Good Probabilities With Supervised Learning." *Proc. ICML 2005*, 625–632. doi:10.1145/1102351.1102430.
- **About:** Compares calibrators across many learners. Isotonic overfits when calibration data are scarce. Platt is safer with small sets.
- **Used for:** The reason both calibrators are reported. Our inner-val sets hold only a few hundred blobs per fold, which is small for isotonic.
- **Generated:** `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json`.
- **Source:** https://www.cs.cornell.edu/~alexn/papers/calibration.icml05.crc.rev3.pdf — local copy `literature/papers/niculescu_mizil_caruana_2005_predicting_good_probabilities.pdf`.

### Naeini, Cooper & Hauskrecht 2015 — expected calibration error
- **Citation:** Naeini, M.P., Cooper, G.F., Hauskrecht, M. (2015). "Obtaining Well Calibrated Probabilities Using Bayesian Binning." *Proc. AAAI 2015*, 2901–2907.
- **About:** Defines ECE. It is the bin-weighted gap between mean predicted probability and observed frequency.
- **Used for:** ECE on held-out blobs (10 equal-count bins) and pixels (15 equal-width bins).
- **Generated:** `notebooks/wellsight_v2/s5_eval/_cv5_pr_calibration_pit_pad_9t.py`; `data/9t/results/operating_point/pr_ap_froc_calibration_summary_cv5_pit_pitsmrf_pad_9t.json`.
- **Source:** https://ojs.aaai.org/index.php/AAAI/article/download/9602/9461 — local copy `literature/papers/naeini_2015_bayesian_binning_ece.pdf`.

### Angelopoulos, Bates, Fisch, Lei & Schuster 2022 — conformal risk control
- **Citation:** Angelopoulos, A.N., Bates, S., Fisch, A., Lei, L., Schuster, T. (2022). "Conformal Risk Control." arXiv:2208.02814 (v4, 2025); *ICLR 2024*.
- **About:** Picks a cutoff on calibration data so that the expected value of a chosen loss stays below a target. The guarantee holds in finite samples.
- **Used for:** The recall-guarantee family in the Phase 3 sweep. The loss per calibration block is the share of its annotated features missed. The rule is the highest cut whose (n × mean loss + 1)/(n + 1) is ≤ 1 − ρ. Calibration blocks are the other four folds' held-out blocks. Held-out block-mean recall met the target to within 0.009.
- **Generated:** `docs/iterations/operating_point_policy_plan.md`; `notebooks/wellsight_v2/s5_eval/_operating_point_policy_sweep_pit_pad_9t.py`; `data/9t/results/operating_point/policy_sweep_cost_budget_conformal_fbeta_heldout_cv5_iou0p30_pit_pad_9t.csv`; `data/9t/results/operating_point/figures/policy_sweep_promise_check_conformal_cost_regret_budget_heldout_cv5_iou0p30_pit_pad_9t.png`; `docs/iterations/operating_point_policy_sweep_pit_pad_9t.md`.
- **Source:** https://arxiv.org/abs/2208.02814 — local copy `literature/papers/angelopoulos_2022_conformal_risk_control.pdf`.

### Elkan 2001 — the cost-sensitive decision threshold
- **Citation:** Elkan, C. (2001). "The Foundations of Cost-Sensitive Learning." *Proc. IJCAI 2001*, 973–978.
- **About:** With calibrated probabilities, the cost-minimising decision is to act when p ≥ C_FP / (C_FP + C_FN). The threshold follows from the costs alone, with no tuning.
- **Used for:** The cost-ratio family in the Phase 3 sweep. The rule keeps a candidate when its Platt-calibrated p ≥ 1/(1 + r), where r = C_FN/C_FP. It is checked by regret against the best cut in hindsight.
- **Generated:** `notebooks/wellsight_v2/s5_eval/_operating_point_policy_sweep_pit_pad_9t.py`; `data/9t/results/operating_point/policy_sweep_cost_budget_conformal_fbeta_heldout_cv5_iou0p30_pit_pad_9t.csv`; `docs/iterations/operating_point_policy_sweep_pit_pad_9t.md`.
- **Source:** https://cseweb.ucsd.edu/~elkan/rescale.pdf — local copy `literature/papers/elkan_2001_foundations_cost_sensitive_learning.pdf`.

### Small 2011 — radiometric terrain correction (gamma-0)
- **Citation:** Small, D. (2011). "Flattening Gamma: Radiometric Terrain Correction for SAR Imagery." *IEEE Transactions on Geoscience and Remote Sensing* 49(8), 3081–3093. doi:10.1109/TGRS.2011.2120616.
- **About:** Normalises SAR backscatter by the true illuminated area from a DEM, rather than by an ellipsoid. Slopes facing toward and away from the radar then become comparable.
- **Used for:** NISAR GCOV delivers RTC gamma-0 by this method. It is why pads on hillsides can be compared with their forest ring in the NISAR pad test. Backscatter is averaged in linear power before conversion to dB.
- **Generated:** `nisar/code/s5_eval/_nisar_gcov_pad_vs_forest_backscatter_9t.py`; `nisar/derived/9t/nisar_10m/nisar_gcov_hh_gamma0_db_20260120_9t_10m.tif`; `nisar/derived/9t/nisar_10m/nisar_gcov_hv_gamma0_db_20260120_9t_10m.tif`; `nisar/results/9t/`; `nisar/docs/iterations/nisar_gcov_pad_vs_forest_backscatter_9t.md`.
- **Also used for (2026-09-29):** illuminated-area weighting of backscatter in the SAR geometry simulator, `notebooks/wellsight_v2/s7_analysis/_build_sar_geometry_simulator_613590.py` -> `data/613590/results/sar_geometry/sar_geometry_simulator_layover_foreshortening_shadow_800m_613590_2m.html`.
- **Also used for (2026-10-09):** area-projection brightness of the lidar bare-earth radar simulation in NISAR Stage 0, `nisar/code/s5_eval/_nisar_lidar_sim_match_9t.py` -> `nisar/derived/9t/nisar_gslc_5m/nisar_lidar_sim_t{026,090,162}_9t.tif`, `nisar/results/9t/nisar_lidar_sim_match_shifts_9t.csv`, `nisar/results/9t/figures/nisar_lidar_sim_match_9t.png`; plan `nisar/docs/iterations/nisar_regeocode_plan_9t.md`.
- **Also used for (2026-10-10):** `layover_shadow` and `rtc_area_factor` in `nisar/code/s1_build/_nisar_geometry.py`, for the lidar-based NISAR re-placement.
- **Source:** https://doi.org/10.1109/TGRS.2011.2120616 — cite-only (paywalled IEEE).
- **Data note:** the GCOV granule's own metadata names its terrain model as the NISAR DEM v1.2 (doi:10.5067/NIDEM-1), built from Copernicus DEM GLO-30 2023_1 (doi:10.5270/ESA-c5d3d65). The Copernicus licence terms apply to any redistribution.

### NISAR DEM v1.2 — the GSLC's own heights
- **Citation:** Jet Propulsion Laboratory (2024). *Copernicus DEM for NISAR v1.2 (EPSG 4326).* NASA Alaska Satellite Facility DAAC. doi:10.5067/NIDEM-1. Built from Copernicus DEM GLO-30 COP-DEM_GLO-30-DGED/2023_1 (doi:10.5270/ESA-c5d3d65), converted from EGM2008 to the WGS84 ellipsoid.
- **About:** The global DEM that NISAR processing uses to place radar pixels and remove topographic phase.
- **Used for:** Check V1 of the NISAR re-placement. With NASA's exact heights, our copy of the GSLC can be compared with theirs like for like.
- **Generated:** `nisar/code/s1_build/_nisar_regeocode_lidar_9t.py`; `nisar/results/9t/nisar_regeocode_v1_checks_9t.csv`; `nisar/docs/iterations/nisar_regeocode_plan_9t.md`. Tile `nisar/derived/9t/nisar_dem/DEM_N41_00_W080_00_C01.tif` (gitignored, 43 MB).
- **Source:** https://nisar.asf.earthdatacloud.nasa.gov/NISAR/DEM/v1.2/EPSG4326/ (Earthdata login). Copernicus DEM licence terms apply to redistribution. `LICENSE.pdf` and `README.txt` are kept beside the tile.

### ISCE3 — InSAR Scientific Computing Environment (software)
- **Citation:** ISCE3 developers (2024). *ISCE3: InSAR Scientific Computing Environment, version 3.* Jet Propulsion Laboratory / California Institute of Technology. https://github.com/isce-framework/isce3
- **About:** The open-source processor behind NISAR's L1 and L2 products, including GSLC geocoding.
- **Used for:** ISCE3 does not run on Windows, so its conventions were rebuilt in numpy and confirmed against NASA's GSLC. They are zero-Doppler geometry from the orbit, Doppler deramp and reramp around sinc interpolation, the 6 x 6 spline that ISCE calls "biquintic", and range flattening. Each was settled by a measured comparison (plan doc, check V1), not taken from the code.
- **Generated:** `nisar/code/s1_build/_nisar_geometry.py`; `nisar/code/s1_build/_nisar_regeocode_lidar_9t.py`.
- **Source:** https://github.com/isce-framework/isce3 (cite-only, software).

### Richards 2009 — imaging radar geometry
- **Citation:** Richards, J. A. (2009). *Remote Sensing with Imaging Radar*. Springer, Berlin. doi:10.1007/978-3-642-02020-9.
- **About:** Textbook on SAR. Chapter 3 derives slant range and the relief distortions: foreshortening, layover and shadow.
- **Used for:** The layover (slope toward radar > θ), shadow (slope away > 90° − θ) and slant-range mapping rules in the SAR geometry simulator.
- **Generated:** `notebooks/wellsight_v2/s7_analysis/_build_sar_geometry_simulator_613590.py`; `data/613590/results/sar_geometry/sar_geometry_simulator_layover_foreshortening_shadow_800m_613590_2m.html`.
- **Source:** https://doi.org/10.1007/978-3-642-02020-9 — cite-only (paywalled book).

### Beucher & Meyer 1993 — marker-controlled watershed
- **Citation:** Beucher, S., & Meyer, F. (1993). "The morphological approach to segmentation: the watershed transformation." In E. R. Dougherty (Ed.), *Mathematical Morphology in Image Processing* (pp. 433–481). Marcel Dekker, New York.
- **About:** Segmentation by flooding a gradient image from chosen markers. Regions grow only from the markers, and boundaries form where floods from different markers meet.
- **Used for:** Road driving-surface polygons in 9t. The road markers are the centrelines and the background markers are the 6 m ring plus slopes over 25°. The flooded image is the change of slope.
- **Generated:** `notebooks/wellsight_v2/s2_labels/_road_driving_surface_watershed_9t.py`; `data/9t/results/road/driving_surface/road_driving_surface_watershed_bg6m_slope25deg_full_9t_05.gpkg`; `data/9t/derived/05/road_driving_surface_watershed_bg6m_slope25deg_full_9t_05_mask.tif`; `docs/iterations/road_driving_surface_watershed_9t.md`.
- **Source:** cite-only (book chapter, not open access).

### Vincent & Soille 1991 — watershed by immersion
- **Citation:** Vincent, L., & Soille, P. (1991). "Watersheds in digital spaces: an efficient algorithm based on immersion simulations." *IEEE Transactions on Pattern Analysis and Machine Intelligence* 13(6), 583–598. doi:10.1109/34.87344.
- **About:** The priority-queue flooding algorithm behind most watershed implementations, including `skimage.segmentation.watershed`.
- **Used for:** The flooding step of the road driving-surface segmentation above.
- **Generated:** same files as Beucher & Meyer 1993 above.
- **Source:** https://doi.org/10.1109/34.87344 — cite-only (paywalled IEEE).

### Touzi et al. 1999 — coherence estimation and its bias
- **Citation:** Touzi, R., Lopes, A., Bruniquel, J., & Vachon, P. W. (1999). "Coherence estimation for SAR imagery." *IEEE Transactions on Geoscience and Remote Sensing* 37(1), 135–149. doi:10.1109/36.739146.
- **About:** The sample coherence estimator over a moving window, and its upward bias when the number of looks is small and true coherence is low.
- **Used for:** Coherence at well pits from NISAR GSLC pairs over 9t, with a 3 x 3 (9-look) window. The bias is why pits are compared with rings and same-shape decoys under the same window, not read as absolute values.
- **Generated:** `nisar/code/s5_eval/_nisar_gslc_interferogram_pits_9t.py`; `nisar/results/9t/nisar_gslc_interferogram_pits_vs_decoys_win3_9t_5m_summary.json`; `nisar/derived/9t/nisar_gslc_5m/nisar_interferogram_coherence_hh_win3_t090A_20260912_20260924_9t_5m.tif`; `nisar/docs/iterations/nisar_gslc_interferogram_pits_9t.md`.
- **Source:** https://doi.org/10.1109/36.739146 — cite-only (paywalled IEEE).

### Zebker & Villasenor 1992 — decorrelation in interferometric radar echoes
- **Citation:** Zebker, H. A., & Villasenor, J. (1992). "Decorrelation in interferometric radar echoes." *IEEE Transactions on Geoscience and Remote Sensing* 30(5), 950–959. doi:10.1109/36.175330.
- **About:** Sources of interferometric decorrelation: baseline, temporal change, and volume scattering in vegetation.
- **Used for:** Reading the seasonal coherence over 9t (0.68 in a September pair, 0.35 in mid-winter) and the expectation that canopy and snow lower coherence.
- **Generated:** same files as Touzi et al. 1999 above.
- **Source:** https://doi.org/10.1109/36.175330 — cite-only (paywalled IEEE).

### Ferretti, Prati & Rocca 2001 — permanent scatterers
- **Citation:** Ferretti, A., Prati, C., & Rocca, F. (2001). "Permanent scatterers in SAR interferometry." *IEEE Transactions on Geoscience and Remote Sensing* 39(1), 8–20. doi:10.1109/36.898661.
- **About:** Points that keep a stable echo over a long SAR stack. They are picked by the amplitude dispersion index D_A = std / mean of amplitude, with D_A < 0.25.
- **Used for:** The steel test at DEP wells in 9t. A steady bright target is D_A < 0.25 and at least 6 dB above its surroundings.
- **Scope of the citation (2026-11-23):** only the D_A < 0.25 cutoff comes from this paper. The brightness cutoff (3 robust SD of brightness above the 250 m median, per track; was a fixed 6 dB) and the 6 m hit radius (pixel half-diagonal 3.5 m plus 2.5 m placement; was 15 m) are our own, set in `nisar/code/s5_eval/_nisar_steel_9t.py`.
- **Generated:** `nisar/code/s5_eval/_nisar_steel_9t.py`; `nisar/docs/iterations/nisar_wells_steel_pads_slopes_9t.md`; `nisar/results/9t/nisar_steel_summary_9t.json`.
- **Also used (2026-11-13):** D_A < 0.25 steadiness test in the Sentinel-1 small-metal CFAR experiment. Generated `nisar/sentinel1/code/_s1_metal_cfar_9t.py`; `nisar/sentinel1/docs/s1_metal_cfar_9t.md`; `nisar/sentinel1/results/9t/s1_metal_cfar_summary_fullyear_9t613590.json`.
- **Source:** https://doi.org/10.1109/36.898661 — local copy `literature/papers/ferretti2001.pdf` (added by the user 2026-11-24). Relevant part: Sec. III-C "PS Candidates Selection", pp. 11–12, Eqs. 14–16, Fig. 1; Ancona test p. 13, Fig. 4 (34 ERS images, ~500 candidates).

### Berardino et al. 2002 — small-baseline InSAR time series
- **Citation:** Berardino, P., Fornaro, G., Lanari, R., & Sansosti, E. (2002). "A new algorithm for surface deformation monitoring based on small baseline differential SAR interferograms." *IEEE Transactions on Geoscience and Remote Sensing* 40(11), 2375–2383. doi:10.1109/TGRS.2002.803792.
- **About:** Ground displacement time series from many short-baseline, multilooked interferograms.
- **Used for:** The summer slope-motion stack in 9t, a simple chain version: consecutive 12–24 day pairs, 25 m multilook, cumulative phase.
- **Generated:** `nisar/code/s5_eval/_nisar_slope_motion_9t.py`; `nisar/docs/iterations/nisar_wells_steel_pads_slopes_9t.md`; `nisar/results/9t/nisar_slope_motion_summary_9t.json`.
- **Source:** https://doi.org/10.1109/TGRS.2002.803792 — cite-only (paywalled IEEE).

### De Zan et al. 2014 — soil moisture and interferometric phase
- **Citation:** De Zan, F., Parizzi, A., Prats-Iraola, P., & López-Dekker, P. (2014). "A SAR interferometric model for soil moisture." *IEEE Transactions on Geoscience and Remote Sensing* 52(1), 418–425. doi:10.1109/TGRS.2013.2241069.
- **About:** A change in soil moisture shifts the interferometric phase, not only the coherence. The shift can look like millimetres of motion.
- **Used for:** Reading the summer slope signal in 9t. East- and west-facing steep slopes move in opposite directions, against downslope creep. A moisture phase is one likely cause.
- **Generated:** same files as Berardino et al. 2002 above.
- **Source:** https://doi.org/10.1109/TGRS.2013.2241069 — cite-only (paywalled IEEE).

### Fattahi, Agram & Simons 2017 — lining up a SAR stack from a network of date pairs
- **Citation:** Fattahi, H., Agram, P., & Simons, M. (2017). "A Network-Based Enhanced Spectral Diversity Approach for TOPS Time-Series Analysis." *IEEE Transactions on Geoscience and Remote Sensing* 55(2), 777–786. doi:10.1109/TGRS.2016.2614925.
- **About:** Every date of a Sentinel-1 TOPS stack must be co-registered very precisely along track. The paper measures the misregistration on many date pairs, not against one reference date, and solves for one offset per date by least squares. The network beats temporal decorrelation.
- **Used for:** Lining up the NISAR dates of each 9t track. NASA's beta and provisional granules sit 3.2 m apart in slant range, and track 026 dates jump metres along track. Every pair of dates is registered by sub-pixel phase correlation of the amplitude. One slant-range and azimuth offset per date is solved by least squares, with the provisional dates' mean held at zero. Lining up raised track 026 12-day coherence from 0.31 to 0.52.
- **Generated:** `nisar/code/s1_build/_nisar_geometry.py` (`network_offsets`); `nisar/code/s1_build/_nisar_regeocode_lidar_9t.py` (`--estimate-offsets`, `--write --coreg`); `nisar/results/9t/nisar_slc_date_offsets_9t.csv`; `nisar/results/9t/nisar_slc_pair_coherence_9t.csv`; `nisar/docs/iterations/nisar_regeocode_plan_9t.md`.
- **Source:** https://doi.org/10.1109/TGRS.2016.2614925. Local copy: `literature/papers/fattahi_2017_network_esd_tops_coregistration.pdf`, the author copy from https://web.gps.caltech.edu/~simons/publications/pdfs/Fattahi_2016.pdf.

### NGS and EPSG — NAD83(2011) to ITRF2014, and GEOID12B
- **Citation:** IOGP EPSG Geodetic Parameter Dataset, transformation EPSG:8970 "ITRF2014 to NAD83(2011) (1)", a time-dependent coordinate frame rotation with reference epoch 2010.0, built by NOAA NGS and NRCan. Applied through PROJ 9.5. NOAA National Geodetic Survey (2014). *GEOID12B.* https://geodesy.noaa.gov/GEOID/GEOID12B/, read as the PROJ grid `us_noaa_g2012bu0.tif`.
- **About:** The 14-parameter link between the North American datum and the global frame, and the hybrid geoid that turns NAVD88 heights into NAD83(2011) ellipsoid heights.
- **Used for:** (1) 2026-10-12: lidar bare-earth heights (NAVD88, NAD83(2011)) turned into the WGS84 ellipsoid heights the NISAR geometry needs, with ITRF2014 standing in for WGS84. PROJ's own NAD83(2011) to "WGS 84" route is a null transform. (2) 2026-10-13: the lidar simulation grid (NAD83(2011)) sits 0.80 m east and 1.01 m south of the radar grid on 9t at epoch 2026.39. Check V3 now removes that offset.
- **Generated:** `nisar/code/s1_build/_nisar_regeocode_lidar_9t.py` (`lidar_heights`); `nisar/code/s5_eval/_nisar_lidar_sim_match_9t.py` (`datum_offset`); `nisar/derived/9t/nisar_slc_lidar_5m/`; `nisar/results/9t/nisar_lidar_sim_match_summary*_9t.json`; `nisar/docs/iterations/nisar_regeocode_plan_9t.md`.
- **Source:** EPSG registry https://epsg.org/transformation_8970/ and https://geodesy.noaa.gov/GEOID/GEOID12B/ — data and standards, no PDF.

### Cloude & Pottier 1997 — entropy / alpha decomposition
- **Citation:** Cloude, S. R., & Pottier, E. (1997). "An entropy based classification scheme for land applications of polarimetric SAR." *IEEE Transactions on Geoscience and Remote Sensing* 35(1), 68-78. doi:10.1109/36.551935.
- **About:** Eigen-decomposition of the polarimetric covariance into entropy, alpha and anisotropy.
- **Used for:** 2026-10-26: entropy, alpha and degree-of-polarisation bands from the 2 x 2 HH/HV covariance.
- **Generated:** `nisar/code/s5_eval/_nisar_feat_dualpol_9t.py`; `nisar/derived/9t/nisar_features_5m/nisar_feat_dualpol_9t_5m.tif`.
- **Source:** cite-only, https://doi.org/10.1109/36.551935

### Kim & van Zyl 2009 — radar vegetation index
- **Citation:** Kim, Y., & van Zyl, J. (2009). "A time-series approach to estimate soil moisture using polarimetric radar data." *IEEE Transactions on Geoscience and Remote Sensing* 47(8), 2519-2527. doi:10.1109/TGRS.2009.2014944.
- **About:** Defines the radar vegetation index (RVI) as a volume-scattering measure.
- **Used for:** 2026-10-26: RVI and the dual-pol RVI form in the dualpol product.
- **Generated:** same files as Cloude & Pottier 1997 above.
- **Source:** cite-only, https://doi.org/10.1109/TGRS.2009.2014944

### Touzi, Lopes & Vachon 1988 — ratio-of-averages edge detector
- **Citation:** Touzi, R., Lopes, A., & Vachon, P. W. (1988). "Edge detection in SAR images using a constant false alarm rate ratio of averages." *IEEE Transactions on Geoscience and Remote Sensing* 26(6), 764-773. doi:10.1109/36.7708.
- **About:** Ratio of local means across a half-window pair as a speckle-robust edge strength.
- **Used for:** 2026-10-26: `roa_edge` band in the texture product.
- **Generated:** `nisar/code/s5_eval/_nisar_feat_texture_9t.py`; `nisar/derived/9t/nisar_features_5m/nisar_feat_texture_9t_5m.tif`.
- **Source:** cite-only, https://doi.org/10.1109/36.7708

### Daly et al. 2008 — PRISM climate data
- **Citation:** Daly, C., Halbleib, M., Smith, J. I., Gibson, W. P., Doggett, M. K., Taylor, G. H., Curtis, J., & Pasteris, P. P. (2008). "Physiographically sensitive mapping of climatological temperature and precipitation across the conterminous United States." *International Journal of Climatology* 28(15), 2031-2064. doi:10.1002/joc.1688. Data: PRISM Climate Group, Oregon State University, https://prism.oregonstate.edu.
- **About:** Method behind the 4 km PRISM daily rain and temperature grids.
- **Used for:** 2026-10-26: daily rain and min/max temperature at the 9t centre for the rain and freeze product.
- **Generated:** `notebooks/wellsight_v2/s5_eval/_weather_prism_daily_9t.py`; `data/9t/derived/weather/weather_prism_daily_9t.csv`; `nisar/derived/9t/nisar_features_5m/nisar_feat_rainfreeze_9t_5m.tif`.
- **Source:** cite-only, https://doi.org/10.1002/joc.1688 and https://services.nacse.org/prism/data/get/us/4km/

### Kohler & Linsley 1951 — antecedent precipitation index
- **Citation:** Kohler, M. A., & Linsley, R. K. (1951). "Predicting the runoff from storm rainfall." U.S. Weather Bureau Research Paper 34.
- **About:** Soil-wetness proxy from decayed prior rainfall.
- **Used for:** 2026-10-26: the 10-day, 0.85-decay API that each NISAR date is regressed on.
- **Generated:** `nisar/code/s5_eval/_nisar_feat_rain_freeze_9t.py`.
- **Source:** cite-only.

### Zebker & Villasenor 1992 — decorrelation in interferometric radar
- **Citation:** Zebker, H. A., & Villasenor, J. (1992). "Decorrelation in interferometric radar echoes." *IEEE Transactions on Geoscience and Remote Sensing* 30(5), 950-959. doi:10.1109/36.175330.
- **About:** Spatial-baseline and temporal decorrelation of repeat-pass InSAR.
- **Used for:** 2026-10-26: coherence regressed on gap and |kz|, and phase regressed on kz for the height residual.
- **Generated:** `nisar/code/s5_eval/_nisar_feat_height_resid_9t.py`; `nisar/derived/9t/nisar_features_5m/nisar_feat_heightresid_9t_5m.tif`.
- **Source:** cite-only, https://doi.org/10.1109/36.175330

### Dewitz 2021 — NLCD 2019 land cover products
- **Citation:** Dewitz, J. (2021). National Land Cover Database (NLCD) 2019 Products (ver. 2.0, June 2021). U.S. Geological Survey data release. doi:10.5066/P9KZCM54.
- **About:** 30 m land cover for the conterminous US, 2001 to 2019, one consistent legend and method across years.
- **Used for:** 2026-11-03: 2006 and 2019 land cover under the lidar change field, so a class change between the two lidar years is not a map-version change.
- **Generated:** `notebooks/wellsight_v2/s1_build/_fetch_nlcd_9t.py`; `data/9t/derived/landcover/nlcd_2006_landcover_9t.tif`, `nlcd_2019_landcover_9t.tif`; `notebooks/wellsight_v2/s7_analysis/_change_landcover_9t.py`.
- **Source:** cite-only (public domain), https://www.mrlc.gov/data

### NETL — Oil Creek orphan well page
- **Citation:** National Energy Technology Laboratory. Orphan well work at Oil Creek (page). https://netl.doe.gov/node/9506. Read 2026-11-04.
- **About:** Reports that 63 potential well sites were located on two hillsides using lidar, and that magnetic surveys need intact metal casing.
- **Used for:** 2026-11-04: corrected "63 wells" to potential sites, and added era and casing strata to the magnetometry and field plans.
- **Generated:** `expansions/4_modalities/4_7_drone_lidar/docs/plan_mod_drone_lidar.md`; `expansions/4_modalities/4_1_magnetometry/docs/plan_mod_magnetometry.md`; `docs/plans/protocol_gates_and_metrics.md`.
- **Source:** cite-only (web page). Snapshot to be saved to `literature/papers/` (manifest D3).

### Kang et al. 2014 — methane from abandoned Pennsylvania wells
- **Citation:** Kang, M., et al. (2014). Direct measurements of methane emissions from abandoned oil and gas wells in Pennsylvania. *PNAS* 111(51).
- **About:** 19 wells, 42 measurements, mean about 0.27 kg per day per well, 3 of 19 high emitters (checked at the Princeton record 2026-11-04, paper not read).
- **Used for:** 2026-11-04: scale check for satellite methane detection (plan 4.4).
- **Generated:** `expansions/4_modalities/4_4_methane_plumes/docs/plan_mod_methane_plumes.md`; `docs/plans/protocol_gates_and_metrics.md`.
- **Source:** to download (manifest D3). https://collaborate.princeton.edu/en/publications/direct-measurements-of-methane-emissions-from-abandoned-oil-and-g/

### Hammack et al. 2023 — aeromagnetic surveys for undocumented orphaned wells
- **Citation:** Hammack, R., Veloski, G., Sams, J., and Kohnke, A. (2023). Aeromagnetic surveys for the location of undocumented orphaned wells. *The Leading Edge* 42(12).
- **About:** Reported by an adversarial review to find that magnetic surveys in forested Pennsylvania missed many 1860 to 1880 wells with wooden casing. **Not read.**
- **Used for:** 2026-11-04: era strata in the magnetometry and field plans, cited as reported.
- **Generated:** `expansions/4_modalities/4_1_magnetometry/docs/plan_mod_magnetometry.md`; `docs/plans/protocol_gates_and_metrics.md`.
- **Source:** cite-only until read (manifest D3).

### Merrill et al. — United States Documented Orphaned Well Database
- **Citation:** Grove, C. A., and Merrill, M. (2022). United States Documented Unplugged Orphaned Oil and Gas Well Dataset. U.S. Geological Survey data release. doi:10.5066/P91PJETI. Update 2026 (Merrill, Varela, Gianoutsos), doi:10.5066/P13FHBYG.
- **About:** State-reported unplugged orphaned wells with coordinates. 117,672 wells in 27 states (2022). 130,121 wells in 28 states (2026). CC0.
- **Used for:** 2026-11-04: ranked counties by documented orphan wells and density to choose areas for the lidar download list.
- **Generated:** `data/_source/reference/wells_us_orphan_2022/area_orphan_counts_by_county_us.csv`; `docs/plans/download_list_areas_and_lidar.md`.
- **Source:** cite-only (public domain), https://doi.org/10.5066/P91PJETI. 2026 CSV needs a manual download.

### Carbon Mapper — Tanager methane performance specifications
- **Citation:** Carbon Mapper. Tanager methane performance specifications. https://carbonmapper.org/articles/tanager-methane-performance-specifications (checked 2026-11-04).
- **About:** 90% probability of detection at 90 to 180 kg per hour under 3 m/s wind, 35 degree solar zenith, 25% albedo and 30 m GSD. The range varies with imaging mode.
- **Used for:** 2026-11-04: closing routine satellite screening of individual small wells (plan 4.4) against Kang et al. 2014 emission rates.
- **Generated:** `docs/plans/protocol_gates_and_metrics.md` section 9.
- **Source:** cite-only web page.

## Expansion build, 2026-11-05 (methods relied on by the parallel build of all 37 expansions)

All entries below are **cite-only**. No paper was read or downloaded during the build. PDFs are still to be fetched where open access. Each "Generated" path is the code that uses the method.

### Hanley and McNeil 1982 — AUC standard error
- **Citation:** Hanley, J. A., and McNeil, B. J. (1982). The meaning and use of the area under a receiver operating characteristic (ROC) curve. *Radiology* 143(1), 29–36.
- **Used for:** 4.3 V0 sample-size check (SE of AUC with 40 per class).
- **Generated:** `expansions/4_modalities/4_3_vegetation_stress/src/_vegstress_label_audit_9t.py`.

### Chapman 1951 — capture-recapture estimator
- **Citation:** Chapman, D. G. (1951). Some properties of the hypergeometric distribution with applications to zoological sample censuses. *Univ. Calif. Publ. Stat.* 1, 131–160.
- **Used for:** 5.4 capture-recapture diagnostic (not a bound).
- **Generated:** `expansions/5_tasks/5_4_undocumented_density/src/_density_capture_recapture_9t.py`.

### Klein and Moeschberger 2003 — interval-censored survival
- **Citation:** Klein, J. P., and Moeschberger, M. L. (2003). *Survival Analysis*, 2nd ed., Springer, chapter 3.
- **Used for:** 5.2 interval-censored log-normal AFT likelihood for well era.
- **Generated:** `expansions/5_tasks/5_2_era_classification/src/_era_core_tools.py`.

### Woebbecke et al. 1995 — excess green index
- **Citation:** Woebbecke, D. M., Meyer, G. E., Von Bargen, K., and Mortensen, D. A. (1995). Color indices for weed identification under various soil, residue, and lighting conditions. *Trans. ASAE* 38(1), 259–269.
- **Used for:** 4.8 visible-ground fraction in leaf-off chips.
- **Generated:** `expansions/4_modalities/4_8_leafoff_optical/src/_leafoff_chip_status_9t.py`.

### Cloude and Pottier 1997 — H/alpha decomposition
- **Citation:** Cloude, S. R., and Pottier, E. (1997). An entropy based classification scheme for land applications of polarimetric SAR. *IEEE TGRS* 35(1), 68–78.
- **Used for:** 4.9 polarimetric features.
- **Generated:** `expansions/4_modalities/4_9_more_radar/src/_sar_new_features_9t.py`.

### Haralick et al. 1973 — GLCM texture
- **Citation:** Haralick, R. M., Shanmugam, K., and Dinstein, I. (1973). Textural features for image classification. *IEEE Trans. SMC* 3(6), 610–621.
- **Used for:** 4.9 texture features.
- **Generated:** `expansions/4_modalities/4_9_more_radar/src/_sar_new_features_9t.py`.

### Oliver and Quegan 1998 — speckle statistics
- **Citation:** Oliver, C., and Quegan, S. (1998). *Understanding Synthetic Aperture Radar Images*. Artech House.
- **Used for:** 4.9 trigamma spread of speckle in dB for the power baseline.
- **Generated:** `expansions/4_modalities/4_9_more_radar/src/_sar_power_baseline_9t.py`.

### Holm 1979 — step-down multiple testing
- **Citation:** Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scand. J. Stat.* 6(2), 65–70.
- **Used for:** 4.9 adjustment across radar arms.
- **Generated:** `expansions/4_modalities/4_9_more_radar/src/_sar_new_score_9t.py`.

### Tobler 1993 — hiking function
- **Citation:** Tobler, W. (1993). Three presentations on geographical analysis and modeling. NCGIA Technical Report 93-1.
- **Used for:** 6.6 walk-time cost surface.
- **Generated:** `expansions/6_adjacent/6_6_sar_viewshed/src/_sar_viewshed_tool.py`.

### 40 CFR 146.84 — Class VI area of review
- **Citation:** U.S. Code of Federal Regulations, 40 CFR 146.84, Area of review and corrective action.
- **Used for:** 6.1 screening framing (screening only, not an area-of-review determination).
- **Generated:** `expansions/6_adjacent/6_1_co2_geothermal/src/_co2_screen_lib.py`.

### He et al. 2022 — masked autoencoders
- **Citation:** He, K., Chen, X., Xie, S., Li, Y., Dollár, P., and Girshick, R. (2022). Masked autoencoders are scalable vision learners. *CVPR 2022*, 16000–16009.
- **Used for:** 7.1 masked-reconstruction pretraining arm.
- **Generated:** `expansions/7_scale/7_1_pretraining/src/_ssl_pretrain_objectives_us.py`.

### van den Oord et al. 2018 — InfoNCE
- **Citation:** van den Oord, A., Li, Y., and Vinyals, O. (2018). Representation learning with contrastive predictive coding. arXiv:1807.03748.
- **Used for:** 7.1 cross-channel contrastive arm.
- **Generated:** `expansions/7_scale/7_1_pretraining/src/_ssl_pretrain_objectives_us.py`.

### Chen et al. 2020 — SimCLR
- **Citation:** Chen, T., Kornblith, S., Norouzi, M., and Hinton, G. (2020). A simple framework for contrastive learning of visual representations. *ICML 2020*.
- **Used for:** 7.1 contrastive augmentation design.
- **Generated:** `expansions/7_scale/7_1_pretraining/src/_ssl_pretrain_objectives_us.py`.

### Settles 2009 — active learning survey
- **Citation:** Settles, B. (2009). Active learning literature survey. Computer Sciences Technical Report 1648, University of Wisconsin–Madison.
- **Used for:** 7.2 uncertainty and diversity policies.
- **Generated:** `expansions/7_scale/7_2_active_learning/src/_al_policies_select_9t.py`.

### Horvitz and Thompson 1952 — unequal-probability estimation
- **Citation:** Horvitz, D. G., and Thompson, D. J. (1952). A generalization of sampling without replacement from a finite universe. *JASA* 47(260), 663–685.
- **Used for:** 7.2 discovery yield and 7.5 weighted field bounds.
- **Generated:** `expansions/7_scale/7_2_active_learning/src/_al_curve_score_9t.py`; `expansions/7_scale/7_5_field_campaign/src/_field_analysis_bounds.py`.

### Kish 1965 — effective sample size
- **Citation:** Kish, L. (1965). *Survey Sampling*. Wiley.
- **Used for:** 7.5 effective n for weighted Clopper-Pearson intervals.
- **Generated:** `expansions/7_scale/7_5_field_campaign/src/_field_analysis_bounds.py`.

### Clopper and Pearson 1934; Newcombe 1998 — exact and difference intervals
- **Citation:** Clopper, C. J., and Pearson, E. S. (1934). The use of confidence or fiducial limits illustrated in the case of the binomial. *Biometrika* 26(4), 404–413. Newcombe, R. G. (1998). Interval estimation for the difference between independent proportions. *Stat. Med.* 17(8), 873–890.
- **Used for:** shared toolkit intervals.
- **Generated:** `expansions/_shared/src/expkit.py`.

### Zadrozny and Elkan 2002 — isotonic calibration
- **Citation:** Zadrozny, B., and Elkan, C. (2002). Transforming classifier scores into accurate multiclass probability estimates. *KDD 2002*.
- **Used for:** 7.4 trust calibration.
- **Generated:** `expansions/7_scale/7_4_agency_tooling/src/_agency_trust_calibrate.py`.

### Gebru et al. 2021 — datasheets for datasets
- **Citation:** Gebru, T., et al. (2021). Datasheets for datasets. *Commun. ACM* 64(12), 86–92.
- **Used for:** 7.3 benchmark datasheet.
- **Generated:** `expansions/7_scale/7_3_benchmark/src/_bench_card_datasheet_9t.py`.

Kang et al. 2014 (above) is now also used by `expansions/4_modalities/4_4_methane_plumes/src/_methane_gate_limit_pa.py` (M0 gate). Hammack et al. 2023 remains not read.

### Poster design evidence (AGU poster layout, 2026-11-08) — cite-only
- **Citations:** Silver, et al. (2025). #BetterPoster vs traditional poster, randomized trial. *PRiMER* (STFM), https://journals.stfm.org/primer/2025/silver-2024-0141/. Oronje, B., Morrison, M., et al. (2022). A step in the right direction: billboard-style posters preferred overall at two conferences, but should include more methods and limitations. *Qeios* P7N5BO. Bentsen, and Ostergaard (2025). What makes a good poster? Evaluating BetterPoster and classic formats. *J. Cancer Educ.*, https://link.springer.com/article/10.1007/s13187-025-02622-1. Ilic, D., and Rowe, N. (2013). What is the evidence that poster presentations are effective in promoting knowledge transfer? *Health Info. Libr. J.* 30(1), 4–12. Erren, T. C., and Bourne, P. E. (2007). Ten simple rules for a good poster presentation. *PLoS Comput. Biol.* 3(5), e102.
- **About:** controlled and field tests of poster formats, plus a review and a rules paper.
- **Used for:** main-finding sentence in large type, statement headings, figure-led sections, methods kept visible, about 500 words.
- **Generated:** `agu_poster/_make_agu_poster.py`, `agu_poster/agu_poster_wireframe_44in.pptx`, `agu_poster/agu_poster_mockup_44in.pptx`.

## Prior work on finding wells (added 2026-11-09)

### Ramachandran et al. 2024 — well pads from satellite imagery (Permian and Denver basins)
- **Citation:** Ramachandran, N., Irvin, J., Omara, M., Gautam, R., Meisenhelder, K., Rostami, E., Sheng, H., Ng, A. Y., and Jackson, R. B. (2024). Deep learning for detecting and characterizing oil and gas well pads in satellite imagery. *Nature Communications* 15, 7036. https://doi.org/10.1038/s41467-024-50334-9
- **About:** RetinaNet detector plus EfficientNet-B3 verifier on Google Earth imagery. Test set precision 0.955, recall 0.904 (Permian and Denver). Deployed over both basins, 194,973 Permian pad detections. Maps oil and gas well pads in general, not orphan wells. Out of region, the Appalachian basin fell to precision 0.647, recall 0.552, because pads there are small and under trees.
- **Used for:** the optical comparison (Permian check, about 35% of Texas RRC orphans within 100 m of a pad detection), the paper drafts, and the AGU poster introduction (why lidar in forested Appalachia).
- **Generated:** `docs/publication/WellSight_Paper.md`; `docs/articles/ramachandran_explained.md`; `docs/iterations/expansion_options_methods.md`; `agu_poster/_make_agu_poster.py`.
- **Source:** `literature/papers/ramachandran_2024_well_pads_satellite_dl.pdf` (open access, downloaded 2026-11-09).

### Saint-Vincent et al. 2021 — Oil Creek State Park, historic records plus lidar
- **Citation:** Saint-Vincent, P. M. B., Sams, J. I., Mundia-Howe, M., Reeder, M. D., Veloski, G. A., and Pekney, N. J. (2021). Historic and modern approaches for discovery of abandoned wells for methane emissions mitigation in Oil Creek State Park, Pennsylvania. *Journal of Environmental Management* 280, 111856.
- **About:** NETL study combining old records, topographic maps, air photos and lidar to find abandoned wells at Oil Creek. The closest prior lidar work in our region, at a much smaller scale and by manual interpretation.
- **Used for:** prior-work framing in the paper drafts and the AGU poster.
- **Generated:** `docs/articles/abandoned_well_pit_research.md`; `agu_poster/_make_agu_poster.py`.
- **Source:** `data/_source/reference/literature/saint_vincent_2021_oil_creek_state_park.pdf` (accepted manuscript).

### Sams, Mundia-Howe, Veloski and Hammack — Pioneer Run drone lidar (NETL conference poster)
- **Citation:** Sams, J. I., Mundia-Howe, M., Veloski, G. A., and Hammack, R. W. LiDAR mapping of 1860s' oil fields along Pioneer Run, Oil Creek State Park, Titusville, Pennsylvania. NETL conference poster. OSTI 1569995, https://www.osti.gov/biblio/1569995. Year not printed on the poster; the drone survey was flown May 2017.
- **About:** Drone lidar over America's oldest oil field. Hillshade shows the 1860s drill pads, foundations and access trails under mature forest. An open well bore was found in the field from a lidar depression. Matched against John Mather's 1865 photographs.
- **Used for:** the direct precedent for reading pits, pads and roads from lidar under canopy; AGU poster prior work. Repo filename says saint_vincent_2019, but Saint-Vincent is not an author.
- **Generated:** `agu_poster/_make_agu_poster.py`.
- **Source:** `data/_source/reference/literature/saint_vincent_2019_pioneer_run_lidar_conference.pdf`.

### Reeder, Sams, Gorantla and Pekney — NETL procedure for locating wells
- **Citation:** Reeder, M. D., Sams, J. I., Gorantla, R., and Pekney, N. J. Procedure for locating oil and gas wells in the Appalachian Basin. NETL manuscript (year from the repo filename, 2023, not verified).
- **About:** NETL workflow. Compile well databases, historical topographic maps, air photos and lidar (1 m cells) in GIS, then aeromagnetic survey, then field checks.
- **Used for:** background on manual practice.
- **Generated:** none yet.
- **Source:** `data/_source/reference/literature/netl_2023_reeder_procedure_locating_wells.pdf`.

### Gorantla, Sams, Reeder and Pekney — state lidar for orphaned wells (AGU poster)
- **Citation:** Gorantla, V. R., Sams, J., Reeder, M., and Pekney, N. Extended Application of State LiDAR Datasets in Locating Orphaned Wells in the Appalachian Region. AGU poster (year from the repo filename, 2024, not verified).
- **About:** NETL ArcGIS workflow turning state lidar into DEMs and hillshades to trace trails and access roads to well sites, applied in PA, NY, KY, WV and OH. Manual interpretation.
- **Used for:** prior work at state scale.
- **Generated:** none yet.
- **Source:** `data/_source/reference/literature/netl_2024_gorantla_state_lidar_orphan_wells_agu.pdf`.

### Saint-Vincent et al. 2020 — database records and aeromagnetic surveys
- **Citation:** Saint-Vincent, P. M. B., Sams, J. I., Hammack, R. W., Veloski, G. A., and Pekney, N. J. (2020). Identifying abandoned well sites using database records and aeromagnetic surveys (venue not verified; manuscript dated 2020-04-28).
- **About:** Combining well records with aeromagnetic surveys to locate abandoned wells.
- **Used for:** background for the magnetometry expansion.
- **Generated:** none yet.
- **Source:** `data/_source/reference/literature/saint_vincent_2020_database_aeromagnetic.pdf`.

## Related work on finding wells (added 2026-11-11)

Gathered as background reading on the same subject. None of these drove a design decision yet. PDFs are in `data/_source/reference/related_work/` (git-ignored), indexed in its `README.md`.

### Ciulla et al. 2024 — undocumented wells from historical topographic maps
- **Citation:** Ciulla, F., Santos, A., Jordan, P., et al. (2024). A deep learning based framework to identify undocumented orphaned oil and gas wells from historical maps: a case study for California and Oklahoma. *Environmental Science & Technology* 58(50). https://doi.org/10.1021/acs.est.4c04413
- **About:** U-Net detects well symbols on georeferenced USGS topo maps. Symbols over 100 m from any documented well are flagged. 1,301 candidates in Kern, Los Angeles, Osage and Oklahoma counties, checked with imagery and magnetics.
- **Used for:** related work. Overlaps expansion 4.6 (historic maps).
- **Generated:** none yet.
- **Source:** `data/_source/reference/related_work/ciulla_2024_undocumented_wells_historic_maps.pdf` (CC BY).

### Seth, Lin et al. 2024 — Alberta Wells Dataset
- **Citation:** Seth, P., Lin, M., Yaw, B. D., Boutot, J., Kang, M., and Rolnick, D. (2024). Alberta Wells Dataset: pinpointing oil and gas wells from satellite imagery. arXiv:2410.09032.
- **About:** Benchmark of abandoned, suspended and active wells in medium-resolution satellite imagery, with detection and segmentation baselines.
- **Used for:** related work. Overlaps expansion 7.3 (benchmark).
- **Generated:** none yet.
- **Source:** `data/_source/reference/related_work/seth_2024_alberta_wells_dataset.pdf`.

### Wang et al. 2026 — theory-guided model for drone magnetic surveys
- **Citation:** Wang, J., Chou, C., Biraud, S., et al. (2026). Improving UAV magnetic surveys with a theory-guided empirical model for locating and characterizing undocumented orphaned oil and gas wells. *Environmental Science & Technology*. https://doi.org/10.1021/acs.est.6c02007
- **About:** Model of the steel-casing magnetic anomaly to pick wells from drone surveys. Applied at Hillman State Park, Pennsylvania.
- **Used for:** related work. Overlaps expansion 4.1 (magnetometry).
- **Generated:** none yet.
- **Source:** `data/_source/reference/related_work/wang_2026_uav_magnetic_survey_wells.pdf` (CC BY-NC-ND).

### Hammack, Veloski, Hodges and White 2016 — NETL methods for finding legacy wells
- **Citation:** Hammack, R. W., Veloski, G. A., Hodges, D. G., and White, C. M. (2016). *Methods for Finding Legacy Wells in Large Areas.* NETL-TRS-6-2016, U.S. DOE National Energy Technology Laboratory, Pittsburgh, PA.
- **About:** Helicopter and drone magnetics, lidar and records for locating legacy wells. Wood-cased early wells are missed by magnetics and can show as lidar depressions.
- **Used for:** related work. Supports why lidar matters for pre-steel wells.
- **Generated:** none yet.
- **Source:** `data/_source/reference/related_work/hammack_2016_methods_finding_legacy_wells.pdf` (OSTI 1361498).

### Veloski, Hammack and Sams 2024 — aeromagnetic survey, Washington County PA
- **Citation:** Veloski, G. A., Hammack, R. W., and Sams, J. E., III (2024). *Results from an Aeromagnetic Survey to Detect Steel-Cased Wells at a Marcellus Shale Well Site in Washington County, Pennsylvania.* DOE/NETL-2025/4891.
- **About:** Helicopter survey with two boom-mounted cesium magnetometers detecting vertical steel casing.
- **Used for:** related work. Overlaps expansion 4.1.
- **Generated:** none yet.
- **Source:** `data/_source/reference/related_work/veloski_2024_aeromag_steel_cased_well_pa.pdf`.

### Qian et al. 2026 — oriented R-CNN for oil and gas facilities
- **Citation:** Qian, Y., Liu, S., Zhang, N., Chen, Y., Chen, Z., and Li, M. (2026). Oil and gas facility detection in high-resolution remote sensing images based on oriented R-CNN. *Remote Sensing* 18(2), 229. https://doi.org/10.3390/rs18020229
- **About:** Oriented-box detector and benchmark for well sites and tanks in optical imagery.
- **Used for:** related work, optical side.
- **Generated:** none yet.
- **Source:** `data/_source/reference/related_work/qian_2026_oil_gas_facility_oriented_rcnn.pdf` (CC BY).

### EDF 2026 — Finding Pennsylvania's orphan and abandoned wells (brief)
- **Citation:** Environmental Defense Fund. Finding Pennsylvania's orphan and abandoned wells. Two-page project brief.
- **About:** Drone magnetic surveys over parcels in Clarion, Venango and McKean counties, with PA DEP, DOE and McGill.
- **Used for:** context. Same counties as this project.
- **Generated:** none.
- **Source:** `data/_source/reference/related_work/edf_2026_finding_old_wells_pa_brief.pdf`.

### Cite-only (download blocked)
- Boutot, J., et al. (2026). Multi-technology detection of undocumented orphaned oil and gas wells: a large-scale drone and ground-based survey in Pennsylvania. *Environmental Science & Technology*. https://doi.org/10.1021/acs.est.6c01930 . Field-checked well counts in northwest Pennsylvania.
- Lin, M., and Rolnick, D. (2021). Detecting abandoned oil and gas wells using machine learning and semantic segmentation. NeurIPS 2021 Tackling Climate Change with ML workshop. https://www.climatechange.ai/papers/neurips2021/64
- Boutot, J., Peltz, A. S., McVay, R., and Kang, M. (2022). Documented orphaned oil and gas wells across the United States. *Environmental Science & Technology* 56(20), 14228–14236. https://doi.org/10.1021/acs.est.2c03268
- Kang, M., Kanno, C. M., Reid, M. C., et al. (2014). Direct measurements of methane emissions from abandoned oil and gas wells in Pennsylvania. *PNAS* 111(51), 18173–18177. https://doi.org/10.1073/pnas.1408315111
- Williams, J. P., Regehr, A., and Kang, M. (2021). Methane emissions from abandoned oil and gas wells in Canada and the United States. *Environmental Science & Technology*. https://doi.org/10.1021/acs.est.0c04265
- Aeromagnetic surveys for the location of undocumented orphaned wells (2023). *The Leading Edge* 42(12). https://doi.org/10.1190/tle42120798.1 . Authors not verified.

## Related work: methane detection and remote sensing (added 2026-11-11)

Background reading. PDFs in `data/_source/reference/related_work/methane/` (git-ignored). Shared point: most abandoned-well leaks sit below satellite (about 50 to 200 kg/h) and aircraft (about 1 to 10 kg/h) limits, and a few high emitters carry most of the total. Consistent with the 4.4 close (Kang et al. 2014 and Carbon Mapper entries above).

### Follansbee et al. 2025 — orphan-well emission rates by plume inversion
- **Citation:** Follansbee, E., Lee, J. E., Dubey, M. L., Dooley, J. F., Shuck, C., Minschwaner, K., Santos, A., Biraud, S. C., and Dubey, M. K. (2025). Orphaned oil and gas well methane emission rates quantified using Gaussian plume inversions of ambient observations. *Atmospheric Measurement Techniques* 18, 4527–4542. https://doi.org/10.5194/amt-18-4527-2025
- **Used for:** related work, 6.5 (field methane). **Generated:** none yet.
- **Source:** `data/_source/reference/related_work/methane/follansbee_2025_orphan_well_plume_inversion.pdf` (CC BY).

### de Smet, Nikulin, Balrup and Graber 2023 — drone magnetics plus ground methane
- **Citation:** de Smet, T. S., Nikulin, A., Balrup, N., and Graber, N. (2023). Successful integration of UAV aeromagnetic mapping with terrestrial methane emissions surveys in orphaned well remediation. *Remote Sensing* 15, 5004. https://doi.org/10.3390/rs15205004
- **Used for:** related work, 4.1 and 6.5. **Generated:** none yet.
- **Source:** `data/_source/reference/related_work/methane/desmet_2023_uav_mag_methane_orphan_wells.pdf` (CC BY).

### Cusworth et al. 2019 — spaceborne imaging spectrometers for methane point sources
- **Citation:** Cusworth, D. H., Jacob, D. J., Varon, D. J., et al. (2019). Potential of next-generation imaging spectrometers to detect and quantify methane point sources from space. *Atmospheric Measurement Techniques* 12, 5655–5668. https://doi.org/10.5194/amt-12-5655-2019
- **Used for:** related work, 4.4 detection limit. **Generated:** none yet.
- **Source:** `data/_source/reference/related_work/methane/cusworth_2019_spaceborne_methane_point_sources.pdf` (CC BY).

### Meier et al. 2026 — first AVIRIS-4 methane results
- **Citation:** Meier, S., Vögtli, M., Hueni, A., McManemin, A., Brandt, A. R., Juéry, C., Blandin, V., Brunner, D., and Kuhlmann, G. (2026). Quantifying CH4 point source emissions with airborne remote sensing: first results from AVIRIS-4. *Atmospheric Measurement Techniques* 19, 333–358. https://doi.org/10.5194/amt-19-333-2026
- **Used for:** related work, 4.4 airborne arm. **Generated:** none yet.
- **Source:** `data/_source/reference/related_work/methane/meier_2026_aviris4_methane_detection.pdf` (CC BY).

### Ruzicka et al. 2026 — automatic trace-gas plume detection
- **Citation:** Ruzicka, V., Thompson, D. R., Fahlen, J. E., et al. (2026). Fully automatic trace gas plume detection. arXiv:2605.03372.
- **Used for:** related work. **Generated:** none yet.
- **Source:** `data/_source/reference/related_work/methane/ruzicka_2026_auto_plume_detection_emit.pdf`.

### Yale Carbon Containment Lab 2022 — measuring methane at abandoned wells and mines
- **Citation:** Yale Carbon Containment Lab (2022-02-10). Measurement of methane emissions: abandoned wells and mines. Memo.
- **Used for:** background. **Generated:** none.
- **Source:** `data/_source/reference/related_work/methane/yale_2022_methane_measurement_memo.pdf`.

### Cite-only
- Kang, M., Christian, S., Celia, M. A., et al. (2016). Identification and characterization of high methane-emitting abandoned oil and gas wells. *PNAS* 113(48), 13636–13641. https://doi.org/10.1073/pnas.1605913113
- Helicopter methane and magnetometry survey of abandoned wells in Pennsylvania. *Carbon Management* (2018). Title and authors not verified. https://doaj.org/article/19b6a93c3adb460588244582734700b0

### Ronneberger, Fischer & Brox 2015 — U-Net
- **Citation:** Ronneberger, O., Fischer, P., and Brox, T. (2015). "U-Net: Convolutional Networks for Biomedical Image Segmentation." *MICCAI 2015, Lecture Notes in Computer Science* 9351: 234-241.
- **About:** The encoder-decoder segmentation network with skip connections.
- **Used for:** The four-level U-Net behind every pit, pad and road model, cited on the AGU poster Methods section.
- **Generated:** `agu_poster/_make_agu_poster.py`; `agu_poster/agu_poster_filled_44in.pptx`.
- **Source:** https://arxiv.org/abs/1505.04597 — cite-only (no local copy retained).

### Lin, Goyal, Girshick, He & Dollar 2017 — Focal loss
- **Citation:** Lin, T.-Y., Goyal, P., Girshick, R., He, K., and Dollar, P. (2017). "Focal Loss for Dense Object Detection." *Proc. IEEE ICCV*: 2980-2988.
- **About:** Down-weights easy examples so rare classes such as pits train well.
- **Used for:** Focal cross-entropy (gamma 2) in all models, cited on the AGU poster Methods section.
- **Generated:** `agu_poster/_make_agu_poster.py`; `agu_poster/agu_poster_filled_44in.pptx`.
- **Source:** https://arxiv.org/abs/1708.02002 — cite-only (no local copy retained).

### Poster credits added 2026-11-27
- Heidemann 2020 (USGS Lidar Base Specification, Tech. Methods 11-B4), Chiba et al. 2008 and Yokoyama et al. 2002 are now cited in the poster text and reference list. The NAIP aerial photograph (USDA FSA, June 2022, via Microsoft Planetary Computer) in Figure 1 is credited in the Acknowledgements; the Planet scene was dropped 2026-11-28.

### Le Toan et al. 1992 — L-band forest scattering
- **Citation:** Le Toan, T., Beaudoin, A., Riom, J., & Guyon, D. (1992). Relating forest biomass to SAR data. *IEEE Transactions on Geoscience and Remote Sensing*, 30(2), 403–411. doi:10.1109/36.134089 (verified via Crossref 2026-11-29).
- **About:** P-, L- and C-band backscatter over pine stands; at longer wavelengths trunks and branches dominate the return, not leaves.
- **Used for (2026-11-29):** support for "leaves nearly transparent, trunks scatter all year" in the 9t canopy-penetration argument.
- **Generated:** `nisar/writeup/nisar_secondary_writeup_9t.md` (.docx/.pdf).
- **Source:** cite-only (paywalled IEEE).

### NASA JPL 2025 — NISAR Science Users' Handbook, 2nd ed.
- **Citation:** NASA Jet Propulsion Laboratory. (2025, October). *NASA-ISRO SAR (NISAR) Mission Science Users' Handbook* (2nd ed.). NASA/JPL-Caltech. doi:10.48577/jpl.UD4HV3 (resolved 2026-11-29: DataCite title "NASA-ISRO SAR (NISAR) Mission Science Users' Handbook - second edition", 2025). First edition: JPL 400-1707, 2019 (from the user, not checked).
- **About:** Mission design: L-band 24 cm, 12-day repeat, left-looking, open data, polarization modes by region.
- **Used for (2026-11-29):** mission facts in the 9t write-up.
- **Generated:** `nisar/writeup/nisar_secondary_writeup_9t.md`.
- **Source:** https://science.nasa.gov/mission/nisar-handbook/ — cite-only.

### ASF 2026 — NISAR products and processing versions
- **Citation:** Alaska Satellite Facility. (2026). *NISAR data products and processing versions*. NASA ASF DAAC.
- **Used for (2026-11-29):** data source and the late-October P05023 → P05036 processor change in the 9t write-up.
- **Generated:** `nisar/writeup/nisar_secondary_writeup_9t.md`.
- **Source:** https://asf.alaska.edu/ — web page.

### PA DEP 2026 and USGS 2020 D20 — data sets
- **Citation:** Pennsylvania Department of Environmental Protection. (2026). *Oil and gas well inventory, Venango County* [exported April 2026]. U.S. Geological Survey. (2020). *PA Western Pennsylvania 2019 D20 lidar point cloud*. 3D Elevation Program.
- **Used for (2026-11-29):** data citations in the 9t write-up (well records; lidar tile 9t).
- **Generated:** `nisar/writeup/nisar_secondary_writeup_9t.md`.

- **Verified 2026-11-29:** DEP title on PASDA dataset 1088 is "Oil Gas Locations - Conventional Unconventional" (we use the 2026_04 release). USGS project directory PA_WesternPA_2019_D20 exists on rockyweb (formal title not stated). ASF's NISAR page now redirects to NASA Earthdata; processing versions P05023/P05036 come from our granule names. Crossref-checked DOIs: Ferretti, Le Toan, Small, Touzi, Richards, Hanley & McNeil; NISAR DEM DOI resolves to Earthdata.

## Design write-up v4 (2026-12-04): persistent, distributed and small-baseline methods

Added for the time-series discussion behind the capstone design write-up. Revised 2026-12-04: the user asked for v4 to change v3 as little as possible, so only Ferretti 2011, Hooper 2004 and Berardino 2002 are cited in the paper; the rest record the methods discussion (not cited, not acted on in code). The methodology-only v5 (`nisar/writeup/Looking for Orphaned Wells from Orbit_v5.docx`, `nisar/writeup/_make_orbit_design_v5.py`) cites all of them except Ferretti 2000. DOIs checked against Crossref on 2026-12-04. Generated: `nisar/writeup/_make_orbit_design_v4.py; nisar/writeup/Looking for Orphaned Wells from Orbit_v4.docx`. Source for all: cite-only (paywalled journals), DOI links below.

### Ferretti, Prati & Rocca 2000 — permanent scatterers, first paper
- **Citation:** Ferretti, A., Prati, C., & Rocca, F. (2000). "Nonlinear subsidence rate estimation using permanent scatterers in differential SAR interferometry." *IEEE TGRS* 38(5), 2202–2212. doi:10.1109/36.868878.
- **About:** Introduces the permanent-scatterer method: single-reference interferograms, point targets steady over long stacks.
- **Used for:** Defining the two halves of PS analysis (amplitude candidates, then phase steadiness) in Section 3.

### Hooper et al. 2004 — StaMPS persistent scatterers in natural terrain
- **Citation:** Hooper, A., Zebker, H., Segall, P., & Kampes, B. (2004). "A new method for measuring deformation on volcanoes and other natural terrains using InSAR persistent scatterers." *Geophysical Research Letters* 31(23), L23611. doi:10.1029/2004GL021737.
- **About:** Selects PS by phase steadiness without a motion model, so it works on non-urban ground.
- **Used for:** The phase-steadiness step (temporal coherence) proposed for the forested training block.

### Ferretti et al. 2011 — SqueeSAR distributed scatterers
- **Citation:** Ferretti, A., Fumagalli, A., Novali, F., Prati, C., Rocca, F., & Rucci, A. (2011). "A new algorithm for processing interferometric data-stacks: SqueeSAR." *IEEE TGRS* 49(9), 3460–3470. doi:10.1109/TGRS.2011.2124465.
- **About:** Groups statistically similar neighbouring pixels and estimates one phase per date from all pairs.
- **Used for:** Proposing distributed-scatterer processing for pads (uniform clearings of about 70 pixels).

### Ansari, De Zan & Bamler 2018 — eigendecomposition phase linking (EMI)
- **Citation:** Ansari, H., De Zan, F., & Bamler, R. (2018). "Efficient phase estimation for interferogram stacks." *IEEE TGRS* 56(7), 4109–4125. doi:10.1109/TGRS.2018.2826045.
- **About:** Fast, robust phase linking from the full coherence matrix.
- **Used for:** The phase-linking definition in Section 3.

### De Zan, Zonno & López-Dekker 2015 — phase inconsistencies (closure phase)
- **Citation:** De Zan, F., Zonno, M., & López-Dekker, P. (2015). "Phase inconsistencies and multiple scattering in SAR interferometry." *IEEE TGRS* 53(12), 6608–6616. doi:10.1109/TGRS.2015.2444431.
- **About:** Soil moisture and vegetation make interferometric phases inconsistent across pairs, biasing short-pair networks.
- **Used for:** Why SBAS is limited to slope and atmosphere checks, not wells.

### Navarro-Sanchez, Lopez-Sanchez & Vicente-Guijalba 2010 — polarimetric PS
- **Citation:** Navarro-Sanchez, V. D., Lopez-Sanchez, J. M., & Vicente-Guijalba, F. (2010). "A contribution of polarimetry to satellite differential SAR interferometry: Increasing the number of pixel candidates." *IEEE GRSL* 7(2), 276–280. doi:10.1109/LGRS.2009.2033013.
- **About:** Chooses the polarimetric channel combination that minimises amplitude dispersion per pixel.
- **Used for:** Proposed polarimetric candidate step on NISAR HH/HV.

### Mirzaee, Amelung & Fattahi 2023 — MiaplPy
- **Citation:** Mirzaee, S., Amelung, F., & Fattahi, H. (2023). "Non-linear phase linking using joined distributed and persistent scatterers." *Computers & Geosciences* 171, 105291. doi:10.1016/j.cageo.2022.105291.
- **Used for:** Proposed software for the joint PS + DS phase step.

### Yunjun, Fattahi & Amelung 2019 — MintPy
- **Citation:** Yunjun, Z., Fattahi, H., & Amelung, F. (2019). "Small baseline InSAR time series analysis: Unwrapping error correction and noise reduction." *Computers & Geosciences* 133, 104331. doi:10.1016/j.cageo.2019.104331.
- **Used for:** Proposed software for the SBAS slope and atmosphere check.

Berardino et al. 2002 (above) is also cited in v4, now as the SBAS reference in Section 3.

**v6 citation trim (2026-12-04).** The user asked to cut citations that were padding or misapplied. v6 (`nisar/writeup/Looking for Orphaned Wells from Orbit_v6.docx`, built by `nisar/writeup/_make_orbit_design_v6.py`) no longer cites:
- **Navarro-Sanchez 2010.** Its HH/HV clause is dropped. It was not a step in Table 2 or the plan.
- **Ansari 2018.** It duplicated the distributed-scatterer citation; Ferretti 2011 stays, and MiaplPy covers the method.
- **Touzi 1999.** It is a coherence-estimation paper and was misapplied to the bandwidth-split test. Ouchi 2004 replaces it.

v5 is unchanged.

### v6 airborne-flight sentence (2026-12-04): UAVSAR, BIOMASS, aeromagnetic surveys
These were added at the user's request: a flight alternative in "A Mission Built for Finding Wells". DOIs and author lists were checked against Crossref on 2026-12-04. All three are cite-only. Generated: `nisar/writeup/_make_orbit_design_v6.py`; `nisar/writeup/Looking for Orphaned Wells from Orbit_v6.docx`.

- **Rosen, P. A., et al. (2006).** "UAVSAR: A new NASA airborne SAR system for science and technology research." *2006 IEEE Conference on Radar*, 22–29. doi:10.1109/RADAR.2006.1631770.
  - Used for: an airborne L-band radar with full polarization (HH, HV, VH, VV) and repeat passes.
  - Checked: uavsar.jpl.nasa.gov (technology index and PolSAR format pages) confirms the four polarizations, repeat-pass interferometry, and a P-band radar for sub-canopy imaging.
  - Not confirmed: the site did not state bandwidth or resolution, so the paper gives no numbers for UAVSAR.
- **Quegan, S., et al. (2019).** "The European Space Agency BIOMASS mission: Measuring forest above-ground biomass from space." *Remote Sensing of Environment* 227, 44–60. doi:10.1016/j.rse.2019.03.032.
  - Used for: P-band (435 MHz, about 70 cm) may not image North America from orbit, which is why it has to fly.
  - Confirmed in secondary sources only: the Wikipedia BIOMASS article says no coverage of North and Central America, Europe or parts of the Arctic, so as not to interfere with US DoD space-object tracking radars. eoPortal gives 435 MHz and a 6 MHz ITU bandwidth.
  - Not confirmed: the paper's own text could not be fetched (Elsevier blocked automated access). Check the SOTR statement in the PDF.
- **Saint-Vincent, P. M. B., Sams, J. I., Hammack, R. W., Veloski, G. A., & Pekney, N. J. (2020).** "Identifying abandoned well sites using database records and aeromagnetic surveys." *Environmental Science & Technology* 54(13), 8300–8309. doi:10.1021/acs.est.0c00044.
  - Used for: aeromagnetic surveys, not radar, are the tool for cut and buried casings.

### Ouchi et al. 2004 — azimuth sub-look coherence for point targets
- **Citation:** Ouchi, K., Tamaki, S., Yaguchi, H., & Iehara, M. (2004). "Ship detection based on coherence images derived from cross correlation of multilook SAR images." *IEEE Geoscience and Remote Sensing Letters* 1(3), 184–187. doi:10.1109/LGRS.2004.827462 (Crossref-checked 2026-12-04).
- **About:** Splits the azimuth (along-track) spectrum into sub-looks and cross-correlates them. A hard point target stays coherent between looks; clutter does not.
- **Used for:** v6 called this a range-bandwidth split, which was wrong. 2026-12-05 (v7, per the reviewer brief): an along-track split-look check on steel candidates, kept to open pads only, because halving along-track resolution adds about 3 dB of clutter and the test also fires on tree trunks (Sections 3 and 5).
- **Generated:** `nisar/writeup/_make_orbit_design_v6.py`, `nisar/writeup/_make_orbit_design_v7.py`; `nisar/writeup/Looking for Orphaned Wells from Orbit_v6.docx`, `..._v7.docx`. Cite-only (paywalled).

## v7 write-up (2026-12-05): reviewer revision brief

- **Ouchi et al. 2004** corrected to azimuth sub-looks (entry above).
- **De Zan, Zonno & López-Dekker 2015** (entry above) now also backs the wrapped-loop soil-moisture closure check on hillslopes, kept separate from MintPy's unwrapped-loop jump check (Yunjun et al. 2019).
- **Small 2011** now applied in radar geometry during geocoding (Table 2 steps 2 and 5 merged).
- **Alaska Satellite Facility (2026a)**, NISAR Level-1 RSLC products, versions P05023 and P05036, https://search.asf.alaska.edu. Data-set entry added beside the Level-2 GSLC entry (now 2026b). We place the RSLC on the lidar ourselves (`nisar/code/s1_build/_fetch_nisar_rslc_window_9t.py`, `_nisar_regeocode_lidar_9t.py`).
- Generated: `nisar/writeup/_make_orbit_design_v7.py`, `nisar/writeup/Looking for Orphaned Wells from Orbit_v7.docx`.

### Class-site sources added 2026-12-09
- Pennsylvania DEP, "Abandoned and Orphan Wells", https://www.pa.gov/agencies/dep/programs-and-services/oil-and-gas/legacy-wells.html (read 2026-12-09, cite-only): "hundreds of thousands" of wells drilled since 1859; orphan-well definition (58 Pa.C.S. 3203).
- Infrastructure Investment and Jobs Act, Pub. L. 117-58, section 40601 (2021), cite-only: the $4.7 billion orphaned-well authorization.
- Both used in `docs/presentation/v23_website/_build_talk_site.py`, with the Saint-Vincent 2021, Sams and Gorantla entries above.
