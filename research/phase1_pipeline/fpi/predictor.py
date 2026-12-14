"""End-to-end inference: images + lambda + f -> physical result.

    p = Predictor("runs/model_b/stage2_noisy_best.pt")                 # two-image model
    r = p.predict(cur, wavelength_nm=1064, focal_length_mm=200, ref=ref)
    s = Predictor("runs/model_b/stage3_single_perchan_best.pt")        # single-image model
    r = s.predict(cur, wavelength_nm=1064, focal_length_mm=200)        # reference rendered on the fly

Steps: ring-centre estimate -> field normalisation -> radial profiles + beam-trend removal -> Model B
-> postprocess(). Images: 256 x 256 grayscale (uint8 or float), same geometry as the dataset.
"""
import numpy as np
import torch

from .centre import estimate_centre
from .dataset import normalize_field, scale_scalars
from .models import ProfileNet, ProfileFrontend
from .postprocess import postprocess
from .render import render_reference


class Predictor:
    def __init__(self, checkpoint, threads=None):
        if threads:
            torch.set_num_threads(threads)
        ck = torch.load(checkpoint, map_location="cpu")
        self.meta = {k: ck.get(k) for k in ("stage", "epoch", "val")}
        stage = str(self.meta["stage"] or "")
        self.single_image = stage.startswith("stage3_single")       # trained on rendered (ideal) references
        self.model = ProfileNet(frontend=ProfileFrontend(shared_trend="perchan" not in stage))
        self.model.load_state_dict(ck["model"])
        self.model.eval()

    @torch.no_grad()
    def predict_y(self, refs, curs, lams, fs, ref_is_rendered=None, batch=256):
        """refs may be None: references are then rendered from (lambda, f)."""
        lams = np.atleast_1d(np.asarray(lams, np.float64)); fs = np.atleast_1d(np.asarray(fs, np.float64))
        curs = np.asarray(curs)
        if refs is None:
            refs = np.stack([render_reference(l, f) for l, f in zip(lams, fs)])
            ref_is_rendered = True
        refs = np.asarray(refs)
        out = []
        for i in range(0, len(curs), batch):
            r = torch.from_numpy(np.array(refs[i:i + batch], np.float32))
            c = torch.from_numpy(np.array(curs[i:i + batch], np.float32))
            cen_r = torch.zeros(len(r), 2) if ref_is_rendered else estimate_centre(r)
            cen = torch.stack([cen_r, estimate_centre(c)], 1)
            x = normalize_field(torch.stack([r, c], 1))
            s = torch.from_numpy(scale_scalars(lams[i:i + batch], fs[i:i + batch]))
            out.append(self.model.forward_images(x, s, cen))
        return torch.cat(out).numpy()

    def predict_batch(self, curs, lams, fs, refs=None):
        return postprocess(self.predict_y(refs, curs, lams, fs), lams, fs)

    def predict(self, cur, wavelength_nm, focal_length_mm, ref=None):
        refs = None if ref is None else np.asarray(ref)[None]
        r = self.predict_batch(np.asarray(cur)[None], [wavelength_nm], [focal_length_mm], refs)
        return {k: (bool(v[0]) if v.dtype == bool else float(v[0])) for k, v in r.items()}
