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
| Fused silica | Malitson Sellmeier, 1.44402 at 1550 nm | 8.3×10⁻⁶ | 0.55×10⁻⁶ | Fresnel ((n−1)/(n+1))², 0.0330 | 9.76 pm/°C |
| Borofloat 33 | silica Sellmeier + 0.01293, 1.45695 at 1550 nm | 3.0×10⁻⁶ (estimate) | 3.25×10⁻⁶ | Fresnel, 0.0346 | 8.23 pm/°C |
| Composite n_eff=1.45 (Newport BPF) | 1.45 | n_eff·k/λ (1.40×10⁻⁵ at 1550 nm) | 0 (included in dn/dT) | 0.90 (assumed) | 15.0 pm/°C |
| Composite n_eff=2.05 (Newport BPF) | 2.05 | n_eff·k/λ (1.98×10⁻⁵ at 1550 nm) | 0 (included in dn/dT) | 0.90 (assumed) | 15.0 pm/°C |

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
`|S| · (T_max − T_min) < FSR`. Otherwise it reports the widest allowed span and the longest
allowed cavity `L_max = λ² / (2 n |S| (T_max − T_min))`. The reference temperature must also
lie between T_min and T_max (the Visualization tab needs it).

---

## 14. Market Matching Criteria

A BPF product is listed in Market Validation when **all** of the following hold:

| Criterion | Condition |
|-----------|-----------|
| Material | Product material = selected material (Newport 10BPF filters, whose n_eff is not published, are listed under both composites) |
| Radius | \|r_product − r_selected\| / r_selected < 50 % |
| Wavelength | \|CWL − λ_laser\| ≤ 100 nm |

A viewing lens (plano-convex, f = 100–500 mm) is listed when its AR-coating band contains the
laser wavelength; laser-line (V-coat) lenses are listed when the laser is within 1 % of one of
their design lines. The focal-length filter defaults to the viewing-lens focal length chosen in
the Sensor Lab (±2 %).

---

## Known limitation: bandpass-filter cavity lengths

Catalogue cavity lengths are the filters' **substrate thicknesses** (2–7.9 mm). That is correct
for the uncoated glass windows (the whole window is the etalon), but the Fabry–Pérot cavity
of a thin-film bandpass filter (the composites) is its micron-scale spacer layer. With mm-scale
lengths the composite designs fail the one-FSR check even over ~1–2 °C. Use **Custom
parameters** with a shorter cavity (e.g. 0.5 mm, as in the material-specification worked
example) until real spacer thicknesses are added.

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
