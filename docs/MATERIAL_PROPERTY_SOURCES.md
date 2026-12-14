# FPI Sensor Lab: Material Property Sources

Version 2.2 · 14 Dec 2026 · replaces "FPI Sensor Lab: Cavity Material Specifications" (9 Dec 2026) as the source record

This document lists every material property value that the FPI Sensor Lab uses in a calculation, where it sits in the code, and where it comes from. It was checked against the code on `main` at commit `f191c1d` (PR #5), updated for the Andover spacer data (PR #7), updated again in version 2.2 so that every product has every coefficient the calculation uses (section 1.1), and, where a source is online, checked against that source on 14 Dec 2026.

## How to read the status tags

| Tag | Meaning |
| --- | --- |
| **VERIFIED** | Value found in the cited source on 14 Dec 2026 and matches the code. |
| **DERIVED** | Calculated in the code from other listed values; the formula is given. |
| **ASSUMPTION** | Chosen by the project; no published value exists for this part. |
| **UNVERIFIED** | Taken from a project spreadsheet or catalogue copy that was not re-checked online, or the cited source does not fully support it. |
| **NEW** | Added to the site after the 9 Dec document. |
| **CHANGED** | Present in the 9 Dec document but the value, wording or attribution has changed since. |

## 1. Summary

### 1.1 Version 2.2: every coefficient for every product

Before version 2.2 every composite (all Newport and Andover filters) had **α = 0**, with the whole temperature shift folded into an effective dn/dT, and placeholder mechanical constants. Version 2.2 fills every gap:

| What changed | Before | Now | Section |
| --- | --- | --- | --- |
| Composite thermal expansion α | 0 ("included in dn/dT") | Out-of-plane expansion of the spacer film clamped by its substrate, α⊥ = αf + 2νf/(1 − νf)·(αf − αs): **6.30 × 10⁻⁶ /°C** for ZnS spacers (n_eff 1.79, 2.00, 2.05), **8.19 × 10⁻⁵ /°C** for cryolite spacers on crown glass and **8.63 × 10⁻⁵ /°C** on fused silica (n_eff 1.45, 1.47, 1.50, 1.55) | 5.4 |
| Composite dn/dT | n_eff·k/λ | n_eff·(k/λ − α): the rest of the vendor's measured shift, so S = k is unchanged | 5.4 |
| Composite E / ν / ρ | 70 GPa / 0.20–0.25 / 2200–2500 kg/m³, no source | Substrate glass, which is almost all of the laminated part: N-BK7 82 GPa / 0.206 / 2510 kg/m³; fused silica for CWL < 400 nm | 5.4 |
| Fused-silica dn/dT | 8.3 × 10⁻⁶ /°C at every λ | Measured dn/dT(λ) for Corning 7980 (Leviton & Frey 2006): 9.70 × 10⁻⁶ at 400 nm to 8.40 × 10⁻⁶ at 1200 nm, 8.3 × 10⁻⁶ at 1550 nm | 3 |
| Fused-silica ν | 0.17 | 0.16 (Corning) | 3 |
| Borofloat hysteresis note | "518 °C strain point" | 525 °C transformation temperature (SCHOTT); value described as assumed equal to silica | 7 |
| UI | Values shown, sources only in notes | Sensor Lab: "Coefficient sources" table under the material drop-down (value, source or method, status for every coefficient). Visualization tab: the same rows in "Material specifications". Market Validation: a "Coefficients used" line on every product | — |

The sensitivity of every material at 1550 nm is unchanged. Fused silica below 1550 nm is now slightly more sensitive (e.g. 4.17 instead of 3.95 pm/°C at 633 nm). Every remaining assumption is listed in section 8.

### 1.2 Version 2.1 check of the 9 Dec document

**Result of checking the 9 Dec document against the current code.** All of its numbers for fused silica, Borofloat 33 and the two n_eff = 1.45 / 2.05 composites are still the values the code uses (n, dn/dT, α, R, sensitivity, FSR example table). Nothing in it is wrong numerically. Two things in it are now out of date:

1. **CHANGED:** The n_eff = 1.45 and 2.05 composites are now attributed to the **Andover** 2019 standard bandpass catalogue, not to Newport, and are labelled "Composite material with n_eff = …" without a vendor name. The Visualization tab now cites Andover for them too.
2. **CHANGED (PR #7):** The Andover composites no longer use R = 0.90 and the filter thickness as the cavity. Each filter now uses its thin-film spacer, of an order inferred by simulation in "Andover_Type2_spacer_data.xlsx", with R derived from its finesse (section 5.2).
3. **NEW:** The site now also has five Newport composites (n_eff = 1.47, 1.50, 1.55, 1.79, 2.00), a per-material hysteresis default, two new fused-silica product lines (Edmund Optics uncoated windows and LightMachinery coated etalons), and an Assumptions tab. None of these are in the 9 Dec document.

**Things that were never documented and are documented here for the first time:** the mechanical constants E, ν and ρ (used only for the diaphragm-resonance check), the custom-material defaults, and the constants of the trained temperature model.

**Problems found in version 2.1** (details in section 9; the struck items are fixed in 2.2):

- ~~Fused-silica Poisson's ratio in the code is 0.17; Corning lists 0.16.~~
- The hysteresis default (≤ 0.14 % FS) is a detection bound from proxy experiments, not a measured value for these parts. Two of its four sources support it only weakly.
- Newport says its n* is for angle tuning only; the lab also uses it as the cavity index.
- ~~Fused-silica dn/dT = 8.3 × 10⁻⁶ /°C is a 1550 nm value but is used at every wavelength.~~
- ~~Borofloat 33's "518 °C strain point" is not in the SCHOTT sheet the site cites.~~

## 2. Equations that use these values

All values enter through these equations (implemented in `core/temperature.py`, `core/databases.py` and the simulator `assets/fpi_simulator/index.html`):

```
n(T)  = n + (dn/dT)·ΔT                      L(T) = L·(1 + α·ΔT)
Δλ    = λ[(n + Δn)(1 + αΔT)/n − 1]  ≈  S·ΔT,   S = λ(dn/dT / n + α)
FSR   = λ² / (2 n L)                         unambiguous range = FSR / S
Airy  I = 1 / (1 + F sin²(δ/2)),  F = 4R/(1 − R)²,  finesse = π√R / (1 − R)
Fresnel R = ((n − 1)/(n + 1))²  (one bare face, normal incidence, in air)
Diaphragm f₁ = (10.21 / 2πr²)·√(D / ρh),  D = E h³ / (12(1 − ν²))
```

## 3. Fused silica

Code: `TEMP_MATERIALS["Fused Silica"]` and `n_fused_silica()` in `core/databases.py`; `silica` in the simulator; `ml/fpi/physics.py`.

| Property | Value in code | Source | Status |
| --- | --- | --- | --- |
| Refractive index n(λ) | Malitson Sellmeier: B = 0.6961663, 0.4079426, 0.8974794; C = 0.0684043, 0.1162414, 9.896161 µm. n = 1.44402 at 1550 nm, 1.45840 at 589.3 nm | Malitson 1965 [1] | VERIFIED (unchanged) |
| dn/dT(λ) | Linear interpolation of 9.70, 9.12, 8.86, 8.69, 8.60, 8.52, 8.48, 8.40 × 10⁻⁶ /°C at 400, 500, …, 1000, 1200 nm and 8.30 × 10⁻⁶ at 1550 nm; constant outside 400–1550 nm. `FS_DNDT_TABLE`, `dndT_fused_silica()` | Leviton & Frey 2006 [18], Table 6, Corning 7980 at 295 K (±2 × 10⁻⁸ /K); 1550 nm point from Rego 2023 [2] (8.16–8.53 × 10⁻⁶ at 1.55 µm, 293 K) | **CHANGED in 2.2**, VERIFIED. Outside 400–1550 nm the end value is held (ASSUMPTION A5) |
| dn/dT band for the sensitivity range | dn/dT(λ) × (8.16/8.30 … 8.53/8.30) → S = 9.61–10.01 pm/°C at 1550 nm | Rego 2023 [2] spread of four silica glasses | VERIFIED at 1550 nm; scaled to other λ |
| Thermal expansion α | 0.55 × 10⁻⁶ /°C | Corning HPFS 7980 [3]: 0.52 (5–35 °C), 0.57 (0–200 °C) ppm/°C; 0.55 chosen between them | VERIFIED source values; 0.55 is a chosen mid value |
| Face reflectivity R | 0.0330 at 1550 nm = Fresnel R from n(λ); recalculated at each λ | Fresnel equation [8] | DERIVED. Uncoated faces is an ASSUMPTION |
| Sensitivity S at 1550 nm | 9.76 pm/°C | from the above | DERIVED |
| Young's modulus E | 73.0 GPa | Corning HPFS brochure [3]: 73 GPa | **NEW to this doc**, VERIFIED |
| Poisson's ratio ν | 0.16 | Corning HPFS brochure [3]: 0.16 | **CHANGED in 2.2** (was 0.17), VERIFIED |
| Density ρ | 2201 kg/m³ | Corning HPFS brochure [3]: 2.20 g/cm³ | **NEW to this doc**, VERIFIED |
| Hysteresis default | ≤ 0.14 % FS | Zhang et al. 2021 [11], see section 7 | **NEW**, ASSUMPTION (detection bound from a proxy sensor) |

## 4. Borofloat 33

Code: `TEMP_MATERIALS["Borofloat 33"]`, `n_borofloat33()`, `BOROFLOAT_N_OFFSET` in `core/databases.py`; `borofloat` in the simulator.

| Property | Value in code | Source | Status |
| --- | --- | --- | --- |
| n at 589.3 nm (anchor) | 1.47133 | SCHOTT Borofloat 33 technical details [4] lists 1.47133 at 589.3 nm | VERIFIED |
| Refractive index n(λ) | Silica Sellmeier + 0.012927 → 1.45695 at 1550 nm | Anchor above + Malitson dispersion | ASSUMPTION (Borofloat's own dispersion n_F − n_C = 71.4 × 10⁻⁴ is ~6 % larger than silica's; ≈ ±0.001 in n, < 0.1 % in S) |
| dn/dT | 3.0 × 10⁻⁶ /°C | None. SCHOTT publishes no dn/dT (re-checked 14 Dec) | **ASSUMPTION** (engineering estimate, largest single uncertainty) |
| dn/dT band for the sensitivity range | 1.0–5.0 × 10⁻⁶ /°C → S = 6.10–10.36 pm/°C at 1550 nm | Project estimate | ASSUMPTION |
| Thermal expansion α | 3.25 × 10⁻⁶ /°C | SCHOTT datasheet [4]: α(20–300 °C) = 3.25 × 10⁻⁶ K⁻¹, ISO 7991 | VERIFIED |
| Face reflectivity R | 0.0346 at 1550 nm (Fresnel from n(λ)) | Fresnel equation [8] | DERIVED. Uncoated faces is an ASSUMPTION |
| Sensitivity S at 1550 nm | 8.23 pm/°C | from the above | DERIVED |
| Young's modulus E | 64.0 GPa | SCHOTT [4]: 64 kN/mm² (DIN 13316) | **NEW to this doc**, VERIFIED |
| Poisson's ratio ν | 0.20 | SCHOTT [4]: 0.2 | **NEW to this doc**, VERIFIED |
| Density ρ | 2230 kg/m³ | SCHOTT [4]: 2.23 g/cm³ at 25 °C | **NEW to this doc**, VERIFIED |
| Hysteresis default | ≤ 0.14 % FS (silica bound reused) | Zou et al. 2012 [12] + silica bound | **NEW**, ASSUMPTION; weakly supported (section 7) |
| Temperature quoted in the hysteresis note | 525 °C transformation temperature T_g | SCHOTT [4] | **CHANGED in 2.2** (was an unsourced 518 °C strain point), VERIFIED |

## 5. Composite cavities (thin-film bandpass filters)

### 5.1 Values shared by every composite

Code: `BPF_SHIFT_NM_PER_C`, `BPF_SHIFT_RANGE_NM_PER_C`, `material_optics()` in `core/databases.py`.

| Property | Value in code | Source | Status |
| --- | --- | --- | --- |
| Centre-wavelength temperature shift k | 0.015 nm/°C | Newport: "0.01 to 0.02 nm/°C" for the whole 10BPF family [5] (checked on the 10BPF10-800 page); 0.015 is the middle | Range VERIFIED; 0.015 is an ASSUMPTION. Sign and linearity are not published by Newport and are ASSUMED positive and linear |
| k band for the sensitivity range | 0.010–0.020 nm/°C → S = 10–20 pm/°C | Newport [5] | VERIFIED |
| Thermal expansion α | α⊥ of the spacer film on its substrate, per filter (section 5.4) | Takahashi [15], Kim & Hwangbo [19]; film and substrate values in 5.4 | **CHANGED in 2.2** (was 0), DERIVED from published bulk values and ASSUMPTIONS A15–A17 |
| Effective dn/dT | n_eff · (k/λ − α) (e.g. −9.32 × 10⁻⁵ /°C for n_eff = 1.47 at 808 nm; +2.51 × 10⁻⁵ /°C for n_eff = 2.05 at 808 nm) | Chosen so S = λ(dn/dT/n + α) = k exactly | **CHANGED in 2.2**, DERIVED |
| Operating temperature range | −50 to +100 °C (warning above it) | Newport [5] | VERIFIED |
| Reversible below | 125 °C (warning above it) | Omega Optical [13]: "below about 125 C, wavelength shifts are fully reversible"; annealing shifts 125–550 °C | **NEW**, VERIFIED |

### 5.2 Andover composites, n_eff = 1.45 and 2.05 (**CHANGED** attribution and, in PR #7, cavity model)

Code: `_AND_SPECS`, `core/data/andover_spacers.csv` (from the project sheet "Andover_Type2_spacer_data.xlsx", Dec 2026), `ANDOVER_PRODUCTS` and the "Andover composites" loop in `core/databases.py`. In the Visualization tab they are handed over as an injected material with the selected filter's R (the standalone `bpf145` / `bpf205` options keep R = 0.90 as a placeholder).

Andover publishes CWL, FWHM, minimum transmission, n* and thickness, but **not** the spacer material, index, order or thickness. The spacer sheet reconstructs them by characteristic-matrix simulation of a two-cavity design (HL)ᵖH [spacer] H(LH)ᵖ with ZnS (Sellmeier, bulk) and cryolite (n = 1.35), cemented between n = 1.52 glass, s/p averaged, n* taken from the 10° angle shift. The order m whose simulated n* is closest to the catalogue n* is used.

| Property | n_eff = 1.45 | n_eff = 2.05 | Source | Status |
| --- | --- | --- | --- | --- |
| Effective index n_eff | 1.45 | 2.05 | Andover 2019 Standard Bandpass catalogue (as entered in `_AND_SPECS`: 12 filter types at 1.45, 27 at 2.05, each in 12.5 / 25 / 50 mm) [6] | **CHANGED** (was cited as Newport laser-line page). UNVERIFIED: Andover's current online selection guide gives the angle formula but no n* numbers |
| Catalogue columns in the spacer sheet | CWL, FWHM, min. T, n*, thickness, part numbers | same | Andover_2.pdf extract [6] | Checked: all 39 rows identical to `_AND_SPECS` |
| Spacer material / index n_s | cryolite Na₃AlF₆, 1.35 | ZnS, 2.27–2.43 (Sellmeier at CWL) | Spacer sheet [17] | **NEW**, ASSUMPTION (inferred; Andover does not publish it). Only the ZnS / cryolite pair reaches n* = 1.45 and 2.05 in the sheet's model |
| Spacer order m | 3–6 | 1–4 | Spacer sheet, n*-matched order [17] | **NEW**, ASSUMPTION. Confidence High 10, Medium 13, Low 16 of 39 (Low where the bandwidth-matched order disagrees) |
| Physical spacer thickness d | m·CWL/(2 n_s): 600–809 nm per cavity | m·CWL/(2 n_s): 100–1467 nm per cavity | Spacer sheet [17] | DERIVED from an ASSUMPTION; shown in Market Validation only |
| Cavity length L₀ used | m·CWL/(2 n_eff), 0.56–0.75 µm | m·CWL/(2 n_eff), 0.12–1.63 µm | Same optical thickness m·CWL/2 written at n_eff | **CHANGED** (was the filter thickness 5.4–7.9 mm), DERIVED |
| Finesse | CWL/(m·FWHM) | same | Equivalent single-cavity model (FSR ≈ CWL/m) | **NEW**, DERIVED |
| Face reflectivity R | 0.731–0.973 per filter (median shown in the Theory table) | 0.901–0.994 per filter | from finesse = π√R/(1 − R); the filter nearest the laser (or matching L₀) is used | **CHANGED** (was 0.90 assumed), DERIVED from an ASSUMPTION |
| Part thickness (diaphragm check only) | 5.4–6.9 mm | 5.9–7.9 mm | Andover catalogue | VERIFIED against the catalogue extract |
| E / ν / ρ | substrate glass, section 5.4 | substrate glass, section 5.4 | SCHOTT N-BK7 [21] / Corning [3] | **CHANGED in 2.2**, VERIFIED values; glass type ASSUMED (A16) |
| Hysteresis default | ≤ 0.14 % FS | ≤ 0.14 % FS | Section 7 | **NEW**, ASSUMPTION |

**Check of the spacer sheet (PR #7).** The thicknesses follow d = m·CWL/(2 n_s) in every row. An independent characteristic-matrix calculation of the sheet's stated design reproduced its model n* and FWHM to within 0.01–0.11 in n* and about 10 % in FWHM for five spot-checked filters (633FS01, 405FS05, 577FS05, 514FS01, 550FS10); the largest difference is in a Low-confidence row. The sheet is a consistent model estimate, not manufacturer data: measuring n* (tilt a filter by 10–15°) or asking Andover for the design would confirm the orders.

### 5.3 Newport composites, n_eff = 1.47, 1.50, 1.55, 1.79, 2.00 (**NEW**)

Code: `core/data/newport_bpf.csv` (from the project sheet "Newport_BPF_effective_index.xlsx", Dec 2026), `_load_newport()` and the "Newport composites" loop in `core/databases.py`. 60 filter models, of which 17 were confirmed on Newport's product pages and 43 come from Newport's catalogue table only (column `verified` in the CSV).

| Property | Value in code | Source | Status |
| --- | --- | --- | --- |
| Effective index n* (n_eff) | per model, see table below | Newport catalogue table [7] + product pages [5] | VERIFIED for 17 models (spot check 10BPF10-800: n* = 1.47 ✓); UNVERIFIED (catalogue only) for 43 |
| CWL, FWHM, tolerances, min. peak T | per model | Newport catalogue / product pages [5][7] | as above |
| Spacer order m | 1 | Project choice | ASSUMPTION |
| Cavity length L₀ | CWL / (2 n_eff), 0.10–0.31 µm | Derived from m = 1 | DERIVED from an ASSUMPTION |
| Finesse | CWL / FWHM (FSR ≈ CWL for m = 1) | Equivalent single-cavity model | DERIVED |
| Face reflectivity R | from finesse = π√R / (1 − R), per filter; the filter nearest the laser (or matching L₀) is used | Newport does not publish R | DERIVED from an ASSUMPTION. All 60 CSV values re-computed and match |
| Part thickness (diaphragm check only) | 0.25 in., or 0.30 in. for 10BPF10 310–400 nm when the page was not read | Newport product pages | VERIFIED for read pages; the rest ASSUMED |
| E / ν / ρ | substrate glass, section 5.4 | SCHOTT N-BK7 [21] / Corning [3] | **CHANGED in 2.2**, VERIFIED values; glass type ASSUMED (A16) |
| Spacer film | cryolite for n_eff 1.47, 1.50, 1.55; ZnS for 1.79, 2.00 | By analogy with the Andover spacer sheet (n* < 1.7 → low-index spacer) | **NEW in 2.2**, ASSUMPTION (A17); Newport does not publish it. Newport's pages confirm "scribed and laminated soft coating construction" [27], i.e. ZnS / cryolite-type evaporated coatings |
| Hysteresis default | ≤ 0.14 % FS | Section 7 | ASSUMPTION |

| n_eff | Models | CWL band (nm) | Confirmed on product page | R range (m = 1) | R shown at 1550 nm in the Theory table |
| --- | --- | --- | --- | --- | --- |
| 1.47 | 10BPF10-800, -850, -900 | 800–900 | 1 of 3 | 0.953–0.966 | 0.9657 |
| 1.50 | 10BPF10-310 to -450; 10BPF25-550 to -750 | 310–750 | 9 of 20 | 0.867–0.933 | 0.9006 |
| 1.55 | 10BPF25-400 | 400 | 1 of 1 | 0.822 | 0.8220 |
| 1.79 | 10BPF70-400 to -750 | 400–750 | 1 of 8 | 0.581–0.747 | 0.7466 |
| 2.00 | 10BPF10-460 to -750; 10BPF25-450, -500 | 450–750 | 5 of 28 | 0.840–0.953 | 0.9470 |

Sensitivity is 15.0 pm/°C (10–20 pm/°C band) for every composite, because S = k by construction.

### 5.4 Thermal expansion, dn/dT and mechanical constants of the composites (**NEW in 2.2**)

Code: `SPACER_FILMS`, `FILTER_SUBSTRATES`, `alpha_perp()`, `_stack_fields()` and `material_optics()` in `core/databases.py`; `A_PERP` and the injected material in `assets/fpi_simulator/index.html`.

**Method.** The cavity of a thin-film filter is its spacer layer. A thin film is clamped in-plane by its much thicker substrate, so when heated it can only grow through its thickness, and Poisson's effect adds to that growth when the film expands more than the substrate. The out-of-plane strain per kelvin is

```
α⊥ = αf + 2νf/(1 − νf) · (αf − αs)          (Takahashi 1995 [15]; Kim & Hwangbo 2004 [19])
```

with αf, νf the film's linear expansion and Poisson ratio and αs the substrate's expansion. The lab uses α = α⊥ of the spacer. Newport's measured shift k stays the anchor for the total, so dn/dT is what is left of it:

```
dn/dT = n_eff · (k/λ − α)        ⇒   S = λ(dn/dT/n_eff + α) = k exactly
```

So the sensitivity, the calibration and every result that depends on S are unchanged from version 2.1. What changes is the split between index change and cavity growth, which the Visualization tab shows ("from index change" / "from expansion") and which sets how the cavity's optical length n·L moves.

**Values used.** Neither vendor publishes film data, so bulk values are used.

| Quantity | Value used | Source | Status |
| --- | --- | --- | --- |
| ZnS αf | 6.65 × 10⁻⁶ /K | Bulk CVD ZnS: 6.5 × 10⁻⁶ /K at 273 K (Crystran [22]), 6.8 × 10⁻⁶ /K (Coherent [23]) | VERIFIED (bulk); film value ASSUMED equal (A15) |
| ZnS νf | 0.28 | 0.28 (Crystran [22]), 0.27 (Coherent [23]), 0.28–0.29 (Tydex [24]) | VERIFIED (bulk) |
| ZnS bulk dn/dT (cross-check only) | +5.4 × 10⁻⁵ /K at 633 nm | Tydex MS-ZnS [24] | VERIFIED |
| Cryolite αf | 5.2 × 10⁻⁵ /K (band 4.6–5.8 × 10⁻⁵) | Bulk α-cryolite volume expansion at 298 K: 1.39 × 10⁻⁴ /K (Dolejš & Baker 2006 [25]) and 1.73 × 10⁻⁴ /K from the fit of Gheribi et al. 2017 [26] (fit range 300–836 K); linear = volume / 3 | Source values VERIFIED; 5.2 × 10⁻⁵ is the mid value; film value ASSUMED equal (A15) |
| Cryolite νf | 0.25 | No published value | ASSUMPTION (A15) |
| Substrate, CWL ≥ 400 nm | N-BK7: αs = 7.1 × 10⁻⁶ /K, E = 82 GPa, ν = 0.206, ρ = 2510 kg/m³ | SCHOTT N-BK7 data via Crystran [21] | Values VERIFIED; glass type ASSUMED (A16): neither vendor names it; n = 1.52 crown glass is what the Andover spacer sheet also assumed |
| Substrate, CWL < 400 nm | Fused silica: αs = 0.55 × 10⁻⁶ /K, E = 73 GPa, ν = 0.16, ρ = 2201 kg/m³ | Corning [3] | Values VERIFIED; glass type ASSUMED (A16): crown glass absorbs in the UV |
| Spacer film per product | Andover: from the spacer sheet [17]; Newport: n* < 1.7 → cryolite, else ZnS | Sections 5.2 / 5.3 | ASSUMPTION (A8, A17) |

**Results.**

| Composite | Spacer film | Substrate | α used [/°C] | dn/dT at mid-band | E / ν / ρ |
| --- | --- | --- | --- | --- | --- |
| n_eff = 1.45 (Andover) | cryolite | fused silica (9 of 36 parts, CWL < 400 nm), N-BK7 (rest) | 8.63 × 10⁻⁵ / 8.19 × 10⁻⁵ | −6.96 × 10⁻⁵ at 441.6 nm | substrate glass |
| n_eff = 1.47 (Newport) | cryolite | N-BK7 | 8.19 × 10⁻⁵ | −9.45 × 10⁻⁵ at 850 nm | 82 GPa / 0.206 / 2510 kg/m³ |
| n_eff = 1.50 (Newport) | cryolite | fused silica (9 of 20, CWL < 400 nm), N-BK7 | 8.63 × 10⁻⁵ / 8.19 × 10⁻⁵ | −6.80 × 10⁻⁵ at 410 nm | substrate glass |
| n_eff = 1.55 (Newport) | cryolite | N-BK7 | 8.19 × 10⁻⁵ | −6.89 × 10⁻⁵ at 400 nm | 82 GPa / 0.206 / 2510 kg/m³ |
| n_eff = 1.79 (Newport) | ZnS | N-BK7 | 6.30 × 10⁻⁶ | +3.35 × 10⁻⁵ at 600 nm | 82 GPa / 0.206 / 2510 kg/m³ |
| n_eff = 2.00 (Newport) | ZnS | N-BK7 | 6.30 × 10⁻⁶ | +3.74 × 10⁻⁵ at 600 nm | 82 GPa / 0.206 / 2510 kg/m³ |
| n_eff = 2.05 (Andover) | ZnS | N-BK7 | 6.30 × 10⁻⁶ | +3.14 × 10⁻⁵ at 694.3 nm | 82 GPa / 0.206 / 2510 kg/m³ |

The α and dn/dT used are those of the selected filter (the one matching the cavity length, or nearest the laser line), at the laser wavelength. The Theory table shows them at 1550 nm.

**Cross-checks** (bottom-up, independent of k):

- ZnS spacer at 633 nm: S = λ(dn/dT/n_s + α⊥) = 633 nm × (5.4 × 10⁻⁵ / 2.35 + 6.3 × 10⁻⁶) = **18.5 pm/°C**, inside Newport's 10–20 pm/°C. The k-anchored split gives dn/dT/n = 1.74 × 10⁻⁵ against 2.30 × 10⁻⁵ for bulk ZnS, a reasonable match for a porous evaporated film.
- Cryolite spacer: no published dn/dT. The Lorentz–Lorenz relation with the bulk volume expansion β gives dn/dT ≈ −(n² − 1)(n² + 2)/(6n) · β = −5.4 to −6.7 × 10⁻⁵ /K. The k-anchored split gives a spacer dn_s/dT ≈ n_s(k/λ − α⊥) ≈ −8.6 × 10⁻⁵ /K at 633 nm: same sign and order of magnitude. Bottom-up S ≈ 633 × (−6 × 10⁻⁵/1.35 + 8.19 × 10⁻⁵) ≈ 24 pm/°C, a little above the 10–20 pm/°C specification, which suggests the real film expands less than bulk cryolite (porous films, epoxy-laminated cover glass). This makes α for cryolite spacers the least certain value in the lab; S does not depend on it.

**What it does not cover.** The mirror layers also expand and change index; the equivalent single-cavity model puts everything in the spacer. The epoxy lamination and cover glass add constraint that the formula ignores. Both are absorbed by anchoring the total to k.

## 6. Other values used in calculations

### 6.1 Custom material defaults

Code: `_mat()` in `core/temperature.py`; simulator custom fields.

| Property | Default | Status |
| --- | --- | --- |
| n, dn/dT, α, R | Sensor Lab: 1.5, 1.0 × 10⁻⁵ /K, 1.0 × 10⁻⁶ /K, 0.04. Visualization: 1.45, 8.3 × 10⁻⁶, 0.55 × 10⁻⁶, 0.033 (silica-like) | User input; defaults are placeholders |
| E / ν / ρ | 70 GPa / 0.20 / 2200 kg/m³ | ASSUMPTION (not editable) |

### 6.2 Catalogue fused-silica products (**NEW**, Market Validation only)

These do not change the fused-silica calculation, which keeps the uncoated-face Fresnel R.

| Product | Material values | Source | Status |
| --- | --- | --- | --- |
| Edmund Optics uncoated windows 63-107, 15-308, 25-249 | Corning 7980 fused silica, uncoated, 2 mm thick | Edmund Optics product pages (Dec 2026) | UNVERIFIED (not re-checked) |
| LightMachinery solid etalons (28 parts, OP-8565, OP-1853, OP-7423, OP-13104) | HPFS 7980 / fused silica; equivalent R from typical finesse: 2.5 → 0.306, 6 → 0.596, 30 → 0.901, 35 → 0.914, 40 → 0.925, 43 → 0.930, 47 → 0.935 | `core/data/fused_silica_etalons.csv` from "fused_silica_solid_etalons_off_the_shelf.xlsx" [10] | Finesse UNVERIFIED (from the sheet); R DERIVED |

### 6.3 Trained temperature model (Temperature Measurement tab)

`ml/fpi/physics.py` uses dn/dT = 8.3 × 10⁻⁶ /°C, α = 0.55 × 10⁻⁶ /°C and the Malitson Sellmeier, with a 2 mm cavity. These are the constants the model was trained with (dataset generator) and are left unchanged, because the model's dataset defines them. The lab's fused-silica dn/dT now varies with λ (section 3) and equals 8.3 × 10⁻⁶ at 1550 nm; at shorter wavelengths the lab's value is up to 17 % higher than the training constant.

### 6.4 Coverage: every product line and where its coefficients come from (**NEW in 2.2**)

The Market Validation tab shows a "Coefficients used" line on every product, and the Sensor Lab shows the full table under "Coefficient sources".

| Product line | Parts | Lab material | n | dn/dT | α | R | E / ν / ρ |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Alluxa single-band BPF | 12 | Fused silica (310 nm) or Borofloat 33 | Sections 3 / 4 | Sections 3 / 4 | Sections 3 / 4 | Fresnel (glass-plate model) | Corning / SCHOTT |
| Edmund Optics uncoated windows | 3 | Fused silica | Malitson | Leviton & Frey / Rego | Corning | Fresnel | Corning |
| LightMachinery solid etalons | 28 | Fused silica (HPFS 7980) | Malitson | Leviton & Frey / Rego | Corning | Fresnel in the calculation; coating's equivalent R from finesse listed | Corning |
| Newport 10BPF | 60 | Composites 1.47–2.00 | Newport n* | n_eff(k/λ − α) | α⊥ layer stack | from finesse | substrate glass |
| Andover Type 2 | 117 (39 × 3 sizes) | Composites 1.45 / 2.05 | Andover n* | n_eff(k/λ − α) | α⊥ layer stack | from finesse | substrate glass |

No product is left with a zero or placeholder coefficient. The remaining assumptions are in section 8.

## 7. Hysteresis default (**NEW**)

Code: `HYST_BOUND_PCT_FS = 0.14` and `HYST_SRC_*` in `core/databases.py`; default of the "Hysteresis [% FS]" input in the Sensor Lab.

No vendor publishes a hysteresis value for any of these parts (the Newport sheet lists it under "NOT published"). The site uses the detection limit of the best published test as an upper bound:

0.02 nm readout resolution / (≈ 14 pm/°C × 1000 °C) ≈ 0.14 % FS.

| Material | Basis | What the source actually says (checked 14 Dec) | Strength |
| --- | --- | --- | --- |
| Fused silica | Zhang et al. 2021 [11] | No thermal hysteresis 100–1100 °C at 0.02 nm OSA resolution; sensitivity 12.5–15.2 pm/°C. One first-cycle 0.2 nm heating/cooling gap at 900 °C, gone after a repeat cycle. The cavity is a hollow-core (air-gap) silica fibre, not a solid silica plate | Proxy: same glass, different cavity type |
| Borofloat 33 | Zou et al. 2012 [12] + silica bound | Borosilicate cavity on a fibre tip, calibrated 3 times from room temperature to 75 °C. The paper does not mention hysteresis or give repeatability numbers | **Weak**: the bound is effectively the silica value reused |
| Composites | Omega Optical [13]; Stolberg-Rohr & Hawkins 2015 [14] | Omega: shifts fully reversible below ~125 °C. Stolberg-Rohr: no residual thermal hysteresis after stepped heating 20–200 °C (mid-IR filters, not Newport/Andover; no repeated cycling) | Proxy. The project's own Newport sheet (assumption A2) warns that epoxy-laminated soft-coated filters can show hysteresis and humidity drift |

Treat 0.14 % FS as an optimistic placeholder until each part is cycled in a temperature chamber.

## 8. Assumptions register

| # | Assumption | Affects | Since |
| --- | --- | --- | --- |
| A1 | Borofloat 33 dn/dT = 3.0 × 10⁻⁶ /°C (band 1–5 × 10⁻⁶) | Δλ, ΔT, S (6.1–10.4 pm/°C) | 9 Dec |
| A2 | Borofloat dispersion = silica dispersion shifted to SCHOTT's 589.3 nm index | n (±0.001) | 9 Dec |
| A3 | Glass faces uncoated; R = Fresnel | Finesse, fringe contrast | 9 Dec |
| A4 | Coefficients constant with temperature (linear model) | Δλ at range ends | 9 Dec |
| A5 | Fused-silica dn/dT: measured curve 400–1550 nm, held constant outside it | S below 400 nm and above 1550 nm | **CHANGED in 2.2** (was the 1550 nm value at every λ) |
| A6 | Composite k = 0.015 nm/°C, positive, linear, same for every model | Δλ, ΔT (up to ±33 %) | 9 Dec |
| A7 | Composite total shift anchored to k; α from the layer stack, dn/dT = n_eff(k/λ − α) | Split of S between index and expansion; Δn slider | **CHANGED in 2.2** (was α = 0) |
| A8 | Andover composites: spacer material and order inferred by thin-film simulation (spacer sheet); one equivalent cavity of that order, R from CWL/(m·FWHM) | R, L₀, FSR | **CHANGED** in PR #7 (was R = 0.90, cavity = filter thickness) |
| A9 | Newport composites: one equivalent cavity, spacer order m = 1, R from CWL/FWHM | R, L₀, FSR | **NEW** |
| A10 | n* (Newport's angle-tuning index) used as the cavity index | FSR, effective dn/dT | **NEW** |
| A11 | Hysteresis default ≤ 0.14 % FS for every material | Virtual calibration hysteresis | **NEW** |
| A12 | E, ν, ρ of the custom material (70 GPa, 0.20, 2200 kg/m³) | Diaphragm resonance only | **CHANGED in 2.2**: composites now use their substrate glass |
| A13 | Reference temperature 25 °C (Newport specifies at 23 °C) | Absolute CWL only | **NEW** |
| A14 | Constant pressure, freely expanding cavity, no mounting strain | Δλ | 9 Dec |
| A15 | Thin-film spacer properties equal bulk values; cryolite νf = 0.25 (none published) | Composite α and the dn/dT split (not S) | **NEW in 2.2** |
| A16 | Filter substrate: N-BK7 for CWL ≥ 400 nm, fused silica below (vendors do not name it) | Composite α (±0.3 × 10⁻⁶ for ZnS), E / ν / ρ | **NEW in 2.2** |
| A17 | Newport spacer film from n*: < 1.7 cryolite, otherwise ZnS (n_eff = 1.79 is the least certain) | Composite α and the dn/dT split | **NEW in 2.2** |
| A18 | Borofloat 33 dn/dT = 3.0 × 10⁻⁶ /°C remains an estimate: no published value found in SCHOTT data or the literature (searched again 14 Dec 2026) | as A1 | **re-checked in 2.2** |

## 9. Discrepancies found and suggested fixes

These were found during the version 2.1 check. Items 1, 3, 4, 6 and 7 are fixed in version 2.2.

1. ~~**Fused-silica Poisson's ratio:** code 0.17, Corning 0.16 [3].~~ Fixed in 2.2: 0.16.
2. ~~**Visualization tab cites Newport for n_eff 1.45 / 2.05.**~~ Fixed in PR #7: the simulator now cites Andover and uses the selected filter's R.
3. ~~**Borofloat strain point 518 °C.**~~ Fixed in 2.2: the note cites T_g = 525 °C.
4. ~~**Fused-silica dn/dT at visible wavelengths.**~~ Fixed in 2.2: dn/dT(λ) from Leviton & Frey [18] (8.80 × 10⁻⁶ at 633 nm; S rises from 3.95 to 4.17 pm/°C there).
5. **n* used as the cavity index:** the project's Newport sheet says n* is for angle tuning only and does not describe the spacer. The temperature sensitivity is unaffected (S = k). The FSR is set by the optical thickness m·CWL/2, so it does not depend on this choice, but the L₀ displayed for both Newport and Andover composites is the length at n_eff, not the physical spacer thickness (for Andover the physical d is also shown).
9. **Andover spacer orders are inferred**, with Low confidence for 16 of 39 filters, mostly the 1 nm FWHM laser-line filters and the near-IR filters. The FSR (≈ CWL/m) and R depend on m.
6. ~~**Hysteresis sources.**~~ Fixed in 2.2: the Borofloat value is described as assumed equal to silica.
7. ~~**Reference typo "Takashashi".**~~ Fixed in 2.2.
8. **Andover n_eff values** could not be re-checked online (the current Andover selection guide gives no n* numbers). Keep the 2019 catalogue PDF with the project files as the record.

## 10. References

Checked on 14 Dec 2026 unless marked.

1. I. H. Malitson, "Interspecimen Comparison of the Refractive Index of Fused Silica," *J. Opt. Soc. Am.* 55, 1205 (1965). https://www.doi.org/10.1364/JOSA.55.001205. Sellmeier coefficients (not re-fetched; coefficients are the standard published set).
2. G. Rego, "Temperature Dependence of the Thermo-Optic Coefficient of SiO₂ Glass," *Sensors* 23(13), 6023 (2023). https://www.mdpi.com/1424-8220/23/13/6023. dn/dT 8.16–8.53 × 10⁻⁶ at 1.55 µm, 293 K.
3. Corning, *HPFS® Fused Silica, all grades* brochure (2025-11). https://www.corning.com/media/worldwide/csm/documents/HPFS_Product_Brochure_All_Grades_2025_11.pdf. CTE 0.52 / 0.57 ppm/°C, E = 73 GPa, ν = 0.16, ρ = 2.20 g/cm³. (The 9 Dec document cited https://www.corning.com/media/worldwide/csm/documents/HPFS_7980_Germicidal_Irradiation.pdf for the CTE.)
4. SCHOTT, *BOROFLOAT® 33* technical data sheet (https://www.edmundoptics.com/ViewDocument/schott-borofloat-technical-data-sheet-english.pdf) and technical details page (https://www.schott.com/en-us/products/borofloat/technical-details). n = 1.47133 at 589.3 nm, n_F − n_C = 71.4 × 10⁻⁴, α = 3.25 × 10⁻⁶ K⁻¹ (20–300 °C), E = 64 GPa, ν = 0.2, ρ = 2.23 g/cm³, T_g = 525 °C. No dn/dT.
5. Newport (MKS), 10BPF bandpass filter product pages, e.g. https://www.newport.com/p/10BPF10-800: n* = 1.47, 0.01–0.02 nm/°C, −50 to 100 °C, 0.25 in. thick.
6. Andover Corporation, *Standard Bandpass Filters* catalogue (2019), https://www.andovercorp.com/products/bandpass-filters/. n_eff 1.45 / 2.05 per filter type (not re-checked).
7. Newport catalogue table (Japan edition), https://newport-japan.jp/product/download-pdf/id/338, compiled in the project sheet "Newport_BPF_effective_index.xlsx" (Dec 2026).
8. E. Hecht, *Optics*, 5th ed., Pearson (2017), ch. 9. Airy function, finesse, Fresnel reflectance.
9. H. A. Macleod, *Thin-Film Optical Filters*, 4th ed., CRC Press (2010). Quarter-wave stack reflectance.
10. LightMachinery solid fused-silica and metal-coated etalons: https://lightmachinery.com/optics-catalog/etalons-fused-silica/, https://lightmachinery.com/optics-catalog/etalons-metal-coated/, compiled in "fused_silica_solid_etalons_off_the_shelf.xlsx" (Dec 2026; not re-checked).
11. Z. Zhang, B. Xu, M. Zhou, W. Bao, X. Xu, Y. Wang, J. He, Y. Wang, "Hollow-Core Fiber-Tip Interferometric High-Temperature Sensor Operating at 1100 °C with High Linearity," *Micromachines* 12, 234 (2021). https://www.mdpi.com/2072-666X/12/3/234
12. Y. Zou et al., "Miniature fiber optic temperature sensor for concrete structural health monitoring," *Proc. SPIE* 8345, 83454V (2012). https://doi.org/10.1117/12.915265
13. Omega Optical, "Temperature effects on filter performance." https://omega-optical.com/?p=44352
14. T. K. Stolberg-Rohr, G. J. Hawkins, "Spectral design of temperature-invariant narrow bandpass filters for the mid-infrared," *Opt. Express* 23(1), 580–596 (2015). https://doi.org/10.1364/OE.23.000580
15. H. Takahashi, "Temperature stability of thin-film narrow-bandpass filters produced by ion-assisted deposition," *Appl. Opt.* 34(4), 667–675 (1995). Film-thickness expansion and the α = 0 choice (not re-fetched).
16. Laser Components, *Bandpass Filters – General Information*, https://www.lasercomponents.com/fileadmin/user_upload/home/Datasheets/diverse-filters/bandpass-filters-general.pdf. Positive temperature coefficient, ~0.01 nm/°C typical (cited in the 9 Dec document; not re-fetched).
17. Project sheet "Andover_Type2_spacer_data.xlsx" (Dec 2026): spacer type, material, index, order and thickness for the 39 Andover Type 2 filters, inferred by thin-film simulation from the catalogue n* and FWHM; stored as `core/data/andover_spacers.csv`. Uses the ZnS Sellmeier fit of Klein et al. as tabulated on refractiveindex.info, and Macleod [9] for the characteristic matrix.
18. D. B. Leviton, B. J. Frey, "Temperature-dependent absolute refractive index measurements of synthetic fused silica," *Proc. SPIE* 6273, 62732K (2006). https://arxiv.org/abs/0805.0091. Table 6: dn/dT of Corning 7980 at 295 K, 0.4–2.6 µm.
19. S.-H. Kim, C. K. Hwangbo, "Derivation of the center-wavelength shift of narrow-bandpass filters under temperature change," *Opt. Express* 12, 5634 (2004). https://pubmed.ncbi.nlm.nih.gov/19488197/. Elastic-strain model of film expansion on a substrate.
20. Andover Corporation, *Bandpass Filter Selection Guide* (2022). https://andovercorp.com/wp-content/uploads/2025/04/Bandpass-Filter-Selection-Guide-04-27-2022.pdf. Temperature coefficient chart 0.010–0.035 nm/°C; hard-coated filters on borosilicate; standard filters "traditional laminated". No substrate named for the standard filters.
21. SCHOTT N-BK7 data, Crystran datasheet. https://www.crystran.co.uk/media/wysiwyg/Materials/optical-glass-n-BK7-data-sheet.pdf. α = 7.1 × 10⁻⁶ /K, E = 82 GPa, ν = 0.206, ρ = 2.51 g/cm³.
22. Crystran, *Zinc Sulphide (ZnS) MS* datasheet. https://www.crystran.co.uk/media/wysiwyg/Materials/zinc-sulfide-zns-ms-data-sheet.pdf. α = 6.5 × 10⁻⁶ /K at 273 K, E = 74.5 GPa, ν = 0.28, ρ = 4.09 g/cm³.
23. Coherent, *Zinc sulfide*. https://www.coherent.com/optics/crystals/bulk-optical-materials/zinc-sulfide.html. α = 6.8 × 10⁻⁶ /K, E = 74.5 GPa, ν = 0.27, dn/dT = 41 × 10⁻⁶ /K at 10.6 µm.
24. Tydex, *CVD ZnS*. https://tydexoptics.com/materials1/for_transmission_optics/cvd_zns. dn/dT (MS-ZnS) = 5.4 × 10⁻⁵ /K at 0.633 µm, 5.0 × 10⁻⁵ at 1.15 µm; ν = 0.28–0.29.
25. D. Dolejš, D. R. Baker, "Phase transitions and volumetric properties of cryolite, Na₃AlF₆: Differential thermal analysis to 100 MPa," *Am. Mineral.* 91, 97–103 (2006). https://doi.org/10.2138/am.2006.1772. Volume expansion a₁ = 1.39 × 10⁻⁴ /K.
26. A. E. Gheribi et al., *ACS Omega* 2, 2224–2230 (2017). https://doi.org/10.1021/acsomega.7b00206. Thermal properties of α-cryolite; volume expansion fit α(T) = α₀ + α₁T + α₂/T + α₃/T², 300–836 K (1.73 × 10⁻⁴ /K at 298 K, evaluated here).
27. Newport 10BPF10-570 product page. https://www.newport.com/p/10BPF10-570. "Scribed and laminated soft coating construction", 0.01–0.02 nm/°C, −50 to 100 °C; no substrate named.
