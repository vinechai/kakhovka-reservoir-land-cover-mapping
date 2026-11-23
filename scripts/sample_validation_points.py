# draws the validation sample for the whole reservoir: 150 random points on the reservoir bed,
# each judged in the month its esri high-res photo was taken, so the photo and the sentinel-2
# chip show the same moment. only bed pixels with a photo from july 2023 on, april to october,
# are used (winter photos show snow or bare branches). points are stratified by the phase 1
# class of that month (about the same number per class), at least 300 m apart.
# writes data/labels/validation_matched_{points,strata,sizes}, and caches esri's photo date
# patches in data/labels/esri_photo_dates.geojson. refuses to overwrite an existing sample.
#
# usage: python scripts/sample_validation_points.py

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import xy
from rasterio.warp import transform as warp_transform

from src.config import AREAS, CRS, DATA_DIR, POST_COLLAPSE_MONTHS, TILE_UTM_BOXES
from src.labeling import validation as v
from src.labeling.imagery import esri_date_polygons, rasterize_dates

DATES_FILE = v.LABELS_DIR / "esri_photo_dates.geojson"
FIRST_MONTH = "2023-07"  # the june 2023 composite mixes the full lake and the drained bed
SUMMER = range(4, 11)
KEEP = 0.02  # share of eligible pixels kept as candidates, the same everywhere


def photo_dates() -> list[dict]:
    if DATES_FILE.exists():
        return json.loads(DATES_FILE.read_text())["features"]
    feats = {}
    for tile in TILE_UTM_BOXES:
        print(f"  esri photo dates, {tile}")
        for f in esri_date_polygons(AREAS[tile].bbox):
            key = (f["properties"]["layer"], f["properties"]["date"], json.dumps(f["geometry"]))
            feats[key] = f
    v.LABELS_DIR.mkdir(parents=True, exist_ok=True)
    DATES_FILE.write_text(json.dumps({"type": "FeatureCollection", "features": list(feats.values())}))
    return list(feats.values())


def eligible_month(dates: np.ndarray) -> np.ndarray:
    """'YYYY-MM' where the photo date can be used, '' elsewhere."""
    month = np.char.add(np.char.add((dates // 10000).astype(str), "-"),
                        np.char.zfill(((dates // 100) % 100).astype(str), 2))
    ok = np.isin(month, POST_COLLAPSE_MONTHS) & (month >= FIRST_MONTH) & \
        np.isin((dates // 100) % 100, list(SUMMER))
    return np.where(ok, month, "")


def candidates(feats: list[dict], seed: int):
    """per phase 1 class: (x, y, tile number, row, col, photo date) of a random KEEP share of the
    eligible bed pixels, and the pixel counts of all eligible ones (the stratum sizes)."""
    rng = np.random.default_rng(seed)
    parts = {name: [] for name in v.PHASE1.values()}
    sizes = dict.fromkeys(v.PHASE1.values(), 0)
    per_month = {}
    for t, tile in enumerate(TILE_UTM_BOXES):
        d = DATA_DIR / tile
        with rasterio.open(d / "regions.tif") as src:
            bed = src.read(1) == 1  # already cut to the tile's own box
            transform, shape = src.transform, src.shape
        dates = rasterize_dates(feats, transform, shape, CRS)
        month = eligible_month(dates)
        month[~bed] = ""
        for m in np.unique(month[month != ""]):
            here = month == m
            with rasterio.open(d / "baseline_v2" / f"class_{m}.tif") as src:
                cls = src.read(1)
            for code, name in v.PHASE1.items():
                sel = here & (cls == code)
                n = int(sel.sum())
                sizes[name] += n
                per_month[m] = per_month.get(m, 0) + n
                rr, cc = np.nonzero(sel)
                keep = rng.random(len(rr)) < KEEP
                rr, cc = rr[keep], cc[keep]
                xs, ys = xy(transform, rr, cc)
                parts[name].append(np.column_stack([xs, ys, np.full(len(rr), t), rr, cc,
                                                    dates[rr, cc]]))
    cands = {k: np.vstack(p) for k, p in parts.items()}
    return cands, sizes, per_month


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--min-dist", type=float, default=300.0, help="metres between points")
    ap.add_argument("--seed", type=int, default=2025)
    args = ap.parse_args()
    if v.path("points").exists():
        sys.exit(f"{v.path('points')} already exists, not overwriting it")

    feats = photo_dates()
    cands, sizes, per_month = candidates(feats, args.seed)
    bed_px = sum(int((rasterio.open(DATA_DIR / t / "regions.tif").read(1) == 1).sum())
                 for t in TILE_UTM_BOXES)
    print(f"bed with a usable photo: {sum(sizes.values()) / 1e4:.0f} of {bed_px / 1e4:.0f} km²")
    print("km² per photo month:", {m: round(n / 1e4) for m, n in sorted(per_month.items())})
    per = v.allocate_equal(args.n, list(v.PHASE1.values()))
    print("pixels per phase 1 class:", sizes, "\npoints per class:", per)
    df = v.pick(cands, per, args.min_dist, args.seed)
    df.columns = ["stratum", "x", "y", "tile", "row", "col", "date"]
    tiles = list(TILE_UTM_BOXES)
    df["tile"] = [tiles[int(t)] for t in df.tile]
    df[["row", "col", "date"]] = df[["row", "col", "date"]].astype(int)
    df["photo_date"] = [f"{d // 10000}-{(d // 100) % 100:02d}-{d % 100:02d}" for d in df.date]
    df["month"] = df.photo_date.str[:7]
    lon, lat = warp_transform(CRS, "EPSG:4326", df.x.tolist(), df.y.tolist())
    df["lon"], df["lat"] = np.round(lon, 6), np.round(lat, 6)
    # shuffle, so the labeller doesn't get all water first; then number the points
    df = df.sample(frac=1, random_state=args.seed).reset_index(drop=True)
    df.insert(0, "point_id", range(len(df)))

    df[["point_id", "tile", "row", "col", "x", "y", "lon", "lat", "month", "photo_date"]] \
        .to_csv(v.path("points"), index=False)
    df[["point_id", "stratum"]].to_csv(v.path("strata"), index=False)
    v.write_sizes(sizes)
    print(f"wrote {len(df)} points to {v.path('points')}")
    print(df.stratum.value_counts().to_string())
    print(df.month.value_counts().sort_index().to_string())


if __name__ == "__main__":
    main()
