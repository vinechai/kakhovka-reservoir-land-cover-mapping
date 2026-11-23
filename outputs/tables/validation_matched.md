# validation, whole reservoir bed

150 of 150 points labelled, 150 used (0 can't tell). each point is compared in the month its high-res photo was taken (july 2023 to september 2025, summer only), which covers 1330 km² of the 2,106 km² bed. points were drawn at random within each phase 1 class, so the estimates below are weighted by how much of that area each class covers (olofsson et al. 2014).

- overall accuracy, water / bare / vegetation, area-weighted: 81.9%
- same, unweighted (share of points): 76.7%

## per class, area-weighted

|            |   user's accuracy (map says it, it is) |   producer's accuracy (it is, map says it) |
|:-----------|---------------------------------------:|-------------------------------------------:|
| water      |                                  0.816 |                                      0.584 |
| bare       |                                  0.789 |                                      0.826 |
| vegetation |                                  0.845 |                                      0.941 |

## confusion matrix, points (rows phase 1, columns hand label)

| phase 1    |   water |   bare |   vegetation |
|:-----------|--------:|-------:|-------------:|
| water      |      31 |      6 |            1 |
| bare       |       6 |     30 |            2 |
| vegetation |       7 |     13 |           54 |

## all phase 1 classes x all hand labels, points

shows how much of sparse and dense is herbaceous vs woody.

| phase 1    |   water |   bare |   herbaceous |   woody |   unsure |
|:-----------|--------:|-------:|-------------:|--------:|---------:|
| water      |      31 |      6 |            1 |       0 |        0 |
| bare       |       6 |     30 |            2 |       0 |        0 |
| sparse_veg |       5 |     13 |           13 |       6 |        0 |
| dense_veg  |       2 |      0 |           15 |      20 |        0 |

## points and unweighted agreement per photo year

|   year |   points |   agree |
|-------:|---------:|--------:|
|   2023 |       37 |   0.784 |
|   2024 |       97 |   0.753 |
|   2025 |       16 |   0.812 |

no corrected area estimates: the points come from different months, so there is no single date the areas would be for.
