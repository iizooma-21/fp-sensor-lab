# FPI Temperature Sensor — Parameter Calculations

Short reference for every quantity computed by the app.

---

## 1. Sensitivity  S  [pm/°C]

The resonance wavelength of an FPI cavity shifts with temperature via two mechanisms:
thermal expansion of the cavity and the thermo-optic change of its refractive index.
From the resonance condition mλ = 2nL:

```
Δλ = λ[(n + Δn)(1 + αΔT)/n − 1] ≈ λ · (dn/dT / n + α) · ΔT
S  = λ · (dn/dT / n + α) · 1000        [pm/°C, λ in nm]
```

### Cavity materials (FPI Sensor Lab: Cavity Material Specifications)

| Material | n | dn/dT (1/°C) | α (1/°C) | R | S at 1550 nm |
|---|---|---|---|---|---|
| Fused silica | Malitson Sellmeier, 1.44402 at 1550 nm | measured dn/dT(λ): 9.70×10⁻⁶ at 400 nm … 8.3×10⁻⁶ at 1550 nm (Leviton & Frey 2006; Rego 2023) | 0.55×10⁻⁶ | Fresnel ((n−1)/(n+1))², 0.0330 | 9.76 pm/°C |
| Borofloat 33 | silica Sellmeier + 0.01293, 1.45695 at 1550 nm | 3.0×10⁻⁶ (estimate) | 3.25×10⁻⁶ | Fresnel, 0.0346 | 8.23 pm/°C |
| Composite material with n_eff=1.45 / 2.05 (Andover) | 1.45 / 2.05 | n_eff·(k/λ − α) | spacer α⊥ from the layer stack: 8.2–8.6×10⁻⁵ (cryolite) / 6.3×10⁻⁶ (ZnS) | equivalent R of the selected filter (0.73–0.99) | 15.0 pm/°C |
| Composite material with n_eff=1.47 / 1.50 / 1.55 / 1.79 / 2.00 (Newport) | n* from the Newport catalogue | n_eff·(k/λ − α) | spacer α⊥ from the layer stack: 8.2–8.6×10⁻⁵ (1.47–1.55, cryolite) / 6.3×10⁻⁶ (1.79, 2.00, ZnS) | equivalent R of the selected filter (0.58–0.97) | 15.0 pm/°C |

**Thin-film composite α and dn/dT.** α is the out-of-plane expansion of the spacer film clamped by its
substrate, α⊥ = αf + 2νf/(1−νf)·(αf − αs) (Takahashi 1995; Kim & Hwangbo 2004), with bulk ZnS or cryolite
values on N-BK7 (fused silica below 400 nm). dn/dT = n_eff·(k/λ − α) is the rest of the catalogue shift, so
S = k. Every value and its source: docs/MATERIAL_PROPERTY_SOURCES.md, section 5.4.

**Thin-film composites.** Each Newport or Andover filter is treated as one equivalent
Fabry–Pérot cavity whose spacer of order m is the cavity:

```
L0 = m·CWL / (2 n_eff)          (e.g. Newport 10BPF10-630, m = 1: 630/(2·2.00) = 157.5 nm;
                                 Andover 633FS01, m = 2: 2·632.8/(2·2.05) = 308.7 nm)
FSR ≈ CWL / m,   F = CWL / (m·FWHM),   √R = (√(π² + 4F²) − π) / (2F)
```

Newport: m = 1 (Newport effective-index sheet). Andover: Andover does not publish its spacers;
m comes from "Andover_Type2_spacer_data.xlsx", which infers it by thin-film simulation of a
two-cavity ZnS / cryolite design (the order whose simulated n* is closest to the catalogue n*;
n* = 1.45 → cryolite spacer, m = 3–6; n* = 2.05 → ZnS spacer, m = 1–4). The physical spacer
thickness d = m·CWL/(2 n_s) is shown in Market Validation; the calculation uses L0 at n_eff, which
keeps the spacer's optical thickness m·CWL/2.

The laser must sit inside the passband: |λ − CWL| ≤ FWHM/2 + CWL tolerance. The diaphragm
resonance uses the part thickness (Newport 0.25 / 0.30 in., Andover 5.4–7.9 mm).

**Hysteresis default.** ≤ 0.14 % FS for every built-in material: the detection bound of
Zhang et al., Micromachines 12, 234 (2021), who saw no hysteresis in a silica FPI over 100–1100 °C
with 0.02 nm resolution (0.02 nm / ~14 nm full scale). Thin-film filters are reversible below ~125 °C
(Omega Optical). The calibration sweep defaults to "up and down" so hysteresis is always calculated.

k = 0.015 nm/°C is the middle of Newport's 0.01–0.02 nm/°C centre-wavelength shift, so the
composites give S = k at any wavelength. In **Custom** mode the user types n, α, dn/dT and R.

**Example** — Fused silica at 1550 nm:
`S = 1550 × (8.3×10⁻⁶/1.44402 + 0.55×10⁻⁶) × 1000 ≈ 9.76 pm/°C`

---

## 2. Full-Scale Output  FSO  [pm]

Total resonance-wavelength shift across the calibrated temperature span:

```
FSO = S · (T_max − T_min)
```

---

## 3. Fringes, Visibility and Noise Floor  σ_λ  [pm]

Fringes follow the Airy function (same model as the Visualization tab):

```
I_Airy = 1 / (1 + F sin²(δ/2)),  F = 4R/(1−R)²,  δ = 4π n L cosθ / λ
γ      = exp[−(π · 2nL · Δλ_laser / λ²)² / (4 ln 2)]     (laser-linewidth contrast loss)
I      = (I_b + V₀γ (I_Airy − I_b)) / I_max,  I_b = 1/√(1+F),  I_max = I_b + V₀γ(1 − I_b)
V_eff  = (1 − I_min)/(1 + I_min)
Finesse = π√R / (1 − R)
```

The noise floor converts detector voltage noise to wavelength noise with the fringe slope:

```
r       = 0.8 · λ[nm] / 1239.84            photodiode responsivity [A/W] (80 % QE)
I_dc    = r · P_rx · I(δ_q)                δ_q = steepest point of the fringe
i_n     = √(2 q I_dc + 4 k_B T_K / R_f + (I_dc · 10^(RIN/20))²)   [A/√Hz]
σ_V     = i_n · √BW · R_f                                         [V]
dV/dλ   = r · P_rx · R_f · max|dI/dδ| · 4π n L / λ²
σ_λ     = σ_V / (dV/dλ)
```

---

## 4. Limit of Detection  LOD  [°C]

IUPAC definition (3-sigma at the blank level):

```
LOD (IUPAC) = 3 · σ₀ / S
LOD (ICH)   = 3.3 · s_res / S
```

where σ₀ is the SD at the lowest calibration level and s_res is the residual SD of the polynomial fit.

---

## 5. Temperature Resolution  [°C]

```
Resolution = σ_pooled / S
```

σ_pooled is the pooled (RMS) standard deviation across all calibration levels.

---

## 6. Nonlinearity  [% FS]

Maximum absolute deviation of the calibration curve from the best-fit straight line, expressed as a percentage of the full-scale output:

```
Nonlinearity = 100 · max|y_i − y_lin,i| / FSO
```

For pure wavelength interrogation the response is rigorously linear
(Δλ ∝ ΔT), so nonlinearity should be close to 0 % FS.

---

## 7. Calibration Equation

A polynomial of chosen order is fitted by (weighted) least squares to all readings:

```
Δλ = a_n T^n + … + a_1 T + a_0
```

The inverse calibration recovers temperature from a wavelength reading:

```
T̂ = (Δλ − a_0) / a_1       for n = 1  (direct formula)
T̂ = f⁻¹(Δλ)                for n > 1  (numerical inversion)
```

---

## 8. R² and Adjusted R²

```
R²      = 1 − SS_res / SS_tot
R²_adj  = 1 − (1 − R²) · (N − 1) / (N − p − 1)
```

where N = total readings, p = polynomial order, SS_res = residual sum of squares, SS_tot = total sum of squares.

---

## 9. Repeatability  [% FS]

```
Repeatability = 100 · 2 · max(SD_i) / FSO
```

Covers ±2σ (≈95 % of readings) at the worst level.

---

## 10. Hysteresis  [% FS]

Measured only when the sweep direction is "up and down":

```
Hysteresis = 100 · max|ȳ_up,i − ȳ_down,i| / FSO
```

---

## 11. Dynamic Range  [dB]

```
Dynamic Range = 20 log₁₀(FSO / (3 σ_pooled))
```

---

## 12. Diaphragm Resonance Frequency  f₁  [Hz]

Fundamental frequency of a clamped circular plate:

```
f₁ = (10.21 / 2π r²) · √(D / (ρ h))
D  = E h³ / [12 (1 − ν²)]
```

| Symbol | Description |
|--------|-------------|
| r | diaphragm radius |
| h | diaphragm thickness |
| E | Young's modulus |
| ν | Poisson's ratio |
| ρ | mass density |
| D | flexural rigidity |

---

## 13. Free Spectral Range and the One-FSR Check

```
FSR              = λ² / (2 n L₀)          [× 1000 for pm]
Unambiguous range = FSR / |S|             [°C]
```

**Synthesize** accepts a design only when the whole temperature span stays inside one FSR:
`|S| · (T_max − T_min) < FSR`. The reference temperature must also lie between T_min and
T_max (the Visualization tab needs it). When the FSR check fails, the error gives:

```
L_max   = λ² / (2 n |S| ΔT)                  longest cavity for the requested span
ΔT_max  = FSR / |S|                          widest span for the chosen cavity
window  ≈ [T_ref − b·ΔT_max, T_ref + (1−b)·ΔT_max],  b = (T_ref − T_min)/ΔT
FBW_max = ΔT_max / T_ref[K]                  fractional bandwidth from the reference temperature
```

plus the catalogue radius / cavity pairs of the material with L ≤ L_max. The FSR does not depend
on the radius; the radius only decides which catalogue cavities exist.

---

## 14. Market Matching Criteria

Market Validation uses the **synthesized** design. FPI/BPF products must be made of exactly the
synthesized cavity material and are ranked by

```
score = |ln(L/L0)| + |ln(r/r0)| + 10·gap/λ
```

where `gap` is the distance from the laser line to the product's usable band (filters:
|λ − CWL| ≤ FWHM/2 + CWL tolerance; etalons: coating band; uncoated windows: any λ). Products that
work at the laser are listed first; the 5 closest are shown. For fused silica the LightMachinery
manufacturing profile is added. Lasers: within ±30 nm, closest wavelength then linewidth.
Viewing lenses: coating band contains λ (laser-line V-coats within 1 % of a design line), ranked
by |ln(f/f0)|, lenses at least as wide as the FPI aperture first; same drop-down list as the
FPI and laser products.

---

## Note: bandpass-filter cavity lengths

Both the Newport and the Andover composites use the filter's thin-film spacer as the cavity
(a few hundred nm to ~1.5 µm), so their FSR is about CWL/m and the one-FSR check passes over
the whole rated range. The Andover spacer orders are model estimates (confidence High 10,
Medium 13, Low 16 of 39 filters).

---

## 15. Temperature Measurement (trained model)

The **Temperature Measurement** tab runs the radial-profile network from the standalone sensor app
(`ml/fpi/`, weights in `ml/models/`, copied unchanged). Steps: ring-centre estimate → field
normalisation → radial profiles → network output `y = Δλ/FSR` (clipped to ±0.5) → physics:

```
FSR = λ² / (2 n L),   Δλ = y · FSR
ΔT  = root of  Δλ = λ[(n + dn/dT·ΔT)(1 + αΔT)/n − 1]      (fused silica, L = 2 mm, T_ref = 25 °C)
T   = 25 °C + ΔT,     window = 25 °C ± (FSR/2 in °C)
```

Flags: **low confidence** when fewer than 2 rings fit in the 12.5 mm field
(`rings = 2nL(1 − cos(arctan(12.5/f)))/λ`); **near window edge** when |y| > 0.45 (the other
reading, at y ∓ 1, is shown). Without a reference image the ideal 25 °C reference is rendered
from λ and f. When the synthesized sensor matches the trained design, the reading is also moved
by whole FSRs into the synthesized range T_min–T_max.
