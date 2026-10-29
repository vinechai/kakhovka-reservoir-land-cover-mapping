# pulls the 48 monthly composites (10 bands incl. red-edge) into data/<area>/s2_v2/ for every
# area, one area and one month at a time (never in parallel). each month runs in its own process
# with a hard timeout, failed months are retried with backoff and then skipped, months already on
# disk with all bands are skipped. velykyi_luh's existing s2/ files already have all 10 bands
# (same code, same cloud masking), so they're copied instead of pulled again.
#
# usage: python scripts/pull_all_areas.py            (log: outputs/logs/pull_full.log)

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.pull_s2_composite import has_all_bands
from src.config import ALL_MONTHS, DATA_DIR, FULL_RESERVOIR_TILES, ROOT

SUBDIR = "s2_v2"
PY = sys.executable
LOG = ROOT / "outputs" / "logs" / "pull_full.log"
STATUS = DATA_DIR / "kakhovka_full" / "pull_status.json"


def log(msg: str):
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def copy_existing(area: str):
    """velykyi_luh: reuse the s2/ files that already hold every band."""
    src, dst = DATA_DIR / area / "s2", DATA_DIR / area / SUBDIR
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for m in ALL_MONTHS:
        if has_all_bands(src / f"s2_{m}.tif") and not has_all_bands(dst / f"s2_{m}.tif"):
            shutil.copy2(src / f"s2_{m}.tif", dst / f"s2_{m}.tif")
            n += 1
    if (src / "pull_log.json").exists() and not (dst / "pull_log.json").exists():
        shutil.copy2(src / "pull_log.json", dst / "pull_log.json")
    log(f"{area}: copied {n} months from s2/")


def pull(area: str, month: str, timeout_s: int, waits: list[int], status: dict) -> bool:
    tif = DATA_DIR / area / SUBDIR / f"s2_{month}.tif"
    for attempt, wait in enumerate([0] + waits, 1):
        if wait:
            log(f"  waiting {wait}s before attempt {attempt}")
            time.sleep(wait)
        t0 = time.time()
        try:
            r = subprocess.run([PY, "-u", str(ROOT / "scripts" / "pull_s2_composite.py"),
                                "--area", area, "--months", month, "--subdir", SUBDIR],
                               cwd=ROOT, timeout=timeout_s, capture_output=True, text=True)
            ok = r.returncode == 0 and has_all_bands(tif)
            why = "" if ok else (r.stdout + r.stderr).strip().splitlines()[-1:] or ["no output"]
        except subprocess.TimeoutExpired:
            ok, why = False, [f"timed out after {timeout_s}s"]
        dt = time.time() - t0
        status.setdefault(area, {})[month] = {"ok": ok, "attempts": attempt, "seconds": round(dt)}
        STATUS.write_text(json.dumps(status, indent=1))
        if ok:
            log(f"{area} {month}: ok in {dt:.0f}s (attempt {attempt})")
            return True
        log(f"{area} {month}: attempt {attempt} failed after {dt:.0f}s: {why[0][:200]}")
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--areas", nargs="*", default=None)
    ap.add_argument("--timeout", type=int, default=1200, help="seconds per month")
    args = ap.parse_args()

    LOG.parent.mkdir(parents=True, exist_ok=True)
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    status = json.loads(STATUS.read_text()) if STATUS.exists() else {}
    areas = args.areas or ["velykyi_luh"] + list(FULL_RESERVOIR_TILES)
    t_start = time.time()
    failed = []
    for area in areas:
        if area == "velykyi_luh":
            copy_existing(area)
        t_area = time.time()
        todo = [m for m in ALL_MONTHS if not has_all_bands(DATA_DIR / area / SUBDIR / f"s2_{m}.tif")]
        log(f"{area}: {len(todo)} months to pull")
        for m in todo:
            if not pull(area, m, args.timeout, [60, 180, 600], status):
                failed.append(f"{area} {m}")
        log(f"{area}: done in {(time.time() - t_area) / 60:.0f} min")
    log(f"all done in {(time.time() - t_start) / 3600:.1f} h. failed: {failed or 'none'}")


if __name__ == "__main__":
    main()
