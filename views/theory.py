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
    st.subheader("Extrinsic Fabry\u2013P\u00e9rot Interferometer (EFPI)")

    st.markdown(
        "An EFPI consists of a fibre end and a reflecting diaphragm (or etalon) separated by a cavity "
        "of length \\(L\\). Light reflected from the two surfaces interferes; the intensity at the "
        "photodetector oscillates as the optical path length (OPL) changes:"
    )
    st.latex(r"I = I_0\!\left[1 + V\sin\!\left(\varphi_b + \Delta\varphi\right)\right], \quad"
             r"\Delta\varphi = \frac{4\pi}{\lambda}\,\Delta(\mathrm{OPL})")

    st.markdown(
        "\\(V\\) is the fringe visibility, which falls as the cavity lengthens due to Gaussian-beam "
        "divergence (mode-field radius \\(w_m \\approx 5.2\\,\\mu\\mathrm{m}\\)):"
    )
    st.latex(r"V = \frac{V_0}{\sqrt{1+\!\left(\dfrac{2L\lambda}{\pi w_m^2}\right)^{\!2}}}")

    st.markdown("The maximum sensitivity is achieved at **quadrature** (\\(\\varphi_b = \\pi/2\\)).")

    st.subheader("Temperature Sensing with an FPI Cavity")

    st.markdown(
        "For temperature sensing, the optical path length changes via two mechanisms acting on the "
        "cavity material or spacer:"
    )
    st.markdown("**1. Thermal expansion** \u2014 the physical length \\(L_0\\) increases linearly with temperature:")
    st.latex(r"\Delta L = \alpha_L\, L_0\, \Delta T")
    st.markdown(
        "where \\(\\alpha_L\\) is the linear thermal-expansion coefficient of the cavity material \\([\\mathrm{K}^{-1}]\\)."
    )

    st.markdown("**2. Thermo-optic effect** \u2014 the refractive index \\(n\\) changes with temperature:")
    st.latex(r"\Delta n = \frac{dn}{dT}\,\Delta T")

    st.markdown("The net optical-path change and resulting phase shift:")
    st.latex(r"\Delta\mathrm{OPL} = 2\!\left(n\,\alpha_L + \frac{dn}{dT}\right)\!L_0\,\Delta T")
    st.latex(r"\Delta\varphi = \frac{4\pi L_0}{\lambda}\!\left(n\alpha_L + \frac{dn}{dT}\right)\!\Delta T"
             r"\;\equiv\; S_\varphi\,\Delta T")

    st.markdown("The temperature sensitivity of the interferometric voltage output near quadrature:")
    st.latex(r"S = \frac{dV}{dT} = K\,V\,\cos(\varphi_b)\cdot S_\varphi"
             r"= K\,V\,\cos(\varphi_b)\cdot\frac{4\pi L_0}{\lambda}\!\left(n\alpha_L+\frac{dn}{dT}\right)")
    st.markdown(
        "where \\(K = 0.9\\,P_{\\mathrm{rx}}\\,R_f\\) is the mean detector voltage "
        "(photoresponsivity \\(\\approx 0.9\\) A/W, received power \\(P_{\\mathrm{rx}}\\), "
        "transimpedance gain \\(R_f\\))."
    )

    st.subheader("Noise Budget")
    st.markdown("Three independent noise sources add in quadrature to give the total current noise:")
    st.latex(r"i_n = \sqrt{i_{\mathrm{shot}}^2 + i_{\mathrm{thermal}}^2 + i_{\mathrm{RIN}}^2}")
    st.latex(r"i_{\mathrm{shot}}=\sqrt{2qI_{dc}},\quad"
             r"i_{\mathrm{thermal}}=\sqrt{\frac{4k_BT_K}{R_f}},\quad"
             r"i_{\mathrm{RIN}}=I_{dc}\cdot 10^{\mathrm{RIN}_{\mathrm{dB}}/20}")
    st.markdown(
        "The voltage noise standard deviation (single reading, measurement bandwidth \\(B\\)):"
    )
    st.latex(r"\sigma_V = i_n\,\sqrt{B}\,R_f \quad [\mathrm{mV}]")

    st.subheader("Detection Limit and Signal-to-Noise Ratio")
    st.latex(r"\mathrm{LOD} = \frac{3\sigma_V}{S},\quad"
             r"\mathrm{SNR} = \frac{S\,\Delta T_{\mathrm{FS}}}{\sigma_V}")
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
        "The table below lists the material properties stored in the database. "
        "\\(n\\) is the refractive index, \\(dn/dT\\) the thermo-optic coefficient, "
        "and \\(\\alpha_L\\) the linear thermal-expansion coefficient."
    )
    from core.databases import TEMP_MATERIALS
    rows_m = []
    for mname, mp in TEMP_MATERIALS.items():
        rows_m.append({
            "Material": mname,
            "n": f"{mp['n']:.3f}",
            "dn/dT [×10⁻⁵ K⁻¹]": f"{mp['dn_dT']*1e5:.2f}",
            "α_L [×10⁻⁶ K⁻¹]": f"{mp['alpha']*1e6:.2f}",
            "E [GPa]": f"{mp['E']:.0f}",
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
