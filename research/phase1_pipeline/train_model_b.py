#!/usr/bin/env python3
"""Phase 3: train Model B (ProfileNet).

Stage 1: ideal images.  Stage 2: fine-tune the stage-1 best on noisy images.
Loss: Huber on y = dlambda/FSR.  Model selection / early stopping: val MAE in dT (degC).
AdamW + linear warm-up then cosine decay. Test sets are evaluated once, at the end (--test).

python train_model_b.py --data "D:/.../Dataset" --cache D:/fpi_cache --out runs/model_b          # train both stages
python train_model_b.py --data ... --cache ... --out runs/model_b --test                         # final test evaluation
"""
import argparse, json, math, os, sys, time
import numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fpi import FPIDataset, ProfileNet, ProfileFrontend, physics, n_params


def log_to(path):
    fh = open(path, "a")
    def log(*x):
        s = " ".join(map(str, x)); print(s, flush=True); fh.write(s + "\n"); fh.flush()
    return log


@torch.no_grad()
def profile_set(root, kind, split, cache, fe, bs=128):
    """Profiles + labels for one split, cached as a .pt file (profiles have no learnable parts)."""
    path = os.path.join(cache, f"profiles_{kind}_{split}.pt") if cache else None
    if path and os.path.exists(path):
        return torch.load(path)
    ds = FPIDataset(root, kind, split, cache_dir=cache)
    P = []
    for i in range(0, len(ds), bs):
        items = [ds[j] for j in range(i, min(i + bs, len(ds)))]
        x = torch.stack([it["x"] for it in items]); c = torch.stack([it["centre"] for it in items])
        P.append(fe(x, c))
    d = dict(P=torch.cat(P), s=torch.from_numpy(ds.s), y=torch.from_numpy(ds.y), lam=torch.from_numpy(ds.lam),
             f=torch.from_numpy(ds.f), dT=torch.from_numpy(ds.dT), ids=torch.from_numpy(ds.ids))
    if path:
        torch.save(d, path)
    return d


@torch.no_grad()
def predict(m, d, bs=512):
    m.eval()
    return torch.cat([m(d["P"][i:i + bs], d["s"][i:i + bs]) for i in range(0, len(d["y"]), bs)]).numpy()


def metrics(pred_y, d):
    lam, dT = d["lam"].numpy(), d["dT"].numpy()
    err = physics.target_to_dT(pred_y, lam) - dT
    ae = np.abs(err)
    return dict(mae_C=float(ae.mean()), rmse_C=float(np.sqrt((err ** 2).mean())), median_C=float(np.median(ae)),
                p95_C=float(np.percentile(ae, 95)), max_C=float(ae.max()),
                mae_fsr=float(np.abs(pred_y - d["y"].numpy()).mean()))


def augment_profiles(P, noisy):
    """Light augmentation on precomputed profiles: tiny radial stretch (focal-length tolerance) is NOT
    used because it changes the label; only amplitude jitter and, for noisy, extra white noise."""
    g = 1 + 0.05 * torch.randn(P.shape[0], P.shape[1], 1)
    P = P * g
    if noisy:
        P = P + 0.05 * torch.rand(P.shape[0], 1, 1) * torch.randn_like(P)
    return P


def train_stage(name, m, tr, va, out, log, epochs, lr, wd, bs, patience, warmup, noisy, seed=0):
    torch.manual_seed(seed); np.random.seed(seed)
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=wd)
    steps_per_epoch = len(tr["y"]) // bs
    total = epochs * steps_per_epoch
    wsteps = warmup * steps_per_epoch
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda k: (k + 1) / wsteps if k < wsteps else 0.5 * (1 + math.cos(math.pi * (k - wsteps) / max(1, total - wsteps))))
    hist = []
    ckpt = os.path.join(out, f"{name}_best.pt")
    # the starting weights are the baseline: fine-tuning can only keep or improve on them
    v0 = metrics(predict(m, va), va)
    best, best_ep = v0["mae_C"], 0
    torch.save(dict(model=m.state_dict(), epoch=0, val=v0, stage=name), ckpt)
    log(f"[{name}] start: val MAE {best:.3f} C")
    t0 = time.time()
    for ep in range(1, epochs + 1):
        m.train(); perm = torch.randperm(len(tr["y"])); losses = []
        for i in range(steps_per_epoch):
            j = perm[i * bs:(i + 1) * bs]
            P = augment_profiles(tr["P"][j], noisy)
            loss = F.smooth_l1_loss(m(P, tr["s"][j]), tr["y"][j], beta=0.02)
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(m.parameters(), 5.0)
            opt.step(); sched.step(); losses.append(loss.item())
        vm = metrics(predict(m, va), va)
        rec = dict(epoch=ep, train_loss=float(np.mean(losses)), lr=sched.get_last_lr()[0], **{f"val_{k}": v for k, v in vm.items()},
                   seconds=round(time.time() - t0, 1))
        hist.append(rec)
        flag = ""
        if vm["mae_C"] < best:
            best, best_ep = vm["mae_C"], ep; flag = " *"
            torch.save(dict(model=m.state_dict(), epoch=ep, val=vm, stage=name), ckpt)
        log(f"[{name}] ep {ep:3d}  loss {rec['train_loss']:.5f}  lr {rec['lr']:.2e}  val MAE {vm['mae_C']:.3f} C  "
            f"p95 {vm['p95_C']:.3f}  max {vm['max_C']:.2f}  ({rec['seconds']:.0f}s){flag}")
        json.dump(hist, open(os.path.join(out, f"{name}_history.json"), "w"), indent=1)
        if ep - best_ep >= patience:
            log(f"[{name}] early stop: no val improvement for {patience} epochs")
            break
    m.load_state_dict(torch.load(ckpt)["model"])
    log(f"[{name}] best val MAE {best:.3f} C at epoch {best_ep}")
    return m, hist


def breakdown(pred_y, d):
    lam, dT = d["lam"].numpy(), d["dT"].numpy()
    ae = np.abs(physics.target_to_dT(pred_y, lam) - dT)
    rows = []
    for lo, hi in [(375, 500), (500, 700), (700, 900), (900, 1100), (1100, 1300), (1300, 1550.1)]:
        s = (lam >= lo) & (lam < hi)
        win = physics.dT_from_dlambda(physics.fsr_pm((lo + hi) / 2) / 2, (lo + hi) / 2)
        rows.append(dict(group=f"λ {lo}-{int(hi)} nm", n=int(s.sum()), mae_C=float(ae[s].mean()),
                         p95_C=float(np.percentile(ae[s], 95)), window_half_C=float(win)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--cache", default=None)
    ap.add_argument("--out", default="runs/model_b"); ap.add_argument("--test", action="store_true")
    ap.add_argument("--epochs1", type=int, default=80); ap.add_argument("--epochs2", type=int, default=60)
    ap.add_argument("--threads", type=int, default=os.cpu_count())
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    os.makedirs(a.out, exist_ok=True)
    log = log_to(os.path.join(a.out, "train_log.txt"))
    fe = ProfileFrontend()
    t = time.time()
    D = {(k, s): profile_set(a.data, k, s, a.cache, fe) for k in ("ideal", "noisy")
         for s in (("val", "test") if a.test else ("train", "val"))}
    log(f"profiles ready in {time.time() - t:.0f}s: " + ", ".join(f"{k}/{s}={len(v['y'])}" for (k, s), v in D.items()))

    if not a.test:
        cfg = dict(stage1=dict(epochs=a.epochs1, lr=2e-3, wd=1e-4, bs=64, patience=15, warmup=2),
                   stage2=dict(epochs=a.epochs2, lr=7e-4, wd=1e-4, bs=64, patience=15, warmup=1))
        json.dump(cfg, open(os.path.join(a.out, "config.json"), "w"), indent=1)
        torch.manual_seed(0)
        m = ProfileNet()
        log(f"Model B parameters: {n_params(m):,}")
        m, _ = train_stage("stage1_ideal", m, D[("ideal", "train")], D[("ideal", "val")], a.out, log, noisy=False, **cfg["stage1"])
        log(f"stage1 best on noisy val (before fine-tuning): {metrics(predict(m, D[('noisy', 'val')]), D[('noisy', 'val')])['mae_C']:.3f} C")
        m, _ = train_stage("stage2_noisy", m, D[("noisy", "train")], D[("noisy", "val")], a.out, log, noisy=True, **cfg["stage2"])
        log(f"stage2 best on ideal val (after fine-tuning): {metrics(predict(m, D[('ideal', 'val')]), D[('ideal', 'val')])['mae_C']:.3f} C")
        return

    # ---------------- final, one-time test evaluation ----------------
    res = {}
    for stage in ("stage1_ideal", "stage2_noisy"):
        m = ProfileNet(); ck = torch.load(os.path.join(a.out, f"{stage}_best.pt")); m.load_state_dict(ck["model"])
        for kind in ("ideal", "noisy"):
            for split in ("val", "test"):
                d = D[(kind, split)]; p = predict(m, d)
                res[f"{stage}|{kind}_{split}"] = dict(**metrics(p, d), by_wavelength=breakdown(p, d))
                np.save(os.path.join(a.out, f"pred_{stage}_{kind}_{split}.npy"), np.stack([d["ids"].numpy(), p], 1))
                log(f"{stage:13s} on {kind:5s} {split:4s}: MAE {res[f'{stage}|{kind}_{split}']['mae_C']:.3f} C  "
                    f"p95 {res[f'{stage}|{kind}_{split}']['p95_C']:.3f}  max {res[f'{stage}|{kind}_{split}']['max_C']:.2f}")
    json.dump(res, open(os.path.join(a.out, "test_results.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
