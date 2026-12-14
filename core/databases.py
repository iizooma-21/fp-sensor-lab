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


# Newport standard BPF: centre-wavelength shift 0.01-0.02 nm/degC -> 0.015 used.
BPF_SHIFT_NM_PER_C = 0.015

TEMP_MATERIALS = {
    "Fused Silica": {
        "label": "Fused silica",
        "n_1550": 1.44402, "dn_dT": 8.3e-6, "alpha": 0.55e-6, "R_1550": 0.0330,
        "E": 73.0, "nu": 0.17, "rho": 2201.0,
        "dndT_range": (8.16e-6, 8.53e-6),
        "note": "n from the Malitson Sellmeier equation (any \u03bb); dn/dT = 8.3\u00d710\u207b\u2076 /\u00b0C "
                "(measured 8.16\u20138.53\u00d710\u207b\u2076 at 1550 nm, Rego 2023); "
                "\u03b1 = 0.55\u00d710\u207b\u2076 /\u00b0C (Corning HPFS 7980); R = Fresnel, uncoated faces.",
        "basis": "Measured literature values",
    },
    "Borofloat 33": {
        "label": "Borofloat 33",
        "n_1550": 1.45695, "dn_dT": 3.0e-6, "alpha": 3.25e-6, "R_1550": 0.0346,
        "E": 64.0, "nu": 0.20, "rho": 2230.0,
        "dndT_range": (1.0e-6, 5.0e-6),
        "note": "n: SCHOTT 1.47133 at 589.3 nm with silica-shaped dispersion; dn/dT = 3.0\u00d710\u207b\u2076 /\u00b0C "
                "is an ESTIMATE (SCHOTT publishes none); \u03b1 = 3.25\u00d710\u207b\u2076 /\u00b0C (SCHOTT, 20\u2013300 \u00b0C); "
                "R = Fresnel, uncoated faces.",
        "basis": "SCHOTT datasheet + one estimate",
    },
    "Composite n_eff=1.45": {
        "label": "Composite n_eff=1.45 (Newport BPF)",
        "n_1550": 1.45, "dn_dT": 1.40e-5, "alpha": 0.0, "R_1550": 0.90,
        "E": 70.0, "nu": 0.20, "rho": 2200.0,
        "dndT_range": None,
        "note": "Thin-film bandpass filter, low-index spacer. Temperature shift 0.015 nm/\u00b0C (middle of Newport's "
                "0.01\u20130.02 nm/\u00b0C) applied as an effective dn/dT = n_eff\u00b7k/\u03bb that already includes "
                "expansion (\u03b1 = 0). R = 0.90 assumed for the dielectric mirror stacks.",
        "basis": "Newport temperature-shift specification",
    },
    "Composite n_eff=2.05": {
        "label": "Composite n_eff=2.05 (Newport BPF)",
        "n_1550": 2.05, "dn_dT": 1.98e-5, "alpha": 0.0, "R_1550": 0.90,
        "E": 70.0, "nu": 0.25, "rho": 2500.0,
        "dndT_range": None,
        "note": "Thin-film bandpass filter, high-index spacer. Temperature shift 0.015 nm/\u00b0C (middle of Newport's "
                "0.01\u20130.02 nm/\u00b0C) applied as an effective dn/dT = n_eff\u00b7k/\u03bb that already includes "
                "expansion (\u03b1 = 0). R = 0.90 assumed for the dielectric mirror stacks.",
        "basis": "Newport temperature-shift specification",
    },
}


def material_optics(material: str, lam_nm: float) -> dict:
    """Optical values of a built-in cavity material at the laser wavelength.

    Returns n, dn_dT [1/K], alpha [1/K], R and the mechanical E, nu, rho.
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
    return dict(n=n, dn_dT=dndT, alpha=alpha, R=R, E=m["E"], nu=m["nu"], rho=m["rho"])


def sensitivity_range_pm(material: str, lam_nm: float):
    """Plausible sensitivity band [pm/degC] from the uncertainty of the inputs."""
    m = TEMP_MATERIALS[material]
    if m["dndT_range"] is None:                       # Newport 0.01-0.02 nm/degC
        return (10.0, 20.0)
    o = material_optics(material, lam_nm)
    return tuple(lam_nm * 1e3 * (d / o["n"] + o["alpha"]) for d in m["dndT_range"])


def material_label(material: str) -> str:
    return TEMP_MATERIALS.get(material, {}).get("label", material)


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

# ---- Andover ----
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

ANDOVER_PRODUCTS = []
for _diam_str, _radius_um in [("12.5", 6250.0), ("25", 12500.0), ("50", 25000.0)]:
    for _no, _line, _cwl, _fwhm, _minT, _n, _thick, _pfx in _AND_SPECS:
        _mat = f"Composite n_eff={_n:.2f}"
        ANDOVER_PRODUCTS.append(dict(
            company="Andover", model=f"{_pfx}-{_diam_str}", spectral_line=_line,
            cwl_nm=_cwl, fwhm_nm=_fwhm, min_T_pct=_minT,
            material=_mat, n_eff=_n,
            filter_thickness_mm=_thick, cavity_length_um=_thick * 1000.0,
            diameter_mm=float(_diam_str), radius_um=_radius_um,
            blocking="UV\u2013FIR", price_usd=None,
            url="https://www.andovercorp.com/products/bandpass-filters/",
        ))

# ---- Newport ----
_NP10 = [(310,2,11,2),(320,2,12,2),(330,2,11,2),(340,2,12,2),(350,2,11,2),(360,2,11,2),
         (370,2,12,2),(380,2,12,2),(390,2,12,2),(400,2,10,2),(410,2,10,2),(420,2,10,2),
         (430,2,10,2),(440,2,10,2),(450,2,10,2),(460,2,10,2),(470,2,10,2),(480,2,10,2),
         (490,2,10,2),(500,2,10,2),(510,2,10,2),(520,2,10,2),(530,2,10,2),(540,2,10,2),
         (550,2,10,2),(560,2,10,2),(570,2,10,2),(580,2,10,2),(590,2,10,2),(600,2,10,2),
         (610,2,10,2),(620,2,10,2),(630,2,10,2),(640,2,10,2),(650,2,10,2),(660,2,11,2),
         (670,2,11,2),(680,2,11,2),(690,2,11,2),(700,2,12,2),(750,2,13,2),(800,2,12,2),
         (850,2,13,2),(900,2,10,2)]
_NP25 = [(400,3.5,25,3.5),(450,3.5,25,3.5),(500,3.5,25,3.5),(550,3.5,25,3.5),
         (600,3.5,25,3.5),(650,3.5,25,3.5),(700,3.5,25,3.5),(750,3.5,25,3.5)]
_NP70 = [(400,10,70,30),(450,10,70,30),(500,10,70,30),(550,10,70,30),
         (600,10,70,30),(650,10,70,30),(700,10,70,30),(750,10,70,30)]

# Newport does not publish n_eff for the 10BPF series, so these filters are offered
# under both composite materials (the composite model is built on Newport's
# 0.01-0.02 nm/degC temperature-shift specification).
NEWPORT_BPF_MATERIAL = "Composite (Newport, n_eff not published)"
NEWPORT_PRODUCTS = []
for _ser, _specs in [("10BPF10", _NP10), ("10BPF25", _NP25), ("10BPF70", _NP70)]:
    for _cwl, _ctol, _fwhm, _ftol in _specs:
        NEWPORT_PRODUCTS.append(dict(
            company="Newport", series=_ser, model=f"{_ser}-{_cwl}",
            cwl_nm=_cwl, cwl_tol_nm=_ctol, fwhm_nm=_fwhm, fwhm_tol_nm=_ftol,
            material=NEWPORT_BPF_MATERIAL, diameter_mm=25.4, clear_aperture_mm=20.2,
            radius_um=10100.0, cavity_length_um=5000.0,
            op_temp_range="\u221250 to +100 \u00b0C", cwl_temp_shift="0.01\u20130.02 nm/\u00b0C",
            blocking="<0.01% (OD4)", price_usd=None,
            url=f"https://www.newport.com/p/{_ser}-{_cwl}",
        ))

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

ALL_BPF_PRODUCTS = ALLUXA_PRODUCTS + ANDOVER_PRODUCTS + NEWPORT_PRODUCTS + EDMUND_FS_PRODUCTS

# --- Derived discrete slider value sets ---
def _su(it):
    return sorted(set(round(v, 1) for v in it))

ALL_RADII_UM        = _su(p["radius_um"]        for p in ALL_BPF_PRODUCTS)
ALL_CAVITY_UM       = _su(p["cavity_length_um"] for p in ALL_BPF_PRODUCTS)
# The material dropdown offers exactly the four specified cavity materials.
ALL_BPF_MATERIALS   = list(TEMP_MATERIALS.keys())


def product_material_ok(prod: dict, material: str) -> bool:
    """True if a catalogue product is made of / modelled by the given material."""
    if prod["material"] == material:
        return True
    return prod["material"] == NEWPORT_BPF_MATERIAL and material.startswith("Composite")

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
import csv as _csv
from pathlib import Path as _Path

LENS_CSV = _Path(__file__).with_name("data") / "lenses_plano_convex.csv"


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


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
#  Market-matching helpers
# =============================================================================
def matching_bpf_products(material: str, radius_um: float, cavity_um: float,
                           wavelength_nm: float, tol_nm: float = 100.0) -> list[dict]:
    """Return BPF products matching the given parameters (approximate matching)."""
    out = []
    for p in ALL_BPF_PRODUCTS:
        mat_ok = (material == CUSTOM_MATERIAL_KEY) or product_material_ok(p, material)
        rad_ok = abs(p["radius_um"] - radius_um) / max(radius_um, 1) < 0.5   # within 50%
        # an uncoated window has no passband: it works at every laser wavelength
        wl_ok = p.get("broadband", False) or abs(p.get("cwl_nm", 0) - wavelength_nm) <= tol_nm
        if mat_ok and rad_ok and wl_ok:
            out.append(p)
    return out


def matching_laser_products(wavelength_nm: float, tol_nm: float = 30.0) -> list[dict]:
    """Return laser products matching the selected wavelength within tolerance."""
    return [p for p in LASER_PRODUCTS if abs(p["wavelength_nm"] - wavelength_nm) <= tol_nm]


# =============================================================================
#  Material-specific discrete slider value sets  (units: mm)
# =============================================================================

def material_radii_mm(material: str) -> list[float]:
    """Sorted list of unique aperture radii [mm] available for a given material."""
    out = sorted(set(
        round(p["radius_um"] / 1000.0, 3)
        for p in ALL_BPF_PRODUCTS
        if product_material_ok(p, material)
    ))
    return out if out else [6.25, 10.1, 12.5, 25.0]   # fallback


def material_cavities_mm(material: str, radius_mm: float | None = None) -> list[float]:
    """Sorted list of unique cavity lengths [mm] available for a material (and optionally radius)."""
    out = sorted(set(
        round(p["cavity_length_um"] / 1000.0, 3)
        for p in ALL_BPF_PRODUCTS
        if product_material_ok(p, material)
        and (radius_mm is None
             or abs(p["radius_um"] / 1000.0 - radius_mm) < 0.5)
    ))
    return out if out else [2.0, 3.3, 5.0, 5.4, 5.9, 6.4, 6.9, 7.9]   # fallback


# All built-in materials (kept for backwards compatibility)
ALL_TEMP_MATERIAL_KEYS = list(TEMP_MATERIALS.keys())
