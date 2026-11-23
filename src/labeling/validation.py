# validation sample for the whole reservoir: blind hand labels on random points, stratified by
# the phase 1 class, and the estimators to turn them into accuracy and areas. each point is
# judged in the month its esri high-res photo was taken, so photo and sentinel-2 chip match
# (only bed pixels with a summer photo from after the collapse are sampled).
# files live in data/labels/ (not in git):
#   validation_matched_points.csv   what the app shows: id, tile, pixel, coordinates, month
#   validation_matched_strata.csv   phase 1 class per point, never read by the app
#   validation_matched_sizes.json   phase 1 pixels per class on the sampled part of the bed
#   validation_matched_labels.csv   the hand labels
# validation_aug2025_* is the first try, every point in august 2025: esri's photo was from
# another date at most points, often from before the collapse, so it was dropped.

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import DATA_DIR

LABELS_DIR = DATA_DIR / "labels"
NAME = "validation_matched"

CLASSES = {
    "water": "Water (a water surface is visible, even shallow over sand)",
    "bare": "Bare (plants cover less than a quarter of the pixel: sand, mud, dry ground)",
    "herbaceous": "Herbaceous (mostly grass, reeds, low non-woody plants)",
    "woody": "Woody (mostly shrubs or trees: crowns, shadows, willow / poplar thickets)",
    "unsure": "Can't tell (photo doesn't match the season, blurry, mixed 50/50, ...)",
}
RULES = """
Judge only what's inside the small square (10 m) on the high-res photo.
- **Water** if you see a water surface. Wet sand without a visible surface is **bare**.
- **Bare** if plants cover less than about a quarter of the square.
- Otherwise pick the plant type that covers most of the square: **woody** (shrubs, trees,
  crowns that cast shadows) or **herbaceous** (grass, reeds, low plants).
- The Sentinel-2 chip is from the month the photo was taken. If they still clearly disagree
  (clouds, a flood, a fire between the dates), pick **can't tell**.
- The map class is hidden on purpose. Don't look it up.
"""
# phase 1 classes in the class rasters (see index_classifier) and the strata they make
PHASE1 = {1: "water", 2: "bare", 3: "sparse_veg", 5: "dense_veg"}
# hand label and phase 1 class folded onto what both can name
TO_COMMON_LABEL = {"water": "water", "bare": "bare", "herbaceous": "vegetation",
                   "woody": "vegetation"}
TO_COMMON_PHASE1 = {"water": "water", "bare": "bare", "sparse_veg": "vegetation",
                    "dense_veg": "vegetation"}
LABEL_COLUMNS = ["point_id", "label", "confident", "note", "imagery_date", "labeller",
                 "labelled_at"]


def path(kind: str, root: Path | None = None) -> Path:
    return (root or LABELS_DIR) / f"{NAME}_{kind}.{'json' if kind == 'sizes' else 'csv'}"


def allocate_equal(n: int, names: list[str]) -> dict[str, int]:
    """n points spread as evenly as possible: rare classes need as many points as common ones
    for their accuracy to mean anything."""
    base, extra = divmod(n, len(names))
    return {k: base + (i < extra) for i, k in enumerate(names)}


def pick(candidates: dict[str, np.ndarray], per_stratum: dict[str, int], min_dist_m: float,
         seed: int) -> pd.DataFrame:
    """candidates[stratum] = array of (x, y, *anything) rows. returns per_stratum[s] random rows
    of each stratum, no two closer than min_dist_m, with a 'stratum' column."""
    rng = np.random.default_rng(seed)
    taken = np.empty((0, 2))
    out = []
    for s, n in per_stratum.items():
        c = candidates[s]
        got = 0
        for i in rng.permutation(len(c)):
            xy = c[i, :2]
            if len(taken) and np.min(np.hypot(*(taken - xy).T)) < min_dist_m:
                continue
            taken = np.vstack([taken, xy])
            out.append((s, *c[i]))
            got += 1
            if got == n:
                break
        if got < n:
            print(f"  warning: only {got} of {n} points for {s}")
    return pd.DataFrame(out)


def load_labels(root: Path | None = None) -> pd.DataFrame:
    p = path("labels", root)
    if not p.exists():
        return pd.DataFrame(columns=LABEL_COLUMNS)
    return pd.read_csv(p, dtype={"note": str, "imagery_date": str})


def save_label(point_id: int, label: str, confident: bool, note: str, imagery_date: str,
               labeller: str, root: Path | None = None) -> pd.DataFrame:
    if label not in CLASSES:
        raise ValueError(f"unknown label: {label}")
    df = load_labels(root)
    df = df[df.point_id != point_id]
    row = {"point_id": point_id, "label": label, "confident": bool(confident),
           "note": note or "", "imagery_date": imagery_date or "", "labeller": labeller,
           "labelled_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True).sort_values("point_id")
    (root or LABELS_DIR).mkdir(parents=True, exist_ok=True)
    df[LABEL_COLUMNS].to_csv(path("labels", root), index=False)
    return df


def stratified_estimates(strata: pd.Series, mapped: pd.Series, ref: pd.Series,
                         sizes: dict[str, int], pixel_km2: float = 1e-4) -> dict:
    """accuracy and areas from a stratified sample (olofsson et al. 2014), strata = map classes
    the points were drawn from. mapped / ref are the classes compared (same names), sizes the
    pixels per stratum. returns overall accuracy, user's / producer's accuracy, area per
    reference class with a 95% interval."""
    total = sum(sizes.values())
    w = {s: sizes[s] / total for s in sizes}
    n_h = strata.value_counts()
    classes = sorted(set(mapped) | set(ref))
    # estimated share of the whole area in (map class i, reference class j)
    p = pd.DataFrame(0.0, index=classes, columns=classes)
    for s, g in pd.DataFrame({"s": strata, "m": mapped, "r": ref}).groupby("s"):
        for (m, r), k in g.groupby(["m", "r"]).size().items():
            p.loc[m, r] += w[s] * k / n_h[s]
    overall = float(np.trace(p.values))
    users = {c: p.loc[c, c] / p.loc[c].sum() if p.loc[c].sum() else np.nan for c in classes}
    producers = {c: p.loc[c, c] / p[c].sum() if p[c].sum() else np.nan for c in classes}
    area = {}
    for c in classes:
        # per stratum mean and variance of "this point is reference class c"
        share, var = 0.0, 0.0
        for s in n_h.index:
            y = (ref[strata == s] == c).astype(float)
            share += w[s] * y.mean()
            if len(y) > 1:
                var += w[s] ** 2 * y.var(ddof=1) / len(y)
        km2, se = share * total * pixel_km2, np.sqrt(var) * total * pixel_km2
        area[c] = (km2, km2 - 1.96 * se, km2 + 1.96 * se)
    return {"overall": overall, "users": users, "producers": producers, "area": area,
            "matrix": p}


def write_sizes(sizes: dict[str, int], root: Path | None = None):
    (root or LABELS_DIR).mkdir(parents=True, exist_ok=True)
    path("sizes", root).write_text(json.dumps(sizes, indent=1))
