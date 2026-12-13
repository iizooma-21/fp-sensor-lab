"""Fused-silica FPI sensor physics, copied from generate_dataset.py (same constants as the lab).

All functions are vectorised numpy and accept scalars or arrays.
"""
import numpy as np

DNDT = 8.3e-6          # 1/degC
ALPHA = 0.55e-6        # 1/degC
CAVITY_L_NM = 2.0e6    # 2 mm
T_REF_C = 25.0


def n_silica(lam_nm):
    """Malitson (1965) Sellmeier for fused silica, lambda in nm."""
    l2 = (np.asarray(lam_nm, float) / 1000.0) ** 2
    return np.sqrt(1 + 0.6961663 * l2 / (l2 - 0.0684043 ** 2)
                   + 0.4079426 * l2 / (l2 - 0.1162414 ** 2)
                   + 0.8974794 * l2 / (l2 - 9.896161 ** 2))


def fsr_pm(lam_nm):
    """Free spectral range in pm: lambda^2 / (2 n L)."""
    lam = np.asarray(lam_nm, float)
    return lam ** 2 / (2 * n_silica(lam) * CAVITY_L_NM) * 1e3


def dT_from_dlambda(dlambda_pm, lam_nm):
    """Invert dl = lam[(n + dndt dT)(1 + alpha dT)/n - 1] for dT (degC), stable root."""
    lam = np.asarray(lam_nm, float)
    n0 = n_silica(lam)
    a = DNDT * ALPHA / n0
    b = DNDT / n0 + ALPHA
    r = np.asarray(dlambda_pm, float) * 1e-3 / lam
    return 2 * r / (b + np.sqrt(b * b + 4 * a * r))


def dlambda_from_dT(dT_C, lam_nm):
    lam = np.asarray(lam_nm, float)
    n0 = n_silica(lam)
    n = n0 + DNDT * np.asarray(dT_C, float)
    return lam * (n * (1 + ALPHA * np.asarray(dT_C, float)) / n0 - 1) * 1e3


def target_to_dlambda(y, lam_nm):
    """Model target y = dlambda / FSR  ->  dlambda in pm (FSR computed from lambda alone)."""
    return np.asarray(y, float) * fsr_pm(lam_nm)


def target_to_dT(y, lam_nm):
    return dT_from_dlambda(target_to_dlambda(y, lam_nm), lam_nm)
