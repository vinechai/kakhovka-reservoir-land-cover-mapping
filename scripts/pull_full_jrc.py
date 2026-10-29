# pulls jrc water occurrence (1984-2021) at its native 30 m over the whole kakhovka reservoir,
# from below the dniprohes dam in zaporizhzhia down to the former dam at nova kakhovka.
#
# usage: python scripts/pull_full_jrc.py

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import CRS, DATA_DIR, GEE_PROJECT, FULL_RESERVOIR_BBOX
from src.data import gee
from src.data.reservoir import occurrence_image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=GEE_PROJECT)
    args = ap.parse_args()

    out = DATA_DIR / "kakhovka_full" / "jrc_occurrence_30m.tif"
    if out.exists():
        print(f"{out} already exists")
        return
    gee.init(args.project)
    gee.download_image(occurrence_image(), ["occurrence"], FULL_RESERVOIR_BBOX, out,
                       dtype="uint8", nodata=255, crs=CRS, scale=30)
    print(f"-> {out}")


if __name__ == "__main__":
    main()
