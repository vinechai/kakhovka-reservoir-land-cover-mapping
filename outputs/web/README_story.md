# story page: how it works

`index.html` is one file: text at the top, styles in `<style>`, the code in `<script>` at the bottom. it reads two data files next to it: `overlays.json` (which png is which month, and where the pngs sit on the map) and `series.json` (km² per class per month, for the chart).

view it locally (fetch() doesn't work from a double-clicked file):

```bash
python -m http.server -d outputs/web 8000
```

then open http://localhost:8000.

## the parts

- chapters 1-7: one map stays fixed on screen (`#map-wrap`, css `position: sticky`) and the text cards (`<div class="step" data-step="...">`) scroll over it. the scrollama library watches which card is in the middle of the screen and calls `show(name)`
- `CHAPTERS` at the top of the script says, per card name, which month's map to show and where the camera flies (`center` is [longitude, latitude], `zoom` 8 = whole reservoir, 10-11 = one area, 12+ = one lake)
- chapter 3 (`month: "play"`): while that card is active, a timer swaps the map image every `FRAME_MS` milliseconds through all months after the collapse. it doesn't autoplay for people who turned off animations in their system settings
- chapter 8: two maps on top of each other with the same camera. the top one (after) is cut off with css `clip-path` at the slider position, so you see before on the left and after on the right
- chapter 9: the chart is drawn by hand as svg from `series.json`. moving the pointer over it, dragging the slider below or using the arrow keys picks a month, and the map above swaps to that month's image. months that are mostly snow or cloud are grey bands and the lines skip them
- chapter 10 and the sources list are plain html

## common edits

- change text: edit the html inside a card. numbers are typed in, they come from `outputs/tables/baseline_v3_*`
- add a chapter to the scrolling part: copy a `<div class="step" data-step="new">` block, then add `new: { month: "2025-08", center: [34.3, 47.3], zoom: 9 }` to `CHAPTERS`. the 12 months with sharp maps are listed in `overlays.json` under `months`; any other month uses the coarser 100 m map
- add a source: add `<li id="src-14">` to the list at the bottom and link it in the text with `<a class="cite" href="#src-14">14</a>`
- colours: the class colours are css variables at the top (`--water`, `--bare`, ...), light theme first, then dark. they must stay the same as the map pngs, which use `src/palette.py`
- new months or a new map version: run `python scripts/export_web_overlays.py`, it rewrites the pngs, `overlays.json` and `series.json`

## libraries

maplibre gl 4.7.1 (the maps) and scrollama 3.2.0 (which card is on screen), both loaded from unpkg. the basemap photos are esri world imagery tiles.
