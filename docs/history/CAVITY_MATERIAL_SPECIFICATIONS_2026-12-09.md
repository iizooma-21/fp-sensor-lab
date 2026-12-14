# FPI Sensor Lab: Cavity Material Specifications

Dec 9, 2026 · @Mona

The FPI Sensor Lab offers four cavity materials. Each one carries five built-in values: refractive index n, thermo-optic coefficient dn/dT, thermal expansion coefficient α, face reflectivity R, and the resulting temperature sensitivity at the 1550 nm design wavelength. The user only chooses the material; the lab computes everything else.

## Material values used by the sensor lab

| Material | n at 1550 nm | dn/dT (1/°C) | α (1/°C) | R | Sensitivity at 1550 nm (pm/°C) | Basis |
| --- | --- | --- | --- | --- | --- | --- |
| Fused silica | 1.44402 (Sellmeier, any λ) | 8.3 × 10⁻⁶ | 0.55 × 10⁻⁶ | 0.033 (Fresnel) | 9.76 | Measured literature values |
| Borofloat 33 | 1.45695 (anchored Sellmeier, any λ) | 3.0 × 10⁻⁶ (estimate) | 3.25 × 10⁻⁶ | 0.035 (Fresnel) | 8.23 | SCHOTT datasheet + one estimate |
| Composite n\_eff = 1.45 (Newport BPF) | 1.45 | 1.40 × 10⁻⁵ (effective) | included in dn/dT | 0.90 (assumed) | 15.0 | Newport temperature-shift specification |
| Composite n\_eff = 2.05 (Newport BPF) | 2.05 | 1.98 × 10⁻⁵ (effective) | included in dn/dT | 0.90 (assumed) | 15.0 | Newport temperature-shift specification |

Values are at a reference temperature of about 20–25 °C. Two values are not taken from a published specification: Borofloat 33's dn/dT and the 0.90 reflectivity of the composites. Both are flagged in the sections below and in Assumptions and limitations.

## Sensor model

Each material value enters one of four equations. A temperature change ΔT changes both the refractive index and the cavity length, and the lab converts the combined change into a resonance shift Δλ.

Refractive index at temperature T (linear thermo-optic model):

```latex
n(T) = n_{ref} + \frac{dn}{dT}\,(T - T_{ref}) \quad\Rightarrow\quad \Delta T = \frac{\Delta n}{dn/dT}
```

Cavity length at temperature T (linear thermal expansion):

```latex
L(T) = L\,(1 + \alpha\,\Delta T)
```

Resonance wavelength shift, from the resonance condition mλ = 2nL:

```latex
\Delta\lambda = \lambda\left[\frac{(n+\Delta n)(1+\alpha\,\Delta T)}{n} - 1\right] \approx \lambda\left(\frac{1}{n}\frac{dn}{dT} + \alpha\right)\Delta T
```

The bracketed factor is the sensitivity S = Δλ/ΔT reported in the summary table.

Fringe pattern (Airy function), where R sets the coefficient of finesse F:

```latex
I = \frac{1}{1 + F\sin^2(\delta/2)}, \qquad F = \frac{4R}{(1-R)^2}, \qquad \delta = \frac{4\pi\, n L \cos\theta}{\lambda}
```

For the two glasses, R is the reflectance of a bare glass face at normal incidence (Fresnel), computed from n:

```latex
R = \left(\frac{n-1}{n+1}\right)^2
```

## Fused silica

Fused silica is the best-documented of the four materials, so every value comes from published measurements. It gives a sensitivity of 9.76 pm/°C at 1550 nm.

| Quantity | Value used | Justification | Source |
| --- | --- | --- | --- |
| Refractive index n(λ) | Malitson Sellmeier equation; n = 1.44402 at 1550 nm, 1.45840 at 589.3 nm | Fitted to 60 wavelengths from 0.21 to 3.71 µm at 20 °C with an absolute residual of about 10⁻⁵, so it is valid at 1550 nm and at any laser wavelength the user types | [Malitson 1965](https://www.doi.org/10.1364/JOSA.55.001205) |
| dn/dT | 8.3 × 10⁻⁶ /°C | Measured values at 1.55 µm and 293 K span 8.16–8.53 × 10⁻⁶ for four silica glasses; 8.3 × 10⁻⁶ is the middle of that range | [Rego 2023, Sensors 23(13) 6023](https://www.mdpi.com/1424-8220/23/13/6023) |
| Thermal expansion α | 0.55 × 10⁻⁶ /°C | Corning HPFS 7980 lists 0.52 ppm/°C for 5–35 °C and 0.57 ppm/°C for 0–200 °C; 0.55 sits between them, suiting a sensor run from room temperature upward | [Corning HPFS 7980 data](https://www.corning.com/media/worldwide/csm/documents/HPFS_7980_Germicidal_Irradiation.pdf) |
| Face reflectivity R | 0.0330 | Bare silica faces, normal incidence: R = ((n−1)/(n+1))² with n = 1.44402 | Fresnel equation |

The Sellmeier equation used in the lab (λ in µm):

```latex
n^2(\lambda) - 1 = \frac{0.6961663\,\lambda^2}{\lambda^2 - 0.0684043^2} + \frac{0.4079426\,\lambda^2}{\lambda^2 - 0.1162414^2} + \frac{0.8974794\,\lambda^2}{\lambda^2 - 9.896161^2}
```

At 1550 nm, the index term contributes 8.3 × 10⁻⁶ / 1.444 = 5.75 × 10⁻⁶ /°C and expansion adds 0.55 × 10⁻⁶ /°C. The index change therefore dominates: about 91% of the shift.

## Borofloat 33

Borofloat 33 gives a sensitivity of 8.23 pm/°C at 1550 nm. Its index and expansion come from SCHOTT's datasheet. SCHOTT publishes no dn/dT, so that value is an engineering estimate and the largest uncertainty in this document.

| Quantity | Value used | Justification | Source |
| --- | --- | --- | --- |
| Refractive index n(λ) | Silica Sellmeier + 0.01293; n = 1.45695 at 1550 nm | SCHOTT gives n = 1.47133 at 589.3 nm but no dispersion formula and no infrared index. Borofloat is about 81% SiO₂, so silica's dispersion curve is used, shifted to pass through SCHOTT's value | [SCHOTT Borofloat 33 datasheet](https://www.edmundoptics.com/ViewDocument/schott-borofloat-technical-data-sheet-english.pdf) |
| dn/dT | 3.0 × 10⁻⁶ /°C (estimate) | Not published by SCHOTT. Alkali-borosilicate glasses have a much smaller dn/dT than pure silica, because their larger expansion lowers density as they heat. 3.0 × 10⁻⁶ is placed between silica (8.3 × 10⁻⁶) and the low single-digit values typical of borosilicate crown glass | Assumption (see below) |
| Thermal expansion α | 3.25 × 10⁻⁶ /°C | SCHOTT's value for 20–300 °C, measured per ISO 7991, which matches the sensor's temperature range | [SCHOTT Borofloat 33 datasheet](https://www.edmundoptics.com/ViewDocument/schott-borofloat-technical-data-sheet-english.pdf) |
| Face reflectivity R | 0.0346 | Bare glass faces, normal incidence: R = ((n−1)/(n+1))² with n = 1.45695 | Fresnel equation |

The index anchor: silica's Sellmeier gives 1.45840 at 589.3 nm, so the offset is 1.47133 − 1.45840 = 0.01293. Borofloat's dispersion (n\_F − n\_C = 71.4 × 10⁻⁴) is about 6% larger than silica's, so the 1550 nm index may be off by roughly 0.001. That changes the sensitivity by less than 0.1%, because n only divides the dn/dT term.

Borofloat is the one material where expansion matters as much as the index change: 3.25 × 10⁻⁶ /°C from expansion against 2.06 × 10⁻⁶ /°C from dn/dT / n. Ignoring expansion would understate its sensitivity by about 60%.

How far the estimated dn/dT can move the result:

| dn/dT assumed (1/°C) | Sensitivity at 1550 nm (pm/°C) |
| --- | --- |
| 1.0 × 10⁻⁶ | 6.10 |
| 3.0 × 10⁻⁶ (used) | 8.23 |
| 5.0 × 10⁻⁶ | 10.36 |

A measured dn/dT for the actual Borofloat batch should replace the estimate before final results are reported. A one-point calibration of the finished sensor (Δλ over a known ΔT) gives the combined coefficient directly.

## Composite n\_eff = 1.45 and 2.05 (Newport bandpass filters)

Both composites give 15.0 pm/°C, because the lab reproduces Newport's specified temperature shift of the filter's centre wavelength. They are thin-film interference filters: a spacer layer between two dielectric mirror stacks. The whole stack therefore acts as one cavity with an effective index n\_eff.

| Quantity | n\_eff = 1.45 | n\_eff = 2.05 | Justification | Source |
| --- | --- | --- | --- | --- |
| Effective index n\_eff | 1.45 | 2.05 | Project specification. Newport defines n\_eff as the filter's effective index in its angle-shift formula λθ = λ₀\[1 − (n₀/n\_e)² sin²θ\]^½. 1.45 corresponds to a low-index spacer, 2.05 to a high-index spacer | [Newport laser-line bandpass filters](https://www.newport.com/f/laser-line-bandpass-filters) |
| Temperature shift dλ/dT | 0.015 nm/°C | 0.015 nm/°C | Newport specifies 0.01 to 0.02 nm/°C for its standard bandpass filters; 0.015 is the middle | [Newport standard bandpass filters](https://www.newport.com/p/bandpass-filters/standard-bandpass-filters/) |
| Effective dn/dT | 1.40 × 10⁻⁵ /°C | 1.98 × 10⁻⁵ /°C | Chosen so that the lab's shift equals the specification: dn/dT = n\_eff × (dλ/dT) / λ at 1550 nm | Derived |
| Thermal expansion α | 0 (included) | 0 (included) | Newport's specification is the total measured shift, which already contains layer expansion. Adding α again would count it twice (derivation below) | Derived |
| Face reflectivity R | 0.90 | 0.90 | Assumed value for the dielectric mirror stacks; it matches a quarter-wave stack of 4 to 5 layer pairs (calculation below). Newport does not publish R | Assumption |

Two consequences follow from treating the shift as a lumped specification:

- The 15.0 pm/°C sensitivity is the same for both effective indices. n\_eff changes the angle behaviour and the ring spacing, but not the temperature shift, which is fixed by the specification.
- The specification is quoted in nm/°C, not as a fraction of λ. The lab converts it at the laser wavelength typed in, so at wavelengths far from 1550 nm the result is a rough guide only.

The positive sign matches the general behaviour of bandpass filters: the centre wavelength shifts to longer wavelengths as temperature rises. Newport's laser-line filters state that the shift is linear with temperature, which supports the linear model used here.

### Thermal expansion of the composites: assumption and derivation

Newport gives one number for how its bandpass filters respond to temperature: the total centre-wavelength shift k = dλ/dT ≈ 0.015 nm/°C. It does not publish the filter's expansion coefficient, substrate or layer materials. The lab therefore sets α = 0 and puts the whole shift into an effective dn/dT. The derivation below shows that this choice gives exactly the specified Δλ for every ΔT.

**Step 1: resonance condition.** The passband centre satisfies mλ = 2n\_eff·d, where d is the spacer thickness and m the order. Differentiating with respect to T at fixed m:

```latex
\frac{1}{\lambda}\frac{d\lambda}{dT} = \frac{1}{n_{eff}}\frac{dn_{eff}}{dT} + \alpha_{eff}
```

Here α\_eff is the thickness expansion of the film stack, not the bulk expansion of a glass.

**Step 2: insert the specification.** The left side is Newport's shift divided by the wavelength:

```latex
\frac{1}{n_{eff}}\frac{dn_{eff}}{dT} + \alpha_{eff} = \frac{k}{\lambda} = \frac{0.015\ \text{nm/°C}}{1550\ \text{nm}} = 9.68\times10^{-6}\ \text{/°C}
```

**Step 3: one equation, two unknowns.** Every pair that satisfies dn\_eff/dT = n\_eff(k/λ − α\_eff) reproduces the specification. For all of them the sensitivity S = λ(dn/dT / n + α) equals k = 15 pm/°C, so Δλ for a given ΔT does not depend on how the shift is split.

**Step 4: why α\_eff = 0 is chosen.**

- Newport's figure is a measured total, so it already contains the expansion. Adding a separate α without lowering dn/dT would count the expansion twice.
- The thickness expansion of a film is not its bulk value. The substrate holds the film sideways, and through the Poisson effect this changes how much the film thickens. For a film with expansion α\_f and Poisson ratio ν on a substrate with expansion α\_s, the thickness strain per degree is given by the equation below. Takahashi (1995) showed that the substrate's expansion coefficient largely sets the centre-wavelength drift of such filters. Without Newport's substrate and layer data, α\_eff cannot be calculated.
- α\_eff = 0 is the simplest model that matches the specification exactly, and it leaves both simulator outputs, Δλ and ΔT, unchanged.

```latex
\alpha_{eff} = \frac{1+\nu}{1-\nu}\,\alpha_f - \frac{2\nu}{1-\nu}\,\alpha_s
```

**What the choice does change.** It changes only the Δn slider. Since ΔT = Δn / (dn/dT), a non-zero α\_eff lowers dn/dT, so a given ΔT corresponds to a smaller Δn:

| α\_eff (1/°C) | dn/dT, n\_eff = 1.45 (1/°C) | dn/dT, n\_eff = 2.05 (1/°C) | S (pm/°C) |
| --- | --- | --- | --- |
| 0 (used) | 1.40 × 10⁻⁵ | 1.98 × 10⁻⁵ | 15.0 |
| 0.55 × 10⁻⁶ (silica-like stack) | 1.32 × 10⁻⁵ | 1.87 × 10⁻⁵ | 15.0 |
| 1.0 × 10⁻⁶ | 1.26 × 10⁻⁵ | 1.78 × 10⁻⁵ | 15.0 |

Over this range the Δn for a given ΔT changes by at most about 10%, while Δλ versus ΔT is identical. α\_eff cannot exceed k/λ = 9.68 × 10⁻⁶ /°C, because dn/dT would then have to be negative.

### Can the composites' face reflectivity be calculated with the Fresnel equations?

Not with the single-surface formula used for the glasses. R = ((n−1)/(n+1))² is the reflectance of one boundary between two materials. The mirrors of a bandpass filter are stacks of alternating high- and low-index quarter-wave layers, and their high reflectance comes from many weak reflections adding in phase. One boundary between n\_H = 2.05 and n\_L = 1.45 reflects only ((2.05 − 1.45)/(2.05 + 1.45))² = 2.9%.

The Fresnel coefficients are still the building block. Applied at every boundary and combined with the phase across each layer (the characteristic-matrix or transfer-matrix method), they give the reflectance of the whole stack. For a quarter-wave stack (HL)ᴺH on a substrate of index n\_s, seen from a medium of index n₀ at the design wavelength:

```latex
R = \left(\frac{n_0 - Y}{n_0 + Y}\right)^2, \qquad Y = \left(\frac{n_H}{n_L}\right)^{2N}\frac{n_H^2}{n_s}
```

With n\_H = 2.05 and n\_L = 1.45 (the same two values as the composites' n\_eff) and n\_s = 1.45:

| Layer pairs N | R seen from a 1.45 spacer | R seen from a 2.05 spacer |
| --- | --- | --- |
| 3 | 0.78 | 0.70 |
| 4 | 0.88 | 0.84 |
| 5 | 0.94 | 0.92 |
| 6 | 0.97 | 0.96 |

The assumed R = 0.90 therefore matches a mirror of 4 to 5 layer pairs. Newport does not publish the layer count, so R remains an assumption, but the calculation shows the value is physically reasonable. The table is illustrative: a real design next to a high-index spacer would usually start its mirror with a low-index layer.

**From a datasheet bandwidth.** If the filter's passband width (FWHM) is known, R can be estimated from the Fabry-Perot relation FWHM ≈ λ(1 − R)/(mπ√R). For example, a first-order filter (m = 1) with a 10 nm FWHM at 1550 nm implies R ≈ 0.98. Commercial bandpass filters often use several coupled cavities, so this gives an estimate rather than an exact value.

## Assumptions and limitations

Two assumptions can change the reported ΔT: the Borofloat dn/dT estimate and the use of room-temperature coefficients over a wide temperature range. The others affect only the fringe picture or are standard idealisations.

| Assumption | Affects | Effect on results | How to remove it |
| --- | --- | --- | --- |
| Borofloat 33 dn/dT = 3.0 × 10⁻⁶ /°C (estimate) | Δλ, ΔT, sensitivity | Sensitivity 6.1–10.4 pm/°C for dn/dT between 1 and 5 × 10⁻⁶ | Measure dn/dT, or calibrate the finished sensor against a reference thermometer |
| Coefficients constant with temperature (linear model) | Δλ, ΔT at the ends of the range | Values are room-temperature figures; dn/dT and α of glasses generally grow with temperature, so the model is most accurate near T\_ref | Multi-point calibration across the measurement range |
| Composite shift = 0.015 nm/°C, the middle of Newport's 0.01–0.02 nm/°C | Δλ, ΔT | The true filter may differ by up to ±33% | Use the data sheet or test report of the specific filter |
| Composite R = 0.90 | Fringe sharpness (finesse), visibility | None on Δλ or ΔT | Use the measured reflectance of the mirror stacks |
| Glass faces uncoated, light at normal incidence (Fresnel R) | Fringe contrast, finesse | None on Δλ or ΔT; a reflective coating would raise R and sharpen fringes | Enter the coated reflectance if the faces are coated |
| Borofloat dispersion taken from silica | n at 1550 nm | About ±0.001 in n; under 0.1% in sensitivity | Measure n at 1550 nm |
| Cavity expands freely; no mounting stress or strain-optic effect | Δλ | Small for a freely supported cavity; a rigidly clamped or bonded cavity can deviate | Calibrate the sensor as mounted |
| Constant pressure | Δλ | None at constant pressure (project assumption) | Not needed while pressure is held constant |

## Worked example at 1550 nm

This example checks the numbers the simulator gives. It uses λ = 1550 nm, cavity length L = 0.5 mm and a 100 °C rise above T\_ref. These are example inputs; the same steps apply to any values typed into the lab.

**Step 1: sensitivity.** S = λ(dn/dT / n + α). For fused silica: S = 1550 nm × (8.3 × 10⁻⁶ / 1.4440 + 0.55 × 10⁻⁶) = 1550 nm × 6.30 × 10⁻⁶ = 9.76 pm/°C.

**Step 2: index change and wavelength shift.** Δn = dn/dT × ΔT, and Δλ ≈ S × ΔT for small changes. For fused silica: Δn = 8.3 × 10⁻⁴ and Δλ ≈ 976 pm.

**Step 3: free spectral range (FSR).** FSR = λ² / (2nL) is the shift that moves the pattern by exactly one fringe. A shift larger than one FSR looks the same as a smaller one, so the unambiguous temperature range is FSR / S.

| Material | n at 1550 nm | Δn for 100 °C | S (pm/°C) | Δλ for 100 °C (pm) | FSR at L = 0.5 mm (pm) | Unambiguous range (°C) |
| --- | --- | --- | --- | --- | --- | --- |
| Fused silica | 1.4440 | 8.3 × 10⁻⁴ | 9.76 | 976 | 1664 | 170 |
| Borofloat 33 | 1.4570 | 3.0 × 10⁻⁴ | 8.23 | 823 | 1649 | 200 |
| Composite n\_eff = 1.45 | 1.45 | 1.40 × 10⁻³ | 15 | 1500 | 1657 | 110 |
| Composite n\_eff = 2.05 | 2.05 | 1.98 × 10⁻³ | 15 | 1500 | 1172 | 78 |

**What the example shows**

- The composites are the most sensitive, about 1.5 to 1.8 times the glasses.
- With n\_eff = 2.05 and L = 0.5 mm, a 100 °C rise moves the pattern by more than one FSR. The reading becomes ambiguous above about 78 °C of change. A shorter cavity widens the range: halving L doubles the FSR but leaves S unchanged.
- Borofloat gives the widest unambiguous range here, but its sensitivity depends on the estimated dn/dT (see Assumptions).
- The FSR uses the phase index and ignores dispersion. This is accurate to within a few percent for these glasses.

## References

1. I. H. Malitson, "Interspecimen Comparison of the Refractive Index of Fused Silica," *J. Opt. Soc. Am.* 55(10), 1205–1208 (1965). https://www.doi.org/10.1364/JOSA.55.001205. Used for: Sellmeier coefficients for fused silica, and the base dispersion for Borofloat 33.
2. G. Rego, "Temperature Dependence of the Thermo-Optic Coefficient of SiO₂ Glass," *Sensors* 23(13), 6023 (2023). https://www.mdpi.com/1424-8220/23/13/6023. Used for: fused-silica dn/dT ≈ 8.3 × 10⁻⁶ /°C near room temperature at 1550 nm, and its increase with temperature.
3. Corning Inc., *HPFS® 7980 Fused Silica* product data. https://www.corning.com/media/worldwide/csm/documents/HPFS\_7980\_Germicidal\_Irradiation.pdf. Used for: fused-silica thermal expansion of 0.52–0.57 × 10⁻⁶ /°C (0.55 × 10⁻⁶ /°C adopted).
4. SCHOTT AG, *BOROFLOAT® 33 Technical Data Sheet* (hosted by Edmund Optics). https://www.edmundoptics.com/ViewDocument/schott-borofloat-technical-data-sheet-english.pdf. Used for: n = 1.47133 at 589.3 nm, α = 3.25 × 10⁻⁶ /°C (20–300 °C, ISO 7991), and dispersion n\_F − n\_C = 71.4 × 10⁻⁴. The sheet gives no dn/dT.
5. Newport Corporation (MKS), *Standard Bandpass Filters*. https://www.newport.com/p/bandpass-filters/standard-bandpass-filters/. Used for: centre-wavelength temperature shift of 0.01–0.02 nm/°C and the −50 to 100 °C operating range.
6. Newport Corporation (MKS), *Laser Line Bandpass Filters*. https://www.newport.com/f/laser-line-bandpass-filters. Used for: the definition of effective index n\_e in the angle-tuning formula, and the linear temperature shift below 0.02 nm/°C.
7. Laser Components GmbH, *Bandpass Filters – General Information*. https://www.lasercomponents.com/fileadmin/user\_upload/home/Datasheets/diverse-filters/bandpass-filters-general.pdf. Used for: confirming that the temperature coefficient of interference filters is positive, with 0.01 nm/°C as a typical value.
8. E. Hecht, *Optics*, 5th ed., Pearson (2017), chapter 9. Used for: the Airy function, coefficient of finesse and Fresnel reflectance at normal incidence (standard textbook results).
9. H. Takahashi, "Temperature stability of thin-film narrow-bandpass filters produced by ion-assisted deposition," Appl. Opt. 34(4), 667–675 (1995). Used for: the role of substrate thermal expansion in the centre-wavelength shift of thin-film filters, and the elastic-strain view of film thickness expansion.
10. H. A. Macleod, Thin-Film Optical Filters, 4th ed., CRC Press (2010). Used for: the reflectance of quarter-wave stacks and the characteristic-matrix method built on Fresnel coefficients.
