"""The 19-34 km network takes the tropical wind index of the calendar month, so every run jumps when the month ends (b4: u about 2.5 m/s at 28-34 km against .5-.65 in an ordinary hour).
Arms, shipped network, no refit: hard (served), slide (straight line between mid-month values), keep (same line, nodes shifted so each month's average stays the published one).
RULE (before the run): a slide arm passes if the step over a month end is at most .1 of the hard one, u CRPS 19-34 km within 20 deg of the equator is lower than hard with a day-block range below 0
in 2016-21 and not above hard in 2022-23 (look only), and no zone x variable is worse by more than .3 %. True 16-18 km inputs. The network was fitted with the hard index, which favours the hard arm."""
import sys; sys.path.insert(0, ".")
import numpy as np, pandas as pd
from scipy.stats import norm
from tempest.output import strat_ext as se
from tempest.ingest import indices
tab = indices.load("data/raw/indices").dropna(subset=["qbo30", "qbo50"]); tab.index = pd.DatetimeIndex(tab.index); tab = tab[(tab.index >= "1990") & (tab.index < "2024-02")][["qbo30", "qbo50"]]
s0 = tab.index.values.astype("datetime64[h]").astype(float); ln = tab.index.days_in_month.values * 24.; mid = s0 + ln / 2; V = tab.values
fine = np.arange(s0[0], s0[-1] + ln[-1], 6.); own = np.searchsorted(s0, fine, "right") - 1; N = len(mid); I = np.eye(N)
W = np.stack([np.interp(fine, mid, I[k]) for k in range(N)], 1); M = np.stack([W[own == k].mean(0) for k in range(N)]); K = np.linalg.solve(M, V)
def idx(t, arm):
    h = np.asarray(t, "datetime64[h]").astype(float)
    return V[np.searchsorted(s0, h, "right") - 1] if arm == "hard" else np.stack([np.interp(h, mid, (V if arm == "slide" else K)[:, j]) for j in (0, 1)], 1)
crps = lambda z, s: s * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))
ext = se.StratExt("models/global/strat_v2_fit2021"); d = dict(np.load("data/train/strat_rows.npz")); H = d["heights"]; t = d["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970; day = t.astype("datetime64[D]").astype(int)
hj = [int(np.flatnonzero(H == h)[0]) for h in (16e3, 17e3, 18e3, *se.EXT_M)]; rng = np.random.default_rng(0); ARM = ("hard", "slide", "keep"); ne = len(se.EXT_M)
z30 = [int(np.flatnonzero(np.isclose(se.EXT_M, h))[0]) for h in (22e3, 28e3, 34e3)]
for y0, y1 in ((2016, 2021), (2022, 2023)):
    la = np.abs(d["lat"]); ok = (yr >= y0) & (yr <= y1); k = np.flatnonzero(ok & ((la < 20) | (rng.random(len(t)) < .12)))
    Y = np.stack([d[v][k][:, hj].astype(np.float32) for v in "uvT"], 1); Y[Y < -9000] = np.nan; Y /= 10; g = np.isfinite(Y[:, :, :3]).all((1, 2)); Y, k = Y[g], k[g]
    top = {v: Y[:, i, :3].astype(float) for i, v in enumerate("uvT")}; tru = (Y[:, :, 3:] - Y[:, :, 2:3]).reshape(len(k), -1); C, mus = {}, {}
    f = lambda tt, arm: ext.predict(se.features(d["lat"][k].astype(float), d["lon"][k].astype(float), tt.astype("datetime64[m]"), d["elev"][k].astype(float), top, idx(tt, arm)))
    for a in ARM: mu, sd = f(t[k], a); C[a] = crps((tru - mu) / sd, sd)
    st = t[k].astype("datetime64[M]").astype("datetime64[h]"); print(y0, y1, "rows", len(k), "tropics", (la[k] < 20).sum())
    q = la[k] < 20
    for a in ARM: x = (f(st + 1, a)[0] - f(st - 1, a)[0])[q].reshape(-1, 3, ne); print("  step over a month end, tropics", a, *[f"{v} {np.sqrt((x[:, i][:, z30]**2).mean(0)).round(2)}" for i, v in enumerate("uvT")])
    dom = (t[k] - st).astype(float); L = (t[k].astype("datetime64[M]") + 1).astype("datetime64[h]"); near = np.minimum(dom, (L - t[k]).astype(float)) < 5 * 24
    ud, inv = np.unique(day[k] // 10, return_inverse=True); wt = rng.multinomial(len(ud), np.full(len(ud), 1 / len(ud)), 400)
    for zn, m in (("<20", q), ("<20 near ends", q & near), ("20-50", (la[k] >= 20) & (la[k] < 50)), (">50", la[k] >= 50)):
        for i, v in enumerate("uvT"):
            o = []
            for a in ARM[1:]:
                p, r = (np.nan_to_num(np.where(m[:, None], c[:, i * ne:(i + 1) * ne], 0)).sum(1) for c in (C[a], C["hard"])); P, R = np.bincount(inv, p), np.bincount(inv, r); b = 100 * ((wt @ P) / (wt @ R) - 1)
                o.append(f"{a} {100 * (P.sum() / R.sum() - 1):+.2f} [{np.percentile(b, 2.5):+.2f},{np.percentile(b, 97.5):+.2f}]")
            print(f"  {zn:14s} {v}", " | ".join(o))
