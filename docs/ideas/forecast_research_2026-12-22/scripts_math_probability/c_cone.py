"""Test C: projection on a convex cone. Truth has static energy not falling with height (almost always). The nearest-point map onto a
convex set moves every member closer to any truth inside the set, in squared distance over the column. Members = served net + its copula.
KILL RULE (before the run): useful only if the energy score of the T column falls >= 1 % (CI < 0), no T band CRPS worse by > 0.5 %, and the
unstable share ends within a factor 2 of ERA5. Also printed, as a diagnosis: share of unstable and Ri < 0.25 layers, column top wind and
the largest 1 km shear: CRPS against independent levels, and bias of the member mean."""
import sys, warnings
import numpy as np, fclib as F
from tempest.forecast.modeF_global_eval import lead_bin_index
warnings.simplefilter("ignore", RuntimeWarning)
t = np.load("models/global/modeF_v2_full/tables.npz"); print({k: t[k].shape for k in t.files})
Q = t["C"].astype(float)
CH = Q if np.allclose(np.triu(Q[0], 1), 0) else np.linalg.cholesky(Q + 1e-6 * np.eye(Q.shape[-1]))
B = F.load(2022, months=(1, 7) if "pilot" in sys.argv else (1, 3, 5, 7, 9, 11)); z = F.HEIGHTS.astype(float); dz = np.diff(z); G = 9.80665; g = G / 1004.
good = np.flatnonzero(np.isfinite(B["err"]).all((0, 1, 3)) & np.isfinite(B["obs"]).all((0, 2))); P = good[::5]; M = 40; rng = np.random.default_rng(0)
print("places", len(P), "cases", len(B["valid"]))
w = np.gradient(z); w0 = w / w.sum()


def pava(x):
    """x (n, K) -> weighted non-decreasing least squares fit: max over i <= k of min over j >= k of mean(i..j)"""
    n, K = x.shape; W = np.r_[0, np.cumsum(w)]; S = np.concatenate([np.zeros((n, 1)), np.cumsum(x * w, 1)], 1); out = np.full((n, K), -np.inf)
    for i in range(K):
        a = (S[:, i+1:] - S[:, i:i+1]) / (W[i+1:] - W[i]); out[:, i:] = np.maximum(out[:, i:], np.minimum.accumulate(a[:, ::-1], 1)[:, ::-1])
    return out


def fair(x, y):
    s = np.sort(x, 0); m = len(x); c = (2 * np.arange(1, m + 1) - m - 1).reshape(-1, *[1] * (x.ndim - 1)); return np.abs(x - y).mean(0) - (c * s).sum(0) / (m * (m - 1))


def es(x, y):
    m = len(x); a = np.sqrt(((x - y) ** 2 * w0).sum(-1)).mean(0); return a - .5 * sum(np.sqrt(((x - np.roll(x, k, 0)) ** 2 * w0).sum(-1)).mean(0) for k in range(1, m)) / (m - 1)


def unst(T): return np.diff(T, axis=-1) / dz < -g * 1.0005


def ri(u, v, T):
    N2 = G * np.diff(T + g * z, axis=-1) / dz / (.5 * (T[..., 1:] + T[..., :-1])); S2 = (np.diff(u, axis=-1) ** 2 + np.diff(v, axis=-1) ** 2) / dz ** 2; return N2 < .25 * np.maximum(S2, 1e-8)


zi = np.arange(500, 17001, 500.)


def at(a, h):
    j = np.clip(np.searchsorted(z, h) - 1, 0, 42); f = (h - z[j]) / dz[j]; return a[..., j] * (1 - f) + a[..., j + 1] * f


def sh1(u, v): return np.sqrt((at(u, zi + 1000) - at(u, zi)) ** 2 + (at(v, zi + 1000) - at(v, zi)) ** 2).max(-1)


bands = [(z[:-1] >= lo) & (z[1:] <= hi) for lo, hi in ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18000))]
iT, iu, iv = F.VAR["T"], F.VAR["u"], F.VAR["v"]; k12 = z <= 12000
top = lambda a: np.sqrt(a[..., iu] ** 2 + a[..., iv] ** 2)[..., k12].max(-1)
f = lambda a: [a[..., k].mean() for k in bands]
pc = lambda a, c: "%+.2f [%+.2f,%+.2f]" % tuple(100 * (q - 1) for q in F.boot(a, c))
for i in (0, 2, 4, 9):
    R = {k: [] for k in ("es0", "es1", "c0", "c1", "un0", "un1", "unt", "ri0", "ri1", "rit", "mw", "mwi", "sh", "shi", "mb", "sb", "d0", "d1")}
    b = int(lead_bin_index(np.array([i + 1]))[0])
    for n in range(len(B["valid"])):
        y = B["obs"][n][P].astype(float); m = y + B["err"][n, i][P] + B["mu"][n, i][P]; s = B["sd"][n, i][P]
        e = rng.standard_normal((M, len(P), 176)); x = m + s * (e @ CH[b].T); xi = m + s * e
        T, yT = x[..., iT], y[:, iT]; Tp = pava((T + g * z).reshape(-1, 44)).reshape(T.shape) - g * z
        R["es0"].append(es(T, yT)); R["es1"].append(es(Tp, yT)); R["c0"].append(fair(T, yT)); R["c1"].append(fair(Tp, yT))
        R["d0"].append(((T - yT) ** 2 * w0).sum(-1).mean(0)); R["d1"].append(((Tp - yT) ** 2 * w0).sum(-1).mean(0))
        R["un0"].append(f(unst(T))); R["un1"].append(f(unst(Tp))); R["unt"].append(f(unst(yT)))
        R["ri0"].append(f(ri(x[..., iu], x[..., iv], T))); R["ri1"].append(f(ri(x[..., iu], x[..., iv], Tp))); R["rit"].append(f(ri(y[:, iu], y[:, iv], yT)))
        q, qi, qt = top(x), top(xi), top(y); R["mw"].append(fair(q, qt)); R["mwi"].append(fair(qi, qt)); R["mb"].append(q.mean(0) - qt)
        q, qi, qt = sh1(x[..., iu], x[..., iv]), sh1(xi[..., iu], xi[..., iv]), sh1(y[:, iu], y[:, iv])
        R["sh"].append(fair(q, qt)); R["shi"].append(fair(qi, qt)); R["sb"].append((q.mean(0) - qt) / qt.mean())
    R = {k: np.array(v) for k, v in R.items()}
    print(f"\nday {i+1}: T energy score {pc(R['es1'], R['es0'])}; member-truth squared distance {pc(R['d1'], R['d0'])}")
    print("   T CRPS by band", [pc(R["c1"][..., (z >= lo) & (z <= hi)], R["c0"][..., (z >= lo) & (z <= hi)]) for lo, hi in F.BANDS.values()])
    for a, nm in (("un", "unstable %"), ("ri", "Ri<.25 %")): print("  ", nm, "members", np.round(100 * R[a+"0"].mean(0), 2), "projected", np.round(100 * R[a+"1"].mean(0), 2), "ERA5", np.round(100 * R[a+"t"].mean(0), 2))
    print(f"   top wind 0-12 km: copula vs independent {pc(R['mw'], R['mwi'])}, bias {R['mb'].mean():+.2f} m/s; largest 1 km shear {pc(R['sh'], R['shi'])}, bias {100*R['sb'].mean():+.0f} %", flush=True)
