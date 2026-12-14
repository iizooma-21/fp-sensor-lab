# FPI Temperature Sensor Lab

A complete Fabry–Pérot interferometer (FPI) temperature-sensor project: a synthetic fringe-image dataset, a trained neural network that reads temperature from a fringe image, a standalone measurement app, and an interactive Streamlit website that designs, simulates, calibrates and market-checks the sensor.

**Live website entry point:** `streamlit run app.py` (the same file Streamlit Community Cloud runs).

## What is in this repository

| Folder / file | What it is | README |
|---|---|---|
| `app.py`, `views/`, `core/`, `ml/`, `assets/`, `requirements.txt` | **The Streamlit website** (FPI Temperature Sensor Lab): Sensor Lab with five result tabs, and a Theory page | [docs/WEBSITE.md](docs/WEBSITE.md) |
| [`dataset/`](dataset/) | **FPI fringe dataset**: generator, config, labels, preview. The image arrays (~1.1 GB of `.npz`) are not committed | [dataset/README.md](dataset/README.md) |
| [`research/phase0_audit/`](research/phase0_audit/) | **Phase 0**: integrity audit of the dataset | [README](research/phase0_audit/README.md) |
| [`research/phase1_pipeline/`](research/phase1_pipeline/) | **Phases 1–5**: data pipeline, model design, training, physics post-processing, HTTP API, with logs, figures and trained weights | [README](research/phase1_pipeline/README.md) |
| [`research/fpi_simulator_original/`](research/fpi_simulator_original/) | The original single-file HTML fringe simulator supplied with the dataset (later embedded in the website) | [README](research/fpi_simulator_original/README.md) |
| [`fpi_sensor_app/`](fpi_sensor_app/) | **Standalone temperature-measurement app** (FastAPI backend + web page + trained models) | [README](fpi_sensor_app/README.md) |
| [`fpi_test_images/`](fpi_test_images/) | 28 held-out test images (noisy and ideal) with true answers, for checking the app and the website | [README](fpi_test_images/README.md) |
| [`docs/`](docs/) | Timeline, change log, running and deployment, assumptions, references, material property sources, source spreadsheets, screenshots | [docs/README.md](docs/README.md) |
| `CALCULATIONS.md` | Every formula the website computes | — |

## How the pieces fit together

```
 dataset/generate_dataset.py ──► 10,000 simulated ring-image pairs (ideal + noisy), labels.csv
            │
            ▼
 research/phase0_audit ──► checks integrity, duplicates, label ranges, physics
            │
            ▼
 research/phase1_pipeline ──► loaders ─► Model B (ProfileNet, radial profiles) ─► training
            │                  ─► physics post-processing + confidence flags ─► FastAPI
            │
            ├──► trained weights: two_image.pt (stage 2), single_image.pt (stage 3)
            ▼
 fpi_sensor_app/ ──► standalone app: upload a fringe image, get ΔT
            │
            ▼ (same fpi/ package and weights, copied unchanged into ml/)
 Streamlit website ──► Temperature Measurement tab, plus Sensor Lab, Visualization,
                       Market Validation and Theory
```

The sensor physics is the same everywhere: the dataset generator, the pipeline's post-processing, the standalone app and the website all use

- n(T) = n_ref + (dn/dT)·ΔT, L(T) = L·(1 + α·ΔT)
- Δλ = λ[(n + Δn)(1 + αΔT)/n − 1] ≈ λ(dn/dT / n + α)·ΔT
- FSR = λ² / (2nL), Airy intensity I = 1 / (1 + F sin²(δ/2)), F = 4R/(1 − R)², δ = 4πnL·cosθ / λ

## Headline results

Trained design: fused silica, 2 mm cavity, 12.5 mm field radius, 25 °C reference, λ = 375–1550 nm, f = 100–501.8 mm.

| Model | Test set | Mean abs. error | Mean error, normal confidence | Worst, normal confidence |
|---|---|---|---|---|
| Two-image (fringe + reference) | noisy test, 1,500 images | 0.092 °C | 0.068 °C | 0.39 °C |
| Single-image (reference rendered) | noisy test, 1,500 images | 0.118 °C | 0.070 °C | 0.42 °C |

About 7 % of λ/f combinations give fewer than 2 rings and are flagged *low confidence*; every error above 1 °C in testing was flagged. Full tables are in [research/phase1_pipeline/README.md](research/phase1_pipeline/README.md).

## Quick start

| I want to… | Do this |
|---|---|
| Run the website | `pip install -r requirements.txt` then `streamlit run app.py` (or double-click `run.bat` on Windows) |
| Run the standalone measurement app | `cd fpi_sensor_app` then `run.bat` (Windows) or `./run.sh` and open http://localhost:8000 |
| Regenerate the dataset | `cd dataset` then `pip install numpy scipy` and `python generate_dataset.py` (about 16 min) |
| Re-run the audit, training or evaluation | see [docs/RUN_AND_DEPLOY.md](docs/RUN_AND_DEPLOY.md) |

## Project history

The full timeline from the delivery of the dataset to the last website change is in [docs/PROJECT_TIMELINE.md](docs/PROJECT_TIMELINE.md), and every website pull request (#1–#9) is summarised in [docs/CHANGELOG.md](docs/CHANGELOG.md).
