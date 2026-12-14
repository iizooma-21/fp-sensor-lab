"""Phase 4: deterministic physics post-processing of Model B's output.

    y = dlambda / FSR  ->  dlambda (pm)  ->  dT (degC), T, dn, one-FSR window, confidence flags

Physics and constants are those of generate_dataset.py / example_use.py (fused silica, 2 mm cavity,
12.5 mm field radius, T_ref = 25 degC).  All functions are numpy-vectorised.
"""
import numpy as np
from . import physics

FIELD_RADIUS_MM = 12.5
FEW_RINGS = 2.0          # below this many rings across the field the shift can be misread (see README)
NEAR_EDGE = 0.45         # |y| above this: within ~3% of FSR of the +/-FSR/2 ambiguity


def rings_across_field(lam_nm, f_mm):
    """Number of fringes from the centre to the field edge, known from lambda and f alone."""
    lam = np.asarray(lam_nm, float)
    th = np.arctan(FIELD_RADIUS_MM / np.asarray(f_mm, float))
    return 2 * physics.n_silica(lam) * physics.CAVITY_L_NM * (1 - np.cos(th)) / lam


def window_C(lam_nm, t_ref_C=physics.T_REF_C):
    """The one-FSR temperature window centred on T_ref: (Tmin, Tmax) in degC."""
    half = physics.fsr_pm(lam_nm) / 2
    return t_ref_C + physics.dT_from_dlambda(-half, lam_nm), t_ref_C + physics.dT_from_dlambda(half, lam_nm)


def unwrap_to_window(dlambda_pm, lam_nm, tmin_C, tmax_C, t_ref_C=physics.T_REF_C):
    """Move a shift into your own one-FSR window [tmin, tmax] when T_ref is not in its middle
    (same as example_use.unwrap_to_window): add or subtract whole FSRs."""
    fsr = physics.fsr_pm(lam_nm)
    lo = physics.dlambda_from_dT(np.asarray(tmin_C, float) - t_ref_C, lam_nm)
    k = np.floor((np.asarray(dlambda_pm, float) - lo) / fsr)
    return np.asarray(dlambda_pm, float) - k * fsr


def postprocess(y, lam_nm, f_mm, t_ref_C=physics.T_REF_C, clip=True):
    """Model output y (= dlambda/FSR) -> physical result. Scalars or arrays.

    Returns a dict with:
      dlambda_pm, fsr_pm, dT_C, T_C, dn                  the measurement
      window_Tmin_C, window_Tmax_C                        the unambiguous one-FSR range of this lambda
      rings_across_field                                  from lambda and f
      low_confidence   True when fewer than 2 rings fit in the field. On val/test every error > 1 degC
                       had < 2 rings, and with this flag off the worst error was 0.55 degC.
      near_window_edge True when |y| > 0.45: the shift is close to +/-FSR/2, where +FSR/2 and -FSR/2
                       look the same; alt_dT_C is the reading on the other side of the window.
    """
    y = np.asarray(y, float)
    if clip:
        y = np.clip(y, -0.5, 0.5)
    lam = np.asarray(lam_nm, float)
    fsr = physics.fsr_pm(lam)
    dl = y * fsr
    dT = physics.dT_from_dlambda(dl, lam)
    alt_dT = physics.dT_from_dlambda((y - np.sign(y)) * fsr, lam)
    tmin, tmax = window_C(lam, t_ref_C)
    rings = rings_across_field(lam, f_mm)
    return dict(
        dlambda_over_fsr=y, dlambda_pm=dl, fsr_pm=fsr, dT_C=dT, T_C=t_ref_C + dT, dn=physics.DNDT * dT,
        window_Tmin_C=tmin, window_Tmax_C=tmax, rings_across_field=rings,
        low_confidence=rings < FEW_RINGS, near_window_edge=np.abs(y) > NEAR_EDGE, alt_dT_C=alt_dT,
    )
