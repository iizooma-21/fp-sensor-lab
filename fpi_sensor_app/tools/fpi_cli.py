#!/usr/bin/env python3
"""Measure dT from a fringe image, locally or through the API.

  python tools/fpi_cli.py samples/test_id102_cur.png --wavelength 1064 --focal 200                # local model
  python tools/fpi_cli.py cur.png --reference ref.png --wavelength 1064 --focal 200                # two-image mode
  python tools/fpi_cli.py cur.png --wavelength 1064 --focal 200 --url http://localhost:8000        # via the API
"""
import argparse, json, os, sys


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image"); ap.add_argument("--reference", default=None)
    ap.add_argument("--wavelength", type=float, required=True, help="nm, 375-1550")
    ap.add_argument("--focal", type=float, required=True, help="mm, 100-501.8")
    ap.add_argument("--url", default=None, help="API base URL; omit to run the model locally")
    ap.add_argument("--json", action="store_true", help="print the full JSON result")
    a = ap.parse_args()
    if a.url:
        import urllib.request, uuid
        boundary = uuid.uuid4().hex
        parts = []
        def field(name, value):
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
        def file(name, path):
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{os.path.basename(path)}"\r\n'
                         f'Content-Type: application/octet-stream\r\n\r\n'.encode() + open(path, "rb").read() + b"\r\n")
        file("image", a.image)
        if a.reference: file("reference", a.reference)
        field("wavelength_nm", a.wavelength); field("focal_length_mm", a.focal)
        body = b"".join(parts) + f"--{boundary}--\r\n".encode()
        req = urllib.request.Request(a.url.rstrip("/") + "/api/predict", data=body, method="POST",
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        try:
            r = json.load(urllib.request.urlopen(req))
        except urllib.error.HTTPError as e:
            sys.exit(f"API error {e.code}: {e.read().decode()}")
    else:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))
        os.environ.setdefault("FPI_THREADS", "2")
        from api.app import decode_image, check_ranges, MODELS
        from fastapi import HTTPException
        try:
            check_ranges(a.wavelength, a.focal)
            w = []
            cur = decode_image(open(a.image, "rb").read(), "image", w)
            ref = decode_image(open(a.reference, "rb").read(), "reference", w) if a.reference else None
        except HTTPException as e:
            sys.exit(f"error: {e.detail}")
        mode = "two_image" if ref is not None else "single_image"
        r = MODELS[mode].predict(cur, wavelength_nm=a.wavelength, focal_length_mm=a.focal, ref=ref)
        r.update(mode=mode, warnings=w)
    if a.json:
        print(json.dumps(r, indent=1)); return
    print(f"dT = {r['dT_C']:+.3f} C   T = {r['T_C']:.3f} C   dlambda = {r['dlambda_pm']:+.3f} pm   FSR = {r['fsr_pm']:.2f} pm   ({r['mode']})")
    print(f"window {r['window_Tmin_C']:.1f}..{r['window_Tmax_C']:.1f} C, rings {r['rings_across_field']:.1f}, "
          f"confidence {'LOW' if r['low_confidence'] else 'normal'}")
    for w in r.get("warnings", []):
        print("warning:", w)


if __name__ == "__main__":
    main()
