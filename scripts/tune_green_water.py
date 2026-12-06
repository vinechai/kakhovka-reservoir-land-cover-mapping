# tunes the green-water rule of phase 1: pixels that mndwi doesn't call water but that are dark in
# near-infrared (green algae or plants on water, very shallow water over mud) are water.
# tuned only on the older velykyi luh labels (pilot + train). checked on the velykyi luh test
# labels and, last, on the whole-reservoir validation labels, neither of which is used to pick
# the numbers. writes outputs/tables/green_water_rule.md.
#
# usage: python scripts/tune_green_water.py

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd

from src.baseline import index_classifier as ic
from src.config import DATA_DIR, ROOT, area_dir
from src.labeling import validation as v
from src.labeling.imagery import _read_window
from src.model.metrics import scores

OUT = ROOT / "outputs" / "tables" / "green_water_rule.md"
GRID_NIR = np.round(np.arange(0.0, 0.205, 0.01), 2)  # 0 = rule off
GRID_MNDWI = [-1.0] + list(np.round(np.arange(-0.5, 0.01, 0.05), 2))  # -1 = no mndwi floor
CLASSES = ["water", "bare", "sparse_veg", "dense_veg"]
BANDS = ["B3", "B4", "B8", "B11"]


def pixel(tif: Path, row: int, col: int) -> dict:
    b = _read_window(tif, BANDS, row, col, 0)
    return {k: float(b[k][0, 0]) for k in BANDS}


def test_area_points(sets: list[str]) -> pd.DataFrame:
    out = []
    for s in sets:
        lab = pd.read_csv(ROOT / "labels" / f"labels_{s}.csv", dtype={"target_month": str})
        pts = pd.read_csv(ROOT / "labels" / f"points_{s}.csv")
        d = lab.merge(pts[["point_id", "row", "col"]], on="point_id")
        d = d[d.label.isin(CLASSES)]
        for p in d.itertuples():
            px = pixel(area_dir("velykyi_luh") / "s2" / f"s2_{p.target_month}.tif", p.row, p.col)
            out.append({"label": p.label, **px})
    return pd.DataFrame(out)


def predict(df: pd.DataFrame, t_nir: float, t_mndwi: float) -> np.ndarray:
    bands = {k: df[k].to_numpy(dtype="float32") for k in BANDS}
    old = (ic.GREEN_WATER_NIR, ic.GREEN_WATER_MNDWI)
    ic.GREEN_WATER_NIR, ic.GREEN_WATER_MNDWI = t_nir, t_mndwi
    try:
        # a summer month, so the bright-wet check means bare, as for every labelled month here
        codes = ic.classify(bands, np.ones(len(df), bool), "2024-08")
    finally:
        ic.GREEN_WATER_NIR, ic.GREEN_WATER_MNDWI = old
    return np.array([ic.CLASS_NAMES[c] for c in codes])


def tune(df: pd.DataFrame) -> tuple[float, float, pd.DataFrame]:
    rows = []
    for tn in GRID_NIR:
        for tm in (GRID_MNDWI if tn > 0 else [-1.0]):
            s = scores(df.label.tolist(), predict(df, tn, tm).tolist(), CLASSES)
            rows.append({"nir_below": tn, "mndwi_above": tm, "macro_f1": s["macro_f1"],
                         "accuracy": s["accuracy"]})
    grid = pd.DataFrame(rows)
    # best macro f1; on a tie the rule that changes the fewest pixels (lowest nir cut-off, then
    # the highest mndwi floor, which also keeps dark burn scars out)
    best = grid.sort_values(["macro_f1", "nir_below", "mndwi_above"],
                            ascending=[False, True, False]).iloc[0]
    return float(best.nir_below), float(best.mndwi_above), grid


def matched_points() -> pd.DataFrame:
    pts = pd.read_csv(v.path("points")).merge(v.load_labels(), on="point_id") \
        .merge(pd.read_csv(v.path("strata")), on="point_id")
    pts = pts[pts.label != "unsure"]
    out = []
    for p in pts.itertuples():
        px = pixel(DATA_DIR / p.tile / "s2_v2" / f"s2_{p.month}.tif", p.row, p.col)
        out.append({"point_id": p.point_id, "label": p.label, "stratum": p.stratum, **px})
    return pd.DataFrame(out)


def line(name: str, y, pred) -> str:
    s = scores(list(y), list(pred), CLASSES)
    f1 = ", ".join(f"{c} {s['per_class_f1'][c]:.2f}" for c in CLASSES)
    return f"| {name} | {s['accuracy']:.3f} | {s['macro_f1']:.3f} | {f1} |"


def main():
    tune_df = test_area_points(["pilot", "train"])
    test_df = test_area_points(["test"])
    tn, tm, grid = tune(tune_df)
    print(f"tuned on {len(tune_df)} points: water if near-infrared < {tn} and mndwi > {tm}")

    lines = ["# green-water rule", "",
             "phase 1 adds one rule: a pixel mndwi doesn't call water is water anyway when it is "
             f"dark in near-infrared (B8 < {tn})" + (f" and mndwi > {tm}" if tm > -1 else "") +
             ". green algae or plants on water push ndvi up, but water still absorbs "
             "near-infrared, so real vegetation is much brighter there.", "",
             f"tuned on the velykyi luh pilot + train labels ({len(tune_df)} points), best macro "
             "f1 over the grid. the other two sets were not used to pick the numbers.", "",
             "| labels | accuracy | macro f1 | f1 per class |", "|---|---|---|---|"]
    for name, df in [("velykyi luh pilot + train (tuning)", tune_df),
                     ("velykyi luh test, 297 points", test_df)]:
        lines.append(line(f"{name}, old rule", df.label, predict(df, 0.0, -1.0)))
        lines.append(line(f"{name}, new rule", df.label, predict(df, tn, tm)))

    # the whole-reservoir labels: compared on water / bare / vegetation, area-weighted like
    # scripts/validation_accuracy.py. strata stay the old phase 1 classes (that's how the points
    # were drawn), the map class per point is what each rule says.
    m = matched_points()
    sizes = v.json.loads(v.path("sizes").read_text())
    hand = m.label.map(v.TO_COMMON_LABEL)
    lines += ["", f"## final check: whole-reservoir validation labels ({len(m)} points)", "",
              "| rule | overall, area-weighted | points agreeing | water: map right / found | "
              "bare: map right / found | vegetation: map right / found |",
              "|---|---|---|---|---|---|"]
    variants = [("old", (0.0, -1.0)), ("new", (tn, tm))]
    if tm > -1:  # the same cut-off without the floor tied in tuning; shown, not chosen
        variants.append((f"new without the mndwi floor (tied in tuning, not chosen)", (tn, -1.0)))
    for name, (a, b) in variants:
        mapped = pd.Series(predict(m, a, b)).map(v.TO_COMMON_PHASE1)
        est = v.stratified_estimates(m.stratum, mapped, hand, sizes)
        cells = " | ".join(f"{est['users'][c]:.2f} / {est['producers'][c]:.2f}"
                           for c in ["water", "bare", "vegetation"])
        lines.append(f"| {name} | {100 * est['overall']:.1f}% | "
                     f"{100 * (mapped.to_numpy() == hand.to_numpy()).mean():.1f}% | {cells} |")
    changed = predict(m, 0.0, -1.0) != predict(m, tn, tm)
    lines += ["", f"{changed.sum()} of {len(m)} validation points change class under the new "
              "rule: " + ", ".join(f"{a} -> {b} (hand label {c})" for a, b, c in
                                   zip(predict(m, 0.0, -1.0)[changed], predict(m, tn, tm)[changed],
                                       m.label[changed])) + ".", "",
              "## tuning grid, best 10", "",
              grid.sort_values("macro_f1", ascending=False).head(10).round(3)
              .to_markdown(index=False), ""]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
