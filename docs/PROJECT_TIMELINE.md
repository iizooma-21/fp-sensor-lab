# Project timeline

From the delivery of the FPI fringe dataset to the last website change. Dates are from the files and the commit history.

## Background (before the dataset)

| Date | What |
|---|---|
| 11 Nov 2026 | First version of the Streamlit app: a general "FP Sensor Lab" (Fabry–Pérot plus optical theory) |
| 30 Nov – 1 Dec 2026 | Overhaul into the **FPI Temperature Sensor Lab**: material sliders, wavelength sensing, custom mode, prices, R² fix, Python 3.11 on Streamlit Cloud |
| 9 Dec 2026 | *FPI Sensor Lab: Cavity Material Specifications* written: the four cavity materials and their n, dn/dT, α and R ([history/](history/)) |

## Phase 0: the dataset and its audit (12 Dec 2026)

- **Dataset delivered** in four parts: part 1 (generator code, labels, ideal train/val/test), part 2 (noisy val/test), parts 3 and 4 (noisy train, two halves), plus the original single-file HTML simulator *FPI-Sensor-Lab*. 10,000 image pairs: 7,000 train, 1,500 val, 1,500 test, each in an ideal and a noisy version. See [dataset/README.md](../dataset/README.md).
- **Audit** (`research/phase0_audit/`): the two `_1` folders are byte-identical duplicates, so the dataset is 7 unique files. No NaN/Inf, no split overlap, ideal and noisy files pair up one-to-one, labels match `labels.csv`, and recomputing the physics reproduces the stored values. Findings for training: very low fringe contrast (normalise per image), the beam envelope dominates the noisy images, no 1-D profiles in the noisy files (find the ring centre first), train on Δλ/FSR, and track the few-ring and aliased cases.

## Phases 1–4: pipeline, models, training, physics (12–13 Dec 2026)

All in `research/phase1_pipeline/` ([README](../research/phase1_pipeline/README.md)).

- **Phase 1, data pipeline**: PyTorch loaders, per-image normalisation inside the field circle, ring-centre estimator (median error 0.03 px), radial profiles, rot90/flip augmentation, `.npy` cache.
- **Phase 2, candidate models**: Model A (2-D ResNet-18-lite, 2.8 M parameters) and Model B (*ProfileNet*: 1-D residual CNN on beam-corrected radial profiles, 1.3 M parameters). Model B was chosen: it reached 0.27 °C in a 41 s smoke run and trains about 15–20× faster on CPU.
- **Phase 3, training Model B**: stage 1 on ideal images (val MAE 0.064 °C), stage 2 fine-tuned on noisy images (val 0.077 °C). Test: 0.079 °C ideal, 0.092 °C noisy. One large miss (test id 799, 1.3 rings, right at the window edge).
- **Phase 4, physics post-processing**: `Predictor` runs centre → normalisation → profiles → network → ΔT, T, Δn, window. Confidence flags: *low confidence* when fewer than 2 rings fit (catches every error above 1 °C), *near window edge* when |Δλ/FSR| > 0.45.

## Phase 5: API, single-image model and standalone app (13 Dec 2026)

- **FastAPI** service with a demo page, CLI and Docker image. The server renders the 25 °C reference from λ and f when none is uploaded.
- **Stage 3 single-image model** fine-tuned on (rendered reference, noisy current) pairs: single-image val MAE dropped from 1.09 °C to 0.085 °C.
- End-to-end HTTP test over all 3,000 noisy val and test images matched the offline numbers.
- **Standalone app** `fpi_sensor_app/`: backend, a new web page, `run.bat` / `run.sh`, examples, self-test ([README](../fpi_sensor_app/README.md); screenshots in [screenshots/standalone_app/](screenshots/standalone_app/)).
- **Test pack** `fpi_test_images/`: 28 held-out test samples with the app's recorded answers.

## Website edits (13–14 Dec 2026)

Nine pull requests on this repository. Details in [CHANGELOG.md](CHANGELOG.md).

| Date | PR | Change |
|---|---|---|
| 13 Dec | #1 | Cavity materials from the specification, custom reflectivity, lens database, Visualization tab, one-FSR check |
| 13 Dec | #2 | Fix the `ImportError` after a redeploy (stale cached modules) |
| 13 Dec | #3 | Temperature Measurement tab running the trained model |
| 14 Dec | #4 | Fused-silica market match, custom fields in Visualization, PDF export, lens dropdowns |
| 14 Dec | #5 | Newport BPF and LightMachinery etalon databases, closest-match Market Validation, hysteresis defaults, FSR guidance, full Assumptions tab |
| 14 Dec | #6 | Material property sources document |
| 14 Dec | #7 | Andover spacer data for the n_eff 1.45 / 2.05 composites |
| 14 Dec | #8 | Every FPI product gets every thermal and optical coefficient, with sources |
| 14 Dec | #9 | Only the *Coefficient sources* dropdown remains under the material |

## Wrap-up (14 Dec 2026)

Everything above was brought into this repository with READMEs and the `docs/` folder.
