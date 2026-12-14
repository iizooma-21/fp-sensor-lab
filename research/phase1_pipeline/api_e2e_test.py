#!/usr/bin/env python3
"""End-to-end test through the HTTP API: posts held-out val/test images as PNG files, exactly as a
website would, and compares the returned dT with the true labels.

python api_e2e_test.py --data "<Dataset>" --url http://localhost:8000 [--n 1500] [--out api_test_out]
"""
import argparse, io, json, os, sys, time
import numpy as np, requests
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fpi import load_split


def png(a):
    b = io.BytesIO(); Image.fromarray(np.asarray(a)).save(b, format="PNG"); return b.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--n", type=int, default=1500); ap.add_argument("--out", default="api_test_out")
    ap.add_argument("--cache", default=None)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    s = requests.Session()
    log = open(os.path.join(a.out, "api_e2e_log.txt"), "w")
    def say(x): print(x, flush=True); log.write(x + "\n"); log.flush()
    say("health: " + json.dumps(s.get(a.url + "/health").json()))
    # error handling
    bad = s.post(a.url + "/predict", files={"image": ("x.png", png(np.zeros((256, 256), np.uint8)))},
                 data={"wavelength_nm": 2000, "focal_length_mm": 200})
    say(f"out-of-range wavelength -> HTTP {bad.status_code}: {bad.json()['detail']}")
    bad = s.post(a.url + "/predict", files={"image": ("x.txt", b"not an image")}, data={"wavelength_nm": 800, "focal_length_mm": 200})
    say(f"garbage upload -> HTTP {bad.status_code}: {bad.json()['detail']}")
    pre = s.options(a.url + "/predict", headers={"Origin": "https://example-site.com", "Access-Control-Request-Method": "POST"})
    say(f"CORS preflight from https://example-site.com -> HTTP {pre.status_code}, allow-origin: {pre.headers.get('access-control-allow-origin')}")
    results = {}
    for split in ("val", "test"):
        d = load_split(a.data, "noisy", split, a.cache, verbose=False)
        n = min(a.n, len(d["ids"]))
        for mode in ("two_image", "single_image"):
            dT, lc, ms, wall = [], [], [], time.time()
            for i in range(n):
                files = {"image": ("cur.png", png(d["cur"][i]), "image/png")}
                if mode == "two_image":
                    files["reference"] = ("ref.png", png(d["ref"][i]), "image/png")
                r = s.post(a.url + "/predict", files=files,
                           data={"wavelength_nm": float(d["wavelength_nm"][i]), "focal_length_mm": float(d["focal_length_mm"][i])})
                r.raise_for_status(); j = r.json()
                assert j["mode"] == mode
                dT.append(j["dT_C"]); lc.append(j["low_confidence"]); ms.append(j["elapsed_ms"])
            dT, lc = np.array(dT), np.array(lc)
            ae = np.abs(dT - d["dT_C"][:n])
            res = dict(n=n, mae=float(ae.mean()), p95=float(np.percentile(ae, 95)), max=float(ae.max()),
                       flagged_pct=float(lc.mean() * 100), mae_confident=float(ae[~lc].mean()), max_confident=float(ae[~lc].max()),
                       err_over_1C=int((ae > 1).sum()), err_over_1C_flagged=int(((ae > 1) & lc).sum()),
                       server_ms_median=float(np.median(ms)), round_trip_ms=(time.time() - wall) / n * 1e3)
            results[f"noisy_{split}_{mode}"] = res
            say(f"noisy {split:4s} {mode:12s} n={n}: MAE {res['mae']:.3f} C, p95 {res['p95']:.3f}, max {res['max']:.2f} | "
                f"flagged {res['flagged_pct']:.1f}% (catches {res['err_over_1C_flagged']}/{res['err_over_1C']} errors >1 C) | "
                f"confident MAE {res['mae_confident']:.3f}, max {res['max_confident']:.2f} | server {res['server_ms_median']:.1f} ms, "
                f"round trip {res['round_trip_ms']:.1f} ms")
    json.dump(results, open(os.path.join(a.out, "api_e2e_results.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
