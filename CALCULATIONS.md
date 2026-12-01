# FPI Temperature Sensor — Parameter Calculations

Short reference for every quantity computed by the app.

---

## 1. Sensitivity  S  [pm/°C]

The resonance wavelength of an FPI cavity shifts with temperature via two mechanisms:
thermal expansion of the spacer and the thermo-optic change of its refractive index.

```
S = dΔλ/dT = λ₀ · (α_L + dn/dT / n) · 1000
```

| Symbol | Description | Typical unit |
|--------|-------------|--------------|
| λ₀ | probe / resonance wavelength | nm |
| α_L | linear thermal-expansion coefficient | 1/K |
| dn/dT | thermo-optic coefficient | 1/K |
| n | refractive index at λ₀ | — |

**Example** — Fused Silica at 633 nm:  
`S = 633 × (0.55×10⁻⁶ + 1.1×10⁻⁵/1.457) × 1000 ≈ 5.1 pm/°C`

---

## 2. Full-Scale Output  FSO  [pm]

Total resonance-wavelength shift across the calibrated temperature span:

```
FSO = S · (T_max − T_min)
```

---

## 3. Noise Floor  σ_λ  [pm]

The minimum detectable wavelength shift is obtained by converting the detector voltage noise to an equivalent wavelength noise:

```
Step 1 — detector noise current density:
  i_n = √(i_shot² + i_Johnson² + i_RIN²)   [A/√Hz]
  where
    i_shot   = √(2 q I_dc)
    i_Johnson= √(4 k_B T_K / R_f)
    i_RIN    = I_dc · 10^(RIN_dBHz / 20)
    I_dc     = 0.9 · P_rx   (photocurrent)

Step 2 — voltage noise:
  σ_V = i_n · √BW · R_f   [V]

Step 3 — wavelength noise:
  σ_λ [pm] = σ_V · λ² / (K · V_eff · 4π n L₀) × 10¹²
  where K = 0.9 · P_rx · R_f   (mean detector voltage, V)
        V_eff = effective fringe visibility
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

## 13. Free Spectral Range  FSR  [pm]

Wavelength gap between adjacent FPI resonances:

```
FSR = λ² / (2 n L₀) × 1000   [pm]
```

If the full-range Δλ exceeds the FSR, fringe-order tracking is required.

---

## 14. Market Matching Criteria

A BPF product is listed in Market Validation when **all** of the following hold:

| Criterion | Condition |
|-----------|-----------|
| Material | Product material = selected material |
| Radius | \|r_product − r_selected\| / r_selected < 50 % |
| Wavelength | \|CWL − λ_laser\| ≤ 100 nm |
