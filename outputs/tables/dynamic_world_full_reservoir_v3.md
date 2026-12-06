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

- overall agreement: 91.8% (cohen's kappa 0.76)
- separate lakes and ponds: 89.6% of 31 km²
- reservoir bed: 91.9% of 2076 km²

## confusion matrix, km² (rows phase 1, columns dynamic world)

| phase 1    |   water |   bare |   vegetation |
|:-----------|--------:|-------:|-------------:|
| water      |   195.6 |    0.2 |          2.2 |
| bare       |    13   |  136.6 |        124   |
| vegetation |    24.2 |    8.4 |       1602.3 |

per class: share of each phase 1 class that dynamic world calls the same (recall-like) and the other way round

| class      |   phase 1 km² |   dynamic world km² |   % of phase 1 that dw agrees with |   % of dw that phase 1 agrees with |
|:-----------|--------------:|--------------------:|-----------------------------------:|-----------------------------------:|
| water      |         198   |               232.8 |                               98.8 |                               84   |
| bare       |         273.6 |               145.2 |                               49.9 |                               94.1 |
| vegetation |        1634.9 |              1728.5 |                               98   |                               92.7 |

## what dynamic world calls each phase 1 class (row %, all dw classes)

| phase 1    |   bare |   built |   crops |   flooded_vegetation |   grass |   shrub_and_scrub |   snow_and_ice |   trees |   water |
|:-----------|-------:|--------:|--------:|---------------------:|--------:|------------------:|---------------:|--------:|--------:|
| bare       |     47 |       4 |      14 |                    1 |       0 |                24 |              1 |       4 |       4 |
| dense_veg  |      0 |       0 |      15 |                    2 |       3 |                 4 |              0 |      73 |       1 |
| sparse_veg |      2 |       3 |      27 |                    3 |       1 |                36 |              0 |      25 |       3 |
| water      |      0 |       0 |       0 |                    1 |       0 |                 0 |              0 |       0 |      99 |

## per tile

| tile        |   km² |   agreement % |   dw water km² |   phase 1 water km² |   dw bare km² |   phase 1 bare km² |
|:------------|------:|--------------:|---------------:|--------------------:|--------------:|-------------------:|
| kakhovka_01 |   9.4 |          91.3 |            8.1 |                 7.5 |           0.7 |                1.4 |
| kakhovka_02 |  61.5 |          94.9 |           20.9 |                19.4 |           3.8 |                6   |
| kakhovka_03 | 296.4 |          91.5 |            1.1 |                 0.7 |          29.3 |               50.7 |
| kakhovka_04 | 321.4 |          91.5 |           20.7 |                19.2 |          12.4 |               37.7 |
| kakhovka_05 |  38.6 |          95.9 |            1.2 |                 1.1 |           1.3 |                2.6 |
| kakhovka_06 | 188.6 |          91.9 |           20.1 |                16.9 |          17.2 |               27.4 |
| kakhovka_07 | 213.7 |          90.4 |           44.6 |                38.8 |          20   |               34.9 |
| kakhovka_08 | 279.6 |          93.6 |           21.6 |                17.6 |           8.3 |               20.7 |
| kakhovka_09 | 146.6 |          96.3 |            6.1 |                 3.9 |           4   |                6.7 |
| kakhovka_10 |  45   |          87.9 |            5.6 |                 4.8 |           3.9 |                8.1 |
| kakhovka_11 | 141.2 |          87.3 |           22.1 |                17.8 |          14.8 |               28   |
| kakhovka_12 |  89.8 |          91.3 |            8.8 |                 7.4 |           6.5 |               12.6 |
| kakhovka_13 | 104.5 |          92   |           13.6 |                11.4 |           5.1 |               11.3 |
| kakhovka_14 | 110.5 |          91.1 |           21.9 |                17.6 |           7.1 |               12.5 |
| kakhovka_15 |  59.7 |          91   |           16.2 |                13.8 |          10.6 |               13.2 |
