# FPI Temperature Sensor: standalone app

Upload a Fabry-Perot fringe image, enter the laser wavelength λ and lens focal length f, and get the temperature change ΔT. This folder is self-contained: it has the API, the trained models, the web page and example images. Run it on its own, edit it, and plug it into your website later.

## Start it

You need **Python 3.10–3.13** (on Windows, from python.org, with "Add python.exe to PATH" ticked during install).

| | Windows | Linux / macOS |
|---|---|---|
| Start (first run also installs everything, ~2–5 min) | double-click **`run.bat`** | `./run.sh` |
| Re-install only | `setup.bat` | `./setup.sh` |

The browser opens **http://localhost:8000** after a few seconds. Stop the app with Ctrl+C or by closing the window.

- Different port: `set PORT=9000` then `run.bat` (Windows), or `PORT=9000 ./run.sh`.
- Let other computers on your network use it: `set HOST=0.0.0.0` / `HOST=0.0.0.0 ./run.sh`.
- Docker instead: `docker build -t fpi-sensor .` then `docker run -p 8000:8000 fpi-sensor`.

Check it works (with the app running): `.venv\Scripts\python tools\test_api.py` on Windows, or `.venv/bin/python tools/test_api.py`. It measures every example in `samples/` and prints the error against the true value.

## What's where

```
fpi_sensor_app/
├─ run.bat / run.sh          start the app (runs setup the first time)
├─ setup.bat / setup.sh      create .venv and install PyTorch (CPU) + dependencies
├─ frontend/                 the web page: edit freely, no build step
│  ├─ index.html             page structure and text
│  ├─ css/style.css          all styling; colours are variables at the top (:root)
│  └─ js/
│     ├─ config.js           ← API URL and defaults: the one place to point the page elsewhere
│     ├─ api.js              every call to the API (health, predict, reference image, examples)
│     └─ app.js              page behaviour: uploads, validation, results, history
├─ backend/
│  ├─ api/app.py             the HTTP API (FastAPI); also serves frontend/ and samples/
│  ├─ fpi/                   model, image preprocessing, physics, reference rendering
│  ├─ models/                two_image.pt, single_image.pt (trained weights)
│  └─ requirements.txt
├─ samples/                  6 held-out test images (+ references) and samples.json with true ΔT
├─ tools/
│  ├─ fpi_cli.py             measure from the command line (local or via the API)
│  └─ test_api.py            quick self-test against a running server
└─ Dockerfile
```

### Common edits

| I want to… | Edit |
|---|---|
| point the page at an API on another machine | `frontend/js/config.js` → `API_URL` |
| change default λ / f, hide the examples menu, history length | `frontend/js/config.js` |
| change colours, fonts, layout | `frontend/css/style.css` (variables in `:root`) |
| change labels, add or remove fields on the page | `frontend/index.html`, then the matching code in `js/app.js` |
| change the warning texts or the JSON returned | `backend/api/app.py` → `predict()` |
| allow a website on another domain to call the API | environment variable `FPI_CORS_ORIGINS=https://your-site.com` (default `*` allows all) |
| swap in retrained models | replace the files in `backend/models/` |

Changes to `frontend/` show up on a browser refresh. Changes to `backend/` need a restart.

## Using the page

1. Choose the fringe image (drag and drop or click), or pick **Try an example** for a sample with a known answer.
2. Enter λ (375–1550 nm) and f (100–501.8 mm). The hint under the fields says how many rings fit. Below 2 rings, readings are low confidence.
3. Optional: tick **I have a reference image** and add the 25 °C image from the same setup. Without one, the server renders an ideal reference.
4. **Measure temperature** shows ΔT, T, where it sits in the measurable window, a confidence badge, warnings, details and both images. Results from the session are listed at the bottom.

## API

| Method | Path | |
|---|---|---|
| GET | `/api/health` | `{"status":"ok","models":{"two_image":true,"single_image":true}}` |
| GET | `/api/info` | accepted ranges, input formats, output fields |
| POST | `/api/predict` | multipart form: `image` (file, required), `reference` (file, optional), `wavelength_nm`, `focal_length_mm` |
| GET | `/api/reference.png?wavelength_nm=…&focal_length_mm=…` | rendered 25 °C reference image |
| GET | `/docs` | interactive API documentation |

Images: PNG, JPEG, TIFF, BMP or `.npy`; grayscale, square, with the 12.5 mm field circle filling the frame (other square sizes are resized to 256×256). Errors come back as HTTP 422 with `{"detail": "readable message"}`.

Response:
```json
{ "dT_C": 2.946666, "T_C": 27.94667, "dlambda_pm": 7.240996, "fsr_pm": 26.75555, "dlambda_over_fsr": 0.270635,
  "dn": 2.445733e-05, "window_Tmin_C": 19.556, "window_Tmax_C": 30.44397, "rings_across_field": 28.81689,
  "low_confidence": false, "near_window_edge": false, "alt_dT_C": -7.941337, "mode": "two_image",
  "wavelength_nm": 396.704, "focal_length_mm": 200.2, "warnings": [], "model": "stage2_noisy", "elapsed_ms": 12.4 }
```

```bash
curl -X POST http://localhost:8000/api/predict -F image=@samples/test_id102_cur.png -F wavelength_nm=396.704 -F focal_length_mm=200.2
```
```js
const fd = new FormData();
fd.append("image", fileInput.files[0]);
fd.append("wavelength_nm", 1064);
fd.append("focal_length_mm", 200);
const r = await (await fetch("http://localhost:8000/api/predict", { method: "POST", body: fd })).json();
console.log(r.dT_C, r.low_confidence);
```

## Later: putting it into your website

Either copy `frontend/` into your site (set `API_URL` in `config.js` to where the API runs), or call `/api/predict` from your own page as shown above. Run the API on a server with `FPI_CORS_ORIGINS` set to your site's address, behind HTTPS if your site uses HTTPS.

## Accuracy (held-out test images, through this API)

| Mode | Mean error | Mean error, normal confidence | Worst, normal confidence |
|---|---|---|---|
| fringe image only (reference rendered) | 0.12 °C | 0.07 °C | 0.42 °C |
| fringe + reference image | 0.09 °C | 0.07 °C | 0.39 °C |

About 7% of λ/f combinations (fewer than 2 rings) are flagged low confidence. Every error above 1 °C in testing was flagged. The models were trained on simulated images of this sensor design, so real camera images may need a check against a few known temperatures.

Training code, data pipeline and evaluation reports are in [`../research/phase1_pipeline`](../research/phase1_pipeline/README.md). The website's Temperature Measurement tab uses the same `fpi/` package and weights (copied into `../ml/`). Screenshots: [`../docs/screenshots/standalone_app/`](../docs/screenshots/standalone_app/). Held-out test images: [`../fpi_test_images/`](../fpi_test_images/README.md).
