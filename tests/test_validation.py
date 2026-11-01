# validation sample and estimators, on made-up points (the real labels are never touched).

import json

import numpy as np
import pandas as pd
import pytest

import scripts.validation_accuracy as acc
from src.labeling import validation as v


def test_equal_allocation_adds_up():
    per = v.allocate_equal(150, ["water", "bare", "sparse_veg", "dense_veg"])
    assert sum(per.values()) == 150 and max(per.values()) - min(per.values()) <= 1


def test_pick_counts_and_spacing():
    rng = np.random.default_rng(0)
    cands = {s: np.column_stack([rng.uniform(0, 20_000, 5000), rng.uniform(0, 20_000, 5000),
                                 np.arange(5000)]) for s in ("a", "b")}
    df = v.pick(cands, {"a": 20, "b": 10}, min_dist_m=500, seed=1)
    assert df[0].value_counts().to_dict() == {"a": 20, "b": 10}
    xy = df[[1, 2]].to_numpy(float)
    d = np.hypot(*(xy[:, None] - xy[None]).transpose(2, 0, 1))
    assert d[~np.eye(len(xy), dtype=bool)].min() >= 500
    again = v.pick(cands, {"a": 20, "b": 10}, min_dist_m=500, seed=1)
    pd.testing.assert_frame_equal(df, again)


def test_perfect_map_gives_full_accuracy_and_map_areas():
    strata = pd.Series(["water"] * 5 + ["bare"] * 5)
    est = v.stratified_estimates(strata, strata, strata, {"water": 1000, "bare": 9000})
    assert est["overall"] == pytest.approx(1.0)
    assert est["area"]["water"][0] == pytest.approx(0.1)  # 1000 px of 10 m = 0.1 km²
    assert est["area"]["bare"][0] == pytest.approx(0.9)


def test_errors_are_weighted_by_stratum_size():
    # 10 points per stratum. in the small stratum half the points are wrong, in the big one
    # all are right: weighted accuracy = 0.9 * 1 + 0.1 * 0.5 = 0.95, unweighted would be 0.75
    strata = pd.Series(["water"] * 10 + ["bare"] * 10)
    ref = pd.Series(["water"] * 5 + ["bare"] * 5 + ["bare"] * 10)
    est = v.stratified_estimates(strata, strata, ref, {"water": 1000, "bare": 9000})
    assert est["overall"] == pytest.approx(0.95)
    assert est["users"]["water"] == pytest.approx(0.5)
    assert est["producers"]["water"] == pytest.approx(1.0)
    km2, lo, hi = est["area"]["water"]
    assert km2 == pytest.approx(0.05) and lo < km2 < hi


def test_labels_round_trip_and_bad_label(tmp_path):
    v.save_label(3, "woody", True, "willow", "2025-06-01", "me", root=tmp_path)
    v.save_label(3, "herbaceous", False, "", "2025-06-01", "me", root=tmp_path)  # replaces
    df = v.load_labels(tmp_path)
    assert len(df) == 1 and df.label.iloc[0] == "herbaceous"
    with pytest.raises(ValueError):
        v.save_label(4, "sparse_veg", True, "", "", "me", root=tmp_path)


def test_accuracy_report_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setattr(v, "LABELS_DIR", tmp_path)
    monkeypatch.setattr(acc, "OUT", tmp_path / "report.md")
    strata = ["water", "bare", "sparse_veg", "dense_veg"] * 3
    labels = ["water", "bare", "herbaceous", "woody", "water", "bare", "bare", "woody",
              "water", "unsure", "herbaceous", "herbaceous"]
    pd.DataFrame({"point_id": range(12)}).to_csv(v.path("points"), index=False)
    pd.DataFrame({"point_id": range(12), "stratum": strata}).to_csv(v.path("strata"), index=False)
    v.write_sizes({"water": 100, "bare": 200, "sparse_veg": 300, "dense_veg": 400})
    for i, lab in enumerate(labels):
        v.save_label(i, lab, True, "", "", "test")
    acc.main()
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "12 of 12 points labelled, 11 used (1 can't tell)" in report
    # 10 of 11 used points agree on water / bare / vegetation (the sparse one labelled bare)
    assert "unweighted (share of points): 90.9%" in report
