"""Visualization tab: the FPI-Sensor-Lab fringe simulator, embedded as-is.

The simulator (assets/fpi_simulator/index.html) is the attached FPI-Sensor-Lab
tool, unchanged except for a small, marked hook that lets the Sensor Lab hand over
the synthesized values.  Every field stays editable inside the tab.
"""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from .databases import (CUSTOM_MATERIAL_KEY, BPF_SHIFT_NM_PER_C, TEMP_MATERIALS, coefficient_sources,
                        is_composite)

SIM_HTML = Path(__file__).resolve().parent.parent / "assets" / "fpi_simulator" / "index.html"

# Sensor Lab material key -> simulator material key
SIM_MATERIAL = {
    "Fused Silica": "silica",
    "Borofloat 33": "borofloat",
    CUSTOM_MATERIAL_KEY: "custom",
}

FRAME_HEIGHT = 2450   # px; only for Streamlit < 1.52, which cannot size an iframe to its content


def sensor_values(p: dict, mat: dict, radius_mm, cavity_mm, focal_mm, lam_nm, v0,
                  prx_uw, linewidth_pm, tia_kohm, t_min, t_max, t_ref) -> dict:
    """Package the synthesized Sensor Lab values for the simulator."""
    custom = None
    inj = None
    mk = p.get("material")
    if mk not in SIM_MATERIAL and is_composite(mk or "") and mk in TEMP_MATERIALS:
        rows = coefficient_sources(mk, float(lam_nm), float(cavity_mm) * 1000.0 or None)
        inj = dict(name=TEMP_MATERIALS[mk]["label"], n=float(mat["n"]), k=BPF_SHIFT_NM_PER_C,
                   alpha=float(mat["alpha"]), R=float(mat["R"]), src=TEMP_MATERIALS[mk]["note"],
                   rows=[[r["Quantity"], r["Value"], r["Source / method"], r["Status"]] for r in rows])
    if p.get("material") == CUSTOM_MATERIAL_KEY:
        custom = dict(n=float(mat["n"]), dndt=float(mat["dn_dT"]),
                      alpha=float(mat["alpha"]), R=float(mat["R"]))
    return {
        "values": {
            "mat": "inj" if inj else SIM_MATERIAL.get(p.get("material"), "silica"),
            "a": float(radius_mm), "L": float(cavity_mm), "fl": float(focal_mm),
            "lam": float(lam_nm), "V0": float(v0), "Pw": float(prx_uw),
            "lw": float(linewidth_pm), "G": float(tia_kohm),
            "Tmin": float(t_min), "Tmax": float(t_max), "Tref": float(t_ref),
        },
        "custom": custom,
        "inj_mat": inj,
    }


def simulator_html(init: dict | None) -> str:
    html = SIM_HTML.read_text(encoding="utf-8")
    if init:
        hook = ("<script>window.FPI_INIT=" + json.dumps(init) + ";"
                "document.documentElement.dataset.theme='light';document.documentElement.dataset.embed='1';</script>\n")
    else:
        hook = ("<script>document.documentElement.dataset.theme='light';"
                "document.documentElement.dataset.embed='1';</script>\n")
    # the hook must run before the simulator's own script
    return html.replace("<script>\n{", hook + "<script>\n{", 1)


def render(init: dict | None) -> None:
    html = simulator_html(init)
    if hasattr(st, "iframe"):            # Streamlit >= 1.52
        # height="content": the frame grows and shrinks with the simulator, so it has no
        # scrollbar of its own and only the page scrolls
        st.iframe(html, height="content")
    else:                                # older Streamlit
        import streamlit.components.v1 as components
        components.html(html, height=FRAME_HEIGHT, scrolling=True)
