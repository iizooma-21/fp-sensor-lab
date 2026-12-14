#!/usr/bin/env python3
"""Phase 4 checks: physics post-processing against the dataset labels, end-to-end Predictor on raw
images (must reproduce the Phase 3 predictions), and val/test metrics with the confidence flags.

python phase4_check.py --data "<Dataset>" --run runs/model_b --out phase4_out
"""
import argparse, json, os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fpi import Predictor, postprocess, rings_across_field, window_C, unwrap_to_window, physics, load_split


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--run", default="runs/model_b")
    ap.add_argument("--out", default="phase4_out"); ap.add_argument("--cache", default=None)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    fh = open(os.path.join(a.out, "phase4_log.txt"), "w")
    def log(*x):
        s = " ".join(map(str, x)); print(s, flush=True); fh.write(s + "\n"); fh.flush()
    lab = pd.read_csv(os.path.join(a.data, "FPI_Fringe_Dataset_part1_code_labels_ideal/fpi_dataset/data/labels.csv")).set_index("id")
    R = {}

    # ---------- 1. post-processing vs labels (true y in, labels out) ----------
    r = postprocess(lab.dlambda_over_fsr.values, lab.wavelength_nm.values, lab.focal_length_mm.values)
    chk = {c: float(np.max(np.abs(r[c] - lab[c].values))) for c in
           ("dlambda_pm", "fsr_pm", "dT_C", "T_C", "dn", "window_Tmin_C", "window_Tmax_C", "rings_across_field")}
    log("postprocess(true y) vs labels.csv, max abs difference over 10,000 rows:")
    for k, v in chk.items():
        log(f"   {k:20s} {v:.2e}")
    R["physics_max_abs_diff"] = chk
    # unwrap: example from example_use.py (window 25-40 degC, T_ref 25, -30 pm at 633 nm)
    u = float(unwrap_to_window(-30.0, 633.0, 25.0, 40.0, 25.0))
    T = 25 + float(physics.dT_from_dlambda(u, 633.0))
    log(f"unwrap_to_window(-30 pm, 633 nm, window 25-40 C): {u:.2f} pm -> T = {T:.2f} C (inside window: {25 <= T <= 40})")
    R["unwrap_example"] = dict(dlambda_pm=u, T_C=T)

    # ---------- 2. end-to-end predictor on raw images ----------
    P = Predictor(os.path.join(a.run, "stage2_noisy_best.pt"))
    log(f"\npredictor: checkpoint stage={P.meta['stage']} epoch={P.meta['epoch']}")
    rows = []
    for kind in ("noisy", "ideal"):
        for split in ("val", "test"):
            d = load_split(a.data, kind, split, a.cache, verbose=False)
            t = time.time()
            y = P.predict_y(d["ref"], d["cur"], d["wavelength_nm"], d["focal_length_mm"])
            sec = time.time() - t
            ids_saved, y_saved = np.load(os.path.join(a.run, f"pred_stage2_noisy_{kind}_{split}.npy")).T
            assert np.array_equal(ids_saved.astype(int), d["ids"])
            res = postprocess(y, d["wavelength_nm"], d["focal_length_mm"])
            ae = np.abs(res["dT_C"] - d["dT_C"])
            lc = res["low_confidence"]; ne = res["near_window_edge"]
            # did the alternative reading fix near-edge errors?
            alt_better = int(np.sum(ne & (np.abs(res["alt_dT_C"] - d["dT_C"]) < ae)))
            row = dict(set=f"{kind} {split}", n=len(ae), max_diff_vs_phase3_y=float(np.max(np.abs(y - y_saved))),
                       ms_per_image=sec / len(ae) * 1e3, mae_all=float(ae.mean()), p95_all=float(np.percentile(ae, 95)),
                       max_all=float(ae.max()), n_err_over_1C=int((ae > 1).sum()),
                       flagged_low_conf_pct=float(lc.mean() * 100), err_over_1C_caught=int(((ae > 1) & lc).sum()),
                       mae_confident=float(ae[~lc].mean()), p95_confident=float(np.percentile(ae[~lc], 95)),
                       max_confident=float(ae[~lc].max()), mae_low_conf=float(ae[lc].mean()),
                       near_edge_pct=float(ne.mean() * 100), near_edge_alt_better=alt_better)
            lam = d["wavelength_nm"]
            row["by_wavelength_confident"] = [
                dict(band=f"{lo}-{hi}", n=int(((lam >= lo) & (lam < hi) & ~lc).sum()),
                     mae=float(ae[(lam >= lo) & (lam < hi) & ~lc].mean()),
                     flagged_pct=float(lc[(lam >= lo) & (lam < hi)].mean() * 100))
                for lo, hi in ((375, 500), (500, 700), (700, 900), (900, 1100), (1100, 1300), (1300, 1551))]
            rows.append(row)
            log(f"{row['set']:10s} |y - phase3 y| max {row['max_diff_vs_phase3_y']:.1e}; {row['ms_per_image']:.2f} ms/img batched | "
                f"all: MAE {row['mae_all']:.3f} max {row['max_all']:.2f} | flagged {row['flagged_low_conf_pct']:.1f}%, "
                f"caught {row['err_over_1C_caught']}/{row['n_err_over_1C']} errors >1 C | confident: MAE {row['mae_confident']:.3f} "
                f"p95 {row['p95_confident']:.3f} max {row['max_confident']:.2f} | flagged MAE {row['mae_low_conf']:.2f}")
            if kind == "noisy" and split == "val":
                ideal_val = load_split(a.data, "ideal", "val", a.cache, verbose=False)
                y_syn = P.predict_y(ideal_val["ref"], d["cur"], d["wavelength_nm"], d["focal_length_mm"])
                ae_syn = np.abs(postprocess(y_syn, lam, d["focal_length_mm"])["dT_C"] - d["dT_C"])
                R["phase5_preview_ideal_ref_with_noisy_cur_val"] = dict(mae=float(ae_syn.mean()), mae_confident=float(ae_syn[~lc].mean()),
                                                                        p95=float(np.percentile(ae_syn, 95)))
                log(f"   preview for Phase 5 (synthetic ideal reference + noisy current, val): MAE {ae_syn.mean():.3f} C, "
                    f"confident {ae_syn[~lc].mean():.3f} C, p95 {np.percentile(ae_syn, 95):.3f} C")
    R["evaluation"] = rows
    pd.DataFrame([{k: v for k, v in r.items() if k != "by_wavelength_confident"} for r in rows]).to_csv(
        os.path.join(a.out, "phase4_metrics.csv"), index=False)

    # ---------- 3. single-image latency ----------
    d = load_split(a.data, "noisy", "val", a.cache, verbose=False)
    P.predict(d["cur"][0], ref=d["ref"][0], wavelength_nm=float(d["wavelength_nm"][0]), focal_length_mm=float(d["focal_length_mm"][0]))
    t = time.perf_counter()
    for i in range(50):
        out = P.predict(d["cur"][i], ref=d["ref"][i], wavelength_nm=float(d["wavelength_nm"][i]), focal_length_mm=float(d["focal_length_mm"][i]))
    R["single_image_ms"] = (time.perf_counter() - t) / 50 * 1e3
    log(f"\nsingle-image predict() incl. centre estimate and post-processing: {R['single_image_ms']:.1f} ms")
    log("example output: " + json.dumps({k: (round(v, 5) if isinstance(v, float) else v) for k, v in out.items()}))
    json.dump(R, open(os.path.join(a.out, "phase4_results.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
