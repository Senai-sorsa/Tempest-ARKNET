"""V3 s1.206 soft lapse limit (opt-in recipe step `lim`, meant to run after `cap`; T only, u and v untouched).

The recipe's hard cap (9.8 K/km above 1 km) piles members up at the limit. Here each member gets its own limit L,
drawn so that the share of layers steeper than x matches the balloons': for a member lapse g and a limit L,
share(min(g, L) > x) = Pm(x) PL(x), so PL(x) = Pb(x) / Pm(x) (at most 1, made non-increasing) gives the balloons' tail Pb.
Tables per belt of abs(lat) (0-23.5, 23.5-50, 50-91) and height band (1-2, 2-4, 4-8, 8-12, 12-18 km); Pb from bank
balloons 2010 up to `lim` (year), Pm from the members given. One random number per member for all heights.
Below 1 km the limit is 10.5 K/km, above 18 km 9.8 K/km (as the cap). Then the order-keeping (isotonic) fit with these
limits from 300 m up, `keep` times followed by handing every height its old values back in the new member order,
and with `final` one last fit without hand-back (form k15f: keep=15, final=True).

The maths is copied from docs/ideas/upper_levels_2026-12-22/scripts_flight/w4_soft_cap.py (form k15f); nothing is
imported from it. One change for a runtime: the random numbers come from a per-case stream default_rng([seed, i])
instead of one stream over all cases, so a case's draw does not depend on which other cases are run.
"""
import numpy as np

BELTS = ((0, 23.5), (23.5, 50), (50, 91))
BANDS = ((1000, 2000), (2000, 4000), (4000, 8000), (8000, 12000), (12000, 18000))
GRID = np.arange(6., 9.81, .1)
BANK = "data/kit/v3/s1191/snap_bank.npz"   # training balloons to 2021 (tempest.output.member_snap.fit_bank)


def lapse(T, h):
    """K/km, positive when T falls with height; T (..., L) -> (..., L-1)."""
    return -1e3 * np.diff(T, axis=-1) / np.diff(h)


def balloon_tails(B, h, lim=2021, first=2010):
    """{(belt, band): Pb on GRID} from bank B (obs (n, 3, L) u, v, T; lat; year)."""
    lo = np.asarray(h, float)[:-1]; bk = (B["year"] >= first) & (B["year"] <= lim); out = {}
    for bl in BELTS:
        q = bk & (abs(B["lat"]) >= bl[0]) & (abs(B["lat"]) < bl[1]); Gb = lapse(B["obs"][q][:, 2].astype(float), h)
        for bd in BANDS:
            k = np.flatnonzero((lo >= bd[0]) & (lo < bd[1])); out[bl, bd] = np.array([(Gb[:, k] > v).mean() for v in GRID])
    return out


def limits(T, lat, h, Pb, seed=11):
    """Per member and layer limits (n, M, L-1) for members T (n, M, L) of cases at lat (n,)."""
    T = np.asarray(T, float); h = np.asarray(h, float); lo = h[:-1]; al = abs(np.asarray(lat, float)); G = lapse(T, h)
    U = np.stack([np.random.default_rng([seed, i]).random(T.shape[1]) for i in range(len(T))]) if len(T) else np.zeros(T.shape[:2])
    L = np.full((*T.shape[:2], len(lo)), 9.8); L[..., lo < 1000] = 10.5
    for bl in BELTS:
        m = np.flatnonzero((al >= bl[0]) & (al < bl[1]))
        if not len(m):
            continue
        for bd in BANDS:
            k = np.flatnonzero((lo >= bd[0]) & (lo < bd[1]))
            if not len(k):
                continue
            Pm = np.array([(G[m][..., k] > v).mean() for v in GRID])
            PL = np.minimum.accumulate(np.minimum(1, Pb[bl, bd] / np.maximum(Pm, 1e-6))); PL[-1] = 0
            v = np.interp(U[m], PL[::-1] + np.arange(len(GRID)) * 1e-9, GRID[::-1])
            L[np.ix_(m, np.arange(T.shape[1]), k)] = v[..., None]
    return L


def _hand_back(x, t):
    """Each height of members x (M, L) gets its own values back in the rank order of t (copy of v3_simschaake.shuffle, pairing j -> j)."""
    r = np.argsort(np.argsort(t, 0, kind="stable"), 0, kind="stable")
    return np.take_along_axis(np.sort(x, 0), r, 0)


def apply(T, lat, h, B, lim=2021, seed=11, keep=15, final=True, Pb=None, extra=None):
    """Members T (n, M, L) of cases at lat (n,) -> new T (float). Rows with a non-finite member are returned unchanged.
    extra (n, M, L-1), optional: further upper lapse limits per member and layer (s1.207 Ri limit); the smaller is used. None = as before."""
    from scipy.optimize import isotonic_regression
    T0 = np.array(T, dtype=float, copy=True); h = np.asarray(h, float); out = T0.copy()
    ok = np.isfinite(T0).all((1, 2))
    if not ok.any():
        return out
    Pb = balloon_tails(B, h, lim) if Pb is None else Pb
    X = T0[ok]; L = limits(X, np.asarray(lat)[ok], h, Pb, seed)
    if extra is not None:
        L = np.minimum(L, np.asarray(extra, float)[ok])
    j = h >= 300; zz = h[j]; ww = np.gradient(zz); lo = h[:-1]
    cl = np.concatenate([np.zeros((*X.shape[:2], 1)), np.cumsum(L[..., lo >= 300] * 1e-3 * np.diff(zz), -1)], -1)
    T2 = X.copy()
    for rep in range((keep or 1) + bool(final)):
        S = T2[..., j] + cl; T2 = T2.copy()
        for i, m in zip(*np.where((np.diff(S, axis=-1) < -1e-9).any(-1))):   # only refitted members are written back (no round-off elsewhere)
            T2[i, m, j] = isotonic_regression(S[i, m], weights=ww).x - cl[i, m]
        if rep < keep:
            T2 = np.stack([_hand_back(X[i], T2[i]) for i in range(len(X))])
    out[ok] = T2
    return out
