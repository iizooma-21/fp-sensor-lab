"""Phase 2 candidate models. Both predict y = dlambda / FSR (a scalar in about [-0.5, 0.5]).

Model A  ResNet18Lite   2-channel image (ref, cur) + a ring-centred radius channel -> ResNet-18 layout
                        at reduced width -> 4x4 pooled features, fused with (lambda, f) after the encoder.
Model B  ProfileNet     (primary) ref/cur radial profiles (2, 1024) about the estimated ring centre, beam
                        trend removed -> residual 1D CNN, fused with (lambda, f) after the encoder.

Inputs follow fpi.dataset: x (B, 2, 256, 256) normalised, s (B, 2) scaled lambda/f, centre (B, 2, 2) px.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

from .centre import IMG, radial_profile


def n_params(m):
    return sum(p.numel() for p in m.parameters() if p.requires_grad)


class ScalarEmbed(nn.Module):
    def __init__(self, d=64):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(2, d), nn.GELU(), nn.Linear(d, d), nn.GELU())

    def forward(self, s):
        return self.net(s)


class Head(nn.Module):
    """Fuse encoder features with the scalar embedding, regress y."""
    def __init__(self, d_feat, d_scalar=64, d_hidden=256, p_drop=0.1):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d_feat + d_scalar, d_hidden), nn.GELU(), nn.Dropout(p_drop),
                                 nn.Linear(d_hidden, 64), nn.GELU(), nn.Linear(64, 1))

    def forward(self, f, e):
        return self.net(torch.cat([f, e], 1)).squeeze(1)


# ------------------------------------------------------------------ Model A
class BasicBlock(nn.Module):
    def __init__(self, cin, cout, stride=1):
        super().__init__()
        self.c1 = nn.Conv2d(cin, cout, 3, stride, 1, bias=False); self.b1 = nn.BatchNorm2d(cout)
        self.c2 = nn.Conv2d(cout, cout, 3, 1, 1, bias=False); self.b2 = nn.BatchNorm2d(cout)
        self.sc = None
        if stride != 1 or cin != cout:
            self.sc = nn.Sequential(nn.Conv2d(cin, cout, 1, stride, bias=False), nn.BatchNorm2d(cout))

    def forward(self, x):
        y = F.relu(self.b1(self.c1(x)))
        y = self.b2(self.c2(y))
        return F.relu(y + (x if self.sc is None else self.sc(x)))


_cc = (torch.arange(IMG, dtype=torch.float32) + 0.5) - IMG / 2


def radius_channel(centre, r_norm=128.0):
    """(B, 1, 256, 256) map of (r / 128)^2 about each sample's ref ring centre (B, 2, 2) px."""
    cx = centre[:, 0, 0].view(-1, 1, 1); cy = centre[:, 0, 1].view(-1, 1, 1)
    gx = _cc.to(centre).view(1, 1, -1); gy = _cc.to(centre).view(1, -1, 1)
    return (((gx - cx) ** 2 + (gy - cy) ** 2) / r_norm ** 2).unsqueeze(1)


class ResNet18Lite(nn.Module):
    """ResNet-18 layout ([2, 2, 2, 2] basic blocks) with widths `widths` instead of 64-512.
    The stem keeps full resolution for one conv so the finest resolved rings survive, then halves.
    Position matters (ring radius encodes the shift), so features are pooled to 4x4, not 1x1."""
    def __init__(self, widths=(32, 64, 128, 192), stem=24, pool=4, d_scalar=64, use_radius=True):
        super().__init__()
        self.use_radius = use_radius
        cin = 3 if use_radius else 2
        self.stem = nn.Sequential(nn.Conv2d(cin, stem, 3, 1, 1, bias=False), nn.BatchNorm2d(stem), nn.ReLU(inplace=True),
                                  nn.Conv2d(stem, widths[0], 3, 2, 1, bias=False), nn.BatchNorm2d(widths[0]), nn.ReLU(inplace=True))
        layers, c = [], widths[0]
        for i, w in enumerate(widths):
            layers += [BasicBlock(c, w, 1 if i == 0 else 2), BasicBlock(w, w)]
            c = w
        self.layers = nn.Sequential(*layers)                     # 128 -> 128, 64, 32, 16
        self.pool = nn.AdaptiveAvgPool2d(pool)
        self.proj = nn.Sequential(nn.Flatten(), nn.Linear(c * pool * pool, 256), nn.GELU())
        self.emb = ScalarEmbed(d_scalar)
        self.head = Head(256, d_scalar)

    def forward(self, x, s, centre=None):
        if self.use_radius:
            if centre is None:
                centre = torch.zeros(x.shape[0], 2, 2, dtype=x.dtype, device=x.device)
            x = torch.cat([x, radius_channel(centre)], 1)
        f = self.proj(self.pool(self.layers(self.stem(x))))
        return self.head(f, self.emb(s))


# ------------------------------------------------------------------ Model B
class ProfileFrontend(nn.Module):
    """Images -> detrended radial profiles (B, 2, n_r).

    1. Azimuthal average about each image's estimated ring centre (fpi.centre.radial_profile).
    2. Remove the smooth Gaussian-beam trend: least-squares fit of a + b u + c u^2, u = (r / r_max)^2,
       to the mean of the ref and cur profiles (they share one beam), subtracted from both.
    3. Standardise each profile.
    On val_noisy this lifts the median correlation with the ideal profile from 0.58 to 0.994.
    No learnable parameters, so profiles can be precomputed once per dataset.
    """
    def __init__(self, n_r=1024, n_theta=128, r_max_px=122.0, deg=2, shared_trend=True):
        super().__init__()
        self.n_r, self.n_theta, self.r_max = n_r, n_theta, r_max_px
        self.shared_trend = shared_trend      # False: fit the trend to each profile on its own
        u = torch.linspace(0, 1, n_r) ** 2
        V = torch.stack([u ** k for k in range(deg + 1)], 1)       # (R, deg+1)
        self.register_buffer("V", V)
        self.register_buffer("P", torch.linalg.pinv(V))            # (deg+1, R)

    @torch.no_grad()
    def forward(self, x, centre=None):
        p = radial_profile(x, centre, n_r=self.n_r, n_theta=self.n_theta, r_max_px=self.r_max)
        return self.detrend(p)

    def detrend(self, p):
        coef = (p.mean(1, keepdim=True) if self.shared_trend else p) @ self.P.T                 # (B, 1, deg+1)
        q = p - coef @ self.V.T
        q = q - q.mean(-1, keepdim=True)
        return q / q.std(-1, keepdim=True).clamp_min(1e-6)


class ResBlock1d(nn.Module):
    def __init__(self, cin, cout, stride=1, k=5):
        super().__init__()
        self.c1 = nn.Conv1d(cin, cout, k, stride, k // 2, bias=False); self.b1 = nn.BatchNorm1d(cout)
        self.c2 = nn.Conv1d(cout, cout, k, 1, k // 2, bias=False); self.b2 = nn.BatchNorm1d(cout)
        self.sc = None
        if stride != 1 or cin != cout:
            self.sc = nn.Sequential(nn.Conv1d(cin, cout, 1, stride, bias=False), nn.BatchNorm1d(cout))

    def forward(self, x):
        y = F.relu(self.b1(self.c1(x)))
        y = self.b2(self.c2(y))
        return F.relu(y + (x if self.sc is None else self.sc(x)))


class ProfileNet(nn.Module):
    """Model B. Input: profiles (B, 2, 1024) (from ProfileFrontend) or images via forward_images.
    A u = (r / r_max)^2 coordinate channel is appended so the convs know where each fringe sits.
    Five stride-2 stages take 1024 -> 32 positions; the 32 x 64 map is flattened (position kept)."""
    def __init__(self, n_r=1024, widths=(32, 48, 64, 96, 128), d_scalar=64, frontend=None):
        super().__init__()
        self.frontend = frontend or ProfileFrontend(n_r=n_r)
        self.register_buffer("u", (torch.linspace(0, 1, n_r) ** 2).view(1, 1, -1))
        self.stem = nn.Sequential(nn.Conv1d(3, widths[0], 7, 1, 3, bias=False), nn.BatchNorm1d(widths[0]), nn.ReLU(inplace=True))
        layers, c = [], widths[0]
        for w in widths:
            layers += [ResBlock1d(c, w, 2), ResBlock1d(w, w)]
            c = w
        self.layers = nn.Sequential(*layers)
        self.squeeze = nn.Sequential(nn.Conv1d(c, 64, 1, bias=False), nn.BatchNorm1d(64), nn.ReLU(inplace=True))
        L = n_r // 2 ** len(widths)
        self.proj = nn.Sequential(nn.Flatten(), nn.Linear(64 * L, 256), nn.GELU())
        self.emb = ScalarEmbed(d_scalar)
        self.head = Head(256, d_scalar)

    def forward(self, prof, s):
        z = torch.cat([prof, self.u.expand(prof.shape[0], 1, -1)], 1)
        f = self.proj(self.squeeze(self.layers(self.stem(z))))
        return self.head(f, self.emb(s))

    def forward_images(self, x, s, centre=None):
        return self.forward(self.frontend(x, centre), s)
