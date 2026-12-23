"""D2: (a) spread/mean recalibration by exact local climatology, fit on b5, read on DEV 2022-23 (diagnostic).
(b) mirror asymmetry of the climatology. (c) u-v anisotropy, vertical coherence of the members' departures against truth."""
import sys, os
sys.path[:0] = [os.getcwd(), "scripts/global"]
import numpy as np, pandas as pd
from tempest.geo import clim_global as cg
from tempest.profiles.to_heights import HEIGHTS
import earthgram_global as EG
R = "data/kit/rebuild/"; tab = cg.load("models/global/clim_1deg_le2020.npz"); names = [str(x) for x in tab["names"]]
H = np.asarray(HEIGHTS, float); BAND = {"0-1": H <= 1000, "1-5": (H > 1000) & (H <= 5000), "5-12": (H > 5000) & (H <= 12000), "12-18": H > 12000}
rng = np.random.default_rng(0); V = ("u", "v", "T")
def get(tag):
    b5 = tag == "b5"; c = pd.read_csv(R + tag + "_cases.csv"); k = (c.year <= 2023).to_numpy(); c = c[k].reset_index(drop=True)
    mu, sd = cg.predict(tab, c.lat.to_numpy(), c.lon.to_numpy(), pd.to_datetime(c.time_utc).to_numpy())
    zt = np.load(R + tag + "_truth.npz"); zm = [np.load(f"{R}{'b5_' if b5 else ''}gxs_lr4nf4k_s{s}.npz") for s in (100, 200, 300)]
    o = {}
    for v in V:
        i = [names.index(f"{v}_{int(h)}") for h in H]
        o[v] = zt[v][k].astype(float), [z[v][k].astype(np.float32) for z in zm], mu[:, i], sd[:, i]
    return c, o
cb, B = get("b5"); cd, Dv = get("dev"); st = pd.factorize(cd.station)[0]; S = st.max() + 1
print("(a) CRPS change on DEV %, station bootstrap; <0 better. scale: c*(sd_loc/ref)^g ; +mean: shrink ens mean to exact clim")
for v in V:
    y, X, cm, cs = B[v]; yd, Xd, cmd, csd = Dv[v]
    for b, j in BAND.items():
        ref = np.exp(np.nanmean(np.log(cs[:, j]), 0)); L = np.log(cs[:, j] / ref); Ld = np.log(csd[:, j] / ref); g, c0, sh = [], [], []
        for x in X:
            em, es = x.mean(1)[:, j], x.std(1)[:, j]; r = (y[:, j] - em); ok = np.isfinite(r) & np.isfinite(es) & (es > 0)
            t = np.log(np.abs(r[ok]) + 1e-3) - np.log(es[ok]); A = np.c_[np.ones(ok.sum()), L[ok]]; g.append(np.linalg.lstsq(A, t, rcond=None)[0][1])
            f = np.exp(g[-1] * L); c0.append(np.sqrt(np.nansum(r**2 / cs[:, j]**2) / np.nansum(np.where(ok, (es * f)**2 / cs[:, j]**2, np.nan))))
            e = em - cm[:, j]; sh.append(np.nansum(r * -e / cs[:, j]**2) / np.nansum(np.where(ok, e * e / cs[:, j]**2, np.nan)))
        out = []
        for mode in ("scale", "g only", "+mean"):
            d0 = d1 = 0
            for q, x in enumerate(Xd):
                x = x[:, :, j]; em = x.mean(1, keepdims=True); f = np.exp(g[q] * Ld)[:, None]
                if mode != "g only": f = f * c0[q]
                else: f = f / np.exp(np.mean(g[q] * Ld))
                m = em - (sh[q] * (em - cmd[:, None][:, :, j]) if mode == "+mean" else 0)
                a, z = EG.crps(x, yd[:, j]), EG.crps((m + (x - em) * f).astype(np.float32), yd[:, j]); d0 = d0 + np.nanmean(a, 1); d1 = d1 + np.nanmean(z, 1)
            ok = np.isfinite(d0) & np.isfinite(d1); n0 = np.bincount(st[ok], d0[ok], S); n1 = np.bincount(st[ok], d1[ok], S)
            bs = []
            for _ in range(500): i = rng.integers(0, S, S); bs.append(n1[i].sum() / n0[i].sum() - 1)
            out.append(f"{mode} {n1.sum()/n0.sum()-1:+.2%} [{np.quantile(bs,.025):+.2%},{np.quantile(bs,.975):+.2%}]")
        print(v, f"{b:5s} g={np.mean(g):+.2f} c={np.mean(c0):.2f} shrink={np.mean(sh):+.2f} |", " | ".join(out))
print("\n(b) mirror: 5-deg points, all seasons; rms of [mu(lat,t) - s*mu(-lat,t+6mo)] / local sd, and |log sd ratio|; same-surface pairs = both sea or all")
la, lo, mo = np.meshgrid(np.arange(5, 71, 5.), np.arange(-180, 180, 10.), np.arange(12), indexing="ij"); la, lo, mo = la.ravel(), lo.ravel(), mo.ravel()
t = np.array([np.datetime64("2015-01-15T00") + np.timedelta64(int(30.4 * m), "D") for m in mo]); t2 = t + np.timedelta64(182, "D")
m1, s1 = cg.predict(tab, la, lo, t); m2, s2 = cg.predict(tab, -la, lo, t2)
for v in V:
    i = np.array([names.index(f"{v}_{int(h)}") for h in H]); sg = -1 if v == "v" else 1
    for b, j in BAND.items():
        d = ((m1 - sg * m2)[:, i[j]] / np.sqrt(s1 * s2)[:, i[j]])**2; r = np.abs(np.log(s1 / s2)[:, i[j]]); zz = [(la < 23.5), (la > 23.5) & (la < 50), la >= 50]
        same = ((m2 - m1)[:, i[j]] / np.sqrt(s1 * s2)[:, i[j]])**2
        print(v, f"{b:5s}", "mean mismatch trop/mid/high " + " ".join(f"{np.sqrt(d[q].mean()):.2f}" for q in zz), "| sd log-ratio " + " ".join(f"{r[q].mean():.2f}" for q in zz))
print("\n(c) departures from ens mean, pooled over cases, 3 seeds; truth = y - ensmean. corr(u',v') ; sd u'/sd v' ; speed-shear adj-level coherence (complex) by band")
for tag, c, O in (("b5", cb, B), ("dev", cd, Dv)):
    hs = np.sign(c.lat.to_numpy())[:, None]
    for b, j in BAND.items():
        jj = np.where(j)[0]; res = []
        for q in range(3):
            xu, xv = O["u"][1][q][:, :, jj], O["v"][1][q][:, :, jj]; mu_, mv_ = xu.mean(1), xv.mean(1)
            tz = (O["u"][0][:, jj] - mu_) + 1j * (O["v"][0][:, jj] - mv_); mz = (xu - mu_[:, None]) + 1j * (xv - mv_[:, None])
            def coh(z, ax): a, e = z[..., 0], z[..., -1]; ok = np.isfinite(a) & np.isfinite(e); C = (a[ok].conj() * e[ok]).sum() / np.sqrt((abs(a[ok])**2).sum() * (abs(e[ok])**2).sum()); return C
            n, s = hs[:, 0] > 0, hs[:, 0] < 0; row = []
            for zz_, sel in ((tz, n), (mz, n), (tz, s), (mz, s)): C = coh(zz_[sel], 0); row += [abs(C), np.degrees(np.angle(C))]
            fl = np.isfinite(tz); row += [np.corrcoef(tz[fl].real, tz[fl].imag)[0, 1], np.corrcoef(mz.real.ravel(), mz.imag.ravel())[0, 1], tz[fl].real.std() / tz[fl].imag.std(), mz.real.std() / mz.imag.std()]
            res.append(row)
        r = np.mean(res, 0); print(tag, f"{b:5s} bottom-top coherence |C|,angle  NH truth {r[0]:.2f} {r[1]:+.0f}  members {r[2]:.2f} {r[3]:+.0f} | SH truth {r[4]:.2f} {r[5]:+.0f} members {r[6]:.2f} {r[7]:+.0f} | corr(u',v') truth {r[8]:+.2f} mem {r[9]:+.2f} | sd ratio truth {r[10]:.2f} mem {r[11]:.2f}")
