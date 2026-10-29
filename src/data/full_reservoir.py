# regions and tiles for the whole reservoir, worked out once on the 30 m jrc mask so every tile
# labels things the same way (in a single tile the biggest water body isn't always the reservoir).

from __future__ import annotations

import numpy as np
from scipy import ndimage

from src.data.reservoir import OTHER_WATER, OUTSIDE, RESERVOIR_BED

EIGHT = np.ones((3, 3), bool)


def label_regions(occurrence: np.ndarray, pixel_m: float, occurrence_min: int = 50,
                  min_pixels: int = 500, separate_min_km2: float = 1.0, near_km: float = 2.0):
    """reservoir bed / separately dammed water bodies / other water from jrc occurrence.

    water seen >= occurrence_min % of the time, blobs under min_pixels dropped (same as the test
    area). everything connected to the biggest water body is the reservoir bed. water bodies not
    connected to it, >= separate_min_km2 and within near_km, are separately dammed lakes (their
    dam shows as dry land, codes 10, 11, ... by size). everything else is other water.
    returns (codes array, list of dicts for the separate bodies)."""
    water = (occurrence >= occurrence_min) & (occurrence <= 100)
    lab, _ = ndimage.label(water, EIGHT)
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    water &= sizes[lab] >= min_pixels
    sizes[sizes < min_pixels] = 0

    px_km2 = pixel_m ** 2 / 1e6
    main = int(sizes.argmax())
    dist_km = ndimage.distance_transform_edt(lab != main) * pixel_m / 1000

    codes = np.full(occurrence.shape, OUTSIDE, dtype="uint8")
    codes[water] = OTHER_WATER
    codes[lab == main] = RESERVOIR_BED
    bodies = []
    for p in np.argsort(-sizes):
        if p in (0, main) or sizes[p] * px_km2 < separate_min_km2:
            continue
        mask = lab == p
        if dist_km[mask].min() > near_km:
            continue
        code = 10 + len(bodies)
        codes[mask] = code
        rr, cc = np.nonzero(mask)
        bodies.append({"code": code, "km2": float(mask.sum() * px_km2),
                       "row": float(rr.mean()), "col": float(cc.mean())})
    return codes, bodies


def choose_tiles(bed: np.ndarray, pixel_m: float, sizes_km=((22, 22),), step_km: float = 1.0):
    """smallest set of grid tiles (in pixel units of `bed`) that covers every bed pixel, trying
    each tile size and grid offset. returns (tile_w_px, tile_h_px, offset_col, offset_row,
    list of (row0, col0) tile corners)."""
    best = None
    rr, cc = np.nonzero(bed)
    for w_km, h_km in sizes_km:
        tw, th = round(w_km * 1000 / pixel_m), round(h_km * 1000 / pixel_m)
        step = max(1, round(step_km * 1000 / pixel_m))
        for oc in range(0, tw, step):
            for orow in range(0, th, step):
                tiles = set(zip((rr + orow) // th, (cc + oc) // tw))
                if best is None or len(tiles) < len(best[4]):
                    best = (tw, th, oc, orow,
                            sorted((r * th - orow, c * tw - oc) for r, c in tiles))
    return best
