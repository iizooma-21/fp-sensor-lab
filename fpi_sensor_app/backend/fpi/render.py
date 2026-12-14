"""Render the ideal reference image (rings at T_ref) for a given lambda and f, exactly as
generate_dataset.py does (pixel-integrated Airy pattern, fixed 12.5 mm diaphragm). Used by the API
so a client only has to send the current image.
"""
import math
from functools import lru_cache
import numpy as np
from . import physics

FIELD_R_MM, PX, V0, LINEWIDTH_PM = 12.5, 256, 0.9, 0.1


def _constants(lam):
    n0 = float(physics.n_silica(lam))
    R = ((n0 - 1) / (n0 + 1)) ** 2
    F = 4 * R / (1 - R) ** 2
    opd_m = 2 * n0 * physics.CAVITY_L_NM * 1e-9
    gam = math.exp(-((math.pi * opd_m * LINEWIDTH_PM * 1e-12 / (lam * 1e-9) ** 2) ** 2) / (4 * math.log(2)))
    k = V0 * gam
    Ib = 1 / math.sqrt(1 + F)
    return n0, F, k, Ib, Ib + k * (1 - Ib)


def _supersample(lam, f, n0):
    K = 4 * math.pi * n0 * physics.CAVITY_L_NM / lam
    a = FIELD_R_MM
    d = K * a / (f ** 2 * (1 + (a / f) ** 2) ** 1.5)
    edge_px = (2 * math.pi / d) / (2 * a / PX)
    return int(min(12, max(4, math.ceil(4 / edge_px))))


@lru_cache(maxsize=256)
def _render_cached(lam, f):
    n0, F, k, Ib, Imax = _constants(lam)
    ss = _supersample(lam, f, n0)
    a = FIELD_R_MM
    pix = 2 * a / PX
    sub = (np.arange(PX * ss) + 0.5) / ss * pix - a
    img = np.zeros((PX, PX))
    L = physics.CAVITY_L_NM
    for r0 in range(0, PX, 32):                       # row blocks keep memory small
        Y = sub[r0 * ss:(r0 + 32) * ss, None]
        X = sub[None, :]
        rho = np.hypot(X, Y)
        delta = 4 * np.pi * n0 * L * np.cos(np.arctan(rho / f)) / lam
        I = (Ib + k * (1 / (1 + F * np.sin(delta / 2) ** 2) - Ib)) / Imax
        I = np.where(rho <= a, I, 0.0)
        img[r0:r0 + 32] = I.reshape(-1, ss, PX, ss).mean(axis=(1, 3))
    out = np.round(img * 255).astype(np.uint8)
    out.setflags(write=False)
    return out


def render_reference(wavelength_nm, focal_length_mm):
    """(256, 256) uint8 ideal reference image at T_ref. Cached for repeated (lambda, f)."""
    return _render_cached(float(wavelength_nm), float(focal_length_mm))
