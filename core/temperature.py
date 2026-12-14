"""Fabry-Perot interferometer (FPI) temperature sensor model.

Material values follow "FPI Sensor Lab: Cavity Material Specifications" and the
same equations as the Visualization tab (FPI-Sensor-Lab simulator), so the two
parts of the app give identical numbers.

Output quantity
---------------
Resonance-wavelength shift with temperature (from m*lambda = 2 n L):

    dlambda = lambda * [(n + dn)(1 + alpha*dT)/n - 1]  ~=  lambda * (dn/dT / n + alpha) * dT

Sensitivity
-----------
  S = lambda * (dn/dT / n + alpha)            [nm/degC]   (x1000 for pm/degC)

Fringes (Airy function), as in the simulator
--------------------------------------------
  I_Airy = 1 / (1 + F sin^2(delta/2)),  F = 4R/(1-R)^2,  delta = 4 pi n L cos(theta) / lambda
  contrast scaled by V0 * gamma,  gamma = exp[-(pi * 2nL * dlambda_laser / lambda^2)^2 / (4 ln 2)]
  displayed I = (Ib + V0*gamma*(I_Airy - Ib)) / Imax,  Ib = 1/sqrt(1+F)

Free spectral range and unambiguous range
-----------------------------------------
  FSR = lambda^2 / (2 n L);   unambiguous temperature range = FSR / |S|

Noise floor (detector-limited wavelength resolution)
----------------------------------------------------
  photodiode responsivity  r = 0.8 * lambda[nm] / 1239.84  A/W   (80 % QE)
  i_dc = r * P_rx * I(delta_q)  at the steepest point delta_q of the fringe
  sigma_V = sqrt(2 q i_dc + 4 kB T / R_f + (i_dc * RIN)^2) * sqrt(BW) * R_f
  dV/dlambda = r * P_rx * R_f * max|dI/ddelta| * 4 pi n L / lambda^2
  sigma_lambda = sigma_V / (dV/dlambda)

Diaphragm resonance (structural stability limit)
------------------------------------------------
  f1 = (10.21 / 2 pi r^2) * sqrt(D / (rho h)),   D = E h^3 / [12 (1 - nu^2)]
"""
from __future__ import annotations

import numpy as np

from .base import Constraint, KB, Param, Q_E, SensorModel, T_REF, kelvin
from .databases import (BPF_REVERSIBLE_MAX_C, TEMP_MATERIALS, CUSTOM_MATERIAL_KEY, is_composite,
                        material_optics, material_products, sensitivity_range_pm)

_MKEYS = list(TEMP_MATERIALS.keys())
_ALL_CHOICES = _MKEYS + [CUSTOM_MATERIAL_KEY]

# phase grid used to find the steepest point of the fringe (dense near delta=0,
# where the slope peaks for high-finesse cavities)
_DELTA = np.concatenate([np.geomspace(1e-6, np.pi, 6000)])


class FabryPerotTemperature(SensorModel):
    """FPI temperature sensor: resonance-wavelength-shift model (dlambda/dT)."""

    key        = "efpi_temperature"
    title      = "Fabry-Pérot Interferometer — Temperature Sensor"
    family     = "Optical"
    subfamily  = "Fabry-Perot interferometer"
    short      = "FPI cavity; temperature shifts the resonance wavelength via thermal expansion and thermo-optic effect"

    x_name, x_symbol, x_unit = "Temperature",       "T",        "°C"
    x_default, x_limits      = (20.0, 30.0),         (-50.0, 300.0)
    y_name, y_symbol, y_unit = "Wavelength shift",   "d_lambda", "pm"
    s_unit, s_scale           = "pm/°C",         1.0
    constraint                = Constraint("Diaphragm resonance f₁", "kHz", ">=", 1.0)

    problem = (
        "Non-contact temperature measurement in harsh or remote environments — engines, chemical reactors, "
        "biomedical probes — where electronic sensors fail. The FPI resonance wavelength shifts linearly "
        "with temperature; reading out Δλ gives an absolute temperature measurement within one "
        "free spectral range."
    )
    levers = (
        "Sensitivity S = λ(dn/dT / n + α) depends only on the material and the wavelength: "
        "the composites (15 pm/°C) are the most sensitive, and a longer wavelength raises S. "
        "A shorter cavity widens the unambiguous range (FSR/S); a higher face reflectivity sharpens the fringes."
    )
    theory = (
        "Δλ = λ(dn/dT / n + α)ΔT;  FSR = λ²/(2nL);  "
        "I = 1/(1 + F sin²(δ/2)), F = 4R/(1−R)²;  "
        "f₁ = (10.21/2π r²)√(D/ρh)"
    )

    QE = 0.8   # photodiode quantum efficiency (as in the simulator)

    def __init__(self):
        self.params = [
            # --- Design ---
            Param("material", "Cavity material", "", _MKEYS[0],
                  choices=_ALL_CHOICES,
                  help="Sets n(λ), dn/dT, thermal expansion α and face reflectivity R."),
            Param("r_um",  "Diaphragm radius r",         "µm", 12500.0, 100.0, 50000.0, log=True,
                  help="Aperture radius; sets the field of view and the mechanical resonance."),
            Param("h_um",  "Diaphragm thickness h",      "µm",  3300.0, 100.0, 20000.0, log=True,
                  help="Structural thickness for the resonance calculation."),
            Param("l0_um", "Cavity length L₀",      "µm",  3300.0,  0.05, 20000.0, log=True,
                  help="Longer cavity → smaller wavelength noise floor but smaller FSR."),
            # --- Readout ---
            Param("lam_nm",   "Laser wavelength λ",         "nm",    633.0,  310.0, 1700.0, group="Readout",
                  help="Sensitivity scales with λ."),
            Param("v0",       "Intrinsic fringe visibility V₀", "-",   0.80,   0.10,   1.00, group="Readout",
                  help="Optical alignment / mode-matching factor applied to the Airy fringe contrast."),
            Param("lw_pm",    "Laser linewidth Δλ",    "pm",     1.0,  0.001, 1000.0, log=True, group="Readout",
                  help="Finite linewidth reduces the fringe contrast by γ."),
            Param("prx_uw",   "Received optical power",         "µW", 50.0,   1.0, 1000.0, log=True, group="Readout",
                  help="Power at a bright fringe."),
            Param("tia_kohm", "Transimpedance gain",            "kΩ", 10.0,   1.0, 1000.0, log=True, group="Readout"),
            Param("rin_db",   "Laser RIN",                      "dB/Hz", -135.0,-160.0, -110.0, group="Readout"),
            Param("bw_hz",    "Measurement bandwidth",          "Hz",    100.0,   1.0,  1e5,   log=True, group="Readout"),
            # --- Custom material (only when CUSTOM_MATERIAL_KEY is selected) ---
            Param("custom_n",    "Custom refractive index n",    "-",     1.5, 1.0, 5.0,
                  group="Non-idealities",
                  show_if=lambda p: p.get("material") == CUSTOM_MATERIAL_KEY,
                  help="Refractive index at the laser wavelength."),
            Param("custom_alpha","Custom thermal expansion α", "1e-6/K", 1.0, -50.0, 200.0,
                  group="Non-idealities",
                  show_if=lambda p: p.get("material") == CUSTOM_MATERIAL_KEY,
                  help="Linear thermal expansion coefficient [×10⁻⁶ K⁻¹]."),
            Param("custom_dndT","Custom thermo-optic dn/dT",    "1e-5/K", 1.0, -50.0, 200.0,
                  group="Non-idealities",
                  show_if=lambda p: p.get("material") == CUSTOM_MATERIAL_KEY,
                  help="Thermo-optic coefficient [×10⁻⁵ K⁻¹]."),
            Param("custom_R",   "Custom face reflectivity R",   "-",     0.04, 0.001, 0.999,
                  group="Non-idealities",
                  show_if=lambda p: p.get("material") == CUSTOM_MATERIAL_KEY,
                  help="Reflectance of each cavity face (0 < R < 1)."),
        ]

    # ------------------------------------------------------------------ material
    def _mat(self, p) -> dict:
        mk = p.get("material", _MKEYS[0])
        if mk == CUSTOM_MATERIAL_KEY:
            return dict(
                n       = float(p.get("custom_n",     1.5)),
                dn_dT   = float(p.get("custom_dndT",  1.0)) * 1e-5,
                alpha   = float(p.get("custom_alpha", 1.0)) * 1e-6,
                R       = float(p.get("custom_R",     0.04)),
                E=70.0, nu=0.20, rho=2200.0,
            )
        if mk not in TEMP_MATERIALS:
            mk = _MKEYS[0]
        return material_optics(mk, float(p["lam_nm"]), float(p.get("l0_um", 0.0)) or None)

    def _sensitivity_pm_per_C(self, p) -> float:
        """Wavelength sensitivity dlambda/dT  [pm/degC]."""
        m = self._mat(p)
        return float(p["lam_nm"]) * (m["alpha"] + m["dn_dT"] / m["n"]) * 1000.0

    def fsr_pm(self, p) -> float:
        n = self._mat(p)["n"]
        return float(p["lam_nm"]) ** 2 / (2.0 * n * p["l0_um"] * 1e3) * 1000.0

    def unambiguous_range_C(self, p) -> float:
        S = abs(self._sensitivity_pm_per_C(p))
        return self.fsr_pm(p) / S if S > 0 else float("inf")

    # ------------------------------------------------------------------ fringes (same as simulator)
    def fringe(self, p) -> dict:
        m      = self._mat(p)
        R      = float(np.clip(m["R"], 1e-9, 0.999999))
        F      = 4.0 * R / (1.0 - R) ** 2
        lam_m  = p["lam_nm"] * 1e-9
        opd    = 2.0 * m["n"] * p["l0_um"] * 1e-6
        gam    = float(np.exp(-((np.pi * opd * p["lw_pm"] * 1e-12 / lam_m**2) ** 2) / (4.0 * np.log(2.0))))
        k      = p["v0"] * gam
        Ib     = 1.0 / np.sqrt(1.0 + F)
        Imax   = Ib + k * (1.0 - Ib)
        Imin   = (Ib + k * (1.0 / (1.0 + F) - Ib)) / Imax
        veff   = (1.0 - Imin) / (1.0 + Imin)
        # steepest point of the displayed fringe I(delta)
        s2     = np.sin(_DELTA / 2.0) ** 2
        Ia     = 1.0 / (1.0 + F * s2)
        dIa    = -0.5 * F * np.sin(_DELTA) * Ia**2
        dI     = np.abs(k * dIa / Imax)
        j      = int(np.argmax(dI))
        I_q    = float((Ib + k * (Ia[j] - Ib)) / Imax)
        return dict(R=R, F=F, finesse=np.pi * np.sqrt(R) / (1.0 - R), gamma=gam, k=k,
                    Ib=Ib, Imax=Imax, Imin=Imin, visibility=veff,
                    slope_max=float(dI[j]), I_q=I_q)

    def visibility(self, p) -> float:
        """Effective fringe visibility (Airy contrast x V0 x linewidth factor gamma)."""
        return float(self.fringe(p)["visibility"])

    def responsivity(self, p) -> float:
        return self.QE * p["lam_nm"] / 1239.84            # A/W

    # ------------------------------------------------------------------ SensorModel interface
    def response(self, x, p, T=T_REF):
        """x = temperature [degC]; returns resonance wavelength shift dlambda [pm]."""
        x = np.asarray(x, dtype=float)
        return self._sensitivity_pm_per_C(p) * (x - T_REF)

    def noise_sigma(self, x, p, T=T_REF):
        """Noise floor as equivalent wavelength noise sigma_lambda [pm]."""
        fr      = self.fringe(p)
        r_f     = p["tia_kohm"] * 1e3
        i_peak  = self.responsivity(p) * p["prx_uw"] * 1e-6       # bright-fringe photocurrent [A]
        i_dc    = i_peak * fr["I_q"]                                # at the operating point
        shot    = np.sqrt(2.0 * Q_E * i_dc)
        thermal = np.sqrt(4.0 * KB * kelvin(T) / r_f)
        rin     = i_dc * 10.0 ** (p["rin_db"] / 20.0)
        i_n     = np.sqrt(shot**2 + thermal**2 + rin**2)            # A/sqrt(Hz)
        sigma_V = i_n * np.sqrt(p["bw_hz"]) * r_f                   # V

        n       = self._mat(p)["n"]
        lam_m   = p["lam_nm"] * 1e-9
        L0_m    = p["l0_um"] * 1e-6
        dV_dlam = i_peak * r_f * fr["slope_max"] * 4.0 * np.pi * n * L0_m / lam_m**2   # V/m
        sigma_lam_pm = sigma_V / max(dV_dlam, 1e-30) * 1e12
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
        S_pm  = self._sensitivity_pm_per_C(p)
        rng   = abs(xhi - xlo)
        fr    = self.fringe(p)
        out = {
            "Refractive index n":               (n,                    "",              "at the laser wavelength"),
            "Thermal expansion α":          (alpha * 1e6,          "×10⁻⁶ /K",  "composites: spacer out-of-plane, layer-stack model"),
            "Thermo-optic dn/dT":               (dndT * 1e5,           "×10⁻⁵ /K",  ""),
            "Face reflectivity R":              (fr["R"],              "",              ""),
            "Wavelength sensitivity S":         (S_pm,                 "pm/°C",    "λ(dn/dT / n + α)"),
            "Full-range Δλ":           (S_pm * rng,           "pm",            f"{xlo:g}–{xhi:g} °C"),
            "Free spectral range (FSR)":        (self.fsr_pm(p),       "pm",            "λ² / (2nL₀)"),
            "Unambiguous range FSR/|S|":        (self.unambiguous_range_C(p), "°C", ""),
            "Finesse":                          (fr["finesse"],        "",              "π√R/(1−R)"),
            "Effective fringe visibility V":    (fr["visibility"],     "",              "Airy contrast × V₀γ"),
            "Diaphragm resonance f₁":       (self.resonance_hz(p)/1e3, "kHz",      "clamped circular plate"),
        }
        mk = p.get("material")
        if mk in TEMP_MATERIALS:
            lo, hi = sensitivity_range_pm(mk, p["lam_nm"])
            out["Sensitivity range (input uncertainty)"] = (f"{lo:.3g}–{hi:.3g}", "pm/°C", "")
            out["Material hysteresis (literature bound)"] = (
                TEMP_MATERIALS[mk]["hyst_pct_fs"], "% FS", "used as the calibration default")
        return out

    def fsr_check(self, p, xlo, xhi, t_ref=None) -> dict:
        """Is the full temperature range inside one FSR?  Also returns the quantitative
        limits used to guide the user when it is not:

          L_max   = lambda^2 / (2 n S dT_span)         longest cavity for this span
          dT_max  = FSR / S                            widest span for this cavity
          FBW_max = dT_max / T_ref[K]                  fractional bandwidth about T_ref
          window  = T_ref -/+ the part of dT_max on each side, in proportion to the
                    requested span below / above T_ref
          combos  = catalogue (radius, cavity) pairs of this material with L <= L_max
        """
        S    = abs(self._sensitivity_pm_per_C(p))
        span = abs(xhi - xlo)
        dl   = S * span
        fsr  = self.fsr_pm(p)
        n    = self._mat(p)["n"]
        lam  = float(p["lam_nm"])
        # longest cavity that keeps the span inside one FSR:  lambda^2/(2 n S span)
        lmax_mm = (lam ** 2 / (2.0 * n * (dl / 1000.0)) * 1e-6) if dl > 0 else float("inf")
        unamb   = self.unambiguous_range_C(p)
        t_ref   = float(xlo + xhi) / 2.0 if t_ref is None else float(t_ref)
        t_ref_k = t_ref + 273.15
        below   = (t_ref - xlo) / span if span > 0 else 0.5
        win     = (t_ref - below * unamb, t_ref + (1.0 - below) * unamb)
        combos  = []
        mk = p.get("material")
        if mk in TEMP_MATERIALS:
            seen = set()
            for q in material_products(mk, None, lam):
                key = (round(q["radius_um"] / 1000.0, 4), float(f"{q['cavity_length_um'] / 1000.0:.6g}"))
                if key[1] <= lmax_mm and key not in seen:
                    seen.add(key)
                    combos.append(key)
            combos.sort()
        return dict(ok=dl < fsr, dl_pm=dl, fsr_pm=fsr, fringes=dl / fsr,
                    unamb_C=unamb, lmax_mm=lmax_mm, span_C=span, S_pm=S, n=n,
                    t_ref=t_ref, window_C=win,
                    fbw_req=span / t_ref_k, fbw_max=unamb / t_ref_k,
                    combos=combos)

    def warnings(self, p, xlo, xhi):
        out = []
        if self.visibility(p) < 0.3:
            out.append(
                f"Effective fringe visibility is {self.visibility(p):.2f} (< 0.3): low fringe contrast reduces "
                "tracking accuracy. Uncoated glass faces (R ≈ 3.5 %) give weak fringes; a higher face "
                "reflectivity, better alignment (V₀) or a narrower laser linewidth increases it."
            )
        if is_composite(p.get("material", "")) and (xhi > 100.0 or xlo < -50.0):
            out.append(
                f"The range {xlo:g}–{xhi:g} °C leaves the bandpass filters' rated operating range "
                "(−50 to +100 °C, Newport)."
                + (f" Above ~{BPF_REVERSIBLE_MAX_C:g} °C thin-film coatings anneal and shift irreversibly, "
                   "which appears as hysteresis." if xhi > BPF_REVERSIBLE_MAX_C else "")
            )
        chk = self.fsr_check(p, xlo, xhi)
        if not chk["ok"]:
            out.append(
                f"Full-range Δλ ({chk['dl_pm']:.0f} pm) exceeds one FSR "
                f"({chk['fsr_pm']:.0f} pm): the reading is ambiguous."
            )
        return out

    def aux_curves(self, p, xlo, xhi, T=T_REF):
        S_pm = self._sensitivity_pm_per_C(p)
        T_arr = np.linspace(xlo, xhi, 200)
        return {
            "title": "Resonance wavelength shift vs. temperature",
            "xlabel": "Temperature (°C)",
            "ylabel": "Δλ (pm)",
            "series": [("Δλ(T)", T_arr, S_pm * (T_arr - T_REF))],
            "vlines": [],
        }
