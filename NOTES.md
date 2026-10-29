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
