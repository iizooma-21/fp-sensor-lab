"""FPI Temperature Sensor Lab — entry point.

Run with:   streamlit run app.py
"""
import os
import sys

import streamlit as st


# ---------------------------------------------------------------------------
# Streamlit keeps imported modules in memory between reruns. When the app is
# updated in place (e.g. Streamlit Cloud pulling a new commit), the pages are
# re-read but the old `core.*` modules stay cached, so `from core.databases
# import NEW_NAME` fails with ImportError. Drop every cached `core` module as
# soon as any of their source files has changed, so they are imported afresh.
# ---------------------------------------------------------------------------
def _core_modules():
    return {k: m for k, m in list(sys.modules.items())
            if m is not None and (k == "core" or k.startswith("core."))}


def _mtime(m):
    f = getattr(m, "__file__", None)
    try:
        return os.path.getmtime(f) if f else None
    except OSError:
        return None


def _drop_stale_core_modules():
    mods = _core_modules()
    if any(getattr(m, "_src_mtime", None) != _mtime(m) for m in mods.values()):
        for k in mods:
            del sys.modules[k]


def _stamp_core_modules():
    for m in _core_modules().values():
        if not hasattr(m, "_src_mtime"):
            m._src_mtime = _mtime(m)


_drop_stale_core_modules()

from core import branding, viz  # noqa: E402

st.set_page_config(
    page_title="FPI Temperature Sensor Lab",
    page_icon="\U0001f321\ufe0f",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Fixed light theme — no appearance toggle
viz.set_theme("light")
st.markdown(branding.css("light"), unsafe_allow_html=True)

pages = [
    st.Page("views/sensor_lab.py", title="Sensor Lab",  icon=":material/sensors:",   default=True),
    st.Page("views/theory.py",     title="Theory",      icon=":material/menu_book:"),
]

nav = st.navigation(pages)
_stamp_core_modules()
try:
    nav.run()
finally:
    _stamp_core_modules()
