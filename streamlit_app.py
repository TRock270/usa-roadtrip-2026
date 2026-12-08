"""USA-Roadtrip Winter 2026/27: Optionen, Stellplätze und Karte fürs Handy."""
from pathlib import Path

import streamlit as st

from ui import pages
from ui.data import load_trip
from ui.style import css

st.set_page_config(page_title="Roadtrip Winter 2026/27", page_icon=":material/airport_shuttle:",
                   layout="wide", initial_sidebar_state="collapsed")


DATA_DIR = Path(__file__).parent / "data"


@st.cache_data(show_spinner=False)
def _trip(stamp: float):
    return load_trip()


trip = _trip(max(p.stat().st_mtime for p in DATA_DIR.glob("*.yaml")))
st.markdown(css(pages.theme()), unsafe_allow_html=True)


def _p(fn, title, icon, path, default=False):
    return st.Page(lambda: fn(trip), title=title, icon=icon, url_path=path, default=default)


PAGES = [
    _p(pages.page_today, "Heute", ":material/today:", "heute", default=True),
    _p(pages.page_map, "Karte", ":material/map:", "karte"),
    _p(pages.page_days, "Tage", ":material/calendar_month:", "tage"),
    _p(pages.page_camps, "Stellplätze", ":material/camping:", "stellplaetze"),
    _p(pages.page_ideas, "Ideen & Joker", ":material/lightbulb:", "ideen"),
    _p(pages.page_book, "Buchen", ":material/task_alt:", "buchen"),
    _p(pages.page_info, "Infos", ":material/info:", "infos"),
]
nav = st.navigation(PAGES, position="top")
# Sichtbare Seitenleiste oben, weil die Navigation auf dem Handy hinter einem kleinen Symbol verschwindet
with st.container(horizontal=True, gap="small", key="pagenav"):
    for pg in PAGES:
        st.page_link(pg, label=pg.title, icon=pg.icon)
nav.run()
