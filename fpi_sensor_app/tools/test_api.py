#!/usr/bin/env python3
"""Quick check of a running server: health, then every example in samples/ in both modes.

python tools/test_api.py                      (server on http://localhost:8000)
python tools/test_api.py --url http://host:9000
"""
import argparse, json, os, urllib.error, urllib.request, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def post(url, files, fields):
    b = uuid.uuid4().hex
    body = b"".join([f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{os.path.basename(p)}"\r\n'
                     f'Content-Type: image/png\r\n\r\n'.encode() + open(p, "rb").read() + b"\r\n" for k, p in files.items()]
                    + [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()]
                    + [f"--{b}--\r\n".encode()])
    req = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(req))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--url", default="http://localhost:8000")
    url = ap.parse_args().url.rstrip("/")
    try:
        print("health:", json.load(urllib.request.urlopen(url + "/api/health")))
    except (urllib.error.URLError, OSError) as e:
        raise SystemExit(f"Cannot reach {url}: {e}. Start the server first (run.bat / ./run.sh).")
    samples = json.load(open(os.path.join(ROOT, "samples", "samples.json")))
    print(f"{'example':>8} {'lambda':>7} {'f':>6} {'true dT':>8} {'single':>8} {'two-img':>8}  confidence")
    worst = 0
    for s in samples:
        cur = os.path.join(ROOT, "samples", s["current"]); ref = os.path.join(ROOT, "samples", s["reference"])
        f = {"wavelength_nm": s["wavelength_nm"], "focal_length_mm": s["focal_length_mm"]}
        r1 = post(url + "/api/predict", {"image": cur}, f)
        r2 = post(url + "/api/predict", {"image": cur, "reference": ref}, f)
        if not r1["low_confidence"]:
            worst = max(worst, abs(r1["dT_C"] - s["true_dT_C"]), abs(r2["dT_C"] - s["true_dT_C"]))
        print(f"{s['id']:>8} {s['wavelength_nm']:7.1f} {s['focal_length_mm']:6.1f} {s['true_dT_C']:+8.3f} {r1['dT_C']:+8.3f} "
              f"{r2['dT_C']:+8.3f}  {'LOW' if r1['low_confidence'] else 'normal'}")
    print(f"largest error on normal-confidence examples: {worst:.3f} degC -> {'OK' if worst < 0.5 else 'CHECK'}")


if __name__ == "__main__":
    main()
