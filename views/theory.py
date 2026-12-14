"""Theory page — FPI temperature sensing, resonance frequency shift, calibration methodology."""
import streamlit as st

from core import branding

st.markdown(branding.css("light"), unsafe_allow_html=True)

st.markdown(
    branding.header_html(
        "Theory",
        "Optical sensing principles, Fabry\u2013P\u00e9rot interferometry, "
        "and calibration methodology for temperature sensing",
    ),
    unsafe_allow_html=True,
)

tabs = st.tabs([
    "\U0001f52d FPI & Temperature Sensing",
    "\U0001f4f3 Resonance Frequency Shift",
    "\U0001f4ca Calibration Methodology",
    "\u2139\ufe0f Assumptions",
    "\U0001f4da References",
])

# ===========================================================================
# TAB 1 · FPI & Temperature Sensing
# ===========================================================================
with tabs[0]:
    st.subheader("Fabry\u2013P\u00e9rot Cavity and Fringes")
    st.markdown(
        "The sensor is a Fabry\u2013P\u00e9rot cavity of length \\(L\\) and refractive index \\(n\\) between two "
        "faces of reflectivity \\(R\\). Light leaving the cavity at angle \\(\\theta\\) forms rings on the screen "
        "(radius \\(\\rho = f\\tan\\theta\\) behind a viewing lens of focal length \\(f\\)), with the Airy intensity:"
    )
    st.latex(r"I = \frac{1}{1 + F\sin^2(\delta/2)},\qquad F = \frac{4R}{(1-R)^2},\qquad"
             r"\delta = \frac{4\pi\,nL\cos\theta}{\lambda}")
    st.markdown(
        "The fringe contrast is scaled by \\(V_0\\gamma\\), where \\(V_0\\) is the intrinsic (alignment) "
        "visibility and \\(\\gamma\\) the loss from the laser linewidth \\(\\Delta\\lambda_{\\mathrm{laser}}\\):"
    )
    st.latex(r"\gamma = \exp\!\left[-\frac{\left(\pi\cdot 2nL\cdot\Delta\lambda_{\mathrm{laser}}/\lambda^2\right)^2}{4\ln 2}\right]")
    st.markdown(
        "For the uncoated glasses \\(R\\) is the Fresnel reflectance \\(((n-1)/(n+1))^2\\approx 0.035\\), so the "
        "fringes are weak and broad; the composites' dielectric mirrors (equivalent \\(R \\approx 0.6\\)–0.99) give sharp rings."
    )

    st.subheader("Temperature Sensing with an FPI Cavity")
    st.markdown(
        "A temperature change \\(\\Delta T\\) changes both the refractive index and the cavity length:"
    )
    st.latex(r"n(T) = n_{ref} + \frac{dn}{dT}(T - T_{ref}),\qquad L(T) = L(1 + \alpha\,\Delta T)")
    st.markdown("From the resonance condition \\(m\\lambda = 2nL\\), the resonance wavelength shifts by")
    st.latex(r"\Delta\lambda = \lambda\left[\frac{(n+\Delta n)(1+\alpha\Delta T)}{n} - 1\right]"
             r"\approx \lambda\left(\frac{1}{n}\frac{dn}{dT} + \alpha\right)\Delta T \equiv S\,\Delta T")

    st.subheader("Free Spectral Range and the One-FSR Check")
    st.latex(r"\mathrm{FSR} = \frac{\lambda^2}{2nL},\qquad \Delta T_{\mathrm{unamb}} = \frac{\mathrm{FSR}}{|S|}")
    st.markdown(
        "A shift of one FSR looks the same as no shift, so **Synthesize** only accepts a design whose full "
        "temperature span moves the resonance by less than one FSR: \\(|S|\\,(T_{max}-T_{min}) < \\mathrm{FSR}\\). "
        "If it fails, the app gives the widest allowed span and the longest allowed cavity "
        "\\(L_{max} = \\lambda^2 / (2n|S|(T_{max}-T_{min}))\\)."
    )

    st.subheader("Noise Budget")
    st.markdown(
        "The photodiode responsivity is \\(r = 0.8\\,\\lambda[\\mathrm{nm}]/1239.84\\) A/W (80 % quantum efficiency) "
        "and the received power \\(P_{\\mathrm{rx}}\\) is the power at a bright fringe. At the steepest point of "
        "the fringe \\(\\delta_q\\) the detector current is \\(I_{dc} = r P_{\\mathrm{rx}} I(\\delta_q)\\). "
        "Three independent noise sources add in quadrature:"
    )
    st.latex(r"i_n = \sqrt{2qI_{dc} + \frac{4k_BT_K}{R_f} + \left(I_{dc}\,10^{\mathrm{RIN}_{\mathrm{dB}}/20}\right)^2},"
             r"\qquad \sigma_V = i_n\sqrt{B}\,R_f")
    st.markdown("The voltage noise is converted to an equivalent wavelength noise with the fringe slope:")
    st.latex(r"\sigma_\lambda = \frac{\sigma_V}{r P_{\mathrm{rx}} R_f\,\max\left|\frac{dI}{d\delta}\right|"
             r"\cdot\dfrac{4\pi nL}{\lambda^2}}")

    st.subheader("Detection Limit and Signal-to-Noise Ratio")
    st.latex(r"\mathrm{LOD} = \frac{3\sigma_\lambda}{S},\quad"
             r"\mathrm{SNR} = \frac{S\,\Delta T_{\mathrm{FS}}}{\sigma_\lambda}")
    st.markdown(
        "where \\(\\Delta T_{\\mathrm{FS}} = T_{\\mathrm{max}} - T_{\\mathrm{min}}\\) is the full-scale temperature range."
    )

    st.subheader("Diaphragm Resonance Frequency")
    st.markdown(
        "The fundamental resonance frequency of a clamped circular diaphragm (radius \\(r\\), "
        "thickness \\(h\\), flexural rigidity \\(D\\), density \\(\\rho\\)):"
    )
    st.latex(r"f_1 = \frac{10.21}{2\pi r^2}\sqrt{\frac{D}{\rho h}},\quad"
             r"D = \frac{Eh^3}{12(1-\nu^2)}")
    st.markdown(
        "This sets the vibration-rejection cut-off; mechanical vibrations below \\(f_1\\) can be "
        "mistaken for temperature changes unless actively compensated."
    )

    st.subheader("Material Properties for Temperature Sensing")
    st.markdown(
        "The built-in cavity materials and their values. Fused silica and Borofloat 33 come from the project "
        "document \u201cFPI Sensor Lab: Cavity Material Specifications\u201d; the composites are thin-film "
        "bandpass filters described by an effective index n_eff (n_eff = 1.45 and 2.05 from the Andover "
        "catalogue; 1.47, 1.50, 1.55, 1.79 and 2.00 from the Newport effective-index sheet). "
        "\\(n\\) is the refractive index, \\(dn/dT\\) the thermo-optic coefficient, "
        "\\(\\alpha\\) the linear thermal-expansion coefficient and \\(R\\) the face reflectivity. "
        "Fused silica and Borofloat 33 use a Sellmeier index, so n depends on the laser wavelength; the composites "
        "use \u03b1 from the layer stack (spacer film on its substrate) and an effective dn/dT that, together with "
        "\u03b1, reproduces the catalogue 0.015 nm/\u00b0C shift at any wavelength. Every value and its source "
        "is listed under \u201cCoefficient sources\u201d below the material drop-down in the Sensor Lab. "
        "For the thin-film composites R is the equivalent single-cavity reflectivity of the filter nearest the "
        "wavelength (shown here at 1550 nm, i.e. the longest-wavelength filter of the group)."
    )
    from core.databases import TEMP_MATERIALS, material_optics
    rows_m = []
    for mname, mp in TEMP_MATERIALS.items():
        o = material_optics(mname, 1550.0)
        rows_m.append({
            "Material": mp["label"],
            "n at 1550 nm": f"{o['n']:.5f}",
            "dn/dT [×10⁻⁶ /°C]": f"{o['dn_dT']*1e6:.2f}",
            "α [×10⁻⁶ /°C]": f"{o['alpha']*1e6:.2f}",
            "R": f"{o['R']:.4f}",
            "S at 1550 nm [pm/°C]": f"{1550e3*(o['dn_dT']/o['n']+o['alpha']):.2f}",
            "Hysteresis [% FS]": f"\u2264 {mp['hyst_pct_fs']:g}",
            "Basis": mp["basis"],
        })
    import pandas as pd
    st.dataframe(pd.DataFrame(rows_m), hide_index=True, use_container_width=True)

    st.subheader("Composite Cavities (Thin-Film Bandpass Filters)")
    st.markdown(
        "A thin-film bandpass filter is itself a Fabry\u2013P\u00e9rot cavity: a spacer layer between two "
        "dielectric mirror stacks. The cavity is that spacer, of optical thickness \\(m\\lambda_0/2\\): order "
        "\\(m = 1\\) for the Newport filters (as in the Newport sheet) and, for the Andover two-cavity filters, "
        "the order whose simulated n* matches the catalogue (m = 1–6, from the Andover spacer sheet). Written "
        "at the app's cavity index n_eff, the equivalent length is"
    )
    st.latex(r"L_0 = \frac{m\,\lambda_0}{2\,n_{\mathrm{eff}}},\qquad \mathrm{FSR}\approx\frac{\lambda_0}{m},\qquad "
             r"\mathcal{F} = \frac{\lambda_0}{m\,\mathrm{FWHM}},\qquad "
             r"\sqrt{R} = \frac{\sqrt{\pi^2 + 4\mathcal{F}^2}-\pi}{2\mathcal{F}}")
    st.markdown(
        "Neither Newport nor Andover publishes the mirror reflectivity or the spacer design; the equations above "
        "give the *equivalent* R that "
        "reproduces each filter's FWHM. The temperature response uses Newport's centre-wavelength shift "
        "\\(k = d\\lambda_0/dT\\) = 0.01\u20130.02 nm/\u00b0C (0.015 nm/\u00b0C used): "
        "\\(\\alpha\\) is the out-of-plane thermal expansion of the spacer film clamped by its substrate, "
        "\\(\\alpha_\\perp = \\alpha_f + \\frac{2\\nu_f}{1-\\nu_f}(\\alpha_f-\\alpha_s)\\) (Takahashi 1995; "
        "bulk ZnS or cryolite, N-BK7 or fused-silica substrate), and "
        "\\(dn/dT_{\\mathrm{eff}} = n_{\\mathrm{eff}}(k/\\lambda - \\alpha)\\) is the rest of the measured shift, "
        "so \\(S = k\\). "
        "The laser has to sit inside the filter passband (|\u03bb \u2212 CWL| \u2264 FWHM/2 + CWL tolerance)."
    )


# ===========================================================================
# TAB 2 · Resonance Frequency Shift
# ===========================================================================
with tabs[1]:
    st.subheader("Temperature Sensing via Resonance Frequency Shift")

    st.markdown(
        "An alternative and complementary detection principle is to track the **mechanical resonance "
        "frequency** \\(f_1\\) of the diaphragm rather than the optical fringe phase. Because "
        "the elastic modulus \\(E\\), density \\(\\rho\\), and geometry all change with temperature, "
        "\\(f_1\\) itself is temperature-dependent."
    )

    st.markdown("### Fundamental Resonance")
    st.markdown(
        "For a clamped circular plate of radius \\(r\\), thickness \\(h\\), "
        "Young's modulus \\(E(T)\\), Poisson ratio \\(\\nu\\), and density \\(\\rho(T)\\):"
    )
    st.latex(r"f_1(T) = \frac{10.21}{2\pi r^2(T)}\sqrt{\frac{E(T)\,h^2(T)}{12\rho(T)(1-\nu^2)}}")

    st.markdown("### Temperature Sensitivity of Resonance Frequency")
    st.markdown(
        "Using a first-order perturbation expansion around a reference temperature \\(T_0\\), "
        "and noting that \\(r(T) \\approx r_0(1+\\alpha_L \\Delta T)\\) while "
        "\\(h(T) \\approx h_0(1+\\alpha_L \\Delta T)\\):"
    )
    st.latex(r"\frac{1}{f_1}\frac{df_1}{dT} \approx \frac{1}{2}\frac{1}{E}\frac{dE}{dT}"
             r"- \frac{1}{2}\frac{1}{\rho}\frac{d\rho}{dT} - \alpha_L")
    st.markdown(
        "For most metals and semiconductors \\(dE/dT < 0\\) (softening), so \\(f_1\\) decreases "
        "with temperature. The relative sensitivity \\(S_{f_1} = (1/f_1)(df_1/dT)\\) is typically "
        "in the range \\(-10\\) to \\(-100\\) ppm/K."
    )

    st.markdown("### Practical Measurement")
    st.markdown(
        "To use resonance-frequency sensing, the diaphragm is typically excited by an acoustic or "
        "photothermal transient and the ring-down frequency is tracked with a phase-locked loop or "
        "FFT algorithm. This method is immune to slow optical drift but requires dynamic excitation "
        "and is better suited to slowly varying temperatures (quasi-static sensing)."
    )
    st.markdown(
        "The **combined FPI + resonance** approach uses interferometric sensing for fast transients "
        "and resonance tracking for absolute temperature calibration. The two signals cross-check "
        "one another, eliminating drift."
    )

    st.markdown("### Cascaded FPI and Vernier Effect")
    st.markdown(
        "When two FPI cavities of slightly different lengths \\(L_1\\) and \\(L_2\\) are placed in "
        "series, the transmission spectrum exhibits a **Vernier envelope** whose free spectral range "
        "(FSR) is amplified:"
    )
    st.latex(r"\mathrm{FSR_{Vernier}} = \frac{\mathrm{FSR_1}\cdot\mathrm{FSR_2}}{\left|\mathrm{FSR_1}-\mathrm{FSR_2}\right|}"
             r"\quad\Rightarrow\quad M = \frac{\mathrm{FSR_{Vernier}}}{\mathrm{FSR_{min}}}")
    st.markdown(
        "The sensitivity of the envelope peak to temperature is amplified by the same factor \\(M\\), "
        "enabling sub-millikelvin detection limits with standard spectrometers. "
        "This technique has been demonstrated for both fibre-tip and planar FPI configurations."
    )


# ===========================================================================
# TAB 3 · Calibration Methodology
# ===========================================================================
with tabs[2]:
    st.subheader("Calibration Characteristics and How They Are Calculated")

    st.markdown(
        "A calibration is the process of relating the sensor output \\(V_{\\mathrm{out}}\\) "
        "to the measurand temperature \\(T\\) under controlled conditions. "
        "The following quantities are defined and computed by the Sensor Lab."
    )

    st.markdown("### Calibration Curve")
    st.markdown(
        "An \\(n\\)th-order polynomial is fitted to the \\(N = n_{\\mathrm{levels}} "
        "\\times n_{\\mathrm{repeats}}\\) readings by (optionally weighted) least squares:"
    )
    st.latex(r"V_{\mathrm{out}} = a_n T^n + a_{n-1}T^{n-1}+\cdots+a_1 T + a_0")
    st.markdown(
        "The **sensitivity** is the slope of the fitted curve: \\(S = dV_{\\mathrm{out}}/dT\\). "
        "For a linear calibration \\(S = a_1\\); for higher orders it is the mean slope "
        "\\((V_{\\mathrm{out}}(T_{\\mathrm{max}}) - V_{\\mathrm{out}}(T_{\\mathrm{min}})) / "
        "\\Delta T_{\\mathrm{FS}}\\)."
    )

    st.markdown("### Inverse Calibration")
    st.markdown(
        "The inverse calibration reads a measured voltage back to a temperature estimate \\(\\hat{T}\\). "
        "For a first-order (linear) polynomial:"
    )
    st.latex(r"\hat{T} = \frac{V_{\mathrm{out}} - a_0}{a_1}")
    st.markdown(
        "For higher-order polynomials, \\(\\hat{T}\\) is obtained by numerical root-finding on the "
        "monotonic branch of the calibration curve within the calibrated range."
    )

    st.markdown("### Noise and Standard Deviation")
    st.markdown(
        "The **pooled standard deviation** \\(\\sigma_p\\) is the root-mean-square of the standard "
        "deviations at all calibration levels:"
    )
    st.latex(r"\sigma_p = \sqrt{\frac{1}{L}\sum_{i=1}^{L}s_i^2}")
    st.markdown(
        "where \\(s_i\\) is the sample standard deviation at level \\(i\\) and \\(L\\) is the "
        "number of calibration levels."
    )

    st.markdown("### Limit of Detection (LOD)")
    st.markdown(
        "The IUPAC definition uses the standard deviation at the lowest calibration level \\(\\sigma_0\\):"
    )
    st.latex(r"\mathrm{LOD}_{\mathrm{IUPAC}} = \frac{3\,\sigma_0}{S}")
    st.markdown("The ICH Q2 definition uses the residual standard deviation of the fit:")
    st.latex(r"\mathrm{LOD}_{\mathrm{ICH}} = \frac{3.3\,s_{\mathrm{res}}}{S}")

    st.markdown("### Nonlinearity")
    st.markdown(
        "The percentage nonlinearity is the maximum deviation of the level means from the best-fit "
        "straight line, expressed as a percentage of the full-scale output:"
    )
    st.latex(r"\mathrm{NL}\,[\%\,\mathrm{FS}] = \frac{\max_i\lvert\bar{y}_i - \hat{y}^{\mathrm{lin}}_i\rvert}{\mathrm{FS}}\times 100")

    st.markdown("### Repeatability")
    st.latex(r"\mathrm{Repeatability}\,[\%\,\mathrm{FS}] = \frac{2\,s_{\max}}{\mathrm{FS}}\times 100")

    st.markdown("### Hysteresis")
    st.markdown(
        "Measured only when both up and down sweeps are present. The peak absolute difference "
        "between the mean up-sweep and down-sweep outputs at each level:"
    )
    st.latex(r"\mathrm{Hysteresis}\,[\%\,\mathrm{FS}] = "
             r"\frac{\max_i\lvert\bar{y}_i^{\uparrow}-\bar{y}_i^{\downarrow}\rvert}{\mathrm{FS}}\times 100")

    st.markdown("### Dynamic Range and SNR")
    st.latex(r"\mathrm{SNR}\,[\mathrm{dB}] = 20\log_{10}\!\left(\frac{\mathrm{FS}}{\sigma_p}\right)")
    st.latex(r"\mathrm{Dynamic\;range}\,[\mathrm{dB}] = 20\log_{10}\!\left(\frac{\mathrm{FS}}{3\sigma_p}\right)")

    st.markdown("### Coefficient of Determination \\(R^2\\)")
    st.latex(r"R^2 = 1 - \frac{SS_{\mathrm{res}}}{SS_{\mathrm{tot}}}, \quad"
             r"R^2_{\mathrm{adj}} = 1-(1-R^2)\frac{N-1}{N-(n+1)}")


# ===========================================================================
# TAB 4 · Assumptions
# ===========================================================================
with tabs[3]:
    from core.databases import (BPF_SHIFT_NM_PER_C, HYST_BOUND_PCT_FS, LASER_LINE_TOL, LENS_EFL_TOL,
                                BPF_REVERSIBLE_MAX_C)
    st.subheader("Assumptions Implemented in This Project")
    st.caption("Every simplification the Sensor Lab, the Visualization tab, the Temperature Measurement tab and "
               "the Market Validation tab rely on, grouped by topic.")

    st.markdown("#### 1. Sensor physics")
    st.markdown(
        "- **Ideal plane-parallel Fabry\u2013P\u00e9rot cavity**: two parallel faces, equal reflectivity R, "
        "no absorption, scattering, wedge or surface-figure error, normal incidence on axis "
        "(\\(\\cos\\theta = 1\\) for the sensitivity, FSR and noise floor).\n"
        "- **Resonance condition** \\(m\\lambda = 2nL\\); the temperature response is linearised: "
        "\\(\\Delta\\lambda \\approx \\lambda(dn/dT/n + \\alpha)\\Delta T\\). n, dn/dT and \\(\\alpha\\) are taken "
        "as constant over the temperature range (no second-order temperature dependence), so the "
        "theoretical nonlinearity is only that of the exact expression \\((n+\\Delta n)(1+\\alpha\\Delta T)/n\\).\n"
        "- **Free spectral range** \\(\\mathrm{FSR} = \\lambda^2/(2nL)\\) without group-index dispersion; the "
        "reading is unambiguous only while the full-range shift stays inside one FSR "
        "(unambiguous range \\(=\\mathrm{FSR}/S\\)), and Synthesize refuses designs that exceed it.\n"
        "- **Reference temperature** \\(T_{\\mathrm{ref}}\\) = 25 \u00b0C for the response "
        "(\\(\\Delta\\lambda = 0\\) at 25 \u00b0C); the user's reference temperature sets the detector "
        "temperature for thermal noise and the centre of the Visualization tab.\n"
        "- **Fringe model** (shared with the Visualization tab): Airy function "
        "\\(1/(1 + F\\sin^2(\\delta/2))\\), contrast scaled by the alignment factor V\u2080 and by the laser "
        "coherence factor \\(\\gamma = \\exp[-(\\pi\\,2nL\\,\\Delta\\lambda/\\lambda^2)^2/(4\\ln 2)]\\) "
        "(Gaussian line shape).\n"
        "- **Ring pattern** in the Visualization tab: collimated, monochromatic light; ring radius "
        "\\(\\rho = f\\tan\\theta\\) through an ideal thin lens of focal length f; no lens aberrations.\n"
        "- **Diaphragm resonance**: clamped circular plate (Kirchhoff small-deflection theory), "
        "\\(f_1 = (10.21/2\\pi r^2)\\sqrt{D/\\rho h}\\); the plate thickness h is the cavity length for glass "
        "plates and the whole laminated part (Newport 0.25 / 0.30 in., Andover 5.4\u20137.9 mm) for the filters. It is a structural "
        "check only and does not affect the optical response."
    )

    st.markdown("#### 2. Cavity materials")
    st.markdown(
        "- **Fused silica**: Malitson Sellmeier n(\u03bb) at 20 \u00b0C; dn/dT(\u03bb) measured for Corning 7980 "
        "(Leviton & Frey 2006: 9.70\u00d710\u207b\u2076 at 400 nm, 8.86 at 600 nm, 8.60 at 800 nm, 8.40 at 1200 nm; "
        "8.3\u00d710\u207b\u2076 at 1550 nm from Rego 2023; linear interpolation, constant outside 400\u20131550 nm); "
        "\\(\\alpha\\) = 0.55\u00d710\u207b\u2076 /\u00b0C (Corning HPFS 7980); faces uncoated, R = Fresnel "
        "\\(((n-1)/(n+1))^2\\). Coated catalogue etalons are listed in Market Validation, but the calculation "
        "keeps the uncoated-face R.\n"
        "- **Borofloat 33**: SCHOTT n = 1.47133 at 589.3 nm with silica-shaped dispersion (offset +0.01293); "
        "dn/dT = 3.0\u00d710\u207b\u2076 /\u00b0C is an **estimate** (SCHOTT publishes none; band 1\u20135\u00d710\u207b\u2076); "
        "\\(\\alpha\\) = 3.25\u00d710\u207b\u2076 /\u00b0C; R = Fresnel.\n"
        f"- **Composites (thin-film bandpass filters)**: temperature shift k = {BPF_SHIFT_NM_PER_C:g} nm/\u00b0C, "
        "the middle of the catalogue 0.01\u20130.02 nm/\u00b0C (one family-wide value; no per-model value or sign "
        "is published; a positive, linear shift is assumed). \\(\\alpha\\) is the out-of-plane expansion of the "
        "spacer film clamped by the substrate, \\(\\alpha_\\perp = \\alpha_f + 2\\nu_f/(1-\\nu_f)\\,(\\alpha_f-\\alpha_s)\\) "
        "(Takahashi 1995; Kim & Hwangbo 2004), with bulk film values (ZnS: \u03b1f = 6.65\u00d710\u207b\u2076, "
        "\u03bdf = 0.28; cryolite: \u03b1f = 5.2\u00d710\u207b\u2075, \u03bdf = 0.25 assumed) on N-BK7 "
        "(\u03b1s = 7.1\u00d710\u207b\u2076) or, below 400 nm, fused silica: 6.3\u00d710\u207b\u2076 /\u00b0C for ZnS "
        "spacers, about 8.2\u00d710\u207b\u2075 /\u00b0C for cryolite spacers. The shift k stays the anchor: "
        "dn/dT = n_eff\u00b7(k/\u03bb \u2212 \u03b1), negative for cryolite spacers (as expected for a fluoride), "
        "so S = k exactly. E, \u03bd, \u03c1 are those of the substrate glass. The sensitivity band shown is 10\u201320 pm/\u00b0C.\n"
        "- **Newport composites** (n_eff = 1.47, 1.50, 1.55, 1.79, 2.00): n_eff, CWL, FWHM and minimum peak "
        "transmission from Newport's catalogue (17 models confirmed on the product pages, the rest catalogue "
        "only). Each filter is treated as **one equivalent cavity of spacer order m = 1**: "
        "L\u2080 = CWL/(2n_eff), FSR \u2248 CWL, finesse = CWL/FWHM and R from \\(\\mathcal{F} = \\pi\\sqrt{R}/(1-R)\\). "
        "Real filters have 2\u20133 coupled cavities, so R reproduces the FWHM but not the steep band edges. "
        "The R used is that of the selected filter. Part thickness is 0.30 in. for the 310\u2013400 nm "
        "10BPF10 models and 0.25 in. otherwise where the product page was not checked. "
        "The CWL/FWHM tolerances are unit-to-unit offsets removed by calibration.\n"
        "- **Andover composites** (n_eff = 1.45, 2.05): Andover does not publish the spacer design. It comes "
        "from the Andover spacer sheet, which **infers** it by thin-film simulation of a two-cavity ZnS / cryolite "
        "design: n* = 1.45 → low-index cryolite spacer (n_s = 1.35, order m = 3–6), n* = 2.05 → "
        "high-index ZnS spacer (m = 1–4), choosing the order whose simulated n* is closest to the catalogue "
        "value (confidence High for 10, Medium for 13, Low for 16 of the 39 filters). Each filter is then one "
        "equivalent cavity of that order: L₀ = m·CWL/(2n_eff), finesse = CWL/(m·FWHM), R from "
        "\\(\\mathcal{F} = \\pi\\sqrt{R}/(1-R)\\). The diaphragm resonance uses the catalogue part thickness "
        "(5.4–7.9 mm).\n"
        "- **Composite labels** show only the effective index (\u201cComposite material with n_eff = \u2026\u201d), "
        "not the vendor.\n"
        "- **Custom material**: the typed n, dn/dT, \\(\\alpha\\) and R are used at every wavelength and "
        "temperature; the mechanical constants are E = 70 GPa, \\(\\nu\\) = 0.20, \\(\\rho\\) = 2200 kg/m\u00b3."
    )

    st.markdown("#### 3. Readout and noise")
    st.markdown(
        "- Photodiode quantum efficiency 80 %: responsivity \\(r = 0.8\\,\\lambda/1239.84\\) A/W.\n"
        "- The detector is biased at the **steepest point of the fringe**, and the noise floor converts "
        "voltage noise to wavelength noise through that slope.\n"
        "- Shot, thermal (Johnson, at the reference temperature) and laser-RIN noise are white, Gaussian and "
        "independent; flicker, digitisation, vibration and source-drift noise are ignored. Default RIN "
        "\u2212135 dB/Hz and measurement bandwidth 100 Hz.\n"
        "- The received power is the power at a bright fringe after all coupling losses; no optical losses are "
        "added on top of it."
    )

    st.markdown("#### 4. Virtual calibration experiment")
    st.markdown(
        "- Readings are generated from the model with Gaussian noise; levels and repeats are independent "
        "(no drift, correlated noise or outliers).\n"
        "- The calibration reference has a Gaussian uncertainty (\u03c3_T and % FS settings), and the chamber "
        "temperature is constant during each reading.\n"
        "- **Hysteresis** is injected as a parabolic difference between the up- and down-sweeps, largest at "
        "mid-range and zero at the end points; the default sweep is *up and down* so it is always calculated.\n"
        f"- The default hysteresis of every built-in material is **\u2264 {HYST_BOUND_PCT_FS:g} % FS**, the detection "
        "bound of the best published test: no thermal hysteresis was seen in a silica FPI over 100\u20131100 \u00b0C "
        "with 0.02 nm readout resolution and ~14 pm/\u00b0C sensitivity (Zhang et al., 2021). No vendor publishes "
        "a hysteresis value. Borofloat 33 uses the same bound (borosilicate FP cavities repeat over heating "
        "cycles; Zou et al., 2012). Thin-film filters are fully reversible below "
        f"~{BPF_REVERSIBLE_MAX_C:g} \u00b0C (Omega Optical) and showed no residual hysteresis after 20\u2013200 \u00b0C "
        "cycles (Stolberg-Rohr & Hawkins, 2015); above that, annealing shifts them irreversibly, and the "
        "laminated Newport filters are rated only \u221250 to +100 \u00b0C. Humidity drift of the filters is not modelled.\n"
        "- LOD, LOQ, repeatability, nonlinearity and hysteresis follow IUPAC / ICH Q2 definitions applied to "
        "the simulated data (see Calibration Methodology)."
    )

    st.markdown("#### 5. Temperature Measurement tab (trained model)")
    st.markdown(
        "- The neural network was trained on simulated ring images of **one design**: fused silica, 2 mm cavity, "
        "12.5 mm field radius, reference images at 25 \u00b0C, \u03bb = 375\u20131550 nm, f = 100\u2013501.8 mm. "
        "Other designs are outside its training data.\n"
        "- It predicts the shift as a fraction of one FSR, so the reading is known modulo one FSR; it is moved "
        "into the user's range by whole-FSR shifts, which needs that range to be narrower than one FSR.\n"
        "- Images are converted to 256\u00d7256 grayscale; the ring centre is estimated from the image."
    )

    st.markdown("#### 6. Synthesize checks and guidance")
    st.markdown(
        "- The reference temperature must lie inside the range, dn/dT must be non-zero, and the full-range "
        "shift must stay within one FSR.\n"
        "- When it does not, the guidance gives the longest cavity "
        "\\(L_{\\max} = \\lambda^2/(2nS\\Delta T)\\), the widest span \\(\\Delta T_{\\max} = \\mathrm{FSR}/S\\) "
        "(placed around the reference temperature in the same proportion as the requested range), and the "
        "largest fractional bandwidth \\(\\Delta T_{\\max}/T_{\\mathrm{ref}}\\) with \\(T_{\\mathrm{ref}}\\) in kelvin. "
        "The FSR does not depend on the cavity radius; the radius matters only because it decides which "
        "catalogue cavities exist.\n"
        "- For a thin-film composite the laser must lie inside the selected filter's passband."
    )

    st.markdown("#### 7. Product databases and Market Validation")
    st.markdown(
        "- Products are matched to the **synthesized** design (not to sliders changed afterwards).\n"
        "- **FPI/BPF**: only products of exactly the synthesized cavity material are listed, ranked by "
        "\\(|\\ln(L/L_0)| + |\\ln(r/r_0)| + 10\\,g/\\lambda\\), where g is the gap between the laser and the "
        "product's usable band (passband FWHM/2 + CWL tolerance for filters; coating band for etalons; any "
        "wavelength for uncoated windows). Products that work at the laser come first; the 5 closest are shown.\n"
        "- **Off-the-shelf fused-silica etalons** (LightMachinery): plate thickness = cavity length, radius = "
        "half the 25.4 mm diameter, equivalent R from the typical finesse. For fused silica the LightMachinery "
        "manufacturing profile is also shown for made-to-order parts.\n"
        "- **Uncoated fused-silica windows** (Edmund Optics) are bare solid etalons usable at any listed laser line.\n"
        "- **Lasers**: within \u00b130 nm, closest wavelength first, then the nearest linewidth.\n"
        f"- **Viewing lenses**: the coating band must contain the laser wavelength (laser-line V-coats within "
        f"{100 * LASER_LINE_TOL:g} % of a design line); ranked by closeness of the focal length (slider values "
        f"group vendor EFLs within {100 * LENS_EFL_TOL:g} %), lenses at least as wide as the FPI aperture first.\n"
        "- Catalogue data were collected from public pages in Nov\u2013Dec 2026 and are not exhaustive. Prices, "
        "stock and specifications must be confirmed with the vendor before purchase."
    )


# ===========================================================================
# TAB 5 · References
# ===========================================================================
with tabs[4]:
    st.subheader("References")
    st.markdown(
        "1. J. Fraden, *Handbook of Modern Sensors: Physics, Designs, and Applications*, Springer.\n"
        "2. S. P. Timoshenko and S. Woinowsky-Krieger, "
        "*Theory of Plates and Shells*, McGraw-Hill "
        "(clamped plate deflection and resonance formulae).\n"
        "3. Y. J. Rao, \"In-fibre Bragg grating sensors\", "
        "*Measurement Science and Technology* **8**, 355 (1997).\n"
        "4. C. E. Lee and H. F. Taylor, "
        "\"Fiber-optic Fabry-Perot temperature sensor using a low-coherence light source\", "
        "*Journal of Lightwave Technology* **9**, 129 (1991).\n"
        "5. Z. L. Ran *et al.*, \"Thin-film thermocouple integrated EFPI temperature sensor\", "
        "*Optics Express* (various years; see instrument-specific references).\n"
        "6. P.-P. Ding *et al.*, "
        "\"Enhanced sensitivity in temperature and current sensing via cascaded Fabry\u2013P\u00e9rot "
        "interferometers and Vernier effect\", *Measurement* (2026) — available in the Papers folder.\n"
        "7. S. M. Kay, *Fundamentals of Statistical Signal Processing, Vol. I: Estimation Theory*, "
        "Prentice Hall (Cram\u00e9r\u2013Rao bound).\n"
        "8. ICH Harmonised Guideline Q2(R1), "
        "*Validation of Analytical Procedures* (LOD / LOQ definitions).\n"
        "9. JCGM 100:2008 (GUM), "
        "*Evaluation of measurement data \u2014 Guide to the expression of uncertainty in measurement*.\n"
        "10. Alluxa product pages: https://alluxa.com/optical-filter-catalog/bandpass/single-band/\n"
        "11. Andover Corporation, 2019 Standard Bandpass Filter Catalogue; spacer data inferred in "
        "“Andover_Type2_spacer_data.xlsx” (Dec 2026).\n"
        "12. Newport Bandpass Filters: https://www.newport.com/f/bandpass-filters\n"
        "13. Thorlabs, Edmund Optics, OptoSigma, Knight Optical — product pages as cited in the "
        "Market Validation database.\n"
        "14. Newport 10BPF bandpass filters: catalogue table (https://newport-japan.jp/product/download-pdf/id/338) "
        "and product pages https://www.newport.com/p/<model> (effective index n*, CWL, FWHM, peak transmission), "
        "compiled in \u201cNewport_BPF_effective_index.xlsx\u201d (Dec 2026).\n"
        "15. LightMachinery solid fused-silica etalons: https://lightmachinery.com/optics-catalog/etalons-fused-silica/ "
        "and https://lightmachinery.com/optics-catalog/etalons-metal-coated/, compiled in "
        "\u201cfused_silica_solid_etalons_off_the_shelf.xlsx\u201d (Dec 2026).\n"
        "16. Z. Zhang *et al.*, \"Hollow-core fiber-tip interferometric high-temperature sensor operating at "
        "1100 \u00b0C with high linearity\", *Micromachines* **12**, 234 (2021) \u2014 no thermal hysteresis "
        "100\u20131100 \u00b0C. https://www.mdpi.com/2072-666X/12/3/234\n"
        "17. Y. Zou *et al.*, \"Miniature fiber optic temperature sensor for concrete structural health "
        "monitoring\", *Proc. SPIE* **8345**, 83454V (2012) \u2014 borosilicate FP cavity, repeatable heating cycles.\n"
        "18. Omega Optical, \"Temperature effects on filter performance\" \u2014 interference-filter shifts fully "
        "reversible below ~125 \u00b0C. https://omega-optical.com/?p=44352\n"
        "19. S. Stolberg-Rohr and G. J. Hawkins, \"Spectral design of temperature-invariant narrow bandpass "
        "filters for the mid-infrared\", *Optics Express* **23**, 580 (2015) \u2014 no residual thermal hysteresis "
        "after 20\u2013200 \u00b0C excursions.\n"
        "20. H. Takahashi, \"Temperature stability of thin-film narrow-bandpass filters produced by ion-assisted "
        "deposition\", *Applied Optics* **34**, 667 (1995) \u2014 out-of-plane film expansion "
        "\u03b1\u22a5 = \u03b1f + 2\u03bdf/(1\u2212\u03bdf)(\u03b1f \u2212 \u03b1s).\n"
        "21. S.-H. Kim and C. K. Hwangbo, \"Derivation of the center-wavelength shift of narrow-bandpass filters "
        "under temperature change\", *Optics Express* **12**, 5634 (2004). https://pubmed.ncbi.nlm.nih.gov/19488197/\n"
        "22. D. B. Leviton and B. J. Frey, \"Temperature-dependent absolute refractive index measurements of "
        "synthetic fused silica\", *Proc. SPIE* **6273**, 62732K (2006), arXiv:0805.0091 \u2014 dn/dT of Corning "
        "7980 at 295 K, 0.4\u20132.6 \u00b5m.\n"
        "23. Crystran, *Zinc Sulphide (ZnS) MS* datasheet (\u03b1 = 6.5\u00d710\u207b\u2076 /K, E = 74.5 GPa, "
        "\u03bd = 0.28); Coherent, *Zinc sulfide* (\u03b1 = 6.8\u00d710\u207b\u2076 /K, \u03bd = 0.27); Tydex, "
        "*CVD ZnS* (dn/dT = 5.4\u00d710\u207b\u2075 /K at 633 nm).\n"
        "24. D. Dolej\u0161 and D. R. Baker, *Am. Mineral.* **91**, 97 (2006); A. E. Gheribi *et al.*, *ACS Omega* "
        "**2**, 2224 (2017) \u2014 volume thermal expansion of bulk cryolite.\n"
        "25. SCHOTT N-BK7 data (Crystran N-BK7 datasheet): \u03b1 = 7.1\u00d710\u207b\u2076 /K, E = 82 GPa, "
        "\u03bd = 0.206, \u03c1 = 2.51 g/cm\u00b3."
    )
    st.caption(
        "Please verify page numbers and editions against the original sources before citing "
        "them in your thesis or report."
    )
