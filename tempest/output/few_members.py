"""V3 s1.197 (opt-in): few flights that stand in for many. Picks n of the drawn members, unaltered and with equal weight, whose
distribution is closest to all members' in the CRPS sense: the expected CRPS loss of a subset S against the pool P on one quantity is
2 mean |S - P| - mean |S - S| - mean |P - P|, so with a member-to-member distance D the subset minimises 2 mean D[S, P] - mean D[S, S];
it is found by best single swaps from 3 random starts. D counts three groups, each the mean over its quantities scaled by the pool's
spread: u, v, T at each height (weight 1), 1 km steps of u, v, T (1), flight extremes (largest 1 km shear, top wind, strongest T rise
and fall; .3). A copy of docs/ideas/upper_levels_2026-12-22/scripts_flight/l2_few_members.py feats / choose (same arithmetic, the
random stream passed in), generalised to any height grid; heights above `top` are left out (None = the whole profile).
"""
from __future__ import annotations

import numpy as np

GROUPS = (("val", ("u v T at each height",), 1.0), ("step", ("1 km wind steps", "1 km T steps"), 1.0),
          ("ext", ("largest 1 km shear", "top wind", "strongest T rise, fall"), 0.3))
FLAG = "few-members-s1197-crps-swap"


def _near(H, hs):
    return [int(np.argmin(abs(H - h))) for h in hs]


def feats(z, H):
    """z (m, 3, nh) u, v, T on heights H (m above the ground, rising) -> dict of (m, d) quantities (l2's set)."""
    z = np.asarray(z, float)
    H = np.asarray(H, float)
    kk = _near(H, np.arange(1000, H.max() + 1, 1000))
    dz = np.gradient(H)
    w = 8 * np.exp(H / 14400)
    d = z[:, :, kk[1:]] - z[:, :, kk[:-1]]
    e = z[:, :, kk[2:]] - z[:, :, kk[:-2]]
    lo = _near(H, range(500, 5001, 500))
    g = z[:, :2, lo[1:]] - z[:, :2, lo[:-1]]
    s = np.hypot(d[:, 0], d[:, 1])
    sp = np.hypot(z[:, 0], z[:, 1])
    T = z[:, 2]
    k5 = H <= 5000
    k18 = H <= 18000
    off = 273.15 if T.mean() < 100 else 0
    iT = np.cumsum(9.80665 / 287.05 * dz / (T + off), 1)
    ln = -iT - np.log(T + off)
    q = _near(H, (2000, 5000, 10000, 15000))
    return {"u v T at each height": z.reshape(len(z), -1), "wind speed": sp, "1 km wind steps": np.concatenate([d[:, 0], d[:, 1]], 1),
            "1 km T steps": d[:, 2], "largest 1 km shear": s.max(1)[:, None], "top wind": sp.max(1)[:, None],
            "strongest T rise, fall": np.stack([d[:, 2].max(1), d[:, 2].min(1)], 1),
            "2 km wind steps": np.concatenate([e[:, 0], e[:, 1]], 1), "2 km T steps": e[:, 2],
            "largest 500 m shear 0-5": np.hypot(g[:, 0], g[:, 1]).max(1)[:, None], "wind load index": (sp * H * np.exp(-H / 8000)).max(1)[:, None],
            "landing 5 km": (z[:, :2, k5] / w[k5] * dz[k5]).sum(2), "landing 18 km": (z[:, :2, k18] / w[k18] * dz[k18]).sum(2), "density": ln[:, q]}


def _pw(a, b):
    return abs(a[:, None] - b[None]).mean(2)


def distance(f, groups=GROUPS):
    """feats dict of the pool -> (m, m) weighted mean scaled distance."""
    D = 0
    for _, ks, wt in groups:
        z = np.concatenate([f[k] / (f[k].std(0) + 1e-9) for k in ks], 1)
        D = D + wt * _pw(z, z)
    return D


def choose(D, n, rng, tries=3):
    """D (P, P) -> n indices minimising 2 mean D[S, P] - mean D[S, S] (l2 choose, rng passed in)."""
    r = D.mean(1)
    best = None
    for _ in range(tries):
        S = rng.choice(len(D), n, False)
        g = D[:, S].sum(1)
        for _it in range(200):
            ch = 2 / n * (r[None] - r[S][:, None]) - (2 * (g[None] - D[S]) - 2 * g[S][:, None]) / n ** 2
            ch[:, S] = 9
            i, j = np.unravel_index(ch.argmin(), ch.shape)
            if ch[i, j] > -1e-9:
                break
            g += D[:, j] - D[:, S[i]]
            S[i] = j
        f = 2 * r[S].mean() - D[np.ix_(S, S)].mean()
        if best is None or f < best[0]:
            best = (f, S.copy())
    return best[1]


def pick(u, v, T, H, n, rng, top=18000.0):
    """u, v, T (m, nh) on heights H (m above the ground) -> sorted indices of the n picked members (all m if n >= m).
    Heights above `top` are not counted (None = all). Non-finite heights are dropped from the counting."""
    z = np.stack([np.asarray(u, float), np.asarray(v, float), np.asarray(T, float)], 1)
    H = np.asarray(H, float)
    m = len(z)
    if n >= m:
        return np.arange(m)
    k = np.isfinite(z).all((0, 1)) & (H >= 0)
    if top is not None:
        k &= H <= top
    if k.sum() < 3:
        raise ValueError("few members: fewer than 3 usable heights")
    S = choose(distance(feats(z[:, :, k], H[k])), int(n), rng)
    return np.sort(S)
