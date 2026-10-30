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
