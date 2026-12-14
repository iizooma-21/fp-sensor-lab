#!/usr/bin/env python3
"""
Phase 0 audit of the FPI fringe dataset. Read only: never writes inside the dataset folder.

Usage:
    python audit_dataset.py --data "D:/Uni work/Semester 9/Sensor technology/Project/Dataset" --out audit_out
    (extra .npz files can be added with --extra path1 path2 ...)

Requires: numpy, pandas, matplotlib.
Outputs (in --out): audit_summary.json, files.csv, plots *.png, audit_log.txt
"""
import argparse, hashlib, json, math, os, sys, zipfile
from collections import defaultdict
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EXPECTED_KEYS_IDEAL = {"ref", "cur", "prof_ref", "prof_cur", "ids", "wavelength_nm", "focal_length_mm",
                       "dlambda_pm", "dn", "dT_C", "fsr_pm"}
EXPECTED_KEYS_NOISY = EXPECTED_KEYS_IDEAL - {"prof_ref", "prof_cur"}
LABELS = ["wavelength_nm", "focal_length_mm", "dlambda_pm", "dn", "dT_C", "fsr_pm"]

# ---------- fused silica physics, copied from generate_dataset.py (Malitson Sellmeier) ----------
def n_silica(lam_nm):
    l2 = (np.asarray(lam_nm, float) / 1000.0) ** 2
    return np.sqrt(1 + 0.6961663 * l2 / (l2 - 0.0684043 ** 2) + 0.4079426 * l2 / (l2 - 0.1162414 ** 2)
                   + 0.8974794 * l2 / (l2 - 9.896161 ** 2))
DNDT, ALPHA, L_NM = 8.3e-6, 0.55e-6, 2.0e6
def dT_from_dlambda(dl_pm, lam_nm):
    n0 = n_silica(lam_nm); a = DNDT * ALPHA / n0; b = DNDT / n0 + ALPHA
    r = (np.asarray(dl_pm, float) * 1e-3) / lam_nm
    return 2 * r / (b + np.sqrt(b * b + 4 * a * r))
def fsr_pm(lam_nm):
    return np.asarray(lam_nm, float) ** 2 / (2 * n_silica(lam_nm) * L_NM) * 1e3

LOG = []
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

def sha256_file(p, buf=1 << 22):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(buf)
            if not b: break
            h.update(b)
    return h.hexdigest()

def classify(path):
    name = os.path.basename(path).lower()
    kind = "noisy" if "noisy" in name else ("ideal" if "ideal" in name else "unknown")
    split = next((s for s in ("train", "val", "test") if s in name), "unknown")
    return kind, split

def audit_file(path, root):
    rel = os.path.relpath(path, root) if root else path
    info = dict(path=rel, size_bytes=os.path.getsize(path))
    info["sha256_file"] = sha256_file(path)
    z = np.load(path, allow_pickle=False)
    keys = set(z.files)
    kind, split = classify(path)
    if kind == "unknown":  # infer from content
        kind = "ideal" if "prof_ref" in keys else "noisy"
    info.update(kind=kind, split=split, keys=sorted(keys))
    exp = EXPECTED_KEYS_IDEAL if kind == "ideal" else EXPECTED_KEYS_NOISY
    info["missing_keys"] = sorted(exp - keys); info["extra_keys"] = sorted(keys - exp)
    arrs = {}
    info["arrays"] = {}
    for k in z.files:
        a = z[k]; arrs[k] = a
        d = dict(shape=list(a.shape), dtype=str(a.dtype),
                 sha256=hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()[:16])
        if a.dtype.kind == "f":
            d["n_nan"] = int(np.isnan(a).sum()); d["n_inf"] = int(np.isinf(a).sum())
        if a.ndim <= 2 and a.dtype.kind in "fiu" and a.size:
            d["min"] = float(np.nanmin(a)); d["max"] = float(np.nanmax(a))
        info["arrays"][k] = d
    n = len(arrs["ids"]) if "ids" in arrs else None
    info["n_samples"] = n
    # consistent first dimension
    info["first_dim_consistent"] = all(a.shape[0] == n for a in arrs.values()) if n is not None else None
    # image checks
    for k in ("ref", "cur"):
        if k in arrs:
            im = arrs[k]
            ok = im.ndim == 3 and im.shape[1:] == (256, 256) and im.dtype == np.uint8
            info[f"{k}_shape_ok"] = bool(ok)
            flat = im.reshape(len(im), -1)
            std = flat.std(axis=1)
            info[f"{k}_n_constant_images"] = int((std == 0).sum())
            info[f"{k}_frac_saturated_255"] = float((flat == 255).mean())
            info[f"{k}_mean_range"] = [float(flat.mean(1).min()), float(flat.mean(1).max())]
    if "ids" in arrs:
        ids = arrs["ids"]
        info["n_duplicate_ids_within_file"] = int(len(ids) - len(np.unique(ids)))
    # per-image hashes, for overlap checks between files
    img_hash = None
    if "ref" in arrs and "cur" in arrs:
        img_hash = [hashlib.md5(arrs["ref"][i].tobytes() + arrs["cur"][i].tobytes()).hexdigest()
                    for i in range(len(arrs["ref"]))]
        info["n_duplicate_image_pairs_within_file"] = int(len(img_hash) - len(set(img_hash)))
        rh = [hashlib.md5(arrs["ref"][i].tobytes()).hexdigest() for i in range(len(arrs["ref"]))]
        ch = [hashlib.md5(arrs["cur"][i].tobytes()).hexdigest() for i in range(len(arrs["cur"]))]
        info["n_ref_equals_cur"] = int(sum(a == b for a, b in zip(rh, ch)))
    # physics consistency
    if {"dlambda_pm", "wavelength_nm", "dT_C", "fsr_pm"} <= keys:
        dT_calc = dT_from_dlambda(arrs["dlambda_pm"], arrs["wavelength_nm"].astype(float))
        info["max_abs_err_dT_from_dlambda_C"] = float(np.max(np.abs(dT_calc - arrs["dT_C"])))
        info["max_rel_err_fsr"] = float(np.max(np.abs(fsr_pm(arrs["wavelength_nm"]) / arrs["fsr_pm"] - 1)))
        r = arrs["dlambda_pm"] / arrs["fsr_pm"]
        info["dlambda_over_fsr_range"] = [float(r.min()), float(r.max())]
    meta = {k: arrs[k] for k in ("ids", *LABELS) if k in arrs}
    # keep a few sample images for plotting
    sample = {k: arrs[k][:0] for k in ()}
    return info, meta, img_hash, arrs if "ref" in arrs else None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default="audit_out")
    ap.add_argument("--labels", default=None, help="labels.csv (found automatically if omitted)")
    ap.add_argument("--extra", nargs="*", default=[], help="extra .npz files outside --data")
    args = ap.parse_args()
    root = os.path.abspath(args.data)
    out = os.path.abspath(args.out)
    if out.startswith(root + os.sep):
        sys.exit("Refusing to write inside the dataset folder; choose another --out")
    os.makedirs(out, exist_ok=True)

    files = sorted([os.path.join(dp, f) for dp, _, fs in os.walk(root) for f in fs if f.lower().endswith(".npz")])
    files += [os.path.abspath(p) for p in args.extra]
    log(f"Found {len(files)} .npz files")
    labels_path = args.labels or next((os.path.join(dp, f) for dp, _, fs in os.walk(root) for f in fs if f == "labels.csv"), None)

    infos, metas, hashes = [], {}, {}
    keep_imgs = {}   # (kind) -> {id: (ref, cur)} for a handful of ids
    vis_ids = None
    for p in files:
        log(f"\n== {os.path.relpath(p, root) if p.startswith(root) else p}")
        try:
            info, meta, ih, arrs = audit_file(p, root if p.startswith(root) else None)
        except (zipfile.BadZipFile, ValueError, OSError, EOFError) as e:
            log("  FAILED TO LOAD:", e); infos.append(dict(path=p, error=str(e))); continue
        infos.append(info); metas[info["path"]] = meta; hashes[info["path"]] = ih
        log(f"  kind={info['kind']} split={info['split']} N={info['n_samples']} size={info['size_bytes']/1e6:.1f} MB")
        log(f"  missing keys={info['missing_keys']} extra keys={info['extra_keys']}")
        for k, d in info["arrays"].items():
            log(f"    {k:16s} {str(tuple(d['shape'])):20s} {d['dtype']:8s}" + (f" NaN={d['n_nan']} Inf={d['n_inf']}" if "n_nan" in d else ""))
        # keep sample images (first 4 test-set ids found in both ideal and noisy)
        if arrs is not None:
            if vis_ids is None and info["split"] in ("test", "val", "unknown"):
                vis_ids = list(arrs["ids"][:4])
            idx = {int(v): i for i, v in enumerate(arrs["ids"])}
            store = keep_imgs.setdefault(info["path"], {})
            for v in (vis_ids or []):
                if int(v) in idx:
                    i = idx[int(v)]; store[int(v)] = (arrs["ref"][i].copy(), arrs["cur"][i].copy(),
                                                     float(arrs["wavelength_nm"][i]), float(arrs["focal_length_mm"][i]),
                                                     float(arrs["dlambda_pm"][i]), float(arrs["dT_C"][i]))
        del arrs

    # ---------- duplicate check between files ----------
    log("\n== Duplicate check between files")
    ok = [i for i in infos if "error" not in i]
    dup = []
    for a in range(len(ok)):
        for b in range(a + 1, len(ok)):
            A, B = ok[a], ok[b]
            same_file = A["sha256_file"] == B["sha256_file"]
            same_arrays = set(A["arrays"]) == set(B["arrays"]) and all(
                A["arrays"][k]["sha256"] == B["arrays"][k]["sha256"] for k in A["arrays"])
            ha, hb = hashes.get(A["path"]), hashes.get(B["path"])
            pair_overlap = len(set(ha) & set(hb)) if ha and hb else 0
            ida, idb = metas[A["path"]].get("ids"), metas[B["path"]].get("ids")
            id_overlap = len(np.intersect1d(ida, idb)) if ida is not None and idb is not None else 0
            if same_file or same_arrays or pair_overlap or id_overlap:
                rec = dict(a=A["path"], b=B["path"], identical_file_bytes=same_file, identical_arrays=same_arrays,
                           shared_ids=int(id_overlap), shared_identical_image_pairs=int(pair_overlap))
                dup.append(rec); log("  ", rec)

    # ---------- split overlap (ids) ----------
    log("\n== Split overlap by sample id (expected: ideal vs noisy share ids; train/val/test disjoint)")
    split_ids = defaultdict(set)
    for i in ok:
        if metas[i["path"]].get("ids") is not None:
            split_ids[(i["kind"], i["split"])].update(int(x) for x in metas[i["path"]]["ids"])
    overlap = {}
    for kind in ("ideal", "noisy"):
        for s1, s2 in (("train", "val"), ("train", "test"), ("val", "test")):
            o = len(split_ids[(kind, s1)] & split_ids[(kind, s2)])
            overlap[f"{kind}:{s1}&{s2}"] = o
            log(f"  {kind} {s1}∩{s2}: {o}")
    for s in ("train", "val", "test"):
        a, b = split_ids[("ideal", s)], split_ids[("noisy", s)]
        if a and b:
            log(f"  {s}: ideal ids == noisy ids? {a == b} (ideal {len(a)}, noisy {len(b)})")
    counts = {f"{k[0]}:{k[1]}": len(v) for k, v in split_ids.items()}
    log("  unique ids per (kind, split):", counts)

    # ---------- labels.csv ----------
    lab = None
    if labels_path:
        lab = pd.read_csv(labels_path)
        log(f"\n== labels.csv: {len(lab)} rows, splits {lab['split'].value_counts().to_dict()}")
        log(f"  NaN cells: {int(lab.isna().sum().sum())}")
        # agreement between csv and npz labels
        for i in ok:
            m = metas[i["path"]]
            if "ids" not in m: continue
            sub = lab.set_index("id").loc[m["ids"]]
            errs = {k: float(np.max(np.abs(sub[k].values - m[k].astype(float)) / (np.abs(sub[k].values) + 1e-12)))
                    for k in LABELS if k in m}
            split_ok = bool((sub["split"].values == i["split"]).all()) if i["split"] != "unknown" else None
            i["labels_csv_max_rel_err"] = errs; i["labels_csv_split_matches"] = split_ok
            log(f"  {i['path']}: split matches csv={split_ok}, max rel err vs csv={max(errs.values()):.2e}")
            if i["split"] == "unknown":
                vc = sub["split"].value_counts().to_dict(); log(f"    csv says this file holds splits {vc}"); i["csv_split"] = vc
        # outliers (robust z > 6) and range checks
        log("\n== Outliers (|robust z| > 6) and physical ranges")
        out_rep = {}
        for c in ["wavelength_nm", "focal_length_mm", "dlambda_pm", "dT_C", "fsr_pm", "dlambda_over_fsr",
                  "rings_across_field", "edge_fringe_period_px", "resolved_radius_frac"]:
            v = lab[c].values; med = np.median(v); mad = np.median(np.abs(v - med)) * 1.4826 + 1e-12
            nout = int((np.abs(v - med) / mad > 6).sum())
            out_rep[c] = dict(min=float(v.min()), max=float(v.max()), median=float(med), n_robust_outliers=nout)
            log(f"  {c:24s} min={v.min():10.4g} max={v.max():10.4g} median={med:10.4g} outliers={nout}")
        dT_calc = dT_from_dlambda(lab["dlambda_pm"].values, lab["wavelength_nm"].values)
        log(f"  max |dT(csv) - dT(dlambda) physics| = {np.max(np.abs(dT_calc - lab['dT_C'].values)):.2e} C")
        log(f"  fraction edge_fringe_period_px < 2: {(lab['edge_fringe_period_px'] < 2).mean():.3f}")
        log(f"  focal lengths used: {lab['focal_length_mm'].nunique()} distinct")

        plot_labels(lab, out)
    plot_pairs(keep_imgs, out)

    summary = dict(files=infos, duplicates=dup, split_overlap=overlap, ids_per_kind_split=counts,
                   labels_csv=labels_path, outliers=out_rep if lab is not None else None)
    json.dump(summary, open(os.path.join(out, "audit_summary.json"), "w"), indent=1, default=str)
    pd.DataFrame([{k: v for k, v in i.items() if k not in ("arrays", "keys")} for i in infos]).to_csv(
        os.path.join(out, "files.csv"), index=False)
    open(os.path.join(out, "audit_log.txt"), "w", encoding="utf-8").write("\n".join(LOG))
    log(f"\nWrote results to {out}")

def plot_labels(lab, out):
    cols = [("dlambda_pm", "Δλ (pm), target"), ("dT_C", "ΔT (°C)"), ("dlambda_over_fsr", "Δλ / FSR"),
            ("fsr_pm", "FSR (pm)"), ("wavelength_nm", "Wavelength λ (nm)"), ("focal_length_mm", "Focal length f (mm)"),
            ("rings_across_field", "Rings across field"), ("edge_fringe_period_px", "Edge fringe period (px)"),
            ("resolved_radius_frac", "Resolved radius fraction")]
    colors = {"train": "#4C72B0", "val": "#DD8452", "test": "#55A868"}
    fig, axs = plt.subplots(3, 3, figsize=(15, 11))
    for ax, (c, t) in zip(axs.flat, cols):
        v = lab[c]
        bins = np.unique(v) if c == "focal_length_mm" else 50
        if c == "edge_fringe_period_px":
            bins = np.logspace(np.log10(v.min()), np.log10(v.max()), 50); ax.set_xscale("log")
            ax.axvline(2, color="k", ls="--", lw=1)
        if c == "rings_across_field":
            bins = np.logspace(np.log10(v.min()), np.log10(v.max()), 50); ax.set_xscale("log")
        if c == "focal_length_mm":
            fl = np.sort(v.unique()); w = 0.27
            for k, s in enumerate(("train", "val", "test")):
                vc = lab.loc[lab.split == s, c].value_counts().reindex(fl, fill_value=0)
                ax.bar(np.arange(len(fl)) + (k - 1) * w, vc.values / vc.values.sum(), width=w, color=colors[s], label=s)
            ax.set_xticks(np.arange(len(fl))[::4]); ax.set_xticklabels([f"{x:g}" for x in fl[::4]], fontsize=7)
            ax.set_title(t + " (38 lenses, share per split)"); ax.grid(alpha=.3); continue
        else:
            for s in ("train", "val", "test"):
                ax.hist(lab.loc[lab.split == s, c], bins=bins, density=True, histtype="step", lw=1.5, color=colors[s], label=s)
        ax.set_title(t); ax.grid(alpha=.3)
    axs[0, 0].legend()
    fig.suptitle("Label and setting distributions by split (density)"); fig.tight_layout()
    fig.savefig(os.path.join(out, "label_distributions.png"), dpi=110); plt.close(fig)

    fig, axs = plt.subplots(1, 3, figsize=(16, 4.6))
    sc = axs[0].scatter(lab.wavelength_nm, lab.dT_C, c=lab.dlambda_over_fsr, s=3, cmap="coolwarm")
    axs[0].plot(lab.wavelength_nm, lab.window_Tmin_C - 25, "k.", ms=.5); axs[0].plot(lab.wavelength_nm, lab.window_Tmax_C - 25, "k.", ms=.5)
    axs[0].set_xlabel("λ (nm)"); axs[0].set_ylabel("ΔT (°C)"); axs[0].set_title("ΔT vs λ (black: one-FSR window)")
    plt.colorbar(sc, ax=axs[0], label="Δλ/FSR")
    axs[1].scatter(lab.wavelength_nm, lab.fsr_pm, s=2, label="FSR"); axs[1].scatter(lab.wavelength_nm, lab.sensitivity_pm_per_C, s=2, label="sensitivity pm/°C")
    axs[1].set_yscale("log"); axs[1].set_xlabel("λ (nm)"); axs[1].legend(); axs[1].set_title("FSR and sensitivity vs λ")
    sc = axs[2].scatter(lab.focal_length_mm, lab.rings_across_field, c=lab.wavelength_nm, s=3, cmap="viridis")
    axs[2].set_yscale("log"); axs[2].set_xlabel("f (mm)"); axs[2].set_ylabel("rings across field"); axs[2].set_title("Ring count vs f, coloured by λ")
    plt.colorbar(sc, ax=axs[2], label="λ (nm)")
    for a in axs: a.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(out, "label_relationships.png"), dpi=110); plt.close(fig)

    nz = [c for c in lab.columns if c.startswith("noise_")]
    if nz:
        fig, axs = plt.subplots(2, math.ceil(len(nz) / 2), figsize=(18, 6.5))
        for ax, c in zip(axs.flat, nz):
            ax.hist(lab[c], bins=50, color="#8172B3"); ax.set_title(c, fontsize=9); ax.grid(alpha=.3)
        fig.suptitle("Noise parameters (labels.csv, apply to the noisy files)"); fig.tight_layout()
        fig.savefig(os.path.join(out, "noise_parameters.png"), dpi=100); plt.close(fig)

def plot_pairs(keep, out):
    # rows: sample id; columns: for each file holding that id, ref / cur / cur-ref
    srcs = [k for k, v in keep.items() if v]
    ids = sorted({i for v in keep.values() for i in v})
    if not ids: return
    # prefer one ideal and one noisy source holding the same ids
    ideal = next((s for s in srcs if "ideal" in s.lower()), None)
    noisy = next((s for s in srcs if "noisy" in s.lower()), None)
    use = [s for s in (ideal, noisy) if s] or srcs[:1]
    ncol = 3 * len(use)
    fig, axs = plt.subplots(len(ids), ncol, figsize=(3 * ncol, 3.1 * len(ids)), squeeze=False)
    for r, i in enumerate(ids):
        for j, s in enumerate(use):
            if i not in keep[s]:
                for c in range(3): axs[r, 3 * j + c].axis("off")
                continue
            ref, cur, lam, f, dl, dT = keep[s][i]
            tag = "noisy" if "noisy" in s.lower() else "ideal"
            for c, (img, name) in enumerate(((ref, "ref"), (cur, "cur"), (cur.astype(float) - ref.astype(float), "cur − ref"))):
                ax = axs[r, 3 * j + c]
                if c < 2:
                    lo, hi = np.percentile(img, [1, 99]); ax.imshow(img, cmap="gray", vmin=lo, vmax=hi + 1e-6)
                else:
                    m = np.percentile(np.abs(img), 99) + 1e-6; ax.imshow(img, cmap="seismic", vmin=-m, vmax=m)
                ax.set_title(f"{tag} {name}" + (f"\nid {i}: λ={lam:.0f}nm f={f:.0f}mm" if c == 0 else
                             f"\nΔλ={dl:.1f}pm ΔT={dT:+.2f}°C" if c == 1 else ""), fontsize=8)
                ax.axis("off")
    fig.suptitle("Sample pairs (contrast stretched 1–99 percentile)"); fig.tight_layout()
    fig.savefig(os.path.join(out, "sample_pairs.png"), dpi=100); plt.close(fig)

if __name__ == "__main__":
    main()
