# phase 1 totals for the whole reservoir from the 15 tiles (run_baseline.py --s2 s2_v2
# --out baseline_v2 on each tile first): the monthly csv, the august table, a per-tile august
# comparison, a 50 m mosaic of true colour and classes, the chart, the map strip and the gif.
#
# usage: python scripts/full_reservoir_outputs.py

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from matplotlib.animation import FuncAnimation, PillowWriter
from rasterio.windows import from_bounds

import scripts.plot_landcover as pl
from src.config import ALL_MONTHS, COLLAPSE_DATE, DATA_DIR, ROOT, TILE_UTM_BOXES
from src.stats import MAX_HIDDEN_FRACTION

METHOD, S2 = "baseline_v3", "s2_v2"  # v3 = with the green-water rule, --method baseline_v2 for the old maps
# tiles 01-02 hold the dnipro from the dniprohes dam down to where the reservoir widens (~47.64 n):
# their "bed" is the river channel, so their water is river, not water left in the reservoir
RIVER_TILES = ("kakhovka_01", "kakhovka_02")
SPLIT = {"river_below_dniprohes": ("Dnipro channel below Dniprohes (tiles 01-02)", "#eb6834"),
         "separate_bodies": ("Separately dammed lakes and ponds", "#1baf7a"),
         "rest_of_bed": ("Rest of the reservoir bed", "#2a78d6")}
TABLES = ROOT / "outputs" / "tables"
MOSAIC_DIR = DATA_DIR / "kakhovka_full" / "mosaic_50m"
STEP = 5  # 10 m -> 50 m
OUTSIDE = 255  # class code for pixels outside the jrc footprint, drawn blank
KM2 = ["water", "bare", "sparse_veg", "dense_veg", "snow_ice", "nodata"]
X0 = min(b[0] for b in TILE_UTM_BOXES.values())
Y0 = min(b[1] for b in TILE_UTM_BOXES.values())
X1 = max(b[2] for b in TILE_UTM_BOXES.values())
Y1 = max(b[3] for b in TILE_UTM_BOXES.values())
W, H = (X1 - X0) // (10 * STEP), (Y1 - Y0) // (10 * STEP)


def aggregate() -> pd.DataFrame:
    parts = []
    for tile in TILE_UTM_BOXES:
        f = TABLES / f"{METHOD}_{tile}.csv"
        if f.exists():
            parts.append(pd.read_csv(f, dtype={"month": str}).assign(tile=tile))
    df = pd.concat(parts)
    # how many tiles hold each region, from the region files, so a missing tile table shows up
    expected = pd.Series([f["properties"]["name"] for t in TILE_UTM_BOXES for f in json.loads(
        (DATA_DIR / t / "regions.geojson").read_text())["features"]]).value_counts()
    cols = ["area_km2"] + [f"{c}_km2" for c in KM2]
    tot = df.groupby(["month", "region"])[cols].sum().reset_index()
    n = df.groupby(["month", "region"]).tile.nunique().rename("n_tiles").reset_index()
    tot = tot.merge(n, on=["month", "region"])
    tot["complete"] = tot.n_tiles == tot.region.map(expected)
    tot["post_collapse"] = tot.month >= COLLAPSE_DATE[:7]
    # a month missing tiles (no scenes at all) is drawn faded like a cloudy one
    tot["usable"] = tot.complete & ((tot.snow_ice_km2 + tot.nodata_km2) / tot.area_km2
                                    < MAX_HIDDEN_FRACTION)
    tot.round(3).to_csv(TABLES / f"{METHOD}_full_reservoir.csv", index=False)
    return df, tot


def august_tables(df: pd.DataFrame, tot: pd.DataFrame, split: pd.DataFrame):
    months = ["2023-05", "2023-08", "2024-08", "2025-08", "2026-08"]
    bed = tot[(tot.region == "reservoir_bed") & tot.month.isin(months)].set_index("month")
    lines = ["# full reservoir, phase 1 (index thresholds), km² of reservoir bed", "",
             f"bed area: {bed.area_km2.iloc[0]:.0f} km², {bed.n_tiles.max()} of "
             f"{len(TILE_UTM_BOXES)} tiles", "",
             "| month | water | bare | sparse | dense | snow/ice | no data | tiles |",
             "|---|---|---|---|---|---|---|---|"]
    for m, r in bed.iterrows():
        lines.append(f"| {m} | {r.water_km2:.0f} | {r.bare_km2:.0f} | {r.sparse_veg_km2:.0f} | "
                     f"{r.dense_veg_km2:.0f} | {r.snow_ice_km2:.0f} | {r.nodata_km2:.0f} | "
                     f"{r.n_tiles}{'' if r.complete else ' (incomplete)'} |")
    other = tot[(tot.region != "reservoir_bed") & tot.month.isin(months)]
    lines += ["", "other regions, water km² (open or frozen):", "",
              "| region | " + " | ".join(months) + " |", "|---|" + "---|" * len(months)]
    for reg, g in other.groupby("region"):
        g = g.set_index("month")
        vals = [f"{g.loc[m, 'water_km2'] + g.loc[m, 'snow_ice_km2']:.1f}" if m in g.index else ""
                for m in months]
        lines.append(f"| {reg} ({g.area_km2.iloc[0]:.1f} km²) | " + " | ".join(vals) + " |")
    s = split[split.month.isin(months)].set_index("month")
    lines += ["", "water remaining, split, km² (lakes and ponds incl. ice):", "",
              "| month | dnipro below dniprohes (tiles 01-02) | separately dammed lakes and ponds | "
              "rest of the bed | total |", "|---|---|---|---|---|"]
    for m, r in s.iterrows():
        lines.append(f"| {m} | {r.river_below_dniprohes:.0f} | {r.separate_bodies:.0f} | "
                     f"{r.rest_of_bed:.0f} | {r.total:.0f} |")
    (TABLES / f"{METHOD}_full_reservoir_august.md").write_text("\n".join(lines), encoding="utf-8")

    # per tile: share of each tile's bed in each class, to compare stretches of the reservoir
    t = df[(df.region == "reservoir_bed") & df.month.isin(months)].copy()
    for c in ["water", "bare", "sparse_veg", "dense_veg"]:
        t[f"{c}_pct"] = (100 * t[f"{c}_km2"] / t.area_km2).round(1)
    t = t[["tile", "month", "area_km2", "water_pct", "bare_pct", "sparse_veg_pct", "dense_veg_pct",
           "usable"]]
    t.to_csv(TABLES / f"{METHOD}_tiles_august.csv", index=False)
    print("\n".join(lines))
    return t


def water_split(df: pd.DataFrame, tot: pd.DataFrame) -> pd.DataFrame:
    """water remaining split three ways, km² per month. lakes and ponds count ice as water
    (a frozen lake is still a lake), the bed counts open water only, as in the main table."""
    bed = df[df.region == "reservoir_bed"]
    river = bed[bed.tile.isin(RIVER_TILES)].groupby("month").water_km2.sum()
    rest = bed[~bed.tile.isin(RIVER_TILES)].groupby("month").water_km2.sum()
    other = df[df.region != "reservoir_bed"]
    sep = (other.water_km2 + other.snow_ice_km2).groupby(other.month).sum()
    b = tot[tot.region == "reservoir_bed"].set_index("month")
    out = pd.DataFrame({"river_below_dniprohes": river, "separate_bodies": sep,
                        "rest_of_bed": rest}).fillna(0)
    out["total"] = out.sum(axis=1)
    out["complete"], out["usable"] = b.complete, b.usable
    out = out.round(2).rename_axis("month").reset_index()
    out.to_csv(TABLES / f"{METHOD}_water_split.csv", index=False)
    return out


def plot_water_split(split: pd.DataFrame):
    """after the collapse only: before it the whole bed is water and dwarfs the rest."""
    d = split[split.month >= COLLAPSE_DATE[:7]].copy()
    d["date"] = pd.to_datetime(d.month) + pd.Timedelta(days=14)
    fig, ax = plt.subplots(figsize=(12, 5.2), facecolor=pl.SURFACE)
    alpha = np.where(d.usable, 1.0, 0.3)
    bottom = np.zeros(len(d))
    for key, (label, color) in SPLIT.items():
        bars = ax.bar(d.date, d[key], bottom=bottom, width=24, color=color,
                      edgecolor=pl.SURFACE, linewidth=1, label=label)
        for bar, a in zip(bars, alpha):
            bar.set_alpha(a)
        bottom += d[key].to_numpy()
    # direct labels on the last month, pushed apart when segments are thin
    last, y, prev = d.iloc[-1], 0.0, -1e9
    gap = 0.045 * d.total.max()
    for key in SPLIT:
        at = max(y + last[key] / 2, prev + gap)
        ax.annotate(f"{last[key]:.0f} km²", (last.date, at), xytext=(16, 0),
                    textcoords="offset points", va="center", fontsize=9, color=pl.INK)
        y, prev = y + last[key], at
    pl._style(ax)
    ax.set_ylabel("water km²", color=pl.INK_2)
    fig.suptitle("Water remaining after the collapse, whole former Kakhovka reservoir "
                 "(index baseline)", x=0.01, ha="left", fontsize=12, color=pl.INK)
    ax.set_title(f"Before the collapse: ~{split.total.iloc[0]:.0f} km² of water. Faded months: "
                 "mostly cloud/snow, or tiles missing (2024-12)", loc="left", fontsize=9,
                 color=pl.INK_2)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    fig.tight_layout()
    out = pl.FIG_DIR / f"{METHOD}_water_split_full_reservoir.png"
    fig.savefig(out, dpi=120, facecolor=pl.SURFACE)
    plt.close(fig)
    print(f"saved {out}")


def _block_mode(a: np.ndarray, k: int, n_codes: int) -> np.ndarray:
    h, w = (a.shape[0] // k) * k, (a.shape[1] // k) * k
    b = a[:h, :w].reshape(h // k, k, w // k, k)
    counts = np.stack([(b == c).sum(axis=(1, 3)) for c in range(n_codes)])
    return counts.argmax(0).astype("uint8")


def _block_mean(a: np.ndarray, k: int) -> np.ndarray:
    h, w = (a.shape[0] // k) * k, (a.shape[1] // k) * k
    return a[:h, :w].reshape(h // k, k, w // k, k).mean(axis=(1, 3))


def _paste(mosaic: np.ndarray, arr: np.ndarray, box):
    r0 = (Y1 - box[3]) // (10 * STEP)
    c0 = (box[0] - X0) // (10 * STEP)
    mosaic[..., r0:r0 + arr.shape[-2], c0:c0 + arr.shape[-1]] = arr


def mosaic(month: str):
    """(rgb uint8 [H, W, 3], classes uint8 [H, W]) for the whole reservoir at 50 m, cached."""
    cache = MOSAIC_DIR / f"{month}.npz"
    if cache.exists():
        z = np.load(cache)
        return z["rgb"], z["classes"]
    rgb = np.full((3, H, W), 255, dtype="uint8")
    classes = np.full((H, W), OUTSIDE, dtype="uint8")
    n = 0
    for tile, box in TILE_UTM_BOXES.items():
        d = DATA_DIR / tile
        cf, sf = d / METHOD / f"class_{month}.tif", d / S2 / f"s2_{month}.tif"
        if not (cf.exists() and sf.exists()):
            continue
        n += 1
        with rasterio.open(cf) as src:
            c = _block_mode(src.read(1, window=from_bounds(*box, src.transform)), STEP, 6)
        # classes only inside the jrc footprint: at this scale farmland around it hides the shape
        with rasterio.open(d / "regions.tif") as src:
            inside = _block_mode((src.read(1, window=from_bounds(*box, src.transform)) > 0)
                                 .astype("uint8"), STEP, 2)
        _paste(classes, np.where(inside == 1, c, OUTSIDE), box)
        with rasterio.open(sf) as src:
            idx = {n: i + 1 for i, n in enumerate(src.descriptions)}
            win = from_bounds(*box, src.transform)
            bands = [_block_mean(src.read(idx[b], window=win).astype("float32") / 1e4, STEP)
                     for b in ("B4", "B3", "B2")]
        img = (np.clip(np.stack(bands) / 0.25, 0, 1) ** (1 / 1.4) * 255).astype("uint8")
        _paste(rgb, img, box)
    rgb = rgb.transpose(1, 2, 0)
    if n == len(TILE_UTM_BOXES):  # don't cache a partial mosaic
        MOSAIC_DIR.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(cache, rgb=rgb, classes=classes)
    return rgb, classes


def _show(classes: np.ndarray) -> np.ma.MaskedArray:
    return np.ma.masked_equal(classes, OUTSIDE)


def bed_outline() -> np.ndarray:
    out = np.zeros((H, W), dtype="uint8")
    for tile, box in TILE_UTM_BOXES.items():
        with rasterio.open(DATA_DIR / tile / "regions.tif") as src:
            r = src.read(1, window=from_bounds(*box, src.transform))
        _paste(out, _block_mode((r == 1).astype("uint8"), STEP, 2), box)
    return out


def strip(months: list[str], bed: np.ndarray):
    fig, axes = plt.subplots(2, len(months), figsize=(4.4 * len(months), 7.6),
                             facecolor=pl.SURFACE)
    for i, m in enumerate(months):
        rgb, classes = mosaic(m)
        axes[0, i].imshow(rgb)
        axes[1, i].imshow(_show(classes), cmap=pl.CLASS_CMAP, vmin=0, vmax=pl.VMAX, interpolation="nearest")
        axes[1, i].contour(bed, levels=[0.5], colors=pl.INK, linewidths=0.3)
        axes[0, i].set_title(m, fontsize=12, color=pl.INK)
        for a in axes[:, i]:
            a.set_xticks([])
            a.set_yticks([])
    fig.legend(handles=pl._legend_handles(), loc="lower center", ncol=6, frameon=False, fontsize=10)
    fig.suptitle("Whole former Kakhovka reservoir: true colour (top) and index-baseline classes "
                 "(bottom), black line = reservoir bed, 50 m", fontsize=12, color=pl.INK)
    fig.tight_layout(rect=(0, 0.05, 1, 0.96))
    out = pl.FIG_DIR / f"{METHOD}_strip_full_reservoir.png"
    fig.savefig(out, dpi=110, facecolor=pl.SURFACE)
    plt.close(fig)
    print(f"saved {out}")


def gif(tot: pd.DataFrame, bed: np.ndarray, step: int = 2):
    months = ALL_MONTHS
    b = tot[tot.region == "reservoir_bed"].set_index("month")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5.8), facecolor=pl.SURFACE)
    for a in (a1, a2):
        a.set_xticks([])
        a.set_yticks([])
    rgb, classes = mosaic(months[0])
    im1 = a1.imshow(rgb[::step, ::step])
    im2 = a2.imshow(_show(classes[::step, ::step]), cmap=pl.CLASS_CMAP, vmin=0, vmax=pl.VMAX,
                    interpolation="nearest")
    a2.contour(bed[::step, ::step], levels=[0.5], colors=pl.INK, linewidths=0.3)
    fig.legend(handles=pl._legend_handles(), loc="lower center", ncol=6, frameon=False, fontsize=9)
    title = fig.suptitle("", fontsize=12, color=pl.INK)

    def frame(i):
        m = months[i]
        rgb, classes = mosaic(m)
        im1.set_data(rgb[::step, ::step])
        im2.set_data(_show(classes[::step, ::step]))
        tag = "before collapse" if m < COLLAPSE_DATE[:7] else "after collapse"
        if m in b.index:
            r = b.loc[m]
            title.set_text(f"{m} ({tag})   whole reservoir bed: water {r.water_km2:.0f}, bare "
                           f"{r.bare_km2:.0f}, sparse {r.sparse_veg_km2:.0f}, dense "
                           f"{r.dense_veg_km2:.0f} km²"
                           + ("" if r.complete else f" (only {r.n_tiles} of {len(TILE_UTM_BOXES)} tiles)"))
        return im1, im2, title

    fig.tight_layout(rect=(0, 0.06, 1, 0.94))
    out = pl.FIG_DIR / f"{METHOD}_animation_full_reservoir.gif"
    FuncAnimation(fig, frame, frames=len(months), blit=False).save(out, writer=PillowWriter(fps=2),
                                                                  dpi=70)
    plt.close(fig)
    print(f"saved {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strip-months", nargs="+",
                    default=["2021-07", "2023-05", "2023-07", "2024-08", "2025-08", "2026-08"])
    ap.add_argument("--method", default=METHOD)
    args = ap.parse_args()
    globals()["METHOD"] = args.method
    pl.METHOD = METHOD
    df, tot = aggregate()
    split = water_split(df, tot)
    august_tables(df, tot, split)
    plot_water_split(split)
    pl.plot_timeseries(tot, "full_reservoir", place="whole reservoir (15 tiles)")
    bed = bed_outline()
    strip(args.strip_months, bed)
    gif(tot, bed)


if __name__ == "__main__":
    main()
