# published reservoir areas vs ours

ours = phase 1 on monthly sentinel-2 composites, bed only (separately dammed lakes left out). theirs = single dates or the design level, so a few % apart is expected.

| published                          |    km² | ours                                |   ours km² |   difference % | source    |
|:-----------------------------------|-------:|:------------------------------------|-----------:|---------------:|:----------|
| area at normal water level         | 2155   | bed footprint (jrc >= 50%)          |     2106   |           -2.3 | wikipedia |
| area before the breach, sentinel-2 | 2061   | bed footprint (jrc >= 50%)          |     2106   |            2.2 | uhmi      |
| water on 14 nov 2022, landsat 8-9  | 2099.5 | bed footprint (jrc >= 50%)          |     2106   |            0.3 | lpnu      |
| water on 6 sep 2023, landsat 8-9   |  256.7 | water on the bed, 2023-09 composite |      249.2 |           -2.9 | lpnu      |
| water on 9 apr 2024, landsat 8-9   |  868.5 | water on the bed, 2024-04 composite |      888.9 |            2.3 | lpnu      |

sources:

- wikipedia: https://en.wikipedia.org/wiki/Kakhovka_Reservoir
- uhmi: https://uhmi.org.ua/conf/conference_of_young_scientists_2023/ua/book_of_abstracts_ua/Draining_of_the_Kahovka_water_reservoi_caused_by_the_russian_blowing_of_the_hydroelectric_plant_dam.html
- lpnu: https://ena.lpnu.ua/handle/ntb/118529