# notes: scaling to the full reservoir (branch scale-full-reservoir)

unattended session, started 2026-10-29 11:47 (local time). nothing pushed, main untouched.

## 1. disk space

- free on D: at start: 154 GB (466 GB disk, 68% used)
- reference: data/velykyi_luh/s2 = 2.2 GB for 48 months of a ~470 km² box with 10 bands (~46 MB per month)
- estimate: 15 tiles x 48 months x ~48 MB = ~35 GB, plus velykyi_luh in s2_v2 (2.2 GB). enough space.

## 2. full reservoir extent, regions and tiles

- jrc occurrence pulled once at 30 m for the whole reservoir (`scripts/pull_full_jrc.py`, 45 s):
  bbox from just below the dniprohes dam (zaporizhzhia) to the former kakhovka dam
  (`FULL_RESERVOIR_BBOX` in config)
- regions worked out once on that mask (`src/data/full_reservoir.py`, `scripts/build_full_reservoir.py`):
  water >= 50% of the time, blobs < 500 px dropped (same as velykyi_luh). everything connected
  to the main water body = reservoir bed. lakes not connected to it, >= 1 km² and within 2 km =
  separately dammed bodies. the rest = other water.
  - first tried shrinking the water by 90 m before splitting (to cut canals and culverts). that
    split off 3 parts of the reservoir system (a river-mouth arm, the tailwater below dniprohes,
    a bay) and 26 km² of side channels, so it was dropped. the lyman and the cooling pond are
    already cut off by their dams at 30 m without it.
- result:

  | region | km² |
  |---|---|
  | reservoir bed | 2106.0 (official reservoir area ~2155) |
  | bilozerskyi_lyman | 14.2 (same as in velykyi_luh) |
  | enerhodar_cooling_pond | 8.9 |
  | separate_water_3 (47.638 n, 34.196 e, near pokrov, unknown lake) | 1.7 |
  | other water inside the tiles | 6.3 (55.7 in the whole bbox, mostly unrelated lakes) |

- tiles: searched sizes 22x22, 25x19.5, 19.5x25, 28x17.5, 17.5x28 km and grid offsets for the
  fewest tiles covering every bed pixel: 16 tiles of 19.5 x 24.9 km. tile 16 held only 0.6 km² of
  bed (reservoir edge right at the dam), so tile 15 was stretched 1.5 km south instead (515 km²)
  and tile 16 dropped: 15 tiles, `kakhovka_01` (zaporizhzhia) to `kakhovka_15` (the dam).
- each tile owns the pixels inside its utm box (`TILE_UTM_BOXES`), so tile totals add up with no
  double counting: bed over all tiles = 2106.0 km², same as the full mask.
- velykyi_luh is unchanged and overlaps tiles 7 and 8. it's not used in the full-reservoir totals.

| tile | bed km² | other regions |
|---|---|---|
| kakhovka_01 (zaporizhzhia) | 9.3 | other water 0.2 |
| kakhovka_02 | 60.0 | other water 2.3 |
| kakhovka_03 (vasylivka) | 306.9 | |
| kakhovka_04 (dniprorudne) | 325.2 | |
| kakhovka_05 | 37.3 | other water 1.5 |
| kakhovka_06 (enerhodar) | 189.5 | other water 0.5 |
| kakhovka_07 (nikopol) | 193.0 | lyman 14.2, cooling pond 8.9 |
| kakhovka_08 (nikopol) | 281.3 | separate_water_3 1.7, other water 0.6 |
| kakhovka_09 | 146.3 | other water 1.2 |
| kakhovka_10 | 45.2 | |
| kakhovka_11 (velyka lepetykha) | 142.4 | |
| kakhovka_12 | 91.1 | |
| kakhovka_13 (hornostaivka) | 105.7 | |
| kakhovka_14 | 111.7 | |
| kakhovka_15 (beryslav, dam) | 61.0 | |

## 3. red-edge composites (s2_v2)

- `scripts/pull_s2_composite.py` already pulled B5, B6, B7, B8A (added earlier for velykyi_luh), so
  the band list was not changed. new options: `--subdir` (writes to `data/<area>/s2_v2/`) and
  `--deadline` (earth engine request timeout, 300 s). same 48 months, same s2cloudless masking with
  cloud score+ fallback, same `pull_log.json`.
- velykyi_luh: its `s2/` files already had all 10 bands from the same code, so they were copied to
  `s2_v2/` instead of pulled again (48 months, 2.2 GB). phase 1 on the copy gives exactly the
  same table as before (max difference 0.0 km²).

## 4. unattended pull

- driver: `scripts/pull_all_areas.py`. one area and one month at a time, nothing in parallel.
  each month runs in its own process with a hard timeout of 20 min. a failed month is retried after
  60, 180 and 600 s (4 attempts), then skipped. months already on disk with all 10 bands are
  skipped, so the script can just be run again.
- logs: `outputs/logs/pull_full.log` (every month), `data/kakhovka_full/pull_status.json`
  (attempts and seconds per month)
- started 2026-10-29 11:56, finished 2026-10-30 07:45: 19.8 h for 15 x 48 = 720 months
  (66 to 98 min per tile, 1 to 4 min per month). no month hit the 20 min timeout.
- failed months:
  - 2024-12 on kakhovka_02, 03, 04, 05 (the eastern tiles). not a download error: earth engine
    has 0 sentinel-2 scenes for that month over these tiles (`"scenes": 0` in pull_log.json), so
    all 4 attempts ended the same way after ~6 s. the other 11 tiles do have 2024-12.
    in the totals that month only covers 1377 of 2106 km², it is flagged `complete = False` and
    drawn faded in the chart.
  - one-off errors that worked on the next attempt: kakhovka_03 2026-04 (attempt 1 failed after
    95 s), kakhovka_15 2019-07 (connection dropped by google).

## 5. phase 1 on all areas

- thresholds unchanged. `scripts/run_baseline.py` got `--s2` and `--out`, so the new run reads
  `s2_v2/` and writes `data/<area>/baseline_v2/` and `outputs/tables/baseline_v2_<area>.csv`
  without touching the old `baseline` outputs. `scripts/run_baseline_all.py` runs every area,
  about 1 min per tile (it ran tile by tile while the pull was still going).
- full reservoir: `scripts/full_reservoir_outputs.py` (10 min the first time, 1.5 min after,
  it caches 50 m mosaics in `data/kakhovka_full/mosaic_50m/`)
  - `outputs/tables/baseline_v2_full_reservoir.csv`: monthly km² per region, summed over tiles,
    with `n_tiles`, `complete`, `usable`
  - `outputs/tables/baseline_v2_full_reservoir_august.md`: the august-to-august table
  - `outputs/tables/baseline_v2_tiles_august.csv`: the same months per tile, in % of each tile's bed
  - `outputs/figures/baseline_v2_timeseries_full_reservoir.png`, `..._strip_full_reservoir.png`,
    `..._animation_full_reservoir.gif` (50 m, classes drawn only inside the jrc footprint)
- whole reservoir bed (2106 km²):

  | month | water | bare | sparse | dense |
  |---|---|---|---|---|
  | 2023-05 | 2100 | 5 | 1 | 1 |
  | 2023-08 | 383 | 1282 | 263 | 177 |
  | 2024-08 | 210 | 484 | 247 | 1164 |
  | 2025-08 | 154 | 301 | 325 | 1326 |
  | 2026-08 | 163 | 206 | 236 | 1500 |

## 6. differences between areas

water and dense vegetation as % of each tile's bed, august:

| tile | bed km² | water 2023 | water 2026 | bare 2026 | dense 2026 |
|---|---|---|---|---|---|
| 01 zaporizhzhia | 9 | 78 | 71 | 20 | 4 |
| 02 | 60 | 35 | 29 | 12 | 47 |
| 03 vasylivka | 307 | 11 | 0.3 | 15 | 65 |
| 04 dniprorudne | 325 | 15 | 6 | 8 | 69 |
| 05 | 37 | 24 | 0.1 | 5 | 90 |
| 06 enerhodar | 189 | 26 | 8 | 12 | 70 |
| 07 nikopol | 193 | 19 | 9 | 13 | 68 |
| 08 nikopol | 281 | 16 | 5 | 5 | 85 |
| 09 | 146 | 13 | 1.5 | 4 | 91 |
| 10 | 45 | 19 | 10 | 8 | 72 |
| 11 velyka lepetykha | 142 | 20 | 13 | 11 | 65 |
| 12 | 91 | 15 | 8 | 9 | 73 |
| 13 hornostaivka | 106 | 19 | 11 | 7 | 75 |
| 14 | 112 | 25 | 15 | 8 | 70 |
| 15 beryslav, dam | 61 | 30 | 23 | 17 | 51 |

- tiles 01 and 02 (just below the dniprohes dam) behave like a river, not a drained lake: 70% and
  30% of their bed is still water, because the bed there is mostly the dnipro channel itself and
  the river still flows through it. the narrow stretch is "water remaining" by nature, not slow
  drying.
- the wide middle (03 to 09) dried almost completely: water down to 0 to 9%, and the fastest
  overgrowth (85 to 91% dense vegetation in 05, 08, 09 by 2026).
- the narrower downstream part (10 to 15) keeps more water (8 to 23%) and more bare sand, most in
  tile 15 near the dam: the restored river channel is a bigger share of a narrow bed, and the sandy
  shoals near the dam stay bare longer.
- check for lakes hidden inside the bed: water present in every july and august of 2024 to 2026
  covers 139 km². the large parts of it are long thin channels (1 to 5% of their bounding box is
  water), i.e. the dnipro and its side arms. the compact blobs are all 1.5 km² or smaller, so no
  separately dammed lake big enough to inflate "water remaining" turned up.
- separate water bodies, water km² in august 2023 / 2024 / 2025 / 2026:
  - bilozerskyi lyman (14.2): 14.2 / 14.2 / 12.4 / 10.6, shrinking since autumn 2025
  - enerhodar cooling pond (8.9): 8.7 / 8.2 / 7.8 / 6.4, shrinking
  - separate_water_3 (1.7): 0.9 / 0.4 / 0.2 / 0.1, almost gone. it was already only half water
    in may 2023, so it may be a shallow lake fed by the reservoir through groundwater.
  - other water (6.3): 4.5 / 2.7 / 2.6 / 2.5

## 7. disk use and runtimes

- `data/*/s2_v2`: 36 GB (34 GB pulled for 15 tiles at 2.3 to 2.5 GB each, 2.2 GB velykyi_luh copy).
  the estimate was ~37 GB.
- `data/*/baseline_v2` class maps: ~0.3 GB. `data/kakhovka_full` (jrc, regions, mosaics): 0.3 GB
- free on D: 154 GB at start, 107 GB at the end
- runtimes: jrc + regions + tiles a few minutes, pull 19.8 h, phase 1 ~15 min over all tiles,
  full-reservoir outputs 10 min. tests: 49 passed.

## what finished, what failed, what to check first

- finished: tasks 1 to 6. nothing pushed, main not touched, the old `s2/` and `baseline` outputs
  of velykyi_luh not changed.
- failed: only 2024-12 on tiles 02 to 05, because there is no imagery for it.
- check first:
  1. the strip and gif (`outputs/figures/baseline_v2_*_full_reservoir.*`): at 50 m the
     classes look right, but thin channels look thicker than they are.
  2. whether tiles 01 and 02 should count in "water remaining" at all. the jrc mask calls that
     stretch reservoir, but it's mostly the river below dniprohes. dropping them changes 2026-08
     water from 163 to ~139 km².
  3. lyman and cooling pond shrinking in 2025-26: worth a look at the true colour, could be real
     (leaky dams, evaporation) or a vegetation edge being read as land.
  4. the 2024-12 gap: could be filled from the last days of november or from sentinel-1 radar if
     that month matters.

---

# round 2 (2026-10-31): hygiene, water split, lake check, dynamic world, web prep, tests

same rules: branch scale-full-reservoir, nothing pushed, nothing under data/ deleted, earth
engine only for the dynamic world pull (task 4), one request at a time.

## r2.1 git hygiene

- ignored: `/data/`, `.venv/`, `*.tif` (except the explorer's slim copies in `explorer_data/`,
  on purpose), `*.pth`/`*.pt`, `mlflow.db`, `mlartifacts/`, `outputs/logs/`, caches. checked
  with `git check-ignore` and `git status --ignored`.
- biggest file ever committed: 8.1 MB (`outputs/figures/baseline_animation_velykyi_luh.gif`).
  whole history 113 MB. nothing near github's 100 MB limit.
- credential scan, working tree and all 13 commits (api keys, tokens, `AIza…`, `ghp_…`,
  private keys, service accounts, client secrets, passwords, `.env` files): nothing found.
  all 13 commits are by Vitlaii <nechaivi@gmail.com>.
- one finding: the earth engine project id was hardcoded in
  `src/config.py` (`GEE_PROJECT`) and has been in history since the first commit (08ca190),
  so it's already public on github. a project id is not a credential (earth engine still needs
  your own login), but if you'd rather not show it: read it from an env var with a
  `.env.example`, and note the old value stays in history (history not rewritten, as asked).

## r2.2 water remaining, split three ways

- (a) dnipro channel below dniprohes = water on the bed in tiles 01-02 (from the dniprohes dam
  down to where the reservoir widens, ~47.64 n). (b) separately dammed water = lyman, cooling
  pond, separate_water_3 and other ponds, water + ice. (c) rest of the bed = water on the bed in
  tiles 03-15. all from the existing class maps and regions (per-tile tables).
- note: (c) still includes the restored dnipro channel further downstream. it isn't split out
  because there's no line in the data between "river" and "leftover reservoir water" there.
- outputs: `outputs/tables/baseline_v2_water_split.csv` (monthly), split added to
  `baseline_v2_full_reservoir_august.md`, chart
  `outputs/figures/baseline_v2_water_split_full_reservoir.png`
- august values, km² (no august composite in 2019, 2020, 2022, the month list has july there):

  | month | (a) dnipro below dniprohes | (b) separate lakes and ponds | (c) rest of bed | total |
  |---|---|---|---|---|
  | 2021-08 | 63 | 29 | 2030 | 2122 |
  | 2023-08 | 28 | 28 | 355 | 411 |
  | 2024-08 | 23 | 25 | 187 | 236 |
  | 2025-08 | 24 | 23 | 130 | 177 |
  | 2026-08 | 24 | 20 | 139 | 183 |

- so of the 183 km² of "water remaining" in august 2026, 24 is the river reach below
  dniprohes and 20 is separate lakes. water actually left on the drained bed: 139 km².
- the spikes to ~1000 km² in spring 2024 are spring high water on the dnipro flooding the bed.

## r2.3 lake contact sheets

- `outputs/figures/baseline_v2_contact_bilozerskyi_lyman.png` and
  `..._contact_enerhodar_cooling_pond.png` (`scripts/lake_contact_sheet.py`): august 2021,
  2023, 2024, 2025, 2026, 10 m true colour, phase 1 water outline (orange) and jrc lake outline
  (white dashed).
- lyman: the shrinking is real. a pale band of dry shore appears along the whole edge in 2025
  and is wider in 2026. of the 3.6 km² not called water in 2026-08, all but 0.01 km² touches the
  shore. in 2025 there's also 0.17 km² of green patches inside the lake (algae bloom read as
  vegetation).
- cooling pond: also real, a dry rim appears from 2024 on. but in 2025-26 green patches in the
  middle of the pond (algae / floating plants) are read as vegetation: 0.15 km² in 2025, 0.92
  km² in 2026 of the 2.4 km² "not water". so the real loss in 2026 is ~1.5 km², not 2.5.
  this is the same algae problem mndwi was chosen to handle; it holds for most of the pond but
  not for the thickest patches.

## r2.4 second opinion: google dynamic world, august 2025

this is a second opinion, not ground truth. dynamic world is another model (a cnn trained on
hand-labelled sentinel-2 tiles), so agreement means the two maps tell the same story, not that
either is right. the 300 hand-labelled test points in velykyi_luh are still the only accuracy
measure.

- pulled with the existing `scripts/pull_dynamic_world.py` (most common label per pixel over
  the month), one tile at a time: 15 requests, 20 to 27 s each, ~6 min, no failures. august
  2025 has 22-24 dynamic world scenes on most tiles but only 5-7 on tiles 03-05, so the
  dynamic world map is noisier there. compared with `scripts/compare_dw_full.py`, full report in
  `outputs/tables/dynamic_world_full_reservoir.md`.
- crosswalk: water = water, bare = bare, our sparse + dense vegetation = dw trees, grass,
  shrub_and_scrub, flooded_vegetation, crops. our sparse/dense split (how green) and dw's
  trees/grass/shrub (what plant) don't line up, so they only meet at "vegetation". snow/ice and
  dw "built" left out (30.5 km²: embankments, the nuclear plant's edge of the cooling pond).
- agreement over 2106 km² scored: 90.9% (cohen's kappa 0.74). bed 91.0%, separate lakes and
  ponds 88.5%. per tile 83% (tile 01, small and mostly river edge) to 96%.
- confusion matrix, km² (rows phase 1, columns dynamic world):

  | phase 1 | water | bare | vegetation |
  |---|---|---|---|
  | water | 176.0 | 0.0 | 0.7 |
  | bare | 29.0 | 136.8 | 124.9 |
  | vegetation | 27.8 | 8.4 | 1602.9 |

- where they disagree:
  - our "bare" is the weak spot: dw agrees with only 47% of it. 125 km² of it dw calls
    vegetation (mostly shrub_and_scrub and crops): dry, thin plant cover in late summer whose
    ndvi falls under 0.3. the other direction is clean: of what dw calls bare, we call 94% bare.
    so phase 1 likely overstates bare and understates sparse cover in august.
  - water: when we say water, dw agrees 99.6%. but dw finds 233 km² of water vs our 177: 29 km²
    of our bare and 28 km² of our vegetation. those are wet mud and shallow edges, and channels
    with plants on the surface (dw "flooded_vegetation" is folded into vegetation, so these are
    pixels dw really calls open water). phase 1's mndwi > 0 cut is conservative on shallow,
    muddy water. dw water is higher in every tile.
  - dense vegetation: dw calls 73% of it trees. that fits the young willow and poplar forest
    reported on the bed, and it's a split phase 1 can't make.
  - dw calls 13-26% of our bare and sparse pixels "crops". there may be some farming on the
    bed, but more likely it's dw's guess for regular, patchy plant cover, so treat it with care.

## r2.5 published reservoir areas vs our 2,106 km² footprint

| source | figure | vs ours |
|---|---|---|
| wikipedia, encyclopedia of ukraine: area at normal water level | 2,155 km² | ours 2.3% smaller |
| oreshchenko (ukrainian hydrometeorological institute, 2023), sentinel-2: before the breach | 2,061 km² | ours 2.2% larger |
| lviv polytechnic study, landsat 8-9 30 m: water on 14 nov 2022 | 2,099.5 km² | ours 0.3% larger |

- ours is the jrc pixels with water >= 50% of 1984-2021, connected to the main body (lyman,
  cooling pond and other separate lakes not counted). it sits inside the published range, and
  the 2,155 figure is the area at full design level, which the reservoir didn't always reach.
- after the collapse, same definitions as close as we can get (our bed water, monthly
  composite vs their single dates):
  - landsat study: 256.7 km² on 6 sep 2023, ours 249 km² in 2023-09 (bed incl. river reach)
  - landsat study: 868.5 km² on 9 apr 2024, ours 889 km² in 2024-04 (spring high water)
  - oreshchenko gives 123.7 km² for the river channel itself (~6% of the reservoir)
- one paper (earthdoc 2023) gives 1.63 km² of water in sep 2023. it disagrees with every other
  source and with the images, probably a different definition, so it isn't used.

sources:
- https://en.wikipedia.org/wiki/Kakhovka_Reservoir
- https://www.encyclopediaofukraine.com/pages%5CK%5CA%5CKakhovkaReservoir.htm
- https://uhmi.org.ua/conf/conference_of_young_scientists_2023/ua/book_of_abstracts_ua/Draining_of_the_Kahovka_water_reservoi_caused_by_the_russian_blowing_of_the_hydroelectric_plant_dam.html
- https://ena.lpnu.ua/handle/ntb/118529
- https://www.earthdoc.org/content/papers/10.3997/2214-4609.2023520170

## r2.6 web overlays

- `outputs/web/classes_<month>.png` for 12 months (2021-07, 2023-05, -06, -07, -08, -10,
  2024-04, -08, 2025-04, -08, 2026-04, -08) and `outputs/web/overlays.json` (lat/lon bounds,
  palette, class names, month list). `scripts/export_web_overlays.py`, 46 s.
- stitched from the 10 m tile maps, classes only inside the jrc footprint (transparent outside),
  reprojected to web mercator at 25 m (~17 m on the ground) so a leaflet `imageOverlay` with
  the json bounds lines up without any extra projection step. 8-bit palette pngs.
- 11.3 MB in total (0.2 to 1.4 MB each), 9316 x 7600 px. checked: the lyman and the cooling pond
  centres fall on water pixels, a point in nikopol falls outside the footprint.

## r2.7 tests and ci

- new `tests/test_full_outputs.py`: tile boxes sit on the 10 m grid inside their downloads and
  are whole 50 m mosaic pixels, boxes don't overlap and their areas add up, mosaic size and
  paste position, the web stitcher puts two fake tiles in the right place and keeps the
  footprint mask, and the water split counts lake ice as water but bed snow not.
- added to `tests/test_index_classifier.py`: snow season edges (march and november are winter,
  october and april aren't), dark winter water stays water, output keeps the image shape. the
  synthetic pixel and snow rule tests were already there.
- 60 tests pass (11 new). none of them reads `data/`, so they run on github without the data.
- `.github/workflows/tests.yml` already existed (pytest on every push and pull request, no earth
  engine, no secrets), so it was left as it is.

## round 2 summary

- finished: all 7 tasks. nothing pushed, nothing under `data/` deleted or changed (new files
  only: `data/kakhovka_XX/dynamic_world/dw_2025-08.tif`, 15 files, ~3 MB in total), earth engine used only for
  the dynamic world pull, one request at a time.
- failed: nothing. the springer article on the reservoir (doi 10.1007/s42452-025-07404-4) is
  behind a login, so it isn't in the comparison.
- runtimes: dynamic world pull ~6 min, comparison 40 s, web export 46 s, outputs rebuild 1.5 min,
  tests 6 s.
- check first:
  1. phase 1 "bare" in late summer: dw says ~40% of it is thin vegetation. worth a few hand labels
     on bare pixels in august to see who's right before quoting the bare area.
  2. the gee project id in `src/config.py` (see r2.1), if it matters to you.
  3. shallow and muddy water: phase 1 likely undercounts water by 30-50 km² against dw.

# round 3 (2026-11-02)

## r3.1 earth engine project id

- `src/config.py` now reads `GEE_PROJECT` from the environment or from `.env` at the repo root
  (`.env` is gitignored, `.env.example` documents it). default when unset: `None`, so earth
  engine uses the project saved with `earthengine set_project`. a local `.env` with the old
  value was created so the pull scripts keep working on this machine.
- the id no longer appears anywhere in the working tree, but it stays in git history (commit
  08ca190), history not rewritten.

## r3.2 pre-push checklist

`python scripts/prepush_check.py` (read-only, ~30 s, exits 1 on a failure). run on 2026-11-02:

1. nothing under `data/` tracked, no `.env` tracked: ok
2. 287 tracked files, 120 MB. largest: the two velykyi_luh gifs (8.1 and 7.9 MB), then the full
   reservoir gif (3.4 MB), app screenshots and figures (1.5-2.9 MB), web overlays (1.1-1.5 MB).
   nothing over 20 MB: ok
3. secrets in tracked files and all 20 commits: 0 new. 3 known: a made-up project id in
   `tests/test_config.py` (and its commit), and the old earth engine project id in 08ca190
4. one author (Vitlaii), no co-author lines: ok

## r4.1 validation sample, photo-matched

the first sample (`validation_aug2025_*`, still in data/labels/) showed every point in august
2025, but esri world imagery is a patchwork of photos from 2020 to 2026: at 41 of 150 points the
photo was from before the collapse (full lake), so photo and sentinel-2 chip didn't match. the
test-area labels worked because their sample took the sentinel-2 month from the photo date.

new sample (`validation_matched_*`): esri's photo date patches (metadata layers 4 and 5, cached in
`data/labels/esri_photo_dates.geojson`) are drawn onto every tile, and only bed pixels with a
photo from july 2023 on, april to october, are sampled. that's 1,330 of 2,106 km². each point is
stratified by and compared with the phase 1 class of its photo month. the dates match esri's
per-point lookup at all 150 points. photo months: 2023 37 points, 2024 97, 2025 16. no corrected
area estimates any more, the points are from different months.
