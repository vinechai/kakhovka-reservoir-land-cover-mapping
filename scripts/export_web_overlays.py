# phase 1 class maps for the whole reservoir as small palette pngs for a web map: 12 key months,
# stitched from the 15 tiles at 10 m, classes inside the jrc footprint only (transparent outside),
# reprojected to web mercator so a leaflet image overlay with plain lat/lon bounds lines up.
# writes outputs/web/classes_<month>.png, a half-size copy classes_<month>_half.png (phones often
# can't load textures wider than 4096 or 8192 px) and outputs/web/overlays.json. for the story
# page's animation and month explorer it also writes every month at 100 m to
# outputs/web/months/classes_<month>.png and the monthly bed totals to outputs/web/series.json.
#
# usage: python scripts/export_web_overlays.py [--method baseline_v3]

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
import rasterio
from PIL import Image
from pyproj import Transformer
from rasterio.transform import from_origin
from rasterio.warp import Resampling, calculate_default_transform, reproject
from rasterio.windows import from_bounds

from src.config import CRS, DATA_DIR, ROOT, TILE_UTM_BOXES
from src.palette import COLORS, LABELS, NODATA_COLOR

MONTHS = ["2021-07", "2023-05", "2023-06", "2023-07", "2023-08", "2023-10",
          "2024-04", "2024-08", "2025-04", "2025-08", "2026-04", "2026-08"]
OUT = ROOT / "outputs" / "web"
METHOD = "baseline_v3"
RES = 25  # web mercator metres, ~17 m on the ground at 47 n
OUTSIDE = 255
# class raster codes (see index_classifier) -> palette colours; OUTSIDE is transparent
CODES = {0: ("nodata", NODATA_COLOR), 1: ("water", COLORS["water"]), 2: ("bare", COLORS["bare"]),
         3: ("sparse_veg", COLORS["sparse_veg"]), 4: ("snow_ice", COLORS["snow_ice"]),
         5: ("dense_veg", COLORS["dense_veg"])}

X0 = min(b[0] for b in TILE_UTM_BOXES.values())
Y0 = min(b[1] for b in TILE_UTM_BOXES.values())
X1 = max(b[2] for b in TILE_UTM_BOXES.values())
Y1 = max(b[3] for b in TILE_UTM_BOXES.values())


def stitch(month: str) -> np.ndarray:
    """10 m classes for the whole reservoir on the utm grid, OUTSIDE beyond the footprint."""
    out = np.full(((Y1 - Y0) // 10, (X1 - X0) // 10), OUTSIDE, dtype="uint8")
    for tile, box in TILE_UTM_BOXES.items():
        d = DATA_DIR / tile
        with rasterio.open(d / "regions.tif") as src:
            r = src.read(1, window=from_bounds(*box, src.transform))
        f = d / METHOD / f"class_{month}.tif"
        if not f.exists():  # no scenes at all over this tile that month (december 2024)
            c = np.zeros_like(r)
        else:
            with rasterio.open(f) as src:
                c = src.read(1, window=from_bounds(*box, src.transform))
        r0, c0 = (Y1 - box[3]) // 10, (box[0] - X0) // 10
        tile_out = out[r0:r0 + c.shape[0], c0:c0 + c.shape[1]]
        tile_out[r > 0] = c[r > 0]
    return out


def palette() -> list[int]:
    pal = [0] * 768
    for code, (_, hexcol) in CODES.items():
        pal[3 * code:3 * code + 3] = [int(hexcol[i:i + 2], 16) for i in (1, 3, 5)]
    return pal


def save_png(arr: np.ndarray, f: Path) -> int:
    img = Image.fromarray(np.ascontiguousarray(arr), mode="P")
    img.putpalette(palette())
    img.save(f, optimize=True, transparency=OUTSIDE)
    return f.stat().st_size


def series() -> list[dict]:
    """monthly km² per class on the reservoir bed, for the story page chart."""
    t = pd.read_csv(ROOT / "outputs" / "tables" / f"{METHOD}_full_reservoir.csv", dtype={"month": str})
    t = t[t.region == "reservoir_bed"].sort_values("month")
    cols = ["water", "bare", "sparse_veg", "dense_veg", "snow_ice", "nodata"]
    return [{"month": r.month, **{c: round(float(getattr(r, f"{c}_km2")), 1) for c in cols},
             "complete": bool(r.complete), "usable": bool(r.usable),
             "post_collapse": bool(r.post_collapse)} for r in t.itertuples()]


def main():
    global METHOD
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default=METHOD)
    METHOD = ap.parse_args().method
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "months").mkdir(exist_ok=True)
    src_tf = from_origin(X0, Y1, 10, 10)
    w, h = (X1 - X0) // 10, (Y1 - Y0) // 10
    dst_tf, dw, dh = calculate_default_transform(CRS, "EPSG:3857", w, h, X0, Y0, X1, Y1,
                                                 resolution=RES)
    west, north = dst_tf.c, dst_tf.f
    east, south = west + dw * RES, north - dh * RES
    to_ll = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)
    (lon0, lat0), (lon1, lat1) = to_ll.transform(west, south), to_ll.transform(east, north)
    files, half_files, small_files, total = {}, {}, {}, 0
    months = [r["month"] for r in series()]
    for m in months:
        merc = np.full((dh, dw), OUTSIDE, dtype="uint8")
        reproject(stitch(m), merc, src_transform=src_tf, src_crs=CRS, dst_transform=dst_tf,
                  dst_crs="EPSG:3857", resampling=Resampling.nearest, src_nodata=OUTSIDE,
                  dst_nodata=OUTSIDE)
        total += save_png(merc[::4, ::4], OUT / "months" / f"classes_{m}.png")
        small_files[m] = f"months/classes_{m}.png"
        if m not in MONTHS:
            continue
        for arr, suffix, store in ((merc, "", files), (merc[::2, ::2], "_half", half_files)):
            f = OUT / f"classes_{m}{suffix}.png"
            total += save_png(arr, f)
            store[m] = f.name
            print(f"{f.name}: {f.stat().st_size / 1e6:.1f} MB")
    meta = {
        "description": "phase 1 (index threshold) land cover classes, whole former kakhovka "
                       "reservoir, inside the jrc footprint (water >= 50% of 1984-2021)",
        "crs": "EPSG:3857 pixels; bounds are lat/lon for a leaflet image overlay",
        "bounds": [[round(lat0, 6), round(lon0, 6)], [round(lat1, 6), round(lon1, 6)]],
        "size_px": [dw, dh], "pixel_m_mercator": RES,
        "classes": {str(code): {"name": n, "label": LABELS.get(n, "No clear view"), "color": col}
                    for code, (n, col) in CODES.items()},
        "transparent_index": OUTSIDE,
        "months": files,
        "months_half": half_files, "size_px_half": [(dw + 1) // 2, (dh + 1) // 2],
        "months_small": small_files, "size_px_small": [(dw + 3) // 4, (dh + 3) // 4],
        "method": METHOD,
    }
    (OUT / "series.json").write_text(json.dumps(series()), encoding="utf-8")
    (OUT / "overlays.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"total {total / 1e6:.1f} MB, {dw} x {dh} px, bounds {meta['bounds']}")


if __name__ == "__main__":
    main()
