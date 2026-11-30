"""Extrinsic Fabry-Perot interferometer (EFPI) — temperature sensing model.

Physics
-------
The cavity optical-path length changes with temperature via two mechanisms:

  1. Thermal expansion of the spacer:
         ΔL = α_L · L₀ · ΔT

  2. Thermo-optic change of the medium:
         Δn = (dn/dT) · ΔT

Net phase change:
         Δφ = (4π / λ) · [n · α_L + dn/dT] · L₀ · ΔT

Interferometric output near quadrature:
         ΔV = K · V · cos(φ_b) · Δφ
            = K · V · cos(φ_b) · (4π L₀ / λ) · (nα + dn/dT) · ΔT

Where:
  K   = 0.9 · P_rx · R_f   (mean detector voltage, mV)
  V   = effective fringe visibility
  φ_b = bias angle from quadrature

Noise sources (identical to EFPI pressure sensor):
  shot noise:    i_sh   = √(2 q I_dc)
  Johnson noise: i_th   = √(4 k_B T_K / R_f)
  RIN noise:     i_rin  = I_dc · 10^(RIN/20)
  σ_V [mV]       = √(i_sh² + i_th² + i_rin²) · √BW · R_f

Diaphragm resonance (structural stability limit):
  f₁ = (10.21 / 2π r²) · √(D / (ρ h)),    D = E h³ / [12(1−ν²)]
"""
from __future__ import annotations

import numpy as np

from .base import Constraint, KB, Param, Q_E, SensorModel, T_REF, kelvin
from .databases import TEMP_MATERIALS, CUSTOM_MATERIAL_KEY

_MKEYS = list(TEMP_MATERIALS.keys())
_ALL_CHOICES = _MKEYS + [CUSTOM_MATERIAL_KEY]


class FabryPerotTemperature(SensorModel):
    """EFPI temperature sensor: thermal-expansion / thermo-optic cavity model."""

    key        = "efpi_temperature"
    title      = "Fabry-Pérot Interferometer — Temperature Sensor"
    family     = "Optical"
    subfamily  = "Fabry-Perot interferometer"
    short      = "FPI cavity; temperature drives cavity OPL via thermal expansion and thermo-optic effect"

    x_name, x_symbol, x_unit = "Temperature", "T", "\u00b0C"
    x_default, x_limits      = (20.0, 120.0), (-50.0, 300.0)
    y_name, y_symbol, y_unit = "Detector voltage change", "dV", "mV"
    s_unit, s_scale           = "mV/\u00b0C", 1.0
    constraint                = Constraint("Diaphragm resonance f\u2081", "kHz", ">=", 1.0)

    problem = (
        "Non-contact temperature measurement in harsh environments — engines, chemical reactors, "
        "biomedical probes — where electronic sensors fail. The interferometric output is sinusoidal; "
        "the linear range is limited to a fraction of one fringe. Sensitivity scales with cavity length "
        "L\u2080 and the thermo-optic / expansion coefficient of the cavity material."
    )
    levers = (
        "Increase cavity length L\u2080 (phase \u221d L\u2080), choose high-dn/dT material (silicon: "
        "dn/dT \u2248 1.86\u00d710\u207b\u2074 K\u207b\u00b9), shorten the wavelength, increase P_rx and R_f."
    )
    theory = (
        "\u0394\u03c6 = (4\u03c0 L\u2080/\u03bb)(n\u03b1 + dn/dT)\u00b7\u0394T;  "
        "\u0394V = K V cos(\u03c6_b) \u0394\u03c6;  "
        "f\u2081 = (10.21/2\u03c0 r\u00b2)\u221a(D/\u03c1h)"
    )

    W0_MF = 5.2   # single-mode fibre mode-field radius [µm]

    def __init__(self):
        self.params = [
            # --- Design ---
            Param("material", "Diaphragm / cavity material", "", _MKEYS[0],
                  choices=_ALL_CHOICES,
                  help="Determines thermal expansion \u03b1 and thermo-optic dn/dT."),
            Param("r_um",  "Diaphragm radius r",         "\u00b5m", 12500.0, 100.0, 50000.0, log=True,
                  help="Structural radius; determines mechanical resonance frequency."),
            Param("h_um",  "Diaphragm thickness h",      "\u00b5m",  3300.0, 100.0, 20000.0, log=True,
                  help="Structural thickness for resonance calculation."),
            Param("l0_um", "Cavity length L\u2080",      "\u00b5m",  3300.0,  10.0, 20000.0, log=True,
                  help="Optical path length; sensitivity scales linearly with L\u2080."),
            # --- Readout ---
            Param("lam_nm",   "Laser wavelength \u03bb",         "nm",    633.0,  310.0, 1700.0, group="Readout",
                  help="Shorter wavelength \u2192 more phase per unit OPL change."),
            Param("v0",       "Intrinsic fringe visibility V\u2080", "-",   0.80,   0.10,   1.00, group="Readout",
                  help="Set by FPI reflectivities and optical alignment."),
            Param("bias_deg", "Bias offset from quadrature",    "deg",    0.0,  -80.0,   80.0, group="Readout",
                  help="0\u00b0 = ideal quadrature (maximum slope)."),
            Param("prx_uw",   "Received optical power",         "\u00b5W", 50.0,   1.0, 1000.0, log=True, group="Readout"),
            Param("tia_kohm", "Transimpedance gain",            "k\u03a9", 10.0,   1.0, 1000.0, log=True, group="Readout"),
            Param("rin_db",   "Laser RIN",                      "dB/Hz", -135.0,-160.0, -110.0, group="Readout"),
            Param("bw_hz",    "Measurement bandwidth",          "Hz",    100.0,   1.0,  1e5,   log=True, group="Readout"),
            # --- Custom material (shown only when CUSTOM_MATERIAL_KEY is selected) ---
            Param("custom_n",    "Custom refractive index n",    "-",     1.5, 1.0, 5.0,
                  group="Non-idealities",
                  show_if=lambda p: p.get("material") == CUSTOM_MATERIAL_KEY,
                  help="Real part of the refractive index at the operating wavelength."),
            Param("custom_alpha","Custom thermal expansion \u03b1", "1e-6/K", 1.0, 0.0, 200.0,
                  group="Non-idealities",
                  show_if=lambda p: p.get("material") == CUSTOM_MATERIAL_KEY,
                  help="Linear thermal expansion coefficient [\u00d710\u207b\u2076 K\u207b\u00b9]."),
            Param("custom_dndT","Custom thermo-optic dn/dT",    "1e-5/K", 1.0, 0.0, 200.0,
                  group="Non-idealities",
                  show_if=lambda p: p.get("material") == CUSTOM_MATERIAL_KEY,
                  help="Thermo-optic coefficient [\u00d710\u207b\u2075 K\u207b\u00b9]."),
        ]

    # ------------------------------------------------------------------ helpers
    def _mat(self, p) -> dict:
        mk = p.get("material", _MKEYS[0])
        if mk == CUSTOM_MATERIAL_KEY:
            return dict(
                n       = float(p.get("custom_n",     1.5)),
                dn_dT   = float(p.get("custom_dndT",  1.0)) * 1e-5,
                alpha   = float(p.get("custom_alpha", 1.0)) * 1e-6,
                E=70.0, nu=0.20, rho=2200.0,
            )
        return TEMP_MATERIALS.get(mk, TEMP_MATERIALS[_MKEYS[0]])

    def _sens_coeff(self, p) -> float:
        """Temperature-to-phase coefficient [rad / (°C · m)]."""
        mat = self._mat(p)
        return (4.0 * np.pi / (p["lam_nm"] * 1e-9)) * (mat["n"] * mat["alpha"] + mat["dn_dT"])

    def visibility(self, p) -> float:
        lam_um = p["lam_nm"] * 1e-3
        return float(p["v0"] / np.sqrt(1.0 + (lam_um * 2 * p["l0_um"] / (np.pi * self.W0_MF ** 2)) ** 2))

    def _K(self, p) -> float:
        """Mean detector voltage [mV]."""
        return 1e3 * 0.9 * p["prx_uw"] * 1e-6 * p["tia_kohm"] * 1e3

    # ------------------------------------------------------------------ SensorModel interface
    def response(self, x, p, T=T_REF):
        """x = measurand temperature [°C]; returns detector voltage change [mV]."""
        x   = np.asarray(x, dtype=float)
        dphi = self._sens_coeff(p) * (p["l0_um"] * 1e-6) * (x - T_REF)
        tb   = np.pi / 2 + np.radians(p["bias_deg"])
        return self._K(p) * self.visibility(p) * (np.sin(tb + dphi) - np.sin(tb))

    def noise_sigma(self, x, p, T=T_REF):
        i_dc   = 0.9 * p["prx_uw"] * 1e-6
        r_f    = p["tia_kohm"] * 1e3
        shot   = np.sqrt(2 * Q_E * i_dc)
        thermal= np.sqrt(4 * KB * kelvin(T) / r_f)
        rin    = i_dc * 10 ** (p["rin_db"] / 20.0)
        i_n    = np.sqrt(shot ** 2 + thermal ** 2 + rin ** 2)
        return self._bc(x, 1e3 * i_n * np.sqrt(p["bw_hz"]) * r_f)

    def resonance_hz(self, p) -> float:
        mat   = self._mat(p)
        E, nu, rho = mat["E"] * 1e9, mat["nu"], mat["rho"]
        r, h  = p["r_um"] * 1e-6, p["h_um"] * 1e-6
        D     = E * h ** 3 / (12 * (1 - nu ** 2))
        return float(10.21 / (2 * np.pi * r ** 2) * np.sqrt(D / (rho * h)))

    def constraint_value(self, p) -> float:
        return self.resonance_hz(p) / 1e3

    def derived(self, p, xlo, xhi):
        mat  = self._mat(p)
        sc   = self._sens_coeff(p) * p["l0_um"] * 1e-6          # rad/°C
        rng  = abs(xhi - xlo)
        return {
            "Refractive index n":           (mat["n"],               "",             "material at operating λ"),
            "Thermal expansion α":          (mat["alpha"]*1e6,       "\u00d710\u207b\u2076 /K", "linear"),
            "Thermo-optic dn/dT":           (mat["dn_dT"]*1e5,       "\u00d710\u207b\u2075 /K", ""),
            "Phase sensitivity dφ/dT":      (abs(sc)*180/np.pi,      "deg/\u00b0C",  "(4πL₀/λ)(nα + dn/dT)"),
            "Phase swing over full range":  (abs(sc)*rng*180/np.pi,  "deg",          "total Δφ from T_lo to T_hi"),
            "Effective fringe visibility V":(self.visibility(p),      "",             "V₀/√(1+(2Lλ/πw₀²)²)"),
            "Mean detector voltage K":      (self._K(p),              "mV",           "0.9 × P_rx × R_f"),
            "Diaphragm resonance f₁":       (self.resonance_hz(p)/1e3,"kHz",          "clamped circular plate"),
        }

    def warnings(self, p, xlo, xhi):
        out  = []
        dphi = abs(self._sens_coeff(p) * p["l0_um"] * 1e-6 * (xhi - xlo))
        if dphi > 1.0:
            out.append(
                f"Phase swing {dphi*180/np.pi:.1f}\u00b0 over the range exceeds ~57\u00b0: "
                "the sinusoidal fringe makes the response strongly nonlinear. "
                "Reduce the cavity length or narrow the temperature range.")
        if self.visibility(p) < 0.3:
            out.append("Fringe visibility < 0.3: beam divergence is large relative to cavity length. "
                       "Shorten the cavity or reduce the wavelength.")
        return out

    def aux_curves(self, p, xlo, xhi, T=T_REF):
        tb   = np.pi / 2 + np.radians(p["bias_deg"])
        ph   = np.linspace(-np.pi, 2 * np.pi, 600)
        v    = self._K(p) * self.visibility(p) * (np.sin(tb + ph) - np.sin(tb))
        dphi = abs(self._sens_coeff(p) * p["l0_um"] * 1e-6 * (xhi - xlo))
        return {
            "title": "Interferometer fringe (output vs. phase change)",
            "xlabel": "Phase change (rad)",
            "ylabel": "Output change (mV)",
            "series": [("fringe", ph, v)],
            "vlines": [("full-scale phase", dphi)],
        }
