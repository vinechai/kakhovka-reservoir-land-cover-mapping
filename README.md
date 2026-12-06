# kakhovka reservoir: land cover after the dam collapse

the kakhovka dam on the dnipro was destroyed on 6 june 2023 and the reservoir behind it drained within days. this project maps what happened to the old lake bed every month since, from free sentinel-2 imagery: how much is still water, how much is bare sediment, and how fast it is turning green. before the dam was built in 1956 this area was velykyi luh, a large floodplain of meadows and willow woods ([science](https://www.science.org/content/article/ukrainian-scientists-tally-grave-environmental-consequences-kakhovka-dam-disaster)).

live explorer (velykyi luh test area): https://kakhovka-reservoir-land-cover-mapping.streamlit.app/

## question

what covers the 2,106 km² of former reservoir bed each month after the collapse, and how much of the water that is left is really leftover reservoir water?

## data

- sentinel-2 surface reflectance, monthly median composites through google earth engine: 48 months (9 before the collapse, 2019 to may 2023, as the full-lake reference, then every month from june 2023 to august 2026), 10 bands including red-edge, clouds masked with s2cloudless and cloud score+ as a fallback
- reservoir outline from jrc global surface water: pixels that were water at least 50% of the time in 1984-2021 and connected to the main water body. separately dammed lakes inside the old outline (bilozerskyi lyman, the enerhodar cooling pond) and small ponds are kept as their own regions, so they don't count as reservoir water
- the reservoir is split into 15 tiles of ~490 km² on a 10 m utm grid. each tile owns its own box, so totals add up with no double counting
- december 2024 has no sentinel-2 scenes at all over 4 of the tiles, so that month is incomplete and drawn faded

## phase 1: index thresholds

no learning, one rule per pixel:

- water: mndwi > 0 (mndwi instead of ndwi because algae-rich water fools ndwi)
- green water: also water if near-infrared (b8) < 0.12 and mndwi > -0.45, april to october. water full of green algae or plants has an ndvi of a plant, but stays dark in near-infrared, real plants don't. added after the whole-reservoir validation, tuned only on the test-area labels (`scripts/tune_green_water.py`, `outputs/tables/green_water_rule.md`)
- dense vegetation: ndvi >= 0.5
- sparse vegetation: ndvi 0.3 to 0.5
- bare: everything else
- snow/ice: bright and "wet" pixels (nir > 0.11 and green > 0.10) in november to march only. in summer the same signature is a pale wet shoreline, so it stays bare

the ndvi cut-offs were checked against hand labels in the test area and barely move when re-tuned in cross-validation. maps with the green-water rule are `baseline_v3`, the ones before it `baseline_v2` (both kept).

## results

whole reservoir bed (2,106 km²), august of each year, km². with the green-water rule, and before it in brackets:

| | water | bare | sparse | dense |
|---|---|---|---|---|
| may 2023 (before) | 2105 (2100) | 0 (5) | 0 (1) | 1 (1) |
| aug 2023 | 485 (383) | 1200 (1282) | 245 (263) | 176 (177) |
| aug 2024 | 269 (210) | 439 (484) | 235 (247) | 1163 (1164) |
| aug 2025 | 174 (154) | 285 (301) | 321 (325) | 1326 (1326) |
| aug 2026 | 189 (163) | 190 (206) | 228 (236) | 1498 (1500) |

water remaining, split into the river reach right below the dniprohes dam (tiles 01-02, where the old bed is the dnipro channel itself), separately dammed lakes and ponds (open water and ice), and the rest of the bed, km² (before the rule in brackets):

| | dnipro below dniprohes | separate lakes and ponds | rest of the bed | total |
|---|---|---|---|---|
| may 2023 (before) | 69 (68) | 30 (29) | 2035 (2032) | 2134 (2128) |
| aug 2023 | 31 (28) | 29 (28) | 454 (355) | 514 (411) |
| aug 2024 | 27 (23) | 26 (25) | 241 (187) | 295 (236) |
| aug 2025 | 27 (24) | 24 (23) | 147 (130) | 198 (177) |
| aug 2026 | 26 (24) | 21 (20) | 163 (139) | 210 (183) |

what "water remaining" means depends on what you count. august 2026, km²:

| | km² | before the rule |
|---|---|---|
| main reservoir bed only (tiles 03-15) | 163 | 139 |
| + dnipro below the dniprohes dam at zaporizhzhia (tiles 01-02, river even before 2023) | 26 | 24 |
| = whole old bed (the water column in the first table) | 189 | 163 |
| + separately dammed lakes and ponds (lyman, cooling pond, small ponds) | 21 | 20 |
| = everything inside the old reservoir outline | 210 | 183 |

so "main reservoir only" is 163 km² and "everything" is 210 km². the dniprohes dam is the one upstream at zaporizhzhia, not the destroyed kakhovka dam. the 163 still includes the restored dnipro channel through the main bed, there is no line in the data between river and leftover reservoir water there.

- three summers after the collapse, 1,498 of 2,106 km² (71%) is dense vegetation
- the wide middle of the reservoir dried almost completely, the narrow parts at both ends keep more water (`outputs/tables/baseline_v3_tiles_august.csv`)
- bilozerskyi lyman went from 14.2 to 10.6 km² of water (august 2023 to 2026) and the cooling pond from 8.8 to 7.2 km² (8.7 to 6.4 before the rule: part of the pond's loss was algae read as vegetation, the green-water rule gets some of it back). the contact sheets show a real dry rim on both
- the green-water rule adds the most water in spring (+213 km² in april 2024, +278 in april 2026) and in the first summer (+100 km² in august 2023), little by august 2025-2026 (+20 to 26 km²)

![timeseries](outputs/figures/baseline_v3_timeseries_full_reservoir.png)
![water split](outputs/figures/baseline_v3_water_split_full_reservoir.png)
![maps](outputs/figures/baseline_v3_strip_full_reservoir.png)

## validation

hand labels (test area only, 297 points labelled on high-res imagery, never used to tune anything): accuracy 0.771, macro f1 0.769, f1 per class water 0.91, bare 0.76, sparse 0.53, dense 0.88. before the green-water rule: accuracy 0.758, macro f1 0.755, water f1 0.86 (`outputs/tables/evaluation_test.md`, `outputs/tables/green_water_rule.md`).

hand labels across the whole reservoir (150 random points, stratified by map class, each judged on the esri photo and a sentinel-2 composite of the same month, july 2023 to september 2025, `outputs/tables/validation_matched.md`). only bed with a summer photo from after the collapse could be used, 1,330 of 2,106 km². these labels were not used to tune the green-water rule, only to check it at the end:

| | with the green-water rule | before it |
|---|---|---|
| overall, area-weighted | 83.8% | 81.9% |
| share of points | 79.3% | 76.7% |
| water: map right / found | 77% / 77% | 82% / 58% |
| bare: map right / found | 85% / 77% | 79% / 83% |
| vegetation: map right / found | 87% / 93% | 85% / 94% |

- before the rule, the missed water was green with algae or plants (ndvi around 0.4, so mapped as vegetation) or very shallow over mud
- 13 of 37 points the map called sparse vegetation were bare on the photo
- 39 of 150 labels were marked not confident, mostly dark liquid mud with ripples, which is hard to call water or bare even on the photo
- the rule tied in tuning with the same cut-off and no mndwi floor. that version scores 85.8% here but wasn't picked: picking by these labels would make them tuning data

google dynamic world, august 2025, whole footprint. a second opinion from another model, not ground truth (`outputs/tables/dynamic_world_full_reservoir_v3.md`, before the rule `dynamic_world_full_reservoir.md`):

- 91.8% agreement on water / bare / vegetation, cohen's kappa 0.76 (90.9% and 0.74 before the rule)
- when phase 1 says water, dynamic world agrees 98.8% of the time. when phase 1 says bare, only 50%
- dynamic world still finds more water than we do: 233 km² against our 198 (177 before the rule)
- dynamic world calls 73% of our dense vegetation trees

published areas (`outputs/tables/published_comparison.md`):

| | published km² | ours km² | before the rule |
|---|---|---|---|
| area at normal water level ([wikipedia](https://en.wikipedia.org/wiki/Kakhovka_Reservoir)) | 2155 | 2106 | 2106 |
| before the breach, sentinel-2 ([uhmi](https://uhmi.org.ua/conf/conference_of_young_scientists_2023/ua/book_of_abstracts_ua/Draining_of_the_Kahovka_water_reservoi_caused_by_the_russian_blowing_of_the_hydroelectric_plant_dam.html)) | 2061 | 2106 | 2106 |
| water on 6 sep 2023, landsat ([lviv polytechnic](https://ena.lpnu.ua/handle/ntb/118529)) | 256.7 | 338.3 | 249.2 |
| water on 9 apr 2024, landsat (same study) | 868.5 | 1101.6 | 888.9 |

the two landsat numbers matched the old rules within 3%, the new ones are 27-32% above them. the hand labels and dynamic world point the other way. they may use a water index with the same blind spot for green water, or the rule may call wet mud and flooded spring meadows water. so the water totals are uncertain, most of all in spring and in 2023.

## limitations

- bare is the weakest class. dynamic world calls 124 km² of our august 2025 "bare" vegetation, mostly thin dry scrub whose ndvi drops under 0.3 in late summer. on the test-area hand labels, 24 of 111 bare points were mapped as sparse and 16 of 52 sparse points as bare
- winter: snow and low sun hide the ground. 5 of the 39 post-collapse months are mostly snow or cloud (or missing tiles) and are drawn faded. snow on land and ice on water look the same, so winter water on the bed isn't counted. the green-water rule is off in november to march, so water jumps a little from march to april
- water: see the published areas above. the green-water rule was tuned on summer 2024 and spring 2025 photos only, never on the fresh mud of 2023
- vegetation is split by how green a pixel is, not by plant type. young willow, reeds and grass (1-2 m) look alike from above

## future work: phase 2

a small cnn (5 conv layers, 110 m view, 3 months of input) was trained in the test area on confident phase 1 pixels plus 179 hand labels and compared on the same 297 test points: accuracy 0.741, macro f1 0.696, worse than phase 1 mainly on sparse vegetation (f1 0.35). next steps:

- hand labels from 2023 and from spring, to check the green-water rule where it adds the most water
- more hand labels of sparse vegetation and bare ground in late summer, the two classes where phase 1 is least sure
- use the red-edge bands (now pulled for every tile) for the sparse / bare boundary
- train and test across the whole reservoir, not one test area
- a vegetation type map (forest vs herbaceous) once there are labels to check it against

## running locally

```bash
pip install -r requirements.txt
earthengine authenticate
cp .env.example .env                        # set GEE_PROJECT to your earth engine cloud project
python scripts/pull_full_jrc.py             # reservoir outline, whole reservoir
python scripts/build_full_reservoir.py      # regions and tiles
python scripts/pull_all_areas.py            # 48 months x 15 tiles, ~20 h, safe to restart
python scripts/run_baseline_all.py          # phase 1 on every tile (baseline_v3)
python scripts/full_reservoir_outputs.py    # totals, water split, charts, maps, gif
python scripts/sample_validation_points.py  # 150 blind validation points, each in the month of its esri photo
streamlit run apps/validation_app.py        # label them (saved in data/labels/, not in git)
python scripts/validation_accuracy.py       # accuracy and confusion matrix
python scripts/tune_green_water.py          # tune the green-water rule, check it on all label sets
python scripts/prepush_check.py             # nothing big or secret tracked
pytest
```

`GEE_PROJECT` can also be set as an environment variable. if it isn't set anywhere, earth engine uses the project saved with `earthengine set_project`.

## structure

```
src/                config, earth engine downloads, regions and tiles, phase 1, cnn, stats
scripts/            everything you run
apps/               streamlit explorer and labelling apps
labels/             sampled points and hand labels (test area)
explorer_data/      slim map copies for the online explorer
outputs/tables/     every number in this readme
outputs/figures/    charts, map strips, gifs
outputs/web/        class overlays for a web map (12 sharp months, every month at 100 m) and a draft story page
tests/              pytest, run by github actions on every push
data/               rasters (not in git)
```
