"""FPI temperature sensor: HTTP API + static front-end server.

Start (from the project folder):  run.bat  /  ./run.sh
or directly (from backend/):       python -m uvicorn api.app:app --host 127.0.0.1 --port 8000

Routes
  GET  /api/health          liveness and which models are loaded
  GET  /api/info            accepted ranges, input formats, output fields, model details
  POST /api/predict         multipart form: image (file, required), reference (file, optional),
                            wavelength_nm, focal_length_mm   ->  JSON result
  GET  /api/reference.png   ?wavelength_nm=..&focal_length_mm=..  rendered 25 degC reference image
  GET  /samples/...         example images and samples.json
  GET  /                    the front-end (../frontend)
  GET  /docs                interactive API documentation

Settings (environment variables, all optional)
  FPI_CORS_ORIGINS   comma-separated origins allowed to call the API from a browser (default *)
  FPI_THREADS        CPU threads for the model (default: all cores)
  FPI_MODEL_DIR      folder with two_image.pt and single_image.pt (default backend/models)
  FPI_FRONTEND_DIR   folder served at / (default ../frontend); set to "none" to serve the API only
"""
import io, os, sys, time
import numpy as np
from fastapi import APIRouter, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from PIL import Image

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT = os.path.dirname(BACKEND)
sys.path.insert(0, BACKEND)
from fpi import Predictor, render_reference, LAMBDA_RANGE_NM, FOCAL_RANGE_MM  # noqa: E402

VERSION = "1.1.0"
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
THREADS = int(os.environ["FPI_THREADS"]) if os.environ.get("FPI_THREADS") else None
MODEL_DIR = os.environ.get("FPI_MODEL_DIR", os.path.join(BACKEND, "models"))
FRONTEND_DIR = os.environ.get("FPI_FRONTEND_DIR", os.path.join(PROJECT, "frontend"))
SAMPLES_DIR = os.path.join(PROJECT, "samples")
CORS_ORIGINS = [o.strip() for o in os.environ.get("FPI_CORS_ORIGINS", "*").split(",") if o.strip()]


def _load(name):
    path = os.path.join(MODEL_DIR, name)
    return Predictor(path, threads=THREADS) if os.path.exists(path) else None


MODELS = {"two_image": _load("two_image.pt"), "single_image": _load("single_image.pt")}

app = FastAPI(title="FPI temperature sensor", version=VERSION,
              description="Fabry-Perot fringe image -> wavelength shift and temperature change.")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["GET", "POST", "OPTIONS"],
                   allow_headers=["*"], allow_credentials=False)
api = APIRouter(prefix="/api")


# ------------------------------------------------------------------ helpers
def decode_image(data: bytes, name: str, warnings: list) -> np.ndarray:
    """PNG/JPEG/TIFF/BMP or .npy -> (256, 256) float32 grayscale."""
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
            if im.mode not in ("L", "I", "I;16", "I;16B", "F", "P"):
                warnings.append(f"{name}: colour image converted to grayscale")
            if im.mode not in ("L", "I", "I;16", "I;16B", "F"):
                im = im.convert("L")
            arr = np.asarray(im, dtype=np.float32)
    except Exception as e:
        raise HTTPException(422, f"{name}: could not read the file as an image ({type(e).__name__})")
    if arr.ndim != 2:
        raise HTTPException(422, f"{name}: expected a grayscale image, got shape {arr.shape}")
    h, w = arr.shape
    if h != w:
        raise HTTPException(422, f"{name}: image must be square with the field circle inscribed, got {w}x{h}")
    if h != 256:
        arr = np.asarray(Image.fromarray(arr, mode="F").resize((256, 256), Image.BILINEAR), dtype=np.float32)
        warnings.append(f"{name}: resized from {w}x{h} to 256x256")
    if not np.isfinite(arr).all() or arr.std() == 0:
        raise HTTPException(422, f"{name}: image is blank or contains invalid values")
    return arr


def check_ranges(lam: float, f: float):
    if not LAMBDA_RANGE_NM[0] <= lam <= LAMBDA_RANGE_NM[1]:
        raise HTTPException(422, f"Wavelength must be between {LAMBDA_RANGE_NM[0]:g} and {LAMBDA_RANGE_NM[1]:g} nm (got {lam:g}).")
    if not FOCAL_RANGE_MM[0] <= f <= FOCAL_RANGE_MM[1]:
        raise HTTPException(422, f"Focal length must be between {FOCAL_RANGE_MM[0]:g} and {FOCAL_RANGE_MM[1]:g} mm (got {f:g}).")


# ------------------------------------------------------------------ routes
@api.get("/health")
def health():
    return {"status": "ok" if any(MODELS.values()) else "no_model", "version": VERSION,
            "models": {k: (v is not None) for k, v in MODELS.items()}}


@api.get("/info")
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


@api.post("/predict")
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
        raise HTTPException(503, f"No model file for {mode.replace('_', '-')} mode in {MODEL_DIR}")
    r = model.predict(cur, wavelength_nm=wavelength_nm, focal_length_mm=focal_length_mm, ref=ref)
    if r["low_confidence"]:
        warnings.append("Fewer than 2 rings fit in the field at this wavelength and focal length, so the reading "
                        "can be wrong by up to a whole temperature window. A shorter focal length gives more rings.")
    if r["near_window_edge"]:
        warnings.append("The reading is close to the edge of the measurable window, where the two edges look alike. "
                        f"The other possible reading is {r['alt_dT_C']:+.2f} degC.")
    return {**{k: (float(f"{v:.7g}") if isinstance(v, float) else v) for k, v in r.items()},
            "mode": mode, "wavelength_nm": wavelength_nm, "focal_length_mm": focal_length_mm,
            "warnings": warnings, "model": model.meta.get("stage"), "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2)}


@api.get("/reference.png")
def reference_png(wavelength_nm: float = Query(...), focal_length_mm: float = Query(...)):
    check_ranges(wavelength_nm, focal_length_mm)
    buf = io.BytesIO()
    Image.fromarray(render_reference(wavelength_nm, focal_length_mm)).save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png", headers={"Cache-Control": "max-age=86400"})


app.include_router(api)
if os.path.isdir(SAMPLES_DIR):
    app.mount("/samples", StaticFiles(directory=SAMPLES_DIR), name="samples")
if FRONTEND_DIR.lower() != "none" and os.path.isdir(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
