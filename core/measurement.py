"""Temperature Measurement tab: the standalone FPI temperature-sensor model, run inside Streamlit.

The inference package `ml/fpi/` and the trained weights `ml/models/*.pt` are copied unchanged
from the standalone app (fpi_sensor_app/backend).  This module only does what that app's HTTP
layer (backend/api/app.py) did: decode the uploaded images, check the input ranges, pick the
two-image or single-image model, and add the same warning texts.

The model was trained for one sensor design: fused silica, 2 mm cavity, 12.5 mm field radius,
reference images at 25 degC.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import numpy as np
import streamlit as st
from PIL import Image

ML_DIR      = Path(__file__).resolve().parent.parent / "ml"
MODEL_DIR   = ML_DIR / "models"
SAMPLES_DIR = ML_DIR / "samples"

# Design the model was trained on (ml/fpi/physics.py, ml/fpi/postprocess.py)
TRAINED_DESIGN = {"material": "Fused Silica", "cavity_mm": 2.0, "radius_mm": 12.5, "T_ref_C": 25.0}
LAMBDA_RANGE_NM = (375.0, 1550.0)
FOCAL_RANGE_MM  = (100.0, 501.8)
MAX_UPLOAD_BYTES = 20 * 1024 * 1024


class InputError(ValueError):
    """A problem with the user's input, shown as a readable message."""


def _fpi():
    """Import the inference package from ml/ (kept as a top-level package named `fpi`)."""
    if str(ML_DIR) not in sys.path:
        sys.path.insert(0, str(ML_DIR))
    import fpi  # noqa: E402
    return fpi


def torch_available() -> bool:
    try:
        import torch  # noqa: F401
        return True
    except Exception:
        return False


@st.cache_resource(show_spinner="Loading the temperature model…")
def load_models() -> dict:
    """Both predictors, loaded once per server process."""
    import torch
    torch.set_num_threads(2)
    fpi = _fpi()
    out = {}
    for mode, fname in (("two_image", "two_image.pt"), ("single_image", "single_image.pt")):
        path = MODEL_DIR / fname
        out[mode] = fpi.Predictor(str(path)) if path.exists() else None
    return out


def render_reference(lam_nm: float, f_mm: float) -> np.ndarray:
    return _fpi().render_reference(lam_nm, f_mm)


def window_C(lam_nm: float):
    tmin, tmax = _fpi().window_C(lam_nm)
    return float(tmin), float(tmax)


# ------------------------------------------------------------------ inputs (as backend/api/app.py)
def decode_image(data: bytes, name: str, warnings: list) -> np.ndarray:
    """PNG/JPEG/TIFF/BMP or .npy -> (256, 256) float32 grayscale."""
    if not data:
        raise InputError(f"{name}: empty file")
    if len(data) > MAX_UPLOAD_BYTES:
        raise InputError(f"{name}: larger than {MAX_UPLOAD_BYTES // 2**20} MB")
    try:
        if data[:6] == b"\x93NUMPY":
            arr = np.load(io.BytesIO(data), allow_pickle=False).astype(np.float32)
            if arr.ndim == 3:
                arr = arr.mean(-1)
        else:
            im = Image.open(io.BytesIO(data))
            if im.mode not in ("L", "I", "I;16", "I;16B", "F", "P"):
                warnings.append(f"{name}: colour image converted to grayscale")
            if im.mode not in ("L", "I", "I;16", "I;16B", "F"):
                im = im.convert("L")
            arr = np.asarray(im, dtype=np.float32)
    except Exception as e:
        raise InputError(f"{name}: could not read the file as an image ({type(e).__name__})")
    if arr.ndim != 2:
        raise InputError(f"{name}: expected a grayscale image, got shape {arr.shape}")
    h, w = arr.shape
    if h != w:
        raise InputError(f"{name}: image must be square with the field circle inscribed, got {w}x{h}")
    if h != 256:
        arr = np.asarray(Image.fromarray(arr, mode="F").resize((256, 256), Image.BILINEAR), dtype=np.float32)
        warnings.append(f"{name}: resized from {w}x{h} to 256x256")
    if not np.isfinite(arr).all() or arr.std() == 0:
        raise InputError(f"{name}: image is blank or contains invalid values")
    return arr


def check_ranges(lam: float, f: float):
    if not LAMBDA_RANGE_NM[0] <= lam <= LAMBDA_RANGE_NM[1]:
        raise InputError(f"Wavelength must be between {LAMBDA_RANGE_NM[0]:g} and {LAMBDA_RANGE_NM[1]:g} nm (got {lam:g}).")
    if not FOCAL_RANGE_MM[0] <= f <= FOCAL_RANGE_MM[1]:
        raise InputError(f"Focal length must be between {FOCAL_RANGE_MM[0]:g} and {FOCAL_RANGE_MM[1]:g} mm (got {f:g}).")


def measure(cur: np.ndarray, lam: float, f: float, ref: np.ndarray | None = None,
            warnings: list | None = None) -> dict:
    """Same result and warning texts as POST /api/predict of the standalone app."""
    warnings = list(warnings or [])
    check_ranges(lam, f)
    mode = "two_image" if ref is not None else "single_image"
    model = load_models()[mode]
    if model is None:
        raise InputError(f"No model file for {mode.replace('_', '-')} mode in {MODEL_DIR}")
    r = model.predict(cur, wavelength_nm=lam, focal_length_mm=f, ref=ref)
    if r["low_confidence"]:
        warnings.append("Fewer than 2 rings fit in the field at this wavelength and focal length, so the reading "
                        "can be wrong by up to a whole temperature window. A shorter focal length gives more rings.")
    if r["near_window_edge"]:
        warnings.append("The reading is close to the edge of the measurable window, where the two edges look alike. "
                        f"The other possible reading is {r['alt_dT_C']:+.2f} °C.")
    return {**r, "mode": mode, "wavelength_nm": lam, "focal_length_mm": f,
            "warnings": warnings, "model": model.meta.get("stage")}


def unwrap_to_range(r: dict, tmin: float, tmax: float) -> dict | None:
    """Move the reading into the user's own one-FSR range [tmin, tmax] (whole-FSR shifts), as
    example_use.unwrap_to_window does. Returns None if the range is wider than one FSR."""
    fpi = _fpi()
    lam = r["wavelength_nm"]
    wlo, whi = window_C(lam)
    if tmax - tmin > (whi - wlo) + 1e-9:
        return None
    dl = float(fpi.unwrap_to_window(r["dlambda_pm"], lam, tmin, tmax))
    dT = float(fpi.physics.dT_from_dlambda(dl, lam))
    return {"dlambda_pm": dl, "dT_C": dT, "T_C": TRAINED_DESIGN["T_ref_C"] + dT,
            "moved": abs(dl - r["dlambda_pm"]) > 1e-9}


def design_mismatch(p: dict | None, radius_mm=None, cavity_mm=None) -> list[str]:
    """Differences between the synthesized sensor and the design the model was trained on."""
    if not p:
        return []
    out = []
    if p.get("material") != TRAINED_DESIGN["material"]:
        from .databases import material_label
        out.append(f"cavity material is {material_label(p.get('material'))} (model: fused silica)")
    if cavity_mm is not None and abs(float(cavity_mm) - TRAINED_DESIGN["cavity_mm"]) > 1e-6:
        out.append(f"cavity length is {float(cavity_mm):g} mm (model: 2 mm)")
    if radius_mm is not None and abs(float(radius_mm) - TRAINED_DESIGN["radius_mm"]) > 1e-6:
        out.append(f"aperture radius is {float(radius_mm):g} mm (model: 12.5 mm)")
    return out


def samples() -> list[dict]:
    path = SAMPLES_DIR / "samples.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def sample_bytes(name: str) -> bytes:
    return (SAMPLES_DIR / name).read_bytes()


def to_png(arr: np.ndarray) -> bytes:
    a = np.asarray(arr, dtype=np.float32)
    lo, hi = float(a.min()), float(a.max())
    u8 = np.zeros_like(a, dtype=np.uint8) if hi <= lo else ((a - lo) / (hi - lo) * 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(u8).save(buf, format="PNG")
    return buf.getvalue()
