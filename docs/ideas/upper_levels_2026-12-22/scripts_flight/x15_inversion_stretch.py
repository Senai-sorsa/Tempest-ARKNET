"""x14: poleward of 23.5 deg the members promise a T rise from 10 to 300 m of > 2 K (and > 4 K) about half as often as balloons show it, in all classes of promised chance. Repair: a member with rise g gets g' = g + c max(g - g0, 0), by cooling its T below 300 m, most at 10 m, nothing at 300 m. After x10's pairing. c and g0 per belt from OTHER stations (two halves), lowest CRPS of g; tropics untouched.
2019-21, arguments as x10. Rule set before the run (belts 23.5-50 and 50-91 together): |log ratio| of the shares with rise > 2 and > 4 K, summed, at least halved; CRPS of g better by >= .5 % with range below 0; CRPS of T at 10, 50, 100, 200 m none worse by > .1 % with range above 0; Brier of 'rise > 2 K' and 'calm and rise > 2 K' both better."""
import sys, os, io, contextlib
F_ = os.path.dirname(os.path.abspath(__file__)); assert sys.argv[1] == "b5", "2022-23 belongs to the judge"; FORM = sys.argv[4:]
with contextlib.redirect_stdout(io.StringIO()): exec(open(os.path.join(F_, "x10_ground_link_pairing.py"), encoding="utf8").read())
def crps(x, y): x = np.sort(x, 1); n = x.shape[1]; return np.abs(x - y[:, None]).mean(1) - (x * (2 * np.arange(1, n + 1) - n - 1)).sum(1) / n ** 2
Tm, Ty = Z[:, :, 2].astype(float), Y[:, 2].astype(float); i3 = ixg(300); gm, gy = Tm[..., i3] - Tm[..., 0], Ty[:, i3] - Ty[:, 0]; ws = np.hypot(Z[:, :, 0, 0].astype(float), Z[:, :, 1, 0].astype(float)); wo = np.hypot(Y[:, 0, 0].astype(float), Y[:, 1, 0].astype(float))
good = np.isfinite(gy) & np.isfinite(wo) & np.isfinite(Ty[:, :i3]).all(1); add_ = np.zeros_like(gm); st = lambda g, c_, g0: c_ * np.maximum(g - g0, 0)
print("form", FORM)
for h_ in (0, 1):
    for b in ((1,), (2,)) if not os.environ.get('ONE') else ((1, 2),):   # ONE=1: the one repair, a single setting for both belts
        fit, use = good & (half != h_) & np.isin(bel, b), (half == h_) & np.isin(bel, b)
        s_, c_, g0 = min((crps(gm[fit] + st(gm[fit], c_, g0), gy[fit]).mean(), c_, g0) for c_ in np.arange(0, 2.01, .1) for g0 in np.arange(-3, 3.1, .5)); add_[use] = st(gm[use], c_, g0); print(f"half {h_} belt {b}: c {c_:.1f} g0 {g0:+.1f}, fit gain {100 * (s_ / crps(gm[fit], gy[fit]).mean() - 1):+.2f} %")
T2 = Tm.copy(); T2[..., :i3] -= add_[..., None] * (1 - (H[:i3] - H[0]) / (H[i3] - H[0])); g2 = T2[..., i3] - T2[..., 0]
m = good & (bel > 0); sc = pd.factorize(GSTA)[0]; rng = np.random.default_rng(0); n = sc.max() + 1; W_ = np.stack([np.bincount(rng.integers(0, n, n), minlength=n) for _ in range(1000)])[:, sc[m]]
def line(name, a, b): r = 100 * (b.sum() / a.sum() - 1); lo_, hi_q = np.quantile(100 * (W_ @ b / (W_ @ a) - 1), [.025, .975]); print(f"  {name:28s} {r:+.2f} % [{lo_:+.2f}, {hi_q:+.2f}]"); return r, lo_, hi_q
e0 = e1 = 0
for t in (2, 4): o, a, b = (gy[m] > t).mean(), (gm[m] > t).mean(), (g2[m] > t).mean(); e0 += abs(np.log(a / o)); e1 += abs(np.log(b / o)); print(f"  rise > {t} K: balloons {o:.3f} before {a:.3f} after {b:.3f}")
G = line("CRPS of the rise", crps(gm[m], gy[m]), crps(g2[m], gy[m])); TL = [line(f"CRPS T {H[k]:.0f} m", crps(Tm[m][..., k], Ty[m, k]), crps(T2[m][..., k], Ty[m, k])) for k in range(i3)]
bs = lambda p, o: (p.mean(1) - o) ** 2; B1 = line("Brier rise > 2 K", bs(gm[m] > 2, gy[m] > 2), bs(g2[m] > 2, gy[m] > 2)); oo = (wo[m] < 2) & (gy[m] > 2); B2 = line("Brier calm and rise > 2 K", bs((ws[m] < 2) & (gm[m] > 2), oo), bs((ws[m] < 2) & (g2[m] > 2), oo))
R = [e1 <= e0 / 2, G[0] <= -.5 and G[2] < 0, not any(t[0] > .1 and t[1] > 0 for t in TL), B1[0] < 0 and B2[0] < 0]; print(f"shares |log ratio| {e0:.2f} -> {e1:.2f}; rules", R, "PASS" if all(R) else "FAIL")
