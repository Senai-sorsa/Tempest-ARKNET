"""D3: (a) error anisotropy in the ensemble-mean flow frame, truth vs members. (b) departure turning theta(z) per hemisphere, does the mirror hold,
effect on the vector shear energy score. (c) skill vs climatology spread by hemisphere. Fit on b5 (2019-21), read on DEV 2022-23."""
import sys, os
sys.path[:0] = [os.getcwd(), "scripts/global"]
import numpy as np, pandas as pd
from tempest.profiles.to_heights import HEIGHTS
R = "data/kit/rebuild/"; H = np.asarray(HEIGHTS, float); rng = np.random.default_rng(0)
BAND = {"0-1": H <= 1000, "1-5": (H > 1000) & (H <= 5000), "5-12": (H > 5000) & (H <= 12000), "12-18": H > 12000}
def get(tag):
    c = pd.read_csv(R + tag + "_cases.csv"); k = (c.year <= 2023).to_numpy(); zt = np.load(R + tag + "_truth.npz")
    y = zt["u"][k] + 1j * zt["v"][k]; X = []
    for s in (100, 200, 300):
        z = np.load(f"{R}{'b5_' if tag == 'b5' else ''}gxs_lr4nf4k_s{s}.npz"); X.append((z["u"][k] + 1j * z["v"][k]).astype(np.complex64))
    return c[k].reset_index(drop=True), y, X
G = {t: get(t) for t in ("b5", "dev")}
print("(a) flow frame: sd along / sd across; skew of the along part; by ens-mean speed tercile (low, mid, high). T=truth residual, M=members")
for t, (c, y, X) in G.items():
    for b, j in BAND.items():
        o = []
        for x in X:
            m = np.nanmean(x, 1)[:, j]; e = m / np.abs(m); r = (y[:, j] - m) * e.conj(); d = (x[:, :, j] - m[:, None]) * e.conj()[:, None]; q = np.nanquantile(np.abs(m), [1/3, 2/3], axis=0)
            row = []
            for sel in (np.abs(m) < q[0], (np.abs(m) >= q[0]) & (np.abs(m) < q[1]), np.abs(m) >= q[1]):
                a = r[sel & np.isfinite(r)]; w = np.moveaxis(d, 1, -1)[sel & np.isfinite(m)].ravel(); w = w[np.isfinite(w)]
                sk = lambda z: np.mean((z.real - z.real.mean())**3) / z.real.std()**3
                row += [a.real.std() / a.imag.std(), w.real.std() / w.imag.std(), sk(a), sk(w)]
            o.append(row)
        o = np.mean(o, 0).reshape(3, 4); print(t, f"{b:5s}", " | ".join(f"ratio T {p[0]:.2f} M {p[1]:.2f} skew T {p[2]:+.2f} M {p[3]:+.2f}" for p in o))
def ang(z, ref): return np.angle(np.nansum(z * ref.conj(), tuple(range(z.ndim - 1))))
k0 = int(np.argmin(np.abs(H - 1500))); L = np.where(H <= 1500)[0]; print("\n(b) heights", H[L])
def theta(tag, hem):  # extra rotation of departures relative to the 1.5 km departure, truth minus members
    c, y, X = G[tag]; s = (np.sign(c.lat) == hem).to_numpy() & (np.abs(c.lat) > 15).to_numpy(); o = []
    for x in X:
        m = np.nanmean(x, 1); r, d = (y - m)[s], (x - m[:, None])[s]; r = np.where(np.isfinite(r) & np.isfinite(r[:, k0:k0+1]), r, np.nan)
        o.append(np.unwrap(ang(r[:, L], r[:, k0:k0+1])) - np.unwrap(ang(d[:, :, L], d[:, :, k0:k0+1])))
    return np.degrees(np.mean(o, 0))
TN, TS = theta("b5", 1), theta("b5", -1); print("b5 NH", TN.round(1)); print("b5 SH", TS.round(1)); print("dev NH", theta("dev", 1).round(1)); print("dev SH", theta("dev", -1).round(1))
def es(x, y): a = np.abs(x - y[:, None]).mean(1); p = np.stack([np.abs(x - np.roll(x, s, 1)).mean(1) for s in range(1, 50)]).mean(0); return a - p / 2
c, y, X = G["dev"]; st = pd.factorize(c.station)[0]; S = st.max() + 1; lat = c.lat.to_numpy(); i0 = 0; i1 = int(np.argmin(np.abs(H - 1000)))
for nm, tab in (("own hemisphere", {1: TN, -1: TS}), ("mirrored from the other", {1: -TS, -1: -TN}), ("pooled odd", {1: (TN - TS) / 2, -1: (TS - TN) / 2})):
    for hem in (1, -1):
        s = (np.sign(lat) == hem) & (np.abs(lat) > 15); d0 = d1 = 0
        for x in X:
            m = np.nanmean(x, 1, keepdims=True); f = np.ones(len(H), complex); f[L] = np.exp(1j * np.radians(tab[hem])); z = m + (x - m) * f
            sh = lambda w: w[..., i1] - w[..., i0]; d0 = d0 + es(sh(x)[s], sh(y)[s]); d1 = d1 + es(sh(z)[s], sh(y)[s])
        ok = np.isfinite(d0); a, b = np.bincount(st[s][ok], d0[ok], S), np.bincount(st[s][ok], d1[ok], S); bs = [(lambda i: b[i].sum() / a[i].sum() - 1)(rng.integers(0, S, S)) for _ in range(500)]
        print(f"{nm:24s} {'NH' if hem > 0 else 'SH'} n={ok.sum()} shear-vector energy score {b.sum()/a.sum()-1:+.2%} [{np.nanquantile(bs,.025):+.2%},{np.nanquantile(bs,.975):+.2%}]")
