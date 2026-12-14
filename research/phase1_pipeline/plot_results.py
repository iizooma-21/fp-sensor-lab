#!/usr/bin/env python3
"""Plots for Phase 3: learning curves, test predictions, error vs wavelength / rings / f.
python plot_results.py --run runs/model_b --labels ".../labels.csv"
"""
import argparse, json, os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fpi import physics

ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--labels", required=True)
a = ap.parse_args()
lab = pd.read_csv(a.labels).set_index("id")

fig, axs = plt.subplots(1, 2, figsize=(14, 4.5))
for ax, st in zip(axs, ("stage1_ideal", "stage2_noisy")):
    h = pd.DataFrame(json.load(open(os.path.join(a.run, f"{st}_history.json"))))
    ax.semilogy(h.epoch, h.val_mae_C, "o-", ms=3, label="val MAE (°C)")
    ax.semilogy(h.epoch, h.val_p95_C, ".-", ms=2, alpha=.6, label="val p95 (°C)")
    ax2 = ax.twinx(); ax2.semilogy(h.epoch, h.train_loss, color="gray", lw=1, label="train Huber loss"); ax2.set_ylabel("train loss")
    b = h.val_mae_C.idxmin(); ax.axvline(h.epoch[b], color="k", ls=":", lw=1)
    ax.set_title(f"{st}: best val MAE {h.val_mae_C[b]:.3f} °C (epoch {h.epoch[b]})"); ax.set_xlabel("epoch"); ax.grid(alpha=.3)
    ax.legend(loc="upper right", fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(a.run, "learning_curves.png"), dpi=100); plt.close(fig)

cases = [("stage1_ideal", "ideal", "Stage 1 model, ideal test"), ("stage2_noisy", "noisy", "Stage 2 model, noisy test")]
fig, axs = plt.subplots(2, 4, figsize=(20, 9))
for r, (st, kind, title) in enumerate(cases):
    ids, p = np.load(os.path.join(a.run, f"pred_{st}_{kind}_test.npy")).T
    sub = lab.loc[ids.astype(int)]
    lam = sub.wavelength_nm.values; dT = sub.dT_C.values
    pdT = physics.target_to_dT(p, lam); ae = np.abs(pdT - dT)
    ax = axs[r, 0]; sc = ax.scatter(dT, pdT, s=3, c=lam, cmap="viridis"); ax.plot([-21, 21], [-21, 21], "k--", lw=1)
    ax.set_title(f"{title}: MAE {ae.mean():.3f} °C"); ax.set_xlabel("true ΔT (°C)"); ax.set_ylabel("predicted ΔT (°C)")
    plt.colorbar(sc, ax=ax, label="λ (nm)")
    edges = np.linspace(375, 1550, 9); mid = (edges[:-1] + edges[1:]) / 2
    mae_b = [ae[(lam >= lo) & (lam < hi)].mean() for lo, hi in zip(edges[:-1], edges[1:])]
    p95_b = [np.percentile(ae[(lam >= lo) & (lam < hi)], 95) for lo, hi in zip(edges[:-1], edges[1:])]
    ax = axs[r, 1]; ax.scatter(lam, ae, s=2, alpha=.3, color="gray"); ax.plot(mid, mae_b, "o-", color="C3", label="MAE per bin")
    ax.plot(mid, p95_b, "s--", color="C1", label="p95 per bin"); ax.set_yscale("log"); ax.set_xlabel("λ (nm)"); ax.set_ylabel("|error| (°C)")
    ax.set_title("Error vs wavelength"); ax.legend(fontsize=8)
    rg = sub.rings_across_field.values; re = np.logspace(np.log10(1.1), np.log10(125), 9); rm = np.sqrt(re[:-1] * re[1:])
    ax = axs[r, 2]; ax.scatter(rg, ae, s=2, alpha=.3, color="gray")
    ax.plot(rm, [ae[(rg >= lo) & (rg < hi)].mean() for lo, hi in zip(re[:-1], re[1:])], "o-", color="C3", label="MAE per bin")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("rings across field"); ax.set_title("Error vs ring count"); ax.legend(fontsize=8)
    # error in FSR units vs wavelength: shows where the °C error comes from
    efsr = np.abs(p - sub.dlambda_over_fsr.values)
    ax = axs[r, 3]; sc = ax.scatter(sub.focal_length_mm.values, ae, s=3, c=lam, cmap="viridis", alpha=.6)
    ax.set_yscale("log"); ax.set_xlabel("f (mm)"); ax.set_title(f"Error vs focal length (MAE in FSR units {efsr.mean():.4f})")
    for x in axs[r]: x.grid(alpha=.3)
fig.tight_layout(); fig.savefig(os.path.join(a.run, "test_errors.png"), dpi=95); plt.close(fig)
print("plots written")
