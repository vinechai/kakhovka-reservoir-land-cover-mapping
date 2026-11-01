# shared settings: earth engine project, test area, 10 m utm grid and the months we use.

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def _env(name: str) -> str | None:
    """an environment variable, or the same line in .env at the repo root (not in git)."""
    if os.environ.get(name):
        return os.environ[name]
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == name and value.strip():
                return value.strip().strip("'\"")
    return None


# earth engine cloud project, from GEE_PROJECT (see .env.example). default None: earth engine
# then uses the project saved with `earthengine set_project` for your login
GEE_PROJECT = _env("GEE_PROJECT")

# dnipro at ~34E sits in utm zone 36N
CRS = "EPSG:32636"
SCALE = 10  # metres, native res of the s2 10 m bands

COLLAPSE_DATE = "2023-06-06"


def _month_span(start: str, end: str) -> list[str]:
    y, m = map(int, start.split("-"))
    out = []
    while f"{y:04d}-{m:02d}" <= end:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


# pre-collapse: a few summers as the "normal full lake" baseline, plus the months leading up
# to the collapse (the level was drawn down over winter 2022/23, then refilled by may 2023)
PRE_COLLAPSE_MONTHS = [
    "2019-07", "2020-07", "2021-07", "2021-08", "2022-07",
    "2022-10", "2023-02", "2023-04", "2023-05",
]
# post-collapse: every month from the collapse to the last full month.
# june 2023 mixes 5 days of full lake with 25 days after the dam went, the median mostly
# shows the post-collapse state.
POST_COLLAPSE_MONTHS = _month_span("2023-06", "2026-08")
ALL_MONTHS = PRE_COLLAPSE_MONTHS + POST_COLLAPSE_MONTHS


@dataclass(frozen=True)
class Area:
    name: str
    description: str
    # lon/lat box: west, south, east, north
    bbox: tuple[float, float, float, float]


AREAS = {
    # first-pass test area: the core of the old velykyi luh floodplain, the widest part of
    # the reservoir between nikopol (north bank) and kamianka-dniprovska (south bank).
    # ~23 x 20 km, a bit under 500 km2 of which most was open water before the collapse.
    "velykyi_luh": Area(
        name="velykyi_luh",
        description="Velykyi Luh core, between Nikopol and Kamianka-Dniprovska",
        bbox=(34.15, 47.40, 34.45, 47.58),
    ),
}


# lakes inside the jrc outline with their own dam, found by one (lon, lat) point inside each.
# kept as their own region: on maps and in training, but not in the reservoir stats.
SEPARATE_WATER_BODIES = {
    "velykyi_luh": {
        # dammed floodplain lake south of kamianka-dniprovska, ~15.6 km2, level was held by
        # a pumping station, didn't drain with the reservoir
        "bilozerskyi_lyman": (34.39, 47.46),
    },
}


# the whole reservoir: from just below the dniprohes dam in zaporizhzhia (~47.870 n, 35.087 e,
# the upstream reservoir north of it is left out) to the former kakhovka dam at nova kakhovka
# (~46.778 n, 33.372 e, the river below it is left out). west, south, east, north.
FULL_RESERVOIR_BBOX = (33.375, 46.70, 35.40, 47.865)

# separately dammed lakes in the full reservoir that get a real name (others are numbered).
# a name is only used if its point lands in a lake that's cut off from the reservoir.
FULL_SEPARATE_WATER_BODIES = {
    "bilozerskyi_lyman": (34.39, 47.46),
    "enerhodar_cooling_pond": (34.552, 47.511),  # cooling pond of the power plants at enerhodar
}

# the full reservoir split into ~490 km2 tiles (scripts/build_full_reservoir.py), numbered from
# upstream to the dam. each tile owns the pixels inside its utm box (x0, y0, x1, y1), so totals
# over tiles count nothing twice. tile 15 was stretched 1.5 km south (515 km2) to take in a
# 0.6 km2 sliver of reservoir next to the dam that would otherwise have needed a 16th tile.
FULL_RESERVOIR_TILES = {
    "kakhovka_01": Area("kakhovka_01", "full reservoir tile 1, near Zaporizhzhia, ~9 km2 of bed", (34.85137, 47.64668, 35.11995, 47.87508)),
    "kakhovka_02": Area("kakhovka_02", "full reservoir tile 2, near Zaporizhzhia, ~60 km2 of bed", (35.11087, 47.64161, 35.38049, 47.87057)),
    "kakhovka_03": Area("kakhovka_03", "full reservoir tile 3, near Vasylivka, ~307 km2 of bed", (35.1019, 47.41775, 35.3703, 47.64668)),
    "kakhovka_04": Area("kakhovka_04", "full reservoir tile 4, near Dniprorudne, ~325 km2 of bed", (34.8435, 47.42278, 35.11087, 47.65116)),
    "kakhovka_05": Area("kakhovka_05", "full reservoir tile 5, near Dniprorudne, ~37 km2 of bed", (34.83572, 47.19888, 35.1019, 47.42723)),
    "kakhovka_06": Area("kakhovka_06", "full reservoir tile 6, near Enerhodar, ~189 km2 of bed", (34.58504, 47.42723, 34.85137, 47.65506)),
    "kakhovka_07": Area("kakhovka_07", "full reservoir tile 7, near Nikopol, ~193 km2 of bed", (34.32654, 47.4311, 34.59181, 47.65837)),
    "kakhovka_08": Area("kakhovka_08", "full reservoir tile 8, near Nikopol, ~281 km2 of bed", (34.06799, 47.43438, 34.3322, 47.66109)),
    "kakhovka_09": Area("kakhovka_09", "full reservoir tile 9, near Velyka Lepetykha, ~146 km2 of bed", (33.80942, 47.43708, 34.07256, 47.66322)),
    "kakhovka_10": Area("kakhovka_10", "full reservoir tile 10, near Kamianka-Dniprovska, ~45 km2 of bed", (34.06349, 47.21038, 34.32654, 47.43708)),
    "kakhovka_11": Area("kakhovka_11", "full reservoir tile 11, near Velyka Lepetykha, ~142 km2 of bed", (33.806, 47.21306, 34.06799, 47.4392)),
    "kakhovka_12": Area("kakhovka_12", "full reservoir tile 12, near Velyka Lepetykha, ~91 km2 of bed", (33.80262, 46.98904, 34.06349, 47.21516)),
    "kakhovka_13": Area("kakhovka_13", "full reservoir tile 13, near Hornostaivka, ~106 km2 of bed", (33.54619, 46.99112, 33.806, 47.21669)),
    "kakhovka_14": Area("kakhovka_14", "full reservoir tile 14, near Hornostaivka, ~112 km2 of bed", (33.54392, 46.76707, 33.80262, 46.99263)),
    "kakhovka_15": Area("kakhovka_15", "full reservoir tile 15, near Beryslav and the dam, ~61 km2 of bed", (33.28846, 46.75507, 33.54619, 46.99357)),
}
TILE_UTM_BOXES = {
    "kakhovka_01": (639030, 5279190, 658530, 5304090),
    "kakhovka_02": (658530, 5279190, 678030, 5304090),
    "kakhovka_03": (658530, 5254290, 678030, 5279190),
    "kakhovka_04": (639030, 5254290, 658530, 5279190),
    "kakhovka_05": (639030, 5229390, 658530, 5254290),
    "kakhovka_06": (619530, 5254290, 639030, 5279190),
    "kakhovka_07": (600030, 5254290, 619530, 5279190),
    "kakhovka_08": (580530, 5254290, 600030, 5279190),
    "kakhovka_09": (561030, 5254290, 580530, 5279190),
    "kakhovka_10": (580530, 5229390, 600030, 5254290),
    "kakhovka_11": (561030, 5229390, 580530, 5254290),
    "kakhovka_12": (561030, 5204490, 580530, 5229390),
    "kakhovka_13": (541530, 5204490, 561030, 5229390),
    "kakhovka_14": (541530, 5179590, 561030, 5204490),
    "kakhovka_15": (522030, 5178090, 541530, 5204490),
}
AREAS.update(FULL_RESERVOIR_TILES)


def area_dir(area: str) -> Path:
    d = DATA_DIR / area
    d.mkdir(parents=True, exist_ok=True)
    return d
