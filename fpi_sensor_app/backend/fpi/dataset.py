"""PyTorch dataset and loaders for the FPI fringe dataset.

Each item:
    x       (2, 256, 256) float32   ref and cur, each normalised (v - mean) / std inside the field circle, 0 outside
    s       (2,)          float32   wavelength and focal length scaled to [-1, 1] over the design ranges
    y       ()            float32   target dlambda / FSR, in [-0.48, 0.48]
    centre  (2, 2)        float32   estimated ring centre [x, y] in px for ref and cur (zeros for ideal)
    plus    dlambda_pm, fsr_pm, dT_C, wavelength_nm, focal_length_mm, id   for metrics

Only the seven unique files are used; the *_1 folders are byte-identical copies and are skipped.
"""
import os
import time
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader

from .centre import IMG, field_mask, estimate_centre

LAMBDA_RANGE_NM = (375.0, 1550.0)
FOCAL_RANGE_MM = (100.0, 501.8)
META_KEYS = ("ids", "wavelength_nm", "focal_length_mm", "dlambda_pm", "dT_C", "fsr_pm")

FILES = {
    ("ideal", "train"): ["FPI_Fringe_Dataset_part1_code_labels_ideal/fpi_dataset/data/train_ideal.npz"],
    ("ideal", "val"): ["FPI_Fringe_Dataset_part1_code_labels_ideal/fpi_dataset/data/val_ideal.npz"],
    ("ideal", "test"): ["FPI_Fringe_Dataset_part1_code_labels_ideal/fpi_dataset/data/test_ideal.npz"],
    ("noisy", "train"): ["FPI_Fringe_Dataset_part3_noisy_train_a/fpi_dataset/data/train_noisy_part1.npz",
                         "FPI_Fringe_Dataset_part4_noisy_train_b/fpi_dataset/data/train_noisy_part2.npz"],
    ("noisy", "val"): ["FPI_Fringe_Dataset_part2_noisy_val_test/fpi_dataset/data/val_noisy.npz"],
    ("noisy", "test"): ["FPI_Fringe_Dataset_part2_noisy_val_test/fpi_dataset/data/test_noisy.npz"],
}


def scale_scalars(wavelength_nm, focal_length_mm):
    """Map lambda and f linearly to [-1, 1] over the sensor's design ranges (fixed, not data stats,
    so the API can apply the same scaling to any request)."""
    lam = np.asarray(wavelength_nm, np.float32)
    f = np.asarray(focal_length_mm, np.float32)
    l0, l1 = LAMBDA_RANGE_NM
    f0, f1 = FOCAL_RANGE_MM
    return np.stack([2 * (lam - l0) / (l1 - l0) - 1, 2 * (f - f0) / (f1 - f0) - 1], -1).astype(np.float32)


_MASK = field_mask()
_NMASK = _MASK.sum()


def normalize_field(img):
    """(..., 256, 256) uint8/float -> float32, (v - mean) / std over the field circle, 0 outside."""
    x = img.float()
    m = _MASK.to(x.device)
    xm = x * m
    mu = xm.sum((-2, -1), keepdim=True) / _NMASK
    var = (((x - mu) * m) ** 2).sum((-2, -1), keepdim=True) / _NMASK
    return (x - mu) / var.sqrt().clamp_min(1e-6) * m


def load_split(root, kind, split, cache_dir=None, verbose=True):
    """Load (and concatenate) the npz files of one split. Returns dict of numpy arrays.

    With cache_dir, images are written once as uncompressed .npy and memory-mapped afterwards:
    restarts take about a second and RAM use stays low. Nothing is ever written under root.
    """
    files = [os.path.join(root, p) for p in FILES[(kind, split)]]
    if cache_dir:
        cdir = os.path.join(cache_dir, f"{kind}_{split}")
        done = os.path.join(cdir, "_complete")
        if os.path.exists(done):
            return {k: np.load(os.path.join(cdir, k + ".npy"), mmap_mode="r" if k in ("ref", "cur") else None)
                    for k in ("ref", "cur", *META_KEYS)}
    t = time.time()
    parts = [np.load(f) for f in files]
    d = {k: np.concatenate([p[k] for p in parts]) for k in ("ref", "cur", *META_KEYS)}
    if verbose:
        print(f"loaded {kind}/{split}: {len(d['ids'])} samples in {time.time() - t:.1f}s")
    if cache_dir:
        os.makedirs(cdir, exist_ok=True)
        for k, v in d.items():
            np.save(os.path.join(cdir, k + ".npy"), v)
        open(done, "w").close()
    return d


def compute_centres(ref, cur, batch=256, cache_path=None):
    """Estimated ring centres, (N, 2, 2) float32 [ref/cur][x, y] in px, cached to .npy if asked."""
    if cache_path and os.path.exists(cache_path):
        return np.load(cache_path)
    out = np.zeros((len(ref), 2, 2), np.float32)
    for i in range(0, len(ref), batch):
        out[i:i + batch, 0] = estimate_centre(torch.from_numpy(np.asarray(ref[i:i + batch]))).numpy()
        out[i:i + batch, 1] = estimate_centre(torch.from_numpy(np.asarray(cur[i:i + batch]))).numpy()
    if cache_path:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        np.save(cache_path, out)
    return out


def _augment(ref, cur, centre, rng):
    """Random rot90 / flip applied identically to ref and cur. Rings stay concentric and the fixed
    diaphragm is symmetric, so labels do not change; the centre offsets are transformed to match."""
    k = int(rng.integers(4))
    flip = bool(rng.integers(2))
    c = centre.copy()
    if flip:                                   # mirror columns: x -> -x
        ref, cur = ref[:, ::-1], cur[:, ::-1]
        c[:, 0] = -c[:, 0]
    for _ in range(k):                         # np.rot90 (counter-clockwise on screen): (x, y) -> (y, -x)
        ref, cur = np.rot90(ref), np.rot90(cur)
        c = np.stack([c[:, 1], -c[:, 0]], 1)
    return np.ascontiguousarray(ref), np.ascontiguousarray(cur), c


class FPIDataset(Dataset):
    def __init__(self, root, kind="ideal", split="train", cache_dir=None, centres="auto",
                 augment=False, seed=0, data=None):
        """
        root      : the Dataset folder (holding the FPI_Fringe_Dataset_part* folders)
        kind      : "ideal" or "noisy"
        split     : "train", "val" or "test"
        cache_dir : optional folder for uncompressed .npy copies and centre estimates
        centres   : "auto" (estimate for noisy, zeros for ideal), "estimate", or "zero"
        augment   : random rot90/flip of each pair (training only)
        """
        self.kind, self.split, self.augment = kind, split, augment
        d = data if data is not None else load_split(root, kind, split, cache_dir)
        self.ref, self.cur = d["ref"], d["cur"]
        self.ids = d["ids"].astype(np.int64)
        self.lam = d["wavelength_nm"].astype(np.float32)
        self.f = d["focal_length_mm"].astype(np.float32)
        self.dl = d["dlambda_pm"].astype(np.float32)
        self.fsr = d["fsr_pm"].astype(np.float32)
        self.dT = d["dT_C"].astype(np.float32)
        self.y = (self.dl / self.fsr).astype(np.float32)
        self.s = scale_scalars(self.lam, self.f)
        if centres == "auto":
            centres = "estimate" if kind == "noisy" else "zero"
        if centres == "estimate":
            cp = os.path.join(cache_dir, f"{kind}_{split}", "centres.npy") if cache_dir else None
            t = time.time()
            self.centre = compute_centres(self.ref, self.cur, cache_path=cp)
            print(f"centres {kind}/{split}: {time.time() - t:.1f}s")
        else:
            self.centre = np.zeros((len(self.ids), 2, 2), np.float32)
        self._rng = np.random.default_rng(seed)

    def __len__(self):
        return len(self.ids)

    def __getitem__(self, i):
        ref, cur, c = np.asarray(self.ref[i]), np.asarray(self.cur[i]), self.centre[i]
        if self.augment:
            ref, cur, c = _augment(ref, cur, c, self._rng)
        x = normalize_field(torch.from_numpy(np.stack([ref, cur])))
        return dict(x=x, s=torch.from_numpy(self.s[i]), y=torch.tensor(self.y[i]),
                    centre=torch.from_numpy(np.ascontiguousarray(c, np.float32)),
                    dlambda_pm=torch.tensor(self.dl[i]), fsr_pm=torch.tensor(self.fsr[i]),
                    dT_C=torch.tensor(self.dT[i]), wavelength_nm=torch.tensor(self.lam[i]),
                    focal_length_mm=torch.tensor(self.f[i]), id=torch.tensor(self.ids[i]))


def _worker_init(wid):
    info = torch.utils.data.get_worker_info()
    info.dataset._rng = np.random.default_rng(info.seed % 2 ** 32)


def make_loaders(root, kind="ideal", batch_size=32, num_workers=0, cache_dir=None, augment_train=True,
                 splits=("train", "val", "test"), seed=0):
    """DataLoaders for one kind ("ideal" for stage 1, "noisy" for stage 2). Train is shuffled."""
    out = {}
    for s in splits:
        ds = FPIDataset(root, kind, s, cache_dir=cache_dir, augment=augment_train and s == "train", seed=seed)
        g = torch.Generator().manual_seed(seed)
        out[s] = DataLoader(ds, batch_size=batch_size, shuffle=(s == "train"), num_workers=num_workers,
                            drop_last=(s == "train"), generator=g, worker_init_fn=_worker_init if num_workers else None,
                            persistent_workers=num_workers > 0)
    return out
