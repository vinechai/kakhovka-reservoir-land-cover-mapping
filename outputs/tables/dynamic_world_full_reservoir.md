# phase 1 vs google dynamic world, 2025-08, whole reservoir footprint

a second opinion, not ground truth: dynamic world is another model (a cnn trained on hand-labelled sentinel-2 tiles worldwide). where both agree, the story holds up; where they differ, either could be wrong. the hand-labelled test set (velykyi_luh) is still the only accuracy measure.

## how the two were made comparable

- footprint: jrc water >= 50% of 1984-2021 (reservoir bed + separate lakes and ponds), each tile's own box, 10 m pixels on the same grid
- phase 1: monthly median composite, index thresholds. dynamic world: the most common label of each pixel over all august scenes
- footprint pixels: 2137 km². left out: no clear view in either map (0.0 km²), snow/ice or built (30.5 km²). scored: 2106 km²

crosswalk:

| phase 1 | dynamic world | common class |
|---|---|---|
| water | water | water |
| bare | bare | bare |
| sparse_veg, dense_veg | trees, grass, shrub_and_scrub, flooded_vegetation, crops | vegetation |
| snow_ice | snow_and_ice, built | left out |

## agreement

- overall agreement: 90.9% (cohen's kappa 0.74)
- separate lakes and ponds: 88.5% of 31 km²
- reservoir bed: 91.0% of 2076 km²

## confusion matrix, km² (rows phase 1, columns dynamic world)

| phase 1    |   water |   bare |   vegetation |
|:-----------|--------:|-------:|-------------:|
| water      |   176   |    0   |          0.7 |
| bare       |    29   |  136.8 |        124.9 |
| vegetation |    27.8 |    8.4 |       1602.9 |

per class: share of each phase 1 class that dynamic world calls the same (recall-like) and the other way round

| class      |   phase 1 km² |   dynamic world km² |   % of phase 1 that dw agrees with |   % of dw that phase 1 agrees with |
|:-----------|--------------:|--------------------:|-----------------------------------:|-----------------------------------:|
| water      |         176.8 |               232.8 |                               99.6 |                               75.6 |
| bare       |         290.7 |               145.2 |                               47.1 |                               94.2 |
| vegetation |        1639   |              1728.5 |                               97.8 |                               92.7 |

## what dynamic world calls each phase 1 class (row %, all dw classes)

| phase 1    |   bare |   built |   crops |   flooded_vegetation |   grass |   shrub_and_scrub |   snow_and_ice |   trees |   water |
|:-----------|-------:|--------:|--------:|---------------------:|--------:|------------------:|---------------:|--------:|--------:|
| bare       |     45 |       4 |      13 |                    1 |       0 |                22 |              1 |       3 |       9 |
| dense_veg  |      0 |       0 |      15 |                    2 |       3 |                 4 |              0 |      73 |       1 |
| sparse_veg |      2 |       3 |      26 |                    3 |       1 |                36 |              0 |      25 |       4 |
| water      |      0 |       0 |       0 |                    0 |       0 |                 0 |              0 |       0 |     100 |

## per tile

| tile        |   km² |   agreement % |   dw water km² |   phase 1 water km² |   dw bare km² |   phase 1 bare km² |
|:------------|------:|--------------:|---------------:|--------------------:|--------------:|-------------------:|
| kakhovka_01 |   9.4 |          82.8 |            8.1 |                 6.7 |           0.7 |                2.2 |
| kakhovka_02 |  61.5 |          92.5 |           20.9 |                17.9 |           3.8 |                7.5 |
| kakhovka_03 | 296.4 |          91.5 |            1.1 |                 0.6 |          29.3 |               50.8 |
| kakhovka_04 | 321.4 |          91.1 |           20.7 |                18.1 |          12.4 |               38.7 |
| kakhovka_05 |  38.6 |          95.7 |            1.2 |                 1   |           1.3 |                2.6 |
| kakhovka_06 | 188.6 |          90.6 |           20.1 |                14.1 |          17.2 |               29.6 |
| kakhovka_07 | 213.7 |          89.1 |           44.6 |                35.9 |          20   |               37.3 |
| kakhovka_08 | 279.6 |          92.7 |           21.6 |                14.1 |           8.3 |               23.3 |
| kakhovka_09 | 146.6 |          95.7 |            6.1 |                 2.9 |           4   |                7.4 |
| kakhovka_10 |  45   |          86.8 |            5.6 |                 4.3 |           3.9 |                8.5 |
| kakhovka_11 | 141.2 |          85.9 |           22.1 |                15.5 |          14.8 |               29.9 |
| kakhovka_12 |  89.8 |          90.4 |            8.8 |                 6.5 |           6.5 |               13.3 |
| kakhovka_13 | 104.5 |          91.1 |           13.6 |                10.4 |           5.1 |               12   |
| kakhovka_14 | 110.5 |          89.7 |           21.9 |                15.8 |           7.1 |               13.9 |
| kakhovka_15 |  59.7 |          89.7 |           16.2 |                13   |          10.6 |               13.8 |
