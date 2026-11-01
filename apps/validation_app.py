# blind validation labelling for the whole reservoir, august 2025: a sentinel-2 true colour chip
# and the esri high-res photo for each point, never the phase 1 class. labels are saved to
# data/labels/validation_aug2025_labels.csv (not in git).
#
# needs: python scripts/sample_validation_points.py
# run: streamlit run apps/validation_app.py

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import folium
import numpy as np
import pandas as pd
import streamlit as st
from rasterio.warp import transform as warp_transform
from streamlit_folium import st_folium

from src.config import CRS, DATA_DIR, SCALE
from src.labeling import validation as v
from src.labeling.imagery import ESRI_TILES, chips, esri_capture_date

st.set_page_config(page_title="Kakhovka validation", layout="wide")
MARK = np.array([1.0, 0.85, 0.0])


@st.cache_data
def cached_chip(tile: str, row: int, col: int) -> np.ndarray:
    true, _ = chips(DATA_DIR / tile / "s2_v2" / f"s2_{v.MONTH}.tif", row, col, half=32)
    return true


@st.cache_data
def cached_date(lon: float, lat: float) -> str:
    return esri_capture_date(lon, lat) or ""


def enlarge_and_mark(img: np.ndarray, k: int = 5) -> np.ndarray:
    big = np.kron(img, np.ones((k, k, 1)))
    c = img.shape[0] // 2
    r0, r1 = c * k - 1, (c + 1) * k
    big[r0, r0:r1 + 1] = big[r1, r0:r1 + 1] = MARK
    big[r0:r1 + 1, r0] = big[r0:r1 + 1, r1] = MARK
    return big


def pixel_square(x: float, y: float, half: float) -> list[list[float]]:
    xs = [x - half, x + half, x + half, x - half]
    ys = [y - half, y - half, y + half, y + half]
    lon, lat = warp_transform(CRS, "EPSG:4326", xs, ys)
    return [[la, lo] for lo, la in zip(lon, lat)]


if not v.path("points").exists():
    st.error("no sample yet, run: python scripts/sample_validation_points.py")
    st.stop()

# only the points file: the phase 1 class sits in a separate file this app never opens
points = pd.read_csv(v.path("points"))
labels = v.load_labels()
done = set(labels.point_id)

with st.sidebar:
    st.header("Validation, August 2025")
    labeller = st.text_input("Your name", value=st.session_state.get("labeller", ""))
    st.session_state.labeller = labeller
    st.progress(len(done) / len(points), text=f"{len(done)} / {len(points)} labelled")
    if len(labels):
        st.dataframe(labels.label.value_counts(), width="stretch")

if "idx" not in st.session_state:
    todo = [i for i in points.point_id if i not in done]
    st.session_state.idx = todo[0] if todo else 0
pid = int(st.session_state.idx)
p = points.set_index("point_id").loc[pid]

nav = st.columns([1, 1, 1, 4])
if nav[0].button("◀ Previous", disabled=pid == 0):
    st.session_state.idx = pid - 1
    st.rerun()
if nav[1].button("Next ▶", disabled=pid == len(points) - 1):
    st.session_state.idx = pid + 1
    st.rerun()
if nav[2].button("Next unlabelled"):
    todo = [i for i in points.point_id if i not in done]
    if todo:
        st.session_state.idx = next((i for i in todo if i > pid), todo[0])
        st.rerun()
photo_date = cached_date(float(p.lon), float(p.lat))
nav[3].markdown(f"### Point {pid} · what was here in **August 2025**? · high-res photo from "
                f"{photo_date or 'unknown date'}")

# esri's photo is older than august 2025 at most points, and from before the collapse at ~1 in 4
if photo_date and photo_date < "2023-06-06":
    st.warning(f"The high-res photo is from {photo_date}, before the dam collapse: it shows the "
               "lake, not August 2025. Use the Sentinel-2 chip, or pick can't tell.")
elif photo_date and photo_date < "2024-07-01":
    st.info(f"The high-res photo is from {photo_date}, the first year after the collapse. Plants "
            "may have grown a lot since; check it against the Sentinel-2 chip.")

left, mid, right = st.columns([1, 1.5, 1])
with left:
    st.image(enlarge_and_mark(cached_chip(p.tile, int(p.row), int(p.col))),
             caption="Sentinel-2 true colour, August 2025 (640 m across, yellow = the pixel)",
             width="stretch")

with mid:
    m = folium.Map(location=[p.lat, p.lon], zoom_start=18, max_zoom=19, tiles=None)
    folium.TileLayer(ESRI_TILES, attr="Esri World Imagery", name="Esri", max_zoom=19,
                     max_native_zoom=19).add_to(m)
    folium.Polygon(pixel_square(p.x, p.y, SCALE / 2), color="#ffd900", weight=2,
                   fill=False, tooltip="the 10 m pixel").add_to(m)
    folium.Polygon(pixel_square(p.x, p.y, SCALE * 1.5), color="#ffd900", weight=1,
                   dash_array="4", fill=False, tooltip="3 x 3 pixels").add_to(m)
    st_folium(m, height=520, use_container_width=True, returned_objects=[], key=f"map_{pid}")
    st.caption("Esri World Imagery. Scroll out for context.")

with right:
    with st.expander("How to label", expanded=True):
        st.markdown(v.RULES)
    existing = labels[labels.point_id == pid]
    prev = existing.iloc[0] if len(existing) else None
    keys = list(v.CLASSES)
    with st.form(f"label_{pid}"):
        choice = st.radio("Class", keys, format_func=lambda k: v.CLASSES[k],
                          index=keys.index(prev.label) if prev is not None else None)
        confident = st.checkbox("I'm confident", value=True if prev is None else bool(prev.confident))
        note = st.text_input("Note (optional)",
                             value="" if prev is None or pd.isna(prev.note) else prev.note)
        if st.form_submit_button("Save & next", type="primary"):
            if not labeller:
                st.error("Enter your name in the sidebar first.")
            elif choice is None:
                st.error("Pick a class.")
            else:
                v.save_label(pid, choice, confident, note, photo_date, labeller)
                todo = [i for i in points.point_id if i not in done | {pid}]
                st.session_state.idx = next((i for i in todo if i > pid), todo[0] if todo else pid)
                st.rerun()
    if prev is not None:
        st.caption(f"Already labelled: **{prev.label}**. Saving again replaces it.")
