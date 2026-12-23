"""Does the re-pairing of x3 (s1.207; its cost looks above 1 km only) harm links near the ground: calm wind with a strong inversion, low jets above stable air? 2019-21, forms as x3's arguments.
Within-case link: mean over cases of (balloon or member rank among the case's members, centred) products, so weather regime differences between cases do not count. Balloon ranks from the members BEFORE the repair for all.
Pairs: 10 m speed / T gain 10-300 m; wind change 10-300 m / T gain 10-300 m; wind change 300-1000 m / T gain 300-1000 m; 10 m speed / lapse 1-3 km; 10 m speed / T at 10 m.
Rule set before the run: the mean |link error| over pairs and belts not larger than before by > .02, no single one larger by > .05."""
import sys, os, io, contextlib
F_ = os.path.dirname(os.path.abspath(__file__)); assert sys.argv[1] == "b5", "2022-23 belongs to the judge"; FORM = sys.argv[4:]
with contextlib.redirect_stdout(io.StringIO()): exec(open(os.path.join(F_, "x3_pair_columns.py"), encoding="utf8").read())
ix = lambda h: int(np.argmin(abs(H - h)))
def feats(Q):
    u, v, T = (Q[..., j, :].astype(float) for j in range(3)); s = np.hypot(u[..., 0], v[..., 0]); d = lambda a, b: np.hypot(u[..., ix(b)] - u[..., ix(a)], v[..., ix(b)] - v[..., ix(a)]); g = lambda a, b: T[..., ix(b)] - T[..., ix(a)]
    return {"10 m speed / T gain to 300 m": (s, g(10, 300)), "wind change / T gain 10-300 m": (d(10, 300), g(10, 300)), "wind change / T gain 300-1000 m": (d(300, 1000), g(300, 1000)), "10 m speed / T gain 1-3 km": (s, g(1000, 3000)), "10 m speed / 10 m T": (s, T[..., 0])}
A, B0, T_ = feats(Z), feats(X0), feats(Y); rk = lambda x, ref: (x[:, :, None] > ref[:, None]).mean(-1) + .5 * (x[:, :, None] == ref[:, None]).mean(-1) - .5
E0, E1 = [], []; print("cases", len(c), "form", FORM)
for k in T_:
    f = lambda F_x: 12 * (rk(F_x[0], B0[k][0]) * rk(F_x[1], B0[k][1])).mean(1); lb, la_, ly = f(B0[k]), f(A[k]), f(tuple(t[:, None] for t in T_[k]))
    for l, h in BL:
        m = (al >= l) & (al < h); se = ly[m].std() / np.sqrt(m.sum()); p, q, r = lb[m].mean(), la_[m].mean(), ly[m].mean(); E0.append(abs(p - r)); E1.append(abs(q - r)); print(f"  {k:32s} belt {l}-{h}: before {p:+.2f} after {q:+.2f} balloons {r:+.2f} (+-{se:.2f})")
E0, E1 = map(np.array, (E0, E1)); print(f"mean |link error| {E0.mean():.3f} -> {E1.mean():.3f}, largest single rise {(E1 - E0).max():+.3f}", "PASS" if E1.mean() - E0.mean() <= .02 and (E1 - E0).max() <= .05 else "FAIL")
