# phase 1 on s2_v2 for every area. writes baseline_v3 (with the green-water rule) by default;
# baseline_v2 are the maps from before that rule and are left as they are. an area is
# skipped when its table is newer than all of its composites.
#
# usage: python scripts/run_baseline_all.py

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import DATA_DIR, FULL_RESERVOIR_TILES, ROOT


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--areas", nargs="*", default=None)
    ap.add_argument("--out", default="baseline_v3")
    args = ap.parse_args()
    areas = args.areas or ["velykyi_luh"] + list(FULL_RESERVOIR_TILES)
    for area in areas:
        tifs = list((DATA_DIR / area / "s2_v2").glob("s2_*.tif"))
        table = ROOT / "outputs" / "tables" / f"{args.out}_{area}.csv"
        if not tifs:
            print(f"{area}: no composites yet")
            continue
        if table.exists() and table.stat().st_mtime > max(t.stat().st_mtime for t in tifs):
            print(f"{area}: up to date ({len(tifs)} months)")
            continue
        t0 = time.time()
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_baseline.py"), "--area",
                            area, "--s2", "s2_v2", "--out", args.out],
                           cwd=ROOT, capture_output=True, text=True)
        status = "ok" if r.returncode == 0 else "FAILED: " + (r.stderr.strip().splitlines() or [""])[-1]
        print(f"{area}: {len(tifs)} months, {status} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
