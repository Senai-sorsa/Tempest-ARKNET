"""Does the near-ground link repair of x10 make the CHANCE of joint pad events better? 2019-21, weights from other stations, arguments as x10. Brier score of members after against before; range from resampling stations.
Events: calm (10 m speed < 2 m/s) with T rise 10-300 m > 2 K; the same > 4 K; wind change 10-300 m > 8 m/s with T rise > 2 K; wind change 300-1000 m > 8 m/s with T rise 300-1000 m > 0 K; 10 m speed > 8 m/s with 10 m T below the members' 20 % level.
Rule set before the run: mean change over the events <= -1 % and no event worse with its range above 0 = PASS."""
import sys, os, io, contextlib
F_ = os.path.dirname(os.path.abspath(__file__)); assert sys.argv[1] == "b5", "2022-23 belongs to the judge"; FORM = sys.argv[4:]
with contextlib.redirect_stdout(io.StringIO()): exec(open(os.path.join(F_, "x10_ground_link_pairing.py"), encoding="utf8").read())
q20 = np.quantile(X0[:, :, 2, 0].astype(float), .2, axis=1)
def ev(Q, cold):
    w, t = gfeats(Q); return np.stack([(w[..., 0] < 2) & (t[..., 0] > 2), (w[..., 0] < 2) & (t[..., 0] > 4), (w[..., 1] > 8) & (t[..., 1] > 2), (w[..., 2] > 8) & (t[..., 2] > 0), (w[..., 0] > 8) & (t[..., 4] < cold)], -1).astype(float)
wy_, ty_ = gfeats(Y); ok_ = np.isfinite(np.concatenate([wy_, ty_], -1)).all(-1); o_ = ev(Y, q20); p0, p1 = ev(X0, q20[:, None]).mean(1), ev(Z, q20[:, None]).mean(1)
sc, _ = pd.factorize(GSTA); rng = np.random.default_rng(0); n = sc.max() + 1; W_ = np.stack([np.bincount(rng.integers(0, n, n), minlength=n) for _ in range(1000)])[:, sc] * ok_
print("cases", ok_.sum(), "stations", n, "form", FORM); d_ = []; bad = 0
for k, s_ in enumerate(["calm, T rise > 2 K", "calm, T rise > 4 K", "low shear > 8, T rise > 2 K", "300-1000 m shear > 8, T rise > 0", "windy 10 m and cold"]):
    a, b = ((p[:, k] - o_[:, k]) ** 2 for p in (p0, p1)); a, b = np.where(ok_, a, 0), np.where(ok_, b, 0); r = 100 * (b.sum() / a.sum() - 1); B_ = 100 * (W_ @ b / (W_ @ a) - 1); lo_, hi_q = np.quantile(B_, [.025, .975]); d_.append(r); bad += lo_ > 0
    print(f"  {s_:34s} share seen {o_[ok_, k].mean():.3f} members before {p0[ok_, k].mean():.3f} after {p1[ok_, k].mean():.3f}; Brier {r:+.2f} % [{lo_:+.2f}, {hi_q:+.2f}]")
print(f"mean change {np.mean(d_):+.2f} %", "PASS" if np.mean(d_) <= -1 and not bad else "FAIL")
