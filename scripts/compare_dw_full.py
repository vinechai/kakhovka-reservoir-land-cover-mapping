# second opinion on phase 1: google dynamic world (most common label of each pixel over the month)
# vs our phase 1 classes for august 2025, over the whole jrc footprint of the reservoir. dynamic
# world is another model, not ground truth: agreement says the two maps tell the same story,
# not that either is right. writes outputs/tables/dynamic_world_full_reservoir_v3.md for the
# current maps (baseline_v3), dynamic_world_full_reservoir.md for --method baseline_v2.
#
# needs: python scripts/pull_dynamic_world.py --area kakhovka_XX --months 2025-08 for each tile
# usage: python scripts/compare_dw_full.py

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds

from scripts.pull_dynamic_world import DW_CLASSES
from src.config import DATA_DIR, ROOT, TILE_UTM_BOXES

OURS = {1: "water", 2: "bare", 3: "sparse_veg", 4: "snow_ice", 5: "dense_veg"}  # 0 = no data
DW = dict(enumerate(DW_CLASSES))  # 255 = no data
# both maps folded onto the classes they can both name. our sparse/dense split is about how
# green a pixel is, dynamic world's trees/grass/shrub is about what the plant is, so they only
# meet at "vegetation".
CROSSWALK_OURS = {"water": "water", "bare": "bare", "sparse_veg": "vegetation",
                  "dense_veg": "vegetation", "snow_ice": None}
CROSSWALK_DW = {"water": "water", "bare": "bare", "trees": "vegetation", "grass": "vegetation",
                "shrub_and_scrub": "vegetation", "flooded_vegetation": "vegetation",
                "crops": "vegetation", "built": None, "snow_and_ice": None}
COMMON = ["water", "bare", "vegetation"]


def read(path: Path, box) -> np.ndarray:
    with rasterio.open(path) as src:
        return src.read(1, window=from_bounds(*box, src.transform))


def load(month: str, method: str = "baseline_v3") -> pd.DataFrame:
    """one row per footprint pixel: tile, region (1 = bed), our class, dw class."""
    parts = []
    for tile, box in TILE_UTM_BOXES.items():
        d = DATA_DIR / tile
        reg = read(d / "regions.tif", box)
        ours = read(d / method / f"class_{month}.tif", box)
        dw = read(d / "dynamic_world" / f"dw_{month}.tif", box)
        assert reg.shape == ours.shape == dw.shape, tile
        inside = reg > 0
        parts.append(pd.DataFrame({"tile": tile, "bed": reg[inside] == 1,
                                   "ours": pd.Series(ours[inside]).map(OURS).values,
                                   "dw": pd.Series(dw[inside]).map(DW).values}))
    return pd.concat(parts, ignore_index=True)


def kappa(cm: pd.DataFrame) -> float:
    n = cm.values.sum()
    po = np.trace(cm.values) / n
    pe = (cm.sum(axis=1).values * cm.sum(axis=0).values).sum() / n ** 2
    return (po - pe) / (1 - pe)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default="2025-08")
    ap.add_argument("--method", default="baseline_v3")
    args = ap.parse_args()
    px = load(args.month, args.method)
    km2 = 1e-4  # one 10 m pixel
    n_all = len(px)
    seen = px.dropna(subset=["ours", "dw"])
    px = seen.assign(o=seen.ours.map(CROSSWALK_OURS), d=seen.dw.map(CROSSWALK_DW))
    scored = px.dropna(subset=["o", "d"])

    cm = pd.crosstab(scored.o.rename("phase 1"), scored.d.rename("dynamic world")) \
        .reindex(index=COMMON, columns=COMMON, fill_value=0)
    agree = np.trace(cm.values) / cm.values.sum()
    lines = [f"# phase 1 vs google dynamic world, {args.month}, whole reservoir footprint", "",
             "a second opinion, not ground truth: dynamic world is another model (a cnn trained "
             "on hand-labelled sentinel-2 tiles worldwide). where both agree, the story holds up; "
             "where they differ, either could be wrong. the hand-labelled test set "
             "(velykyi_luh) is still the only accuracy measure.", "",
             "## how the two were made comparable", "",
             "- footprint: jrc water >= 50% of 1984-2021 (reservoir bed + separate lakes and "
             "ponds), each tile's own box, 10 m pixels on the same grid",
             "- phase 1: monthly median composite, index thresholds. dynamic world: the most "
             "common label of each pixel over all august scenes",
             f"- footprint pixels: {n_all * km2:.0f} km². left out: no clear view in either map "
             f"({(n_all - len(seen)) * km2:.1f} km²), snow/ice or built "
             f"({(len(seen) - len(scored)) * km2:.1f} km²). scored: {len(scored) * km2:.0f} km²",
             "", "crosswalk:", "",
             "| phase 1 | dynamic world | common class |", "|---|---|---|",
             "| water | water | water |", "| bare | bare | bare |",
             "| sparse_veg, dense_veg | trees, grass, shrub_and_scrub, flooded_vegetation, crops "
             "| vegetation |", "| snow_ice | snow_and_ice, built | left out |", "",
             "## agreement", "",
             f"- overall agreement: {100 * agree:.1f}% (cohen's kappa {kappa(cm):.2f})"]
    for name, g in scored.groupby("bed"):
        a = (g.o == g.d).mean()
        lines.append(f"- {'reservoir bed' if name else 'separate lakes and ponds'}: "
                     f"{100 * a:.1f}% of {len(g) * km2:.0f} km²")
    lines += ["", "## confusion matrix, km² (rows phase 1, columns dynamic world)", "",
              (cm * km2).round(1).to_markdown(), "",
              "per class: share of each phase 1 class that dynamic world calls the same "
              "(recall-like) and the other way round", ""]
    rows = []
    for c in COMMON:
        rows.append({"class": c, "phase 1 km²": cm.loc[c].sum() * km2,
                     "dynamic world km²": cm[c].sum() * km2,
                     "% of phase 1 that dw agrees with": 100 * cm.loc[c, c] / cm.loc[c].sum(),
                     "% of dw that phase 1 agrees with": 100 * cm.loc[c, c] / cm[c].sum()})
    lines += [pd.DataFrame(rows).round(1).to_markdown(index=False), ""]

    full = pd.crosstab(seen.ours.rename("phase 1"), seen.dw.rename("dynamic world"),
                       normalize="index")
    lines += ["## what dynamic world calls each phase 1 class (row %, all dw classes)", "",
              (100 * full).round(0).astype(int).to_markdown(), ""]

    per_tile = scored.groupby("tile").apply(
        lambda g: pd.Series({"km²": len(g) * km2, "agreement %": 100 * (g.o == g.d).mean(),
                             "dw water km²": (g.d == "water").sum() * km2,
                             "phase 1 water km²": (g.o == "water").sum() * km2,
                             "dw bare km²": (g.d == "bare").sum() * km2,
                             "phase 1 bare km²": (g.o == "bare").sum() * km2}),
        include_groups=False)
    lines += ["## per tile", "", per_tile.round(1).to_markdown(), ""]
    name = "dynamic_world_full_reservoir" + ("" if args.method == "baseline_v2" else "_v3")
    out = ROOT / "outputs" / "tables" / f"{name}.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
