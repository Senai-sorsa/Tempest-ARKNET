"""S4c one repair of the tail (s4b: 99 % point of the largest shear 15 against 20 m/s per km). usage: s4c_heartbeat.py <gs dir> <sw dir>
sheet3 = sheet2 with a random wave size per column, exp(t g - t^2), g normal. t from SABER T 2016-21 only: spread of the per-column mean square of the
2 km second difference of T beyond what a fixed size gives (simulated with the same smooth part, wave and noise). No rocket number.
RULE as in s4b (1): 50, 90, 99 % points within 10 % of the rockets, 3-7 % of rockets above their members' 95 % point; and CRPS of the largest change no
worse than sheet2 (CI upper < +.5 %). Also: log score and share per season reported."""
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()): from s4_dev import *
rng = np.random.default_rng(8); D2 = np.concatenate(acc[1])[:, :KM - 2]; D2 = D2[np.isfinite(D2).all(1)]; D2 = D2 - np.median(D2, 0); sc = np.sqrt(rob(D2)); q = np.log(((D2 / sc) ** 2).mean(1))
smT = np.sqrt(np.maximum(TOT - np.diag(W_T2) - nT ** 2, 1e-2)); ch = lambda C: np.linalg.cholesky(C + 1e-6 * np.eye(len(C))).T
def sim(t, n=30000):
    x = (rng.standard_normal((n, 21)) @ ch(RT)) * smT + rng.standard_normal((n, 21)) * nT + rng.standard_normal((n, 21)) @ ch(W_T2) * np.exp(t * rng.standard_normal(n) - t * t)[:, None]; d = (x[:, 2:] - 2 * x[:, 1:-1] + x[:, :-2])[:, :KM - 2]; return np.log(((d / np.sqrt(rob(d))) ** 2).mean(1))
iq = lambda x: np.subtract(*np.percentile(x, [84, 16])); gr = np.arange(0, 1.21, .1); v = [iq(sim(t)) for t in gr]; t3 = float(np.interp(iq(q), v, gr))
print("spread (16-84 %%) of log column size: SABER %.2f, fixed size %.2f -> t = %.2f (rocket fits gave .56 .58 for u, .38 for v)" % (iq(q), v[0], t3))
M = 40; Dn = lambda x: np.hypot(x[..., 1:K] - x[..., :K - 1], x[..., K + 1:] - x[..., K:-1]) / 2.; mu = np.concatenate([mean(r, 1)[te][:, :K], mean(r, 2)[te][:, :K]], 1); my = Dn(mu + np.concatenate([E[1][te][:, :K], E[2][te][:, :K]], 1)).max(1)
fm = lambda x: " ".join("%5.1f" % v for v in np.percentile(x, (50, 90, 99))); nz = np.tile(NOISE[:K], 2); CR = {}; print("largest 2 km wind change, m/s per km, 50 / 90 / 99 %, rockets", fm(my)); HI = {}
for nm, t in (("sheet2", 0.), ("sheet3", t3)):
    A, B = np.zeros((len(te), M)), np.zeros((len(te), M))
    for q_ in np.array_split(np.arange(len(te)), 6):
        ix = te[q_]; X = mu[q_][:, None].repeat(M, 1); z = np.exp(t * rng.standard_normal((len(ix), M, 1)) - t * t)
        for j, i in enumerate((1, 2)): X[..., j * K:(j + 1) * K] += S5r[i][ix][:, None, :K] * (rng.standard_normal((len(ix), M, K)) @ ch(shape(*RS[i][:2])[:K, :K])) + z * (rng.standard_normal((len(ix), M, K)) @ ch(W_s2[:K, :K]))
        B[q_] = Dn(X).max(2); A[q_] = Dn(X + nz * rng.standard_normal(X.shape)).max(2)
    s = np.sort(A, 1); CR[nm] = np.abs(s - my[:, None]).mean(1) - ((2 * np.arange(1, M + 1) - M - 1) * s).sum(1) / (M * (M - 1)); HI[nm] = my > np.percentile(A, 95, 1); print("  %-7s with rocket noise %s | without %s | rockets above the members' 95 %% point %.1f %%" % (nm, fm(A), fm(B), 100 * HI[nm].mean()))
print("  CRPS sheet3 against sheet2 %.2f [%.2f, %.2f]" % boot_ratio(CR["sheet3"], CR["sheet2"], clu[te])); w_ = win[te]
for a, b, c in ((-1, -.25, "summer"), (-.25, .25, "between"), (.25, 1.01, "winter")): g = (w_ >= a) & (w_ < b); print("  %-8s n %4d rockets above 95 %% point: sheet2 %.1f sheet3 %.1f %%" % (c, g.sum(), 100 * HI["sheet2"][g].mean(), 100 * HI["sheet3"][g].mean()))
