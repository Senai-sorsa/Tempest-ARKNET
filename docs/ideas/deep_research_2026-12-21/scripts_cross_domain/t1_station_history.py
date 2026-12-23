"""T1: is there information in a place's own past soundings that the generator does not use?
Same-point balloon rows <= 2021 within +-W days and +-2 h as an ensemble, against the stack of record on DEV 2022-23 (diagnostic, nothing fitted)."""
from common import *
import pandas as pd
c, x = bench("lr4nf4k_msw3a_lqm70s50_sshigh_uv"); _, y = bench("dev_truth"); st = np.array([a.split("|")[0] for a in c]); t = pd.to_datetime([a.split("|")[1] + ":00" for a in c])
cases = pd.read_csv(os.path.join(KIT, "dev_cases.csv")).set_index("case").loc[c]
rp, rt, yr = np.array(mm(BASE, "row_point")), np.array(mm(BASE, "row_time")), np.array(mm(BASE, "year")); assert yr.max() <= 2021
cond, targ = mm(BASE, "cond"), mm(BASE, "target"); nm = list(np.load(BASE)["cond_names"])
up, first = np.unique(rp, return_index=True); pl = np.array(cond[np.sort(first)][:, [nm.index("lat"), nm.index("lon")]]); up = rp[np.sort(first)]
T_ = pd.DatetimeIndex(rt); doy, hr = T_.dayofyear.to_numpy(), T_.hour.to_numpy()
rng = np.random.default_rng(0)
for W in (15, 30):
    E = {v: np.full((len(c), 100, NH), np.nan, np.float32) for v in "uvT"}; n = np.zeros(len(c), int); dist = np.zeros(len(c))
    for s in np.unique(st):
        i = np.flatnonzero(st == s); la, lo = cases.lat.iloc[i[0]], cases.lon.iloc[i[0]]
        d = np.hypot(pl[:, 0] - la, (((pl[:, 1] - lo + 180) % 360) - 180) * np.cos(np.radians(la))); p = up[d.argmin()]; dist[i] = d.min()
        r = np.flatnonzero(rp == p)
        for k in i:
            dd = np.abs((doy[r] - t[k].dayofyear + 182) % 365 - 182); dh = np.abs((hr[r] - t[k].hour + 12) % 24 - 12)
            q = r[(dd <= W) & (dh <= 2)]; n[k] = len(q)
            if len(q) < 20: continue
            q = np.sort(rng.choice(q, 100, replace=len(q) < 100)); z = np.array(targ[q][:, :3 * NH], float)
            for a, v in enumerate("uvT"): E[v][k] = np.cumsum(z[:, a * NH:(a + 1) * NH], 1)
    ok = (n >= 60) & (dist < .3); print(f"W {W} d: cases usable {ok.sum()} of {len(c)}, stations {len(np.unique(st[ok]))}, median rows {np.median(n[ok]):.0f}")
    for v in "uvT":
        # duplicates only when n < 100: the CRPS spread term uses unique draws approx; +/- 1 % at n = 60
        a, b = crps(x[v][ok], y[v][ok]), crps(E[v][ok], y[v][ok]); mix = crps(np.concatenate([x[v][ok][:, :50], E[v][ok][:, :50]], 1), y[v][ok])
        for bn, j in BJ.items():
            A, B, M = np.nanmean(a[:, j], 1), np.nanmean(b[:, j], 1), np.nanmean(mix[:, j], 1); g = np.nanmean(A)
            l, h = boot(B - A, st[ok]); l2, h2 = boot(M - A, st[ok])
            print(f"  {v} {bn:5s} history vs model {100*np.nanmean(B-A)/g:+5.1f} % [{100*l/g:+.1f},{100*h/g:+.1f}]   50/50 pool {100*np.nanmean(M-A)/g:+5.1f} % [{100*l2/g:+.1f},{100*h2/g:+.1f}]", flush=True)
