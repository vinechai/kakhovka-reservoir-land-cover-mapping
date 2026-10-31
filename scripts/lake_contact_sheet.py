# true colour contact sheet for the separately dammed lakes in tile 07 (bilozerskyi lyman and the
# enerhodar cooling pond), august of each year, with the phase 1 water outline drawn on top and
# the jrc outline of the lake dashed. made to check by eye whether the lakes really shrink.
#
# usage: python scripts/lake_contact_sheet.py

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from matplotlib.lines import Line2D

import scripts.plot_landcover as pl
from src.config import DATA_DIR, ROOT

TILE = "kakhovka_07"
MONTHS = ["2021-08", "2023-08", "2024-08", "2025-08", "2026-08"]
BODIES = {"bilozerskyi_lyman": (10, "Bilozerskyi Lyman"),
          "enerhodar_cooling_pond": (11, "Enerhodar cooling pond")}
PAD = 100  # pixels (1 km) around the lake
WATER_LINE, JRC_LINE = "#eb6834", "#ffffff"


def main():
    d = DATA_DIR / TILE
    with rasterio.open(d / "regions.tif") as src:
        regions = src.read(1)
    table = pd.read_csv(ROOT / "outputs" / "tables" / f"baseline_v2_{TILE}.csv",
                        dtype={"month": str}).set_index(["region", "month"])
    pl.METHOD = "baseline_v2"
    for name, (code, title) in BODIES.items():
        ys, xs = np.nonzero(regions == code)
        r0, r1 = max(ys.min() - PAD, 0), ys.max() + PAD
        c0, c1 = max(xs.min() - PAD, 0), xs.max() + PAD
        lake = regions[r0:r1, c0:c1] == code
        fig, axes = plt.subplots(1, len(MONTHS), figsize=(3.4 * len(MONTHS), 4.2),
                                 facecolor=pl.SURFACE)
        for ax, m in zip(axes, MONTHS):
            rgb = pl._rgb(d / "s2_v2" / f"s2_{m}.tif")[r0:r1, c0:c1]
            water = pl._classes(d, m)[r0:r1, c0:c1] == 1
            ax.imshow(rgb)
            ax.contour(lake, levels=[0.5], colors=JRC_LINE, linewidths=0.8, linestyles="--")
            ax.contour(water & lake, levels=[0.5], colors=WATER_LINE, linewidths=1.0)
            r = table.loc[(name, m)]
            ax.set_title(f"{m}\nwater {r.water_km2 + r.snow_ice_km2:.1f} of {r.area_km2:.1f} km²",
                         fontsize=10, color=pl.INK)
            ax.set_xticks([])
            ax.set_yticks([])
        handles = [Line2D([], [], color=WATER_LINE, lw=1.5, label="Phase 1 water inside the lake"),
                   Line2D([], [], color="#7a7974", lw=1.2, ls="--",
                          label="Lake outline (JRC water >= 50% of 1984-2021, white on map)")]
        fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, fontsize=9)
        fig.suptitle(f"{title}, August of each year: true colour, 10 m", fontsize=12,
                     color=pl.INK)
        fig.tight_layout(rect=(0, 0.07, 1, 0.97))
        out = pl.FIG_DIR / f"baseline_v2_contact_{name}.png"
        fig.savefig(out, dpi=110, facecolor=pl.SURFACE)
        plt.close(fig)
        print(f"saved {out}")


if __name__ == "__main__":
    main()
