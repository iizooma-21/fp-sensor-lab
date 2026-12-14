# Running, testing and deploying

Python 3.10–3.13 for everything; the website is deployed on Python 3.11 (`runtime.txt`).

## 1. The Streamlit website

```bash
pip install -r requirements.txt        # installs CPU-only torch from download.pytorch.org
streamlit run app.py                   # http://localhost:8501
```

On Windows you can double-click `run.bat` (it runs `START.py`, which installs missing packages and opens the browser).

**Streamlit Community Cloud:** main file `app.py`, Python 3.11. `requirements.txt` pulls CPU-only torch through `--extra-index-url https://download.pytorch.org/whl/cpu`; the default Linux torch would download about 7 GB of CUDA libraries that Cloud cannot use. The app holds both models in about 0.7 GB of memory. After an in-place update the app reloads its `core` modules by itself (PR #2); if it still shows an old error, use *Manage app → ⋮ → Reboot*.

**Windows .exe (optional):** `packaging\build_exe.bat` builds `dist\FPSensorLab\FPSensorLab.exe` with PyInstaller, bundling `core`, `views`, `assets` and `ml`.

The folders `dataset/`, `research/`, `fpi_sensor_app/`, `fpi_test_images/` and `docs/` are not used by the website and do not affect the deployment.

## 2. The standalone measurement app

```bash
cd fpi_sensor_app
./run.sh            # Linux / macOS (first run creates .venv and installs CPU torch, 2–5 min)
run.bat             # Windows
# then http://localhost:8000 ; API docs at http://localhost:8000/docs
.venv/bin/python tools/test_api.py     # self-test against the 6 examples (app must be running)
```

Docker: `docker build -t fpi-sensor . && docker run -p 8000:8000 fpi-sensor`. In production set `FPI_CORS_ORIGINS` to the website's origin and serve over HTTPS. Details in [`fpi_sensor_app/README.md`](../fpi_sensor_app/README.md).

## 3. The dataset

```bash
cd dataset
pip install numpy scipy
python generate_dataset.py                                  # ~16 min on 2 cores, writes data/*.npz
python arrange_for_pipeline.py --src data --dst ../Dataset  # four-part layout used by the research code
python example_use.py                                       # loading and Δλ → ΔT example
```

Or place the original download in `Dataset/` (ignored by git). See [`dataset/README.md`](../dataset/README.md).

## 4. The research pipeline (in order)

`<Dataset>` is the folder holding the four `FPI_Fringe_Dataset_part*` folders. `--cache` is optional but makes later runs start in about a second (it needs about 2.5 GB).

```bash
# Phase 0: audit (numpy, pandas, matplotlib)
python research/phase0_audit/audit_dataset.py --data <Dataset> --out audit_out

cd research/phase1_pipeline
pip install -r requirements.txt                                 # numpy pandas matplotlib torch
python sanity_check.py  --data <Dataset> --out sanity_out --cache <cache>                 # Phase 1
python phase2_check.py  --data <Dataset> --out phase2_out --cache <cache>                 # Phase 2 (~20 min)
python train_model_b.py --data <Dataset> --cache <cache> --out runs/model_b               # Phase 3 (~30 min, 4 cores)
python train_model_b.py --data <Dataset> --cache <cache> --out runs/model_b --test        # one-time test evaluation
python plot_results.py  --run runs/model_b --labels <Dataset>/FPI_Fringe_Dataset_part1_code_labels_ideal/fpi_dataset/data/labels.csv
python phase4_check.py  --data <Dataset> --run runs/model_b --out phase4_out --cache <cache>   # Phase 4
python finetune_single.py --data <Dataset> --cache <cache> --run runs/model_b --per-channel-trend   # Phase 5 single-image model
python finetune_single.py --data <Dataset> --cache <cache> --run runs/model_b --per-channel-trend --test

# Phase 5: API and its end-to-end test
pip install -r requirements-api.txt
uvicorn api.app:app --port 8000 &
python api_e2e_test.py --data <Dataset> --url http://localhost:8000
python make_samples.py <Dataset> samples                         # writes the 6 example images + samples.json
```

The outputs of the original runs are committed next to the scripts (`sanity_out/`, `phase2_out/`, `runs/model_b/`, `phase4_out/`, `api_test_out/`), so nothing needs re-running to read the results.

## 5. Updating the model in the website after retraining

1. Copy `runs/model_b/stage2_noisy_best.pt` to `fpi_sensor_app/backend/models/two_image.pt` and `ml/models/two_image.pt`.
2. Copy `runs/model_b/stage3_single_perchan_best.pt` to `fpi_sensor_app/backend/models/single_image.pt` and `ml/models/single_image.pt`.
3. If `fpi/` changed, copy it to `fpi_sensor_app/backend/fpi/` and `ml/fpi/`.
4. Check with `fpi_test_images/` (see its README).
