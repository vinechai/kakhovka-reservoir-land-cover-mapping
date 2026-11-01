# draws the validation sample for the whole reservoir: 150 random points on the reservoir bed,
# stratified by the august 2025 phase 1 class (about the same number per class), at least 300 m
# apart. writes data/labels/validation_aug2025_{points,strata,sizes}. refuses to overwrite an
# existing sample, so labels never end up pointing at different points.
#
# usage: python scripts/sample_validation_points.py

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import xy
from rasterio.warp import transform as warp_transform

from src.config import CRS, DATA_DIR, TILE_UTM_BOXES
from src.labeling import validation as v


def candidates() -> tuple[dict[str, np.ndarray], dict[str, int]]:
    """per phase 1 class: (x, y, tile number, row, col) of every bed pixel, and pixel counts."""
    parts = {name: [] for name in v.PHASE1.values()}
    for t, tile in enumerate(TILE_UTM_BOXES):
        d = DATA_DIR / tile
        with rasterio.open(d / "regions.tif") as src:
            bed = src.read(1) == 1  # already cut to the tile's own box
            transform = src.transform
        with rasterio.open(d / "baseline_v2" / f"class_{v.MONTH}.tif") as src:
            cls = src.read(1)
        for code, name in v.PHASE1.items():
            rr, cc = np.nonzero(bed & (cls == code))
            xs, ys = xy(transform, rr, cc)
            parts[name].append(np.column_stack([xs, ys, np.full(len(rr), t), rr, cc]))
    cands = {k: np.vstack(p) for k, p in parts.items()}
    return cands, {k: len(c) for k, c in cands.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--min-dist", type=float, default=300.0, help="metres between points")
    ap.add_argument("--seed", type=int, default=2025)
    args = ap.parse_args()
    if v.path("points").exists():
        sys.exit(f"{v.path('points')} already exists, not overwriting it")

    cands, sizes = candidates()
    per = v.allocate_equal(args.n, list(v.PHASE1.values()))
    print("bed pixels per phase 1 class:", sizes, "\npoints per class:", per)
    df = v.pick(cands, per, args.min_dist, args.seed)
    df.columns = ["stratum", "x", "y", "tile", "row", "col"]
    tiles = list(TILE_UTM_BOXES)
    df["tile"] = [tiles[int(t)] for t in df.tile]
    df[["row", "col"]] = df[["row", "col"]].astype(int)
    lon, lat = warp_transform(CRS, "EPSG:4326", df.x.tolist(), df.y.tolist())
    df["lon"], df["lat"] = np.round(lon, 6), np.round(lat, 6)
    # shuffle, so the labeller doesn't get all water first; then number the points
    df = df.sample(frac=1, random_state=args.seed).reset_index(drop=True)
    df.insert(0, "point_id", range(len(df)))

    v.LABELS_DIR.mkdir(parents=True, exist_ok=True)
    df[["point_id", "tile", "row", "col", "x", "y", "lon", "lat"]].to_csv(v.path("points"),
                                                                          index=False)
    df[["point_id", "stratum"]].to_csv(v.path("strata"), index=False)
    v.write_sizes(sizes)
    print(f"wrote {len(df)} points to {v.path('points')}")
    print(df.stratum.value_counts().to_string())


if __name__ == "__main__":
    main()
