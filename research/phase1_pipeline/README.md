> **Where this sits in the repository:** this folder holds Phases 1–5 of the model work (data pipeline, candidate models, training, physics post-processing, HTTP API). It reads the dataset described in [`../../dataset/`](../../dataset/README.md); pass `--data <Dataset>` (the folder holding the four `FPI_Fringe_Dataset_part*` folders). The Windows paths in the commands below are where the dataset lived during the project. The runnable app built from this work is [`../../fpi_sensor_app/`](../../fpi_sensor_app/README.md).
>
> Contents: `fpi/` (package), `sanity_check.py` (Phase 1), `phase2_check.py` (Phase 2), `train_model_b.py`, `plot_results.py` (Phase 3), `phase4_check.py` (Phase 4), `finetune_single.py`, `api/`, `api_e2e_test.py`, `fpi_cli.py`, `make_samples.py`, `Dockerfile` (Phase 5). Outputs: `sanity_out/`, `phase2_out/`, `runs/model_b/` (weights, histories, predictions, plots), `phase4_out/`, `api_test_out/`.

# Phase 1: FPI data pipeline (PyTorch)

```
fpi/
  dataset.py   FPIDataset, make_loaders, load_split, normalize_field, scale_scalars
  centre.py    estimate_centre (ring centre from point symmetry), radial_profile (for Model B), field_mask
  physics.py   fsr_pm(λ), dT_from_dlambda, dlambda_from_dT, target_to_dlambda, target_to_dT
sanity_check.py   loads batches, checks stats, validates the centre estimator, writes sanity_out/
```

## Use

```python
from fpi import make_loaders
L = make_loaders(r"D:\Uni work\Semester 9\Sensor technology\Project\Dataset", kind="ideal",   # then "noisy"
                 batch_size=32, num_workers=2, cache_dir=r"D:\fpi_cache")
for b in L["train"]:
    b["x"]       # (B, 2, 256, 256) float32  ref, cur z-scored inside the field circle (r <= 126.5 px), 0 outside
    b["s"]       # (B, 2)  λ and f mapped to [-1, 1] over 375–1550 nm and 100–501.8 mm (fixed ranges, API-safe)
    b["y"]       # (B,)    Δλ / FSR, in [-0.48, 0.48]
    b["centre"]  # (B, 2, 2) estimated ring centre [x, y] px for ref and cur (zeros for ideal)
    # plus dlambda_pm, fsr_pm, dT_C, wavelength_nm, focal_length_mm, id for metrics
```

- Only the 7 unique files are read; the `_1` duplicate folders are skipped. Nothing is written under the dataset folder.
- `cache_dir` (optional): first run writes uncompressed `.npy` copies (~2.5 GB total) plus centre estimates; later runs memory-map them and start in about a second.
- Training split uses random rot90/flip augmentation (applied to ref and cur together, centres transformed to match). Turn off with `augment_train=False`.
- Predictions back to physics: `physics.target_to_dT(y_pred, λ)` (FSR is computed from λ, so the API needs only λ).
- Model B profile: `radial_profile(b["x"], b["centre"], n_r=1024)` gives (B, 2, 1024).

## Sanity check results (cloud CPU, 4 cores)

| Check | Result |
|---|---|
| Sizes | ideal and noisy: 7,000 / 1,500 / 1,500; same ids and labels in both |
| Normalised x | mean 0, std 1.000 inside field, exactly 0 outside, all finite |
| y = Δλ/FSR | [-0.480, 0.480] in every split |
| Physics | FSR(λ) rel err 1.5e-7; y → ΔT max err 2.5e-6 °C |
| Loader speed | ~1,400–1,600 samples/s with 2 workers (~5 s of loading per epoch) |
| Centre estimator vs true offsets (up to ±3.8 px per axis) | median 0.03 px, 95th pct 0.5 px, worst 2.3 px; ~3 ms/image |
| … by ring count | <2 rings: median 0.54 px · 2–4: 0.21 · 4–10: 0.05 · ≥10: ≤0.04 px |
| Ideal radial profile vs the dataset's true `prof_ref` | median correlation 0.9998 |
| Noisy profile vs ideal, 200 most off-centre samples | correlation 0.65 at frame centre → 0.96 with estimated centre |
| Augmentation | re-estimated centres match transformed centres exactly |

First build of the noisy loaders takes ~70 s (decompression + centre estimation); cached runs are instant.

## Notes for Phase 2

- Noisy radial profiles carry a strong smooth trend from the Gaussian beam (see `sanity_out/radial_profiles.png`). Removing a low-order fit per profile, or letting the first conv layer learn it, will likely help Model B.
- Centre error is largest on <2-ring images, but there the fringe period is >35 px, so a 0.5 px error barely blurs the profile.

## Re-run

```
pip install -r requirements.txt
python sanity_check.py --data "D:\Uni work\Semester 9\Sensor technology\Project\Dataset" --out sanity_out --cache D:\fpi_cache --workers 2
```
On Windows keep `--workers` at 0–2 if RAM is tight; the noisy + ideal train sets are ~0.9 GB each in memory without a cache.

---

# Phase 2: candidate models (`fpi/models.py`)

Both models predict y = Δλ/FSR; `physics.target_to_dT(y, λ)` gives °C.

| | Model A `ResNet18Lite` | Model B `ProfileNet` (primary) |
|---|---|---|
| Input | x (2,256,256) + a (r/128)² channel about the estimated ring centre | ref/cur radial profiles (2,1024) about each image's estimated centre, beam trend removed, + a (r/r_max)² channel |
| Encoder | ResNet-18 layout [2,2,2,2], widths 32/64/128/192, full-res stem, pooled to 4×4 | residual 1D CNN, 5 stride-2 stages (1024 → 32), widths 32–128, flattened 32×64 |
| λ, f fusion | after the encoder: MLP embedding (64) concatenated with features → MLP head | same |
| Parameters | 2,834,809 | 1,280,065 |

**Model B front end** (`ProfileFrontend`, no weights): azimuthal average over 128 angles about the estimated centre, then a least-squares fit of a + b·u + c·u² (u = (r/r_max)²) to the mean of the ref and cur profiles (they share one laser beam), subtracted from both, then each profile standardised. On val_noisy this lifts the median correlation between noisy and ideal profiles from 0.58 to 0.994. Profiles are rotation invariant and have no learnable parts, so they can be precomputed once (8,500 in ~23 s), which makes Model B training very fast.

## Checks (`phase2_check.py`, results in `phase2_out/`)

- Forward and backward on real ideal and noisy batches: correct output shape, finite loss, every parameter gets a finite non-zero gradient (A 75/75, B 93/93 tensors).

CPU inference per image, batch 1 (ms; 4-core cloud CPU):

| Step | 1 thread | 4 threads |
|---|---|---|
| Centre estimate (ref + cur) | 6.1 | 1.8 |
| Model B front end (profiles) | 2.5 | 0.8 |
| Model B network | 2.4 | 1.7 |
| **Model B end to end** | **≈ 11** | **≈ 4.3** |
| **Model A** (+ centre estimate) | **52** (+6) | **17** (+2) |

Batched (32), per image: Model B 1.2 ms, Model A 22 ms (4 threads).

## Smoke tests (not Phase 3 training)

| Test | Model B | Model A |
|---|---|---|
| Overfit 64 ideal samples | loss 0.28 → 0.0015 in 300 steps (38 s), MAE 0.19 °C | loss 0.24 → 0.0046 in 150 steps (15 min), MAE 0.27 °C |
| Brief real run, ideal train | 3 epochs, 41 s: **val MAE 6.7 → 0.27 °C** | 120 steps: loss 0.25 → 0.037; ~9 min per epoch on this CPU |

Model B is already under the 0.5 °C ideal target after a 41 s smoke run; Model A trains about 15–20× slower per epoch on CPU. The full check takes ~20 min on a 4-core CPU, almost all of it Model A.

```
python phase2_check.py --data "D:\Uni work\Semester 9\Sensor technology\Project\Dataset" --out phase2_out --cache D:\fpi_cache
```

---

# Phase 3: Model B training (`train_model_b.py`, results in `runs/model_b/`)

Setup: profiles precomputed once (front end has no weights). Huber loss (β = 0.02) on Δλ/FSR, AdamW (wd 1e-4), linear warm-up then cosine decay, batch 64, gradient clip 5, early stopping on val MAE in °C (patience 15). Light augmentation: ±5% profile gain; plus random white noise in stage 2.

| Stage | Data | LR | Epochs run | Best epoch | Best val MAE | Time |
|---|---|---|---|---|---|---|
| 1 | ideal | 2e-3 | 80 | 77 | 0.064 °C | 17 min |
| 2 | noisy, starting from stage 1 best | 7e-4 | 58 (early stop) | 43 | 0.077 °C | 12 min |

The stage-1 model already scored 0.111 °C on noisy val before fine-tuning; stage 2 brought it to 0.077 °C while keeping ideal val at 0.074 °C.

## Test results (evaluated once, after training)

| Model | Test set | MAE | p95 | Max |
|---|---|---|---|---|
| Stage 1 best | ideal | **0.079 °C** | 0.18 °C | 28.7 °C (1 sample) |
| Stage 2 best | noisy | **0.092 °C** | 0.23 °C | 22.6 °C (1 sample) |
| Stage 2 best | ideal | 0.094 °C | 0.20 °C | 34.3 °C (1 sample) |

Targets were < 0.5 °C ideal and < 1–2 °C noisy.

**By wavelength** (MAE / p95, °C; window half-width shown for scale):

| λ (nm) | n | Stage 1, ideal test | Stage 2, noisy test | ±window |
|---|---|---|---|---|
| 375–500 | 165 | 0.025 / 0.071 | 0.038 / 0.096 | ±6.0 |
| 500–700 | 259 | 0.035 / 0.098 | 0.047 / 0.117 | ±8.2 |
| 700–900 | 254 | 0.047 / 0.126 | 0.058 / 0.147 | ±11.0 |
| 900–1100 | 259 | 0.060 / 0.183 | 0.074 / 0.218 | ±13.7 |
| 1100–1300 | 268 | 0.072 / 0.201 | 0.090 / 0.238 | ±16.5 |
| 1300–1550 | 295 | 0.198 / 0.307 | 0.210 / 0.352 | ±19.6 |

Short wavelengths are the *easiest* in °C: the one-FSR window is narrow (±6 °C at 375 nm), so a given error in Δλ/FSR is few degrees. Error grows with λ because one FSR spans more °C. The 1300–1550 nm bin mean is inflated by one sample; without it, it is 0.10 °C (ideal) and 0.13 °C (noisy).

**The one big miss (test id 799):** λ = 1353 nm, f = 501.8 mm, only 1.3 rings, true Δλ/FSR = +0.479, right at the window edge. Since +FSR/2 and −FSR/2 look identical, the model predicted a negative shift (−0.13 to −0.44 FSR), a 23–34 °C error. Error also rises for fewer than ~2 rings in general (MAE ≈ 0.4 °C there). Options for Phase 4: flag predictions within ~3% of ±FSR/2 as ambiguous, or have the model output (cos 2πy, sin 2πy) so edge cases fail gracefully.

Files: `stage1_ideal_best.pt`, `stage2_noisy_best.pt` (state_dict + epoch + val metrics), `*_history.json`, `train_log.txt`, `config.json`, `test_results.json`, `pred_*.npy` (id, predicted y), `learning_curves.png`, `test_errors.png`.

```
python train_model_b.py --data "<Dataset>" --cache D:\fpi_cache --out runs\model_b          # ~30 min on 4 cores
python train_model_b.py --data "<Dataset>" --cache D:\fpi_cache --out runs\model_b --test   # one-time test evaluation
python plot_results.py --run runs\model_b --labels "<Dataset>\FPI_Fringe_Dataset_part1_code_labels_ideal\fpi_dataset\data\labels.csv"
```
Since this run, `train_model_b.py` also scores the starting weights before each stage, so fine-tuning can never end worse than it started. The saved run was not affected because stage 2 improved on stage 1.

---

# Phase 4: physics post-processing (`fpi/postprocess.py`, `fpi/predictor.py`)

```python
from fpi import Predictor
p = Predictor("runs/model_b/stage2_noisy_best.pt")
r = p.predict(cur_uint8, wavelength_nm=1064, focal_length_mm=200, ref=ref_uint8)
# {'dlambda_over_fsr', 'dlambda_pm', 'fsr_pm', 'dT_C', 'T_C', 'dn', 'window_Tmin_C', 'window_Tmax_C',
#  'rings_across_field', 'low_confidence', 'near_window_edge', 'alt_dT_C'}
```

`Predictor` runs the whole chain: ring-centre estimate → field normalisation → profiles + beam-trend removal → Model B → `postprocess()`. About 6.7 ms per image on CPU.

**Physics** (`postprocess`, deterministic, from `generate_dataset.py` / `example_use.py`):
FSR = λ² / (2 n₀ L) · Δλ = y · FSR · ΔT = 2r / (b + √(b² + 4ar)) with r = Δλ/λ, a = (dn/dT)·α/n₀, b = (dn/dT)/n₀ + α · T = 25 °C + ΔT · Δn = (dn/dT)·ΔT · window = T_ref + ΔT(∓FSR/2) · rings = 2 n₀ L (1 − cos atan(12.5 mm / f)) / λ.
`unwrap_to_window()` moves a reading into your own window if T_ref is not in its middle (as in `example_use.py`).
Check: fed the true labels, every output matches `labels.csv` over all 10,000 rows (max difference 1e-13).

**Confidence flags**
- `low_confidence`: fewer than 2 rings across the field. It depends only on λ and f, so it is known before the image is taken. I chose it on the val sets, where it caught every error above 1 °C; on the test sets it also caught all 5 (including the 23–34 °C wrap failure on id 799). It flags 7.1% of samples.
- `near_window_edge`: |Δλ/FSR| > 0.45, the reading sits near ±FSR/2 where both sides look alike. `alt_dT_C` gives the reading on the other side. Informational only: on its own it would not have caught id 799, because the model predicted −0.13 there, far from the edge.

**Re-evaluated with the flags** (stage 2 model; the predictor reproduces the Phase 3 predictions to 2e-7):

| Set | MAE all | Max all | Flagged | Errors > 1 °C caught | MAE confident | p95 confident | Max confident |
|---|---|---|---|---|---|---|---|
| noisy val | 0.077 | 1.39 | 7.1% | 1/1 | 0.066 | 0.19 | 0.38 |
| noisy test | 0.092 | 22.6 | 7.1% | 3/3 | 0.068 | 0.20 | 0.39 |
| ideal val | 0.074 | 1.13 | 7.1% | 2/2 | 0.063 | 0.18 | 0.40 |
| ideal test | 0.094 | 34.3 | 7.1% | 2/2 | 0.062 | 0.17 | 0.55 |

So with the flag, no unflagged reading on any set is off by more than 0.55 °C. The flagged readings average 0.2–0.5 °C but carry the rare large failures.

I did not retrain with a (cos 2πy, sin 2πy) output: the failures are all few-ring images, and the λ/f flag already isolates them with no retraining.

**Heads-up for Phase 5:** the API plan renders the reference image instead of receiving it. I tested that on noisy val, pairing the *ideal* (rendered) reference with the noisy current image. MAE rises from 0.077 to **1.09 °C** (p95 4.5 °C), because the trained model expects the reference to share the current image's beam and offset. It is still inside the 1–2 °C target, but a short fine-tune on (ideal ref, noisy cur) pairs, which the dataset already contains, should bring it back down.

`phase4_check.py` reproduces all of the above (`phase4_out/`).

---

# Phase 5: HTTP API for your website (`api/`)

## What was added

| Piece | File |
|---|---|
| HTTP API (FastAPI, CORS enabled, JSON out) | `api/app.py` |
| Demo page, served at `/` | `api/static/index.html` |
| Command-line tool (local or via the API) | `fpi_cli.py` |
| Reference rendering on the server | `fpi/render.py` (matches the dataset's reference images within 1 grey level; ~30 ms, cached) |
| Single-image model (server renders the reference) | `runs/model_b/stage3_single_perchan_best.pt`, trained by `finetune_single.py` |
| Example images (held-out test samples, with true ΔT) | `samples/` + `samples/samples.json` |
| End-to-end API test | `api_e2e_test.py` → `api_test_out/` |
| Docker image | `Dockerfile`, `requirements-api.txt` |

## Two modes

- **Single image** (default): send only the current fringe image. The server renders the ideal 25 °C reference for that λ and f. This uses a model fine-tuned on (rendered reference, noisy current) pairs. The fine-tune profiles each image's beam trend separately (`shared_trend=False`). Before fine-tuning, this mode had a val MAE of 1.09 °C; after, **0.085 °C**.
- **Two image**: also send `reference`, a 25 °C image from the same setup. This uses the stage 2 model.

## End-to-end test through HTTP (all 1,500 val and 1,500 test noisy images, uploaded as PNG)

| Set | Mode | MAE | p95 | Flagged | Errors > 1 °C flagged | MAE unflagged | Max unflagged | Server time |
|---|---|---|---|---|---|---|---|---|
| noisy val | two image | 0.077 °C | 0.22 | 7.1% | 1/1 | 0.066 | 0.38 | 17 ms |
| noisy val | single image | 0.085 °C | 0.22 | 7.1% | 4/4 | 0.071 | 0.32 | 39 ms |
| noisy test | two image | 0.092 °C | 0.23 | 7.1% | 3/3 | 0.068 | 0.39 | 13 ms |
| noisy test | single image | 0.118 °C | 0.22 | 7.1% | 4/4 | 0.070 | 0.42 | 37 ms |

The API results match the offline evaluation. The test-set single-image MAE is pulled up by the same few-ring samples (max 29 °C, all flagged `low_confidence`). Bad inputs return HTTP 422 with a readable message (out-of-range λ or f, unreadable file, blank or non-square image). A CORS preflight from another origin is accepted.

## Run it

```bash
pip install -r requirements-api.txt          # on Windows the same; for CPU-only torch see pytorch.org
uvicorn api.app:app --host 0.0.0.0 --port 8000
# open http://localhost:8000 for the demo page, http://localhost:8000/docs for interactive API docs
```
or with Docker:
```bash
docker build -t fpi-api .
docker run -p 8000:8000 -e FPI_CORS_ORIGINS=https://your-site.com fpi-api
```
Set `FPI_CORS_ORIGINS` to your website's origin in production (default `*` allows any site).

## Endpoints

| Method | Path | |
|---|---|---|
| GET | `/health` | `{"status":"ok","models":{"two_image":true,"single_image":true}}` |
| GET | `/info` | accepted ranges, input formats, output fields, model details |
| POST | `/predict` | multipart form: `image` (file, required), `reference` (file, optional), `wavelength_nm`, `focal_length_mm` |
| GET | `/reference.png?wavelength_nm=…&focal_length_mm=…` | the rendered reference image (useful to display on your site) |
| GET | `/` and `/docs` | demo page; auto-generated API docs |

Images: PNG, JPEG, TIFF, BMP or `.npy`; grayscale (colour is converted), square, with the 12.5 mm field circle inscribed in the frame. Other square sizes are resized to 256×256 (a warning is returned).

**Response** (`POST /predict`):
```json
{
  "dT_C": 2.946666, "T_C": 27.94667, "dlambda_pm": 7.240996, "fsr_pm": 26.75555, "dlambda_over_fsr": 0.270635,
  "dn": 2.445733e-05, "window_Tmin_C": 19.556, "window_Tmax_C": 30.44397, "rings_across_field": 28.81689,
  "low_confidence": false, "near_window_edge": false, "alt_dT_C": -7.941337,
  "mode": "two_image", "wavelength_nm": 396.704, "focal_length_mm": 200.2,
  "warnings": [], "model": "stage2_noisy", "elapsed_ms": 12.4
}
```
Show `warnings` to the user. If `low_confidence` is true (fewer than 2 rings at this λ/f), treat the reading as unreliable.

## Calling it from your website

```html
<input type="file" id="img"> <input id="lam" value="1064"> <input id="f" value="200">
<button onclick="measure()">Measure</button> <pre id="out"></pre>
<script>
const API = "https://your-api-host:8000";            // where the API runs
async function measure() {
  const fd = new FormData();
  fd.append("image", document.getElementById("img").files[0]);
  // fd.append("reference", refFile);                // optional
  fd.append("wavelength_nm", document.getElementById("lam").value);
  fd.append("focal_length_mm", document.getElementById("f").value);
  const res = await fetch(`${API}/predict`, { method: "POST", body: fd });
  const r = await res.json();
  if (!res.ok) { document.getElementById("out").textContent = "Error: " + r.detail; return; }
  document.getElementById("out").textContent =
    `ΔT = ${r.dT_C.toFixed(2)} °C, T = ${r.T_C.toFixed(2)} °C` + (r.low_confidence ? " (low confidence)" : "");
}
</script>
```
Do not set a `Content-Type` header yourself; the browser adds the multipart boundary.

**curl:**
```bash
curl -X POST http://localhost:8000/predict \
  -F image=@samples/test_id102_cur.png -F wavelength_nm=396.704 -F focal_length_mm=200.2
curl -X POST http://localhost:8000/predict \
  -F image=@samples/test_id102_cur.png -F reference=@samples/test_id102_ref.png \
  -F wavelength_nm=396.704 -F focal_length_mm=200.2
```

**Python / CLI:**
```bash
python fpi_cli.py samples/test_id102_cur.png --wavelength 396.704 --focal 200.2                       # local, no server
python fpi_cli.py samples/test_id102_cur.png --wavelength 396.704 --focal 200.2 --url http://localhost:8000
```
(true ΔT for that sample: +2.971 °C; see `samples/samples.json` for the others)

## Notes

- **ONNX:** the original plan mentioned ONNX export. I kept PyTorch on CPU, because it is already 13–40 ms per request and the centre estimator uses FFTs that ONNX handles poorly. ONNX would only matter for hosting without PyTorch.
- **Training range:** the model was trained only on simulated images from this sensor design, with λ 375–1550 nm and f 100–501.8 mm. Real camera images may need calibration against a few known temperatures.
- **Hosting:** the API is stateless and holds no data, so it can run behind your site's reverse proxy or on a separate host. Use HTTPS in production when the site is served over HTTPS, since browsers block mixed content.

---

**Standalone app:** the runnable app (API + web page + models, with run.bat / run.sh) now lives in `fpi_sensor_app/` and `fpi_sensor_app.zip`. Its API routes are under `/api/` (for example `/api/predict`). This research folder keeps the training and evaluation code.
