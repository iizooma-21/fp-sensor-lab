# `ml/`: the trained model inside the website

Used by the website's **Temperature Measurement** tab through `core/measurement.py`.

| Path | What |
|---|---|
| `fpi/` | Inference package: ring-centre estimate, normalisation, radial profiles, network (`ProfileNet`), physics post-processing, reference rendering |
| `models/two_image.pt` | Model for a fringe image plus a reference image (training stage 2, noisy) |
| `models/single_image.pt` | Model for a fringe image alone; the 25 °C reference is rendered from λ and f (training stage 3) |
| `samples/` | 6 held-out test examples and `samples.json` with their true ΔT (the tab's "Example from the test set") |

These files are **byte-for-byte copies** of `fpi_sensor_app/backend/fpi/`, `fpi_sensor_app/backend/models/` and `fpi_sensor_app/samples/`, which in turn come from `research/phase1_pipeline/` (`stage2_noisy_best.pt` → `two_image.pt`, `stage3_single_perchan_best.pt` → `single_image.pt`). If you retrain, replace the weights in both places.

The model is valid only for the trained design: fused silica, 2 mm cavity, 12.5 mm field radius, 25 °C reference, λ = 375–1550 nm, f = 100–501.8 mm. See [`../research/phase1_pipeline/README.md`](../research/phase1_pipeline/README.md) for how it was built and how accurate it is.
