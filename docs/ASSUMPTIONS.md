# Assumptions

_Generated from the **Assumptions** tab of the website's Theory page (`views/theory.py`). If the two differ, the app is the source of truth._

_Every simplification the Sensor Lab, the Visualization tab, the Temperature Measurement tab and the Market Validation tab rely on, grouped by topic._

## 1. Sensor physics

- **Ideal plane-parallel Fabry–Pérot cavity**: two parallel faces, equal reflectivity R, no absorption, scattering, wedge or surface-figure error, normal incidence on axis ($\cos\theta = 1$ for the sensitivity, FSR and noise floor).
- **Resonance condition** $m\lambda = 2nL$; the temperature response is linearised: $\Delta\lambda \approx \lambda(dn/dT/n + \alpha)\Delta T$. n, dn/dT and $\alpha$ are taken as constant over the temperature range (no second-order temperature dependence), so the theoretical nonlinearity is only that of the exact expression $(n+\Delta n)(1+\alpha\Delta T)/n$.
- **Free spectral range** $\mathrm{FSR} = \lambda^2/(2nL)$ without group-index dispersion; the reading is unambiguous only while the full-range shift stays inside one FSR (unambiguous range $=\mathrm{FSR}/S$), and Synthesize refuses designs that exceed it.
- **Reference temperature** $T_{\mathrm{ref}}$ = 25 °C for the response ($\Delta\lambda = 0$ at 25 °C); the user's reference temperature sets the detector temperature for thermal noise and the centre of the Visualization tab.
- **Fringe model** (shared with the Visualization tab): Airy function $1/(1 + F\sin^2(\delta/2))$, contrast scaled by the alignment factor V₀ and by the laser coherence factor $\gamma = \exp[-(\pi\,2nL\,\Delta\lambda/\lambda^2)^2/(4\ln 2)]$ (Gaussian line shape).
- **Ring pattern** in the Visualization tab: collimated, monochromatic light; ring radius $\rho = f\tan\theta$ through an ideal thin lens of focal length f; no lens aberrations.
- **Diaphragm resonance**: clamped circular plate (Kirchhoff small-deflection theory), $f_1 = (10.21/2\pi r^2)\sqrt{D/\rho h}$; the plate thickness h is the cavity length for glass plates and the whole laminated part (Newport 0.25 / 0.30 in., Andover 5.4–7.9 mm) for the filters. It is a structural check only and does not affect the optical response.

## 2. Cavity materials

- **Fused silica**: Malitson Sellmeier n(λ) at 20 °C; dn/dT(λ) measured for Corning 7980 (Leviton & Frey 2006: 9.70×10⁻⁶ at 400 nm, 8.86 at 600 nm, 8.60 at 800 nm, 8.40 at 1200 nm; 8.3×10⁻⁶ at 1550 nm from Rego 2023; linear interpolation, constant outside 400–1550 nm); $\alpha$ = 0.55×10⁻⁶ /°C (Corning HPFS 7980); faces uncoated, R = Fresnel $((n-1)/(n+1))^2$. Coated catalogue etalons are listed in Market Validation, but the calculation keeps the uncoated-face R.
- **Borofloat 33**: SCHOTT n = 1.47133 at 589.3 nm with silica-shaped dispersion (offset +0.01293); dn/dT = 3.0×10⁻⁶ /°C is an **estimate** (SCHOTT publishes none; band 1–5×10⁻⁶); $\alpha$ = 3.25×10⁻⁶ /°C; R = Fresnel.
- **Composites (thin-film bandpass filters)**: temperature shift k = 0.015 nm/°C, the middle of the catalogue 0.01–0.02 nm/°C (one family-wide value; no per-model value or sign is published; a positive, linear shift is assumed). $\alpha$ is the out-of-plane expansion of the spacer film clamped by the substrate, $\alpha_\perp = \alpha_f + 2\nu_f/(1-\nu_f)\,(\alpha_f-\alpha_s)$ (Takahashi 1995; Kim & Hwangbo 2004), with bulk film values (ZnS: αf = 6.65×10⁻⁶, νf = 0.28; cryolite: αf = 5.2×10⁻⁵, νf = 0.25 assumed) on N-BK7 (αs = 7.1×10⁻⁶) or, below 400 nm, fused silica: 6.3×10⁻⁶ /°C for ZnS spacers, about 8.2×10⁻⁵ /°C for cryolite spacers. The shift k stays the anchor: dn/dT = n_eff·(k/λ − α), negative for cryolite spacers (as expected for a fluoride), so S = k exactly. E, ν, ρ are those of the substrate glass. The sensitivity band shown is 10–20 pm/°C.
- **Newport composites** (n_eff = 1.47, 1.50, 1.55, 1.79, 2.00): n_eff, CWL, FWHM and minimum peak transmission from Newport's catalogue (17 models confirmed on the product pages, the rest catalogue only). Each filter is treated as **one equivalent cavity of spacer order m = 1**: L₀ = CWL/(2n_eff), FSR ≈ CWL, finesse = CWL/FWHM and R from $\mathcal{F} = \pi\sqrt{R}/(1-R)$. Real filters have 2–3 coupled cavities, so R reproduces the FWHM but not the steep band edges. The R used is that of the selected filter. Part thickness is 0.30 in. for the 310–400 nm 10BPF10 models and 0.25 in. otherwise where the product page was not checked. The CWL/FWHM tolerances are unit-to-unit offsets removed by calibration.
- **Andover composites** (n_eff = 1.45, 2.05): Andover does not publish the spacer design. It comes from the Andover spacer sheet, which **infers** it by thin-film simulation of a two-cavity ZnS / cryolite design: n* = 1.45 → low-index cryolite spacer (n_s = 1.35, order m = 3–6), n* = 2.05 → high-index ZnS spacer (m = 1–4), choosing the order whose simulated n* is closest to the catalogue value (confidence High for 10, Medium for 13, Low for 16 of the 39 filters). Each filter is then one equivalent cavity of that order: L₀ = m·CWL/(2n_eff), finesse = CWL/(m·FWHM), R from $\mathcal{F} = \pi\sqrt{R}/(1-R)$. The diaphragm resonance uses the catalogue part thickness (5.4–7.9 mm).
- **Composite labels** show only the effective index (“Composite material with n_eff = …”), not the vendor.
- **Custom material**: the typed n, dn/dT, $\alpha$ and R are used at every wavelength and temperature; the mechanical constants are E = 70 GPa, $\nu$ = 0.20, $\rho$ = 2200 kg/m³.

## 3. Readout and noise

- Photodiode quantum efficiency 80 %: responsivity $r = 0.8\,\lambda/1239.84$ A/W.
- The detector is biased at the **steepest point of the fringe**, and the noise floor converts voltage noise to wavelength noise through that slope.
- Shot, thermal (Johnson, at the reference temperature) and laser-RIN noise are white, Gaussian and independent; flicker, digitisation, vibration and source-drift noise are ignored. Default RIN −135 dB/Hz and measurement bandwidth 100 Hz.
- The received power is the power at a bright fringe after all coupling losses; no optical losses are added on top of it.

## 4. Virtual calibration experiment

- Readings are generated from the model with Gaussian noise; levels and repeats are independent (no drift, correlated noise or outliers).
- The calibration reference has a Gaussian uncertainty (σ_T and % FS settings), and the chamber temperature is constant during each reading.
- **Hysteresis** is injected as a parabolic difference between the up- and down-sweeps, largest at mid-range and zero at the end points; the default sweep is *up and down* so it is always calculated.
- The default hysteresis of every built-in material is **≤ 0.14 % FS**, the detection bound of the best published test: no thermal hysteresis was seen in a silica FPI over 100–1100 °C with 0.02 nm readout resolution and ~14 pm/°C sensitivity (Zhang et al., 2021). No vendor publishes a hysteresis value. Borofloat 33 uses the same bound (borosilicate FP cavities repeat over heating cycles; Zou et al., 2012). Thin-film filters are fully reversible below ~125 °C (Omega Optical) and showed no residual hysteresis after 20–200 °C cycles (Stolberg-Rohr & Hawkins, 2015); above that, annealing shifts them irreversibly, and the laminated Newport filters are rated only −50 to +100 °C. Humidity drift of the filters is not modelled.
- LOD, LOQ, repeatability, nonlinearity and hysteresis follow IUPAC / ICH Q2 definitions applied to the simulated data (see Calibration Methodology).

## 5. Temperature Measurement tab (trained model)

- The neural network was trained on simulated ring images of **one design**: fused silica, 2 mm cavity, 12.5 mm field radius, reference images at 25 °C, λ = 375–1550 nm, f = 100–501.8 mm. Other designs are outside its training data.
- It predicts the shift as a fraction of one FSR, so the reading is known modulo one FSR; it is moved into the user's range by whole-FSR shifts, which needs that range to be narrower than one FSR.
- Images are converted to 256×256 grayscale; the ring centre is estimated from the image.

## 6. Synthesize checks and guidance

- The reference temperature must lie inside the range, dn/dT must be non-zero, and the full-range shift must stay within one FSR.
- When it does not, the guidance gives the longest cavity $L_{\max} = \lambda^2/(2nS\Delta T)$, the widest span $\Delta T_{\max} = \mathrm{FSR}/S$ (placed around the reference temperature in the same proportion as the requested range), and the largest fractional bandwidth $\Delta T_{\max}/T_{\mathrm{ref}}$ with $T_{\mathrm{ref}}$ in kelvin. The FSR does not depend on the cavity radius; the radius matters only because it decides which catalogue cavities exist.
- For a thin-film composite the laser must lie inside the selected filter's passband.

## 7. Product databases and Market Validation

- Products are matched to the **synthesized** design (not to sliders changed afterwards).
- **FPI/BPF**: only products of exactly the synthesized cavity material are listed, ranked by $|\ln(L/L_0)| + |\ln(r/r_0)| + 10\,g/\lambda$, where g is the gap between the laser and the product's usable band (passband FWHM/2 + CWL tolerance for filters; coating band for etalons; any wavelength for uncoated windows). Products that work at the laser come first; the 5 closest are shown.
- **Off-the-shelf fused-silica etalons** (LightMachinery): plate thickness = cavity length, radius = half the 25.4 mm diameter, equivalent R from the typical finesse. For fused silica the LightMachinery manufacturing profile is also shown for made-to-order parts.
- **Uncoated fused-silica windows** (Edmund Optics) are bare solid etalons usable at any listed laser line.
- **Lasers**: within ±30 nm, closest wavelength first, then the nearest linewidth.
- **Viewing lenses**: the coating band must contain the laser wavelength (laser-line V-coats within 1 % of a design line); ranked by closeness of the focal length (slider values group vendor EFLs within 2 %), lenses at least as wide as the FPI aperture first.
- Catalogue data were collected from public pages in Nov–Dec 2026 and are not exhaustive. Prices, stock and specifications must be confirmed with the vendor before purchase.
