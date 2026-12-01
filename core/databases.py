"""Product databases for the FPI Temperature Sensor Synthesis App.

Databases compiled from verified sources:
  - Alluxa single-band BPF catalogue (Nov 2026)
  - Andover Standard BPF Type 2 catalogue (2019)
  - Newport standard bandpass filter catalogue
  - Fixed-wavelength laser market catalogue (Thorlabs, Coherent, CNI, Agiltron, Roithner, FLC)
  - FPI optical viewing screen catalogue (Thorlabs, Edmund Optics, OptoSigma, Knight Optical)
"""
from __future__ import annotations

# =============================================================================
#  Material properties for temperature sensing
#  Keys: n, dn_dT [1/K], alpha [1/K], E [GPa], nu, rho [kg/m³], note
# =============================================================================
TEMP_MATERIALS: dict[str, dict] = {
    "Fused Silica": {
        "n": 1.457, "dn_dT": 1.1e-5, "alpha": 0.55e-6,
        "E": 73.0, "nu": 0.17, "rho": 2200.0,
        "note": "Ultra-low thermal expansion optical glass. UV-transparent; substrate for Alluxa 310 nm filter.",
    },
    "Borofloat 33": {
        "n": 1.472, "dn_dT": 2.0e-6, "alpha": 3.25e-6,
        "E": 64.0, "nu": 0.20, "rho": 2230.0,
        "note": "Schott Borofloat 33 borosilicate glass. Standard substrate for Alluxa visible/NIR BPFs.",
    },
    "BK7": {
        "n": 1.517, "dn_dT": 2.2e-6, "alpha": 7.1e-6,
        "E": 82.0, "nu": 0.21, "rho": 2510.0,
        "note": "Standard borosilicate crown glass. Used in OptoSigma ground-glass diffusers.",
    },
    "Silicon": {
        "n": 3.476, "dn_dT": 1.86e-4, "alpha": 2.6e-6,
        "E": 169.0, "nu": 0.28, "rho": 2330.0,
        "note": "Monocrystalline silicon. Very high thermo-optic coefficient — highest temperature sensitivity.",
    },
    "Silicon Nitride": {
        "n": 2.00, "dn_dT": 2.4e-5, "alpha": 3.3e-6,
        "E": 250.0, "nu": 0.23, "rho": 3100.0,
        "note": "LPCVD Si₃N₄. Low-loss waveguide material, moderately high thermo-optic coefficient.",
    },
    "Composite n_eff=1.45": {
        "n": 1.45, "dn_dT": 5.0e-6, "alpha": 3.0e-6,
        "E": 70.0, "nu": 0.20, "rho": 2200.0,
        "note": "Andover Type-2 filter stack with effective index n*=1.45 (low-index multilayer composite).",
    },
    "Composite n_eff=2.05": {
        "n": 2.05, "dn_dT": 8.0e-6, "alpha": 3.5e-6,
        "E": 70.0, "nu": 0.25, "rho": 2500.0,
        "note": "Andover Type-2 filter stack with effective index n*=2.05 (high-index multilayer composite).",
    },
    "Newport Soft Coating": {
        "n": 1.50, "dn_dT": 3.0e-6, "alpha": 5.0e-6,
        "E": 70.0, "nu": 0.20, "rho": 2300.0,
        "note": "Scribed and laminated soft-coating construction (Newport 10BPF series). "
                "CWL temperature shift 0.01–0.02 nm/°C reported.",
    },
}

CUSTOM_MATERIAL_KEY = "Custom (enter refractive index)"

# =============================================================================
#  BPF Product Database
# =============================================================================

# ---- Alluxa ----
_A = dict(company="Alluxa", diameter_mm=25.0, radius_um=12500.0,
          blocking="OD4", assembly="Anodized aluminum ring", assembly_thickness_mm=5.0,
          cwl_tol_nm=2, fwhm_nm=10, fwhm_tol_nm=2)

ALLUXA_PRODUCTS: list[dict] = [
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

ANDOVER_PRODUCTS: list[dict] = []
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

NEWPORT_PRODUCTS: list[dict] = []
for _ser, _specs in [("10BPF10", _NP10), ("10BPF25", _NP25), ("10BPF70", _NP70)]:
    for _cwl, _ctol, _fwhm, _ftol in _specs:
        NEWPORT_PRODUCTS.append(dict(
            company="Newport", series=_ser, model=f"{_ser}-{_cwl}",
            cwl_nm=_cwl, cwl_tol_nm=_ctol, fwhm_nm=_fwhm, fwhm_tol_nm=_ftol,
            material="Newport Soft Coating", diameter_mm=25.4, clear_aperture_mm=20.2,
            radius_um=10100.0, cavity_length_um=5000.0,
            op_temp_range="\u221250 to +100 \u00b0C", cwl_temp_shift="0.01\u20130.02 nm/\u00b0C",
            blocking="<0.01% (OD4)", price_usd=None,
            url=f"https://www.newport.com/p/{_ser}-{_cwl}",
        ))

ALL_BPF_PRODUCTS: list[dict] = ALLUXA_PRODUCTS + ANDOVER_PRODUCTS + NEWPORT_PRODUCTS

# --- Derived discrete slider value sets ---
def _su(it):
    return sorted(set(round(v, 1) for v in it))

ALL_RADII_UM        = _su(p["radius_um"]        for p in ALL_BPF_PRODUCTS)
ALL_CAVITY_UM       = _su(p["cavity_length_um"] for p in ALL_BPF_PRODUCTS)
ALL_BPF_MATERIALS   = sorted(set(p["material"]  for p in ALL_BPF_PRODUCTS))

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
LASER_PRODUCTS: list[dict] = [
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
#  Viewing Screen / Diffuser Products  (from Screen.md)
# =============================================================================
SCREEN_PRODUCTS: list[dict] = [
    # Thorlabs
    {"manufacturer":"Thorlabs","model":"DG10-220","type":"Ground glass diffuser",
     "size":"Ø25.4 mm","material":"N-BK7","thickness_mm":2.0,"grit":"220 grit",
     "wavelength_range_nm":(350,2000),"transmission":">90%",
     "note":"1 in diameter; mounted and unmounted options available.",
     "url":"https://www.thorlabs.com/thorproduct.cfm?partnumber=DG10-220"},
    {"manufacturer":"Thorlabs","model":"DG10-600","type":"Ground glass diffuser",
     "size":"Ø25.4 mm","material":"N-BK7","thickness_mm":2.0,"grit":"600 grit",
     "wavelength_range_nm":(350,2000),"transmission":">90%",
     "note":"Finer grit for better fringe contrast; 1 in diameter.",
     "url":"https://www.thorlabs.com/thorproduct.cfm?partnumber=DG10-600"},
    {"manufacturer":"Thorlabs","model":"DG20-120","type":"Ground glass diffuser",
     "size":"Ø50.8 mm","material":"N-BK7","thickness_mm":2.0,"grit":"120 grit",
     "wavelength_range_nm":(350,2000),"transmission":">90%",
     "note":"2 in diameter; larger active area for broad fringe field.",
     "url":"https://www.thorlabs.com/thorproduct.cfm?partnumber=DG20-120"},
    {"manufacturer":"Thorlabs","model":"DG20-600","type":"Ground glass diffuser",
     "size":"Ø50.8 mm","material":"N-BK7","thickness_mm":2.0,"grit":"600 grit",
     "wavelength_range_nm":(350,2000),"transmission":">90%",
     "note":"2 in diameter; fine grit for high fringe resolution.",
     "url":"https://www.thorlabs.com/thorproduct.cfm?partnumber=DG20-600"},
    {"manufacturer":"Thorlabs","model":"DGK01 (kit)","type":"Ground glass diffuser kit",
     "size":"Five Ø25.4 mm mounted","material":"N-BK7","thickness_mm":2.0,"grit":"120/220/600/1500",
     "wavelength_range_nm":(350,2000),"transmission":">90%",
     "note":"Kit of five SM1-mounted diffusers for grit comparison during prototyping.",
     "url":"https://www.thorlabs.com/thorproduct.cfm?partnumber=DGK01"},
    # Edmund Optics
    {"manufacturer":"Edmund Optics","model":"70-242","type":"White diffusing glass",
     "size":"15×15 mm","material":"White diffusing glass","thickness_mm":1.25,"grit":"bulk diffusing",
     "wavelength_range_nm":(400,700),"transmission":"semi-opaque",
     "note":"Near-Lambertian transmitted light; explicitly listed as viewing screen. Visible band only.",
     "url":"https://www.edmundoptics.com/p/15-x-15mm-white-diffusing-glass/53448/"},
    {"manufacturer":"Edmund Optics","model":"70-243","type":"White diffusing glass",
     "size":"Ø20 mm","material":"White diffusing glass","thickness_mm":1.25,"grit":"bulk diffusing",
     "wavelength_range_nm":(400,700),"transmission":"semi-opaque",
     "note":"Round format viewing screen; visible band only.",
     "url":"https://www.edmundoptics.com/p/20mm-dia-white-diffusing-glass/53449/"},
    {"manufacturer":"Edmund Optics","model":"70-245","type":"White diffusing glass",
     "size":"Ø30 mm","material":"White diffusing glass","thickness_mm":1.25,"grit":"bulk diffusing",
     "wavelength_range_nm":(400,700),"transmission":"semi-opaque",
     "note":"Larger aperture viewing screen; visible band only.",
     "url":"https://www.edmundoptics.com/p/30mm-dia-white-diffusing-glass/53451/"},
    {"manufacturer":"Edmund Optics","model":"TECHSPEC GGD (family)","type":"Ground glass diffuser",
     "size":"5 mm \u2013 250\u00d7250 mm","material":"Float glass / Fused silica","thickness_mm":1.6,"grit":"120/220/600",
     "wavelength_range_nm":(350,2000),"transmission":"not stated",
     "note":"Sandblasted first surface; multiple sizes. Fused silica option available for UV.",
     "url":"https://www.edmundoptics.com/f/ground-glass-diffusers/12287/"},
    # OptoSigma
    {"manufacturer":"OptoSigma","model":"DFB1-30C02-240","type":"Ground glass diffuser",
     "size":"Ø30 mm","material":"BK7","thickness_mm":2.0,"grit":"#240",
     "wavelength_range_nm":(400,2000),"transmission":"not stated",
     "note":"Front sandblasted, rear polished; 90% clear aperture; ~4\u03bb rear flatness.",
     "url":"https://www.optosigma.com/us_en/optics/filters/diffusers/ground-glass-diffusers.html"},
    {"manufacturer":"OptoSigma","model":"DFB1-30C02-800","type":"Ground glass diffuser",
     "size":"Ø30 mm","material":"BK7","thickness_mm":2.0,"grit":"#800",
     "wavelength_range_nm":(400,2000),"transmission":"not stated",
     "note":"Finer grind; reduced diffusion for sharper fringe contrast.",
     "url":"https://www.optosigma.com/us_en/optics/filters/diffusers/ground-glass-diffusers.html"},
    {"manufacturer":"OptoSigma","model":"DFSQ1 (Fused Silica family)","type":"Ground glass diffuser",
     "size":"Ø30 or Ø50 mm","material":"Synthetic Fused Silica","thickness_mm":2.0,"grit":"multiple",
     "wavelength_range_nm":(200,2000),"transmission":"not stated",
     "note":"UV-transparent (200 nm+); preferred when UV laser source is used.",
     "url":"https://www.optosigma.com/us_en/optics/filters/diffusers/ground-glass-diffusers.html"},
    # Knight Optical
    {"manufacturer":"Knight Optical","model":"DGP2500","type":"Ground glass diffuser",
     "size":"Ø25 mm","material":"Borosilicate","thickness_mm":3.3,"grit":"40 \u00b5m finish",
     "wavelength_range_nm":(320,2600),"transmission":"not stated",
     "note":"One side ground, other polished; scatter up to 10\u00b0 (family claim).",
     "url":"https://www.knightoptical.com/stock/windows-and-diffusers/diffusers/ground-glass-diffuser"},
    {"manufacturer":"Knight Optical","model":"DGP5000","type":"Ground glass diffuser",
     "size":"Ø50 mm","material":"Borosilicate","thickness_mm":3.3,"grit":"40 \u00b5m finish",
     "wavelength_range_nm":(320,2600),"transmission":"not stated",
     "note":"Larger broadband format; test fringe contrast before selection.",
     "url":"https://www.knightoptical.com/stock/ground-glass-diffuser-borosilicate-50mmdia-x-3-3mmthk-dgp5000"},
    {"manufacturer":"Knight Optical","model":"DGF5050","type":"Ground glass diffuser",
     "size":"50\u00d750 mm","material":"UV Fused Silica","thickness_mm":2.0,"grit":"40 \u00b5m finish",
     "wavelength_range_nm":(175,2500),"transmission":"not stated",
     "note":"Broadband UV to NIR; recommended for 405 nm and shorter wavelengths.",
     "url":"https://www.knightoptical.com/stock/ground-glass-diffuser-uvfs-50x50x2mmthk-dgf5050"},
]

# =============================================================================
#  Custom fabrication companies (shown when Custom mode is active)
# =============================================================================
CUSTOM_FPI_COMPANIES: dict[str, dict] = {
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
        mat_ok = (material == CUSTOM_MATERIAL_KEY) or (p["material"] == material)
        rad_ok = abs(p["radius_um"] - radius_um) / max(radius_um, 1) < 0.5   # within 50%
        cwl = p.get("cwl_nm", 0)
        wl_ok = abs(cwl - wavelength_nm) <= tol_nm
        if mat_ok and rad_ok and wl_ok:
            out.append(p)
    return out


def matching_laser_products(wavelength_nm: float, tol_nm: float = 30.0) -> list[dict]:
    """Return laser products matching the selected wavelength within tolerance."""
    return [p for p in LASER_PRODUCTS if abs(p["wavelength_nm"] - wavelength_nm) <= tol_nm]


def matching_screen_products(wavelength_nm: float) -> list[dict]:
    """Return screen/diffuser products whose wavelength range covers the selected wavelength."""
    return [p for p in SCREEN_PRODUCTS
            if p["wavelength_range_nm"][0] <= wavelength_nm <= p["wavelength_range_nm"][1]]


# =============================================================================
#  Material-specific discrete slider value sets  (units: mm)
# =============================================================================

def material_radii_mm(material: str) -> list[float]:
    """Sorted list of unique aperture radii [mm] available for a given material."""
    out = sorted(set(
        round(p["radius_um"] / 1000.0, 3)
        for p in ALL_BPF_PRODUCTS
        if p["material"] == material
    ))
    return out if out else [6.25, 10.1, 12.5, 25.0]   # fallback


def material_cavities_mm(material: str, radius_mm: float | None = None) -> list[float]:
    """Sorted list of unique cavity lengths [mm] available for a material (and optionally radius)."""
    out = sorted(set(
        round(p["cavity_length_um"] / 1000.0, 3)
        for p in ALL_BPF_PRODUCTS
        if p["material"] == material
        and (radius_mm is None
             or abs(p["radius_um"] / 1000.0 - radius_mm) < 0.5)
    ))
    return out if out else [2.0, 3.3, 5.0, 5.4, 5.9, 6.4, 6.9, 7.9]   # fallback


# All materials from TEMP_MATERIALS (used in custom mode)
ALL_TEMP_MATERIAL_KEYS: list[str] = sorted(TEMP_MATERIALS.keys())
