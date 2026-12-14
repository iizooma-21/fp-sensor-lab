"""Product databases for the FPI Temperature Sensor Synthesis App.

Databases compiled from verified sources:
  - Alluxa single-band BPF catalogue (Nov 2026)
  - Andover Standard BPF Type 2 catalogue (2019)
  - Newport standard bandpass filter catalogue
  - Fixed-wavelength laser market catalogue (Thorlabs, Coherent, CNI, Agiltron, Roithner, FLC)
  - Plano-convex viewing lens catalogue, EFL 100-500 mm (Thorlabs, Edmund Optics, Newport, OptoSigma)
  - Cavity material values: "FPI Sensor Lab: Cavity Material Specifications" (Dec 2026)
"""
from __future__ import annotations

# =============================================================================
#  Cavity materials for temperature sensing
#  Source: "FPI Sensor Lab: Cavity Material Specifications" (Dec 2026).
#  Four materials.  n and (for the composites) dn/dT depend on the laser
#  wavelength, so use material_optics(name, lam_nm) for the optical values.
#  Static keys: dn_dT / alpha [1/K] (values quoted at 1550 nm), E [GPa],
#  nu, rho [kg/m^3] (mechanical values only feed the diaphragm-resonance KPI).
# =============================================================================
import math as _math


def n_fused_silica(lam_nm: float) -> float:
    """Malitson (1965) Sellmeier equation for fused silica, 20 degC."""
    l2 = (lam_nm / 1000.0) ** 2
    return _math.sqrt(1.0
                      + 0.6961663 * l2 / (l2 - 0.0684043 ** 2)
                      + 0.4079426 * l2 / (l2 - 0.1162414 ** 2)
                      + 0.8974794 * l2 / (l2 - 9.896161 ** 2))


# SCHOTT gives n = 1.47133 at 589.3 nm and no dispersion formula; Borofloat 33 is
# ~81 % SiO2, so silica's dispersion curve is used, shifted through SCHOTT's value.
BOROFLOAT_N_OFFSET = 1.47133 - n_fused_silica(589.3)


def n_borofloat33(lam_nm: float) -> float:
    return n_fused_silica(lam_nm) + BOROFLOAT_N_OFFSET


def fresnel_R(n: float) -> float:
    """Normal-incidence reflectance of one bare face in air."""
    return ((n - 1.0) / (n + 1.0)) ** 2


def finesse_to_R(F: float) -> float:
    """Mirror reflectivity from the reflective finesse F = pi*sqrt(R)/(1-R)."""
    sR = (_math.sqrt(_math.pi ** 2 + 4.0 * F * F) - _math.pi) / (2.0 * F)
    return sR * sR


import csv as _csv
from pathlib import Path as _Path

_DATA = _Path(__file__).with_name("data")


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


# Newport standard BPF: centre-wavelength shift 0.01-0.02 nm/degC -> 0.015 used
# (assumption A1 of "Newport_BPF_effective_index.xlsx").
BPF_SHIFT_NM_PER_C = 0.015
BPF_SHIFT_RANGE_NM_PER_C = (0.010, 0.020)


def composite_key(n_eff: float) -> str:
    return f"Composite n_eff={n_eff:.2f}"


def is_composite(material: str) -> bool:
    return str(material).startswith("Composite")


# =============================================================================
#  Newport 10BPF bandpass filters with their effective index n*
#  Source: "Newport_BPF_effective_index.xlsx" (Dec 2026), stored as
#  core/data/newport_bpf.csv.  n*, minimum peak transmission, CWL and FWHM come
#  from Newport's catalogue table (17 models confirmed on the product pages).
#  The mirror reflectivity R is NOT published by Newport: the sheet
#  'Reflectivity' estimates it by treating each filter as one equivalent
#  Fabry-Perot cavity of spacer order m = 1:
#      FSR ~ lambda0/m,  F = FSR/FWHM,  R from F = pi*sqrt(R)/(1-R).
#  The spacer (the actual cavity) has optical thickness m*lambda0/2, so its
#  physical length is L = lambda0 / (2 n*), a few hundred nanometres.
# =============================================================================
NEWPORT_CSV = _DATA / "newport_bpf.csv"
NEWPORT_SPACER_ORDER = 1
INCH_MM = 25.4


def _load_newport() -> list[dict]:
    out = []
    with open(NEWPORT_CSV, newline="", encoding="utf-8") as f:
        for r in _csv.DictReader(f):
            cwl, n = float(r["cwl_nm"]), float(r["n_eff"])
            th_in = _num(r["thickness_in"])
            th_note = "Newport product page"
            if th_in is None:   # sheet: 0.30 in. for UV models 310-400 nm, 0.25 in. otherwise
                th_in = 0.30 if (r["series"] == "10BPF10" and cwl <= 400) else 0.25
                th_note = "not checked on the product page; series value"
            out.append(dict(
                company="Newport", series=r["series"], model=r["model"],
                cwl_nm=cwl, cwl_tol_nm=float(r["cwl_tol_nm"]),
                fwhm_nm=float(r["fwhm_nm"]), fwhm_tol_nm=float(r["fwhm_tol_nm"]),
                min_T_pct=round(100 * float(r["min_peak_T"])),
                n_eff=n, n_eff_source=r["n_eff_source"], verified=r["verified"],
                material=composite_key(n), kind="bpf", spacer=True,
                finesse=float(r["finesse_m1"]), R=float(r["R_nominal"]),
                R_range=(float(r["R_fwhm_plus_tol"]), float(r["R_fwhm_minus_tol"])),
                loss_A_max=float(r["loss_A_max"]),
                # the cavity is the thin-film spacer: L = m*lambda0/(2 n*)
                cavity_length_um=NEWPORT_SPACER_ORDER * cwl / (2.0 * n) / 1000.0,
                filter_thickness_mm=th_in * INCH_MM, thickness_note=th_note,
                diameter_mm=25.4, clear_aperture_mm=20.2, radius_um=10100.0,
                op_temp_range="−50 to +100 °C", cwl_temp_shift="0.01–0.02 nm/°C",
                blocking="<0.01% (OD4), X-ray to far IR",
                price_usd=_num(r["price_usd"]), stock=r["stock"],
                url=r["url"], notes=r["notes"],
            ))
    return out


NEWPORT_PRODUCTS = _load_newport()
NEWPORT_N_EFF = sorted({p["n_eff"] for p in NEWPORT_PRODUCTS})


# =============================================================================
#  Andover Type 2 (two-cavity) standard bandpass filters
#  Catalogue columns: Andover 2019 Standard Bandpass catalogue (Andover_2.pdf).
#  Spacer columns: "Andover_Type2_spacer_data.xlsx" (Dec 2026), stored as
#  core/data/andover_spacers.csv.  Andover does NOT publish its spacer designs;
#  they were reconstructed by thin-film (characteristic-matrix) simulation of a
#  two-cavity ZnS / cryolite design: the spacer order m is the one whose
#  simulated n* is closest to the catalogue n* (1.45 -> low-index cryolite
#  spacer, 2.05 -> high-index ZnS spacer).  Physical spacer d = m*lambda0/(2 n_s).
#  For the sensor model each filter is one equivalent cavity of that order
#  (as for Newport): optical thickness m*lambda0/2, i.e. L0 = m*lambda0/(2 n_eff)
#  at the app's cavity index n_eff, FSR ~ lambda0/m, finesse = lambda0/(m*FWHM).
# =============================================================================
# (no, line, cwl_nm, fwhm_nm, minT%, n_eff, thickness_mm, part_prefix)
_AND_SPECS = [
    (1,"Cd",326.1,3,15,1.45,6.9,"326FS03"),  (2,"N\u2082 Laser",337.1,3,20,1.45,6.9,"337FS03"),
    (3,"Hg",365.0,5,20,1.45,5.4,"365FS05"),  (4,"Hg",404.7,5,35,1.45,5.9,"405FS05"),
    (5,"Hg",435.8,5,45,1.45,5.9,"436FS05"),  (6,"HeCd Laser",441.6,1,35,1.45,6.4,"442FS01"),
    (7,"HeCd Laser",441.6,3,40,1.45,6.4,"442FS03"),  (8,"Argon Laser",457.9,1,40,1.45,6.4,"458FS01"),
    (9,"Argon Laser",457.9,3,45,1.45,6.4,"458FS03"), (10,"Argon Laser",488.0,1,45,2.05,6.4,"488FS01"),
    (11,"Argon Laser",488.0,3,50,2.05,6.4,"488FS03"),(12,"Argon Laser",514.5,1,45,2.05,6.4,"514FS01"),
    (13,"Argon Laser",514.5,3,50,2.05,6.4,"514FS03"),(14,"Nd:YAG",532.0,1,45,2.05,6.4,"532FS01"),
    (15,"Nd:YAG",532.0,3,50,2.05,6.4,"532FS03"),     (16,"Hg",546.1,5,55,1.45,5.9,"546FS05"),
    (17,"Hg",577.0,5,50,1.45,5.9,"577FS05"),          (18,"\u2014",600.0,10,55,2.05,5.9,"600FS10"),
    (19,"\u2014",600.0,20,55,1.45,5.9,"600FS20"),     (20,"HeNe Laser",632.8,1,50,2.05,6.4,"633FS01"),
    (21,"HeNe Laser",632.8,3,50,2.05,6.4,"633FS03"),  (22,"Kr Laser",647.1,1,50,2.05,6.4,"647FS01"),
    (23,"Kr Laser",647.1,3,50,2.05,6.4,"647FS03"),    (24,"H\u03b1",656.3,1,45,2.05,6.4,"656FS01"),
    (25,"H\u03b1",656.3,3,50,2.05,6.4,"656FS03"),     (26,"Ruby Laser",694.3,3,50,2.05,6.4,"694FS03"),
    (27,"GaAs",905.0,1,45,2.05,6.4,"905FS01"),        (28,"GaAs",905.0,3,45,2.05,6.4,"905FS03"),
    (29,"Nd Laser",1064.0,1,40,2.05,6.9,"064FS01"),   (30,"Nd:YAG",1064.0,3,45,2.05,6.9,"064FS03"),
    (31,"\u2014",1200.0,10,35,2.05,6.9,"200FS10"),    (32,"\u2014",1250.0,10,35,2.05,7.9,"250FS10"),
    (33,"\u2014",1300.0,10,35,2.05,7.9,"300FS10"),    (34,"\u2014",1350.0,10,35,2.05,7.9,"350FS10"),
    (35,"\u2014",1400.0,10,30,2.05,7.9,"400FS10"),    (36,"\u2014",1450.0,10,30,2.05,7.9,"450FS10"),
    (37,"\u2014",1500.0,10,30,2.05,7.9,"500FS10"),    (38,"\u2014",1550.0,10,30,2.05,7.9,"550FS10"),
    (39,"Methane",1665.0,10,30,2.05,7.9,"665FS10"),
]

ANDOVER_SPACER_CSV = _DATA / "andover_spacers.csv"


def _load_andover_spacers() -> dict:
    out = {}
    with open(ANDOVER_SPACER_CSV, newline="", encoding="utf-8") as f:
        for r in _csv.DictReader(f):
            out[r["part_base"]] = r
    return out


ANDOVER_SPACERS = _load_andover_spacers()
ANDOVER_PRODUCTS = []
for _diam_str, _radius_um in [("12.5", 6250.0), ("25", 12500.0), ("50", 25000.0)]:
    for _no, _line, _cwl, _fwhm, _minT, _n, _thick, _pfx in _AND_SPECS:
        _sp = ANDOVER_SPACERS[_pfx]
        _m = int(_sp["order_m"])
        _F = _cwl / (_m * _fwhm)
        ANDOVER_PRODUCTS.append(dict(
            company="Andover", model=f"{_pfx}-{_diam_str}", spectral_line=_line,
            cwl_nm=_cwl, fwhm_nm=_fwhm, min_T_pct=_minT,
            material=composite_key(_n), n_eff=_n, n_eff_source="Andover 2019 catalogue",
            kind="bpf", spacer=True, spacer_order=_m, cavities=int(_sp["cavities"]),
            spacer_material=_sp["spacer_material"], spacer_index=float(_sp["spacer_index"]),
            spacer_d_nm=float(_sp["spacer_d_nm"]), spacer_plausible_m=_sp["plausible_m"],
            spacer_confidence=_sp["confidence"], spacer_notes=_sp["notes"],
            finesse=_F, R=finesse_to_R(_F),
            R_range=(finesse_to_R(_F), finesse_to_R(_F)),
            # equivalent cavity: optical thickness m*lambda0/2 at the cavity index n_eff
            cavity_length_um=_m * _cwl / (2.0 * _n) / 1000.0,
            filter_thickness_mm=_thick, thickness_note="Andover catalogue",
            diameter_mm=float(_diam_str), radius_um=_radius_um,
            blocking="UV\u2013FIR", price_usd=None,
            url="https://www.andovercorp.com/products/bandpass-filters/",
        ))

SPACER_PRODUCTS = NEWPORT_PRODUCTS + ANDOVER_PRODUCTS


def _median(v):
    v = sorted(v)
    k = len(v) // 2
    return v[k] if len(v) % 2 else 0.5 * (v[k - 1] + v[k])


# =============================================================================
#  Hysteresis (heating vs cooling) of the cavity materials
#  No vendor publishes a hysteresis figure for these parts (the Newport sheet
#  lists it under "NOT published").  The literature reports NO measurable
#  thermal hysteresis for silica and dielectric-coating Fabry-Perot cavities
#  below their annealing range, so the value used is the detection bound of the
#  best published test:
#    Zhang et al., Micromachines 12, 234 (2021), pure-silica FPI, 100-1100 degC:
#    "no thermal hysteresis was observed" with 0.02 nm readout resolution and
#    ~14 pm/degC sensitivity -> hysteresis <= 0.02 nm / 14 nm = 0.14 % FS.
#  Thin-film filters: shifts are fully reversible below ~125 degC (Omega Optical,
#  "Temperature effects on filter performance"); irreversible annealing shifts
#  occur between 125 and 550 degC.  Stolberg-Rohr & Hawkins, Opt. Express 23,
#  580 (2015): no residual thermal hysteresis after 20-200 degC excursions.
# =============================================================================
HYST_BOUND_PCT_FS = 0.14
HYST_SRC_SILICA = ("≤ 0.14 % FS: Zhang et al., Micromachines 12, 234 (2021), silica FPI 100–1100 °C, "
                   "no hysteresis within the 0.02 nm readout resolution (0.02 nm / ~14 nm full scale).")
HYST_SRC_BORO = ("No published value for Borofloat 33. Borosilicate FP cavities repeat over heating cycles "
                 "(Zou et al., Proc. SPIE 8345, 83454V, 2012) and the glass is far below its 518 °C strain "
                 "point, so the silica bound ≤ 0.14 % FS is used.")
HYST_SRC_BPF = ("Not published by Newport/Andover. Thin-film filter shifts are fully reversible below ~125 °C "
                "(Omega Optical) and showed no residual hysteresis after 20–200 °C cycles "
                "(Stolberg-Rohr & Hawkins, Opt. Express 23, 580, 2015); the detection bound ≤ 0.14 % FS is used. "
                "Above ~125 °C annealing gives irreversible shifts.")
BPF_REVERSIBLE_MAX_C = 125.0


# =============================================================================
#  Cavity materials for temperature sensing
#  Glasses: "FPI Sensor Lab: Cavity Material Specifications" (Dec 2026).
#  Composites: thin-film bandpass filters described by an effective index n_eff
#  (Andover 1.45 / 2.05; Newport 1.47, 1.50, 1.55, 1.79, 2.00 from the Newport
#  effective-index sheet).  n and (for the composites) dn/dT depend on the laser
#  wavelength, so use material_optics(name, lam_nm) for the optical values.
#  Static keys: dn_dT / alpha [1/K] (values quoted at 1550 nm), E [GPa],
#  nu, rho [kg/m^3] (mechanical values only feed the diaphragm-resonance KPI).
# =============================================================================
TEMP_MATERIALS = {
    "Fused Silica": {
        "label": "Fused silica",
        "n_1550": 1.44402, "dn_dT": 8.3e-6, "alpha": 0.55e-6, "R_1550": 0.0330,
        "E": 73.0, "nu": 0.17, "rho": 2201.0,
        "dndT_range": (8.16e-6, 8.53e-6),
        "hyst_pct_fs": HYST_BOUND_PCT_FS, "hyst_src": HYST_SRC_SILICA,
        "note": "n from the Malitson Sellmeier equation (any λ); dn/dT = 8.3×10⁻⁶ /°C "
                "(measured 8.16–8.53×10⁻⁶ at 1550 nm, Rego 2023); "
                "α = 0.55×10⁻⁶ /°C (Corning HPFS 7980); R = Fresnel, uncoated faces.",
        "basis": "Measured literature values",
    },
    "Borofloat 33": {
        "label": "Borofloat 33",
        "n_1550": 1.45695, "dn_dT": 3.0e-6, "alpha": 3.25e-6, "R_1550": 0.0346,
        "E": 64.0, "nu": 0.20, "rho": 2230.0,
        "dndT_range": (1.0e-6, 5.0e-6),
        "hyst_pct_fs": HYST_BOUND_PCT_FS, "hyst_src": HYST_SRC_BORO,
        "note": "n: SCHOTT 1.47133 at 589.3 nm with silica-shaped dispersion; dn/dT = 3.0×10⁻⁶ /°C "
                "is an ESTIMATE (SCHOTT publishes none); α = 3.25×10⁻⁶ /°C (SCHOTT, 20–300 °C); "
                "R = Fresnel, uncoated faces.",
        "basis": "SCHOTT datasheet + one estimate",
    },
}

# Andover composites (n_eff from the Andover 2019 catalogue; spacer data inferred)
for _n, _E, _nu, _rho in [(1.45, 70.0, 0.20, 2200.0), (2.05, 70.0, 0.25, 2500.0)]:
    _grp = [p for p in ANDOVER_PRODUCTS if p["n_eff"] == _n]
    _lo, _hi = min(p["cwl_nm"] for p in _grp), max(p["cwl_nm"] for p in _grp)
    _ms = sorted({p["spacer_order"] for p in _grp})
    TEMP_MATERIALS[composite_key(_n)] = {
        "label": f"Composite material with n_eff={_n:.2f}",
        "n_1550": _n, "dn_dT": _n * BPF_SHIFT_NM_PER_C / 1550.0, "alpha": 0.0,
        "R_1550": _median([p["R"] for p in _grp]),
        "E": _E, "nu": _nu, "rho": _rho, "dndT_range": None, "spacer": True,
        "band_nm": (_lo, _hi),
        "hyst_pct_fs": HYST_BOUND_PCT_FS, "hyst_src": HYST_SRC_BPF,
        "note": f"Two-cavity thin-film bandpass filter, n_eff = {_n:.2f} ({len(_grp) // 3} filter types, "
                f"CWL {_lo:g}\u2013{_hi:g} nm). Temperature shift k = 0.015 nm/\u00b0C as an effective "
                "dn/dT = n_eff\u00b7k/\u03bb with \u03b1 = 0. Spacer "
                + ("cryolite (low-index)" if _n < 1.8 else "ZnS (high-index)")
                + f" of order m = {_ms[0]}\u2013{_ms[-1]}, inferred by thin-film simulation (not published); "
                "cavity = equivalent spacer L = m\u00b7CWL/(2 n_eff), R from finesse = CWL/(m\u00b7FWHM) "
                f"({min(p['R'] for p in _grp):.3f}\u2013{max(p['R'] for p in _grp):.3f}).",
        "basis": "Andover catalogue n*, CWL, FWHM; spacer inferred; R derived",
    }

# Newport composites: one material per effective-index group of the sheet
for _n in NEWPORT_N_EFF:
    _grp = [p for p in NEWPORT_PRODUCTS if p["n_eff"] == _n]
    _Rmed = _median([p["R"] for p in _grp])
    _lo, _hi = min(p["cwl_nm"] for p in _grp), max(p["cwl_nm"] for p in _grp)
    TEMP_MATERIALS[composite_key(_n)] = {
        "label": f"Composite material with n_eff={_n:.2f}",
        "n_1550": _n, "dn_dT": _n * BPF_SHIFT_NM_PER_C / 1550.0, "alpha": 0.0, "R_1550": _Rmed,
        "E": 70.0, "nu": 0.20, "rho": 2200.0, "dndT_range": None, "spacer": True,
        "band_nm": (_lo, _hi),
        "hyst_pct_fs": HYST_BOUND_PCT_FS, "hyst_src": HYST_SRC_BPF,
        "note": f"Thin-film bandpass filter, n_eff = {_n:.2f} ({len(_grp)} catalogue filters, CWL {_lo:g}–{_hi:g} nm). "
                "Temperature shift k = 0.015 nm/°C (middle of 0.01–0.02 nm/°C) as an effective "
                "dn/dT = n_eff·k/λ with α = 0. R is the equivalent single-cavity reflectivity of the "
                "selected filter (from F = CWL/FWHM, spacer order m = 1; "
                f"{min(p['R'] for p in _grp):.3f}–{max(p['R'] for p in _grp):.3f} in this group). "
                "Cavity = thin-film spacer, L = CWL/(2 n_eff).",
        "basis": "Newport catalogue n*, CWL, FWHM; R derived",
    }

# dropdown order: glasses, then composites by increasing n_eff
TEMP_MATERIALS = dict(
    [(k, v) for k, v in TEMP_MATERIALS.items() if not is_composite(k)]
    + sorted([(k, v) for k, v in TEMP_MATERIALS.items() if is_composite(k)], key=lambda kv: kv[1]["n_1550"])
)


def is_spacer_composite(material: str) -> bool:
    """True for the thin-film composites, whose cavity is the filter's spacer."""
    return bool(TEMP_MATERIALS.get(material, {}).get("spacer"))


def bpf_transmits(prod: dict, lam_nm: float) -> bool:
    """Laser inside the filter passband (FWHM/2 plus the CWL tolerance)."""
    return abs(prod["cwl_nm"] - lam_nm) <= prod["fwhm_nm"] / 2.0 + prod.get("cwl_tol_nm", 0.0)


def spacer_product_for(material: str, lam_nm: float, l0_um: float | None = None) -> dict | None:
    """Catalogue filter that represents a thin-film composite: the one whose spacer
    length matches l0_um (if given), otherwise the one closest to the laser line."""
    grp = [p for p in SPACER_PRODUCTS if p["material"] == material]
    if not grp:
        return None
    if l0_um:
        return min(grp, key=lambda p: (abs(p["cavity_length_um"] - l0_um) / l0_um,
                                       abs(p["cwl_nm"] - lam_nm), p["fwhm_nm"]))
    return min(grp, key=lambda p: (abs(p["cwl_nm"] - lam_nm), p["fwhm_nm"]))


newport_product_for = spacer_product_for     # former name


def material_optics(material: str, lam_nm: float, l0_um: float | None = None) -> dict:
    """Optical values of a built-in cavity material at the laser wavelength.

    Returns n, dn_dT [1/K], alpha [1/K], R and the mechanical E, nu, rho.
    For a thin-film composite, R is that of the catalogue filter whose spacer
    length is l0_um (or the filter nearest the laser line).
    """
    m = TEMP_MATERIALS[material]
    lam_nm = float(lam_nm)
    if material == "Fused Silica":
        n = n_fused_silica(lam_nm)
        dndT, alpha, R = m["dn_dT"], m["alpha"], fresnel_R(n)
    elif material == "Borofloat 33":
        n = n_borofloat33(lam_nm)
        dndT, alpha, R = m["dn_dT"], m["alpha"], fresnel_R(n)
    else:  # composites: effective dn/dT reproduces k = 0.015 nm/degC at any lambda
        n = m["n_1550"]
        dndT, alpha, R = n * BPF_SHIFT_NM_PER_C / lam_nm, 0.0, m["R_1550"]
        if m.get("spacer"):
            prod = spacer_product_for(material, lam_nm, l0_um)
            if prod:
                R = prod["R"]
    return dict(n=n, dn_dT=dndT, alpha=alpha, R=R, E=m["E"], nu=m["nu"], rho=m["rho"])


def sensitivity_range_pm(material: str, lam_nm: float):
    """Plausible sensitivity band [pm/degC] from the uncertainty of the inputs."""
    m = TEMP_MATERIALS[material]
    if m["dndT_range"] is None:                       # catalogue 0.01-0.02 nm/degC
        return tuple(1000.0 * k for k in BPF_SHIFT_RANGE_NM_PER_C)
    o = material_optics(material, lam_nm)
    return tuple(lam_nm * 1e3 * (d / o["n"] + o["alpha"]) for d in m["dndT_range"])


def material_label(material: str) -> str:
    return TEMP_MATERIALS.get(material, {}).get("label", material)


def material_hysteresis_pct(material: str) -> float:
    return float(TEMP_MATERIALS.get(material, {}).get("hyst_pct_fs", HYST_BOUND_PCT_FS))


CUSTOM_MATERIAL_KEY = "Custom"

# =============================================================================
#  BPF Product Database
# =============================================================================

# ---- Alluxa ----
_A = dict(company="Alluxa", diameter_mm=25.0, radius_um=12500.0,
          blocking="OD4", assembly="Anodized aluminum ring", assembly_thickness_mm=5.0,
          cwl_tol_nm=2, fwhm_nm=10, fwhm_tol_nm=2)

ALLUXA_PRODUCTS = [
    {**_A, "model":"310-10 OD4",  "cwl_nm":310,  "peak_T":">70%", "material":"Fused Silica",
     "filter_thickness_mm":2.0, "cavity_length_um":2000.0,
     "blocking_range":"200–295; 325–1200 nm", "price_usd":329,
     "url":"https://alluxa.com/optical-filter-catalog/bandpass/single-band/310-10-od4-bandpass-filter/"},
    {**_A, "model":"375-10 OD4",  "cwl_nm":375,  "peak_T":">85%", "material":"Borofloat 33",
     "filter_thickness_mm":3.3, "cavity_length_um":3300.0,
     "blocking_range":"200–360; 390–1200 nm", "price_usd":329,
     "url":"https://alluxa.com/optical-filter-catalog/bandpass/single-band/375-10-od4-bandpass-filter/"},
    {**_A, "model":"400-10 OD4",  "cwl_nm":400,  "peak_T":">90%", "material":"Borofloat 33",
     "filter_thickness_mm":3.3, "cavity_length_um":3300.0,
     "blocking_range":"200–385; 415–1200 nm", "price_usd":274,
     "url":"https://alluxa.com/optical-filter-catalog/bandpass/single-band/400-10-od4-bandpass-filter/"},
    {**_A, "model":"405-10 OD4",  "cwl_nm":405,  "peak_T":">90%", "material":"Borofloat 33",
     "filter_thickness_mm":3.3, "cavity_length_um":3300.0,
     "blocking_range":"200–390; 420–1200 nm", "price_usd":274,
     "url":"https://alluxa.com/optical-filter-catalog/bandpass/single-band/405-10-od4-bandpass-filter/"},
    {**_A, "model":"440-10 OD4",  "cwl_nm":440,  "peak_T":">90%", "material":"Borofloat 33",
     "filter_thickness_mm":3.3, "cavity_length_um":3300.0,
     "blocking_range":"200–425; 455–1200 nm", "price_usd":274,
     "url":"https://alluxa.com/optical-filter-catalog/bandpass/single-band/440-10-od4-bandpass-filter/"},
    {**_A, "model":"510-10 OD4",  "cwl_nm":510,  "peak_T":">90%", "material":"Borofloat 33",
     "filter_thickness_mm":3.3, "cavity_length_um":3300.0,
     "blocking_range":"200–495; 525–1200 nm", "price_usd":274,
     "url":"https://alluxa.com/optical-filter-catalog/bandpass/single-band/510-10-od4-bandpass-filter/"},
    {**_A, "model":"600-10 OD4",  "cwl_nm":600,  "peak_T":">90%", "material":"Borofloat 33",
     "filter_thickness_mm":3.3, "cavity_length_um":3300.0,
     "blocking_range":"200–585; 615–1200 nm", "price_usd":274,
     "url":"https://alluxa.com/optical-filter-catalog/bandpass/single-band/600-10-od4-bandpass-filter/"},
    {**_A, "model":"640-10 OD4",  "cwl_nm":640,  "peak_T":">90%", "material":"Borofloat 33",
     "filter_thickness_mm":3.3, "cavity_length_um":3300.0,
     "blocking_range":"200–625; 655–1200 nm", "price_usd":274,
     "url":"https://alluxa.com/optical-filter-catalog/bandpass/single-band/640-10-od4-bandpass-filter/"},
    {**_A, "model":"680-10 OD4",  "cwl_nm":680,  "peak_T":">90%", "material":"Borofloat 33",
     "filter_thickness_mm":3.3, "cavity_length_um":3300.0,
     "blocking_range":"200–665; 695–1200 nm", "price_usd":274,
     "url":"https://alluxa.com/optical-filter-catalog/bandpass/single-band/680-10-od4-bandpass-filter/"},
    {**_A, "model":"780-10 OD4",  "cwl_nm":780,  "peak_T":">90%", "material":"Borofloat 33",
     "filter_thickness_mm":3.3, "cavity_length_um":3300.0,
     "blocking_range":"200–765; 795–1200 nm", "price_usd":274,
     "url":"https://alluxa.com/optical-filter-catalog/bandpass/single-band/780-10-od4-bandpass-filter/"},
    {**_A, "model":"940-10 OD4",  "cwl_nm":940,  "peak_T":">90%", "material":"Borofloat 33",
     "filter_thickness_mm":3.3, "cavity_length_um":3300.0,
     "blocking_range":"200–925; 955–1200 nm", "price_usd":274,
     "url":"https://alluxa.com/optical-filter-catalog/bandpass/single-band/940-10-od4-bandpass-filter/"},
    {**_A, "model":"1550-10 OD4", "cwl_nm":1550, "peak_T":">90%", "material":"Borofloat 33",
     "filter_thickness_mm":3.3, "cavity_length_um":3300.0,
     "blocking_range":"200–1535; 1565–1800 nm", "price_usd":484,
     "url":"https://alluxa.com/optical-filter-catalog/bandpass/single-band/1550-10-od4-bandpass-filter/"},
]

# ---- Edmund Optics: uncoated fused-silica windows (bare solid etalons) ----
# The fused-silica sensor is modelled as a bare plate whose two uncoated faces
# (Fresnel R ~ 0.033) form the cavity, so an uncoated, parallel fused-silica window
# of the right thickness IS the cavity.  Uncoated silica transmits every laser line
# offered here (375-1550 nm), so these match at any wavelength ("broadband").
# Data from the Edmund Optics product pages (TECHSPEC, Corning 7980), Dec 2026.
_EO = dict(company="Edmund Optics", material="Fused Silica", broadband=True,
           coating="Uncoated", substrate="Corning 7980 fused silica",
           blocking="None (uncoated)", peak_T="~93% (two bare faces)")
EDMUND_FS_PRODUCTS = [
    {**_EO, "model": "63-107", "diameter_mm": 12.5, "radius_um": 6250.0,
     "filter_thickness_mm": 2.0, "cavity_length_um": 2000.0, "thickness_tol_mm": 0.10,
     "parallelism": "<5 arcsec", "flatness": "\u03bb/10 TWE (P-V)", "price_usd": 135,
     "url": "https://www.edmundoptics.com/p/125mm-dia-2mm-thick-uncoated-lambda10-fused-silica-windows/17721/"},
    {**_EO, "model": "15-308", "diameter_mm": 25.4, "radius_um": 12700.0,
     "filter_thickness_mm": 2.0, "cavity_length_um": 2000.0, "thickness_tol_mm": 0.38,
     "parallelism": "<5 arcmin", "flatness": "1\u03bb TWE (P-V)", "price_usd": 86,
     "url": "https://www.edmundoptics.com/p/254mm-dia-uncoated-1-fused-silica-window/43429/"},
    {**_EO, "model": "25-249", "diameter_mm": 50.8, "radius_um": 25400.0,
     "filter_thickness_mm": 2.0, "cavity_length_um": 2000.0, "thickness_tol_mm": 0.38,
     "parallelism": "<5 arcmin", "flatness": "1\u03bb TWE (P-V)", "price_usd": 132,
     "url": "https://www.edmundoptics.com/p/508mm-dia-2mm-thick-uncoated-1-fused-silica-window/50758/"},
]

# ---- LightMachinery off-the-shelf fused-silica solid etalons ----
# Source: "fused_silica_solid_etalons_off_the_shelf.xlsx" (Dec 2026), stored as
# core/data/fused_silica_etalons.csv (LightMachinery catalogue, distributed by AMS
# Technologies).  Solid fused-silica plates with coated faces: the plate thickness
# is the cavity length and the coating band sets the usable laser wavelengths.
# The equivalent face reflectivity follows from the typical finesse.
FS_ETALON_CSV = _DATA / "fused_silica_etalons.csv"


def _load_fs_etalons() -> list[dict]:
    out = []
    with open(FS_ETALON_CSV, newline="", encoding="utf-8") as f:
        for r in _csv.DictReader(f):
            th = float(r["thickness_mm"])
            od = _num(str(r["outer_diameter_mm"]).split()[0]) or 25.4
            fin = _num(r["finesse_typical"])
            out.append(dict(
                company="LightMachinery", distributor=r["distributor"], model=r["part_number"],
                series=r["series"], material="Fused Silica", kind="etalon",
                substrate=r["material"], coating=r["coating_type"],
                band_min_nm=float(r["wavelength_min_nm"]), band_max_nm=float(r["wavelength_max_nm"]),
                filter_thickness_mm=th, cavity_length_um=th * 1000.0,
                thickness_tol=r["thickness_tolerance"],
                fsr_cm1=_num(r["fsr_cm^-1"]), fsr_ghz=_num(r["fsr_GHz_derived"]),
                finesse_min=_num(r["finesse_min"]), finesse=fin,
                R=finesse_to_R(fin) if fin else None, fwhm_ghz=_num(r["fwhm_GHz_derived"]),
                diameter_mm=od, radius_um=od / 2.0 * 1000.0,
                clear_aperture_mm=_num(r["clear_aperture_mm"]),
                peak_T=r["peak_transmission"], flatness=r["surface_figure"],
                surface_quality=r["surface_quality"], parallelism=r["thickness_uniformity"],
                test_report=r["test_report"], price_usd=_num(r["price_USD_list"]),
                availability=r["availability"], url=r["source_url"].split(" ; ")[0],
                urls=r["source_url"], notes=r["notes"],
            ))
    return out


LIGHTMACHINERY_FS_PRODUCTS = _load_fs_etalons()

ALL_BPF_PRODUCTS = (ALLUXA_PRODUCTS + ANDOVER_PRODUCTS + NEWPORT_PRODUCTS
                    + EDMUND_FS_PRODUCTS + LIGHTMACHINERY_FS_PRODUCTS)

# --- Derived discrete slider value sets ---
def _su(it):
    return sorted(set(round(v, 1) for v in it))

ALL_RADII_UM        = _su(p["radius_um"]        for p in ALL_BPF_PRODUCTS)
ALL_CAVITY_UM       = _su(p["cavity_length_um"] for p in ALL_BPF_PRODUCTS)
# The material dropdown: the two glasses and every effective-index composite.
ALL_BPF_MATERIALS   = list(TEMP_MATERIALS.keys())


def product_material_ok(prod: dict, material: str) -> bool:
    """True if a catalogue product is made of the given cavity material (exact match)."""
    return prod["material"] == material

# =============================================================================
#  Laser discrete slider values  (from verified catalogue ranges, Laser.md)
# =============================================================================
LASER_WAVELENGTHS_NM   = sorted([375, 405, 440, 488, 520, 532, 543, 633, 635,
                                  650, 660, 670, 785, 808, 850, 980, 1064, 1310, 1550])
FRINGE_VISIBILITY_VALS = [0.30, 0.50, 0.65, 0.70, 0.80, 0.85, 0.90, 0.95]
RECEIVED_POWER_UW      = [1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0, 500.0, 1000.0]
LASER_LINEWIDTH_PM     = [0.001, 0.01, 0.1, 1.0, 5.0, 10.0, 100.0, 1000.0]
TIA_GAIN_KOHM          = [1.0, 5.0, 10.0, 50.0, 100.0, 500.0, 1000.0]

# =============================================================================
#  Selected laser products (key products from Laser.md)
# =============================================================================
LASER_PRODUCTS = [
    # Thorlabs
    {"manufacturer":"Thorlabs","model":"HeNe RP008","wavelength_nm":633,"power_mw":0.8,
     "type":"HeNe","fiber":"Free-space","linewidth_pm":1.0,
     "url":"https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=1037"},
    {"manufacturer":"Thorlabs","model":"HeNe RP170","wavelength_nm":633,"power_mw":17.0,
     "type":"HeNe","fiber":"Free-space","linewidth_pm":1.0,
     "url":"https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=1037"},
    {"manufacturer":"Thorlabs","model":"LPS-635-FC","wavelength_nm":635,"power_mw":2.5,
     "type":"FP diode","fiber":"SM fiber","linewidth_pm":500.0,
     "url":"https://www.thorlabs.com/thorproduct.cfm?partnumber=LPS-635-FC"},
    {"manufacturer":"Thorlabs","model":"LPS-785-FC","wavelength_nm":785,"power_mw":6.25,
     "type":"FP diode","fiber":"SM fiber","linewidth_pm":300.0,
     "url":"https://www.thorlabs.com/thorproduct.cfm?partnumber=LPS-785-FC"},
    {"manufacturer":"Thorlabs","model":"LPS-1310-FC","wavelength_nm":1310,"power_mw":2.5,
     "type":"FP diode","fiber":"SM fiber","linewidth_pm":500.0,
     "url":"https://www.thorlabs.com/"},
    {"manufacturer":"Thorlabs","model":"LPS-1550-FC","wavelength_nm":1550,"power_mw":1.5,
     "type":"FP diode","fiber":"SM fiber","linewidth_pm":500.0,
     "url":"https://www.thorlabs.com/"},
    {"manufacturer":"Thorlabs","model":"ML725B11F (DFB 1310)","wavelength_nm":1310,"power_mw":10.0,
     "type":"DFB","fiber":"Pigtailed","linewidth_pm":0.01,
     "url":"https://www.thorlabs.com/"},
    {"manufacturer":"Thorlabs","model":"CPS532 DPSS","wavelength_nm":532,"power_mw":4.5,
     "type":"DPSS","fiber":"Free-space (collimated)","linewidth_pm":0.5,
     "url":"https://www.thorlabs.com/thorproduct.cfm?partnumber=CPS532"},
    {"manufacturer":"Thorlabs","model":"CPS405","wavelength_nm":405,"power_mw":4.5,
     "type":"Diode (collimated)","fiber":"Free-space (collimated)","linewidth_pm":300.0,
     "url":"https://www.thorlabs.com/thorproduct.cfm?partnumber=CPS405"},
    # Coherent
    {"manufacturer":"Coherent","model":"FBPM-488-025","wavelength_nm":488,"power_mw":25.0,
     "type":"FP diode","fiber":"PM fiber","linewidth_pm":300.0,
     "url":"https://www.coherent.com/lasers/cw-solid-state/fiber-coupled-diode-lasers"},
    {"manufacturer":"Coherent","model":"FRPM-638-030","wavelength_nm":638,"power_mw":30.0,
     "type":"FP diode","fiber":"PM fiber","linewidth_pm":300.0,
     "url":"https://www.coherent.com/lasers/cw-solid-state/fiber-coupled-diode-lasers"},
    {"manufacturer":"Coherent","model":"FRSM-660-030","wavelength_nm":660,"power_mw":30.0,
     "type":"FP diode","fiber":"SM fiber","linewidth_pm":300.0,
     "url":"https://www.coherent.com/lasers/cw-solid-state/fiber-coupled-diode-lasers"},
    # CNI
    {"manufacturer":"CNI","model":"MDL-III 532 nm","wavelength_nm":532,"power_mw":50.0,
     "type":"DPSS","fiber":"SM fiber","linewidth_pm":1.0,
     "url":"https://www.cnioptics.com/laser/"},
    {"manufacturer":"CNI","model":"MDL-III 633 nm","wavelength_nm":633,"power_mw":30.0,
     "type":"FP diode","fiber":"SM fiber","linewidth_pm":300.0,
     "url":"https://www.cnioptics.com/laser/"},
    {"manufacturer":"CNI","model":"MDL-III 785 nm","wavelength_nm":785,"power_mw":50.0,
     "type":"FP diode","fiber":"SM fiber","linewidth_pm":300.0,
     "url":"https://www.cnioptics.com/laser/"},
    {"manufacturer":"CNI","model":"MDL-III 1064 nm","wavelength_nm":1064,"power_mw":10.0,
     "type":"DPSS","fiber":"SM fiber","linewidth_pm":1.0,
     "url":"https://www.cnioptics.com/laser/"},
    # Agiltron
    {"manufacturer":"Agiltron","model":"DFBD-1310","wavelength_nm":1310,"power_mw":10.0,
     "type":"DFB","fiber":"SM/PM, FC/APC","linewidth_pm":0.01,
     "url":"https://agiltron.com/product/1310-1550nm-fiber-coupled-dfb-laser/"},
    {"manufacturer":"Agiltron","model":"DFBD-1550","wavelength_nm":1550,"power_mw":10.0,
     "type":"DFB","fiber":"SM/PM, FC/APC","linewidth_pm":0.01,
     "url":"https://agiltron.com/product/1310-1550nm-fiber-coupled-dfb-laser/"},
    # Roithner
    {"manufacturer":"Roithner","model":"SPL633-30-4","wavelength_nm":633,"power_mw":30.0,
     "type":"FP diode","fiber":"SM fiber","linewidth_pm":500.0,
     "url":"https://www.roithner-laser.com/"},
    {"manufacturer":"Roithner","model":"RLTMSL-532 SLM","wavelength_nm":532,"power_mw":100.0,
     "type":"DPSS SLM","fiber":"Free-space","linewidth_pm":0.1,
     "url":"https://www.roithner-laser.com/"},
    # Frankfurt Laser Company
    {"manufacturer":"Frankfurt Laser","model":"FWSP-405-015","wavelength_nm":405,"power_mw":15.0,
     "type":"Diode","fiber":"SM (coaxial)","linewidth_pm":300.0,
     "url":"https://frlaserco.com/Products/Laser-Diodes"},
    {"manufacturer":"Frankfurt Laser","model":"FPYL-532-50 DPSS","wavelength_nm":532,"power_mw":50.0,
     "type":"DPSS","fiber":"SM fiber (FC)","linewidth_pm":1.0,
     "url":"https://frlaserco.com/Products/DPSS-Lasers"},
]

# =============================================================================
#  Viewing lenses: plano-convex singlets, EFL 100-500 mm
#  (Thorlabs, Edmund Optics, Newport, OptoSigma catalogues, collected Dec 2026;
#  source sheet "Plano-Convex Lenses 100-500 mm.xlsx", stored as CSV)
# =============================================================================
LENS_CSV = _DATA / "lenses_plano_convex.csv"


def _load_lenses() -> list[dict]:
    out = []
    with open(LENS_CSV, newline="", encoding="utf-8") as f:
        for r in _csv.DictReader(f):
            out.append({
                "vendor": r["Vendor"], "part": r["Part #"], "type": r["Lens type"],
                "diameter_mm": _num(r["Diameter (mm)"]), "efl_mm": _num(r["EFL (mm)"]),
                "coating": r["AR coating / design wavelength"],
                "coat_min_nm": _num(r["Coating min (nm)"]), "coat_max_nm": _num(r["Coating max (nm)"]),
                "price": _num(r["Price"]), "currency": r["Currency"],
                "bfl_mm": _num(r["BFL (mm)"]), "material": r["Material"],
                "na": _num(r["NA"]), "availability": r["Availability"],
                "family": r["Product family"], "description": r["Description"],
                "url": r["Product page"],
            })
    return out


LENS_PRODUCTS = _load_lenses()

# Nominal focal lengths offered for the viewing lens (vendor EFLs such as 100.12,
# 100.3 or 101.6 mm are grouped with the nearest nominal value within 2 %).
LENS_EFL_TOL = 0.02


def _nominal_efls(vals) -> list[float]:
    out: list[float] = []
    for v in sorted(vals):
        if not out or (v - out[-1]) / out[-1] > LENS_EFL_TOL:
            out.append(float(round(v)))
    return out


LENS_EFLS_MM = _nominal_efls(p["efl_mm"] for p in LENS_PRODUCTS if p["efl_mm"])


# Laser-line (V-coat) parts are designed for discrete lines, e.g. "532 / 1064 nm";
# they are accepted when the laser is within 1 % of one of those lines.
LASER_LINE_TOL = 0.01


def lens_covers(p: dict, wavelength_nm: float) -> bool:
    lo, hi = p["coat_min_nm"], p["coat_max_nm"]
    if lo is None or hi is None:
        return False
    if "laser line" in p["coating"].lower():
        import re
        lines = [float(v) for v in re.findall(r"\d+(?:\.\d+)?", p["coating"].split("nm")[0])]
        return any(abs(wavelength_nm - l) / l <= LASER_LINE_TOL for l in lines)
    return lo <= wavelength_nm <= hi


def matching_lens_products(wavelength_nm: float, efl_mm: float | None = None) -> list[dict]:
    """Lenses whose AR-coating band (or laser-line design wavelength) covers the laser wavelength.

    If efl_mm is given, only lenses whose focal length is within 2 % of it are kept.
    """
    out = []
    for p in LENS_PRODUCTS:
        if not lens_covers(p, wavelength_nm):
            continue
        if efl_mm and abs(p["efl_mm"] - efl_mm) / efl_mm > LENS_EFL_TOL:
            continue
        out.append(p)
    return out


# =============================================================================
#  Custom fabrication companies (shown when Custom mode is active)
# =============================================================================
CUSTOM_FPI_COMPANIES = {
    "LightMachinery": {
        "url": "https://lightmachinery.com/",
        "summary": (
            "LightMachinery (Ottawa, Canada) specialises in precision optical fabrication, including "
            "custom Fabry\u2013P\u00e9rot etalons and bandpass interference filters. Their capabilities include: "
            "custom cavity lengths from mm-scale down to tens of \u00b5m using ultra-precision grinding and polishing; "
            "substrate materials: fused silica, BK7, ZnSe, CaF\u2082, and others; "
            "partial-reflector coatings from 0.1\u2013>99.9% R by IBS or ion-beam assisted deposition; "
            "surface flatness <\u03bb/20 and parallelism <0.5 arcsec; "
            "custom apertures 5\u2013100 mm; and coated assemblies for free-space or fibre-coupled FPI sensors."
        ),
    },
    "LAYERTEC": {
        "url": "https://www.layertec.de/",
        "summary": (
            "LAYERTEC GmbH (Mellingen, Germany) is a specialist optical coating and precision optics company. "
            "FPI-related capabilities include: "
            "hard ion-beam-sputtered (IBS) multilayer coatings for high-precision etalons; "
            "substrate choices: fused silica, BK7, Borofloat, sapphire, and customer-supplied blanks; "
            "cavity spacer thickness: nm-scale (thin-film FPI) to mm-scale solid etalons; "
            "centre-wavelength tolerances down to \u00b10.1 nm; "
            "FWHM from <0.1 nm (narrow-band etalon) to broadband designs; "
            "anti-reflection, partial-reflector, high-reflector and dichroic coatings; "
            "supply to research institutions, OEM integrators, and defence applications worldwide."
        ),
    },
}


# =============================================================================
#  Market-matching helpers: rank the catalogue by closeness to the synthesized design
# =============================================================================
def wavelength_gap_nm(prod: dict, wavelength_nm: float) -> float:
    """0 if the product works at the laser wavelength, else the distance [nm] to its usable band."""
    if prod.get("broadband"):
        return 0.0
    if prod.get("kind") == "etalon":
        lo, hi = prod["band_min_nm"], prod["band_max_nm"]
        return max(0.0, lo - wavelength_nm, wavelength_nm - hi)
    half = prod.get("fwhm_nm", 10.0) / 2.0 + prod.get("cwl_tol_nm", 0.0)
    return max(0.0, abs(prod.get("cwl_nm", 0.0) - wavelength_nm) - half)


def _log_dev(a: float, b: float) -> float:
    return abs(_math.log(max(a, 1e-12) / max(b, 1e-12)))


def ranked_fpi_products(material: str, radius_um: float, cavity_um: float,
                        wavelength_nm: float, top: int = 5) -> list[dict]:
    """Catalogue FPI/BPF products of exactly this cavity material, closest first.

    Score = |ln(L/L0)| + |ln(r/r0)| + 10*gap/lambda, where gap is the distance from
    the laser line to the product's usable band (0 when it transmits the laser).
    Products that work at the laser wavelength always come first.
    Each returned dict is a copy with match details: d_cavity_pct, d_radius_pct,
    gap_nm, transmits, score.
    """
    out = []
    for p in ALL_BPF_PRODUCTS:
        if not product_material_ok(p, material):
            continue
        gap = wavelength_gap_nm(p, wavelength_nm)
        score = (_log_dev(p["cavity_length_um"], cavity_um) + _log_dev(p["radius_um"], radius_um)
                 + 10.0 * gap / max(wavelength_nm, 1.0))
        out.append(dict(p, d_cavity_pct=100.0 * (p["cavity_length_um"] / cavity_um - 1.0),
                        d_radius_pct=100.0 * (p["radius_um"] / radius_um - 1.0),
                        gap_nm=gap, transmits=gap == 0.0, score=score))
    out.sort(key=lambda q: (not q["transmits"], round(q["score"], 9),
                            q["price_usd"] if q.get("price_usd") else 1e9))
    return out[:top] if top else out


def matching_bpf_products(material: str, radius_um: float, cavity_um: float,
                          wavelength_nm: float, tol_nm: float = 100.0) -> list[dict]:
    """Backwards-compatible wrapper: every product of this material, closest first."""
    return ranked_fpi_products(material, radius_um, cavity_um, wavelength_nm, top=0)


def ranked_laser_products(wavelength_nm: float, linewidth_pm: float | None = None,
                          top: int = 5, tol_nm: float = 30.0) -> list[dict]:
    """Lasers within tol_nm of the wavelength, closest wavelength first, then the
    linewidth nearest the synthesized one (log scale)."""
    out = []
    for p in LASER_PRODUCTS:
        d = abs(p["wavelength_nm"] - wavelength_nm)
        if d > tol_nm:
            continue
        lw = _log_dev(p["linewidth_pm"], linewidth_pm) if linewidth_pm else 0.0
        out.append(dict(p, d_lambda_nm=d, d_linewidth=lw))
    out.sort(key=lambda q: (q["d_lambda_nm"], q["d_linewidth"]))
    return out[:top] if top else out


def matching_laser_products(wavelength_nm: float, tol_nm: float = 30.0) -> list[dict]:
    """Return laser products matching the selected wavelength within tolerance."""
    return ranked_laser_products(wavelength_nm, None, top=0, tol_nm=tol_nm)


def ranked_lens_products(wavelength_nm: float, efl_mm: float, aperture_mm: float,
                         top: int = 5) -> list[dict]:
    """Viewing lenses whose coating covers the laser, ranked by closeness of the
    focal length to the synthesized one; lenses narrower than the FPI aperture
    (which would clip the beam) are ranked after those that are wide enough, and
    among equals the diameter nearest the aperture, then the lower price, wins."""
    out = []
    for p in matching_lens_products(wavelength_nm):
        if not p["efl_mm"] or not p["diameter_mm"]:
            continue
        clips = p["diameter_mm"] < aperture_mm
        out.append(dict(p, d_efl_pct=100.0 * (p["efl_mm"] / efl_mm - 1.0), clips=clips,
                        score=_log_dev(p["efl_mm"], efl_mm)))
    out.sort(key=lambda q: (round(q["score"], 3), q["clips"], _log_dev(q["diameter_mm"], aperture_mm),
                            q["price"] if q["price"] is not None else 1e9))
    return out[:top] if top else out


# =============================================================================
#  Material-specific discrete slider value sets  (units: mm)
# =============================================================================

def _mm(um: float) -> float:
    """um -> mm, kept to 6 significant digits (thin-film spacers are ~1e-4 mm)."""
    return float(f"{um / 1000.0:.6g}")


def material_radii_mm(material: str) -> list[float]:
    """Sorted list of unique aperture radii [mm] available for a given material."""
    out = sorted(set(
        _mm(p["radius_um"])
        for p in ALL_BPF_PRODUCTS
        if product_material_ok(p, material)
    ))
    return out if out else [6.25, 10.1, 12.5, 25.0]   # fallback


def material_products(material: str, radius_mm: float | None = None,
                      lam_nm: float | None = None) -> list[dict]:
    """Catalogue products of a material (and radius).  For the thin-film composites, whose
    cavity is the filter's own spacer, only the filters that transmit the laser are kept
    (all of the group if none does)."""
    prods = [p for p in ALL_BPF_PRODUCTS
             if product_material_ok(p, material)
             and (radius_mm is None or abs(p["radius_um"] / 1000.0 - radius_mm) < 0.5)]
    if lam_nm and is_spacer_composite(material):
        ok = [p for p in prods if bpf_transmits(p, lam_nm)]
        prods = ok or prods
    return prods


def material_cavities_mm(material: str, radius_mm: float | None = None,
                         lam_nm: float | None = None) -> list[float]:
    """Sorted list of unique cavity lengths [mm] available for a material (and optionally radius)."""
    out = sorted(set(_mm(p["cavity_length_um"]) for p in material_products(material, radius_mm, lam_nm)))
    return out if out else [2.0, 3.3, 5.0, 5.4, 5.9, 6.4, 6.9, 7.9]   # fallback


def cavity_label(material: str, cavity_mm: float, lam_nm: float | None = None) -> str:
    """Slider label: mm for plates, nm plus the filter model for thin-film spacers."""
    if is_spacer_composite(material):
        prod = spacer_product_for(material, lam_nm or 600.0, cavity_mm * 1000.0)
        name = (prod["model"].rsplit("-", 1)[0] if prod and prod["company"] == "Andover"
                else prod["model"] if prod else "")
        return f"{cavity_mm * 1e6:.1f} nm" + (f" ({name})" if name else "")
    return f"{cavity_mm:g} mm"


def structural_thickness_mm(material: str, cavity_mm: float, lam_nm: float | None = None) -> float:
    """Thickness used for the diaphragm resonance: the plate itself, or for a thin-film
    filter the whole laminated part (0.25 / 0.30 in.)."""
    if is_spacer_composite(material):
        prod = spacer_product_for(material, lam_nm or 600.0, cavity_mm * 1000.0)
        if prod:
            return prod["filter_thickness_mm"]
    return float(cavity_mm)


# All built-in materials (kept for backwards compatibility)
ALL_TEMP_MATERIAL_KEYS = list(TEMP_MATERIALS.keys())
