"""FPI Temperature Sensor Lab — Sensor Lab page.

Layout
------
  Sidebar:    page navigation + title only.
  Main area:  three parameter sections + Synthesize button, then result tabs.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st
from scipy import stats as t_stats

from core import branding, glossary, help_ui, viz
from core.analysis import (analyze_calibration, display_frame,
                             equation_latex, fmt, inverse_equation_latex)
from core.base import T_REF
from core.databases import (
    ALL_BPF_MATERIALS,
    CUSTOM_MATERIAL_KEY, CUSTOM_FPI_COMPANIES,
    FRINGE_VISIBILITY_VALS, LASER_WAVELENGTHS_NM,
    LASER_LINEWIDTH_PM, LENS_EFLS_MM, RECEIVED_POWER_UW, TIA_GAIN_KOHM,
    TEMP_MATERIALS, BPF_REVERSIBLE_MAX_C, coefficient_sources, product_coefficients,
    bpf_transmits, cavity_label, is_composite, is_spacer_composite,
    material_hysteresis_pct, material_label, material_optics, material_products,
    material_radii_mm, material_cavities_mm, spacer_product_for,
    ranked_fpi_products, ranked_laser_products, ranked_lens_products,
    structural_thickness_mm,
)
from core import measurement, visualization
from core.experiment import ExperimentSettings, add_design_columns, run_experiment
from core.sweeps import (design_row, elasticities, numeric_params,
                          param_values, sample_designs, sweep_2d, sweep_parameter)
from core.symbols import latex, plain
from core.temperature import FabryPerotTemperature

PLOT_CFG = {"displaylogo": False, "toImageButtonOptions": {"format": "png", "scale": 2}}


@st.cache_data(show_spinner=False, max_entries=16)
def _fom_pdf(rows: tuple, ctx: tuple) -> bytes:
    from core.pdf_export import table_pdf
    return table_pdf("Datasheet Figures of Merit", [dict(r) for r in rows], list(ctx),
                     col_widths=(28, 14, 10, 48))


def _show(fig):
    st.plotly_chart(fig, use_container_width=True, config=PLOT_CFG, theme=None)


# ---------------------------------------------------------------------------
# CSS injection
# ---------------------------------------------------------------------------
st.markdown(branding.css("light"), unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Sidebar — navigation title only
# ---------------------------------------------------------------------------
st.sidebar.title("FPI Sensor Lab")

# ---------------------------------------------------------------------------
# Session state defaults
# ---------------------------------------------------------------------------
ss = st.session_state
ss.setdefault("synthesized",  False)
ss.setdefault("design_log",   [])
ss.setdefault("raw_log",      [])
ss.setdefault("baseline",     None)
ss.setdefault("custom_mode",  False)
ss.setdefault("synth_p",      None)
ss.setdefault("synth_xlo",    20.0)
ss.setdefault("synth_xhi",    30.0)
ss.setdefault("synth_vis",    None)
ss.setdefault("synth_error",  None)
ss.setdefault("last_material", ALL_BPF_MATERIALS[0])
ss.setdefault("synth_T_cal",  25.0)

# ---------------------------------------------------------------------------
# Page header
# ---------------------------------------------------------------------------
st.markdown(
    branding.header_html(
        "Sensor Lab",
        "FPI-based temperature sensor \u2014 select components, synthesize and analyse calibration",
    ),
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Helper: discrete select-slider
# ---------------------------------------------------------------------------
def _dslider(label, options, default, fmt_fn=None, key=None, help=None):
    if default not in options:
        default = min(options, key=lambda v: abs(v - default))
    if key is not None and key in st.session_state and st.session_state[key] not in options:
        del st.session_state[key]          # stale value from an earlier option list
    ff = fmt_fn if fmt_fn else (lambda v: f"{v:g}")
    return st.select_slider(label, options=options, value=default,
                             format_func=ff, key=key, help=help)


# ===========================================================================
# SECTION 1 — PARAMETER INPUTS
# ===========================================================================
st.markdown("### Configure the Sensor System")
st.caption("Select FPI/BPF parameters, laser readout, and temperature range, then press **Synthesize**.")

col_bpf, col_laser, col_meas = st.columns([1.1, 1.1, 0.8])

# ---------------------------------------------------------------------------
# BPF / FPI Parameters
# ---------------------------------------------------------------------------
with col_bpf:
    st.markdown('<div class="sect-card"><div class="sect-title">&#x1F4E6; FPI / BPF Parameters</div>',
                unsafe_allow_html=True)

    custom_mode = st.checkbox(
        "Custom parameters",
        value=ss.custom_mode,
        key="custom_mode_cb",
        help="Enter your own material values (n, \u03b1, dn/dT, R) and any radius / cavity length.",
    )
    ss.custom_mode = custom_mode
    _lam_now = float(ss.get("sl_lam", 633))

    if not custom_mode:
        # --- Material dropdown: the four specified cavity materials ---
        mat_choices = ALL_BPF_MATERIALS
        _prev_mat = ss.get("sel_material", ss.last_material)
        _mat_def  = _prev_mat if _prev_mat in mat_choices else mat_choices[0]
        material  = st.selectbox(
            "Cavity material",
            options=mat_choices,
            index=mat_choices.index(_mat_def),
            format_func=material_label,
            key="sel_material",
            help="Sets n(\u03bb), thermo-optic dn/dT, thermal expansion \u03b1 and face reflectivity R.",
        )
        ss.last_material = material
        _opt = material_optics(material, _lam_now)
        st.caption(
            f"At {_lam_now:g} nm: n = {_opt['n']:.5f}, dn/dT = {_opt['dn_dT']:.3e} /\u00b0C, "
            f"\u03b1 = {_opt['alpha']:.3g} /\u00b0C, R = {_opt['R']:.4f}. "
            + TEMP_MATERIALS[material]["note"]
        )
        with st.expander("Coefficient sources: every value used, where it comes from", expanded=False):
            st.dataframe(pd.DataFrame(coefficient_sources(material, _lam_now)), hide_index=True,
                         use_container_width=True)
            st.caption("published = value from the cited source; derived = calculated from the listed values; "
                       "assumption = no published value for this part. Full record: "
                       "docs/MATERIAL_PROPERTY_SOURCES.md.")
        if is_spacer_composite(material):
            _tx = [q for q in material_products(material) if bpf_transmits(q, _lam_now)]
            if not _tx:
                _lo, _hi = TEMP_MATERIALS[material]["band_nm"]
                st.warning(f"No catalogue filter of this composite transmits the {_lam_now:g} nm laser "
                           f"(its filters are centred at {_lo:g}\u2013{_hi:g} nm). Pick a laser line inside "
                           "a passband or another cavity material.")
        custom_n = custom_alpha = custom_dndT = custom_R = None
    else:
        # --- Custom mode: no material dropdown; the user types the material values ---
        material = CUSTOM_MATERIAL_KEY
        _pre = material_optics(ss.last_material, _lam_now)
        st.caption(f"Pre-filled from **{material_label(ss.last_material)}** at {_lam_now:g} nm \u2014 "
                   "edit any value below.")
        custom_n = st.number_input(
            "Refractive index n (at the laser wavelength)",
            value=round(float(_pre["n"]), 5),
            min_value=1.0, max_value=5.0, step=0.001,
            format="%.5f", key="inp_custom_n",
        )
        custom_alpha = st.number_input(
            "Thermal expansion \u03b1 [\u00d710\u207b\u2076 /\u00b0C]",
            value=float(_pre["alpha"]) * 1e6,
            min_value=-50.0, max_value=200.0, step=0.01,
            format="%.3f", key="inp_custom_alpha",
        )
        custom_dndT = st.number_input(
            "Thermo-optic dn/dT [\u00d710\u207b\u2075 /\u00b0C]",
            value=round(float(_pre["dn_dT"]) * 1e5, 4),
            min_value=-50.0, max_value=200.0, step=0.01,
            format="%.4f", key="inp_custom_dndT",
        )
        custom_R = st.number_input(
            "Face reflectivity R",
            value=round(float(_pre["R"]), 4),
            min_value=0.001, max_value=0.999, step=0.01,
            format="%.4f", key="inp_custom_R",
            help="Reflectance of each cavity face, 0 < R < 1. Uncoated glass \u2248 0.035 "
                 "(Fresnel: ((n\u22121)/(n+1))\u00b2); dielectric mirror stacks 0.8\u20130.99.",
        )

    # --- Radius ---
    if custom_mode:
        radius_mm = st.number_input(
            "Diaphragm radius r [mm]",
            value=12.5, min_value=0.1, max_value=100.0, step=0.1,
            format="%.2f", key="inp_radius_mm",
        )
    else:
        radii = material_radii_mm(material)
        # Default to the radius nearest 12.5 mm (the design the Temperature Measurement model was
        # trained on); use the previous selection if still valid
        def_r = min(radii, key=lambda v: abs(v - 12.5))
        _prev_r = ss.get(f"sl_radius_{material}")   # Streamlit writes this after first render
        if _prev_r is not None and _prev_r in radii:
            def_r = _prev_r
        radius_mm = _dslider(
            "Diaphragm radius r [mm]",
            options=radii, default=def_r,
            fmt_fn=lambda v: f"{v:g} mm",
            key=f"sl_radius_{material}",
            help="Aperture radius — discrete values from product catalogue for this material.",
        )

    # --- Cavity length ---
    if custom_mode:
        cavity_mm = st.number_input(
            "Cavity length L\u2080 [mm]",
            value=3.3, min_value=0.1, max_value=50.0, step=0.1,
            format="%.2f", key="inp_cavity_mm",
        )
    else:
        cavities = material_cavities_mm(material, radius_mm, _lam_now)
        _spacer = is_spacer_composite(material)
        if _spacer:   # thin-film filter: default to the filter closest to the laser line
            _near = spacer_product_for(material, _lam_now)
            def_c = min(cavities, key=lambda c: abs(c * 1000.0 - _near["cavity_length_um"])) if _near else cavities[0]
        else:   # nearest 2 mm (the trained-model design), else the shortest
            def_c = min(cavities, key=lambda c: abs(c - 2.0))
        _ckey = f"sl_cavity_{material}_{radius_mm}" + (f"_{_lam_now:g}" if _spacer else "")
        _prev_c = ss.get(_ckey)
        if _prev_c is not None and _prev_c in cavities:
            def_c = _prev_c
        cavity_mm = _dslider(
            "Cavity length L\u2080" + (" (thin-film spacer)" if _spacer else " [mm]"),
            options=cavities, default=def_c,
            fmt_fn=lambda v: cavity_label(material, v, _lam_now),
            key=_ckey,
            help=("Thin-film spacer of a catalogue filter that transmits the laser: L = m\u00b7CWL/(2 n_eff) "
                  "(Newport: order m = 1; Andover: the order inferred from n*)." if _spacer else
                  "Optical cavity length — discrete values from product catalogue for this material and radius."),
        )

    # --- Viewing lens (used by the Visualization tab and the lens list) ---
    focal_mm = _dslider(
        "Viewing lens focal length f [mm]",
        options=LENS_EFLS_MM, default=500.0,
        fmt_fn=lambda v: f"{v:g} mm",
        key="sl_focal",
        help="Plano-convex lens that images the ring pattern (focal lengths available in the lens database). "
             "Ring radius on the screen \u2248 f\u00b7tan\u03b8.",
    )

    st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Laser & Readout Parameters
# ---------------------------------------------------------------------------
with col_laser:
    st.markdown('<div class="sect-card"><div class="sect-title">&#x1F4A1; Laser &amp; Readout Parameters</div>',
                unsafe_allow_html=True)

    lam_nm = _dslider(
        "Laser wavelength \u03bb [nm]",
        options=LASER_WAVELENGTHS_NM, default=633,
        fmt_fn=lambda v: f"{v} nm",
        key="sl_lam",
        help="Select from verified catalogue wavelengths.",
    )
    fringe_v = _dslider(
        "Intrinsic fringe visibility V\u2080",
        options=FRINGE_VISIBILITY_VALS, default=0.80,
        fmt_fn=lambda v: f"{v:.2f}",
        key="sl_vis",
        help="Determined by FPI reflectivities and optical alignment (0 to 1).",
    )
    prx_uw = _dslider(
        "Received optical power [\u00b5W]",
        options=RECEIVED_POWER_UW, default=50.0,
        fmt_fn=lambda v: f"{v:g} \u00b5W",
        key="sl_prx",
        help="Optical power incident on the photodetector after all coupling losses.",
    )
    linewidth_pm = _dslider(
        "Laser linewidth \u0394\u03bb [pm]",
        options=LASER_LINEWIDTH_PM, default=1.0,
        fmt_fn=lambda v: f"{v:g} pm",
        key="sl_lw",
        help="Spectral linewidth \u2014 DFB: <0.01\u202fpm, HeNe: ~1\u202fpm, FP diode: ~1000\u202fpm.",
    )
    tia_kohm = _dslider(
        "Transimpedance gain [k\u03a9]",
        options=TIA_GAIN_KOHM, default=10.0,
        fmt_fn=lambda v: f"{v:g} k\u03a9",
        key="sl_tia",
        help="Detector amplifier transimpedance gain.",
    )
    st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Measurement Settings
# ---------------------------------------------------------------------------
with col_meas:
    st.markdown('<div class="sect-card"><div class="sect-title">&#x1F321; Measurement Settings</div>',
                unsafe_allow_html=True)

    xlo = st.number_input("Temperature min [\u00b0C]", value=20.0, step=1.0,
                           key="inp_xlo", format="%g")
    xhi = st.number_input("Temperature max [\u00b0C]", value=30.0, step=1.0,
                           key="inp_xhi", format="%g")
    if xhi <= xlo:
        st.error("Maximum must be larger than minimum.")
        st.stop()

    T_cal = st.number_input(
        "Reference temperature [\u00b0C]",
        value=float(T_REF), min_value=-60.0, max_value=200.0, step=1.0,
        key="inp_Tcal",
        help="Ambient temperature during calibration (used for thermal noise calculation).",
    )
    st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Assemble CURRENT model parameters from widget values
# ---------------------------------------------------------------------------
model = FabryPerotTemperature()
p_current = model.defaults()
p_current["material"] = CUSTOM_MATERIAL_KEY if custom_mode else material
p_current["r_um"]     = float(radius_mm) * 1000.0
p_current["h_um"]     = (float(cavity_mm) if custom_mode
                         else structural_thickness_mm(material, float(cavity_mm), float(lam_nm))) * 1000.0
p_current["l0_um"]    = float(cavity_mm) * 1000.0
p_current["lam_nm"]   = float(lam_nm)
p_current["v0"]       = float(fringe_v)
p_current["lw_pm"]    = float(linewidth_pm)
p_current["prx_uw"]   = float(prx_uw)
p_current["tia_kohm"] = float(tia_kohm)
if custom_mode:
    p_current["custom_n"]     = float(custom_n)
    p_current["custom_alpha"] = float(custom_alpha)
    p_current["custom_dndT"]  = float(custom_dndT)
    p_current["custom_R"]     = float(custom_R)
p_current = model.complete(p_current)

# ---------------------------------------------------------------------------
# Synthesize button
# ---------------------------------------------------------------------------
st.write("")
_, synth_col, _ = st.columns([2, 1.4, 2])
with synth_col:
    _clicked = st.button("\u25b6  Synthesize", type="primary", use_container_width=True,
                         key="btn_synthesize")

if _clicked:
    # --- Checks before synthesis: reference inside the range, non-zero dn/dT, range within 1 FSR ---
    _errs = []
    if not (xlo <= T_cal <= xhi):
        _errs.append(f"The reference temperature ({T_cal:g} \u00b0C) must lie between the minimum and "
                     f"maximum temperature ({xlo:g}\u2013{xhi:g} \u00b0C).")
    _m = model._mat(p_current)
    if _m["dn_dT"] == 0:
        _errs.append("dn/dT must not be zero: the temperature is read from the index change \u0394T = \u0394n/(dn/dT).")
    if not _errs and not custom_mode and is_spacer_composite(material):
        _sel = spacer_product_for(material, float(lam_nm), float(cavity_mm) * 1000.0)
        if _sel and not bpf_transmits(_sel, float(lam_nm)):
            _tx = sorted({q["model"] for q in material_products(material) if bpf_transmits(q, float(lam_nm))})
            _errs.append(
                f"The {_sel['model']} filter (CWL {_sel['cwl_nm']:g} \u00b1 {_sel.get('cwl_tol_nm', 0):g} nm, "
                f"FWHM {_sel['fwhm_nm']:g} nm) does not transmit the {lam_nm:g} nm laser, so the sensor gets no "
                "signal. "
                + (f"Filters of this composite that do: {', '.join(_tx)}." if _tx else
                   "No filter of this composite transmits it: choose a laser line between "
                   f"{TEMP_MATERIALS[material]['band_nm'][0]:g} and {TEMP_MATERIALS[material]['band_nm'][1]:g} nm "
                   "that lies inside a passband, or another cavity material."))
    if not _errs:
        _chk = model.fsr_check(p_current, xlo, xhi, T_cal)
        if not _chk["ok"]:
            _w0, _w1 = _chk["window_C"]
            _lmax = _chk["lmax_mm"]
            _lmax_s = (f"{_lmax * 1e6:.4g} nm" if _lmax < 1e-3 else f"{_lmax * 1e3:.4g} \u00b5m"
                       if _lmax < 1 else f"{_lmax:.4g} mm")
            _combo = _chk["combos"]
            if custom_mode:
                _geo = (f"- **Cavity length:** L\u2080 \u2264 **{_lmax_s}** (now {cavity_mm:g} mm), from "
                        f"L_max = \u03bb\u00b2/(2\u00b7n\u00b7S\u00b7\u0394T) with n = {_chk['n']:.4g}, "
                        f"S = {_chk['S_pm']:.4g} pm/\u00b0C, \u0394T = {_chk['span_C']:g} \u00b0C.\n"
                        "- **Cavity radius:** the FSR does not depend on r, so any radius works; r only sets the "
                        "aperture and the diaphragm resonance.")
            else:
                _ok = ", ".join(f"r = {r:g} mm with L\u2080 = {cavity_label(material, c, lam_nm)}"
                                for r, c in _combo[:8]) if _combo else ""
                _geo = (f"- **Cavity length:** L\u2080 \u2264 **{_lmax_s}** (now {cavity_label(material, cavity_mm, lam_nm)}), "
                        f"from L_max = \u03bb\u00b2/(2\u00b7n\u00b7S\u00b7\u0394T) with n = {_chk['n']:.4g}, "
                        f"S = {_chk['S_pm']:.4g} pm/\u00b0C, \u0394T = {_chk['span_C']:g} \u00b0C.\n"
                        "- **Cavity radius:** the FSR does not depend on r; radius only matters because it decides "
                        "which catalogue cavities exist. "
                        + (f"Catalogue radius/cavity pairs of {material_label(material)} that satisfy the limit: "
                           f"{_ok}." if _ok else
                           f"No catalogue radius/cavity pair of {material_label(material)} is short enough: switch "
                           "on **Custom parameters** to enter any cavity length, or choose another material."))
            _errs.append(
                f"**The temperature range is not within one free spectral range.** Over {xlo:g}\u2013{xhi:g} \u00b0C "
                f"the resonance moves {_chk['dl_pm']:.4g} pm, but the FSR is only {_chk['fsr_pm']:.4g} pm "
                f"({_chk['fringes']:.2f} fringe spacings), so two temperatures would give the same reading.\n\n"
                "**How to fix it (any one is enough):**\n"
                + _geo + "\n"
                f"- **Temperature span:** keep \u0394T = T_max \u2212 T_min below **{_chk['unamb_C']:.4g} \u00b0C** "
                f"(the unambiguous range FSR/S; now {_chk['span_C']:g} \u00b0C). Around the reference "
                f"{T_cal:g} \u00b0C, keeping its position in the range, that is about "
                f"**{_w0:.4g} to {_w1:.4g} \u00b0C**.\n"
                f"- **Fractional bandwidth from the reference temperature:** \u0394T/T_ref must be \u2264 "
                f"**{100 * _chk['fbw_max']:.3g} %** (T_ref = {T_cal:g} \u00b0C = {T_cal + 273.15:.2f} K); "
                f"the requested range is {100 * _chk['fbw_req']:.3g} %."
            )
    if _errs:
        ss.synth_error = _errs
    else:
        ss.synth_error   = None
        ss.synthesized   = True
        ss.synth_p       = dict(p_current)
        ss.synth_xlo     = xlo
        ss.synth_xhi     = xhi
        ss.synth_T_cal   = T_cal
        ss.synth_custom  = custom_mode
        ss.synth_mat_lbl = material_label(material)
        ss.synth_material = material
        ss.synth_radius_mm = float(radius_mm)
        ss.synth_cavity_mm = float(cavity_mm)
        ss.synth_focal_mm = float(focal_mm)
        ss.baseline      = None
        # values handed to the Visualization tab
        ss.synth_vis = visualization.sensor_values(
            p_current, model._mat(p_current), radius_mm, cavity_mm, focal_mm,
            lam_nm, fringe_v, prx_uw, linewidth_pm, tia_kohm, xlo, xhi, T_cal,
        )
        ss.vis_nonce = ss.get("vis_nonce", 0) + 1

if ss.synth_error:
    for _e in ss.synth_error:
        st.error(_e)
elif ss.synthesized:
    # shown on every rerun (not only right after the click) so the page layout above the result
    # tabs stays the same and the selected tab is kept
    _c = model.fsr_check(ss.synth_p, ss.synth_xlo, ss.synth_xhi)
    st.success(
        f"Synthesized. The temperature range is within one FSR: \u0394\u03bb = {_c['dl_pm']:.4g} pm over the "
        f"range vs. FSR = {_c['fsr_pm']:.4g} pm ({_c['fringes']:.2f} of a fringe). The values are loaded in "
        "the **\U0001f308 Visualization** tab."
    )

if not ss.synthesized:
    st.info(
        "Configure the sensor system above and press **Synthesize** to run the virtual calibration.",
        icon=":material/info:",
    )
    st.stop()

# ===========================================================================
# RESULTS — use FROZEN parameters from last Synthesize
# ===========================================================================
p    = ss.synth_p
xlo  = ss.synth_xlo
xhi  = ss.synth_xhi
T_cal= ss.synth_T_cal

# Banner when current widgets differ from synthesized params
_xlo_now = ss.get("inp_xlo", xlo)
_xhi_now = ss.get("inp_xhi", xhi)
_changed = (
    str(sorted(p_current.items())) != str(sorted(p.items()))
    or abs(_xlo_now - xlo) > 0.001
    or abs(_xhi_now - xhi) > 0.001
)
if _changed:
    st.info(
        "\u26a0\ufe0f Parameters have changed \u2014 click **\u25b6 Synthesize** to update results.",
        icon=":material/refresh:",
    )

# Warnings from physics model
_warns = model.warnings(p, xlo, xhi)
if _warns:
    for w in _warns:
        st.warning(w)

# ---------------------------------------------------------------------------
# Theoretical metrics (KPI cards)
# ---------------------------------------------------------------------------
theory = model.design_metrics(p, xlo, xhi, T_cal)
base   = (ss["baseline"] if (ss["baseline"] and ss["baseline"]["model"] == model.key) else None)


def _delta(name, higher_is_better=True):
    if not base or base["metrics"].get(name) in (None, 0):
        return "", None
    d = (theory[name] - base["metrics"][name]) / abs(base["metrics"][name]) * 100
    if abs(d) < 0.05:
        return "\u00b10 %", True
    return f"{d:+.1f} %", (d > 0) == higher_is_better


_K = []
d, up = _delta("sensitivity")
_K.append(branding.kpi("Sensitivity S", fmt(theory["sensitivity"]),
                         model.s_unit, "d\u03bb/dT at operating point", d, up))
d, up = _delta("noise_sd", False)
_K.append(branding.kpi("Noise floor \u03c3\u03bb", fmt(theory["noise_sd"]),
                         model.y_unit, "1\u03c3 wavelength noise", d, up))
d, up = _delta("lod", False)
_K.append(branding.kpi("Detection limit 3\u03c3/S", fmt(theory["lod"]),
                         model.x_unit, "intrinsic noise only", d, up))
d, up = _delta("full_scale_output")
_K.append(branding.kpi("Full-scale \u0394\u03bb", fmt(theory["full_scale_output"]),
                         model.y_unit, f"{xlo:g}\u2013{xhi:g} \u00b0C", d, up))
d, up = _delta("nonlinearity_pct_fs", False)
_K.append(branding.kpi("Nonlinearity", fmt(theory["nonlinearity_pct_fs"], 3),
                         "% FS", "vs. best-fit line", d, up))
if model.constraint:
    d, up = _delta("constraint_metric", model.constraint.sense == ">=")
    _K.append(branding.kpi(model.constraint.name, fmt(theory["constraint_metric"]),
                             model.constraint.unit, "structural resonance", d, up))

_fc = model.fsr_check(p, xlo, xhi)
_K.append(branding.kpi("Free spectral range", fmt(_fc["fsr_pm"]), "pm",
                         f"range uses {_fc['fringes']:.2f} FSR", "", None))
_K.append(branding.kpi("Unambiguous range", fmt(_fc["unamb_C"]), "\u00b0C", "FSR / S", "", None))

st.markdown(branding.kpi_grid(_K), unsafe_allow_html=True)

with st.expander("Synthesized optical characteristics", expanded=False):
    _drv = model.derived(p, xlo, xhi)
    st.markdown(
        help_ui.meaning_table([
            {"Quantity": k,
             "Value": (v if isinstance(v, str) else fmt(v)),
             "Unit": u, "Note": note}
            for k, (v, u, note) in _drv.items()
        ]),
        unsafe_allow_html=True,
    )
    st.caption(
        "Same equations as the Visualization tab. Material values: \u201cFPI Sensor Lab: Cavity Material "
        "Specifications\u201d (custom mode uses the values you typed)."
    )

bcol1, bcol2, bcol3 = st.columns([1.2, 1.2, 4])
if bcol1.button("Set as baseline", help="Later KPIs show the \u0394 relative to this design",
                 use_container_width=True):
    ss["baseline"] = {"model": model.key, "metrics": dict(theory), "params": dict(p)}
    st.rerun()
if base and bcol2.button("Clear baseline", use_container_width=True):
    ss["baseline"] = None
    st.rerun()
if base:
    bcol3.caption("\U0001f7e2 = change in the desirable direction, \U0001f534 = undesirable, vs. the baseline design.")

st.write("")

# ===========================================================================
# TABS
# ===========================================================================
import inspect as _inspect
_tab_kw = {"key": "result_tabs"} if "key" in _inspect.signature(st.tabs).parameters else {}
tab_cal, tab_par, tab_vis, tab_meas, tab_mkt = st.tabs([
    "\U0001f4ca Calibration & Statistics",
    "\U0001f9ea Parameter Study",
    "\U0001f308 Visualization",
    "\U0001f321\ufe0f Temperature Measurement",
    "\U0001f3ea Market Validation",
], **_tab_kw)

# ---------------------------------------------------------------------------
# TAB 1 · Calibration & Statistics
# ---------------------------------------------------------------------------
with tab_cal:
    st.caption(
        "A virtual calibration experiment: known temperatures are applied, the sensor is read repeatedly "
        "with realistic noise, and the full set of datasheet statistics is calculated."
    )

    with st.expander("Experiment settings", expanded=False):
        e1, e2, e3, e4 = st.columns(4)
        n_points  = e1.slider("Calibration levels",    3, 30, 11,  key="np")
        n_rep     = e2.slider("Repeats per level",      2, 100, 10, key="nr")
        direction = e3.selectbox("Sweep direction", ["up and down", "up", "down"], key="dir",
                                  help="'up and down' (default) sweeps the temperature up and back down, "
                                       "which is needed to calculate hysteresis.")
        seed      = e4.number_input("Random seed", 0, 10_000, 42, key="seed")

        f1, f2, f3, f4 = st.columns(4)
        T_sig     = f1.number_input(
            "Reference uncertainty \u03c3_T [K]", 0.0, 5.0, 0.05, 0.01, key="tsig",
            help="Temperature-reference stability during calibration.")
        ref_noise = f2.number_input(
            "Reference uncertainty [% FS]", 0.0, 5.0, 0.02, 0.01, key="ref",
            help="Uncertainty of the calibration temperature reference standard.")
        _mk = p.get("material")
        _hdef = material_hysteresis_pct(_mk) if _mk in TEMP_MATERIALS else 0.0
        hyst      = f3.number_input(
            "Hysteresis [% FS]", 0.0, 5.0, _hdef, 0.01, key=f"hys_{_mk}",
            help="Peak difference between the up- and down-sweeps injected into the virtual experiment "
                 "(requires 'up and down'). Default: the literature bound for the cavity material "
                 "(see the material note below the table).")
        nscale    = f4.number_input(
            "Noise multiplier", 0.1, 1000.0, 1.0, 0.5, key="ns",
            help="Scales the intrinsic sensor noise (increase to visualise scatter).")

        g1, g2 = st.columns(2)
        order    = g1.selectbox(
            "Calibration polynomial order", [1, 2, 3], key="ord",
            format_func=lambda o: {1: "1 (linear)", 2: "2 (quadratic)", 3: "3 (cubic)"}[o])
        weighted = g2.checkbox("Weighted least squares (1/SD\u00b2)", False, key="wls",
                                help="Gives less weight to levels with larger scatter.")

    es = ExperimentSettings(
        x_lo=xlo, x_hi=xhi, n_points=n_points, n_repeats=n_rep,
        direction=direction, temperature=T_cal, temp_sigma=T_sig,
        ref_noise_pct=ref_noise, hysteresis_pct=hyst,
        noise_scale=nscale, seed=int(seed),
    )

    @st.cache_data(show_spinner=False, max_entries=64)
    def _experiment(model_key, p_items, es_items, order, weighted):
        m  = FabryPerotTemperature()
        pp = dict(p_items)
        e  = ExperimentSettings(**dict(es_items))
        d  = run_experiment(m, pp, e)
        return d, analyze_calibration(d, order, weighted)

    df, res = _experiment(
        model.key, tuple(sorted(p.items())),
        tuple(sorted(es.as_dict().items())), order, weighted,
    )
    mt = res.metrics
    xl, xu, yl, yu = model.x_name, model.x_unit, model.y_name, model.y_unit
    s_disp = mt["sensitivity"] * model.s_scale

    # ---- Calibration equation ----
    st.markdown("#### Calibration Equation")
    ys, xs_ = latex(model.y_symbol), latex(model.x_symbol)
    st.latex(equation_latex(res, ys, xs_))
    st.caption(
        f"{plain(model.y_symbol)} in {yu},  {plain(model.x_symbol)} in {xu}.  "
        f"Sensitivity S = d\u03bb/dT = {fmt(res.sensitivity)} {yu}/{xu}"
        + (f" = {fmt(s_disp)} {model.s_unit}" if model.s_scale != 1 else "") + "."
    )

    st.markdown("#### Inverse Calibration (Reading a Measurement)")
    st.latex(inverse_equation_latex(res, ys, xs_))

    # ---- Calibration curves ----
    c_left, c_right = st.columns([3, 2])
    with c_left:
        show_raw = st.toggle("Show individual readings", True, key="raw_tog")
        sd_scale = st.select_slider(
            "Error bar length (\u00d7 SD)", options=[1, 2, 3, 5, 10, 20, 50],
            value=1, key="sdk", help="Increase to make very small SDs visible.")
        _show(viz.calibration_fig(res, df, xl, xu, yl, yu, show_raw, True, sd_scale))
    with c_right:
        _show(viz.residual_fig(res, yu, xl, xu))
        _show(viz.sd_fig(res, yu, xl, xu))
    if direction == "up and down":
        _show(viz.hysteresis_fig(df, xl, xu, yl, yu))

    help_ui.how_to_read(
        "<b>Calibration curve</b>: dots = readings, bars = \u00b11\u202fSD, line = fitted equation. "
        "<b>Residuals</b>: scatter about the fitted line; a curved pattern indicates nonlinearity. "
        "<b>SD at each level</b>: shows how the wavelength noise varies with temperature."
    )

    # ---- Datasheet figures of merit ----
    fom = [
        ("Sensitivity S",                       s_disp,                        model.s_unit,
         "slope of the calibration curve"),
        ("Standard error of S",                 mt["sensitivity_se"] * model.s_scale
                                                if order == 1 else np.nan,     model.s_unit,
         "from regression covariance"),
        ("Full-scale output",                   mt["full_scale_output"],        yu,   ""),
        ("Pooled standard deviation",           mt["sd_pooled"],                yu,
         "RMS of level SDs (repeatability, 1\u03c3)"),
        ("Repeatability (\u00b12\u03c3)",       mt["repeatability_pct_fs"],     "% FS",
         "2 \u00d7 max SD / FS"),
        ("Nonlinearity",                        mt["linearity_pct_fs"],         "% FS",
         "max deviation from best-fit line"),
        ("Hysteresis",                          mt.get("hysteresis_pct_fs", np.nan), "% FS",
         "needs up- and down-sweeps"),
        ("Temperature resolution (1\u03c3)",   mt["resolution"],               xu,
         "\u03c3 / S"),
        ("Limit of detection (3\u03c3\u2080/S)",mt["lod"],                     xu,
         "\u03c3\u2080 = SD at lowest level (IUPAC)"),
        ("Limit of detection (ICH 3.3s/S)",    mt["lod_ich"],                  xu,
         "ICH Q2: residual SD"),
        ("Limit of quantification (10\u03c3\u2080/S)", mt["loq"],              xu,  ""),
        ("Signal-to-noise at full scale",       mt["snr_full_scale_db"],        "dB",
         "20\u202flog(FS/\u03c3)"),
        ("Dynamic range",                       mt["dynamic_range_db"],         "dB",
         "20\u202flog(FS/3\u03c3)"),
        ("Accuracy after calibration (RMS)",    mt["accuracy_rmse_x"],          xu,
         f"{fmt(mt['accuracy_pct_fs'], 3)} % of span"),
        ("R\u00b2",                             f"{res.r2:.6f}",                "",
         "Coefficient of determination (1 = perfect fit)"),
        ("Adjusted R\u00b2",                    f"{res.r2_adj:.6f}",            "",
         "R\u00b2 penalised for model complexity"),
    ]
    _fom_rows = [
        {"Quantity": a,
         "Value": (fmt(b) if not isinstance(b, str) else b),
         "Unit": c,
         "What it means": glossary.short(a)}
        for a, b, c, _n in fom
    ]
    _fh, _fx = st.columns([5, 1], vertical_alignment="bottom")
    _fh.markdown("#### Datasheet Figures of Merit")
    _fom_ctx = [
        f"Design: {ss.synth_mat_lbl}, cavity L\u2080 = {p['l0_um'] / 1000:.6g} mm, radius r = {p['r_um'] / 1000:g} mm, "
        f"\u03bb = {p['lam_nm']:g} nm.",
        f"Calibration: {xlo:g}\u2013{xhi:g} \u00b0C, {n_points} levels \u00d7 {n_rep} repeats ({direction}), "
        f"polynomial order {order}{', weighted' if weighted else ''}, seed {int(seed)}.",
    ]
    _fx.download_button(
        "Export", _fom_pdf(tuple(tuple(r.items()) for r in _fom_rows), tuple(_fom_ctx)),
        "datasheet_figures_of_merit.pdf", "application/pdf",
        icon=":material/picture_as_pdf:", use_container_width=True, key="fom_export",
        help="Download this table as a PDF.",
    )
    st.markdown(help_ui.meaning_table(_fom_rows), unsafe_allow_html=True)
    if direction != "up and down":
        st.caption("Hysteresis is not calculated for a one-way sweep: choose sweep direction "
                   "**up and down** under *Experiment settings*.")
    elif p.get("material") in TEMP_MATERIALS:
        st.caption(f"Hysteresis input: {hyst:g} % FS. Source of the material default: "
                   + TEMP_MATERIALS[p["material"]]["hyst_src"])

    # ---- Fit coefficients ----
    st.markdown("#### Fit Coefficients")
    _mean = {
        0: "Offset: wavelength shift at the reference temperature",
        1: "Slope: the temperature sensitivity S",
        2: "Curvature (T\u00b2 term): a sign of nonlinearity",
        3: "Cubic term (T\u00b3): S-shaped nonlinearity",
    }
    _tq = t_stats.t.ppf(0.975, res.dof)
    st.markdown(
        help_ui.meaning_table([
            {"Coefficient": f"a{res.order - i}",
             "Value": fmt(v), "Standard error": fmt(se),
             "95 % CI \u00b1": fmt(_tq * se),
             "What it means": _mean.get(res.order - i, "")}
            for i, (v, se) in enumerate(zip(res.coef, res.coef_se))
        ]),
        unsafe_allow_html=True,
    )
    help_ui.how_to_read(
        "If the 95\u202f% interval of the T\u00b2 term includes zero, a linear calibration is sufficient."
    )

    # ---- Statistics at every level ----
    with st.expander("Statistics at every calibration level"):
        lv = res.levels.rename(columns={
            "x": f"T ({xu})", "n": "n", "mean": f"mean ({yu})",
            "sd": f"SD ({yu})", "sem": "SEM", "ci95": "95 % CI \u00b1",
            "rsd_pct": "RSD %", "fit": "fit", "residual": "residual",
        })
        st.dataframe(lv, hide_index=True, use_container_width=True)
        st.caption(
            "n = readings at that level \u00b7 mean = average \u00b7 SD = scatter of one reading "
            "\u00b7 SEM = SD/\u221an \u00b7 95\u202f% CI = range likely to contain the true mean "
            "\u00b7 RSD = SD as % of mean \u00b7 fit = calibration curve value "
            "\u00b7 residual = mean \u2212 fit."
        )

    # ---- Raw readings ----
    with st.expander("Raw readings"):
        st.dataframe(display_frame(df), hide_index=True, use_container_width=True)

    # ---- Downloads ----
    dl1, dl2 = st.columns(2)
    dl1.download_button(
        "Download raw readings (CSV)",
        add_design_columns(df, model, p, "current").to_csv(index=False),
        "temperature_calibration_raw.csv", "text/csv", use_container_width=True,
    )
    dl2.download_button(
        "Download level statistics (CSV)",
        res.levels.to_csv(index=False),
        "temperature_calibration_levels.csv", "text/csv", use_container_width=True,
    )


# ---------------------------------------------------------------------------
# TAB 2 · Parameter Study
# ---------------------------------------------------------------------------
with tab_par:
    st.caption(
        "How does the sensitivity respond when one (or two) design parameters change? "
        "Uses the noise-free physics model, so the curves are smooth and exact."
    )
    METRICS = {
        "Sensitivity":        ("sensitivity",         model.s_unit),
        "Noise floor":        ("noise_sd",            model.y_unit),
        "Detection limit":    ("lod",                 model.x_unit),
        "Full-scale \u0394\u03bb": ("full_scale_output", model.y_unit),
        "Nonlinearity":       ("nonlinearity_pct_fs", "% FS"),
    }
    if model.constraint:
        METRICS[model.constraint.name] = ("constraint_metric", model.constraint.unit)

    npars   = numeric_params(model, p)
    plabels = {q.key: f"{q.label} [{q.unit}]" if q.unit and q.unit != "-" else q.label
               for q in npars}

    # ---- One-parameter sweep ----
    st.markdown("#### One-Parameter Sweep")
    s1, s2, s3, s4 = st.columns([2.2, 1.6, 1.2, 1])
    key1  = s1.selectbox("Parameter", [q.key for q in npars],
                          format_func=lambda k: plabels[k], key="sw1")
    par1  = model.param(key1)
    mname = s2.selectbox("Quantity",  list(METRICS), key="swm")
    npts  = s3.slider("Points", 8, 80, 30, key="swn")
    logy  = s4.checkbox("log y", False, key="swly")

    r1, r2 = st.columns(2)
    lo1 = r1.number_input("From", value=float(par1.lo), format="%.4g", key=f"sw1lo_{key1}")
    hi1 = r2.number_input("To",   value=float(par1.hi), format="%.4g", key=f"sw1hi_{key1}")
    if hi1 > lo1:
        vals     = param_values(par1, npts, max(lo1, par1.lo), min(hi1, par1.hi))
        sw       = sweep_parameter(model, p, key1, vals, xlo, xhi, T_cal)
        mkey, mu = METRICS[mname]
        cur      = (float(p[key1]), theory[mkey])
        _show(viz.sweep_fig(sw, key1, mkey, plabels[key1],
                             f"{mname} ({mu})", par1.log,
                             logy and (sw[mkey] > 0).all(), cur))
        st.caption(f"Black marker: current design ({plabels[key1]} = {fmt(p[key1])}). {model.levers}")
        help_ui.how_to_read(
            "A steep curve means the parameter is a strong lever; flat = little influence."
        )
        st.download_button("Download sweep (CSV)", sw.to_csv(index=False),
                            f"sweep_{key1}.csv", "text/csv")

    # ---- Two-parameter map ----
    st.markdown("#### Two-Parameter Map")
    m1, m2, m3 = st.columns([2, 2, 2])
    ka_  = m1.selectbox("X parameter", [q.key for q in npars], index=0,
                         format_func=lambda k: plabels[k], key="h1")
    kb_  = m2.selectbox("Y parameter", [q.key for q in npars],
                         index=min(1, len(npars) - 1),
                         format_func=lambda k: plabels[k], key="h2")
    hm   = m3.selectbox("Quantity ",  list(METRICS), key="hm")
    grid = st.slider("Grid size", 8, 30, 16, key="hg")
    if ka_ == kb_:
        st.info("Choose two different parameters.")
    else:
        pa, pb = model.param(ka_), model.param(kb_)
        va, vb = param_values(pa, grid), param_values(pb, grid)
        z      = sweep_2d(model, p, ka_, kb_, va, vb, xlo, xhi, METRICS[hm][0], T_cal)
        _show(viz.heatmap_fig(
            z, va, vb, plabels[ka_], plabels[kb_],
            f"{hm} ({METRICS[hm][1]})", pa.log, pb.log,
            (float(p[ka_]), float(p[kb_])),
            log_z=bool(np.all(z > 0) and z.max() / max(z.min(), 1e-300) > 100),
        ))
    help_ui.how_to_read(
        "Colours show the chosen quantity for every combination; "
        "the marker is your current design. Move toward the brighter region."
    )

    # ---- Elasticity / tornado ----
    st.markdown("#### Which Parameters Matter Most?")
    t1, t2, t3 = st.columns([2, 2, 2])
    tm  = t1.selectbox("Quantity  ", list(METRICS)[:3], key="tm")
    rel = t2.slider("Change applied to each parameter (\u00b1%)", 1, 50, 10, key="tr")
    el  = elasticities(model, p, xlo, xhi, METRICS[tm][0], rel / 100.0, T_cal)
    if len(el):
        _show(viz.tornado_fig(el, tm.lower()))
        st.caption(
            "Elasticity +2 means the quantity grows with the square of the parameter; "
            "\u22121 means inversely proportional; 0 means no influence."
        )


# ---------------------------------------------------------------------------
# TAB 3 · Market Validation
# ---------------------------------------------------------------------------
with tab_vis:
    st.caption(
        "Fringe-pattern simulator. It opens with the values of the last **Synthesize** (checked to lie within "
        "one FSR); every field can still be changed here, so the tab also works as an independent tool. "
        "Press **Synthesize sensor** inside the tool after editing."
    )
    visualization.render(ss.synth_vis)


# ---------------------------------------------------------------------------
# TAB 4 · Temperature Measurement (trained model from the standalone sensor app)
# ---------------------------------------------------------------------------
with tab_meas:
    st.caption(
        "Upload a fringe image from the sensor and get the temperature change \u0394T. A neural network "
        "(radial-profile model) reads the wavelength shift \u0394\u03bb as a fraction of one FSR, and the sensor "
        "physics converts it to \u0394T. \u03bb and f are taken from your synthesized sensor and can be edited."
    )
    if not measurement.torch_available():
        st.error("PyTorch is not installed on this server, so the temperature model cannot run. "
                 "Install the packages in requirements.txt (CPU build of torch).")
    else:
        _sv   = (ss.synth_vis or {}).get("values", {})
        _nonce = ss.get("vis_nonce", 0)
        _mis  = measurement.design_mismatch(ss.synth_p, _sv.get("a"), _sv.get("L"))
        if _mis:
            st.warning(
                "The model was trained for one sensor design: fused silica, 2 mm cavity, 12.5 mm aperture, "
                "reference at 25 \u00b0C. Your synthesized sensor differs (" + "; ".join(_mis) + "), so readings "
                "for images from that sensor are not reliable. Images from the trained design still work."
            )
        else:
            st.success("Your synthesized sensor matches the design the model was trained on "
                       "(fused silica, 2 mm cavity, 12.5 mm aperture).")

        src = st.radio("Image source", ["Upload my image", "Example from the test set"],
                       horizontal=True, key="meas_src")
        _warn_in = []
        cur = ref = None
        _true = None
        if src == "Example from the test set":
            _smp = measurement.samples()
            _lbl = {f"Sample {q['id']}  \u00b7  \u03bb = {q['wavelength_nm']:g} nm, f = {q['focal_length_mm']:g} mm": q
                    for q in _smp}
            _pick = _lbl[st.selectbox("Example (held-out test image with a known answer)", list(_lbl),
                                      key="meas_sample")]
            lam_m, f_m = float(_pick["wavelength_nm"]), float(_pick["focal_length_mm"])
            st.caption(f"\u03bb and f are those of this example: {lam_m:g} nm, {f_m:g} mm.")
            _use_ref = st.checkbox("Use its reference image", value=False, key="meas_sample_ref",
                                   help="Without a reference the app renders an ideal 25 \u00b0C reference itself.")
            cur = measurement.decode_image(measurement.sample_bytes(_pick["current"]), "image", _warn_in)
            if _use_ref:
                ref = measurement.decode_image(measurement.sample_bytes(_pick["reference"]), "reference", _warn_in)
            _true = float(_pick["true_dT_C"])
        else:
            m1, m2 = st.columns(2)
            lam_m = m1.number_input(
                "Laser wavelength \u03bb [nm]", min_value=measurement.LAMBDA_RANGE_NM[0],
                max_value=measurement.LAMBDA_RANGE_NM[1],
                value=float(min(max(_sv.get("lam", 1064.0), 375.0), 1550.0)), step=1.0, format="%g",
                key=f"meas_lam_{_nonce}", help="Model range 375\u20131550 nm. Pre-filled from Synthesize.")
            f_m = m2.number_input(
                "Viewing lens focal length f [mm]", min_value=measurement.FOCAL_RANGE_MM[0],
                max_value=measurement.FOCAL_RANGE_MM[1],
                value=float(min(max(_sv.get("fl", 200.0), 100.0), 501.8)), step=1.0, format="%g",
                key=f"meas_f_{_nonce}", help="Model range 100\u2013501.8 mm. Pre-filled from Synthesize.")
            _types = ["png", "jpg", "jpeg", "tif", "tiff", "bmp", "npy"]
            up_cur = st.file_uploader("Fringe image (current)", type=_types, key="meas_cur",
                                      help="Grayscale, square, with the 12.5 mm field circle filling the frame. "
                                           "Other square sizes are resized to 256\u00d7256.")
            _has_ref = st.checkbox("I have a reference image (same setup at 25 \u00b0C)", key="meas_has_ref")
            up_ref = st.file_uploader("Reference image", type=_types, key="meas_ref") if _has_ref else None
            try:
                if up_cur is not None:
                    cur = measurement.decode_image(up_cur.getvalue(), "image", _warn_in)
                if up_ref is not None:
                    ref = measurement.decode_image(up_ref.getvalue(), "reference", _warn_in)
            except measurement.InputError as e:
                st.error(str(e))
                cur = None

        _rings = float(measurement._fpi().rings_across_field(lam_m, f_m))
        _wlo, _whi = measurement.window_C(lam_m)
        st.caption(f"{_rings:.1f} rings fit in the field at these settings"
                   + (" (below 2: readings are low confidence; a shorter f gives more rings)" if _rings < 2 else "")
                   + f". Measurable window at {lam_m:g} nm: {_wlo:.2f} to {_whi:.2f} \u00b0C (one FSR around 25 \u00b0C).")

        if st.button("Measure temperature", type="primary", disabled=cur is None, key="meas_go"):
            try:
                with st.spinner("Measuring\u2026"):
                    ss.meas_result = measurement.measure(cur, lam_m, f_m, ref=ref, warnings=_warn_in)
                ss.meas_result["true_dT_C"] = _true
                ss.meas_images = (cur, ref if ref is not None else measurement.render_reference(lam_m, f_m),
                                  ref is None)
            except measurement.InputError as e:
                ss.meas_result = None
                st.error(str(e))

        r = ss.get("meas_result")
        if r:
            if r["low_confidence"]:
                badge = ("Low confidence", "k-delta-dn")
            elif r["near_window_edge"]:
                badge = ("Near window edge", "k-delta-dn")
            else:
                badge = ("High confidence", "k-delta-up")
            cards = [
                branding.kpi("Temperature change \u0394T", f"{r['dT_C']:+.3f}", "\u00b0C",
                             f"from 25 \u00b0C \u00b7 {badge[0]}"),
                branding.kpi("Temperature T", f"{r['T_C']:.3f}", "\u00b0C", "T_ref + \u0394T"),
                branding.kpi("Wavelength shift \u0394\u03bb", f"{r['dlambda_pm']:+.3f}", "pm",
                             f"{r['dlambda_over_fsr']:+.3f} of one FSR"),
                branding.kpi("Measurable window", f"{r['window_Tmin_C']:.2f} \u2013 {r['window_Tmax_C']:.2f}",
                             "\u00b0C", f"FSR = {r['fsr_pm']:.3g} pm"),
            ]
            st.markdown(branding.kpi_grid(cards), unsafe_allow_html=True)
            st.markdown(f'<span class="{badge[1]}" style="font-weight:600">\u25cf {badge[0]}</span> '
                        f"&nbsp;\u00b7&nbsp; {r['rings_across_field']:.1f} rings across the field "
                        f"&nbsp;\u00b7&nbsp; {'two-image' if r['mode'] == 'two_image' else 'single-image (rendered reference)'} model",
                        unsafe_allow_html=True)
            if r.get("true_dT_C") is not None:
                st.info(f"True \u0394T of this example: {r['true_dT_C']:+.3f} \u00b0C \u2014 error "
                        f"{r['dT_C'] - r['true_dT_C']:+.3f} \u00b0C.")
            for w in r["warnings"]:
                st.warning(w)

            # Reading inside the user's own synthesized range (whole-FSR shift), when it applies
            if ss.synthesized and not _mis:
                _u = measurement.unwrap_to_range(r, float(ss.synth_xlo), float(ss.synth_xhi))
                if _u and _u["moved"]:
                    st.info(f"Inside your synthesized range {ss.synth_xlo:g}\u2013{ss.synth_xhi:g} \u00b0C the same "
                            f"fringe pattern reads \u0394T = {_u['dT_C']:+.3f} \u00b0C (T = {_u['T_C']:.3f} \u00b0C).")

            ic1, ic2, _ic3 = st.columns(3)
            _c, _r, _rendered = ss.meas_images
            ic1.image(measurement.to_png(_c), caption="Current image (contrast stretched)", use_container_width=True)
            ic2.image(measurement.to_png(_r), use_container_width=True,
                      caption="Reference: " + ("rendered ideal 25 \u00b0C" if _rendered else "uploaded"))
            with st.expander("All outputs"):
                st.json({k: v for k, v in r.items() if k != "warnings"})
            help_ui.how_to_read(
                "The model only resolves the shift within one FSR around 25 \u00b0C, so \u0394T is reported inside the "
                "measurable window. <b>Low confidence</b>: fewer than 2 rings in the field, the reading can be off by a "
                "whole window. <b>Near window edge</b>: +FSR/2 and \u2212FSR/2 look alike; the other reading is in the warning."
            )


# ---------------------------------------------------------------------------
# TAB 5 · Market Validation
# ---------------------------------------------------------------------------
with tab_mkt:
    # Everything here uses the SYNTHESIZED design (not the live widgets), so the products
    # always describe the design whose results are shown above.
    _m_mat   = ss.get("synth_material", material)
    _m_cus   = bool(ss.get("synth_custom", False))
    _m_lam   = float(p["lam_nm"])
    _m_r_mm  = float(ss.get("synth_radius_mm", p["r_um"] / 1000.0))
    _m_L_mm  = float(ss.get("synth_cavity_mm", p["l0_um"] / 1000.0))
    _m_f_mm  = float(ss.get("synth_focal_mm", focal_mm))
    _m_lw    = float(p["lw_pm"])
    _m_Lstr  = (f"{_m_L_mm:g} mm" if _m_cus else cavity_label(_m_mat, _m_L_mm, _m_lam))
    st.markdown(
        "Catalogue products that are the **closest match to the synthesized design**: "
        f"{ss.get('synth_mat_lbl', material_label(_m_mat))}, cavity L₀ = {_m_Lstr}, radius r = {_m_r_mm:g} mm, "
        f"laser {_m_lam:g} nm, viewing lens f = {_m_f_mm:g} mm. Expand any item for its full specification "
        "and product page."
    )
    _DASH = "—"
    _TOP = 5

    def _pct(v):
        return "exact" if abs(v) < 0.05 else f"{v:+.1f} %"

    def _lm_profile(expanded=False):
        _lm = CUSTOM_FPI_COMPANIES["LightMachinery"]
        with st.expander("\U0001f3ed LightMachinery — manufacturing profile", expanded=expanded):
            st.markdown(_lm["summary"])
            st.markdown(f"\U0001f517 **Website:** [{_lm['url']}]({_lm['url']})")

    # ---- FPI / BPF products ----
    st.markdown("### \U0001f4e6 Matching FPI / BPF Products")
    if _m_cus:
        st.markdown(
            """
            **Custom parameters selected.** No standard catalogue product exactly matches a custom
            material or geometry. The two specialist FPI fabricators below can manufacture to your
            specified cavity length, substrate material, and aperture diameter.
            """
        )
        for cname, cdata in CUSTOM_FPI_COMPANIES.items():
            with st.expander(f"\U0001f3ed {cname}", expanded=False):
                st.markdown(cdata["summary"])
                st.markdown(f"\U0001f517 **Website:** [{cdata['url']}]({cdata['url']})")
    else:
        _ranked = ranked_fpi_products(_m_mat, _m_r_mm * 1000.0, _m_L_mm * 1000.0, _m_lam, top=_TOP)
        _mlabel = material_label(_m_mat)
        if not _ranked:
            st.warning(f"The database has no product made of {_mlabel}.")
        else:
            st.caption(
                f"Only products made of the synthesized cavity material ({_mlabel}) are listed, closest first: "
                f"ranked by the relative difference in cavity length and radius, and products that work at "
                f"{_m_lam:g} nm come first. Showing the {len(_ranked)} closest."
            )
            if not _ranked[0]["transmits"]:
                st.warning(f"No {_mlabel} product in the database works at {_m_lam:g} nm; "
                           "the closest ones are shown with the wavelength gap.")
            for i, prod in enumerate(_ranked, 1):
                price = prod.get("price_usd")
                price_str = f"  |  **${price:,.0f}**" if price else ""
                _kind = prod.get("kind", "bpf")
                if prod.get("broadband"):
                    _band = "uncoated window, any λ"
                elif _kind == "etalon":
                    _band = f"{prod['band_min_nm']:g}–{prod['band_max_nm']:g} nm"
                else:
                    _band = f"CWL {prod.get('cwl_nm', _DASH):g} nm"
                _Lp = prod["cavity_length_um"] / 1000.0
                _Lp_s = cavity_label(_m_mat, _Lp, _m_lam) if prod.get("spacer") else f"{_Lp:g} mm"
                _ok = "✅" if prod["transmits"] else "⚠️"
                with st.expander(
                    f"#{i} {_ok} {prod['company']} {prod.get('model', _DASH)}  |  L₀ {_Lp_s}  |  "
                    f"r {prod['radius_um'] / 1000:g} mm  |  {_band}{price_str}",
                    expanded=(i == 1),
                ):
                    st.markdown(
                        f"**Match:** cavity {_pct(prod['d_cavity_pct'])}, radius {_pct(prod['d_radius_pct'])}, "
                        + ("works at the laser wavelength." if prod["transmits"]
                           else f"laser is {prod['gap_nm']:.0f} nm outside its band.")
                    )
                    col_a, col_b = st.columns(2)
                    with col_a:
                        st.markdown(f"**Company:** {prod.get('company', _DASH)}"
                                    + (f" (distributor: {prod['distributor']})" if prod.get("distributor") else ""))
                        st.markdown(f"**Model:** `{prod.get('model', _DASH)}`")
                        st.markdown(f"**Material:** {material_label(prod['material'])}")
                        if prod.get("broadband"):
                            st.markdown(f"**Coating:** {prod.get('coating', _DASH)} — the two bare faces "
                                        f"form the cavity, so it works at {_m_lam:g} nm")
                            st.markdown(f"**Parallelism:** {prod.get('parallelism', _DASH)}")
                            st.markdown(f"**Flatness:** {prod.get('flatness', _DASH)}")
                        elif _kind == "etalon":
                            st.markdown(f"**Series:** {prod['series']} — {prod['substrate']}")
                            st.markdown(f"**Coating:** {prod['coating']}, band {prod['band_min_nm']:g}–"
                                        f"{prod['band_max_nm']:g} nm")
                            _fmin = f"min {prod['finesse_min']:g}, " if prod.get("finesse_min") else ""
                            st.markdown(f"**Finesse:** {_fmin}typical {prod['finesse']:g} "
                                        f"(equivalent face R ≈ {prod['R']:.3f})")
                            st.markdown(f"**FSR:** {prod['fsr_cm1']:g} cm⁻¹ = {prod['fsr_ghz']:g} GHz; "
                                        f"FWHM ≈ {prod['fwhm_ghz']:g} GHz")
                            st.markdown(f"**Surface:** figure {prod['flatness']}, quality {prod['surface_quality']}, "
                                        f"uniformity {prod['parallelism']}")
                        else:
                            st.markdown(f"**CWL:** {prod.get('cwl_nm', _DASH):g} nm "
                                        f"(±{prod.get('cwl_tol_nm', _DASH)} nm)")
                            st.markdown(f"**FWHM:** {prod.get('fwhm_nm', _DASH):g} nm"
                                        + (f" (±{prod['fwhm_tol_nm']:g} nm)" if prod.get("fwhm_tol_nm") else ""))
                            if prod.get("n_eff"):
                                st.markdown(f"**Effective index n_eff:** {prod['n_eff']:.2f}"
                                            + (f" ({prod['n_eff_source']})" if prod.get("n_eff_source") else ""))
                            if prod.get("spacer"):
                                _mo = prod.get("spacer_order", 1)
                                _rr = (f" ({prod['R_range'][0]:.3f}\u2013{prod['R_range'][1]:.3f} over the FWHM "
                                       "tolerance)" if prod["R_range"][0] != prod["R_range"][1] else "")
                                st.markdown(f"**Equivalent reflectivity R:** {prod['R']:.3f}{_rr}, finesse "
                                            f"{prod['finesse']:.1f}, from F = CWL/(m\u00b7FWHM) with spacer order m = {_mo}")
                            if prod.get("spacer_d_nm"):
                                st.markdown(f"**Spacer (inferred, not published):** {prod['spacer_material']}, "
                                            f"n_s = {prod['spacer_index']:g}, order m = {prod['spacer_order']} "
                                            f"(plausible {prod['spacer_plausible_m']}), d = {prod['spacer_d_nm']:.0f} nm per "
                                            f"cavity, {prod['cavities']} cavities; confidence {prod['spacer_confidence']}")
                        st.markdown("**Coefficients used:** " + product_coefficients(prod, _m_lam))
                        _pt = prod.get("peak_T") or (f"≥ {prod['min_T_pct']} %" if prod.get("min_T_pct") else _DASH)
                        st.markdown(f"**Peak transmission:** {_pt}")
                    with col_b:
                        st.markdown(f"**Radius:** {prod['radius_um'] / 1000:g} mm "
                                    f"({prod.get('diameter_mm', _DASH)} mm diam."
                                    + (f", clear aperture {prod['clear_aperture_mm']:g} mm" if prod.get("clear_aperture_mm") else "")
                                    + ")")
                        if prod.get("spacer"):
                            st.markdown(f"**Cavity (equivalent spacer) length:** {_Lp_s} = m\u00b7CWL/(2 n_eff), "
                                        f"m = {prod.get('spacer_order', 1)}")
                            st.markdown(f"**Part thickness:** {prod['filter_thickness_mm']:.2f} mm "
                                        f"({prod['thickness_note']})")
                        else:
                            _tt = prod.get("thickness_tol_mm")
                            _ttol = (f" (±{_tt * 1000:g} µm)" if _tt else
                                     f" ({prod['thickness_tol']})" if prod.get("thickness_tol") not in (None, "", "not stated") else "")
                            st.markdown(f"**Cavity length:** {_Lp:g} mm{_ttol}")
                        if prod.get("blocking"):
                            st.markdown(f"**Blocking:** {prod['blocking']}")
                        if prod.get("cwl_temp_shift"):
                            st.markdown(f"**Temperature shift:** {prod['cwl_temp_shift']}; operating "
                                        f"{prod.get('op_temp_range', _DASH)}")
                        if price:
                            st.markdown(f"**Price:** \U0001f4b0 **${price:,.0f} USD**"
                                        + (f" ({prod['stock']})" if prod.get("stock") else ""))
                        else:
                            st.markdown("**Price:** Contact manufacturer")
                        url = prod.get("url", "")
                        if url:
                            st.markdown(f"**Product page:** [{url}]({url})")
                        if prod.get("notes"):
                            st.caption(prod["notes"])
        if _m_mat == "Fused Silica":
            st.markdown("**Custom fabrication of fused-silica etalons**")
            st.caption("LightMachinery also makes fused-silica etalons to order (any thickness, coating and "
                       "aperture) if no catalogue part fits.")
            _lm_profile()

    # ---- Laser Products ----
    st.markdown("---")
    st.markdown("### \U0001f4a1 Matching Laser Sources")
    matched_lasers = ranked_laser_products(_m_lam, _m_lw, top=_TOP)
    if not matched_lasers:
        st.warning(f"No laser products found within ±30 nm of {_m_lam:g} nm in the database.")
    else:
        st.caption(f"The {len(matched_lasers)} closest to {_m_lam:g} nm (within ±30 nm), "
                   f"ties broken by the linewidth nearest {_m_lw:g} pm.")
        for i, prod in enumerate(matched_lasers, 1):
            with st.expander(
                f"#{i} {prod['manufacturer']} {prod['model']}  |  "
                f"{prod['wavelength_nm']} nm  |  {prod['power_mw']} mW",
                expanded=(i == 1),
            ):
                st.markdown(f"**Match:** wavelength "
                            + ("exact" if prod["d_lambda_nm"] == 0 else f"{prod['d_lambda_nm']:g} nm off")
                            + f", linewidth {prod.get('linewidth_pm', _DASH)} pm vs {_m_lw:g} pm synthesized.")
                col_a, col_b = st.columns(2)
                with col_a:
                    st.markdown(f"**Manufacturer:** {prod['manufacturer']}")
                    st.markdown(f"**Model:** `{prod['model']}`")
                    st.markdown(f"**Wavelength:** {prod['wavelength_nm']} nm")
                    st.markdown(f"**Output power:** {prod['power_mw']} mW")
                with col_b:
                    st.markdown(f"**Type:** {prod['type']}")
                    st.markdown(f"**Fiber / output:** {prod['fiber']}")
                    st.markdown(f"**Linewidth:** {prod.get('linewidth_pm', _DASH)} pm")
                    st.markdown(f"**Product page:** [{prod['url']}]({prod['url']})")

    # ---- Viewing lenses (same drop-down format as the FPI and laser lists) ----
    st.markdown("---")
    st.markdown("### \U0001f50d Matching Viewing Lenses")
    _ap = 2.0 * _m_r_mm
    matched_lenses = ranked_lens_products(_m_lam, _m_f_mm, _ap, top=_TOP)
    if not matched_lenses:
        st.warning(f"No lens in the database has a coating that covers {_m_lam:g} nm.")
    else:
        st.caption(
            f"The {len(matched_lenses)} closest to f = {_m_f_mm:g} mm among the plano-convex lenses whose "
            f"coating covers {_m_lam:g} nm; lenses at least as wide as the {_ap:g} mm FPI aperture come "
            "first. Thorlabs, Edmund Optics, Newport and OptoSigma catalogues, prices as listed in Dec 2026."
        )
        for i, q in enumerate(matched_lenses, 1):
            _pr = (f"  |  **{q['price']:,.2f} {q['currency']}**" if q["price"] is not None else "")
            with st.expander(
                f"#{i} {q['vendor']} {q['part']}  |  f = {q['efl_mm']:g} mm  |  "
                f"Ø {q['diameter_mm']:g} mm{_pr}",
                expanded=(i == 1),
            ):
                st.markdown(f"**Match:** focal length {_pct(q['d_efl_pct'])}; "
                            + (f"⚠️ narrower than the {_ap:g} mm aperture (clips the beam)."
                               if q["clips"] else f"covers the {_ap:g} mm aperture."))
                col_a, col_b = st.columns(2)
                with col_a:
                    st.markdown(f"**Vendor:** {q['vendor']}")
                    st.markdown(f"**Part #:** `{q['part']}`")
                    st.markdown(f"**Focal length (EFL):** {q['efl_mm']:g} mm"
                                + (f" (BFL {q['bfl_mm']:g} mm)" if q.get("bfl_mm") else ""))
                    st.markdown(f"**Diameter:** {q['diameter_mm']:g} mm")
                    st.markdown(f"**Material:** {q['material'] or _DASH}")
                with col_b:
                    st.markdown(f"**Coating band:** {q['coating'] or _DASH}")
                    if q["price"] is not None:
                        st.markdown(f"**Price:** \U0001f4b0 **{q['price']:,.2f} {q['currency']}**")
                    else:
                        st.markdown("**Price:** Contact manufacturer")
                    st.markdown(f"**Availability:** {q['availability'] or _DASH}")
                    if q["url"]:
                        st.markdown(f"**Product page:** [{q['url']}]({q['url']})")
