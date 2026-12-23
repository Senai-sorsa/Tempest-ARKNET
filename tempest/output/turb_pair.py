"""V3 s1.207 turbulence-true columns (opt-in recipe step `pair` of v3_post_stack_snap; it contains s1.206 `lim`).

Inside a case the members' wind and temperature columns are paired almost at random, while balloons have strong shear where
the air is stable. Three parts, form B of the plan row (arguments k15f .25 .75 0):
 (a) whole wind columns (u and v together) are dealt anew to whole T columns of the same case by an optimal one-to-one
     assignment; no single column changes. Cost of wind i with T k = mean over layers above 1 km of a soft step in the bulk
     Richardson number, 1 / (1 + (max(N2, 0) / S2 / .5)^2);
 (c) minus a near-ground term: sum over five pairs p of w[belt, p] x rank of wind feature p of i x rank of T feature p of k
     (ranks inside the case, unit variance), weights fitted on all 2019-21 cases (x11_weights.json), so the weak wind-T links
     of the lowest 3 km that (a) alone wipes out are kept;
 (b) then s1.206's soft lapse limit, where each member also keeps its own lower limit on Ri (P(limit < x) = Pb(Ri < x) /
     Pm(Ri < x), x .05 to `top`, per belt and height band, balloons 2010 to `lim`), turned into an upper lapse limit
     9.8 - 1e3 Ri_lim T S2 / g, never below the balloons' (1 - floor) lapse quantile of that layer. T only moves in (b).

Maths copied from docs/ideas/upper_levels_2026-12-22/scripts_flight/x2_shear_aware_cap.py, x3_pair_columns.py and
x10_ground_link_pairing.py (nothing imported from them). Change for a runtime: random numbers from a per-case stream
default_rng([seed, i, 1]) (the s1.206 limit keeps its own default_rng([seed, i])). Single-place ensembles only: a new pairing
per case breaks a member's identity along a corridor or launch window.
"""
import numpy as np

from tempest.output import soft_cap as SC

G0 = 9.80665
# x11_weights.json (fitted on all 2019-21 cases), belts 0-23.5, 23.5-50, 50-91 deg; pairs as in GROUND_PAIRS
WEIGHTS = np.array([
    [-0.0006114718655171854, 0.0009059062186970155, 0.00011161287641074929, -8.034402469599773e-05, 5.1155885268365186e-05],
    [-0.0020656436883403177, 6.765494865652654e-05, 0.0021846542852281725, -0.00042852023037796236, 0.0006370572179622053],
    [-0.0004249997029229795, 0.0004732997554060629, 0.0002336676191577304, -0.00029680232830874096, 0.0008763373994192601]])
GROUND_PAIRS = ("10 m speed / T gain to 300 m", "wind change / T gain 10-300 m", "wind change / T gain 300-1000 m",
                "10 m speed / T gain 1-3 km", "10 m speed / 10 m T")


def rich(Q, h):
    """Bulk Ri of each layer and T S2 / g; Q (..., 3, L) u, v, T -> two arrays (..., L-1)."""
    Q = np.asarray(Q, float); dz = np.diff(h)
    S2 = (np.diff(Q[..., 0, :], axis=-1) ** 2 + np.diff(Q[..., 1, :], axis=-1) ** 2) / dz ** 2; T_ = .5 * (Q[..., 2, 1:] + Q[..., 2, :-1])
    return G0 / T_ * (np.diff(Q[..., 2, :], axis=-1) / dz + .0098) / np.maximum(S2, 1e-10), T_ * np.maximum(S2, 1e-10) / G0


def ground_feats(Q, h):
    """Five wind features and five T features near the ground, Q (..., 3, L) -> two arrays (..., 5)."""
    ix = lambda z: int(np.argmin(abs(np.asarray(h) - z)))
    u, v, T = (np.asarray(Q, float)[..., j, :] for j in range(3)); s = np.hypot(u[..., 0], v[..., 0])
    d = lambda a, b: np.hypot(u[..., ix(b)] - u[..., ix(a)], v[..., ix(b)] - v[..., ix(a)]); g = lambda a, b: T[..., ix(b)] - T[..., ix(a)]
    return np.stack([s, d(10, 300), d(300, 1000), s, s], -1), np.stack([g(10, 300), g(10, 300), g(300, 1000), g(1000, 3000), T[..., 0]], -1)


def ranks(x, ref):
    """Rank of x among ref along the member axis (-2), unit variance; x (..., M, P), ref (..., N, P)."""
    a, b = x[..., :, None, :], ref[..., None, :, :]
    return np.sqrt(12) * ((a > b).mean(-2) + .5 * (a == b).mean(-2) - .5)


def cost(Q, h, w):
    """Pairing cost (M wind columns, M T columns) for one case Q (M, 3, L) with near-ground weights w (5,)."""
    Q = np.asarray(Q, float); h = np.asarray(h, float); hi = h[:-1] >= 1000; dz = np.diff(h)[hi]
    S2 = ((np.diff(Q[:, 0], axis=-1) ** 2 + np.diff(Q[:, 1], axis=-1) ** 2)[:, hi] / dz ** 2).clip(1e-10)
    N2 = (G0 / Q[:, 2, 1:] * (np.diff(Q[:, 2], axis=-1) / np.diff(h) + .0098))[:, hi]
    C = (1 / (1 + (np.maximum(N2[None], 0) / S2[:, None] / .5) ** 2)).mean(-1)
    gw, gt = ground_feats(Q, h)
    return C - np.einsum("p,mp,np->mn", w, ranks(gw, gw), ranks(gt, gt))


def belt(lat):
    return np.digitize(abs(np.asarray(lat, float)), [23.5, 50])


def pair(X, lat, h, weights=WEIGHTS):
    """Members X (n, M, 3, L) u, v, T -> copy with whole wind columns re-dealt to T columns. Non-finite rows unchanged."""
    from scipy.optimize import linear_sum_assignment
    X = np.array(X, dtype=float, copy=True); bl = belt(lat)
    for i in np.flatnonzero(np.isfinite(X).all((1, 2, 3))):
        r, k = linear_sum_assignment(cost(X[i], h, weights[bl[i]])); inv = np.empty(X.shape[1], int); inv[k] = r
        X[i, :, :2] = X[i, inv, :2]
    return X


def balloon_ri_tables(B, h, lim=2021, first=2010, top=.25, floor=.75):
    """{(belt, band): (Pb on the Ri grid, lapse floor of the band)} from bank B."""
    h = np.asarray(h, float); lo = h[:-1]; xr = np.arange(.05, top + .01, .05); bk = (B["year"] >= first) & (B["year"] <= lim); out = {}
    for bl in SC.BELTS:
        q = bk & (abs(B["lat"]) >= bl[0]) & (abs(B["lat"]) < bl[1]); O = B["obs"][q][:, :3].astype(float); RB = rich(O, h)[0]; Gb = SC.lapse(O[:, 2], h)
        for bd in SC.BANDS:
            k = np.flatnonzero((lo >= bd[0]) & (lo < bd[1]))
            Pb = np.array([np.nanmean(np.where(np.isfinite(RB[:, k]), RB[:, k] < v, np.nan)) for v in xr])
            out[bl, bd] = (Pb, float(np.nanquantile(Gb[:, k], 1 - floor)))   # one value per belt and band, as in x2
    return out


def ri_limits(X, lat, h, tables, top=.25, seed=11):
    """Upper lapse limits (n, M, L-1) from each member's own lower Ri limit (99 where none); X (n, M, 3, L) all finite."""
    h = np.asarray(h, float); lo = h[:-1]; al = abs(np.asarray(lat, float)); xr = np.arange(.05, top + .01, .05)
    RX, TS = rich(X, h); M = X.shape[1]
    U = np.stack([np.random.default_rng([seed, i, 1]).random(M) for i in range(len(X))]) if len(X) else np.zeros(X.shape[:2])
    Lr = np.full((*X.shape[:2], len(lo)), 99.)
    for bl in SC.BELTS:
        m = np.flatnonzero((al >= bl[0]) & (al < bl[1]))
        if not len(m):
            continue
        for bd in SC.BANDS:
            k = np.flatnonzero((lo >= bd[0]) & (lo < bd[1]))
            if not len(k):
                continue
            Pb, fl = tables[bl, bd]; Pm = np.array([(RX[m][..., k] < v).mean() for v in xr])
            C = np.maximum.accumulate(np.minimum(1, Pb / np.maximum(Pm, 1e-6)))
            r = np.interp(U[m], np.r_[0, C] + np.arange(len(xr) + 1) * 1e-9, np.r_[0, xr])
            Lr[np.ix_(m, np.arange(M), k)] = np.maximum(9.8 - 1e3 * r[..., None] * TS[m][..., k], fl)
    return Lr


def apply(X, lat, h, B, lim=2021, seed=11, top=.25, floor=.75, weights=WEIGHTS, keep=15, final=True):
    """Members X (n, M, 3, L) u, v, T of cases at lat (n,) -> new X: winds re-paired, T through the soft limit with the Ri limit.
    Rows with a non-finite member are returned unchanged."""
    X0 = np.array(X, dtype=float, copy=True); out = X0.copy(); h = np.asarray(h, float); lat = np.asarray(lat, float)
    ok = np.isfinite(X0).all((1, 2, 3))
    if not ok.any():
        return out
    Z = pair(X0[ok], lat[ok], h, weights)
    Lr = ri_limits(Z, lat[ok], h, balloon_ri_tables(B, h, lim, top=top, floor=floor), top, seed)
    Z[:, :, 2] = SC.apply(Z[:, :, 2], lat[ok], h, B, lim=lim, seed=seed, keep=keep, final=final, extra=Lr)
    out[ok] = Z
    return out
