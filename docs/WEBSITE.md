# The Streamlit website (FPI Temperature Sensor Lab)

The website designs an FPI temperature sensor from catalogue parts, simulates it, runs a virtual calibration, reads temperature from fringe images with the trained model, and checks which real products match the design.

Entry point: `app.py`. It sets the page config and theme and registers two pages. It also drops stale cached `core.*` modules when their source files change, so an in-place redeploy on Streamlit Cloud cannot raise an `ImportError` (PR #2).

## Pages and tabs

### Sensor Lab (`views/sensor_lab.py`)

1. **Parameters and Synthesize.** Choose the cavity material (fused silica, Borofloat 33, or a thin-film composite with n_eff = 1.45 / 1.47 / 1.50 / 1.55 / 1.79 / 2.00 / 2.05), or tick *Custom parameters* to type n, α, dn/dT and face reflectivity R. A **Coefficient sources** dropdown under the material lists every coefficient with its source and status. Then set the cavity, laser, lens, readout and temperature range, and press **Synthesize**. Synthesize refuses a design whose temperature span does not fit inside one FSR, and says how to fix it (longest cavity, widest span). It also needs T_min ≤ T_ref ≤ T_max and dn/dT ≠ 0, and, for a composite, a laser inside the filter's passband.
2. **Result tabs:**

| Tab | What it does |
|---|---|
| 📊 Calibration & Statistics | Virtual calibration experiment (up-and-down sweep with noise and hysteresis) and the datasheet figures of merit: sensitivity, LOD, LOQ, resolution, nonlinearity, repeatability, hysteresis, R². **Export** saves the table as a PDF |
| 🧪 Parameter Study | Sweeps one design parameter and plots the effect on sensitivity |
| 🌈 Visualization | The fringe simulator (`assets/fpi_simulator/index.html`), embedded and fed the synthesized values. All fields stay editable |
| 🌡️ Temperature Measurement | Upload a fringe image (or pick a test example), optionally a reference, and read ΔT and T with the trained model (`ml/`). Shows the confidence badge, warnings and the measurable window |
| 🏪 Market Validation | The 5 closest FPI / bandpass-filter products made of the synthesized material, lasers and viewing lenses, each with match details and the coefficients used |

### Theory (`views/theory.py`)

Tabs: FPI & Temperature Sensing, Resonance Frequency Shift, Calibration Methodology, **Assumptions** (exported to [ASSUMPTIONS.md](ASSUMPTIONS.md)) and **References** (exported to [REFERENCES.md](REFERENCES.md)).

## Code map

| Path | Role |
|---|---|
| `app.py` | Entry point, navigation, stale-module guard |
| `views/sensor_lab.py` | Sensor Lab page: inputs, Synthesize, all five result tabs |
| `views/theory.py` | Theory page |
| `core/temperature.py` | FPI temperature-sensor physics model (sensitivity, FSR, fringes, noise floor, diaphragm resonance) |
| `core/databases.py` | Materials and coefficients with sources, product databases, ranking for Market Validation |
| `core/data/*.csv` | Product catalogues: Newport 10BPF filters, Andover spacer data, LightMachinery fused-silica etalons, 1,728 plano-convex lenses ([README](../core/data/README.md)) |
| `core/experiment.py`, `core/analysis.py` | Virtual calibration and datasheet statistics |
| `core/sweeps.py` | Parameter study |
| `core/visualization.py` | Embeds the fringe simulator and passes it the design |
| `core/measurement.py` | Temperature Measurement tab: wraps the trained model in `ml/` |
| `core/pdf_export.py` | PDF export of the figures-of-merit table (fpdf2, bundled DejaVu font in `assets/fonts/`) |
| `core/branding.py`, `core/viz.py`, `core/help_ui.py`, `core/glossary*.py`, `core/symbols.py` | Look and feel, Plotly theme, inline help and glossary |
| `core/base.py` | Shared sensor-model base classes and constants (for example T_REF) |
| `core/registry.py`, `core/electrical.py`, `core/mechanical.py`, `core/optical.py`, `core/mlkit.py`, `sample_data/` | Left over from the original multi-sensor lab (before the FPI overhaul); not used by the current pages |
| `ml/fpi/`, `ml/models/` | Inference code and trained weights, copied byte-for-byte from `fpi_sensor_app/backend/` ([README](../ml/README.md)) |
| `assets/fpi_simulator/index.html` | The fringe simulator used in the Visualization tab (the original is in `research/fpi_simulator_original/`) |
| `packaging/` | Optional Windows `.exe` build with PyInstaller |
| `START.py`, `run.bat` | One-click local launcher |
| `.streamlit/config.toml`, `runtime.txt` | Theme, and Python 3.11 for Streamlit Cloud |

## Documentation of the numbers

- [CALCULATIONS.md](../CALCULATIONS.md): every formula.
- [MATERIAL_PROPERTY_SOURCES.md](MATERIAL_PROPERTY_SOURCES.md): every material value, where it is in the code, its source and status.
- [ASSUMPTIONS.md](ASSUMPTIONS.md): every simplification.

## Screenshots

Screenshots taken while the website edits were being made (PR #1) are in [screenshots/website/](screenshots/website/): custom mode, the one-FSR check, lens Market Validation and the Visualization tab.
