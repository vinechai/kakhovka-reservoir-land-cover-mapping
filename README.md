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
- dense vegetation: ndvi >= 0.5
- sparse vegetation: ndvi 0.3 to 0.5
- bare: everything else
- snow/ice: bright and "wet" pixels (nir > 0.11 and green > 0.10) in november to march only. in summer the same signature is a pale wet shoreline, so it stays bare

the cut-offs were checked against hand labels in the test area and barely move when re-tuned in cross-validation.

## results

whole reservoir bed (2,106 km²), august of each year, km²:

| | water | bare | sparse | dense |
|---|---|---|---|---|
| may 2023 (before) | 2100 | 5 | 1 | 1 |
| aug 2023 | 383 | 1282 | 263 | 177 |
| aug 2024 | 210 | 484 | 247 | 1164 |
| aug 2025 | 154 | 301 | 325 | 1326 |
| aug 2026 | 163 | 206 | 236 | 1500 |

water remaining, split into the river reach right below the dniprohes dam (tiles 01-02, where the old bed is the dnipro channel itself), separately dammed lakes and ponds (open water and ice), and the rest of the bed, km²:

| | dnipro below dniprohes | separate lakes and ponds | rest of the bed | total |
|---|---|---|---|---|
| may 2023 (before) | 68 | 29 | 2032 | 2128 |
| aug 2023 | 28 | 28 | 355 | 411 |
| aug 2024 | 23 | 25 | 187 | 236 |
| aug 2025 | 24 | 23 | 130 | 177 |
| aug 2026 | 24 | 20 | 139 | 183 |

what "water remaining" means depends on what you count. august 2026, km²:

| | km² |
|---|---|
| main reservoir bed only (tiles 03-15) | 139 |
| + dnipro below the dniprohes dam at zaporizhzhia (tiles 01-02, river even before 2023) | 24 |
| = whole old bed (the water column in the first table) | 163 |
| + separately dammed lakes and ponds (lyman, cooling pond, small ponds) | 20 |
| = everything inside the old reservoir outline | 183 |

so "main reservoir only" is 139 km² and "everything" is 183 km². the dniprohes dam is the one upstream at zaporizhzhia, not the destroyed kakhovka dam. the 139 still includes the restored dnipro channel through the main bed, there is no line in the data between river and leftover reservoir water there.

- three summers after the collapse, 1,500 of 2,106 km² (71%) is dense vegetation
- the wide middle of the reservoir dried almost completely, the narrow parts at both ends keep more water (`outputs/tables/baseline_v2_tiles_august.csv`)
- bilozerskyi lyman went from 14.2 to 10.6 km² of water (august 2023 to 2026) and the cooling pond from 8.7 to 6.4 km². the contact sheets show a real dry rim on both, but part of the cooling pond's loss is algae read as vegetation

![timeseries](outputs/figures/baseline_v2_timeseries_full_reservoir.png)
![water split](outputs/figures/baseline_v2_water_split_full_reservoir.png)
![maps](outputs/figures/baseline_v2_strip_full_reservoir.png)

## validation

hand labels (test area only, 297 points labelled on high-res imagery, never used to tune anything): phase 1 accuracy 0.758, macro f1 0.755. f1 per class: water 0.86, bare 0.75, sparse 0.53, dense 0.88 (`outputs/tables/evaluation_test.md`).

hand labels across the whole reservoir (150 random points, stratified by map class, each judged on the esri photo and a sentinel-2 composite of the same month, july 2023 to september 2025, `outputs/tables/validation_matched.md`). only bed with a summer photo from after the collapse could be used, 1,330 of 2,106 km²:

- overall accuracy on water / bare / vegetation 81.9% (area-weighted), 76.7% of points
- vegetation: 85% of what the map calls vegetation is vegetation, and 94% of real vegetation is found
- bare: 79% and 83%. 13 of 37 sparse vegetation points were bare on the photo
- water: 82% of map water is water, but only 58% of real water is found. the missed water is green with algae or plants (ndvi around 0.4, so mapped as vegetation) or very shallow over mud
- 39 of 150 labels were marked not confident, mostly dark liquid mud with ripples, which is hard to call water or bare even on the photo

google dynamic world, august 2025, whole footprint. a second opinion from another model, not ground truth (`outputs/tables/dynamic_world_full_reservoir.md`):

- 90.9% agreement on water / bare / vegetation (cohen's kappa 0.74)
- when phase 1 says water, dynamic world agrees 99.6% of the time. when phase 1 says bare, only 47%
- dynamic world calls 73% of our dense vegetation trees

published areas (`outputs/tables/published_comparison.md`):

| | published km² | ours km² |
|---|---|---|
| area at normal water level ([wikipedia](https://en.wikipedia.org/wiki/Kakhovka_Reservoir)) | 2155 | 2106 |
| before the breach, sentinel-2 ([uhmi](https://uhmi.org.ua/conf/conference_of_young_scientists_2023/ua/book_of_abstracts_ua/Draining_of_the_Kahovka_water_reservoi_caused_by_the_russian_blowing_of_the_hydroelectric_plant_dam.html)) | 2061 | 2106 |
| water on 6 sep 2023, landsat ([lviv polytechnic](https://ena.lpnu.ua/handle/ntb/118529)) | 256.7 | 249.2 |
| water on 9 apr 2024, landsat (same study) | 868.5 | 888.9 |

## limitations

- bare is the weakest class. dynamic world calls 125 km² of our august 2025 "bare" vegetation, mostly thin dry scrub whose ndvi drops under 0.3 in late summer. on the hand labels, 24 of 111 bare points were mapped as sparse and 16 of 52 sparse points as bare
- winter: snow and low sun hide the ground. 5 of the 39 post-collapse months are mostly snow or cloud (or missing tiles) and are drawn faded. snow on land and ice on water look the same, so winter water on the bed isn't counted
- shallow water: mndwi > 0 misses muddy and plant-filled shallow water. dynamic world finds 233 km² of water in august 2025 against our 177, and the hand labels in the test area estimate 31.1 km² of water (95% interval 24.6-37.6) where the map has 23.1
- vegetation is split by how green a pixel is, not by plant type. young willow, reeds and grass (1-2 m) look alike from above

## future work: phase 2

a small cnn (5 conv layers, 110 m view, 3 months of input) was trained in the test area on confident phase 1 pixels plus 179 hand labels and compared on the same 297 test points: accuracy 0.741, macro f1 0.696, worse than phase 1 mainly on sparse vegetation (f1 0.35). next steps:

- green, algae-filled water: real vegetation is bright in near-infrared (median 0.33 on the validation points), the missed water much darker (0.11), so a near-infrared check could separate them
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
python scripts/run_baseline_all.py          # phase 1 on every tile
python scripts/full_reservoir_outputs.py    # totals, water split, charts, maps, gif
python scripts/sample_validation_points.py  # 150 blind validation points, each in the month of its esri photo
streamlit run apps/validation_app.py        # label them (saved in data/labels/, not in git)
python scripts/validation_accuracy.py       # accuracy and confusion matrix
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
outputs/web/        class overlays for a web map (12 months) and a draft story page
tests/              pytest, run by github actions on every push
data/               rasters (not in git)
```
