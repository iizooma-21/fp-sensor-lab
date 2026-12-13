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
        "fringes are weak and broad; the composites' dielectric mirrors (\\(R = 0.90\\)) give sharp rings."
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
        "The four cavity materials and their built-in values (from the project document \u201cFPI Sensor Lab: Cavity Material Specifications\u201d). "
        "\\(n\\) is the refractive index, \\(dn/dT\\) the thermo-optic coefficient, "
        "\\(\\alpha\\) the linear thermal-expansion coefficient and \\(R\\) the face reflectivity. "
        "Fused silica and Borofloat 33 use a Sellmeier index, so n depends on the laser wavelength; the composites "
        "use an effective dn/dT that reproduces Newport\u2019s 0.015 nm/\u00b0C shift at any wavelength."
    )
    from core.databases import TEMP_MATERIALS, material_optics
    rows_m = []
    for mname, mp in TEMP_MATERIALS.items():
        o = material_optics(mname, 1550.0)
        rows_m.append({
            "Material": mp["label"],
            "n at 1550 nm": f"{o['n']:.5f}",
            "dn/dT [×10⁻⁶ /°C]": f"{o['dn_dT']*1e6:.2f}",
            "α [×10⁻⁶ /°C]": (f"{o['alpha']*1e6:.2f}" if o["alpha"] else "included in dn/dT"),
            "R": f"{o['R']:.4f}",
            "S at 1550 nm [pm/°C]": f"{1550e3*(o['dn_dT']/o['n']+o['alpha']):.2f}",
            "Basis": mp["basis"],
        })
    import pandas as pd
    st.dataframe(pd.DataFrame(rows_m), hide_index=True, use_container_width=True)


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
    st.subheader("Assumptions and Limits of the Model")
    st.markdown(
        "- The interferometric response model is a **first-order analytical model** for design "
        "exploration and teaching. It captures the dominant physics and trade-offs but not every "
        "second-order effect.\n"
        "- **Material constants** are typical literature values. The thermo-optic coefficients "
        "(dn/dT) and thermal-expansion coefficients (\\(\\alpha_L\\)) vary with temperature and "
        "wavelength; the values stored are representative of room temperature near 633 nm or 1550 nm. "
        "Use datasheet values for your specific operating condition.\n"
        "- The **Gaussian-beam visibility model** \\(V = V_0/\\sqrt{1+(2L\\lambda/\\pi w_m^2)^2}\\) "
        "assumes a perfect TEM\\(_{00}\\) mode with \\(w_m = 5.2\\,\\mu\\mathrm{m}\\). "
        "Real fibres may have different mode-field radii; adjust \\(V_0\\) accordingly.\n"
        "- The model uses **quadrature bias** (\\(\\varphi_b = \\pi/2\\)) for maximum linear range. "
        "Real implementations require active or passive quadrature control.\n"
        "- **Shot, thermal, and RIN noise** are treated as white Gaussian and independent. "
        "Real readout chains add flicker noise, digitisation noise, and mechanical noise.\n"
        "- The **virtual experiment** generates readings with Gaussian noise and independent levels. "
        "Real data may exhibit drift, correlated noise, non-Gaussian outliers, and systematic errors.\n"
        "- **Diaphragm resonance** uses the clamped circular plate formula (Kirchhoff plate theory, "
        "small deflection). Composite structures or large deflections require finite-element analysis.\n"
        "- The **BPF product database** was compiled from public catalogue pages as of November 2026 "
        "and is not exhaustive. Pricing, availability, and specifications should be confirmed with the "
        "manufacturer before procurement.\n"
        "- **Newport filter cavity lengths** are listed as 5000 µm (representative). "
        "The actual spacer thickness is not publicly stated and must be confirmed with Newport.\n"
        "- **Andover filter materials** are listed as effective-index composites. "
        "The exact layer composition and thermal coefficients are proprietary."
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
        "11. Andover Corporation, 2019 Standard Bandpass Filter Catalogue.\n"
        "12. Newport Bandpass Filters: https://www.newport.com/f/bandpass-filters\n"
        "13. Thorlabs, Edmund Optics, OptoSigma, Knight Optical — product pages as cited in the "
        "Market Validation database."
    )
    st.caption(
        "Please verify page numbers and editions against the original sources before citing "
        "them in your thesis or report."
    )
