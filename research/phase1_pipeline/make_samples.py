#!/usr/bin/env python3
"""Export a few held-out noisy test pairs as PNG files for trying the API / demo page."""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fpi import load_split, rings_across_field
data, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
d = load_split(data, "noisy", "test", None, verbose=False)
rg = rings_across_field(d["wavelength_nm"].astype(float), d["focal_length_mm"].astype(float))
picks = []
for lo, hi in ((375, 500), (500, 750), (750, 1000), (1000, 1250), (1250, 1550)):
    picks.append(int(np.where((d["wavelength_nm"] >= lo) & (d["wavelength_nm"] < hi) & (rg >= 2))[0][0]))
picks.append(int(np.where(rg < 2)[0][0]))                  # one low-confidence example
meta = []
for i in picks:
    sid = int(d["ids"][i])
    for k in ("ref", "cur"):
        Image.fromarray(np.asarray(d[k][i])).save(os.path.join(out, f"test_id{sid}_{k}.png"))
    meta.append(dict(id=sid, current=f"test_id{sid}_cur.png", reference=f"test_id{sid}_ref.png",
                     wavelength_nm=round(float(d["wavelength_nm"][i]), 3), focal_length_mm=float(d["focal_length_mm"][i]),
                     true_dT_C=round(float(d["dT_C"][i]), 4), true_dlambda_pm=round(float(d["dlambda_pm"][i]), 4),
                     rings_across_field=round(float(rg[i]), 2)))
json.dump(meta, open(os.path.join(out, "samples.json"), "w"), indent=1)
print(json.dumps(meta, indent=1))
