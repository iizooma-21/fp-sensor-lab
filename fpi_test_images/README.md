# FPI test images

28 held-out samples from the dataset's **test split** (never seen in training), for checking the standalone app ([`../fpi_sensor_app/`](../fpi_sensor_app/README.md)) and the website's Temperature Measurement tab by hand.

## Contents

| Path | What |
|---|---|
| `noisy/` | The realistic images (camera noise, beam, misalignment). **Use these first.** |
| `ideal/` | The same 28 samples without noise, same file names, for comparison |
| `test_images.csv` | One row per sample: inputs, true answer, difficulty and what the app returned (opens in Excel) |

Each sample has `NN_idXXXX_current.png` (the fringe image) and `NN_idXXXX_reference.png` (25 °C, same setup). `XXXX` is the row id in `dataset/data/labels.csv`.

### Columns of `test_images.csv`

- `wavelength_nm`, `focal_length_mm`: type these into the page.
- `true_dT_C`, `true_T_C`, `true_dlambda_pm`: the correct answer.
- `rings_across_field`, `difficulty`: easy / medium (few rings) / hard (fine or aliased rings, or near the window edge) / low confidence (< 2 rings).
- `app_dT_image_only`, `app_dT_with_reference`: what the standalone app returned with only the current image, and with the reference image uploaded too.
- `app_error_*`: app minus true, °C.

## How to test

1. Start the app (`fpi_sensor_app/run.bat` or `run.sh`, then http://localhost:8000), or open the website's **Temperature Measurement** tab.
2. Upload `noisy/NN_..._current.png` as the fringe image.
3. Type the row's wavelength and focal length from `test_images.csv`.
4. Measure, and compare with `true_dT_C`.
5. Optional: add `NN_..._reference.png` as the reference image and measure again.

## What to expect

- **Rows 1–22** (normal confidence): within about 0.3 °C of the true value in both modes.
- **Rows 23–28** (fewer than 2 rings, flagged *Low confidence*): usually close, but **row 23** (sample 799) is the known failure: true +17.8 °C, the app reads about −7 °C, because the shift sits right at the edge of the window, where both edges look the same.

The website's tab was checked against this pack in PR #3: every reading matched the standalone app's recorded value to within 0.0015 °C.
