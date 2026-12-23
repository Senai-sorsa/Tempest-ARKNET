"""D1: does the generator already carry the local climatological mean and spread? b5 = 2019-21 (in the training years), dev = 2022-23 (diagnostic only)."""
import sys, os
sys.path[:0] = [os.getcwd(), "scripts/global"]
import numpy as np, pandas as pd
from tempest.geo import clim_global as cg
import earthgram_global as EG
R = "data/kit/rebuild/"
tab = cg.load("models/global/clim_1deg_le2020.npz")
names = [str(x) for x in tab["names"]]
from tempest.profiles.to_heights import HEIGHTS
H = np.asarray(HEIGHTS, float); BAND = {"0-1": H <= 1000, "1-5": (H > 1000) & (H <= 5000), "5-12": (H > 5000) & (H <= 12000), "12-18": H > 12000}
rng = np.random.default_rng(0)
for tag, cf, tf, mf in (("b5", "b5_cases.csv", "b5_truth.npz", ["b5_gxs_lr4nf4k_s100", "b5_gxs_lr4nf4k_s200", "b5_gxs_lr4nf4k_s300"]),
                        ("dev", "dev_cases.csv", "dev_truth.npz", ["gxs_lr4nf4k_s100", "gxs_lr4nf4k_s200", "gxs_lr4nf4k_s300"])):
    c = pd.read_csv(R + cf); keep = (c.year <= 2023).to_numpy(); c = c[keep].reset_index(drop=True)
    st = pd.factorize(c.station)[0]
    mu, sd = cg.predict(tab, c.lat.to_numpy(), c.lon.to_numpy(), pd.to_datetime(c.time_utc).to_numpy())
    zt = np.load(R + tf); zm = [np.load(R + f + ".npz") for f in mf]
    al = np.abs(c.lat.to_numpy())
    print(f"\n#### {tag} n={len(c)} stations={st.max()+1}  SH share={np.mean(c.lat<0):.3f}  tropics={np.mean(al<23.5):.3f} polar={np.mean(al>=60):.3f}")
    print("cell | sd local/global trop,mid,polar | crps/sd_loc trop,mid,polar | crps share trop,mid,polar | top sd-quintile share || skew-corrected ss by sd tercile | r2 of mean anom | slope(resid~clim-ens) CI | gain% shrink")
    for v in ("u", "v", "T"):
        y = zt[v][keep].astype(float); x = np.concatenate([z[v][keep] for z in zm], 1).astype(np.float32)
        k = [names.index(f"{v}_{int(h)}") for h in H]
        cm, cs = mu[:, k], sd[:, k]
        em = np.nanmean(x, 1); es = np.nanstd(x, 1); cr = EG.crps(x, y)
        gs = np.nanstd(y, 0)
        for b, j in BAND.items():
            ok = np.isfinite(y[:, j]) & np.isfinite(em[:, j]) & np.isfinite(cr[:, j])
            Z = lambda a: np.where(ok, a[:, j], np.nan)
            zs = [al < 23.5, (al >= 23.5) & (al < 60), al >= 60]
            r1 = [np.nanmean((Z(cs) / gs[j])[z]) for z in zs]; r2 = [np.nansum(Z(cr)[z]) / np.nansum(Z(cs)[z]) for z in zs]
            sh = [np.nansum(Z(cr)[z]) / np.nansum(Z(cr)) for z in zs]
            rs = np.nanmean(Z(cs) / gs[j], 1); q = np.nanquantile(rs, [.2, 1/3, 2/3, .8]); q5 = np.nansum(Z(cr)[rs >= q[3]]) / np.nansum(Z(cr))
            e2, s2 = (Z(y) - Z(em)) ** 2 / Z(cs) ** 2, Z(es) ** 2 / Z(cs) ** 2
            ss = [np.sqrt(np.nanmean(e2[m]) / np.nanmean(s2[m])) for m in (rs < q[1], (rs >= q[1]) & (rs < q[2]), rs >= q[2])]
            a, e = (Z(y) - Z(cm)) / Z(cs), (Z(em) - Z(cm)) / Z(cs)
            # resid = y - em on (clim - em): positive slope = the ensemble mean over-departs from climatology
            num, den = np.nansum(-(a - e) * e, 1), np.nansum(e * e, 1)
            S = st.max() + 1; N, D = np.bincount(st, num, S), np.bincount(st, den, S)
            bs = [(lambda i: N[i].sum() / D[i].sum())(rng.integers(0, S, S)) for _ in range(500)]
            sl = N.sum() / D.sum(); gain = np.nanmean((a - e) ** 2) ; gain2 = np.nanmean((a - e * (1 - sl)) ** 2)
            print(f"{v:1s} {b:5s} | " + " ".join(f"{t:.2f}" for t in r1) + " | " + " ".join(f"{t:.3f}" for t in r2) + " | " + " ".join(f"{t:.2f}" for t in sh) + f" | {q5:.2f} || " +
                  " ".join(f"{t:.2f}" for t in ss) + f" | {1-gain/np.nanmean(a**2):+.3f} | {sl:+.2f} [{np.quantile(bs,.025):+.2f},{np.quantile(bs,.975):+.2f}] | rmse {np.sqrt(gain2/gain)-1:+.2%}")
