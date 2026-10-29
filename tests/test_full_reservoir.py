# full-reservoir regions and tiling on small made-up masks

import numpy as np

from src.data.full_reservoir import choose_tiles, label_regions
from src.data.reservoir import OTHER_WATER, RESERVOIR_BED


def test_regions_bed_dammed_lake_and_far_pond():
    occ = np.zeros((200, 200), dtype="uint8")
    occ[20:120, 20:160] = 90      # the reservoir
    occ[121:130, 60:70] = 40      # dry dam strip (water < 50% of the time)
    occ[131:160, 50:90] = 95      # lake behind the dam, cut off from the reservoir
    occ[110:180, 155:158] = 80    # thin channel joined to the reservoir: part of the bed
    occ[195:200, 0:5] = 99        # pond, too small to keep at all (25 px)
    codes, bodies = label_regions(occ, pixel_m=30, min_pixels=50, separate_min_km2=0.5)
    assert codes[50, 50] == RESERVOIR_BED
    assert codes[170, 156] == RESERVOIR_BED
    assert codes[140, 70] == 10 and len(bodies) == 1
    assert bodies[0]["km2"] == 29 * 40 * 9e-4
    assert codes[197, 2] == 0
    assert codes[125, 65] == 0


def test_small_or_far_lakes_are_other_water():
    occ = np.zeros((300, 300), dtype="uint8")
    occ[0:100, 0:100] = 90        # reservoir
    occ[105:115, 0:20] = 90       # close but under 1 km2 (200 px * 0.0009 = 0.18 km2)
    occ[250:300, 250:300] = 90    # 2.25 km2 but ~4.5 km away
    codes, bodies = label_regions(occ, pixel_m=30, min_pixels=50)
    assert bodies == []
    assert codes[110, 10] == OTHER_WATER and codes[270, 270] == OTHER_WATER


def test_tiles_cover_every_bed_pixel():
    bed = np.zeros((100, 100), bool)
    bed[10:20, 5:95] = True
    bed[20:90, 80:90] = True
    tw, th, _, _, corners = choose_tiles(bed, pixel_m=1000, sizes_km=((30, 30), (20, 45)))
    covered = np.zeros_like(bed)
    for r0, c0 in corners:
        covered[max(r0, 0):r0 + th, max(c0, 0):c0 + tw] = True
    assert covered[bed].all()
    assert len(corners) <= 6
