"""Does the re-pairing of x3 (s1.207) harm loads that need wind AND density together? 2019-21, forms as x3's arguments.
Fair CRPS after against before, and calibration (share of balloons above the members' 95 % level): peak side pressure .5 rho |V|^2 1-18 km and its height, peak dynamic pressure of a climb (speed 12 sqrt(z) m/s, capped at 600) with the wind along the path (east, north), mean of rho |V| 8-14 km, link of wind speed and density.
This set holds no surface pressure, so one fixed value (1000 hPa) for members and balloons; pressure above it from the T column. Rule set before the run: no line worse by > .3 % with range above 0."""
import sys, os, io, contextlib
F_ = os.path.dirname(os.path.abspath(__file__)); assert sys.argv[1] == "b5", "2022-23 belongs to the judge"; FORM = sys.argv[4:]
with contextlib.redirect_stdout(io.StringIO()): exec(open(os.path.join(F_, "x3_pair_columns.py"), encoding="utf8").read())
PS, py = np.full(X0.shape[:2], 1e5), np.full(len(X0), 1e5)
KK = H >= 1000; zc = H[KK]; vr = np.minimum(12 * np.sqrt(zc), 600.)
def loads(Q, ps):
    u, v, T = (Q[..., j, :].astype(float) for j in range(3)); w = np.diff(H); p = ps[..., None] * np.exp(-34.163 * np.concatenate([np.zeros(T.shape[:-1] + (1,)), np.cumsum(w * .5e-3 * (1 / T[..., 1:] + 1 / T[..., :-1]), -1)], -1)); rho = (p / (287.05 * T))[..., KK]; u, v = u[..., KK], v[..., KK]; s = np.hypot(u, v); q = .5 * rho * s ** 2; m = (zc >= 8000) & (zc <= 14000)
    return {"peak side pressure": q.max(-1), "height of it": zc[q.argmax(-1)], "climb peak, east": (.5 * rho * (vr + u) ** 2).max(-1), "climb peak, north": (.5 * rho * (vr + v) ** 2).max(-1), "mean rho V 8-14 km": (rho * s)[..., m].mean(-1)}
A, Bf, T_ = loads(Z, PS), loads(X0, PS), loads(Y, py); fin = np.isfinite(py) & np.isfinite(PS).all(1)
print("cases", fin.sum(), "form", FORM)
for k in T_:
    a, b = crps(A[k][fin], T_[k][fin]), crps(Bf[k][fin], T_[k][fin]); P, Q = (np.array([v[st[fin] == s_].sum() for s_ in us]) for v in (a, b)); w = 100 * (P[bt].sum(1) / Q[bt].sum(1) - 1); hi95 = [(T_[k][fin] > np.quantile(q[k][fin], .95, axis=1)).mean() for q in (Bf, A)]
    print(f"  {k:22s} {100 * (P.sum() / Q.sum() - 1):+6.2f} % [{np.quantile(w, .025):+.2f},{np.quantile(w, .975):+.2f}] | above the 95 % level: before {hi95[0]:.3f} after {hi95[1]:.3f}")
