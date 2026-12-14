# FPI fringe dataset

> **In this repository:** the generator (`generate_dataset.py`, `config.json`), the usage example (`example_use.py`), and the small files from `data/` (`labels.csv`, `config_used.json`, `preview.png`). The image arrays (`*.npz`, about 1.1 GB in total) are **not committed**; `.gitignore` keeps them out. Get them from the original download or regenerate them (below).

## Where the full data lives

The dataset was delivered in four parts (the two `_1` folders in the delivery are byte-identical duplicates of parts 3 and 4; see the [audit](../research/phase0_audit/README.md)):

| Part | Folder | Files | Size |
|---|---|---|---|
| 1 | `FPI_Fringe_Dataset_part1_code_labels_ideal/fpi_dataset/` | code, `labels.csv`, `train_ideal.npz`, `val_ideal.npz`, `test_ideal.npz` | 331 MiB |
| 2 | `FPI_Fringe_Dataset_part2_noisy_val_test/fpi_dataset/data/` | `val_noisy.npz`, `test_noisy.npz` | 236 MiB |
| 3 | `FPI_Fringe_Dataset_part3_noisy_train_a/fpi_dataset/data/` | `train_noisy_part1.npz` | 275 MiB |
| 4 | `FPI_Fringe_Dataset_part4_noisy_train_b/fpi_dataset/data/` | `train_noisy_part2.npz` | 275 MiB |

The research code (`research/phase0_audit`, `research/phase1_pipeline`) takes `--data <Dataset>`, the folder that holds these four part folders.

## Regenerating it

```bash
cd dataset
pip install numpy scipy
python generate_dataset.py                                  # same dataset, seed 2026, into data/ (~16 min on 2 cores)
python arrange_for_pipeline.py --src data --dst ../Dataset  # put the files into the four-part layout
```

`generate_dataset.py` uses the same seed and config as the delivered files (`data/config_used.json`), so it remakes the same samples (tiny numeric differences are possible with other numpy/scipy versions). `arrange_for_pipeline.py` copies (or with `--link`, symlinks) the files into the layout above.

---

## Original dataset description

### FPI fringe dataset: fused silica, 12.5 mm radius, 2 mm cavity

A dataset of Fabry-Perot ring patterns for training a model that reads the wavelength shift Δλ from a pair of fringe images. Δn and ΔT are then computed from Δλ with the sensor physics.

Every image is produced with the same equations and material values as the FPI Temperature Sensor Lab. The generator was checked against the lab: Δλ, ΔT, FSR and ring radii agree on five test cases spanning 375–1550 nm and 100–500 mm.

### The task

| | What | Shape / unit |
|---|---|---|
| Input 1 | Reference image: rings at the reference temperature | 256 × 256, uint8 |
| Input 2 | Current image: rings after the temperature change | 256 × 256, uint8 |
| Input 3 | Laser wavelength λ | nm |
| Input 4 | Viewing-lens focal length f | mm |
| **Target** | **Wavelength shift Δλ** | **pm** |
| Computed afterwards | Δn and ΔT, from Δλ (see `example_use.py`) | — |

### Fixed sensor design

| Parameter | Value |
|---|---|
| Cavity material | Fused silica (Malitson Sellmeier; dn/dT = 8.3 × 10⁻⁶ /°C; α = 0.55 × 10⁻⁶ /°C; R from Fresnel ≈ 0.033–0.037) |
| Diaphragm (field) radius | 12.5 mm, inscribed in the 256 × 256 frame (one pixel ≈ 0.098 mm) |
| Cavity length | 2 mm |
| Intrinsic fringe visibility V₀ | 0.9 |
| Laser linewidth | 0.1 pm |
| Reference temperature | 25 °C |

### What varies

- **Wavelength λ:** uniform from 375 to 1550 nm.
- **Focal length f:** one of the 38 distinct focal lengths in the plano-convex lens sheet (100.0 to 501.8 mm), each equally likely.
- **Shift Δλ:** uniform within one FSR. The reference temperature sits in the middle of the one-FSR window, so Δλ lies between −0.48 and +0.48 FSR. A 2% margin is kept at each end, where +FSR/2 and −FSR/2 look identical.

With this design one FSR is 24–416 pm. That corresponds to a temperature window of **10.3 °C at 375 nm up to 42.6 °C at 1550 nm**, so ΔT in the dataset stays within about ±20 °C of 25 °C.

### Files

| File | Contents |
|---|---|
| `train_ideal.npz`, `val_ideal.npz`, `test_ideal.npz` | Ideal images plus 1D profiles |
| `train_noisy_part1.npz`, `train_noisy_part2.npz`, `val_noisy.npz`, `test_noisy.npz` | The same samples with camera and setup imperfections. The noisy training set is split into two halves of 3,500 to keep each download under 500 MB; use both, or join them with `np.concatenate` |
| `labels.csv` | One row per sample: every label, setting and noise parameter |
| `config_used.json` | The exact settings and random seed used |
| `preview.png` | Five example pairs, ideal and noisy (contrast stretched for viewing) |
| `generate_dataset.py`, `config.json` | The generator: edit the config and run it to make a new or bigger dataset |
| `example_use.py` | Loading, Δλ → Δn and ΔT, and moving a prediction into your own window |

Splits: 7,000 train, 1,500 validation, 1,500 test (random). Ideal and noisy files share the same sample ids, so the two sets can be compared one-to-one.

#### Arrays in each `.npz`

| Key | Shape | Meaning |
|---|---|---|
| `ref`, `cur` | (N, 256, 256) uint8 | Reference and current images |
| `prof_ref`, `prof_cur` (ideal files only) | (N, 1024) float32 | Intensity from centre to edge at 1024 points, at full resolution with no pixel averaging |
| `wavelength_nm`, `focal_length_mm` | (N,) | Numeric inputs |
| `dlambda_pm` | (N,) | Target |
| `dn`, `dT_C`, `fsr_pm` | (N,) | Values for checking |
| `ids` | (N,) | Row in `labels.csv` |

#### Main columns in `labels.csv`

- **Labels:** `dlambda_pm` (target), `dn`, `dT_C`, `T_C`, `fsr_pm`, `dlambda_over_fsr`, `window_Tmin_C` and `window_Tmax_C` (the one-FSR temperature window).
- **Physics:** `n_ref`, `dndt_per_C`, `alpha_per_C`, `R`, `sensitivity_pm_per_C`, `linewidth_factor_gamma`.
- **Image difficulty:**
  - `rings_across_field`: fringes from centre to edge (1.2 to 121)
  - `edge_fringe_period_px`: fringe spacing at the edge, in pixels
  - `resolved_radius_frac`: fraction of the radius where fringes are at least 2 pixels apart
- **Noise:** every `noise_*` parameter used for that sample.

### Physics

- n(T) = n_ref + (dn/dT)·ΔT
- L(T) = L·(1 + α·ΔT)
- Δλ = λ[(n + Δn)(1 + αΔT)/n − 1]
- Phase δ(ρ) = 4π·n·L·cos(arctan(ρ/f))/λ
- Airy intensity I = 1/(1 + F sin²(δ/2)), with F = 4R/(1 − R)². It is scaled by V₀·γ exactly as the lab draws it, where γ is the laser-linewidth loss.
- Each pixel is the average of 4×4 to 12×12 sub-samples. The count is chosen per sample so every fringe is sampled at least four times, which is how a camera pixel integrates light.

### Noise model (noisy files)

Both images of a pair share one setup, as a real measurement would.

| Effect | Range |
|---|---|
| Ring centre off the frame centre (misalignment) | up to ±3% of the radius in x and y |
| Extra shift of the current image (vibration) | σ = 0.2% of the radius |
| Gaussian beam illumination, waist w | 1.5–5 × the field radius |
| Laser power drift between the two images | σ = 2% |
| Defocus blur | Gaussian, σ = 0–1 pixel |
| Background light | 0–3% of full scale |
| Shot noise | Poisson, 2,000–20,000 electrons at a bright fringe (log-uniform) |
| Read noise | 5–20 electrons |
| Quantisation | 8-bit, with 10% headroom |

### Things to know before training

1. **Low fringe contrast.** Bare fused silica reflects only about 3.5% per face, so the fringes modulate the intensity by only about 6% (effective visibility ≈ 0.06). In the noisy set the rings are faint. Normalise each image (for example, subtract its mean and divide by its standard deviation inside the field) before feeding it to a network.
2. **Very fine rings.** At short focal lengths and short wavelengths, the outer rings are finer than the camera pixels. 19% of samples have edge fringes less than 2 pixels apart. In those images the outer rings blur into grey or show moiré, just as on a real 256-pixel camera. The centre, where the shift is easiest to read, is always resolved: at least the inner 26% of the radius in every sample.
3. **Few rings.** At 500 mm and 1550 nm only about 1.2 rings are visible. These are the hardest samples. `rings_across_field` lets you check the model's error against ring count.
4. **Scale the target.** The FSR changes about 17× across the wavelength range. Training on Δλ / FSR (between −0.5 and +0.5) and multiplying back is usually easier than training on raw picometres.
5. **Reference in the middle of the window.** If your sensor's window has T_ref somewhere else (for example at Tmin), use `unwrap_to_window()` in `example_use.py` to move the prediction into your window.

### Regenerating or extending

```
python generate_dataset.py                       # remakes this dataset (seed 2026)
python generate_dataset.py --config my.json --out my_data
```

Change `n_samples`, the wavelength range, focal lengths, image size, noise ranges or the design in `config.json`. The material can be `fused_silica`, `borofloat33`, `bpf_neff_1.45` or `bpf_neff_2.05`. Requirements: Python 3 with numpy and scipy. 10,000 samples take about 16 minutes on two CPU cores.
