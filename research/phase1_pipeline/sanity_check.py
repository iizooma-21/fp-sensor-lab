#!/usr/bin/env python3
"""Phase 1 sanity check: load batches, check shapes and statistics, validate the centre estimator
against the generator's true offsets, check physics helpers, and plot normalised samples.

python sanity_check.py --data "D:/.../Dataset" --out sanity_out [--cache cache_dir] [--workers 2]
"""
import argparse, os, sys, time
import numpy as np, pandas as pd, torch
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fpi import (FPIDataset, make_loaders, load_split, estimate_centre, radial_profile, normalize_field,
                 field_mask, physics, PIX_MM)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--out", default="sanity_out")
    ap.add_argument("--cache", default=None); ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--batch", type=int, default=32)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    LOG = open(os.path.join(a.out, "sanity_log.txt"), "w")
    def log(*x):
        s = " ".join(map(str, x)); print(s, flush=True); LOG.write(s + "\n")
    labels = pd.read_csv(os.path.join(a.data, "FPI_Fringe_Dataset_part1_code_labels_ideal/fpi_dataset/data/labels.csv")).set_index("id")
    mask = field_mask()
    torch.manual_seed(0)

    # ---------------- 1. loaders, batch shapes, stats, throughput ----------------
    loaders = {}
    for kind in ("ideal", "noisy"):
        t = time.time()
        L = make_loaders(a.data, kind, batch_size=a.batch, num_workers=a.workers, cache_dir=a.cache)
        loaders[kind] = L
        log(f"\n== {kind}: built loaders in {time.time() - t:.1f}s; sizes " +
            ", ".join(f"{s}={len(l.dataset)}" for s, l in L.items()))
        b = next(iter(L["train"]))
        for k, v in b.items():
            log(f"   {k:16s} {tuple(v.shape)} {v.dtype}")
        x = b["x"]
        inside = x[:, :, mask]
        log(f"   x inside field: mean {inside.mean():.2e}, std {inside.std():.3f}; outside max |x| {x[:, :, ~mask].abs().max():.1e}")
        log(f"   finite: {bool(torch.isfinite(x).all())}; s range [{b['s'].min():.3f}, {b['s'].max():.3f}]")
        for s, l in L.items():
            ds = l.dataset
            log(f"   {s}: y in [{ds.y.min():.4f}, {ds.y.max():.4f}], s in [{ds.s.min():.3f}, {ds.s.max():.3f}]")
        # throughput: 50 training batches
        t = time.time(); n = 0
        for i, bb in enumerate(L["train"]):
            n += len(bb["y"])
            if i == 49: break
        dt = time.time() - t
        log(f"   train loader: {n / dt:.0f} samples/s with {a.workers} workers -> ~{len(L['train'].dataset) / (n / dt):.0f}s per epoch of data loading")

    # ---------------- 2. ideal and noisy share ids and labels ----------------
    for s in ("train", "val", "test"):
        di, dn = loaders["ideal"][s].dataset, loaders["noisy"][s].dataset
        same = np.array_equal(np.sort(di.ids), np.sort(dn.ids))
        log(f"{s}: ideal and noisy ids identical = {same}, y identical = {np.allclose(np.sort(di.y), np.sort(dn.y))}")

    # ---------------- 3. physics helpers ----------------
    ds = loaders["ideal"]["train"].dataset
    fsr_err = np.max(np.abs(physics.fsr_pm(ds.lam) / ds.fsr - 1))
    dT_rt = np.max(np.abs(physics.target_to_dT(ds.y, ds.lam) - ds.dT))
    dl_rt = np.max(np.abs(physics.dlambda_from_dT(ds.dT, ds.lam) - ds.dl))
    log(f"\nphysics: FSR(lambda) max rel err {fsr_err:.1e}; y -> dT max err {dT_rt:.1e} C; dT -> dlambda max err {dl_rt:.1e} pm")

    # ---------------- 4. centre estimator vs ground truth ----------------
    res = {}
    for s in ("val", "test", "train"):
        dsn = loaders["noisy"][s].dataset
        sub = labels.loc[dsn.ids]
        tx, ty = sub.noise_center_dx_mm.values / PIX_MM, sub.noise_center_dy_mm.values / PIX_MM
        jx, jy = sub.noise_pair_jitter_dx_mm.values / PIX_MM, sub.noise_pair_jitter_dy_mm.values / PIX_MM
        e_ref = np.hypot(dsn.centre[:, 0, 0] - tx, dsn.centre[:, 0, 1] - ty)
        e_cur = np.hypot(dsn.centre[:, 1, 0] - (tx + jx), dsn.centre[:, 1, 1] - (ty + jy))
        base = np.hypot(tx, ty)
        res[s] = (e_ref, sub.rings_across_field.values, tx, ty, dsn.centre[:, 0])
        log(f"centre {s}: true offset median {np.median(base):.2f} px (max {base.max():.2f}); "
            f"error ref median {np.median(e_ref):.3f} / p95 {np.percentile(e_ref, 95):.3f} / max {e_ref.max():.2f} px; "
            f"cur median {np.median(e_cur):.3f} / p95 {np.percentile(e_cur, 95):.3f} px")
    e, rg = res["val"][0], res["val"][1]
    for lo, hi in [(0, 2), (2, 4), (4, 10), (10, 40), (40, 200)]:
        m = (rg >= lo) & (rg < hi)
        log(f"   val, {lo}-{hi} rings (n={m.sum()}): median {np.median(e[m]):.3f}, p95 {np.percentile(e[m], 95):.3f} px")

    # augmentation keeps centres consistent
    dsn = loaders["noisy"]["val"].dataset
    rng = np.random.default_rng(1); errs = []
    from fpi.dataset import _augment
    for i in range(64):
        r, c, cc = _augment(np.asarray(dsn.ref[i]), np.asarray(dsn.cur[i]), dsn.centre[i], rng)
        est = estimate_centre(torch.from_numpy(np.stack([r, c]))).numpy()
        errs.append(np.abs(est - cc).max())
    log(f"augmentation: max |re-estimated centre - transformed centre| over 64 pairs = {max(errs):.3f} px")

    # ---------------- 5. radial profiles ----------------
    zi = np.load(os.path.join(a.data, "FPI_Fringe_Dataset_part1_code_labels_ideal/fpi_dataset/data/val_ideal.npz"))
    n = 200
    xi = normalize_field(torch.from_numpy(np.stack([zi["ref"][:n], zi["cur"][:n]], 1)))
    pi = radial_profile(xi, None, n_r=1024, r_max_px=128.0 - 2.0)
    # ground truth prof_ref spans 0..12.5 mm on 1024 points; compare over the same radii
    r_mm = np.linspace(0, 126.0 * PIX_MM, 1024)
    gt = np.stack([np.interp(r_mm, np.linspace(0, 12.5, 1024), zi["prof_ref"][i]) for i in range(n)])
    pr = pi[:, 0].numpy()
    inner = r_mm < 0.5 * 12.5
    corr = [np.corrcoef(pr[i, inner], gt[i, inner])[0, 1] for i in range(n)]
    log(f"\nideal radial profile vs true prof_ref (inner half radius, 200 val samples): median corr {np.median(corr):.4f}, min {np.min(corr):.4f}")

    # noisy: profile fringe contrast with and without centre correction
    dsn = loaders["noisy"]["val"].dataset
    idx = np.argsort(-np.hypot(*res["val"][4].T))[:200]       # 200 most off-centre
    xn = torch.stack([dsn[i]["x"] for i in idx])
    cn = torch.from_numpy(dsn.centre[idx])
    p0 = radial_profile(xn, None, r_max_px=120.0)
    p1 = radial_profile(xn, cn, r_max_px=120.0)
    idx_ideal = {int(v): k for k, v in enumerate(loaders["ideal"]["val"].dataset.ids)}
    dsi = loaders["ideal"]["val"].dataset
    xi2 = torch.stack([dsi[idx_ideal[int(dsn.ids[i])]]["x"] for i in idx])
    pt = radial_profile(xi2, None, r_max_px=120.0)
    def c_inner(p, q, frac=0.5):
        k = int(p.shape[-1] * frac)
        return np.array([np.corrcoef(p[i, 0, :k], q[i, 0, :k])[0, 1] for i in range(len(p))])
    c0, c1 = c_inner(p0.numpy(), pt.numpy()), c_inner(p1.numpy(), pt.numpy())
    log(f"noisy profile vs ideal profile, 200 most off-centre val samples (inner half): median corr "
        f"{np.median(c0):.3f} at frame centre -> {np.median(c1):.3f} with estimated centre")

    # ---------------- 6. plots ----------------
    # (a) normalised samples, ideal vs noisy, same ids, from the noisy val set: pick a spread of ring counts
    dsi, dsn = loaders["ideal"]["val"], loaders["noisy"]["val"]
    rgv = labels.loc[dsn.dataset.ids].rings_across_field.values
    picks = [int(np.argmin(np.abs(rgv - r))) for r in (1.3, 4, 15, 60)]
    fig, axs = plt.subplots(len(picks), 6, figsize=(18, 3.2 * len(picks)))
    for row, k in enumerate(picks):
        bn = dsn.dataset[k]; bi = dsi.dataset[idx_ideal[int(bn["id"])]]
        for j, (b, tag) in enumerate(((bi, "ideal"), (bn, "noisy"))):
            x = b["x"].numpy()
            for c, (img, name) in enumerate(((x[0], "ref"), (x[1], "cur"), (x[1] - x[0], "cur−ref"))):
                ax = axs[row, 3 * j + c]
                v = np.percentile(np.abs(img[mask.numpy()]), 99)
                ax.imshow(img, cmap="gray" if c < 2 else "seismic", vmin=-v, vmax=v)
                if c < 2 and tag == "noisy":
                    cx, cy = b["centre"][c].numpy()
                    ax.plot(128 - 0.5 + cx, 128 - 0.5 + cy, "r+", ms=14, mew=2)
                    ax.plot(127.5, 127.5, "c.", ms=5)
                t = f"{tag} {name}"
                if c == 0: t += f"\nid {int(b['id'])}  λ={float(b['wavelength_nm']):.0f} nm  f={float(b['focal_length_mm']):.0f} mm"
                if c == 1: t += f"\ny=Δλ/FSR={float(b['y']):+.3f}  ΔT={float(b['dT_C']):+.2f} °C"
                if c == 2 and tag == "noisy": t += f"\nrings={rgv[k]:.1f}  centre ref=({b['centre'][0,0]:+.2f},{b['centre'][0,1]:+.2f}) px"
                ax.set_title(t, fontsize=8); ax.axis("off")
    fig.suptitle("Normalised model inputs (field-circle z-score). Red +: estimated ring centre, cyan: frame centre")
    fig.tight_layout(); fig.savefig(os.path.join(a.out, "normalized_samples.png"), dpi=95); plt.close(fig)

    # (b) centre estimator accuracy
    e, rg, tx, ty, est = res["val"]
    fig, axs = plt.subplots(1, 3, figsize=(16, 4.6))
    axs[0].scatter(tx, est[:, 0], s=3, label="x"); axs[0].scatter(ty, est[:, 1], s=3, label="y")
    axs[0].plot([-4, 4], [-4, 4], "k--", lw=1); axs[0].set_xlabel("true offset (px)"); axs[0].set_ylabel("estimated (px)")
    axs[0].legend(); axs[0].set_title("Ring centre, val_noisy ref images")
    axs[1].scatter(rg, e, s=3); axs[1].set_xscale("log"); axs[1].set_yscale("log")
    axs[1].set_xlabel("rings across field"); axs[1].set_ylabel("error (px)"); axs[1].set_title("Centre error vs ring count")
    axs[2].hist(e, bins=np.logspace(-4, 0.5, 60)); axs[2].set_xscale("log"); axs[2].set_xlabel("error (px)")
    axs[2].set_title(f"Error: median {np.median(e):.3f}, p95 {np.percentile(e, 95):.2f} px")
    for ax in axs: ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(a.out, "centre_estimator.png"), dpi=100); plt.close(fig)

    # (c) radial profiles: ideal vs noisy with / without centre correction
    fig, axs = plt.subplots(2, 2, figsize=(14, 7))
    for ax, i in zip(axs.flat, range(4)):
        rr = np.linspace(0, 120, p0.shape[-1])
        ax.plot(rr, pt[i, 0], "k", lw=1.2, label="ideal ref")
        ax.plot(rr, p0[i, 0], color="#bbbbbb", lw=1, label="noisy ref, frame centre")
        ax.plot(rr, p1[i, 0], color="#d62728", lw=1, label="noisy ref, estimated centre")
        k = idx[i]; ax.set_title(f"id {int(dsn.dataset.ids[k])}: true offset ({res['val'][2][k]:+.1f}, {res['val'][3][k]:+.1f}) px, rings {rgv[k]:.1f}", fontsize=9)
        ax.set_xlabel("radius (px)"); ax.grid(alpha=.3)
    axs[0, 0].legend(fontsize=8)
    fig.suptitle("Radial profiles (2 × 1024 input for Model B): centre correction restores the fringes")
    fig.tight_layout(); fig.savefig(os.path.join(a.out, "radial_profiles.png"), dpi=100); plt.close(fig)
    log(f"\nplots written to {a.out}")


if __name__ == "__main__":   # guard needed for DataLoader workers on Windows
    main()
