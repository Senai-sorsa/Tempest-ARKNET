"""What is a correct width worth in the any-date mode above 34 km? Usage: a3_width.py <fitcols> <coldir> <rocket_served2.npz>
Outcome distribution = equal mixture of 51 normals (F1a mean + curve, F1a sd) from other years' columns; closed-form mixture CRPS with same-column pairs left out, exact PIT.
Extra noise sd t(level, |lat| 0-25/25-50/50-90, winter/other) from variance matching. T: fit SABER 2016-2021 (own year left out) -> judge SABER DEV and lidar DEV.
u, v: fit on half of the rocket stations -> judge the other half, both ways. Arms: t (noise), t and mean shift not used (means stay). Reference arm "scale" = F1a sd x one factor per level.
RULE (before the run): PASS if t lowers CRPS 36-70 km with the CI below 0 on SABER DEV AND lidar DEV (T), or on both station halves (winds), and 90 % coverage in 0.85-0.95 in >= 3 of 4 bands
on each judge. >= 5 % = breakthrough size. If the coverage is right and the CRPS is a tie: a safety gain only, reported as such (row as an opt-in)."""
import glob, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
import torch
torch.set_num_threads(2); DF, DR, RK = sys.argv[1:4]; B = uf.load(); CR = np.load(os.path.join(HERE, "..", "scripts_wind_referee", "curve_fit.npz"))["curve"]
MD = np.array([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334])
def mix(dr):
    F = [np.load(f) for f in sorted(glob.glob(os.path.join(dr, "c_*.npz")))]; ID = np.concatenate([f["id"] for f in F]); X = np.concatenate([f["X"] for f in F]); P = F[0]["P"]
    o = np.lexsort((ID[:, 2], ID[:, 1], ID[:, 0])); X, ID = X[o], ID[o]; n = len(P); assert len(X) == 51 * n and (ID[::51, 0] == np.arange(n)).all(); p = P[ID[:, 0]]; m = (p[:, 4] // 3).astype(int)
    d = dict(X=np.nan_to_num(X), lat=p[:, 2], lon=p[:, 3], hour=p[:, 5] * 12., month=m, doy=(p[:, 4] % 3 * 10 + MD[m]).astype(int), year=np.full(len(X), 2015)); M, V = [], []
    for a in range(0, len(X), 20000): _, mu, s = uf.predict(B, {k: v[a:a + 20000] for k, v in d.items()}); M.append(mu.astype(np.float32)); V.append(s.astype(np.float32))
    M, V = np.concatenate(M), np.concatenate(V); M[:, 0] += CR; return P, M.reshape(n, 51, 3, 21), V.reshape(n, 51, 3, 21), ID[:, 1].reshape(n, 51)
def A(m, s): z = m / s; return 2 * s * torch.exp(-.5 * z * z) / 2.5066283 + m * torch.erf(z / 1.41421356)
def score(m, s, y, w):                                     # m, s (n, 51, 21), y (n, 21), w (n, 51) 0/1 -> CRPS, PIT
    C, U = [], []
    for a in range(0, len(y), 250):
        mt, st, yt, wt = (torch.tensor(np.asarray(q[a:a + 250]), dtype=torch.float32) for q in (m, s, y, w)); N = wt.sum(1)[:, None]; W = wt[:, :, None] * wt[:, None] * (1 - torch.eye(51))
        d = mt - yt[:, None]; one = (A(d, st) * wt[..., None]).sum(1) / N; U.append(((.5 * (1 - torch.erf(d / st / 1.41421356))) * wt[..., None]).sum(1) / N)
        two = (A(mt[:, :, None] - mt[:, None], torch.sqrt(st[:, :, None] ** 2 + st[:, None] ** 2)) * W[..., None]).sum((1, 2)) / (N * (N - 1)); C.append(one - .5 * two)
    return torch.cat(C).numpy(), torch.cat(U).numpy()
def cell(P):
    lat = P[:, 2]; win = np.isin((P[:, 4] // 3 + 6 * (lat < 0)) % 12, [10, 11, 0, 1, 2, 3]); return np.digitize(abs(lat), [25, 50]) * 2 + win
def fit(c, m, s, y, w):
    N = w.sum(1)[:, None]; mu = (m * w[..., None]).sum(1) / N; ev = (((m - mu[:, None]) ** 2) * w[..., None]).sum(1) / (N - 1) * (1 + 1 / N); sv = (s ** 2 * w[..., None]).sum(1) / N; r2 = (y - mu) ** 2
    t = np.zeros((6, 21)); f = np.ones((6, 21))
    for q in range(6):
        g = c == q
        if g.sum() < 60: continue
        b = np.nanmean(y[g] - mu[g], 0); need = np.nanmean(r2[g], 0) - b ** 2 - ev[g].mean(0) - sv[g].mean(0); k = np.array([.25, .5, .25]); need = np.convolve(np.pad(need, 1, "edge"), k, "valid"); t[q] = np.sqrt(np.maximum(need, 0))
        f[q] = np.sqrt(np.maximum(np.nanmean(r2[g], 0) - b ** 2, 1e-3) / (ev[g].mean(0) + sv[g].mean(0)))
    return t, f
def judge(name, c, m, s, y, w, day, t, f):
    mu = (m * w[..., None]).sum(1, keepdims=True) / w.sum(1)[:, None, None]; res = dict(base=score(m, s, y, w), noise=score(m, np.sqrt(s ** 2 + t[c][:, None] ** 2), y, w), stretch=score(mu + (m - mu) * f[c][:, None], s * f[c][:, None], y, w))
    for h in BANDS + [(36, 70)]:
        k = bi(*h); out = []
        for a, (C, U) in res.items():
            r = boot_ratio(np.nanmean(C[:, k], 1), np.nanmean(res["base"][0][:, k], 1), day); g = np.isfinite(y[:, k]); u = U[:, k][g]; out.append(f"{a} {np.nanmean(C[:, k]):.2f}" + ("" if a == "base" else f" ({r[0]:+.1f} [{r[1]:+.1f},{r[2]:+.1f}] %)") + f" in90 {((u > .05) & (u < .95)).mean():.3f}")
        print(f"  {name} n {len(y)} {h[0]}-{h[1]} km: " + " | ".join(out), flush=True)
ok = lambda y: np.where((y > 150) & (y < 330), y, np.nan)
P, M, V, Y = mix(DF); s = load("saber", 2016, 2021); k = P[:, 1].astype(int); y = ok(s["y"][k]); w = (Y != s["year"][k][:, None]).astype(float); c = cell(P); t, f = fit(c, M[:, :, 0], V[:, :, 0], y, w)
print("T extra sd (K), rows |lat| 0-25/25-50/50-90 x other/winter, levels", ZO[::3]); print(t[:, ::3].round(1)); print("stretch", f[:, ::3].round(2)); np.savez(os.path.join(DR, "width_T.npz"), t=t, f=f, z=ZO)
judge("fit SABER 2016-21", c, M[:, :, 0], V[:, :, 0], y, w, s["day"][k], t, f)
P, M, V, Y = mix(DR); c = cell(P); W = np.ones((len(P), 51))
for kind, q in (("saber", 0), ("lidar", 1)):
    s = load(kind, 2022, 2023); i = np.where(P[:, 0] == q)[0]; k = P[i, 1].astype(int); y = ok(s["y"][k]); judge(kind + " DEV T", c[i], M[i, :, 0], V[i, :, 0], y, W[i], s["day"][k], t, f)
    t2, _ = fit(c[i], M[i, :, 0], V[i, :, 0], y, W[i]); print("   extra sd this judge itself asks for"); print(t2[:, ::3].round(1))
r = np.load(RK); sl = np.clip(np.floor(r["doy"].astype(float) / 365.25 * 36).astype(int), 0, 35); hh = (r["hour"] >= 6) & (r["hour"] < 18); i0 = np.where(P[:, 0] == 2)[0]; key = {tuple(np.round(P[a, 2:6], 1)): a for a in i0}
i = np.array([key[tuple(np.round([float(np.round(a, 1)), float(np.round(b, 1)), g, e], 1))] for a, b, g, e in zip(r["lat"], r["lon"], sl, hh)]); sb = np.sort(np.random.default_rng(0).permutation(len(i))[:8000]); i = i[sb]; day = (r["year"].astype(int) * 100 + r["month"])[sb]
us, cnt = np.unique(r["st"][sb], return_counts=True); us = us[np.argsort(-cnt)]; half = np.isin(r["st"][sb], us[::2])
for v, nm in ((1, "u"), (2, "v")):
    y = r["Y"][sb][:, v - 1].astype(float)
    for a, b, lab in ((half, ~half, "B"), (~half, half, "A")):
        t, f = fit(c[i[a]], M[i[a], :, v], V[i[a], :, v], y[a], W[i[a]]); print(nm, "extra sd m/s fitted on the other half", lab); print(t[:, ::3].round(1)); judge(f"rockets {nm} half {lab}", c[i[b]], M[i[b], :, v], V[i[b], :, v], y[b], W[i[b]], day[b], t, f)
