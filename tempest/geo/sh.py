"""Real spherical harmonics up to degree L as a location encoding (no seam at the date line, no pole singularity).

sh(lat_deg, lon_deg, L) -> (..., (L + 1)**2), 4-pi normalised: the mean of Y_i * Y_j over the sphere is delta_ij.
Works on numpy arrays and torch tensors (same code path). Fully normalised associated Legendre recursion.
"""
import math


def sh(lat, lon, L: int):
    xp = _ns(lat)
    t = lat * (math.pi / 180)
    lam = lon * (math.pi / 180)
    c, s = xp.sin(t), xp.cos(t)             # cos(colatitude), sin(colatitude)
    P = {(0, 0): c * 0 + 1}
    for m in range(1, L + 1):              # diagonal
        P[m, m] = (math.sqrt(3) if m == 1 else math.sqrt((2 * m + 1) / (2 * m))) * s * P[m - 1, m - 1]
    for m in range(0, L):                  # first off-diagonal
        P[m + 1, m] = math.sqrt(2 * m + 3) * c * P[m, m]
    for m in range(0, L + 1):
        for l in range(m + 2, L + 1):
            a = math.sqrt((4 * l * l - 1) / (l * l - m * m))
            b = math.sqrt(((l - 1) ** 2 - m * m) / (4 * (l - 1) ** 2 - 1))
            P[l, m] = a * (c * P[l - 1, m] - b * P[l - 2, m])
    out = []
    for l in range(L + 1):
        out.append(P[l, 0])
        for m in range(1, l + 1):
            out.append(P[l, m] * xp.cos(m * lam))   # geodesy 4-pi normalisation: the factor 2 for m > 0 is already in P[m, m]
            out.append(P[l, m] * xp.sin(m * lam))
    return xp.stack(out, -1)


def _ns(x):
    if type(x).__module__.startswith("torch"):
        import torch
        return torch
    import numpy
    return numpy


def degrees(L: int):
    """Degree l of each column of sh(..., L)."""
    return [l for l in range(L + 1) for _ in range(2 * l + 1)]


def sobolev_factor(L: int, eta: float, lam: float = 1.0, s: float = 1.5, k: float = 12.0):
    """B5-01: clip(1 - eta k lam (l / L)^(2 s), 0, 1) per column of sh(..., L) (numpy)."""
    import numpy as np
    return np.clip(1 - eta * k * lam * (np.asarray(degrees(L), float) / max(L, 1)) ** (2 * s), 0, 1)


def sobolev_shrink_(weight, L: int, eta: float, lam: float = 1.0, s: float = 1.5, k: float = 12.0):
    """In place on a torch weight (out, (L + 1)^2), strictly after opt.step(): decoupled decay of the high degrees. Not a loss: as a penalty its
    gradient swamps the data gradient. eta = the learning rate of the step just taken."""
    import torch
    with torch.no_grad():
        weight.mul_(torch.as_tensor(sobolev_factor(L, eta, lam, s, k), dtype=weight.dtype, device=weight.device))
    return weight


_TAB = {}


def sh_batched(lat, lon, L: int):
    """sh(lat, lon, L) for torch tensors with one step per degree instead of one per (l, m): the same columns, for use inside a model."""
    import numpy as np
    import torch
    if L not in _TAB:
        l, m = np.arange(L + 1)[:, None].astype(float), np.arange(L + 1)[None].astype(float)
        with np.errstate(divide="ignore", invalid="ignore"):
            a = np.where(m < l, np.sqrt((4 * l * l - 1) / (l * l - m * m)), 0)
            b = np.where(m < l - 1, np.sqrt(((l - 1) ** 2 - m * m) / (4 * (l - 1) ** 2 - 1)), 0)
        d = np.r_[1.0, [math.sqrt(3) if k == 1 else math.sqrt((2 * k + 1) / (2 * k)) for k in range(1, L + 1)]]
        lm = [(i, k, t) for i in range(L + 1) for k in range(i + 1) for t in ((0,) if k == 0 else (0, 1))]
        _TAB[L] = a, b, d, np.array([i * (L + 1) + k for i, k, _ in lm]), np.array([2 * k + t for _, k, t in lm])
    a, b, d, ip, it = _TAB[L]
    with torch.no_grad():
        ten = lambda x: torch.as_tensor(x, dtype=lat.dtype, device=lat.device)
        t, lam = lat[..., None] * (math.pi / 180), lon[..., None] * (math.pi / 180)
        c, s = torch.sin(t), torch.cos(t)
        diag = torch.cumprod(torch.cat([torch.ones_like(s), s.expand(*s.shape[:-1], L)], -1) * ten(d), -1)
        a, b, eye = ten(a), ten(b), torch.eye(L + 1, dtype=lat.dtype, device=lat.device)
        P1, P2, rows = torch.zeros_like(diag), torch.zeros_like(diag), []
        for l in range(L + 1):
            P1, P2 = a[l] * (c * P1 - b[l] * P2) + diag * eye[l], P1
            rows.append(P1)
        k = ten(np.arange(L + 1))
        trig = torch.stack([torch.cos(k * lam), torch.sin(k * lam)], -1).flatten(-2)
        ix = lambda i: torch.as_tensor(i, device=lat.device)
        return torch.cat(rows, -1)[..., ix(ip)] * trig[..., ix(it)]
