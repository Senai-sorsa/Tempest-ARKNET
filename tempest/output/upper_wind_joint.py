"""s1.182 opt-in: one joint u-v wind draw 36-64 km from rocket covariances, given each member's own 28-34 km wind.

Served form of docs/ideas/upper_levels_2026-12-22/scripts_short_waves/joint_wind.py (weights and draw kept as written there, so
the served draw equals the reference for the same random stream). Bundle joint_wind.npz: lo (28..34 km, step 2), hi (36..64,
step 1), C (9, 66, 66) covariance of [u lo, u hi, v lo, v hi] departures from the served mean (belt x season, belts <25 / 25-50 /
>50 deg, seasons winter / summer / Apr+Oct of the own half of the globe), mm (9, 66) mean departure (0 at hi), k2 (9, 199) size
factors squared. weights(): straight-line change with |lat| between belt centres and with the month between mid-seasons.
Third form (joint_wind_v3.py, bundle joint_wind_v3.npz): hi 36..77 km, C (9, 92, 92); served() then draws from 36 km up with
no fade and holds the 77 km departure above. The layout is read from the bundle's hi heights (TOPS).
"""
import os

import numpy as np

LATC = np.array([15., 37.5, 62.5])
ROUND = 3   # decimals of the cell weights (v2; v1 had 2)
NL, NH = 4, 29
IL = np.r_[0:NL, NL + NH:2 * NL + NH]
IH = np.r_[NL:NL + NH, 2 * NL + NH:2 * (NL + NH)]
KEYS = {"lo": (NL,), "hi": (NH,), "C": (9, 2 * (NL + NH), 2 * (NL + NH)), "mm": (9, 2 * (NL + NH))}
TOPS = (64, 77)   # hi 36..64 (v1 / v2: fade to the spread arm at 64-68 km) or 36..77 (v3: no fade)


def _idx(nh):
    return np.r_[0:NL, NL + nh:2 * NL + nh], np.r_[NL:NL + nh, 2 * NL + nh:2 * (NL + nh)]


def load(path):
    """the bundle as float arrays, checked against the layout above."""
    with np.load(path, allow_pickle=False) as z:
        b = {k: np.asarray(z[k]) for k in z.files}
    return load_dict(b, path)


def load_dict(b, path="<dict>"):
    """the same checks on a bundle already in memory (judge: bundles refitted per station fold)."""
    b = {k: np.asarray(v) for k, v in b.items()}
    nh = int(np.asarray(b.get("hi", np.zeros(0))).size)
    for k, sh in {"lo": (NL,), "hi": (nh,), "C": (9, 2 * (NL + nh), 2 * (NL + nh)), "mm": (9, 2 * (NL + nh))}.items():
        if k not in b or b[k].shape != sh:
            raise ValueError(f"joint wind bundle {path}: {k} missing or shape {b.get(k, np.zeros(0)).shape} != {sh}")
    if "k2" not in b or b["k2"].ndim != 2 or b["k2"].shape[0] != 9:
        raise ValueError(f"joint wind bundle {path}: k2 missing or not (9, m)")
    if not np.array_equal(b["lo"], np.arange(28, 35, 2)) or not any(np.array_equal(b["hi"], np.arange(36, t + 1)) for t in TOPS):
        raise ValueError(f"joint wind bundle {path}: lo / hi heights are not 28..34 step 2 / 36..64 or 36..77 step 1 km")
    if not all(np.isfinite(b[k]).all() for k in ("C", "mm", "k2")) or (b["k2"] < 0).any():
        raise ValueError(f"joint wind bundle {path}: non-finite values or negative size factors")
    return b


KERNEL_WIDTH = float(os.environ.get("UPPER_WIND_KERNEL_X", 1))   # mr.54, opt-in: cell weights this many times as wide (>= 1); 1 = unchanged


def weights(lat, doy, width=None):
    """(N,9) weights of the cells, rows sum to 1. width (mr.54, None = KERNEL_WIDTH): > 1 averages the weights over a window
    that adds (width - 1) x one belt spacing (22.5 deg) and (width - 1) x one season spacing (3 months) of smoothing."""
    k = KERNEL_WIDTH if width is None else float(width)
    if not (np.isfinite(k) and k >= 1):
        raise ValueError(f"kernel width must be finite and >= 1, got {k}")
    if k == 1:
        return _weights(lat, doy)
    d = np.linspace(-1, 1, 9) * (k - 1) / 2                             # offsets in spacings
    la, dy = np.asarray(lat, float), np.asarray(doy, float)
    return np.mean([_weights(la + 22.5 * a, dy + 3 * 30.44 * b) for a in d for b in d], axis=0)


def _weights(lat, doy):
    """(N,9) weights of the cells, rows sum to 1."""
    a = np.clip(np.abs(lat), LATC[0], LATC[-1]); wb = np.stack([np.interp(a, LATC, np.eye(3)[b]) for b in range(3)], 1)
    # v2 (joint_wind_v2.py, z1_equator.py): within 15 deg of the equator the season weights mix both halves' calendars, no jump at 0 deg
    p = np.clip(.5 + np.asarray(lat, float) / (2 * LATC[0]), 0, 1)[:, None]   # share of the northern calendar
    m = np.asarray(doy, float) / 30.44 % 12                                      # 0.5 = mid January
    xs = np.array([-2.5, .5, 3.5, 6.5, 9.5, 12.5]); ps = np.array([2, 0, 2, 1, 2, 0]); sw = lambda m: np.stack([np.interp(m, xs, (ps == s).astype(float)) for s in range(3)], 1); ws = p * sw(m) + (1 - p) * sw((m + 6) % 12)
    return (wb[:, :, None] * ws[:, None]).reshape(len(a), 9)


def draw(b, lat, doy, mean_hi, mean36, low, rng, noise=1.0, groups=None):
    """mean_hi (N,2,n,nh) each member's served mean wind (nh = 29 or 42 heights, as the bundle); mean36 (N,2,n) its value at 36 km; low (N,2,n,4) the member's own wind at 28,30,32,34 km. Returns (N,2,n,nh)."""
    NH = mean_hi.shape[-1]; IL, IH = _idx(NH); N, _, n, _ = low.shape; w = weights(lat, doy); out = np.empty_like(mean_hi); q = np.round(w, ROUND if groups is None else groups); q /= q.sum(1, keepdims=True); U, iv = np.unique(q, axis=0, return_inverse=True); iv = iv.ravel()
    for j, wj in enumerate(U):
        t = np.where(iv == j)[0]; C = np.tensordot(wj, b["C"].astype(float), 1); mm = wj @ b["mm"]
        H = C[np.ix_(IH, IL)] @ np.linalg.inv(C[np.ix_(IL, IL)] + noise * np.eye(2 * NL)); Q = C[np.ix_(IH, IH)] - H @ C[np.ix_(IL, IH)]; Q = (Q + Q.T) / 2 + 1e-4 * np.eye(2 * NH)
        A = (low - mean36[..., None])[t].transpose(0, 2, 1, 3).reshape(len(t), n, -1) - mm[IL]; c = rng.choice(9, (len(t), n), p=wj); k = b["k2"][c, rng.integers(0, b["k2"].shape[1], (len(t), n))]
        e = rng.standard_normal((len(t), n, 2 * NH)) @ np.linalg.cholesky(Q).T * np.sqrt(k)[..., None]
        out[t] = mean_hi[t] + (A @ H.T + e).reshape(len(t), n, 2, NH).transpose(0, 2, 1, 3)
    return out


FORM = "v3"     # s1.194: "v3" = blend the cells' covariances, then answer (draw above); "v5" = each cell answers, answers blended (draw_v5)
_PARTS = {}     # id(bundle) -> (bundle, parts); the bundle is kept so its id cannot be reused while cached


def parts(b, noise=1.0):
    """s1.194 (joint_wind_v5.py parts, maths copied): per cell H (9, 2nh, 8), symmetric root of Q (9, 2nh, 2nh), variance (9, 2nh)."""
    nh = int(np.asarray(b["hi"]).size); IL, IH = _idx(nh)
    H, Q, D = [], [], []
    for C in b["C"].astype(float):
        h = np.linalg.solve(C[np.ix_(IL, IL)] + noise * np.eye(2 * NL), C[np.ix_(IL, IH)]).T; q = C[np.ix_(IH, IH)] - h @ C[np.ix_(IL, IH)]; e, U = np.linalg.eigh((q + q.T) / 2); r = (U * np.sqrt(np.maximum(e, 1e-4))) @ U.T; H.append(h); Q.append(r); D.append((r ** 2).sum(1))
    return np.array(H), np.array(Q), np.array(D)


def _parts_cached(b, noise=1.0):
    k = (id(b), float(noise))
    if k not in _PARTS or _PARTS[k][0] is not b:
        if len(_PARTS) >= 32:
            _PARTS.pop(next(iter(_PARTS)))
        _PARTS[k] = (b, parts(b, noise))
    return _PARTS[k][1]


def draw_v5(b, lat, doy, mean_hi, mean36, low, rng, noise=1.0, pre=None):
    """s1.194 opt-in (joint_wind_v5.py draw, maths copied): as draw(), but the nine cells answer with their own regression and
    the answers are blended (mean = sum w_k H_k (a - mm_k)); the leftover noise is one set of random numbers through the blend
    of the cells' symmetric roots, scaled to the blended variance; size factor = blend of the cells' quantile curves at one
    random number. No rounding of the weights. In a pure cell it equals the v3 cell draw's distribution."""
    NH = mean_hi.shape[-1]; IL, IH = _idx(NH)
    N, _, n, _ = low.shape; w = weights(lat, doy); H, Q, D = pre or parts(b, noise); mm = b["mm"][:, IL].astype(float); k2 = b["k2"].astype(float); out = np.empty(mean_hi.shape)
    for t in range(N):
        a = (low[t] - mean36[t][..., None]).transpose(1, 0, 2).reshape(n, -1); hm = np.tensordot(w[t], H, 1); m = a @ hm.T - np.einsum("k,khl,kl->h", w[t], H, mm)
        k = (w[t] @ k2)[rng.integers(0, k2.shape[1], n)]; r = np.tensordot(w[t], Q, 1); e = rng.standard_normal((n, 2 * NH)) @ r * np.sqrt(w[t] @ D / (r ** 2).sum(0)) * np.sqrt(k)[:, None]
        out[t] = mean_hi[t] + (m + e).reshape(n, 2, NH).transpose(1, 0, 2)
    return out


def mean_v5(b, lat, doy, low_dep, noise=1.0):
    """s1.194 conditional mean departure of the v5 form (no noise): low_dep (N, 8) = member's [u, v] 28-34 km wind minus its
    36 km mean, cell order of IL -> (N, 2nh)."""
    H, _, _ = _parts_cached(b, noise); nh = int(np.asarray(b["hi"]).size); IL, _ = _idx(nh); mm = b["mm"][:, IL].astype(float)
    w = weights(np.asarray(lat, float), np.asarray(doy, float))
    return np.einsum("tk,khl,tl->th", w, H, np.asarray(low_dep, float)) - np.einsum("tk,khl,kl->th", w, H, mm)

def served(u0, v0, u1, v1, h, lat, doy, seed, b, form=None):
    """u0, v0 (n, k) each member's served wind before any spread top-up or wave draw; u1, v1 (n, k) the served wind with
    them (UPPER_WIND_SPREAD / UPPER_WIND_WAVES as set); h (k,) height above ground (m). Returns (u, v):
      below 34 km           u1, v1 unchanged
      34-36 km              u0 + the 36 km departure ramped in from 0 at 34 km (the join)
      36-64 km              u0 + the joint departure (draw on the 1 km rocket grid, linear between)
      64-68 km              linear fade from u0 + the 64 km departure to u1
      above 68 km           u1.
    A v3 bundle (hi to 77 km): u0 + the joint departure from 36 km up, the 77 km departure held above; no fade.
    form: "v3" (default, module FORM) or "v5" (s1.194, draw_v5: cells answer, answers blended); same random stream seed."""
    h = np.asarray(h, float)
    lo_h, hi_h = b["lo"].astype(float) * 1000.0, b["hi"].astype(float) * 1000.0
    U0, V0 = np.asarray(u0, np.float64), np.asarray(v0, np.float64)
    mh = np.stack([np.stack([np.interp(hi_h, h, r) for r in X]) for X in (U0, V0)])[None]        # (1, 2, n, nh)
    low = np.stack([np.stack([np.interp(lo_h, h, r) for r in X]) for X in (U0, V0)])[None]      # (1, 2, n, 4)
    rng = np.random.default_rng([0 if seed is None else int(seed), 1182])
    form = FORM if form is None else form
    if form not in ("v3", "v5"):
        raise ValueError(f"joint wind form {form!r} is not 'v3' or 'v5'")
    if form == "v5":
        d = (draw_v5(b, np.array([float(lat)]), np.array([float(doy)]), mh, mh[..., 0], low, rng, pre=_parts_cached(b)) - mh)[0]
    else:
        d = (draw(b, np.array([float(lat)]), np.array([float(doy)]), mh, mh[..., 0], low, rng) - mh)[0]   # (2, n, nh)
    out = []
    for i, (x0, x1) in enumerate(((U0, u1), (V0, v1))):
        x = np.array(x1, np.float64, copy=True)
        dep = np.stack([np.interp(h, hi_h, r) for r in d[i]])               # held flat below 36 and above 64 km
        r_in = np.clip((h - lo_h[-1]) / (hi_h[0] - lo_h[-1]), 0.0, 1.0)     # 0 at 34 km, 1 from 36 km
        if hi_h[-1] > 64_000.0:                                             # v3: no fade, departure held above the top
            w_out, z = np.ones_like(h), h > lo_h[-1]
        else:
            w_out = np.clip((68_000.0 - h) / (68_000.0 - hi_h[-1]), 0.0, 1.0)   # 1 up to 64 km, 0 from 68 km
            z = (h > lo_h[-1]) & (h < 68_000.0)
        xj = x0 + dep * r_in[None, :]
        x[:, z] = w_out[z][None, :] * xj[:, z] + (1.0 - w_out[z][None, :]) * np.asarray(x1, np.float64)[:, z]
        out.append(x)
    return out[0], out[1]
