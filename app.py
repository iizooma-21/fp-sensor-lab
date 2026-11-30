"""FPI Temperature Sensor Lab — entry point.

Run with:   streamlit run app.py
"""
import streamlit as st

from core import branding, viz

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
nav.run()
