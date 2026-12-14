#!/usr/bin/env python3
"""Phase 5: fine-tune Model B for single-image mode, where the server renders the ideal reference
and the client sends only the (noisy) current image. Trains on (ideal ref, noisy cur) pairs, which the
dataset already holds (ideal and noisy files share sample ids). Starts from the stage-2 checkpoint.

python finetune_single.py --data "<Dataset>" --cache D:/fpi_cache --run runs/model_b [--per-channel-trend] [--test]
"""
import argparse, json, os, sys, time
import numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fpi import ProfileNet, ProfileFrontend, load_split, normalize_field, scale_scalars, n_params
from fpi.dataset import compute_centres
from train_model_b import train_stage, predict, metrics, breakdown, log_to
from fpi.postprocess import rings_across_field


@torch.no_grad()
def single_profiles(root, split, cache, fe, tag, bs=128):
    path = os.path.join(cache, f"profiles_single_{tag}_{split}.pt") if cache else None
    if path and os.path.exists(path):
        return torch.load(path)
    di, dn = load_split(root, "ideal", split, cache, verbose=False), load_split(root, "noisy", split, cache, verbose=False)
    assert np.array_equal(di["ids"], dn["ids"])
    cp = os.path.join(cache, f"noisy_{split}", "centres.npy") if cache else None
    cen_cur = compute_centres(dn["ref"], dn["cur"], cache_path=cp)[:, 1]
    P = []
    for i in range(0, len(dn["ids"]), bs):
        x = normalize_field(torch.from_numpy(np.stack([np.array(di["ref"][i:i + bs]), np.array(dn["cur"][i:i + bs])], 1)))
        c = torch.zeros(len(x), 2, 2); c[:, 1] = torch.from_numpy(cen_cur[i:i + bs])
        P.append(fe(x, c))
    d = dict(P=torch.cat(P), s=torch.from_numpy(scale_scalars(dn["wavelength_nm"], dn["focal_length_mm"])),
             y=torch.from_numpy((dn["dlambda_pm"] / dn["fsr_pm"]).astype(np.float32)), lam=torch.from_numpy(dn["wavelength_nm"].astype(np.float32)),
             f=torch.from_numpy(dn["focal_length_mm"].astype(np.float32)), dT=torch.from_numpy(dn["dT_C"].astype(np.float32)),
             ids=torch.from_numpy(dn["ids"].astype(np.int64)))
    if path:
        torch.save(d, path)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--cache", default=None)
    ap.add_argument("--run", default="runs/model_b"); ap.add_argument("--per-channel-trend", action="store_true")
    ap.add_argument("--epochs", type=int, default=60); ap.add_argument("--threads", type=int, default=os.cpu_count())
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    tag = "perchan" if a.per_channel_trend else "shared"
    name = f"stage3_single_{tag}"
    log = log_to(os.path.join(a.run, f"{name}_log.txt"))
    fe = ProfileFrontend(shared_trend=not a.per_channel_trend)
    splits = ("val", "test") if a.test else ("train", "val")
    D = {s: single_profiles(a.data, s, a.cache, fe, tag) for s in splits}
    m = ProfileNet(frontend=fe)
    if a.test:
        m.load_state_dict(torch.load(os.path.join(a.run, f"{name}_best.pt"))["model"])
        res = {}
        for s in splits:
            p = predict(m, D[s]); d = D[s]
            mt = metrics(p, d)
            lc = rings_across_field(d["lam"].numpy(), d["f"].numpy()) < 2
            from fpi import physics
            ae = np.abs(physics.target_to_dT(p, d["lam"].numpy()) - d["dT"].numpy())
            mt.update(flagged_pct=float(lc.mean() * 100), mae_confident=float(ae[~lc].mean()), p95_confident=float(np.percentile(ae[~lc], 95)),
                      max_confident=float(ae[~lc].max()), err_over_1C=int((ae > 1).sum()), err_over_1C_caught=int(((ae > 1) & lc).sum()),
                      by_wavelength=breakdown(p, d))
            res[s] = mt
            np.save(os.path.join(a.run, f"pred_{name}_{s}.npy"), np.stack([d["ids"].numpy(), p], 1))
            log(f"{name} {s}: MAE {mt['mae_C']:.3f} p95 {mt['p95_C']:.3f} max {mt['max_C']:.2f} | confident MAE {mt['mae_confident']:.3f} "
                f"p95 {mt['p95_confident']:.3f} max {mt['max_confident']:.2f} | >1C caught {mt['err_over_1C_caught']}/{mt['err_over_1C']}")
        json.dump(res, open(os.path.join(a.run, f"{name}_results.json"), "w"), indent=1)
        return
    ck = torch.load(os.path.join(a.run, "stage2_noisy_best.pt"))
    m.load_state_dict(ck["model"], strict=False)
    train_stage(name, m, D["train"], D["val"], a.run, log, epochs=a.epochs, lr=7e-4, wd=1e-4, bs=64, patience=15, warmup=1, noisy=True)


if __name__ == "__main__":
    main()
