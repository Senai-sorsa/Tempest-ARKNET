"""Does the re-pairing of x3 (s1.207) turn the losses of x4 into wins? Fair Brier score of 'Ri < x' per 500 m layer and fair CRPS of their number per profile, before and after the repair.
Usage: as x3. b5: after against before only. dev: ONLY form A (its one look on 2022-23 is spent; form B stays unseen for the judge), also against Earth-GRAM 2016 / 2026 and station climatology. RATIOS ONLY. Report line, no rule: a loss of x4 counts as removed if its range no longer lies above 0."""
import sys, os
F_ = os.path.dirname(os.path.abspath(__file__)); assert sys.argv[1] == "b5" or sys.argv[4:7] == ["k15f", ".5", ".9"], "form B must not be looked at on dev"
WHICH = sys.argv[1]; import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open(os.path.join(F_, "x3_pair_columns.py"), encoding="utf8").read())
KK = lo >= 1000; km = lo[KK] / 1000; DZ = np.diff(H)
def RI(Q):
    u, v, T = Q[..., 0, :].astype(float), Q[..., 1, :].astype(float), Q[..., 2, :].astype(float); S2 = (np.diff(u, axis=-1) ** 2 + np.diff(v, axis=-1) ** 2) / DZ ** 2
    return (9.80665 / (.5 * (T[..., 1:] + T[..., :-1])) * (np.diff(T, axis=-1) / DZ + .0098) / np.maximum(S2, 1e-10))[..., KK]
RY_ = RI(Y); RR = {"before": RI(X0), "after": RI(Z)}
if WHICH == "dev":
    for a, f in {"GRAM 2016": "dev_gram", "GRAM 2026": "dev_gram26m", "climatology": "dev_clim"}.items():
        q = np.load(f"data/kit/rebuild/{f}.npz"); i = {k: n for n, k in enumerate(q["case"].astype(str))}; ix = np.array([i.get(str(k), -1) for k in c.case]); RR[a] = RI(np.stack([np.where((ix >= 0)[:, None, None], q[v][ix].astype(float), np.nan) for v in "uvT"], 2))
def brier(r, x):
    ok = np.isfinite(r); n = ok.sum(1); p = np.where(ok, r < x, 0).sum(1) / np.maximum(n, 1); return np.where(n >= 20, (p - (RY_ < x)) ** 2 - p * (1 - p) / np.maximum(n - 1, 1), np.nan)
def ratio(a, b):
    ok = np.isfinite(a) & np.isfinite(b); P, Q = (np.array([np.where(ok, v, 0)[st == k].sum() for k in us]) for v in (a, b)); w = 100 * (P[bt].sum(1) / Q[bt].sum(1) - 1); l, h = np.quantile(w, [.025, .975])
    return f"{100 * (P.sum() / Q.sum() - 1):+6.1f} [{l:+.1f},{h:+.1f}] {'W' if h < 0 else 'L' if l > 0 else 'T'}"
print(WHICH, "cases", len(c), "stations", len(us), "arguments", sys.argv[4:], W)
for x in (.25, .5, 1.):
    A = {a: brier(r, x) for a, r in RR.items()}
    for a, b in [("after", "before")] + [(p, q) for q in RR if q not in ("before", "after") for p in ("before", "after")]:
        print(f"Ri < {x} {a:6s} vs {b:11s} % | " + " | ".join(f"{p}-{q} km {ratio(A[a][:, (km >= p) & (km < q)], A[b][:, (km >= p) & (km < q)])}" for p, q in ((1, 3), (3, 6), (6, 10), (10, 14), (14, 18))))
