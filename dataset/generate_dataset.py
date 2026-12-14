#!/usr/bin/env python3
"""
FPI fringe dataset generator.

Uses the same physics and material values as the FPI Temperature Sensor Lab
(the browser simulator), so every image here matches what the lab would show.

Each sample is a pair of ring patterns seen through the viewing lens:
  * reference image : the pattern at the reference temperature T_ref
  * current image   : the pattern after a temperature change dT
Model inputs : reference image, current image, laser wavelength, lens focal length
Model target : dlambda (resonance shift, pm)
Also stored  : dn, dT, FSR, ring count and every setting, so the rest can be checked.

The shift always stays inside one free spectral range (FSR): the reference sits
in the middle of the window, so dlambda lies in (-FSR/2, +FSR/2).

Every sample is rendered twice from the same physics:
  * ideal : exactly the lab's intensity, integrated over each camera pixel
  * noisy : the same scene with misalignment, beam profile, blur, power drift,
            background, shot noise, read noise and 8-bit quantisation

Usage:
  python generate_dataset.py                    # uses config.json next to this file
  python generate_dataset.py --config my.json --out my_dataset
Only numpy and scipy are needed.
"""
import argparse, csv, json, math, os, time
import numpy as np
from scipy.ndimage import gaussian_filter

# ---------------------------------------------------------------- materials
# Same values as the sensor lab (see "FPI Sensor Lab: Cavity Material Specifications").
def n_silica(lam_nm):
    """Malitson (1965) Sellmeier for fused silica, lambda in nm."""
    l2 = (np.asarray(lam_nm, float) / 1000.0) ** 2
    return np.sqrt(1 + 0.6961663 * l2 / (l2 - 0.0684043 ** 2)
                     + 0.4079426 * l2 / (l2 - 0.1162414 ** 2)
                     + 0.8974794 * l2 / (l2 - 9.896161 ** 2))

BF_OFFSET = 1.47133 - float(n_silica(589.3))

MATERIALS = {
    # n(lambda_nm), dn/dT (1/degC) as fn of lambda_nm, alpha (1/degC), R(n)
    "fused_silica": dict(n=n_silica, dndt=lambda lam: 8.3e-6, alpha=0.55e-6, R=lambda n: ((n - 1) / (n + 1)) ** 2),
    "borofloat33":  dict(n=lambda lam: n_silica(lam) + BF_OFFSET, dndt=lambda lam: 3.0e-6, alpha=3.25e-6,
                         R=lambda n: ((n - 1) / (n + 1)) ** 2),
    "bpf_neff_1.45": dict(n=lambda lam: 1.45, dndt=lambda lam: 1.45 * 0.015 / lam, alpha=0.0, R=lambda n: 0.90),
    "bpf_neff_2.05": dict(n=lambda lam: 2.05, dndt=lambda lam: 2.05 * 0.015 / lam, alpha=0.0, R=lambda n: 0.90),
}

# ---------------------------------------------------------------- physics (identical to the lab)
def sensor_constants(design, lam_nm):
    m = MATERIALS[design["material"]]
    n0 = float(m["n"](lam_nm)); dndt = float(m["dndt"](lam_nm)); alpha = m["alpha"]
    R = float(m["R"](n0)); F = 4 * R / (1 - R) ** 2
    L_nm = design["cavity_length_mm"] * 1e6
    opd_m = 2 * n0 * design["cavity_length_mm"] * 1e-3
    gam = math.exp(-((math.pi * opd_m * design["laser_linewidth_pm"] * 1e-12 / (lam_nm * 1e-9) ** 2) ** 2) / (4 * math.log(2)))
    k = design["fringe_visibility_V0"] * gam
    Ib = 1 / math.sqrt(1 + F)
    Imax = Ib + k * (1 - Ib)
    fsr_nm = lam_nm ** 2 / (2 * n0 * L_nm)
    sens_pm = lam_nm * 1e3 * (dndt / n0 + alpha)       # pm/degC, small-signal
    return dict(n0=n0, dndt=dndt, alpha=alpha, R=R, F=F, gamma=gam, k=k, Ib=Ib, Imax=Imax,
                fsr_nm=fsr_nm, sens_pm=sens_pm, L_nm=L_nm)

def dT_from_dlambda(dl_nm, lam_nm, c):
    """Invert the lab's shift equation  dl = lam[(n+dndt*dT)(1+alpha*dT)/n - 1]  for dT."""
    a = c["dndt"] * c["alpha"] / c["n0"]
    b = c["dndt"] / c["n0"] + c["alpha"]
    r = dl_nm / lam_nm
    if a == 0:
        return r / b
    disc = b * b + 4 * a * r
    return 2 * r / (b + math.sqrt(disc))   # numerically stable root, -> r/b when a -> 0

def dlambda_from_dT(dT, lam_nm, c):
    n = c["n0"] + c["dndt"] * dT
    return lam_nm * ((n * (1 + c["alpha"] * dT)) / c["n0"] - 1)

def intensity(rho_mm, f_mm, lam_nm, c, dT):
    """Displayed intensity (0..1) exactly as the lab draws it."""
    n = c["n0"] + c["dndt"] * dT
    Lt = c["L_nm"] * (1 + c["alpha"] * dT)
    cos_t = np.cos(np.arctan(rho_mm / f_mm))
    delta = 4 * np.pi * n * Lt * cos_t / lam_nm
    Ia = 1 / (1 + c["F"] * np.sin(delta / 2) ** 2)
    return (c["Ib"] + c["k"] * (Ia - c["Ib"])) / c["Imax"]

def ring_stats(design, lam_nm, f_mm, c, px):
    a = design["field_radius_mm"]
    th = math.atan(a / f_mm)
    rings = 2 * c["n0"] * c["L_nm"] * (1 - math.cos(th)) / lam_nm     # fringes from centre to edge
    K = 4 * math.pi * c["n0"] * c["L_nm"] / lam_nm
    def period_mm(rho):
        d = K * rho / (f_mm ** 2 * (1 + (rho / f_mm) ** 2) ** 1.5)
        return 2 * math.pi / d if d > 0 else float("inf")
    pix_mm = 2 * a / px
    edge_px = period_mm(a) / pix_mm
    # radius out to which one fringe spans >= 2 pixels (rings still resolved by the camera)
    lo, hi = 0.0, a
    if edge_px >= 2:
        res_frac = 1.0
    else:
        for _ in range(50):
            mid = (lo + hi) / 2
            if period_mm(mid) / pix_mm >= 2: lo = mid
            else: hi = mid
        res_frac = lo / a
    return rings, edge_px, res_frac

# ---------------------------------------------------------------- rendering
def render(design, lam_nm, f_mm, c, dT, px, ss, cx_mm=0.0, cy_mm=0.0):
    """Pixel-integrated image (ss x ss sub-samples per pixel). Field circle inscribed in the frame;
    (cx, cy) is the optical centre offset in mm. Outside the diaphragm = 0."""
    a = design["field_radius_mm"]
    pix = 2 * a / px
    sub = (np.arange(px * ss) + 0.5) / ss * pix - a          # sub-sample coordinates, mm
    X, Y = np.meshgrid(sub, sub)
    rho = np.hypot(X - cx_mm, Y - cy_mm)
    I = intensity(rho, f_mm, lam_nm, c, dT)
    I = np.where(np.hypot(X, Y) <= a, I, 0.0)                  # fixed diaphragm, centred on the frame
    return I.reshape(px, ss, px, ss).mean(axis=(1, 3)), X, Y

def profile(design, lam_nm, f_mm, c, dT, n_pts):
    rho = np.linspace(0, design["field_radius_mm"], n_pts)
    return intensity(rho, f_mm, lam_nm, c, dT)

def add_noise(I_ref, I_cur, X, Y, p, rng, px, ss, design):
    """Camera model applied identically to both images of a pair (they share the setup)."""
    a = design["field_radius_mm"]
    c1 = (np.arange(px) + 0.5) / px * 2 * a - a
    mask = np.hypot(*np.meshgrid(c1, c1)) <= a
    out = []
    for I, scale, jit in ((I_ref, 1.0, p["jit_ref"]), (I_cur, p["power_ratio"], p["jit_cur"])):
        # Gaussian beam illumination around the optical centre
        cx, cy = p["cx_mm"] + jit[0], p["cy_mm"] + jit[1]
        g = np.exp(-2 * ((X - cx) ** 2 + (Y - cy) ** 2) / p["beam_w_mm"] ** 2)
        g = g.reshape(px, ss, px, ss).mean(axis=(1, 3))
        S = I * g * scale
        if p["blur_px"] > 0:
            S = gaussian_filter(S, p["blur_px"])
        S = S + p["background"] * mask
        e = rng.poisson(np.clip(S, 0, None) * p["full_well_e"]).astype(float)
        e += rng.normal(0, p["read_noise_e"], e.shape)
        dn = np.round(e / (p["full_well_e"] * 1.1) * 255)        # 10% headroom, 8-bit ADC
        out.append(np.clip(dn, 0, 255).astype(np.uint8))
    return out

def sample_noise(rng, design, nz):
    a = design["field_radius_mm"]
    return dict(
        cx_mm=rng.uniform(-1, 1) * nz["center_offset_frac"] * a,
        cy_mm=rng.uniform(-1, 1) * nz["center_offset_frac"] * a,
        jit_ref=(0.0, 0.0),
        jit_cur=tuple(rng.normal(0, nz["pair_jitter_frac"] * a, 2)),
        beam_w_mm=rng.uniform(*nz["beam_waist_frac"]) * a,
        power_ratio=1 + rng.normal(0, nz["power_drift_sigma"]),
        blur_px=rng.uniform(*nz["blur_px"]),
        background=rng.uniform(*nz["background"]),
        full_well_e=float(np.exp(rng.uniform(*np.log(nz["full_well_e"])))),
        read_noise_e=rng.uniform(*nz["read_noise_e"]),
    )

# ---------------------------------------------------------------- main
CFG = None

def make_sample(i):
    """Build sample i. Each sample has its own random stream, so the result does not depend
    on how many worker processes are used."""
    cfg = CFG
    design, smp, img, nz = cfg["design"], cfg["sampling"], cfg["image"], cfg["noise"]
    rng = np.random.default_rng([cfg["seed"], i])
    px, npr = img["pixels"], img["profile_points"]
    lam = rng.uniform(*smp["wavelength_nm"])
    f = float(rng.choice(np.array(smp["focal_lengths_mm"], float)))
    c = sensor_constants(design, lam)
    dl = rng.uniform(-0.5, 0.5) * smp["fsr_window_fraction"] * c["fsr_nm"]
    dT = dT_from_dlambda(dl, lam, c)
    dn = c["dndt"] * dT
    rings, edge_px, res_frac = ring_stats(design, lam, f, c, px)
    # enough sub-samples per pixel to resolve the finest fringe (>= 4 per fringe period),
    # so pixel integration is accurate and no false moire appears
    ss = int(min(img["max_supersample"], max(img["supersample"], math.ceil(4 / edge_px))))

    Ir, X, Y = render(design, lam, f, c, 0.0, px, ss)
    Ic, _, _ = render(design, lam, f, c, dT, px, ss)
    p = sample_noise(rng, design, nz)
    Irn, _, _ = render(design, lam, f, c, 0.0, px, ss, p["cx_mm"] + p["jit_ref"][0], p["cy_mm"] + p["jit_ref"][1])
    Icn, _, _ = render(design, lam, f, c, dT, px, ss, p["cx_mm"] + p["jit_cur"][0], p["cy_mm"] + p["jit_cur"][1])
    nr, nc = add_noise(Irn, Icn, X, Y, p, rng, px, ss, design)
    arr = dict(ref_ideal=np.round(Ir * 255).astype(np.uint8), cur_ideal=np.round(Ic * 255).astype(np.uint8),
               ref_noisy=nr, cur_noisy=nc,
               prof_ref=profile(design, lam, f, c, 0.0, npr).astype(np.float32),
               prof_cur=profile(design, lam, f, c, dT, npr).astype(np.float32))
    Tref = design["reference_temperature_C"]
    row = dict(
        id=i, split="",
        wavelength_nm=lam, focal_length_mm=f,
        dlambda_pm=dl * 1e3,                      # TARGET
        dn=dn, dT_C=dT, T_C=Tref + dT,
        fsr_pm=c["fsr_nm"] * 1e3, dlambda_over_fsr=dl / c["fsr_nm"],
        window_Tmin_C=Tref + dT_from_dlambda(-c["fsr_nm"] / 2, lam, c),
        window_Tmax_C=Tref + dT_from_dlambda(c["fsr_nm"] / 2, lam, c),
        n_ref=c["n0"], dndt_per_C=c["dndt"], alpha_per_C=c["alpha"], R=c["R"],
        sensitivity_pm_per_C=c["sens_pm"], linewidth_factor_gamma=c["gamma"],
        rings_across_field=rings, edge_fringe_period_px=edge_px, resolved_radius_frac=res_frac,
        supersample=ss,
        noise_center_dx_mm=p["cx_mm"], noise_center_dy_mm=p["cy_mm"],
        noise_pair_jitter_dx_mm=p["jit_cur"][0], noise_pair_jitter_dy_mm=p["jit_cur"][1],
        noise_beam_waist_mm=p["beam_w_mm"], noise_power_ratio=p["power_ratio"],
        noise_blur_px=p["blur_px"], noise_background=p["background"],
        noise_full_well_e=p["full_well_e"], noise_read_e=p["read_noise_e"],
    )
    return i, arr, row

def _init(cfg):
    global CFG
    CFG = cfg

def main():
    from multiprocessing import Pool
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--config", default=os.path.join(here, "config.json"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    args = ap.parse_args()
    cfg = json.load(open(args.config))
    smp, img = cfg["sampling"], cfg["image"]
    out = args.out or os.path.join(here, cfg.get("output_dir", "data"))
    os.makedirs(out, exist_ok=True)
    N, px, npr = smp["n_samples"], img["pixels"], img["profile_points"]

    split = np.array(["train"] * N, dtype=object)
    perm = np.random.default_rng(cfg["seed"]).permutation(N)
    n_val, n_test = int(N * smp["split"]["val"]), int(N * smp["split"]["test"])
    split[perm[:n_val]] = "val"; split[perm[n_val:n_val + n_test]] = "test"

    A = {k: np.zeros((N, px, px), np.uint8) for k in ("ref_ideal", "cur_ideal", "ref_noisy", "cur_noisy")}
    A["prof_ref"] = np.zeros((N, npr), np.float32); A["prof_cur"] = np.zeros((N, npr), np.float32)
    rows = [None] * N
    t0 = time.time()
    with Pool(args.workers, initializer=_init, initargs=(cfg,)) as pool:
        for done, (i, arr, row) in enumerate(pool.imap_unordered(make_sample, range(N), chunksize=8), 1):
            for k, v in arr.items(): A[k][i] = v
            row["split"] = split[i]; rows[i] = row
            if done % 500 == 0:
                print(f"{done}/{N}  {time.time() - t0:.0f}s", flush=True)

    with open(os.path.join(out, "labels.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    meta = lambda idx: dict(
        ids=idx,
        wavelength_nm=np.array([rows[j]["wavelength_nm"] for j in idx], np.float32),
        focal_length_mm=np.array([rows[j]["focal_length_mm"] for j in idx], np.float32),
        dlambda_pm=np.array([rows[j]["dlambda_pm"] for j in idx], np.float32),
        dn=np.array([rows[j]["dn"] for j in idx], np.float64),
        dT_C=np.array([rows[j]["dT_C"] for j in idx], np.float32),
        fsr_pm=np.array([rows[j]["fsr_pm"] for j in idx], np.float32))
    for s in ("train", "val", "test"):
        idx = np.array([r["id"] for r in rows if r["split"] == s])
        np.savez_compressed(os.path.join(out, f"{s}_ideal.npz"), ref=A["ref_ideal"][idx], cur=A["cur_ideal"][idx],
                            prof_ref=A["prof_ref"][idx], prof_cur=A["prof_cur"][idx], **meta(idx))
        parts = [idx] if len(idx) <= cfg.get("max_samples_per_file", 4000) else np.array_split(idx, 2)
        for pi, pidx in enumerate(parts, 1):
            name = f"{s}_noisy.npz" if len(parts) == 1 else f"{s}_noisy_part{pi}.npz"
            np.savez_compressed(os.path.join(out, name), ref=A["ref_noisy"][pidx], cur=A["cur_noisy"][pidx], **meta(pidx))
    json.dump(cfg, open(os.path.join(out, "config_used.json"), "w"), indent=2)
    print("done", N, "samples in", f"{time.time() - t0:.0f}s ->", out)

if __name__ == "__main__":
    main()
