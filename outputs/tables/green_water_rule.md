# green-water rule

phase 1 adds one rule: a pixel mndwi doesn't call water is water anyway when it is dark in near-infrared (B8 < 0.12) and mndwi > -0.45. green algae or plants on water push ndvi up, but water still absorbs near-infrared, so real vegetation is much brighter there.

tuned on the velykyi luh pilot + train labels (179 points), best macro f1 over the grid. the other two sets were not used to pick the numbers.

| labels | accuracy | macro f1 | f1 per class |
|---|---|---|---|
| velykyi luh pilot + train (tuning), old rule | 0.804 | 0.788 | water 0.81, bare 0.83, sparse_veg 0.61, dense_veg 0.91 |
| velykyi luh pilot + train (tuning), new rule | 0.832 | 0.826 | water 0.93, bare 0.84, sparse_veg 0.63, dense_veg 0.91 |
| velykyi luh test, 297 points, old rule | 0.758 | 0.755 | water 0.86, bare 0.75, sparse_veg 0.53, dense_veg 0.88 |
| velykyi luh test, 297 points, new rule | 0.771 | 0.769 | water 0.91, bare 0.76, sparse_veg 0.53, dense_veg 0.88 |

## final check: whole-reservoir validation labels (150 points)

| rule | overall, area-weighted | points agreeing | water: map right / found | bare: map right / found | vegetation: map right / found |
|---|---|---|---|---|---|
| old | 81.9% | 76.7% | 0.82 / 0.58 | 0.79 / 0.83 | 0.85 / 0.94 |
| new | 83.8% | 79.3% | 0.77 / 0.77 | 0.85 / 0.77 | 0.87 / 0.93 |
| new without the mndwi floor (tied in tuning, not chosen) | 85.8% | 80.7% | 0.79 / 0.86 | 0.90 / 0.77 | 0.87 / 0.93 |

10 of 150 validation points change class under the new rule: sparse_veg -> water (hand label water), sparse_veg -> water (hand label water), bare -> water (hand label water), sparse_veg -> water (hand label water), bare -> water (hand label bare), bare -> water (hand label bare), bare -> water (hand label water), bare -> water (hand label water), sparse_veg -> water (hand label woody), sparse_veg -> water (hand label water).

## tuning grid, best 10

|   nir_below |   mndwi_above |   macro_f1 |   accuracy |
|------------:|--------------:|-----------:|-----------:|
|        0.12 |         -0.45 |      0.826 |      0.832 |
|        0.12 |         -1    |      0.826 |      0.832 |
|        0.12 |         -0.5  |      0.826 |      0.832 |
|        0.13 |         -0.3  |      0.825 |      0.832 |
|        0.13 |         -0.15 |      0.825 |      0.832 |
|        0.12 |         -0.3  |      0.825 |      0.832 |
|        0.13 |         -0.25 |      0.825 |      0.832 |
|        0.13 |         -0.2  |      0.825 |      0.832 |
|        0.14 |         -0.15 |      0.825 |      0.832 |
|        0.14 |         -0.2  |      0.825 |      0.832 |
