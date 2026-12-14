#!/usr/bin/env python3
"""Phase 2 checks: forward/backward on real batches, parameter counts, CPU inference time,
and a short smoke test (overfit 64 samples, then a brief real run). Not Phase 3 training.

python phase2_check.py --data "D:/.../Dataset" --out phase2_out --cache D:/fpi_cache
"""
import argparse, json, os, sys, time
import numpy as np, torch, torch.nn.functional as F
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fpi import FPIDataset, ResNet18Lite, ProfileNet, ProfileFrontend, estimate_centre, n_params, physics


def huber(pred, y):
    return F.smooth_l1_loss(pred, y, beta=0.02)


def batch_of(ds, idx):
    items = [ds[i] for i in idx]
    return {k: torch.stack([it[k] for it in items]) for k in items[0]}


@torch.no_grad()
def profiles_for(ds, fe, bs=128):
    out = []
    for i in range(0, len(ds), bs):
        b = batch_of(ds, range(i, min(i + bs, len(ds))))
        out.append(fe(b["x"], b["centre"]))
    return torch.cat(out)


def mae_C(pred_y, ds_or_lam, dT):
    return float(np.mean(np.abs(physics.target_to_dT(pred_y, ds_or_lam) - dT)))


def time_it(fn, n=20, warm=3):
    for _ in range(warm): fn()
    t = time.perf_counter()
    for _ in range(n): fn()
    return (time.perf_counter() - t) / n * 1e3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--out", default="phase2_out")
    ap.add_argument("--cache", default=None); ap.add_argument("--threads", type=int, default=os.cpu_count())
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    LOG = open(os.path.join(a.out, "phase2_log.txt"), "w")
    def log(*x):
        s = " ".join(map(str, x)); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
    torch.manual_seed(0); np.random.seed(0)
    R = {}

    tr_i = FPIDataset(a.data, "ideal", "train", cache_dir=a.cache, augment=True)
    va_i = FPIDataset(a.data, "ideal", "val", cache_dir=a.cache)
    va_n = FPIDataset(a.data, "noisy", "val", cache_dir=a.cache)
    A, B = ResNet18Lite(), ProfileNet()
    R["params"] = {"model_A_resnet18lite": n_params(A), "model_B_profilenet": n_params(B)}
    log(f"parameters: Model A {n_params(A):,}  Model B {n_params(B):,}")

    # ---------- 1. forward / backward on real batches ----------
    for name, ds in (("ideal val", va_i), ("noisy val", va_n)):
        b = batch_of(ds, range(16))
        for mname, m in (("A", A), ("B", B)):
            m.train(); m.zero_grad()
            pred = m(b["x"], b["s"], b["centre"]) if mname == "A" else m.forward_images(b["x"], b["s"], b["centre"])
            loss = huber(pred, b["y"]); loss.backward()
            g = [p.grad for p in m.parameters() if p.requires_grad]
            nograd = sum(x is None or float(x.abs().sum()) == 0 for x in g)
            finite = all(x is None or bool(torch.isfinite(x).all()) for x in g)
            log(f"fwd/bwd {name:9s} model {mname}: pred {tuple(pred.shape)}, loss {loss.item():.4f}, "
                f"all grads finite {finite}, params without gradient {nograd}/{len(g)}")

    # ---------- 2. CPU inference time ----------
    fe = ProfileFrontend()
    A.eval(); B.eval()
    b1 = batch_of(va_n, [0]); b32 = batch_of(va_n, range(32))
    raw1 = torch.from_numpy(np.stack([va_n.ref[0], va_n.cur[0]]))
    timing = {}
    for th in sorted({1, a.threads}):
        torch.set_num_threads(th)
        with torch.inference_mode():
            t = dict(
                centre_estimate_pair_ms=time_it(lambda: estimate_centre(raw1)),
                B_frontend_ms=time_it(lambda: fe(b1["x"], b1["centre"])),
                B_net_ms=time_it(lambda: B(fe(b1["x"], b1["centre"]), b1["s"])) - 0,
                A_ms=time_it(lambda: A(b1["x"], b1["s"], b1["centre"])),
                A_batch32_ms_per_img=time_it(lambda: A(b32["x"], b32["s"], b32["centre"]), n=5) / 32,
                B_batch32_ms_per_img=time_it(lambda: B.forward_images(b32["x"], b32["s"], b32["centre"]), n=5) / 32,
            )
            prof1 = fe(b1["x"], b1["centre"])
            t["B_net_only_ms"] = time_it(lambda: B(prof1, b1["s"]))
        timing[f"{th}_threads"] = {k: round(v, 2) for k, v in t.items()}
        log(f"CPU timing, {th} thread(s), batch 1 unless noted (ms): " + json.dumps(timing[f'{th}_threads']))
    torch.set_num_threads(a.threads)
    R["timing_ms"] = timing

    # ---------- 3. smoke test: overfit 64 samples ----------
    log("\nsmoke test 1: overfit 64 ideal training samples")
    tr_i.augment = False
    b64 = batch_of(tr_i, range(64)); tr_i.augment = True
    prof64 = fe(b64["x"], b64["centre"])
    curves = {}
    for mname, m, steps in (("B", ProfileNet(), 300), ("A", ResNet18Lite(), 150)):
        torch.manual_seed(0)
        opt = torch.optim.AdamW(m.parameters(), lr=2e-3, weight_decay=1e-4)
        m.train(); hist = []; t = time.time()
        for it in range(steps):
            pred = m(prof64, b64["s"]) if mname == "B" else m(b64["x"], b64["s"], b64["centre"])
            loss = huber(pred, b64["y"]); opt.zero_grad(); loss.backward(); opt.step(); hist.append(loss.item())
        m.eval()
        with torch.no_grad():
            pred = m(prof64, b64["s"]) if mname == "B" else m(b64["x"], b64["s"], b64["centre"])
        mae = mae_C(pred.numpy(), b64["wavelength_nm"].numpy(), b64["dT_C"].numpy())
        curves[f"overfit_{mname}"] = hist
        log(f"   model {mname}: loss {hist[0]:.4f} -> {hist[-1]:.6f} in {steps} steps ({time.time() - t:.0f}s); "
            f"train-set MAE {mae:.3f} C (eval mode)")
        R[f"overfit_{mname}"] = dict(loss_start=hist[0], loss_end=hist[-1], mae_C=mae, steps=steps)

    # ---------- 4. smoke test: brief real run of Model B on ideal train, check val improves ----------
    log("\nsmoke test 2: Model B, 3 epochs on precomputed ideal-train profiles (no augmentation needed: profiles are rotation invariant)")
    t = time.time()
    tr_i.augment = False
    Ptr = profiles_for(tr_i, fe); Pva = profiles_for(va_i, fe)
    log(f"   precomputed {len(Ptr) + len(Pva)} profiles in {time.time() - t:.0f}s")
    ytr, str_ = torch.from_numpy(tr_i.y), torch.from_numpy(tr_i.s)
    sva = torch.from_numpy(va_i.s)
    m = ProfileNet(); torch.manual_seed(0)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, weight_decay=1e-4)
    epochs, bs = 3, 64
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=2e-3, total_steps=epochs * (len(Ptr) // bs))
    def val_mae():
        m.eval()
        with torch.no_grad():
            p = torch.cat([m(Pva[i:i + 256], sva[i:i + 256]) for i in range(0, len(Pva), 256)]).numpy()
        m.train(); return mae_C(p, va_i.lam, va_i.dT), p
    v0, _ = val_mae(); log(f"   before training: val MAE {v0:.2f} C")
    hist = []; t = time.time()
    for ep in range(epochs):
        perm = torch.randperm(len(Ptr))
        for i in range(0, len(perm) - bs + 1, bs):
            j = perm[i:i + bs]
            loss = huber(m(Ptr[j], str_[j]), ytr[j]); opt.zero_grad(); loss.backward(); opt.step(); sched.step()
            hist.append(loss.item())
        v, pv = val_mae()
        log(f"   epoch {ep + 1}: train loss {np.mean(hist[-100:]):.4f}, ideal val MAE {v:.2f} C ({time.time() - t:.0f}s)")
    curves["B_real"] = hist
    R["smoke_B_ideal"] = dict(val_mae_before=v0, val_mae_after=v, epochs=epochs, seconds=time.time() - t)

    # Model A: brief real run, loss trend only
    log("\nsmoke test 3: Model A, 120 steps on ideal train (batch 16, with augmentation), loss trend only")
    tr_i.augment = True
    from torch.utils.data import DataLoader
    dl = DataLoader(tr_i, batch_size=16, shuffle=True, num_workers=2, drop_last=True)
    mA = ResNet18Lite(); opt = torch.optim.AdamW(mA.parameters(), lr=1e-3, weight_decay=1e-4)
    histA = []; t = time.time()
    for it, b in enumerate(dl):
        loss = huber(mA(b["x"], b["s"], b["centre"]), b["y"]); opt.zero_grad(); loss.backward(); opt.step()
        histA.append(loss.item())
        if it == 119: break
    sec = time.time() - t
    log(f"   loss first 20 steps {np.mean(histA[:20]):.4f} -> last 20 {np.mean(histA[-20:]):.4f}; "
        f"{sec / 120 * 1e3:.0f} ms/step -> ~{sec / 120 * len(tr_i) / 16 / 60:.0f} min per epoch on this CPU")
    curves["A_real"] = histA
    R["smoke_A_ideal"] = dict(loss_first20=float(np.mean(histA[:20])), loss_last20=float(np.mean(histA[-20:])),
                              ms_per_step_bs16=sec / 120 * 1e3)

    # ---------- plots ----------
    fig, axs = plt.subplots(1, 3, figsize=(16, 4.3))
    axs[0].semilogy(curves["overfit_B"], label="Model B"); axs[0].semilogy(curves["overfit_A"], label="Model A")
    axs[0].set_title("Overfit 64 samples (Huber loss)"); axs[0].set_xlabel("step"); axs[0].legend()
    k = 20; sm = lambda h: np.convolve(h, np.ones(k) / k, "valid")
    axs[1].semilogy(sm(curves["B_real"]), label="Model B, 3 epochs"); axs[1].set_title("Real ideal-train loss (smoothed)")
    axs[1].semilogy(np.arange(len(sm(curves["A_real"]))) * 16 / 64, sm(curves["A_real"]), label="Model A, 120 steps (x-axis in B-steps)")
    axs[1].legend(); axs[1].set_xlabel("step (batch 64)")
    dTp = physics.target_to_dT(pv, va_i.lam)
    axs[2].scatter(va_i.dT, dTp, s=3, c=va_i.lam, cmap="viridis"); axs[2].plot([-21, 21], [-21, 21], "k--", lw=1)
    axs[2].set_xlabel("true ΔT (°C)"); axs[2].set_ylabel("predicted ΔT (°C)")
    axs[2].set_title(f"Model B after 3-epoch smoke run, ideal val (MAE {v:.2f} °C)")
    for ax in axs: ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(a.out, "smoke_test.png"), dpi=100); plt.close(fig)
    json.dump(R, open(os.path.join(a.out, "phase2_results.json"), "w"), indent=1)
    log(f"\nwrote {a.out}")


if __name__ == "__main__":
    main()
