"""Is the T step across 34 km (balloon-trained sampler below, F1a above) drawn with the right size? Look only, no rule: it decides whether a repair is worth building.
Truth: SABER T at 34 km and above, the same instant. Members: 24 per row = MERRA-2 input + one common error + own error (w2_noisy.eps), F1a mean + s1.177 curve + s1.179 noise (KCa), 34 km value = the member's own input.
Also: does SABER minus MERRA-2 at 34 km tell the F1a residual above (a link the members lack)? Years 2020-21 (one third), 4 threads."""
import os, sys
os.environ["OMP_NUM_THREADS"] = "4"
D_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(D_, "..", "scripts_any_date"), os.path.join(D_, "..", "scripts_upper_34_80")]
from a5_learned_shape import *
from w2_noisy import eps, S0, S1
B = uf.load(); s = load("saber", 2016, 2019); _, m, sd = predict(s); c = cell(s["lat"], s["month"].astype(int)); r = (ok(s["y"]) - m[:, 0] - CR) / sd[:, 0]
mm = np.stack([np.nanmean(r[c == q], 0) for q in range(6)]); r = r - mm[c]; KG = cov(r); L = np.stack([chol(.8 * cov(r[c == q]) + .2 * KG) for q in range(6)])
t = {k: v[::3] for k, v in load("saber", 2020, 2021).items()}; n = len(t["lat"]); rng = np.random.default_rng(3); ramp = np.linspace(0, 1, 9); M = 24
Y = np.c_[ok(t["T"][:, 0].astype(float)), ok(t["y"])]; ct = cell(t["lat"], t["month"].astype(int)); X0 = t["X"].astype(float); com = [eps(rng, n) for _ in range(3)]; E = np.empty((n, M, 22)); T34 = X0[:, 0, uf.K34]
_, m0, s0 = predict(t); res = ok(t["y"]) - m0[:, 0] - CR - mm[ct] * s0[:, 0]
for k in range(M):
    X = X0.copy()
    for i, v in enumerate("tuv"): X[:, i, :9] += (com[i] + eps(rng, n)) * (S0[v] + (S1[v] - S0[v]) * ramp)
    _, mu, sg = uf.predict(B, dict(t, X=X, month=t["month"].astype(int), hour=t["hour"].astype(float))); E[:, k, 0] = X[:, 0, uf.K34]; E[:, k, 1:] = mu[:, 0] + CR + sg[:, 0] * np.einsum("nj,nlj->nl", rng.standard_normal((n, 21)), L[ct])
E[:, :, 1:] = adjust(E[:, :, 1:]) if "adjust" in globals() else E[:, :, 1:]
d = Y[:, 0] - T34; print("n", n, "| SABER minus MERRA-2 T at 34 km: mean %.2f sd %.2f K" % (np.nanmean(d), np.nanstd(d)), "by cell", [f"{np.nanmean(d[ct==q]):+.1f}/{np.nanstd(d[ct==q]):.1f}" for q in range(6)])
print("its correlation with the F1a residual at 36, 38, 40, 44, 50, 60 km:", [round(float(np.corrcoef(d[g], res[g, j])[0, 1]), 2) for j in (0, 1, 2, 4, 7, 12) for g in [np.isfinite(d) & np.isfinite(res[:, j])]])
h = np.r_[34, ZO / 1000]
for l in (1, 2, 4):
    print(f"-- step over {2*l} km: height, seen sd of (step - member mean), drawn sd, ratio drawn/seen, share of rows inside 5-95 % (24 perfect: .831), CRPS")
    for a in range(0, 5):
        dy = Y[:, a + l] - Y[:, a]; dE = E[:, :, a + l] - E[:, :, a]; g = np.isfinite(dy); e = (dy - dE.mean(1))[g]; lo, hi = np.quantile(dE[g], [.05, .95], 1)
        print(f"   {h[a]:.0f}: bias {e.mean():+.2f} seen {e.std():.2f} drawn {np.sqrt(dE[g].var(1, ddof=1).mean()):.2f} ratio {np.sqrt(dE[g].var(1, ddof=1).mean()*(1+1/M))/e.std():.2f} inside {np.mean((dy[g]>=lo)&(dy[g]<=hi)):.3f} | ratio by cell", [round(float(np.sqrt(dE[g & (ct == q)].var(1, ddof=1).mean() * (1 + 1/M)) / np.std((dy - dE.mean(1))[g & (ct == q)])), 2) for q in range(6)])
