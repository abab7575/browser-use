# Phase 1: Drought-timed Sentinel-2 crop-mark detection, Brú na Bóinne, summer 2018

## Bottom line

- **The stress window was easy to predict.** A simple soil moisture deficit (SMD) model run on Met Éireann data puts peak crop water stress at **9 June to 27 July 2018, peaking on 14 July**. The model tracks Met Éireann's own SMD product closely (r = 0.97).
- **At 10–20 m resolution, the 2018 discoveries as a group did not stand out from ordinary fields on any date.** That includes the Newgrange henge-like enclosure ("Dronehenge", ME026-033). Its ditches are 1–3 m wide, well below Sentinel-2's pixel size, and it is invisible in every scene.
- **The drought timing does matter for large monuments with banks.** At least three known monuments of about 100–150 m with earthen banks show as sharp parch rings: Site P (ME026-006), Site A (ME019-049) and the ritual pond ME026-021. They appear on 22 June–10 July 2018 and are absent or faint in May 2018 and in July 2017. You can see this by eye in `map_newgrange_closeups.png` and `map_newgrange_east_with_SMR.png`.
- **The statistical timing test is suggestive but not robust.** Known sites score higher on dates inside the stress window than outside it with every index and in both analyses, by +0.04 to +0.12 on a 0–1 scale. However:
  - only some of those differences reach p < 0.05, and none survive a correction for the number of tests;
  - in the pre-registered analysis, sites are below chance throughout, so "higher" means "less bad";
  - in the post-hoc analysis, the best single date is 5 September, which is *outside* the window.
- **No new discoveries or candidates.** I checked every ring-like anomaly I examined against the National Monuments Service Sites and Monuments Record (SMR), and all of them are already recorded monuments.

**Is it worth scaling up?** Not in its current form, using Sentinel-2 as a general detector of new sites. There are two narrower versions that *are* worth a Phase 2, set out at the end.

---

## 1. Data sources and what happened with each

| Need | Source used | Notes |
|---|---|---|
| Weather and PE | Met Éireann daily data, **Dunsany (station 1375)**; Dublin Airport (532) as a cross-check | `cli.fusio.net` **timed out** from this environment. The same official files are now served at `clidata.met.ie/cli/climate_data/webdata/dly1375.csv`, which I found through the data.gov.ie catalogue. Dunsany is about 20 km SW of Newgrange. |
| 2018 imagery | Element84 Earth Search v1, `sentinel-2-l2a` | Tile 29UPV, 62 dates from May to Sep. Where a date had both an original and a reprocessed (`_1_`) version, I used the reprocessed one. |
| 2016/2017 baselines | **Microsoft Planetary Computer**, `sentinel-2-l2a` | Earth Search's L2A archive for this tile **starts in November 2016**: it has no summer 2016 scenes and only 14 for 2017. Its `sentinel-2-c1-l2a` collection is also empty for 2016–17, and its `sentinel-2-l1c` files sit in a requester-pays bucket. Planetary Computer has the same ESA L2A product type for 2016–17, free to access. |
| Known sites | NMS SMR open data (ArcGIS service `SMROpenData`), the NMS interim report (Condit & Keegan, Dec 2018), Davis & Rassmann 2021 (*PPS* 87) Table 1 | The original archaeology.ie PDF link now returns 404, so I read the report from a mirror. The report itself gives no coordinates; all coordinates come from the SMR or from PPS. I verified each one against the SMR service myself. |
| Land cover | ESA WorldCover 2021 (10 m) | Used to place random points on cropland or grassland. |

All sources and coordinates are in `known_sites.csv`.

## 2. Known sites (`known_sites.csv`)

- **14 primary sites.** Each was discovered or first resolved as a crop mark in 2018, has published exact coordinates and lies inside the study box. They are:
  - the Newgrange floodplain group: Dronehenge ME026-033, the "Hook" enclosure ME026-034, the Hidden Henge, mortuary enclosure ME019-094002, the Four-Poster ME019-067002 and the Small Enclosure;
  - sites found on Bluesky June-2018 orthophotos: Stalleen, Gilltown, Cashel, Cruicerath, Corballis, two at Littlegrange and Carranstown.
- **3 secondary sites:** monuments known before 2018 that showed crop marks in 2018.
- **Listed but not scored:**
  - 4 sites whose positions are only estimated from text descriptions, e.g. the Riverside Henge, uncertain by ±40–60 m;
  - 1 site just outside the box;
  - the Newgrange tomb, as a reference point;
  - the Dowth Hall passage tomb, which was found by excavation and is not a crop mark.

Caveat: six of the primary sites lie within about 400 m of each other on the Newgrange floodplain, so they are not fully independent tests.

## 3. Water stress (`soil_moisture_deficit.png`, `smd_summary.csv`)

**Model.** Each day: SMD = previous SMD + PE × Ks − rain, kept between 0 and 110 mm, starting from 0 on 1 April.
- Ks is a stress factor from FAO-56. It is 1 until the deficit reaches 55 mm, then falls in a straight line to 0 at 110 mm. Crops really do slow their water use as the soil dries.
- My first version left out Ks. It hit the 110 mm cap on 17 June and stayed there all summer, so its "window" covered the whole season. I replaced it **before downloading any imagery**, and it is still shown on the chart as "rejected".

| Dunsany, Apr–Sep | Rain (mm) | PE (mm) | Peak model SMD (mm) | Met Éireann peak SMD, well drained (mm) |
|---|---|---|---|---|
| 2016 | 445 | 383 | 68 | 38 |
| 2017 | 415 | 399 | 65 | 50 |
| **2018** | **243** | **451** | **106 (14 Jul)** | **90** |

**Stress window (fixed before any imagery analysis):** days when the 2018 SMD was at least 80% of its peak, i.e. **9 June to 27 July 2018**.

## 4. Imagery and cloud

I measured cloud **over the study area itself**, using each scene's per-pixel scene classification layer (`data/scene_inventory.csv`). The tile-level figure was often badly wrong:
- 18 July 2016 reported 18% cloud, but our area lay outside that satellite pass (0% usable);
- 10 June 2018 reported 81% cloud, but 64% of our area was clear.

**Usable 2018 dates (at least 80% of the area clear):**

| Date | Relative to stress window |
|---|---|
| 6 May, 16 May, 28 May, 7 Jun | before |
| 22 Jun, 30 Jun, 2 Jul, 10 Jul | **inside** |
| 5 Sep | after |

Another 12 dates were 40–80% clear and were used in a secondary analysis.

**Wet-year baselines:** 2016: 13 May, 2 Jun, 5 Jun, 4 Aug. 2017: 8 May, 11 May, 17 Jun, 20 Jun, 17 Jul, 13 Sep.

## 5. Detection method

- **Indices:**
  - primary: red-edge ND(B06,B05) = (B06−B05)/(B06+B05);
  - secondary: NDVI and NDRE (B8A, B05).
- **Detrending:** subtract a 150 m moving median, then divide by a robust measure of the scene's spread. The result is a local anomaly score, *z*.
- **Cloud masking:** clouds and cloud shadows are masked, with a 50 m buffer.
- **Difference image:** 10 July 2018 (the usable date with the highest SMD) minus the median of the six wet-year dates between June and August, then detrended in the same way.

## 6. Validation

**Scoring.** For each site, I took the 90th-percentile *z* inside a circle of radius (half the site's size + 20 m). I did the same at **300 random points**, all on cropland or grassland and at least 250 m from any of the 461 SMR monuments in the box. The headline number for each date is the **mean percentile of the 14 primary sites relative to the random points**. On this scale 0.5 means "no better than chance" and 1.0 means "every site beats every random point". It is equivalent to an AUC.

### 6a. Pre-registered analysis (rules fixed before seeing any site scores)

| Primary index ND(B06,B05) | Mean site percentile |
|---|---|
| 2018 dates **inside** the window (n = 4) | **0.443** |
| 2018 dates outside the window (n = 5) | 0.380 |
| Difference (exact permutation test, one-sided) | +0.064, p = 0.063 |
| Same comparison, all dates at least 40% clear (6 vs 13) | 0.475 vs 0.351, p = 0.005 |
| 2016/2017 wet-year dates (n = 10) | 0.399 (2018 window vs wet years: p = 0.09) |
| Difference image | 0.385 |
| NDVI: window vs outside | 0.386 vs 0.334, p = 0.008; Spearman correlation with SMD = 0.71, p = 0.03 |
| NDRE: window vs outside | 0.465 vs 0.389, p = 0.048 |

**Interpretation.**
- The sites score **below chance on almost every date, in every year**. Dronehenge itself ranks in the bottom 1–9% on every date.
- The cause is a design flaw, not the archaeology:
  - most random points fall near hedgerows and tree lines, which are the strongest "greener than surroundings" features in the landscape;
  - many of the sites sit in the middle of large open fields;
  - 11 of the 14 sites are on cropland, but two-thirds of the random points landed on grassland.
- The rule also counted only *greener* anomalies, so it missed parch marks over banks, which show as *browner*.
- The window-versus-outside difference is consistent across indices. But it is a move from "below chance" towards "about chance", and with 6 tests per analysis only the ≥40%-clear red-edge test (p = 0.005) and the NDVI test (p = 0.008) pass a Bonferroni threshold of 0.0083.

### 6b. Post-hoc sensitivity analysis (chosen after seeing 6a, so exploratory only)

**Changes:**
- anomalies in **either direction** count;
- non-field land cover (trees, shrubs, buildings, water, bare ground, plus a 20 m buffer) is masked out;
- each site is compared only with random points of its own WorldCover class.

| Primary index ND(B06,B05) | Mean site percentile |
|---|---|
| Inside the window (n = 4) | **0.503** |
| Outside the window (n = 5) | 0.432 (p = 0.13) |
| Wet years (n = 10) | 0.464 (p = 0.12) |
| Best single date | **5 Sep 2018: 0.621**, outside the window and after harvest |
| Difference image | 0.451 |

With the bias removed, the sites sit at **about chance level**, and the window effect is smaller and no longer significant. The high score on 5 September is most likely soil marks in harvested stubble fields, not crop stress. Per-site results are in `site_percentiles_by_date*.csv`. A few sites do rise during the window:
- Gilltown, ME026-035: 0.81 → 0.94;
- the two Littlegrange enclosures, which are next to each other: 0.85–0.99, but they were already high in July 2017.

### 6c. What you can see by eye

`map_newgrange_closeups.png` and `map_newgrange_east_with_SMR.png` show:
- **Site P** appearing as a clear brown ring on 30 June and 10 July 2018, absent on 28 May 2018 and in July 2017;
- **Site A** and **ME026-021** showing the same way;
- Dronehenge, the Hidden Henge and the other narrow-ditched 2018 finds as invisible.

The pattern fits the physics:
- the reflectance of a 10 m pixel is roughly an area-weighted average of what's in it;
- a 2 m ditch covers about 20% of a pixel, which dilutes even a strong crop-mark contrast five-fold;
- a bank 5–10 m wide fills most of a pixel.

My scoring statistic (the hot spots within a circle) is a poor match for thin rings: Site P, which is obvious by eye, only reached the 28th–66th percentile.

## 7. Limitations

- **Resolution.** Sentinel-2 bands are 10 m (B02–B04, B08) and 20 m (B05, B06, B8A). I upsampled the 20 m red-edge bands to 10 m by repetition, which adds no detail. Most 2018 discoveries are features 1–5 m wide; the published imagery came from drones (about 2 cm per pixel) and Bluesky orthophotos (25 cm).
- **Few dates.** Only 9 usable 2018 dates (4 inside the window) means low statistical power. The timing test could not reliably detect anything smaller than a large effect.
- **Phenology is confounded with timing.** Cereals ripen in July and are harvested in August, so "inside versus outside the window" is also "green crop versus ripe crop versus stubble". With one year of drought data, crop stress can't be separated from crop calendar.
- **Crop rotation.** Fields hold different crops in different years, which weakens the difference image against the wet-year median.
- **Weather station.** Dunsany is about 20 km away. Point SMD ignores soil type: the Boyne floodplain gravels dry faster than the boulder clays.
- **Processing differences.** 2016–17 baselines (Planetary Computer, processing baseline 02.12) and 2018 (Earth Search, 02.07–05.00) come from different processing versions. Local detrending removes most of the offset but not all of it.
- **Land cover.** WorldCover's cropland/grassland split is unreliable in Ireland, and hedgerows are only partly mapped.
- **Analysis choices made after seeing results.** The SMD model change was made before any imagery was downloaded. Everything in 6b, and the by-eye checks, came after seeing results and should be treated as hypotheses.

## 8. Recommendation for Phase 2 (not started)

1. **Change the target, not the timing.** Drought timing works. The bottleneck is pixel size. Apply the same SMD date picking to sharper free or cheap imagery:
   - Ireland's national aerial orthophotos and Bluesky 2018;
   - PlanetScope (3 m, near-daily; free research access through Planet's education programme);
   - commercial 50 cm archive scenes for the predicted dates.

   Here the SMD model's job is to say *which date's archive scene to buy*.
2. **If you stay with Sentinel-2,** aim it at what it can see: large monuments with banks or broad ditches (over about 30 m across, with features over about 5 m wide). Replace the circle score with a ring-shaped matched filter and pre-register it. The test set would be the SMR's ~100+ large circular monuments in Meath.
3. **Fix the background sample.** Use field polygons (e.g. Ireland's LPIS parcels, if obtainable) so anomalies are measured within fields and away from hedgerows.
4. **More drought years.** The same model on Dunsany data shows two other strong-deficit summers with dense L2A coverage: **2020** (peak 97 mm on 9 June; 22 days ≥ 85 mm) and **2022** (peak 97 mm on 2 September; 34 days ≥ 85 mm). For comparison, 2018 had 106 mm and 50 days. 2019 and 2021–2025 peaked at 75–86 mm. These two years would give independent replications of the timing test, and the 2020 peak falls before harvest.

---

### Files

- `known_sites.csv`: sites, coordinates and sources
- `outputs/soil_moisture_deficit.png`, `outputs/smd_dunsany.csv`, `outputs/smd_summary.csv`, `outputs/stress_window.json`
- `outputs/map_2018-07-10_NDRE65.png`, `map_2018-06-30_NDRE65.png`, `map_2018-06-22_NDRE65.png`: best dates, with sites marked
- `outputs/map_2018-07-10_truecolour.png`, `outputs/map_difference_2018peak_minus_wet.png`
- `outputs/map_newgrange_closeups.png`, `outputs/map_newgrange_east_with_SMR.png`
- `outputs/timing_test_chart.png`, `auc_by_date*.csv`, `site_percentiles_by_date*.csv`, `timing_test*.json`
- `data/scene_inventory.csv`: every scene, with cloud cover at tile and study-area level

To re-run, from `cropmarks/scripts/`: `uv run python 01_smd.py`, then `02_scenes.py`, `03_download.py`, `04_known_sites.py`, `05_landcover.py`, `06_analysis.py`, `06_analysis.py posthoc`, `07_figures.py`, `08_smr_overlay.py`.
