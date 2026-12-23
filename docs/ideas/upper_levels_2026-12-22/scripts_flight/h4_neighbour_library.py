"""Site library from a NEIGHBOUR balloon station (h3 used the site's own balloons). The nearest non-locked station with a past, in distance rings; the case's own station is never used. Settings frozen from h3 (join 2500 m, nearest 5, all members); no choice is made here.
Question: up to which distance does a neighbour's library still help the 1 km temperature change below 1 km? Useful = -5 % or better with CI below 0 and no band worse."""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, earthgram_global as EG, os; from tempest.geo.holdout import places
H = np.asarray(EG.heights(), float); K = "data/kit/rebuild/"; V = ("u", "v", "T"); B = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]; bn = ["0-1", "1-5", "5-12", "12-18"]
k1 = np.array([int(np.argmin(abs(H - h - 1000))) for h in H]); okk = abs(H[k1] - H - 1000) < 110
def crps(x, t): x = np.sort(x, 1); N = x.shape[1]; r = (2 * np.arange(1, N + 1) - N - 1)[None, :, None]; return abs(x - t[:, None]).mean(1) - (x * r).sum(1) / (N * (N - 1))
def load(cf, tf, mf, yrs):
    c = pd.read_csv(K + cf); k = c.year.isin(yrs).to_numpy(); z = np.load(K + tf); Y = np.stack([z[v][k] for v in V], 1).astype(float); z = np.load(K + mf + ".npz"); return c[k].reset_index(drop=True), Y, np.stack([z[v][k].astype(np.float32) for v in V], 1)
def library(c, cut, L=20):
    out = [None] * len(c); tc = pd.to_datetime(c.time_utc).to_numpy()
    for s, ix in c.groupby("nb").indices.items():
        if s == "": continue
        z = np.load(f"data/igra_heights/{s}.npz"); t = z["time"]; y = t.astype("M8[Y]").astype(int) + 1970; k = (y <= cut) & (y > cut - L); t = t[k]; x = np.stack([z[v][k][:, :44].astype(np.float32) for v in V], 1); x[x < -9000] = np.nan; x /= 10
        g = np.isfinite(x[:, :, :18]).all((1, 2)); x, t = x[g], t[g]; doy = (t.astype("M8[D]") - t.astype("M8[Y]")).astype(int); hr = (t - t.astype("M8[D]")).astype("m8[h]").astype(int)
        for i in ix:
            d0 = pd.Timestamp(tc[i]); dd = (doy - d0.dayofyear + 1 + 182.6) % 365.25 - 182.6; dh = (hr - d0.hour + 12) % 24 - 12; j = (abs(dd) <= 30) & (abs(dh) <= 1.5)
            if j.sum() >= 60: out[i] = x[j][:, :, :18]
    return out
def apply(M, lib, j, k, share, seed=0, match=True):
    x = M.copy(); r = np.random.default_rng(seed); J = int(np.argmin(abs(H - j))); T4 = int(np.argmin(abs(H - 4000))); w = np.clip((j - H[:J + 1]) / (j / 2), 0, 1).astype(np.float32); hi = np.arange(J, T4 + 1)[::1]; hi = hi[hi < 18]
    for i, p in enumerate(lib):
        if p is None: continue
        N = M.shape[2]; who = r.permutation(N)[:int(share * N)]
        if match:
            sd = M[i][:, :, hi].std(1, keepdims=True); a = (M[i][:, who][:, :, hi] / sd).transpose(1, 0, 2).reshape(len(who), -1); b = (p[:, :, hi] / sd.transpose(1, 0, 2)).reshape(len(p), -1)
            D = (a * a).sum(1)[:, None] + (b * b).sum(1)[None] - 2 * a @ b.T; o = np.argpartition(D, k, 1)[:, :k]; q = o[np.arange(len(who)), r.integers(0, k, len(who))]; m = M[i][:, who]; lo = p[q].transpose(1, 0, 2)
            new = lo[:, :, :J + 1] - lo[:, :, J:J + 1] + m[:, :, J:J + 1]; new[:2] = lo[:2, :, :J + 1] + (m[:2, :, J:J + 1] - lo[:2, :, J:J + 1]) * (H[:J + 1] / H[J]); x[i][:, who, :J + 1] = m[:, :, :J + 1] + w * (new - m[:, :, :J + 1])
        else: q = r.integers(0, len(p), len(who)); m = M[i][:, who]; x[i][:, who, :J + 1] = m[:, :, :J + 1] + w * (p[q].transpose(1, 0, 2)[:, :, :J + 1] - m[:, :, :J + 1])
    return x
def sc(x, Y):
    g = lambda a: np.where(okk, a[..., k1] - a, np.nan); s = [crps(x[:, v], Y[:, v]) for v in range(3)] + [crps(g(x[:, 2]), g(Y[:, 2]))]
    s.append(crps(np.hypot(g(x[:, 0]), g(x[:, 1])), np.hypot(g(Y[:, 0]), g(Y[:, 1])))); return np.stack(s, 1)
def rep(name, x, Y, base, st, full):
    s = sc(x, Y); us = np.unique(st); bt = np.random.default_rng(0).integers(0, len(us), (1000, len(us))); o = []
    for v, n in enumerate(["u", "v", "T", "dT", "shear"]):
        for lo, hi, b_ in [(l, h, q) for (l, h), q in zip(B, bn)][: 4 if full else 2]:
            c = (H >= lo) & (H <= hi); p, q = s[:, v][:, c], base[:, v][:, c]; f = np.isfinite(p * q); A = np.array([np.where(f, p, 0)[st == k].sum() for k in us]); Q = np.array([np.where(f, q, 0)[st == k].sum() for k in us]); h = 100 * (A[bt].sum(1) / Q[bt].sum(1) - 1)
            o.append(f"{n} {b_} {100 * (A.sum() / Q.sum() - 1):+.1f}" + (f" [{np.quantile(h, .025):+.1f},{np.quantile(h, .975):+.1f}]" if full else ""))
    print(f"{name}: " + ("\n    " if full else "") + " | ".join(o)); sys.stdout.flush(); return s

la0, lo0, R = places(); cs = lambda a, b, c, e: np.degrees(np.arccos(np.clip(np.sin(np.radians(a)) * np.sin(np.radians(c)) + np.cos(np.radians(a)) * np.cos(np.radians(c)) * np.cos(np.radians(b - e)), -1, 1))) * 111.19
L = [l for l in open("data/raw/igra_list/igra2-station-list.txt")]; ST = pd.DataFrame([(l.split()[0], float(l[12:20]), float(l[21:30]), float(l[31:37].strip() or "nan")) for l in L if l[12:20].strip() and l[21:30].strip()], columns=["id", "lat", "lon", "elev"]); ST = ST[ST.id.map(lambda s: os.path.exists(f"data/igra_heights/{s}.npz")) & (ST.lat > -90)]
ST = ST[[not (cs(a, b, la0, lo0) < R * 111.19 + 50).any() for a, b in zip(ST.lat, ST.lon)]].reset_index(drop=True); print("stations usable, locked places removed:", len(ST))
d, Yd, Md = load("dev_cases.csv", "dev_truth.npz", "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap", [2022, 2023]); base = sc(Md, Yd); std = d.station.to_numpy(); nh = {}
def last(s):
    if s not in nh: t = np.load(f"data/igra_heights/{s}.npz")["time"]; y = t.astype("M8[Y]").astype(int) + 1970; nh[s] = ((y <= 2021) & (y > 2001)).sum()
    return nh[s]
for lo, hi in [(5, 200), (200, 400), (400, 800)]:
    nb = {}
    for s in np.unique(std):
        r = d[d.station == s].iloc[0]; D = cs(r.lat, r.lon, ST.lat, ST.lon); ST["D"] = D; q = ST[(D > lo) & (D <= hi) & (ST.id != s) & (abs(ST.elev - r.elev) < 300)].sort_values("D"); nb[s] = next((i for i in q.id if last(i) > 3000), "")
    d["nb"] = [nb[s] for s in std]; Ld = library(d, 2021); g = np.array([p is not None for p in Ld]); ix = np.flatnonzero(g); print(f"ring {lo}-{hi} km: {len(np.unique(std[g]))} stations, {g.sum()} cases")
    if g.sum() < 60: continue
    Lk = [Ld[i] for i in ix]
    rep("  neighbour library", apply(Md[ix], Lk, 2500, 5, 1.), Yd[ix], base[ix], std[ix], True)
    d["nb"] = std; own = library(d, 2021); ow = [own[i] for i in ix]; rep("  own library, same cases", apply(Md[ix], ow, 2500, 5, 1.), Yd[ix], base[ix], std[ix], True)
