"""Quick subsampled test (ERA5 store, train <= 2018, judged 2019-21): is the k-analog a ceiling for the conditional mean and CRPS?
Run from the repo root with PYTHONPATH=. while holding .ramlock (release it when "loaded" is printed). No DEV rows are used."""
import os, sys, time
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "scripts", "global"), os.path.dirname(os.path.abspath(__file__))]
from scipy.special import sph_harm_y
import torch
from bench_decomp import fair
from h3a_ceiling import knn, DATA
from i17_index_analog import load_indices
from tempest.output.global_atmosphere import GlobalAtmosphere
from tempest.generator.sample import to_physical
from tempest.scoring.score import physical_names

t0 = time.time(); rng = np.random.default_rng(0); f = GlobalAtmosphere("models/global/bundle_v3").aoa
say = lambda *a: print(*a, round(time.time() - t0), "s", flush=True)
names = physical_names(); av = [int(n.split("_")[1]) for n in names if n.startswith("u_")]
LV = [min(av, key=lambda a: abs(a - h)) for h in (500, 3000, 8000, 15000)]
tc = [names.index(f"{v}_{h}") for v in "uvT" for h in LV]; tn = [f"{v}@{h}" for v in "uvT" for h in LV]; nt = len(tc)
d = np.load(DATA, mmap_mode="r"); yr = d["year"][:]; cn = [str(x) for x in d["cond_names"]]
lib = np.flatnonzero(yr <= 2018); qry = np.sort(rng.choice(np.flatnonzero((yr >= 2019) & (yr <= 2021)), 6000, replace=False))
cond = d["cond"]; cl, cq = cond[lib], cond[qry]; del cond
tt = pd.to_datetime(d["row_time"]); tl, tq = tt[lib], tt[qry]
T = d["target"]
ph = lambda ix: np.concatenate([to_physical(T[ix[s:s + 20000]].astype(np.float32))[:, tc] for s in range(0, len(ix), 20000)]).astype(np.float32)
Yl, Yq = ph(lib), ph(qry); del T
say("loaded", len(lib), len(qry), LV)
Z = lambda c: ((c.astype(np.float32) - f["mu"].astype(np.float32)) / f["sd"].astype(np.float32) * f["w"].astype(np.float32)).astype(np.float32)
Zl, Zq = Z(cl), Z(cq)
I = load_indices(); Il, Iq = (np.nan_to_num(I.reindex(t.normalize()).to_numpy(np.float32)) for t in (tl, tq))

nb = knn(Zq, Zl, 300)
dist = np.stack([((Zl[nb[i]] - Zq[i]) ** 2).sum(1) for i in range(len(qry))]); nb = np.take_along_axis(nb, np.argsort(dist, 1), 1)
del Zl; A = Yl[nb]                                                       # (nq, 300, nt), nearest first
say("knn")
print("input spread inside the k=100 neighbourhood / total spread (variance ratio; 1 = not resolved)")
G = lambda c: [i for i, n in enumerate(cn) if n in c]
show = ["lat", "lon", "doy_sin", "doy_cos", "hour_sin", "hour_cos", "year", "oni", "wwv", "qbo30", "qbo50", "oro_m"]
print("  ".join(f"{n} {np.mean((cl[nb[:, :100], i] - cq[:, None, i]) ** 2) / (2 * cl[:, i].var()):.2f}" for n in show for i in G([n])))
print("  ".join(f"{n} {np.mean((Il[nb[:, :100], i] - Iq[:, None, i]) ** 2) / (2 * Il[:, i].var()):.2f}" for i, n in enumerate(I.columns)))
dl = tl.normalize().values
print("median distinct days in 100 analogs", np.median([len(np.unique(dl[nb[i, :100]])) for i in range(0, len(qry), 20)]))

static = [n for n in cn if n.startswith(("clim_", "ztrop"))]; slow = [n for n in ("year", "oni", "wwv", "qbo30", "qbo50") if n in cn]
S = {"place": ["lat", "lon", "elev_grid", "oro_m", "sdor", "lsm", "coast_km"], "+season": ["doy_sin", "doy_cos"], "+hour": ["hour_sin", "hour_cos"],
     "+climate tables (static)": static, "+slow modes": slow}


def net(X, Y, epochs=8):
    """small MLP mean fit for all targets at once -> predict function"""
    torch.manual_seed(0); mx, sx, my, sy = X.mean(0), X.std(0) + 1e-6, Y.mean(0), Y.std(0)
    m = torch.nn.Sequential(torch.nn.Linear(X.shape[1], 256), torch.nn.SiLU(), torch.nn.Linear(256, 256), torch.nn.SiLU(), torch.nn.Linear(256, 256), torch.nn.SiLU(), torch.nn.Linear(256, nt))
    A_, B_ = torch.from_numpy(((X - mx) / sx).astype(np.float32)), torch.from_numpy(((Y - my) / sy).astype(np.float32))
    n = epochs * (len(X) // 1024); o = torch.optim.AdamW(m.parameters(), 2e-3, weight_decay=.05); sc = torch.optim.lr_scheduler.OneCycleLR(o, 2e-3, total_steps=n)
    for _ in range(epochs):
        for i in torch.randperm(len(X)).split(1024)[:len(X) // 1024]:
            o.zero_grad(); ((m(A_[i]) - B_[i]) ** 2).mean().backward(); o.step(); sc.step()
    m.eval()

    def pred(Q):
        with torch.no_grad():
            return np.concatenate([m(torch.from_numpy(((Q[s:s + 50000] - mx) / sx).astype(np.float32))).numpy() for s in range(0, len(Q), 50000)]) * sy + my
    return pred


sub = rng.choice(len(lib), 200000, replace=False); P, cum, g = {}, [], None
for k, x in S.items():
    cum = cum + x; g = G(cum)
    P[k] = net(cl[np.ix_(sub, g)], Yl[sub])(cq[:, g]); say(k)
P["+daily (MLP)"] = net(np.hstack([cl[np.ix_(sub, g)], Il[sub]]), Yl[sub])(np.hstack([cq[:, g], Iq]))
say("+daily")

# ridge on out-of-fold residuals of the static fit: index x spherical harmonics (degree <= 7) x season
gs = G(sum(list(S.values())[:4], [])); half = rng.random(len(lib)) < .5; ih, io = np.flatnonzero(half), np.flatnonzero(~half)
Rl, base = np.empty_like(Yl), np.zeros_like(Yq)
s1, s2 = rng.choice(ih, 100000, replace=False), rng.choice(io, 100000, replace=False)
a, b = net(cl[np.ix_(s1, gs)], Yl[s1]), net(cl[np.ix_(s2, gs)], Yl[s2])
Rl[ih], Rl[io] = Yl[ih] - b(cl[np.ix_(ih, gs)]), Yl[io] - a(cl[np.ix_(io, gs)])
base = (a(cq[:, gs]) + b(cq[:, gs])) / 2
P["static MLP (2 halves)"] = base; say("static out-of-fold")


def feats(c, ix):
    la, lo = np.deg2rad(90 - c[:, cn.index("lat")]), np.deg2rad(c[:, cn.index("lon")])
    B = np.stack([np.real(sph_harm_y(l, m, la, lo)) if m >= 0 else np.imag(sph_harm_y(l, -m, la, lo)) for l in range(8) for m in range(-l, l + 1)], 1)
    B = np.concatenate([B, B * c[:, [cn.index("doy_sin")]], B * c[:, [cn.index("doy_cos")]]], 1)
    return (B[:, :, None] * ix[:, None]).reshape(len(c), -1).astype(np.float32)


def ridge(ixl, ixq):
    """penalty per target chosen on 2014-18 after a fit on <= 2013, then refitted on all <= 2018."""
    gr = {}
    for k, ms in {"tr": yr[lib] <= 2013, "va": yr[lib] > 2013}.items():
        r = np.flatnonzero(ms); G0 = b0 = 0.0
        for s in range(0, len(r), 20000):
            q = r[s:s + 20000]; F = feats(cl[q], ixl[q]); G0 = G0 + (F.T @ F).astype(np.float64); b0 = b0 + (F.T @ Rl[q]).astype(np.float64)
        gr[k] = G0, b0
    (G1, b1), (G2, b2) = gr["tr"], gr["va"]; E = np.eye(len(G1)) * np.trace(G1) / len(G1); lam = [.01, .03, .1, .3, 1, 3, 10, 30]
    W = [np.linalg.solve(G1 + a * E, b1) for a in lam]
    i = np.array([[w[:, j] @ G2 @ w[:, j] - 2 * w[:, j] @ b2[:, j] for j in range(nt)] for w in W]).argmin(0); print("lam", [lam[q] for q in i])
    B = np.stack([np.linalg.solve(G1 + G2 + lam[i[j]] * E, (b1 + b2)[:, j]) for j in range(nt)], 1)
    return feats(cq, ixq) @ B


sl = G(slow); ms, ss = cl[:, sl].mean(0), cl[:, sl].std(0); Sl, Sq = (cl[:, sl] - ms) / ss, (cq[:, sl] - ms) / ss
P["static + ridge slow"] = base + ridge(Sl, Sq); say("ridge slow")
P["static + ridge slow+daily"] = best = base + ridge(np.hstack([Sl, Il]), np.hstack([Sq, Iq])); say("ridge slow+daily")
for k in (30, 100, 300):
    P[f"analog mean k{k}"] = A[:, :k].mean(1)
P["3-mean average"] = mix = (best + P["+daily (MLP)"] + A.mean(1)) / 3
print("\nR2 of the total variance, 2019-21\n" + pd.DataFrame({k: 1 - ((Yq - p) ** 2).mean(0) / Yq.var(0) for k, p in P.items()}, index=tn).T.round(4).to_string())
b0 = ((Yq - base) ** 2).mean(0)
print("\nshare of the variance left by the static fit that is explained (%)\n" + pd.DataFrame({k: 100 * (1 - ((Yq - p) ** 2).mean(0) / b0) for k, p in P.items()}, index=tn).T.round(2).to_string())

wk = tq.year.to_numpy() * 100 + (tq.dayofyear.to_numpy() - 1) // 14; idx = [np.flatnonzero(wk == q) for q in np.unique(wk)]
boots = [np.concatenate([idx[q] for q in rng.integers(0, len(idx), len(idx))]) for _ in range(400)]
an = lambda k: A[:, :k] - A[:, :k].mean(1, keepdims=True); ref = fair(A[:, :100], Yq); out = {}
arms = {"analog k30": A[:, :30], "analog k300": A, "k100 anomalies, static mean": an(100) + base[:, None], "k100 anomalies, static+slow+daily mean": an(100) + best[:, None],
        "k100 anomalies, 3-mean average": an(100) + mix[:, None], "k300 anomalies, 3-mean average": an(300) + mix[:, None]}
def adj(x, y):   # members recentred through their own mean are not independent: plain fair CRPS credits them 1/(2k) too much; s = sqrt(k/(k-1)) restores the marginal variance, the pair term stays unscaled
    k = x.shape[1]; q = (k / (k - 1)) ** .5; m = x.mean(1, keepdims=True); z = np.sort(x, 1); w = 2 * np.arange(1, k + 1) - k - 1
    return np.abs(m + q * (x - m) - y[:, None]).mean(1) - (w[None, :, None] * z).sum(1) / (k * (k - 1))


_r = np.random.default_rng(1); _x, _y = _r.normal(size=(40000, 20, 1)), _r.normal(size=(40000, 1)); assert abs(adj(_x - _x.mean(1, keepdims=True), _y).mean() * np.pi ** .5 - 1) < .01
for k, x in arms.items():
    s = adj(x, Yq) if "anomalies" in k else fair(x, Yq); r = np.array([s[q].mean(0) / ref[q].mean(0) for q in boots]); lo, hi = np.percentile(r, [2.5, 97.5], 0)
    out[k] = [f"{100 * (a - 1):+.1f} [{100 * (l - 1):+.1f},{100 * (h - 1):+.1f}]" for a, l, h in zip(s.mean(0) / ref.mean(0), lo, hi)]
print("\nfair CRPS vs analog k100 (%), 14-day block CI\n" + pd.DataFrame(out, index=tn).T.to_string()); say("done")
