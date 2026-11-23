# accuracy of phase 1 on the whole reservoir bed against the blind validation labels from
# apps/validation_app.py. each point is compared in the month of its high-res photo (july 2023 to
# september 2025). compares on water / bare / vegetation (herbaceous and woody vs sparse and dense
# don't line up), weights by stratum, and also shows the full phase 1 x label table.
# writes outputs/tables/validation_matched.md.
#
# usage: python scripts/validation_accuracy.py

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

import pandas as pd

from src.config import ROOT
from src.labeling import validation as v

OUT = ROOT / "outputs" / "tables" / "validation_matched.md"


def main():
    labels = v.load_labels()
    if not len(labels):
        sys.exit("no validation labels yet: streamlit run apps/validation_app.py")
    strata = pd.read_csv(v.path("strata"))
    sizes = json.loads(v.path("sizes").read_text())
    n_points = len(pd.read_csv(v.path("points")))
    df = labels.merge(strata, on="point_id")
    used = df[df.label != "unsure"].copy()
    used["phase1"] = used.stratum.map(v.TO_COMMON_PHASE1)
    used["hand"] = used.label.map(v.TO_COMMON_LABEL)

    est = v.stratified_estimates(used.stratum, used.phase1, used.hand, sizes)
    common = ["water", "bare", "vegetation"]
    counts = pd.crosstab(used.phase1.rename("phase 1"), used.hand.rename("hand label")) \
        .reindex(index=common, columns=common, fill_value=0)
    full = pd.crosstab(df.stratum.rename("phase 1"), df.label.rename("hand label")) \
        .reindex(index=list(v.PHASE1.values()), columns=list(v.CLASSES), fill_value=0)
    per_class = pd.DataFrame({
        "user's accuracy (map says it, it is)": est["users"],
        "producer's accuracy (it is, map says it)": est["producers"],
    }).reindex(common).round(3)
    months = pd.read_csv(v.path("points"))[["point_id", "month"]].merge(used, on="point_id")
    by_year = months.assign(year=months.month.str[:4]).groupby("year").apply(
        lambda g: pd.Series({"points": len(g), "agree": round((g.phase1 == g.hand).mean(), 3)}),
        include_groups=False)

    lines = ["# validation, whole reservoir bed", "",
             f"{len(labels)} of {n_points} points labelled, {len(used)} used "
             f"({(df.label == 'unsure').sum()} can't tell). each point is compared in the month "
             "its high-res photo was taken (july 2023 to september 2025, summer only), which "
             f"covers {sum(sizes.values()) / 1e4:.0f} km² of the 2,106 km² bed. points were drawn "
             "at random within each phase 1 class, so the estimates below are weighted by how "
             "much of that area each class covers (olofsson et al. 2014).", "",
             f"- overall accuracy, water / bare / vegetation, area-weighted: "
             f"{100 * est['overall']:.1f}%",
             f"- same, unweighted (share of points): {100 * (used.phase1 == used.hand).mean():.1f}%",
             "", "## per class, area-weighted", "", per_class.to_markdown(), "",
             "## confusion matrix, points (rows phase 1, columns hand label)", "",
             counts.to_markdown(), "",
             "## all phase 1 classes x all hand labels, points", "",
             "shows how much of sparse and dense is herbaceous vs woody.", "",
             full.to_markdown(), "",
             "## points and unweighted agreement per photo year", "",
             by_year.to_markdown(), "",
             "no corrected area estimates: the points come from different months, so there is "
             "no single date the areas would be for.", ""]
    if len(labels) < n_points:
        lines += [f"not all points are labelled yet ({len(labels)} of {n_points}): "
                  "classes with few points have wide intervals.", ""]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
