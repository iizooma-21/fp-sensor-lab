# Phase 0: FPI fringe dataset audit

Run on 12 Dec 2026 with `audit_dataset.py` (this folder), read-only over `Dataset/`. Full numbers are in `audit_log.txt`, `files.csv` and `audit_summary.json`.

## Verdict on the `_1` folders

**Both are exact duplicates. Delete them or ignore them.**

| Pair | File SHA-256 | Every array | Image pairs in common |
|---|---|---|---|
| `part3_noisy_train_a` vs `part3_noisy_train_a_1` (`train_noisy_part1.npz`) | identical | identical | 3,500 / 3,500 |
| `part4_noisy_train_b` vs `part4_noisy_train_b_1` (`train_noisy_part2.npz`) | identical | identical | 3,500 / 3,500 |

So the real dataset is 7 files, not 9: ideal train/val/test (part 1), noisy val/test (part 2), noisy train halves 1 and 2 (parts 3 and 4).

## Files, shapes, counts

| File | N | Keys |
|---|---|---|
| `train_ideal.npz` | 7,000 | ref, cur (N,256,256) uint8; prof_ref, prof_cur (N,1024) float32; ids int64; wavelength_nm, focal_length_mm, dlambda_pm, dT_C, fsr_pm float32; dn float64 |
| `val_ideal.npz`, `test_ideal.npz` | 1,500 each | same |
| `train_noisy_part1.npz`, `train_noisy_part2.npz` | 3,500 each | same minus prof_ref / prof_cur |
| `val_noisy.npz`, `test_noisy.npz` | 1,500 each | same minus prof_ref / prof_cur |

Totals: 7,000 / 1,500 / 1,500, as expected. All keys present, all first dimensions consistent, no missing or extra keys.

## Integrity checks (all pass)

- **NaN / Inf:** none in any array or in `labels.csv` (10,000 rows, 0 empty cells).
- **Split overlap:** train ∩ val, train ∩ test and val ∩ test are all empty, in both the ideal and noisy sets. No image pair appears twice anywhere.
- **Ideal ↔ noisy pairing:** each split's ideal and noisy files hold exactly the same ids, so they can be matched one-to-one by `ids`.
- **Labels agree:** npz labels match `labels.csv` (max relative difference 6e-8, float32 rounding), and every file's `split` matches the csv.
- **Physics agrees:** recomputing ΔT from Δλ and FSR from λ with the generator's formulas reproduces the stored values (max error 2e-6 °C, 1.5e-7 relative).
- **Images:** no blank images, no ref == cur pairs.
- **Outliers:** none in Δλ, ΔT, FSR, λ, f or Δλ/FSR. The "outliers" flagged in ring count, edge fringe period and resolved radius are just the long tails of skewed distributions, by design.

## Label ranges

| Quantity | Min | Max | Notes |
|---|---|---|---|
| Δλ (pm), target | −193.3 | +195.7 | peaked at 0, because FSR is small at short λ |
| Δλ / FSR | −0.480 | +0.480 | uniform: this is the right training target |
| ΔT (°C) | −20.0 | +20.2 | triangle-shaped; window is ±5 °C at 375 nm, ±21 °C at 1550 nm |
| FSR (pm) | 23.9 | 415.7 | |
| λ (nm) | 375 | 1550 | uniform |
| f (mm) | 100 | 501.8 | 38 lenses, roughly equal share |
| Rings across field | 1.16 | 120.8 | median 12 |
| Edge fringe period (px) | 0.54 | 55 | 18.8% below 2 px (outer rings aliased) |

Train, val and test have the same distributions (see `label_distributions.png`).

## Δλ → ΔT formula (from `generate_dataset.py` / `example_use.py`)

Forward: Δλ = λ · [ (n₀ + dn/dT·ΔT)(1 + α·ΔT) / n₀ − 1 ]

Inverse used by the lab (stable root of the quadratic):
a = (dn/dT)·α / n₀, b = (dn/dT)/n₀ + α, r = Δλ / λ
**ΔT = 2r / (b + √(b² + 4ar))**, and T = 25 °C + ΔT, Δn = (dn/dT)·ΔT

with fused silica dn/dT = 8.3e-6 /°C, α = 0.55e-6 /°C, n₀ from the Malitson Sellmeier at λ, and FSR = λ² / (2·n₀·L), L = 2 mm. Small-signal sensitivity is λ(dn/dT/n₀ + α): 2.3 pm/°C at 375 nm up to 9.8 pm/°C at 1550 nm.

## Things that matter for Phase 1+

1. **Ideal images have very little contrast.** Inside the field the fringes span only about 29 grey levels (≈226–255), and about 3% of pixels sit at 255. Per-image normalisation inside the field circle is essential, as planned.
2. **Noisy images get most of their spread from the beam envelope, not the fringes** (in-field range 40–150 levels, median 69). A smooth Gaussian falloff dominates, so subtracting a smoothed background or radial trend may help.
3. **No 1D profiles in the noisy files.** `prof_ref` / `prof_cur` exist only in the ideal files. Model B must compute its radial profile from the image itself, and in the noisy set the ring centre is off by up to ±3% of the radius (≈ ±4 px). It has to find the centre first, or the profile will smear.
4. **Precision needed:** 0.5 °C at 1550 nm is about 1.2% of an FSR, while at 375 nm it is about 5%. Error in Δλ/FSR space weighs more at long wavelengths, so report MAE in °C per λ bin.
5. **Hard cases** to track separately: few rings (f ≈ 500 mm, λ ≈ 1550 nm, about 1.2 rings) and aliased outer rings (short f, short λ; 19% of samples).

## Plots

- `label_distributions.png`: Δλ, ΔT, Δλ/FSR, FSR, λ, f, ring count, edge period, resolved radius, by split
- `label_relationships.png`: ΔT vs λ with the one-FSR window, FSR and sensitivity vs λ, ring count vs f
- `noise_parameters.png`: the per-sample noise settings of the noisy set
- `sample_pairs.png`: four test samples, ideal and noisy ref / cur / cur−ref side by side

## Re-running on your PC

```
pip install numpy pandas matplotlib
python audit_dataset.py --data "D:\Uni work\Semester 9\Sensor technology\Project\Dataset" --out audit_out
```
It refuses to write inside the dataset folder.
