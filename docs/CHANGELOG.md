# Change log

Website changes, newest first. Each pull request on GitHub has the full description, the checks that were run and screenshots where relevant.

## #10 Project documentation (14 Dec 2026)

Brings the whole project into the repository: the dataset generator and labels, the Phase 0 audit, the training and evaluation pipeline (Phases 1–5) with logs, figures and weights, the standalone measurement app, the test-image pack, the original simulator, the source spreadsheets, and this `docs/` folder. No change to the website code.

## #9 Only the Coefficient sources dropdown under the material (14 Dec 2026)

Removes the long caption under the cavity-material dropdown ("At … nm: n = …, dn/dT = …" and the material note). The same values and their sources are in the **Coefficient sources** dropdown.

## #8 Every FPI product has every coefficient, with sources (14 Dec 2026)

- The 177 composite filters (Newport 10BPF, Andover Type 2) had α = 0 and unsourced E / ν / ρ. Now α is the out-of-plane expansion of the clamped spacer film, α⊥ = αf + 2νf/(1−νf)·(αf − αs) (Takahashi 1995; Kim & Hwangbo 2004): 6.30 × 10⁻⁶ /°C for ZnS spacers and about 8.2 × 10⁻⁵ /°C for cryolite spacers. dn/dT = n_eff(k/λ − α), so the sensitivity S = k = 0.015 nm/°C is unchanged. E, ν, ρ are those of the substrate glass.
- Fused silica dn/dT now depends on λ (Leviton & Frey 2006, Rego 2023), and ν = 0.16 (Corning).
- New **Coefficient sources** table under the material dropdown; the same rows in Visualization; a "Coefficients used" line on every Market Validation product.
- `docs/MATERIAL_PROPERTY_SOURCES.md` v2.2.

## #7 Andover spacer data for the n_eff 1.45 / 2.05 composites (14 Dec 2026)

- Adds `core/data/andover_spacers.csv` from *Andover_Type2_spacer_data.xlsx*. The Andover filters now use their thin-film spacer as the cavity, L₀ = m·CWL/(2n_eff), like the Newport ones, instead of the 5.4–7.9 mm filter thickness that failed the one-FSR check. Finesse = CWL/(m·FWHM), R from the finesse (0.73–0.99).
- The spacer data are model estimates (confidence High 10, Medium 13, Low 16 of 39), checked by an independent characteristic-matrix calculation.
- Shared composite logic (`spacer_product_for`); Theory, Assumptions, `CALCULATIONS.md` and the sources document updated.

## #6 Material property sources document (14 Dec 2026)

Adds `docs/MATERIAL_PROPERTY_SOURCES.md`: every material value used in a calculation, where it is in the code, its source and a status tag (VERIFIED, DERIVED, ASSUMPTION, UNVERIFIED, NEW, CHANGED). Re-checks the online sources and lists the discrepancies found, with suggested fixes. Documentation only.

## #5 Newport BPF and fused-silica etalon databases, closest-match Market Validation, hysteresis, FSR guidance, full Assumptions (14 Dec 2026)

- `core/data/newport_bpf.csv` (60 Newport 10BPF filters) and `core/data/fused_silica_etalons.csv` (28 LightMachinery etalons).
- New composite materials n_eff = 1.47, 1.50, 1.55, 1.79, 2.00. The cavity is the filter's spacer, L₀ = CWL/(2n_eff), and R is the equivalent single-cavity reflectivity of the selected filter. The cavity slider lists only filters that pass the laser.
- Market Validation uses the synthesized design and shows the 5 closest FPI products, lasers and lenses.
- Hysteresis: the default sweep is now up and down, and each material has a sourced default of ≤ 0.14 % FS.
- The FSR error gives L_max, the widest span and the fractional bandwidth.
- The Assumptions tab lists every assumption in seven groups.

## #4 Fused-silica market match, custom fields in Visualization, PDF export, lens dropdowns (14 Dec 2026)

- Fused silica found no matching product at most wavelengths. Three uncoated 2 mm Edmund Optics fused-silica windows were added, and the radius options are now 6.25 / 12.5 / 12.7 / 25.4 mm.
- The simulator's FPI panel has the same fields as Synthesize (n, α, dn/dT, R, r, L₀). They are editable in custom mode.
- The simulator is embedded seamlessly: header hidden, sized to its content (`streamlit>=1.52`).
- **Export** of the Datasheet Figures of Merit as a PDF (fpdf2 with a bundled DejaVu font).
- Matching viewing lenses grouped by vendor in expanders.

## #3 Temperature Measurement tab (13 Dec 2026)

- New tab that runs the trained FPI model: upload a fringe image or pick a test example, with an optional reference image. Shows ΔT, T, Δλ, the window, a confidence badge and warnings.
- λ and f are prefilled from Synthesize. The tab says whether the design matches the trained one, and if it does, moves the reading into T_min–T_max.
- `ml/fpi/` and `ml/models/*.pt` are copied unchanged from the standalone app; `core/measurement.py` wraps them.
- `requirements.txt` installs CPU-only torch. The result tabs keep their selection across reruns.
- Checked on all 28 test-pack images: within 0.0015 °C of the standalone app.

## #2 Fix ImportError after redeploy (13 Dec 2026)

Streamlit Cloud reloads the pages but keeps old `core.*` modules cached, so a new name imported from `core.databases` raised `ImportError`. `app.py` now drops cached `core` modules whenever one of their source files has changed.

## #1 Website edits: cavity materials, custom reflectivity, lens database, Visualization tab, one-FSR check (13 Dec 2026)

- Material dropdown limited to the four materials of *Cavity Material Specifications* (fused silica, Borofloat 33, composites n_eff 1.45 and 2.05), each with n(λ), dn/dT, α and R.
- Custom mode adds the face reflectivity R.
- Market Validation: the 1,728-lens plano-convex database (Thorlabs, Edmund Optics, Newport, OptoSigma) replaces the viewing screens.
- New **Visualization** tab embedding the fringe simulator, fed with the synthesized values.
- Synthesize refuses a design whose span is not within one FSR, and needs T_min ≤ T_ref ≤ T_max and dn/dT ≠ 0.
- Model corrections: fringe visibility from the Airy contrast (the old fibre-divergence formula gave V ≈ 0.02), laser linewidth now used, wavelength-dependent photodiode responsivity, fused silica ρ = 2201 kg/m³.

## Before the dataset (Nov – 1 Dec 2026)

| Commit | Change |
|---|---|
| `c38d36b`, `74671f9` | Debug and fix a `databases` ImportError; `runtime.txt` (Python 3.11) |
| `269be5e` | Material sliders, wavelength sensing, custom mode fix, prices, R² fix |
| `ed34e29` | Overhaul into the FPI temperature sensor lab |
| `af070cd` | Remove `headless=false` so Streamlit Cloud can start |
| `bbb9a9f` | Initial commit: FP Sensor Lab (Fabry–Pérot + optical theory) |
