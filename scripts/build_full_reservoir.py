# regions and ~490 km2 tiles for the whole reservoir, from the 30 m jrc mask (pull_full_jrc.py).
#
# step 1 (no tiles in config yet): writes data/kakhovka_full/regions_30m.tif + bodies.json and
#         prints the tile definitions to paste into src/config.py
# step 2 (tiles in config): writes data/<tile>/regions.tif + regions.geojson for every tile, with
#         each pixel owned by exactly one tile so totals over tiles never count anything twice
#
# usage: python scripts/build_full_reservoir.py

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import shapes
from rasterio.transform import from_origin, xy
from rasterio.warp import Resampling, reproject, transform, transform_bounds
from shapely.geometry import shape

from src.config import (
    AREAS, CRS, DATA_DIR, FULL_RESERVOIR_TILES, FULL_SEPARATE_WATER_BODIES, SCALE,
    TILE_UTM_BOXES, area_dir,
)
from src.data.full_reservoir import choose_tiles, label_regions
from src.data.gee import area_grid
from src.data.reservoir import OTHER_WATER, RESERVOIR_BED

FULL = DATA_DIR / "kakhovka_full"
TILE_SIZES_KM = ((22, 22), (25, 19.5), (19.5, 25), (28, 17.5), (17.5, 28))
DAM = (33.372, 46.778)  # former kakhovka dam, tiles are numbered from upstream to here
TOWNS = {  # approximate, only used to describe tiles
    "Zaporizhzhia": (35.14, 47.84), "Vasylivka": (35.27, 47.44), "Dniprorudne": (34.98, 47.38),
    "Enerhodar": (34.66, 47.50), "Marhanets": (34.63, 47.64), "Nikopol": (34.39, 47.57),
    "Kamianka-Dniprovska": (34.42, 47.48), "Velyka Lepetykha": (33.94, 47.16),
    "Hornostaivka": (33.73, 47.00), "Beryslav": (33.43, 46.84), "Nova Kakhovka": (33.37, 46.76),
}


def to_lonlat(x, y):
    lon, lat = transform(CRS, "EPSG:4326", [x], [y])
    return lon[0], lat[0]


def step1():
    with rasterio.open(FULL / "jrc_occurrence_30m.tif") as src:
        occ, profile, tr = src.read(1), src.profile, src.transform
    codes, bodies = label_regions(occ, 30)
    named = {}
    for name, (lon, lat) in FULL_SEPARATE_WATER_BODIES.items():
        x, y = transform("EPSG:4326", CRS, [lon], [lat])
        r, c = rasterio.transform.rowcol(tr, x[0], y[0])
        named[int(codes[r, c])] = name
    for i, b in enumerate(bodies):
        b["name"] = named.get(b["code"], f"separate_water_{i + 1}")
        b["lon"], b["lat"] = to_lonlat(*xy(tr, b["row"], b["col"]))
    profile.update(nodata=None, dtype="uint8")
    with rasterio.open(FULL / "regions_30m.tif", "w", **profile) as dst:
        dst.write(codes, 1)
    (FULL / "bodies.json").write_text(json.dumps(bodies, indent=1))
    print(f"reservoir bed {(codes == RESERVOIR_BED).sum() * 9e-4:.1f} km2, "
          f"other water {(codes == OTHER_WATER).sum() * 9e-4:.1f} km2")
    for b in bodies:
        print(f"  {b['name']} (code {b['code']}): {b['km2']:.1f} km2 at {b['lat']:.3f} N, {b['lon']:.3f} E")

    # tile search on a 300 m version (a coarse cell counts if any 30 m bed pixel is in it)
    bed = codes == RESERVOIR_BED
    f = 10
    h, w = (bed.shape[0] // f) * f, (bed.shape[1] // f) * f
    coarse = bed[:h, :w].reshape(h // f, f, w // f, f).any(axis=(1, 3))
    tw, th, _, _, corners = choose_tiles(coarse, 300, TILE_SIZES_KM, step_km=1.2)
    tiles = []
    for r0, c0 in corners:
        x0, y1 = tr.c + c0 * 300, tr.f - r0 * 300
        box = (x0, y1 - th * 300, x0 + tw * 300, y1)
        rr, cc = np.nonzero(bed[max(r0, 0) * f:(r0 + th) * f, max(c0, 0) * f:(c0 + tw) * f])
        cx, cy = xy(tr, rr.mean() + max(r0, 0) * f, cc.mean() + max(c0, 0) * f)
        lon, lat = to_lonlat(cx, cy)
        tiles.append({"box": box, "bed_km2": len(rr) * 9e-4, "lon": lon, "lat": lat,
                      "dam_km": float(np.hypot(lon - DAM[0], (lat - DAM[1]) * 1.5))})
    tiles.sort(key=lambda t: -t["dam_km"])
    print(f"\n{len(tiles)} tiles of {tw * 0.3:.1f} x {th * 0.3:.1f} km; paste into src/config.py:\n")
    print("FULL_RESERVOIR_TILES = {")
    for i, t in enumerate(tiles, 1):
        town = min(TOWNS, key=lambda k: np.hypot(TOWNS[k][0] - t["lon"], TOWNS[k][1] - t["lat"]))
        bbox = tuple(round(v, 5) for v in transform_bounds(CRS, "EPSG:4326", *t["box"]))
        print(f'    "kakhovka_{i:02d}": Area("kakhovka_{i:02d}", "full reservoir tile {i}, near '
              f'{town}, ~{t["bed_km2"]:.0f} km2 of bed", {bbox}),')
    print("}")
    print("TILE_UTM_BOXES = {")
    for i, t in enumerate(tiles, 1):
        print(f'    "kakhovka_{i:02d}": {tuple(round(v) for v in t["box"])},')
    print("}")


def step2():
    with rasterio.open(FULL / "regions_30m.tif") as src:
        codes, src_tr, src_crs = src.read(1), src.transform, src.crs
    bodies = json.loads((FULL / "bodies.json").read_text())
    names = {RESERVOIR_BED: "reservoir_bed", OTHER_WATER: "other_water",
             **{b["code"]: b["name"] for b in bodies}}
    totals = {}
    for name, (x0, y0, x1, y1) in TILE_UTM_BOXES.items():
        area = AREAS[name]
        gx, gy, w, h = area_grid(area.bbox)
        tr = from_origin(gx, gy, SCALE, SCALE)
        reg = np.zeros((h, w), dtype="uint8")
        reproject(codes, reg, src_transform=src_tr, src_crs=src_crs, dst_transform=tr,
                  dst_crs=CRS, resampling=Resampling.nearest)
        # ownership: only pixels whose centre is inside this tile's box count for this tile
        cols = gx + (np.arange(w) + 0.5) * SCALE
        rows = gy - (np.arange(h) + 0.5) * SCALE
        own = ((rows >= y0) & (rows < y1))[:, None] & ((cols >= x0) & (cols < x1))[None, :]
        reg[~own] = 0
        d = area_dir(name)
        profile = {"driver": "GTiff", "width": w, "height": h, "count": 1, "dtype": "uint8",
                   "crs": CRS, "transform": tr, "compress": "deflate", "tiled": True}
        with rasterio.open(d / "regions.tif", "w", **profile) as dst:
            dst.write(reg, 1)
        geoms = [(shape(g), int(v)) for g, v in shapes(reg, mask=reg > 0, transform=tr)]
        gdf = gpd.GeoDataFrame({"code": [v for _, v in geoms], "geometry": [g for g, _ in geoms]},
                               crs=CRS).dissolve("code").reset_index()
        gdf["name"] = gdf.code.map(names)
        gdf["area_km2"] = gdf.area / 1e6
        gdf.to_crs("EPSG:4326").to_file(d / "regions.geojson", driver="GeoJSON")
        line = ", ".join(f"{n} {a:.1f}" for n, a in zip(gdf.name, gdf.area_km2))
        print(f"{name}: {line} km2")
        for n, a in zip(gdf.name, gdf.area_km2):
            totals[n] = totals.get(n, 0) + a
    print("\ntotal over tiles: " + ", ".join(f"{n} {a:.1f}" for n, a in totals.items()) + " km2")


def main():
    argparse.ArgumentParser().parse_args()
    FULL.mkdir(parents=True, exist_ok=True)
    if not FULL_RESERVOIR_TILES:
        step1()
    else:
        step2()


if __name__ == "__main__":
    main()
