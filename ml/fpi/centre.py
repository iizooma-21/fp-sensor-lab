"""Ring-centre estimation and radial profiles (torch, batched).

Pixel convention: pixel (row i, col j) has its centre at x = j + 0.5 - 128, y = i + 0.5 - 128,
in pixels from the frame centre, x to the right and y downwards. This matches generate_dataset.py
(noise_center_dx_mm / PIX_MM = x offset, noise_center_dy_mm / PIX_MM = y offset).
"""
import math
import numpy as np
import torch
import torch.nn.functional as F

IMG = 256
FIELD_R_PX = 128.0                 # 12.5 mm diaphragm inscribed in the frame
PIX_MM = 25.0 / IMG                # 0.0977 mm per pixel

_c = (torch.arange(IMG, dtype=torch.float32) + 0.5) - IMG / 2
_Y, _X = torch.meshgrid(_c, _c, indexing="ij")
_R = torch.hypot(_X, _Y)


def field_mask(radius_px=126.5):
    """Boolean (256, 256) mask of the field circle. 126.5 px keeps clear of the anti-aliased rim."""
    return _R <= radius_px


def _taper(r0=60.0, r1=110.0):
    w = ((r1 - _R) / (r1 - r0)).clamp(0, 1)
    return 0.5 - 0.5 * torch.cos(math.pi * w)


_MASK = field_mask(127.0).float()
_TAPER = _taper()


@torch.no_grad()
def estimate_centre(img, max_offset_px=7.0):
    """Ring centre of each image from its point symmetry.

    Concentric rings are symmetric under a 180-degree rotation about their centre c. The
    cross-correlation of the image with its own 180-degree rotation about the frame centre
    peaks at a shift of 2c, found with an FFT and refined to sub-pixel with a parabola.
    The field is normalised and tapered (cosine from r = 60 to 110 px) so the fixed, frame-
    centred diaphragm edge does not pull the answer towards zero.

    img: (B, 256, 256) or (256, 256), any dtype.  Returns (B, 2) float32 [x, y] offsets in px.
    Accuracy on val_noisy (true offsets up to +/-3.8 px): median 0.03 px, 95th pct 0.5 px;
    images with fewer than 2 rings are the weakest (median 0.5 px).
    """
    squeeze = img.dim() == 2
    x = img.reshape(-1, IMG, IMG).float()
    m = _MASK
    n = m.sum()
    mu = (x * m).sum((-2, -1), keepdim=True) / n
    sd = ((((x - mu) * m) ** 2).sum((-2, -1), keepdim=True) / n).sqrt().clamp_min(1e-6)
    x = (x - mu) / sd * m * _TAPER
    x = x - (x.sum((-2, -1), keepdim=True) / _TAPER.sum()) * _TAPER
    S = 2 * IMG
    Fx = torch.fft.rfft2(x, s=(S, S))
    Fr = torch.fft.rfft2(torch.flip(x, (-2, -1)), s=(S, S))
    cc = torch.fft.fftshift(torch.fft.irfft2(Fx * Fr.conj(), s=(S, S)), dim=(-2, -1))
    k = int(math.ceil(2 * max_offset_px))
    win = cc[..., IMG - k:IMG + k + 1, IMG - k:IMG + k + 1]
    B, W = win.shape[0], win.shape[-1]
    idx = win.reshape(B, -1).argmax(1)
    iy = (idx // W).clamp(1, W - 2)
    ix = (idx % W).clamp(1, W - 2)
    b = torch.arange(B)
    c0 = win[b, iy, ix]

    def vertex(a, mid, c):
        d = a - 2 * mid + c
        return torch.where(d.abs() > 1e-12, 0.5 * (a - c) / d, torch.zeros_like(d)).clamp(-1, 1)

    dy = vertex(win[b, iy - 1, ix], c0, win[b, iy + 1, ix])
    dx = vertex(win[b, iy, ix - 1], c0, win[b, iy, ix + 1])
    out = torch.stack([(ix.float() + dx - k) / 2, (iy.float() + dy - k) / 2], dim=1)
    return out[0] if squeeze else out


def radial_profile(img, centre=None, n_r=1024, n_theta=128, r_max_px=FIELD_R_PX - 2.0):
    """Azimuthally averaged intensity from the ring centre outwards.

    img: (B, C, 256, 256) float (e.g. normalised ref/cur), centre: (B, 2) px offsets [x, y]
    shared by all channels, or (B, C, 2) one per channel, or None for the frame centre.
    Samples n_r radii from 0 to r_max_px along n_theta angles with bilinear interpolation.
    Returns (B, C, n_r). r_max_px stays 2 px inside the field so no sample touches the rim
    when the centre is off by up to ~2 px; use a smaller r_max for larger offsets.
    """
    B, C = img.shape[:2]
    if centre is None:
        centre = torch.zeros(B, 2, dtype=img.dtype, device=img.device)
    if centre.dim() == 2:
        centre = centre[:, None, :].expand(B, C, 2)
    r = torch.linspace(0, r_max_px, n_r, device=img.device, dtype=img.dtype)
    th = torch.arange(n_theta, device=img.device, dtype=img.dtype) * (2 * math.pi / n_theta)
    px = r[None, :] * torch.cos(th)[:, None]                       # (T, R) in px
    py = r[None, :] * torch.sin(th)[:, None]
    gx = (px[None, None] + centre[..., 0, None, None]) / (IMG / 2)  # (B, C, T, R), align_corners=False
    gy = (py[None, None] + centre[..., 1, None, None]) / (IMG / 2)
    grid = torch.stack([gx, gy], -1).reshape(B * C, n_theta, n_r, 2)
    s = F.grid_sample(img.reshape(B * C, 1, IMG, IMG), grid, mode="bilinear", align_corners=False)
    return s.reshape(B, C, n_theta, n_r).mean(2)
