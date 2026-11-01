# our footprint and water areas next to published figures for the kakhovka reservoir, written to
# outputs/tables/published_comparison.md. published values are typed in from the sources below
# (found by web search, 2026-10-31); ours are read from the phase 1 tables.
#
# usage: python scripts/published_comparison.py

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

import pandas as pd

from src.config import ROOT

TABLES = ROOT / "outputs" / "tables"
SOURCES = {
    "wikipedia": "https://en.wikipedia.org/wiki/Kakhovka_Reservoir",
    "uhmi": "https://uhmi.org.ua/conf/conference_of_young_scientists_2023/ua/book_of_abstracts_ua/"
            "Draining_of_the_Kahovka_water_reservoi_caused_by_the_russian_blowing_of_the_"
            "hydroelectric_plant_dam.html",
    "lpnu": "https://ena.lpnu.ua/handle/ntb/118529",
}
# (what, published km², source, our month or "footprint")
PUBLISHED = [
    ("area at normal water level", 2155.0, "wikipedia", "footprint"),
    ("area before the breach, sentinel-2", 2061.0, "uhmi", "footprint"),
    ("water on 14 nov 2022, landsat 8-9", 2099.5, "lpnu", "footprint"),
    ("water on 6 sep 2023, landsat 8-9", 256.7, "lpnu", "2023-09"),
    ("water on 9 apr 2024, landsat 8-9", 868.5, "lpnu", "2024-04"),
]


def main():
    tot = pd.read_csv(TABLES / "baseline_v2_full_reservoir.csv", dtype={"month": str})
    bed = tot[tot.region == "reservoir_bed"].set_index("month")
    footprint = bed.area_km2.iloc[0]
    rows = []
    for what, km2, src, ours_at in PUBLISHED:
        if ours_at == "footprint":
            ours, label = footprint, "bed footprint (jrc >= 50%)"
        else:
            ours, label = bed.loc[ours_at, "water_km2"], f"water on the bed, {ours_at} composite"
        rows.append({"published": what, "km²": km2, "ours": label, "ours km²": round(ours, 1),
                     "difference %": round(100 * (ours - km2) / km2, 1), "source": src})
    lines = ["# published reservoir areas vs ours", "",
             "ours = phase 1 on monthly sentinel-2 composites, bed only (separately dammed lakes "
             "left out). theirs = single dates or the design level, so a few % apart is expected.",
             "", pd.DataFrame(rows).to_markdown(index=False), "", "sources:", ""]
    lines += [f"- {k}: {v}" for k, v in SOURCES.items()]
    out = TABLES / "published_comparison.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
