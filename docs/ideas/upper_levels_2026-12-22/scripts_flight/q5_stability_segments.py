"""Second form of the new fine temperature detail (q4 = drawn from tables; warm peaks 20 % weak, unstable layers x1.2-1.35). Here REAL segments are laid in:
each model segment gets the stability shape (50 m layers, departure from the segment mean) of a real 2017-18 segment of the same band and length, picked among
NC random ones of nearly the same mean stability as the one whose wind shear pattern is closest to the DRAWN shear pattern. Every model height keeps its value.
Tuning: library 2017, tested on 2018. Judge once: library 2017-18, sondes of 2019, two seeds, rules of q4 (unchanged). Usage: python q5_... [judge NC WS]"""
import sys
_a = sys.argv[1:]
exec(open("docs/ideas/upper_levels_2026-12-22/scripts_flight/q4_stability_detail.py", encoding="utf8").read().split('\nif __name__')[0])
SEGS = [k for k in range(len(H) - 1) if CNT[k] > 1]


def pat(w): return np.log(np.maximum(w, .5))


def library(X):
    s, w = lay(X[:, 0], X[:, 1], X[:, 2]); P = {}
    for b in range(3):
        for c in sorted({CNT[k] for k in SEGS if sg.BAND_OF_SEG[k] == b}):
            ks = [k for k in SEGS if sg.BAND_OF_SEG[k] == b and CNT[k] == c]
            S = np.concatenate([s[:, LS == k] for k in ks]); W = np.concatenate([w[:, LS == k] for k in ks]); m = S.mean(1); o = np.argsort(m)
            P[b, c] = (m[o], (S - m[:, None])[o], pat(W)[o])
    return P


def draw5(P, u, v, Tl, rng, NC, WS):
    """NC candidates out of the WS nearest in mean stability"""
    n = len(u); s, w = lay(u, v, Tl); d = np.zeros((n, NL))
    for k in SEGS:
        i = LS == k; m, S, W = P[sg.BAND_OF_SEG[k], CNT[k]]; q = pat(w[:, i]); j = np.searchsorted(m, s[:, i].mean(1)); ws = min(WS, len(m) // 4)
        c = np.clip(j[:, None] + rng.integers(-ws, ws + 1, (n, NC)), 0, len(m) - 1); best = ((W[c] - q[:, None]) ** 2).sum(2).argmin(1); d[:, i] = S[c[np.arange(n), best]]
    t = np.c_[np.zeros(n), np.cumsum(d * .05, 1)]
    return Tl + np.stack([np.interp(FINE, ZC, r) for r in t])


def run5(P, X, la, mo, seed, NC, WS):
    t = tst(X[:, 0], X[:, 1], X[:, 2]); Tl = sg._node_interp(X[:, 2]); u, v = srv((X[:, :2], la, mo, X[:, 2][:, sg.NODE]), [.5, .4, .2], [0, .8, .8], seed)
    T = draw5(P, u, v, Tl, np.random.default_rng([seed, 109]), NC, WS); print(f" NC {NC} WS {WS} | largest change at a model height {np.abs(T - Tl)[:, sg.NODE][:, np.asarray(H)[:len(sg.NODE)] >= 50].max():.1e} K")
    return table("new", tst(u, v, T), t)


if __name__ == "__main__":
    if not _a:
        X, la, mo = load([2017]); P = library(X); Y = load([2018]); print("library", len(X), "test 2018", len(Y[0]), {k: len(v[0]) for k, v in P.items()})
        for NC, WS in ((1, 100), (10, 100), (40, 100), (40, 400)): print(run5(P, *Y, 5, NC, WS))
    else:
        NC, WS = int(_a[1]), int(_a[2]); X, la, mo = load([2017, 2018]); P = library(X); Y = load([2019]); print("library", len(X), "JUDGE 2019", len(Y[0]))
        print("PASS" if all([run5(P, *Y, s, NC, WS) for s in (6, 7)]) else "FAIL")
