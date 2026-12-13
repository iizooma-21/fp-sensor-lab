"""Visualization tab: the FPI-Sensor-Lab fringe simulator, embedded as-is.

The simulator (assets/fpi_simulator/index.html) is the attached FPI-Sensor-Lab
tool, unchanged except for a small, marked hook that lets the Sensor Lab hand over
the synthesized values.  Every field stays editable inside the tab.
"""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from .databases import CUSTOM_MATERIAL_KEY

SIM_HTML = Path(__file__).resolve().parent.parent / "assets" / "fpi_simulator" / "index.html"

# Sensor Lab material key -> simulator material key
SIM_MATERIAL = {
    "Fused Silica": "silica",
    "Borofloat 33": "borofloat",
    "Composite n_eff=1.45": "bpf145",
    "Composite n_eff=2.05": "bpf205",
    CUSTOM_MATERIAL_KEY: "custom",
}

FRAME_HEIGHT = 2450   # px; the simulator page scrolls inside the frame on narrow screens


def sensor_values(p: dict, mat: dict, radius_mm, cavity_mm, focal_mm, lam_nm, v0,
                  prx_uw, linewidth_pm, tia_kohm, t_min, t_max, t_ref) -> dict:
    """Package the synthesized Sensor Lab values for the simulator."""
    custom = None
    if p.get("material") == CUSTOM_MATERIAL_KEY:
        custom = dict(n=float(mat["n"]), dndt=float(mat["dn_dT"]),
                      alpha=float(mat["alpha"]), R=float(mat["R"]))
    return {
        "values": {
            "mat": SIM_MATERIAL.get(p.get("material"), "silica"),
            "a": float(radius_mm), "L": float(cavity_mm), "fl": float(focal_mm),
            "lam": float(lam_nm), "V0": float(v0), "Pw": float(prx_uw),
            "lw": float(linewidth_pm), "G": float(tia_kohm),
            "Tmin": float(t_min), "Tmax": float(t_max), "Tref": float(t_ref),
        },
        "custom": custom,
    }


def simulator_html(init: dict | None) -> str:
    html = SIM_HTML.read_text(encoding="utf-8")
    if init:
        hook = ("<script>window.FPI_INIT=" + json.dumps(init) + ";"
                "document.documentElement.dataset.theme='light';</script>\n")
    else:
        hook = "<script>document.documentElement.dataset.theme='light';</script>\n"
    # the hook must run before the simulator's own script
    return html.replace("<script>\n{", hook + "<script>\n{", 1)


def render(init: dict | None) -> None:
    html = simulator_html(init)
    if hasattr(st, "iframe"):            # Streamlit >= 1.52
        st.iframe(html, height=FRAME_HEIGHT)
    else:                                # older Streamlit
        import streamlit.components.v1 as components
        components.html(html, height=FRAME_HEIGHT, scrolling=True)
