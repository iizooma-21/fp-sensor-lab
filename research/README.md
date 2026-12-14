# Research: from the dataset to the trained model

Everything done between receiving the dataset and shipping the standalone app, in the order it was done. Each folder has its own README with the full results.

| Folder | Phase | What it holds |
|---|---|---|
| [`phase0_audit/`](phase0_audit/README.md) | 0 | Read-only audit of the delivered dataset: file inventory, duplicates, NaN/Inf, split overlap, ideal↔noisy pairing, label and physics consistency, distributions. Script, log, JSON summary and plots |
| [`phase1_pipeline/`](phase1_pipeline/README.md) | 1–5 | PyTorch data pipeline, the two candidate models, Model B training (3 stages), physics post-processing with confidence flags, the FastAPI service and its end-to-end test. Code, logs, figures, predictions and the trained weights |
| [`fpi_simulator_original/`](fpi_simulator_original/README.md) | — | The single-file HTML fringe simulator supplied with the dataset |

## Summary of the model work

1. **Data** (Phase 1): images are z-scored inside the 12.5 mm field circle; the ring centre is estimated from point symmetry (median error 0.03 px); the target is y = Δλ/FSR in [−0.48, 0.48].
2. **Model** (Phase 2): *ProfileNet* (Model B) works on azimuthally averaged radial profiles of the reference and current images, with the Gaussian-beam trend removed, plus λ and f. 1.28 M parameters, about 4–11 ms per image on CPU. A 2-D ResNet (Model A) was built and checked too, but trains 15–20× slower.
3. **Training** (Phase 3): stage 1 on ideal images, stage 2 fine-tuned on noisy images (`two_image.pt`), stage 3 fine-tuned on (rendered reference, noisy current) pairs (`single_image.pt`). Huber loss, AdamW, cosine schedule, early stopping on validation MAE in °C.
4. **Physics** (Phase 4): Δλ = y·FSR, ΔT from the exact inverse of Δλ(ΔT), T = 25 °C + ΔT, Δn, the one-FSR window, and two flags: *low confidence* (fewer than 2 rings, known from λ and f alone) and *near window edge* (|y| > 0.45).
5. **Serving** (Phase 5): FastAPI with single-image and two-image modes; tested over HTTP on all 3,000 noisy validation and test images.

| Set (noisy, via HTTP) | Mode | MAE | MAE, normal confidence | Max, normal confidence |
|---|---|---|---|---|
| test | two image | 0.092 °C | 0.068 °C | 0.39 °C |
| test | single image | 0.118 °C | 0.070 °C | 0.42 °C |

## Reproducing

You need the dataset arrays ([`../dataset/README.md`](../dataset/README.md)) and Python with `numpy pandas matplotlib torch` (plus `fastapi uvicorn python-multipart pillow requests` for the API). See [`../docs/RUN_AND_DEPLOY.md`](../docs/RUN_AND_DEPLOY.md) for the commands in order.
