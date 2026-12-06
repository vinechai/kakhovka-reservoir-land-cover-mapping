# published reservoir areas vs ours

ours = phase 1 on monthly sentinel-2 composites, bed only (separately dammed lakes left out), before (old rules, baseline_v2) and after the green-water rule (baseline_v3). theirs = single dates or the design level, so a few % apart is expected.

| published                          |    km² |   ours, old rules |   diff %, old rules |   ours, + green-water rule |   diff %, + green-water rule | ours                                | source    |
|:-----------------------------------|-------:|------------------:|--------------------:|---------------------------:|-----------------------------:|:------------------------------------|:----------|
| area at normal water level         | 2155   |            2106   |                -2.3 |                     2106   |                         -2.3 | bed footprint (jrc >= 50%)          | wikipedia |
| area before the breach, sentinel-2 | 2061   |            2106   |                 2.2 |                     2106   |                          2.2 | bed footprint (jrc >= 50%)          | uhmi      |
| water on 14 nov 2022, landsat 8-9  | 2099.5 |            2106   |                 0.3 |                     2106   |                          0.3 | bed footprint (jrc >= 50%)          | lpnu      |
| water on 6 sep 2023, landsat 8-9   |  256.7 |             249.2 |                -2.9 |                      338.3 |                         31.8 | water on the bed, 2023-09 composite | lpnu      |
| water on 9 apr 2024, landsat 8-9   |  868.5 |             888.9 |                 2.3 |                     1101.6 |                         26.8 | water on the bed, 2024-04 composite | lpnu      |

sources:

- wikipedia: https://en.wikipedia.org/wiki/Kakhovka_Reservoir
- uhmi: https://uhmi.org.ua/conf/conference_of_young_scientists_2023/ua/book_of_abstracts_ua/Draining_of_the_Kahovka_water_reservoi_caused_by_the_russian_blowing_of_the_hydroelectric_plant_dam.html
- lpnu: https://ena.lpnu.ua/handle/ntb/118529