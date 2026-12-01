"""Extrinsic Fabry-Perot interferometer (EFPI) — temperature sensing model.

Output quantity
---------------
The sensor tracks the SHIFT of the FPI resonance wavelength with temperature:

    Δλ = λ₀ · (α_L + dn/dT / n) · ΔT          [nm]
       = λ₀ · (α_L + dn/dT / n) · ΔT · 1000   [pm]

where
  λ₀    = probe / resonance wavelength  [nm]
  α_L   = linear thermal expansion coefficient of the cavity material  [1/K]
  dn/dT = thermo-optic coefficient  [1/K]
  n     = refractive index at λ₀
  ΔT    = T − T_ref  [°C = K]

Sensitivity
-----------
  S = dΔλ/dT = λ₀ · (α_L + dn/dT / n)   [nm/°C]
             = λ₀ · (α_L + dn/dT / n) · 1000   [pm/°C]

Noise floor (detector-limited wavelength resolution)
-----------------------------------------------------
The minimum detectable wavelength shift is obtained by converting the
detector voltage noise σ_V to equivalent wavelength noise:

  σ_V  [V] = i_n · √BW · R_f       (shot + Johnson + RIN in quadrature)

  σ_λ  [pm] = σ_V · λ² / (K · V_eff · 4π n L₀) · 1e12
             where K = 0.9 · P_rx · R_f   [V]  (mean detector voltage)

Diaphragm resonance (structural stability limit)
------------------------------------------------
  f₁ = (10.21 / 2π r²) · √(D / (ρ h)),    D = E h³ / [12(1−ν²)]
"""
from __future__ import annotations

import numpy as np

from .base import Constraint, KB, Param, Q_E, SensorModel, T_REF, kelvin
from .databases import TEMP_MATERIALS, CUSTOM_MATERIAL_KEY, ALL_TEMP_MATERIAL_KEYS

_MKEYS = list(TEMP_MATERIALS.keys())
_ALL_CHOICES = _MKEYS + [CUSTOM_MATERIAL_KEY]


class FabryPerotTemperature(SensorModel):
    """EFPI temperature sensor: resonance-wavelength-shift model (Δλ/ΔT)."""

    key        = "efpi_temperature"
    title      = "Fabry-Pérot Interferometer — Temperature Sensor"
    family     = "Optical"
    subfamily  = "Fabry-Perot interferometer"
    short      = "FPI cavity; temperature shifts the resonance wavelength via thermal expansion and thermo-optic effect"

    x_name, x_symbol, x_unit = "Temperature",       "T",        "\u00b0C"
    x_default, x_limits      = (20.0, 120.0),        (-50.0, 300.0)
    y_name, y_symbol, y_unit = "Wavelength shift",   "d_lambda", "pm"
    s_unit, s_scale           = "pm/\u00b0C",         1.0
    constraint                = Constraint("Diaphragm resonance f\u2081", "kHz", ">=", 1.0)

    problem = (
        "Non-contact temperature measurement in harsh or remote environments — engines, chemical reactors, "
        "biomedical probes — where electronic sensors fail. The FPI resonance wavelength shifts linearly "
        "with temperature; reading out Δλ with a spectrometer or tunable-laser interrogator gives an "
        "absolute temperature measurement immune to intensity fluctuations."
    )
    levers = (
        "Choose high-dn/dT material (silicon: dn/dT \u2248 1.86\u00d710\u207b\u2074 K\u207b\u00b9), "
        "longer cavity L\u2080 (reduces wavelength noise floor), shorter wavelength."
    )
    theory = (
        "\u0394\u03bb = \u03bb\u2080\u00b7(\u03b1_L + dn/dT / n)\u00b7\u0394T;  "
        "S [pm/\u00b0C] = \u03bb\u2080\u00b7(\u03b1_L + dn/dT / n)\u00b71000;  "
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
                  help="Optical path length; longer cavity \u2192 smaller wavelength noise floor."),
            # --- Readout ---
            Param("lam_nm",   "Laser wavelength \u03bb",         "nm",    633.0,  310.0, 1700.0, group="Readout",
                  help="Shorter wavelength \u2192 larger S for a given material."),
            Param("v0",       "Intrinsic fringe visibility V\u2080", "-",   0.80,   0.10,   1.00, group="Readout",
                  help="Set by FPI reflectivities and optical alignment."),
            Param("bias_deg", "Bias offset from quadrature",    "deg",    0.0,  -80.0,   80.0, group="Readout",
                  help="Operating point on the fringe (0\u00b0 = quadrature, maximum slope)."),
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

    def _sensitivity_pm_per_C(self, p) -> float:
        """Wavelength sensitivity dΔλ/dT  [pm/°C]."""
        mat = self._mat(p)
        n, alpha, dndT = mat["n"], mat["alpha"], mat["dn_dT"]
        return float(p["lam_nm"]) * (alpha + dndT / n) * 1000.0   # nm → pm

    def visibility(self, p) -> float:
        """Effective fringe visibility (Gaussian beam divergence correction)."""
        lam_um = p["lam_nm"] * 1e-3
        return float(p["v0"] / np.sqrt(1.0 + (lam_um * 2 * p["l0_um"] / (np.pi * self.W0_MF ** 2)) ** 2))

    def _K_volt(self, p) -> float:
        """Mean detector voltage at the bias point [V] (used for noise floor)."""
        return 0.9 * p["prx_uw"] * 1e-6 * p["tia_kohm"] * 1e3

    # ------------------------------------------------------------------ SensorModel interface
    def response(self, x, p, T=T_REF):
        """x = temperature [°C]; returns resonance wavelength shift Δλ [pm]."""
        x = np.asarray(x, dtype=float)
        S = self._sensitivity_pm_per_C(p)   # pm/°C
        return S * (x - T_REF)

    def noise_sigma(self, x, p, T=T_REF):
        """Noise floor as equivalent wavelength noise  σ_λ  [pm]."""
        # --- detector current noise density [A/√Hz] ---
        i_dc    = 0.9 * p["prx_uw"] * 1e-6
        r_f     = p["tia_kohm"] * 1e3
        shot    = np.sqrt(2.0 * Q_E * i_dc)
        thermal = np.sqrt(4.0 * KB * kelvin(T) / r_f)
        rin     = i_dc * 10.0 ** (p["rin_db"] / 20.0)
        i_n     = np.sqrt(shot**2 + thermal**2 + rin**2)   # A/√Hz

        sigma_V = i_n * np.sqrt(p["bw_hz"]) * r_f          # voltage noise [V]

        # --- convert voltage noise → wavelength noise ---
        # σ_λ [m] = σ_V / (K · V_eff · 4π n L₀ / λ²)
        K_v     = self._K_volt(p)                           # [V]
        V_eff   = max(self.visibility(p), 1e-6)
        n       = self._mat(p)["n"]
        lam_m   = p["lam_nm"] * 1e-9                        # [m]
        L0_m    = p["l0_um"]  * 1e-6                        # [m]
        denom   = K_v * V_eff * 4.0 * np.pi * n * L0_m / lam_m**2  # [1/m·V]
        sigma_lam_pm = sigma_V / max(denom, 1e-30) * 1e12  # [pm]
        return self._bc(x, sigma_lam_pm)

    def resonance_hz(self, p) -> float:
        mat   = self._mat(p)
        E, nu, rho = mat["E"] * 1e9, mat["nu"], mat["rho"]
        r, h  = p["r_um"] * 1e-6, p["h_um"] * 1e-6
        D     = E * h**3 / (12.0 * (1.0 - nu**2))
        return float(10.21 / (2.0 * np.pi * r**2) * np.sqrt(D / (rho * h)))

    def constraint_value(self, p) -> float:
        return self.resonance_hz(p) / 1e3

    def derived(self, p, xlo, xhi):
        mat   = self._mat(p)
        n, alpha, dndT = mat["n"], mat["alpha"], mat["dn_dT"]
        lam_nm = p["lam_nm"]
        S_pm   = self._sensitivity_pm_per_C(p)             # pm/°C
        rng    = abs(xhi - xlo)
        # FSR in wavelength [pm]
        L0_nm  = p["l0_um"] * 1e3                          # µm → nm
        FSR_pm = lam_nm**2 / (2.0 * n * L0_nm) * 1000.0   # nm → pm

        return {
            "Refractive index n":               (n,                    "",              "material at operating \u03bb"),
            "Thermal expansion \u03b1":          (alpha * 1e6,          "\u00d710\u207b\u2076 /K",  "linear"),
            "Thermo-optic dn/dT":               (dndT * 1e5,           "\u00d710\u207b\u2075 /K",  ""),
            "Wavelength sensitivity S":         (S_pm,                 "pm/\u00b0C",    "\u03bb\u2080(\u03b1 + dn/dT\u00b7n\u207b\u00b9)\u00d71000"),
            "Full-range \u0394\u03bb":           (S_pm * rng,           "pm",            f"{xlo:.0f}\u2013{xhi:.0f} \u00b0C"),
            "Free spectral range (FSR)":        (FSR_pm,               "pm",            "\u03bb\u00b2 / (2nL\u2080)"),
            "Effective fringe visibility V":    (self.visibility(p),   "",              "V\u2080/\u221a(1+(2L\u03bb/\u03c0w\u2080\u00b2)\u00b2)"),
            "Diaphragm resonance f\u2081":       (self.resonance_hz(p)/1e3, "kHz",      "clamped circular plate"),
        }

    def warnings(self, p, xlo, xhi):
        out = []
        mat   = self._mat(p)
        n, alpha, dndT = mat["n"], mat["alpha"], mat["dn_dT"]
        lam_nm = p["lam_nm"]
        S_nm   = lam_nm * (alpha + dndT / n)   # nm/°C
        delta_lam_nm = abs(S_nm * (xhi - xlo)) # full-range wavelength shift [nm]
        # FSR in nm
        L0_nm  = p["l0_um"] * 1e3
        FSR_nm = lam_nm**2 / (2.0 * n * L0_nm)

        if self.visibility(p) < 0.3:
            out.append(
                "Fringe visibility < 0.3: low contrast reduces wavelength-tracking accuracy. "
                "Consider a shorter cavity or improved optical alignment."
            )
        if delta_lam_nm > FSR_nm:
            out.append(
                f"Full-range \u0394\u03bb ({delta_lam_nm*1000:.0f}\u202fpm) exceeds one FSR "
                f"({FSR_nm*1000:.0f}\u202fpm). "
                "A spectrometer with fringe-order tracking is needed to avoid ambiguity."
            )
        return out

    def aux_curves(self, p, xlo, xhi, T=T_REF):
        """Resonance wavelength vs. temperature (straight line)."""
        S_pm = self._sensitivity_pm_per_C(p)
        T_arr = np.linspace(xlo, xhi, 200)
        lam_shift = S_pm * (T_arr - T_REF)
        return {
            "title": "Resonance wavelength shift vs. temperature",
            "xlabel": "Temperature (\u00b0C)",
            "ylabel": "\u0394\u03bb (pm)",
            "series": [("Δλ(T)", T_arr, lam_shift)],
            "vlines": [],
        }
