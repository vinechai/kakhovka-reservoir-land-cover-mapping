# full reservoir totals and maps: the 15 tiles must stitch into one grid with nothing lost or
# counted twice, and "water remaining" must be split the way the notes say.

import numpy as np
import pandas as pd
import pytest
import rasterio
from rasterio.transform import from_origin

import scripts.export_web_overlays as web
import scripts.full_reservoir_outputs as fo
from src.config import CRS, FULL_RESERVOIR_TILES, SCALE, TILE_UTM_BOXES
from src.data import gee


def test_tile_boxes_fit_their_download_grid():
    # each tile reads only its own box out of its download: the box must sit on the 10 m grid,
    # inside the downloaded area, and be a whole number of 50 m mosaic pixels
    for name, box in TILE_UTM_BOXES.items():
        x_min, y_max, w, h = gee.area_grid(FULL_RESERVOIR_TILES[name].bbox, CRS, SCALE)
        assert all(v % (10 * fo.STEP) == 0 for v in (box[2] - box[0], box[3] - box[1])), name
        assert (box[0] - x_min) % 10 == 0 and (y_max - box[3]) % 10 == 0, name
        assert x_min <= box[0] and box[2] <= x_min + w * 10, name
        assert y_max - h * 10 <= box[1] and box[3] <= y_max, name


def test_tile_boxes_do_not_overlap():
    grid = np.zeros(((fo.Y1 - fo.Y0) // 300, (fo.X1 - fo.X0) // 300), dtype=int)
    for box in TILE_UTM_BOXES.values():
        r0, c0 = (fo.Y1 - box[3]) // 300, (box[0] - fo.X0) // 300
        grid[r0:r0 + (box[3] - box[1]) // 300, c0:c0 + (box[2] - box[0]) // 300] += 1
    assert grid.max() == 1
    assert grid.sum() * 300 ** 2 == sum((b[2] - b[0]) * (b[3] - b[1])
                                         for b in TILE_UTM_BOXES.values())


def test_mosaic_size_and_paste_position():
    assert (fo.W, fo.H) == ((fo.X1 - fo.X0) // 50, (fo.Y1 - fo.Y0) // 50)
    box = TILE_UTM_BOXES["kakhovka_15"]
    arr = np.full(((box[3] - box[1]) // 50, (box[2] - box[0]) // 50), 7, dtype="uint8")
    m = np.zeros((fo.H, fo.W), dtype="uint8")
    fo._paste(m, arr, box)
    rows, cols = np.nonzero(m)
    assert rows.min() == (fo.Y1 - box[3]) // 50 and cols.min() == (box[0] - fo.X0) // 50
    assert (m == 7).sum() == arr.size


def _write(path, arr, x0, y1):
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", width=arr.shape[1], height=arr.shape[0],
                       count=1, dtype="uint8", crs=CRS,
                       transform=from_origin(x0, y1, 10, 10)) as dst:
        dst.write(arr, 1)


def test_web_stitch_puts_tiles_in_place(tmp_path, monkeypatch):
    # two side-by-side tiles whose downloads are bigger than their boxes (as in real life)
    boxes = {"a": (1000, 2000, 1200, 2300), "b": (1200, 2000, 1500, 2300)}
    monkeypatch.setattr(web, "TILE_UTM_BOXES", boxes)
    monkeypatch.setattr(web, "DATA_DIR", tmp_path)
    monkeypatch.setattr(web, "X0", 1000)
    monkeypatch.setattr(web, "X1", 1500)
    monkeypatch.setattr(web, "Y1", 2300)
    monkeypatch.setattr(web, "Y0", 2000)
    for name, value in (("a", 1), ("b", 5)):
        x0, _, x1, y1 = boxes[name]
        # download starts 100 m left and 50 m above the box
        cls = np.full((40, (x1 - x0) // 10 + 20), value, dtype="uint8")
        reg = np.ones_like(cls)
        reg[15, 10 + 3] = 0  # one pixel outside the footprint, 15 rows down, 3 cols in
        _write(tmp_path / name / "baseline_v2" / "class_2025-08.tif", cls, x0 - 100, y1 + 50)
        _write(tmp_path / name / "regions.tif", reg, x0 - 100, y1 + 50)

    out = web.stitch("2025-08")
    assert out.shape == (30, 50)
    assert (out[:, :20] == 1).sum() == 30 * 20 - 1 and (out[:, 20:] == 5).sum() == 30 * 30 - 1
    # the outside pixel: row 15 of the download is row 10 of the box
    assert out[10, 3] == web.OUTSIDE and out[10, 23] == web.OUTSIDE


def _tile_rows(tile, month, region, water, ice=0.0):
    return {"tile": tile, "month": month, "region": region, "area_km2": 20.0,
            "water_km2": water, "snow_ice_km2": ice}


def test_water_split_counts_lake_ice_as_water(monkeypatch, tmp_path):
    monkeypatch.setattr(fo, "TABLES", tmp_path)
    df = pd.DataFrame([
        _tile_rows("kakhovka_01", "2026-01", "reservoir_bed", 6.0, ice=2.0),
        _tile_rows("kakhovka_07", "2026-01", "reservoir_bed", 30.0, ice=10.0),
        _tile_rows("kakhovka_07", "2026-01", "bilozerskyi_lyman", 4.0, ice=9.0),
        _tile_rows("kakhovka_08", "2026-01", "other_water", 0.5, ice=0.5),
    ])
    tot = pd.DataFrame({"month": ["2026-01"], "region": ["reservoir_bed"], "complete": [True],
                        "usable": [True]})
    s = fo.water_split(df, tot).iloc[0]
    assert s.river_below_dniprohes == 6.0   # bed: open water only (snow sits on land too)
    assert s.rest_of_bed == 30.0
    assert s.separate_bodies == 14.0        # frozen lake is still lake
    assert s.total == pytest.approx(50.0)
