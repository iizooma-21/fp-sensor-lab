"""FPI temperature sensor HTTP API (Phase 5).

Run:   uvicorn api.app:app --host 0.0.0.0 --port 8000        (from the phase1_pipeline folder)

Endpoints
  GET  /health                     liveness + which models are loaded
  GET  /info                       accepted ranges, image format, model details
  POST /predict                    multipart form: image (required), reference (optional),
                                   wavelength_nm, focal_length_mm  ->  JSON result
  GET  /reference.png?wavelength_nm=..&focal_length_mm=..   the rendered reference image
  GET  /                           demo page

Environment variables
  FPI_MODEL_TWO      two-image checkpoint     (default runs/model_b/stage2_noisy_best.pt)
  FPI_MODEL_SINGLE   single-image checkpoint  (default runs/model_b/stage3_single_perchan_best.pt)
  FPI_CORS_ORIGINS   comma-separated allowed origins for browsers, e.g. https://my-site.com (default *)
  FPI_THREADS        torch CPU threads (default: all cores)
"""
import io, os, sys, time
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from fpi import Predictor, render_reference            # noqa: E402
from fpi.dataset import LAMBDA_RANGE_NM, FOCAL_RANGE_MM  # noqa: E402

VERSION = "1.0.0"
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
threads = int(os.environ["FPI_THREADS"]) if os.environ.get("FPI_THREADS") else None


def _load(env, default):
    path = os.environ.get(env, os.path.join(ROOT, default))
    return Predictor(path, threads=threads) if os.path.exists(path) else None


MODELS = {"two_image": _load("FPI_MODEL_TWO", "runs/model_b/stage2_noisy_best.pt"),
          "single_image": _load("FPI_MODEL_SINGLE", "runs/model_b/stage3_single_perchan_best.pt")}

app = FastAPI(title="FPI temperature sensor API", version=VERSION,
              description="Fabry-Perot fringe image -> wavelength shift and temperature change (Model B).")
origins = [o.strip() for o in os.environ.get("FPI_CORS_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST", "OPTIONS"],
                   allow_headers=["*"], allow_credentials=False)


def decode_image(data: bytes, name: str, warnings: list) -> np.ndarray:
    """Any PNG/JPEG/TIFF/BMP (or .npy) -> (256, 256) float32 grayscale."""
    if not data:
        raise HTTPException(422, f"{name}: empty file")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"{name}: larger than {MAX_UPLOAD_BYTES // 2**20} MB")
    try:
        if data[:6] == b"\x93NUMPY":
            arr = np.load(io.BytesIO(data), allow_pickle=False).astype(np.float32)
            if arr.ndim == 3:
                arr = arr.mean(-1)
        else:
            im = Image.open(io.BytesIO(data))
            if im.mode in ("RGB", "RGBA", "P", "LA", "CMYK", "YCbCr"):
                im = im.convert("L")
                if Image.open(io.BytesIO(data)).mode not in ("L", "P"):
                    warnings.append(f"{name}: colour image converted to grayscale")
            arr = np.asarray(im, dtype=np.float32)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(422, f"{name}: could not read image ({type(e).__name__})")
    if arr.ndim != 2:
        raise HTTPException(422, f"{name}: expected a 2-D grayscale image, got shape {arr.shape}")
    h, w = arr.shape
    if h != w:
        raise HTTPException(422, f"{name}: image must be square (field circle inscribed in the frame), got {w}x{h}")
    if h != 256:
        arr = np.asarray(Image.fromarray(arr, mode="F").resize((256, 256), Image.BILINEAR), dtype=np.float32)
        warnings.append(f"{name}: resized from {w}x{h} to 256x256")
    if not np.isfinite(arr).all() or arr.std() == 0:
        raise HTTPException(422, f"{name}: image is blank or contains invalid values")
    return arr


def check_ranges(lam: float, f: float):
    if not LAMBDA_RANGE_NM[0] <= lam <= LAMBDA_RANGE_NM[1]:
        raise HTTPException(422, f"wavelength_nm must be within {LAMBDA_RANGE_NM[0]}-{LAMBDA_RANGE_NM[1]} nm (got {lam})")
    if not FOCAL_RANGE_MM[0] <= f <= FOCAL_RANGE_MM[1]:
        raise HTTPException(422, f"focal_length_mm must be within {FOCAL_RANGE_MM[0]}-{FOCAL_RANGE_MM[1]} mm (got {f})")


@app.get("/health")
def health():
    return {"status": "ok" if any(MODELS.values()) else "no_model", "version": VERSION,
            "models": {k: (v is not None) for k, v in MODELS.items()}}


@app.get("/info")
def info():
    return {
        "version": VERSION,
        "inputs": {
            "image": "current fringe image (required): PNG/JPEG/TIFF/BMP or .npy, grayscale, square; resized to 256x256",
            "reference": "optional reference image at 25 degC from the same setup; if omitted, an ideal reference is rendered",
            "wavelength_nm": list(LAMBDA_RANGE_NM), "focal_length_mm": list(FOCAL_RANGE_MM)},
        "sensor": {"material": "fused silica", "cavity_length_mm": 2.0, "field_radius_mm": 12.5, "reference_temperature_C": 25.0},
        "outputs": ["dT_C", "T_C", "dlambda_pm", "fsr_pm", "dlambda_over_fsr", "dn", "window_Tmin_C", "window_Tmax_C",
                    "rings_across_field", "low_confidence", "near_window_edge", "alt_dT_C"],
        "models": {k: (v.meta if v else None) for k, v in MODELS.items()},
    }


@app.post("/predict")
async def predict(image: UploadFile = File(..., description="current fringe image"),
                  wavelength_nm: float = Form(...), focal_length_mm: float = Form(...),
                  reference: UploadFile | None = File(None, description="optional reference image")):
    t0 = time.perf_counter()
    check_ranges(wavelength_nm, focal_length_mm)
    warnings = []
    cur = decode_image(await image.read(), "image", warnings)
    ref = None
    if reference is not None and reference.filename:
        ref = decode_image(await reference.read(), "reference", warnings)
    mode = "two_image" if ref is not None else "single_image"
    model = MODELS[mode]
    if model is None:
        raise HTTPException(503, f"no model loaded for {mode} mode")
    r = model.predict(cur, wavelength_nm=wavelength_nm, focal_length_mm=focal_length_mm, ref=ref)
    if r["low_confidence"]:
        warnings.append("fewer than 2 rings across the field at this wavelength and focal length: "
                        "reading may be wrong by up to a full temperature window; use a shorter focal length if possible")
    if r["near_window_edge"]:
        warnings.append("reading is near the edge of the one-FSR window, where +FSR/2 and -FSR/2 look alike; "
                        "alt_dT_C is the reading on the other side")
    return {**{k: (float(f"{v:.7g}") if isinstance(v, float) else v) for k, v in r.items()},
            "mode": mode, "wavelength_nm": wavelength_nm, "focal_length_mm": focal_length_mm,
            "warnings": warnings, "model": model.meta.get("stage"), "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2)}


@app.get("/reference.png")
def reference_png(wavelength_nm: float = Query(...), focal_length_mm: float = Query(...)):
    check_ranges(wavelength_nm, focal_length_mm)
    buf = io.BytesIO()
    Image.fromarray(render_reference(wavelength_nm, focal_length_mm)).save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png")


@app.get("/")
def demo():
    return FileResponse(os.path.join(HERE, "static", "index.html"))
