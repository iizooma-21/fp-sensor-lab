#!/usr/bin/env python3
"""
How to use the FPI fringe dataset.

1. Load a split and build the model inputs.
2. Turn a predicted wavelength shift (dlambda) into dn and dT with the sensor physics.
3. Move a prediction into your own one-FSR temperature window if the reference
   temperature is not in the middle of it.
"""
import json, os
import numpy as np
import generate_dataset as g

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

# ------------------------------------------------------------ 1. load
# The validation split is used here because it fits easily in memory. The train split is
# 7,000 pairs: convert it to float in batches (or use uint8 and divide inside the model).
d = np.load(os.path.join(DATA, "val_noisy.npz"))        # or val_ideal.npz, train_*.npz, test_*.npz
ref, cur = d["ref"], d["cur"]                            # (N, 256, 256) uint8 each
x_img = np.stack([ref, cur], axis=1).astype(np.float32) / 255.0   # (N, 2, 256, 256): 2-channel input
x_num = np.stack([d["wavelength_nm"], d["focal_length_mm"]], axis=1)  # (N, 2): numeric inputs
y = d["dlambda_pm"]                                      # (N,) target, pm
print("images", x_img.shape, "numbers", x_num.shape, "target", y.shape)

# Tip: the shift range scales with the FSR, which grows with wavelength. Training on
# y / fsr_pm (a value between -0.5 and +0.5) and multiplying back is usually easier
# for a network than raw picometres.
y_norm = y / d["fsr_pm"]

# ------------------------------------------------------------ 2. dlambda -> dn, dT
cfg = json.load(open(os.path.join(DATA, "config_used.json")))
design = cfg["design"]

def from_dlambda(dlambda_pm, wavelength_nm, design=design):
    """Compute dT (degC) and dn from a wavelength shift, exactly as the sensor lab does."""
    c = g.sensor_constants(design, wavelength_nm)
    dT = g.dT_from_dlambda(dlambda_pm * 1e-3, wavelength_nm, c)
    return dict(dT_C=dT, dn=c["dndt"] * dT, T_C=design["reference_temperature_C"] + dT)

i = 0
print("sample", i, "true dT", float(d["dT_C"][i]), "dn", float(d["dn"][i]))
print("from its dlambda      ", from_dlambda(float(y[i]), float(d["wavelength_nm"][i])))

# ------------------------------------------------------------ 3. your own window
def unwrap_to_window(dlambda_pm, wavelength_nm, Tmin_C, Tmax_C, Tref_C, design=design):
    """The dataset puts T_ref in the middle of a one-FSR window, so predictions lie in
    (-FSR/2, +FSR/2). If your sensor's window [Tmin, Tmax] spans one FSR but T_ref sits
    elsewhere in it, add or subtract whole FSRs until the shift falls inside your window."""
    c = g.sensor_constants(design, wavelength_nm)
    fsr_pm = c["fsr_nm"] * 1e3
    lo = g.dlambda_from_dT(Tmin_C - Tref_C, wavelength_nm, c) * 1e3
    k = np.floor((dlambda_pm - lo) / fsr_pm)
    return dlambda_pm - k * fsr_pm

# Example: window 25-40 degC with T_ref = 25 degC (reference at the bottom of the window)
print("unwrapped", unwrap_to_window(-30.0, 633.0, 25.0, 40.0, 25.0))
