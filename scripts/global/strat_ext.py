"""Train and score the balloon-trained stratosphere extension (tempest/output/strat_ext.py), 19-34 km above ground.

    PYTHONPATH=. .venv/Scripts/python -W ignore scripts/global/strat_ext.py train [--no-qbo] --out models/global/strat_v1
    PYTHONPATH=. .venv/Scripts/python -W ignore scripts/global/strat_ext.py test --bundle models/global/strat_v1

Rows: data/train/strat_rows.npz (scripts/global/strat_rows.py; IGRA 1991-2025, holdout stations already dropped).
Split: the 44 comparison stations (data/kit/global_stations.csv) and every station within 1 deg of one are never trained on;
train 1991-2022 (<= 8000 soundings per station), validate 2023 (copula, QBO ablation), test 2024-25 (scored once).
test: E1 = test stations 2024-25 conditioned on the balloon's own 16-18 km; E2 = the 704 cases end to end from the global
model's runs (data/kit/site_elev/global_model_elev.npz) at 16-18 km. Baselines: the current extension (u, v held at 18 km, T
on the 1976 standard shape), Earth-GRAM 2016 NCEP (E2 only), station climatology (1991-2020, same month, hour within 2 h).
QBO index: observed monthly values up to 2025-12 only.
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from tempest.ingest.igra_to_heights import MISSING  # noqa: E402
from tempest.output.strat_ext import EXT_M, VARS, StratExt, features  # noqa: E402

KIT = os.path.join(ROOT, "data", "kit")
COND = (16_000, 17_000, 18_000)
BANDS = {"19-22": (19_000, 22_000), "23-26": (23_000, 26_000), "27-30": (27_000, 30_000), "32-34": (32_000, 34_000)}
CAP = 8000


def qbo_table():
    from tempest.ingest import indices
    t = indices.load()
    return t[t.index < "2026-01-01"]            # never 2026 values


def qbo_at(tab, times):
    from tempest.ingest import indices
    q = indices.at(tab, pd.DatetimeIndex(times))[:, 1:3]
    assert pd.DatetimeIndex(times).max() < pd.Timestamp("2026-01-01")
    return q


def load_rows():
    z = np.load(os.path.join(ROOT, "data", "train", "strat_rows.npz"))
    H = z["heights"]
    ic = [int(np.flatnonzero(H == h)[0]) for h in COND]
    ie = [int(np.flatnonzero(H == h)[0]) for h in EXT_M]
    d = {k: z[k] for k in ("time", "lat", "lon", "elev", "st", "station")}
    for v in VARS:
        a = z[v]
        d[v + "_c"] = np.where(a[:, ic] == MISSING, np.nan, a[:, ic] / 10).astype(np.float32)
        d[v + "_e"] = np.where(a[:, ie] == MISSING, np.nan, a[:, ie] / 10).astype(np.float32)
        del a
    assert d["time"].max() < np.datetime64("2026-01-01")
    return d


def test_station_mask(d):
    """per-station: within 1 deg of a comparison station."""
    s = pd.read_csv(os.path.join(KIT, "global_stations.csv"))
    la = np.array([np.median(d["lat"][d["st"] == i]) for i in range(len(d["station"]))])
    lo = np.array([np.median(d["lon"][d["st"] == i]) for i in range(len(d["station"]))])
    dlon = np.abs((lo[:, None] - s.lon.to_numpy()[None] + 180) % 360 - 180)
    near = (np.abs(la[:, None] - s.lat.to_numpy()[None]) <= 1) & (dlon <= 1)
    a, b = np.radians(la)[:, None], np.radians(s.lat.to_numpy())[None]   # audit AUD-028: plus 1 deg great circle (the box misses high-lat neighbours)
    near |= np.degrees(np.arccos(np.clip(np.sin(a) * np.sin(b) + np.cos(a) * np.cos(b) * np.cos(np.radians(dlon)), -1, 1))) <= 1
    m = near.any(1)
    assert np.isin(s.station, d["station"][m]).sum() >= 40, "comparison stations missing from the rows"
    return m


def xy(d, idx, tab, qbo=True):
    top = {v: d[v + "_c"][idx] for v in VARS}
    q = qbo_at(tab, d["time"][idx]) if qbo else np.zeros((len(idx), 2), np.float32)
    X = features(d["lat"][idx], d["lon"][idx], d["time"][idx], d["elev"][idx], top, q)
    Y = np.concatenate([d[v + "_e"][idx] - top[v][:, -1:] for v in VARS], 1)
    return X, Y


def splits(d, seed=0, fit_end=None):
    """fit_end None: train 1991-2022, val 2023, test 2024-25 (strat_v1). s1.110: fit_end Y -> train <= Y-1, val Y, no test."""
    rng = np.random.default_rng(seed)
    yr = d["time"].astype("datetime64[Y]").astype(int) + 1970
    ok = np.all([np.isfinite(d[v + "_c"]).all(1) for v in VARS], 0)
    tst = test_station_mask(d)[d["st"]]
    if fit_end is not None:
        assert fit_end <= 2021, "fit <= 2021 only (V3 lock)"
    tr_end, va_yr = (2022, 2023) if fit_end is None else (fit_end - 1, fit_end)
    tr = np.flatnonzero(ok & ~tst & (yr <= tr_end))
    keep = []
    for s in np.unique(d["st"][tr]):          # station balance: at most CAP soundings each
        i = tr[d["st"][tr] == s]
        keep.append(rng.choice(i, CAP, replace=False) if len(i) > CAP else i)
    te = np.flatnonzero(ok & tst & (yr >= 2024)) if fit_end is None else np.array([], np.int64)
    return np.sort(np.concatenate(keep)), np.flatnonzero(ok & ~tst & (yr == va_yr)), te, tst


def gauss_crps(mu, ls, y):
    import torch
    s = torch.exp(ls)
    z = (y - mu) / s
    n = torch.distributions.Normal(0.0, 1.0)
    return s * (z * (2 * n.cdf(z) - 1) + 2 * torch.exp(n.log_prob(z)) - 1 / np.sqrt(np.pi))


def fit(X, Y, Xv, Yv, width=256, depth=3, epochs=8, bs=4096, lr=2e-3, seed=0):
    import torch
    torch.manual_seed(seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    xm, xs = X.mean(0), np.maximum(X.std(0), 1e-3)
    rm, rs = np.nanmean(Y, 0), np.nanstd(Y, 0)
    prep = lambda A, B: (torch.tensor((A - xm) / xs, device=dev), torch.tensor(np.nan_to_num((B - rm) / rs), device=dev),
                         torch.tensor(np.isfinite(B), device=dev))
    Xt, Yt, Mt = prep(X, Y)
    Xvt, Yvt, Mvt = prep(Xv, Yv)
    k = Y.shape[1]
    layers, n_in = [], X.shape[1]
    for _ in range(depth):
        layers += [torch.nn.Linear(n_in, width), torch.nn.SiLU()]
        n_in = width
    net = torch.nn.Sequential(*layers, torch.nn.Linear(n_in, 2 * k)).to(dev)
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-4)
    steps = epochs * (len(Xt) // bs)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=steps)

    def loss(xb, yb, mb):
        o = net(xb)
        c = gauss_crps(o[:, :k], o[:, k:].clamp(-6, 3), yb)
        return (c * mb).sum() / mb.sum()

    for ep in range(epochs):
        perm = torch.randperm(len(Xt), device=dev)
        net.train()
        for j in range(len(Xt) // bs):
            b = perm[j * bs:(j + 1) * bs]
            opt.zero_grad()
            loss(Xt[b], Yt[b], Mt[b]).backward()
            opt.step()
            sch.step()
        net.eval()
        with torch.no_grad():
            vl = np.mean([loss(Xvt[i:i + 65536], Yvt[i:i + 65536], Mvt[i:i + 65536]).item() for i in range(0, len(Xvt), 65536)])
        print(f"  epoch {ep + 1}/{epochs}: val CRPS (standardised) {vl:.4f}", flush=True)
    lin = [m for m in net if isinstance(m, torch.nn.Linear)]
    w = {f"W{i}": m.weight.detach().cpu().numpy().T.astype(np.float32) for i, m in enumerate(lin)}
    w |= {f"b{i}": m.bias.detach().cpu().numpy().astype(np.float32) for i, m in enumerate(lin)}
    return dict(w, depth=np.int64(depth), xm=xm.astype(np.float32), xs=xs.astype(np.float32),
                rm=rm.astype(np.float32), rs=rs.astype(np.float32)), vl


def copula(ext, Xv, Yv):
    """correlation of standardised validation errors (pairwise complete), clipped to positive definite -> Cholesky."""
    mu, sd = ext.predict(Xv)
    Z = (Yv - mu) / sd
    k = Z.shape[1]
    C = np.eye(k)
    for i in range(k):
        for j in range(i):
            m = np.isfinite(Z[:, i]) & np.isfinite(Z[:, j])
            C[i, j] = C[j, i] = np.corrcoef(Z[m, i], Z[m, j])[0, 1]
    w, V = np.linalg.eigh(C)
    C = (V * np.maximum(w, 1e-4)) @ V.T
    dsq = np.sqrt(np.diag(C))
    return np.linalg.cholesky(C / np.outer(dsq, dsq)).astype(np.float32)


class _Loaded(StratExt):
    def __init__(self, z, qbo):
        self.W = [z[f"W{i}"] for i in range(int(z["depth"]) + 1)]
        self.b = [z[f"b{i}"] for i in range(int(z["depth"]) + 1)]
        self.xm, self.xs, self.rm, self.rs = z["xm"], z["xs"], z["rm"], z["rs"]
        self.L = np.eye(len(self.rm), dtype=np.float32)
        self.manifest = {"qbo": qbo}


def cmd_train(a):
    out = os.path.join(ROOT, a.out)
    if os.path.exists(out):
        sys.exit(f"{a.out} exists; never overwritten - pick a new --out")
    t0 = time.time()
    d = load_rows()
    tr, va, te, _ = splits(d, fit_end=a.fit_end)
    tab = qbo_table()
    print(f"rows: train {len(tr)} ({len(np.unique(d['st'][tr]))} stations), val {len(va)}, test {len(te)}", flush=True)
    res = {}
    for qbo in ([False] if a.no_qbo else [True, False]):
        X, Y = xy(d, tr, tab, qbo)
        Xv, Yv = xy(d, va, tab, qbo)
        print(f"fit qbo={qbo}", flush=True)
        w, vl = fit(X, Y, Xv, Yv, epochs=a.epochs)
        res[qbo] = (w, vl, Xv, Yv)
        del X, Y
    qbo = min(res, key=lambda q: res[q][1])
    w, vl, Xv, Yv = res[qbo]
    print(f"chosen qbo={qbo} (val {', '.join(f'qbo={q}: {r[1]:.4f}' for q, r in res.items())})", flush=True)
    w["chol"] = copula(_Loaded(w, qbo), Xv, Yv)
    os.makedirs(out)
    np.savez(os.path.join(out, "strat_ext.npz"), **w)
    yrs = ("1991-2022", 2023, "2024-2025") if a.fit_end is None else (f"1991-{a.fit_end - 1}", a.fit_end, None)
    json.dump({"qbo": bool(qbo), "ext_m": EXT_M.tolist(), "cond_m": list(COND), "train_years": yrs[0], "val_year": yrs[1],
               "test_years": yrs[2], "rows": "data/train/strat_rows.npz", "n_train": int(len(tr)), "n_val": int(len(va)),
               "cap_per_station": CAP, "val_crps_std": {str(q): float(r[1]) for q, r in res.items()},
               "minutes": round((time.time() - t0) / 60, 1)}, open(os.path.join(out, "manifest.json"), "w"), indent=1)
    json.dump({"passed": None, "note": "set by strat_ext.py test"}, open(os.path.join(out, "gates.json"), "w"))
    print(f"wrote {a.out} in {(time.time() - t0) / 60:.1f} min")


def crps(ens, y):
    from earthgram_global import crps as c
    return c(ens, y)


def current_ext(top, elev):
    """the shipped rule, per member: u, v held at 18 km; T keeps the 1976 standard shape above station elevation + 18 km."""
    from tempest_arknet.api import std_temperature
    elev = np.asarray(elev, float).reshape(-1, *([1] * (top["T"].ndim - 1)))
    shape = std_temperature(elev + EXT_M) - std_temperature(elev + 18_000.0)
    return {"u": np.repeat(top["u"][..., -1:], len(EXT_M), -1), "v": np.repeat(top["v"][..., -1:], len(EXT_M), -1),
            "T": top["T"][..., -1:] + shape}


def clim(d, rows_st, times, rng, M=100):
    """station's own 1991-2020 balloons, same month, hour within 2 h -> {v: (n, M, E)} (NaN when < 10)."""
    out = {v: np.full((len(times), M, len(EXT_M)), np.nan, np.float32) for v in VARS}
    yr = d["time"].astype("datetime64[Y]").astype(int) + 1970
    T = pd.DatetimeIndex(d["time"])
    for s in np.unique(rows_st):
        i_s = np.flatnonzero((d["st"] == s) & (yr <= 2020))
        mo, hr = T.month[i_s], T.hour[i_s]
        for i in np.flatnonzero(rows_st == s):
            tc = pd.Timestamp(times[i])
            dh = np.abs(((hr - tc.hour) + 12) % 24 - 12)
            idx = i_s[(mo == tc.month) & (dh <= 2)]
            if len(idx) < 10:
                continue
            pick = rng.choice(idx, M, replace=len(idx) < M)
            for v in VARS:
                out[v][i] = d[v + "_e"][pick]
    return out


def score(srcs, obs, groups, rng):
    """srcs {name: {v: (n, M, E)}}, obs {v: (n, E)} -> rows of CRPS / bias / cov90 per band, plus paired deltas."""
    from earthgram_global import boot
    rows, per = [], {}
    for name, s in srcs.items():
        for v in VARS:
            c = crps(s[v], obs[v])
            lo, hi = np.nanpercentile(s[v], 5, 1), np.nanpercentile(s[v], 95, 1)
            for b, (z0, z1) in BANDS.items():
                k = (EXT_M >= z0) & (EXT_M <= z1)
                cb = np.nanmean(np.where(np.isfinite(obs[v][:, k]), c[:, k], np.nan), 1)
                per[name, v, b] = cb
                e = np.nanmean(s[v][:, :, k], 1) - obs[v][:, k]
                inside = ((obs[v][:, k] >= lo[:, k]) & (obs[v][:, k] <= hi[:, k]))[np.isfinite(obs[v][:, k]) & np.isfinite(lo[:, k])]
                m, l, h = boot(cb, groups, rng, 500)
                rows.append(dict(source=name, var=v, band=b, n=int(np.isfinite(cb).sum()), crps=m, lo=l, hi=h,
                                 bias=float(np.nanmean(e)), cov90=float(inside.mean()) if inside.size else np.nan))
    deltas = []
    for base in [n for n in srcs if n != "strat"]:
        for v in VARS:
            for b in BANDS:
                dd = per["strat", v, b] - per[base, v, b]
                ok = np.isfinite(dd)
                m, l, h = boot(dd[ok], np.asarray(groups)[ok], rng, 2000)
                deltas.append(dict(vs=base, var=v, band=b, n=int(ok.sum()), delta=m, lo=l, hi=h,
                                   rel=m / np.nanmean(per[base, v, b][ok])))
    return pd.DataFrame(rows), pd.DataFrame(deltas)


def sample_ext(ext, lat, lon, when, elev, top, tab, seed, q=None):
    if q is None:
        q = qbo_at(tab, np.asarray(when, "datetime64[h]")) if ext.manifest["qbo"] else np.zeros((len(top["T"]), 2))
    return ext.sample(lat, lon, np.asarray(when, "datetime64[m]"), elev, top, q, seed=seed)


def qbo_ahead(tab, months, m, rng, h=12):
    """(len(months) * m, 2) qbo30, qbo50 as a launch planned h months ahead sees them: ridge draws from the record to then."""
    from tempest.ingest import index_forecast
    t = tab.dropna(subset=["oni", "qbo30", "qbo50", "wwv"])
    out, cache = [], {}
    for mo in pd.DatetimeIndex(months).to_period("M").to_timestamp():
        if mo not in cache:
            o = t[t.index <= mo - pd.DateOffset(months=h)]
            cache[mo] = o
        o = cache[mo]
        out.append(index_forecast.draw(o, o.index[-1], h, m, rng)[:, 1:3])
    return np.concatenate(out).astype(np.float32)


def cmd_test(a):
    if os.environ.get("TEMPEST_FINAL_GLOBAL") != "1":   # V3 s1.07: the test split is 2024-25 (locked); scored once already
        sys.exit("strat_ext test scores 2024-25, which are locked test years (V3 s1.07); no new runs")
    bundle = os.path.join(ROOT, a.bundle)
    outdir = os.path.join(ROOT, "results", "STRAT_" + os.path.basename(a.bundle.rstrip("/")))
    if os.path.exists(outdir):
        sys.exit(f"{outdir} exists; the test set is scored once")
    ext = StratExt(bundle)
    d = load_rows()
    *_, te, tst = splits(d)
    tab = qbo_table()
    rng = np.random.default_rng(7)
    M = 100
    # E1: oracle 16-18 km from the balloon itself
    e1 = np.sort(rng.choice(te, min(len(te), a.e1_max), replace=False))
    obs = {v: d[v + "_e"][e1] for v in VARS}
    top = {v: d[v + "_c"][e1] for v in VARS}
    srcs = {"strat": {v: np.empty((len(e1), M, len(EXT_M)), np.float32) for v in VARS}}
    for m in range(M):
        s = sample_ext(ext, d["lat"][e1], d["lon"][e1], d["time"][e1], d["elev"][e1], top, tab, seed=1000 + m)
        for v in VARS:
            srcs["strat"][v][:, m] = s[v]
    cur = current_ext(top, d["elev"][e1])
    srcs["current"] = {v: np.repeat(cur[v][:, None, :], 10, 1) for v in VARS}  # deterministic; crps() needs >= 10 members
    srcs["clim"] = clim(d, d["st"][e1], d["time"][e1], rng, M)
    r1, d1 = score(srcs, obs, d["st"][e1], rng)
    del srcs
    # E2: the 704 cases from the global model's own runs
    c = pd.read_csv(os.path.join(KIT, "global_cases.csv"))
    mod = np.load(os.path.join(KIT, a.model_file))
    from earthgram_global import heights
    H = heights()
    ic = [int(np.flatnonzero(H == h)[0]) for h in COND]
    assert (mod["case"] == c.case.to_numpy(str)).all()
    g = np.load(os.path.join(KIT, "global_earthgram_ncep_strat.npz"))
    assert (g["case"] == c.case.to_numpy(str)).all() and np.allclose(g["heights"], EXT_M)
    # observations for each case from the rows (station + launch hour)
    name_to_st = {n: i for i, n in enumerate(d["station"])}
    key = pd.Series(np.arange(len(d["time"])), index=pd.MultiIndex.from_arrays([d["st"], pd.DatetimeIndex(d["time"])]))
    key = key[~key.index.duplicated()]
    ct = pd.DatetimeIndex(pd.to_datetime(c.time_utc)).floor("h")
    st = c.station.map(name_to_st)
    ri = np.array([key.get((int(s), t), -1) if s == s else -1 for s, t in zip(st, ct)])
    print(f"E2: {np.sum(ri >= 0)} of {len(c)} cases matched to a balloon reaching 20 km")
    k = ri >= 0
    cc, ri = c[k].reset_index(drop=True), ri[k]
    obs = {v: d[v + "_e"][ri] for v in VARS}
    top = {v: mod[v][k][:, :, ic].astype(np.float64) for v in VARS}        # (n, M, 3)
    n, Mm = top["T"].shape[:2]
    flat = {v: top[v].reshape(n * Mm, 3) for v in VARS}
    good = np.all([np.isfinite(flat[v]).all(1) for v in VARS], 0)
    rep = lambda x: np.repeat(np.asarray(x), Mm)
    s = {v: np.full((n * Mm, len(EXT_M)), np.nan, np.float32) for v in VARS}
    out = sample_ext(ext, rep(cc.lat)[good], rep(cc.lon)[good], rep(ct[k].to_numpy("datetime64[h]"))[good],
                     rep(cc.elev)[good], {v: flat[v][good] for v in VARS}, tab, seed=11)
    for v in VARS:
        s[v][good] = out[v]
    q12 = {v: np.full((n * Mm, len(EXT_M)), np.nan, np.float32) for v in VARS}
    if ext.manifest["qbo"]:                    # honest variant: the QBO as a launch planned 12 months ahead would know it
        out = sample_ext(ext, rep(cc.lat)[good], rep(cc.lon)[good], rep(ct[k].to_numpy("datetime64[h]"))[good],
                         rep(cc.elev)[good], {v: flat[v][good] for v in VARS}, tab, seed=11,
                         q=qbo_ahead(tab, ct[k], Mm, np.random.default_rng(12))[good])
        for v in VARS:
            q12[v][good] = out[v]
    else:
        q12 = s
    cur = current_ext(top, cc.elev.to_numpy())
    base = {"current": cur, "gram": {v: g[v][k] for v in VARS}, "clim": clim(d, st[k].to_numpy(), ct[k], rng, M)}
    r2, d2 = score({"strat": {v: s[v].reshape(n, Mm, -1) for v in VARS}, **base}, obs, cc.station.to_numpy(), rng)
    r3, d3 = score({"strat": {v: q12[v].reshape(n, Mm, -1) for v in VARS}, **base}, obs, cc.station.to_numpy(), rng)
    os.makedirs(outdir)
    for nm, df in (("e1_scores", r1), ("e1_deltas", d1), ("e2_scores", r2), ("e2_deltas", d2),
                   ("e2_qbo12_scores", r3), ("e2_qbo12_deltas", d3)):
        df.to_csv(os.path.join(outdir, nm + ".csv"), index=False)
    gate = {"observed_qbo": gates(d2, r2), "qbo_forecast_12mo": gates(d3, r3)}
    gate["passed"] = gate["observed_qbo"]["passed"] and gate["qbo_forecast_12mo"]["passed"]
    json.dump(gate, open(os.path.join(outdir, "gate.json"), "w"), indent=1)
    pd.set_option("display.width", 200)
    for nm, df in (("E1 deltas (strat - base)", d1), ("E2 scores", r2), ("E2 deltas (strat - base)", d2),
                   ("E2 QBO 12 months ahead: deltas", d3)):
        print(f"\n{nm}\n{df.round(3).to_string(index=False)}")
    print(f"\ngate: {json.dumps(gate, indent=1)}")


def cmd_dev(a):
    """s1.111: DEV 2022-23 on the comparison stations (never trained on), conditioned on the balloon's own 16-18 km.
    'strat' = --bundle; deltas are strat minus each of --vs bundles, the old std76 rule ('current') and station climatology."""
    out = os.path.join(ROOT, a.out)
    if os.path.exists(out):
        sys.exit(f"{a.out} exists; never overwritten - pick a new --out")
    d = load_rows()
    *_, tst = splits(d)
    yr = d["time"].astype("datetime64[Y]").astype(int) + 1970
    ok = np.all([np.isfinite(d[v + "_c"]).all(1) for v in VARS], 0)
    dev = np.flatnonzero(ok & tst & ((yr == 2022) | (yr == 2023)))
    assert set(np.unique(yr[dev])) <= {2022, 2023}, "DEV 2022-23 only"
    tab = qbo_table()
    rng = np.random.default_rng(7)
    idx = np.sort(rng.choice(dev, min(len(dev), a.n_max), replace=False))
    M = 50
    obs = {v: d[v + "_e"][idx] for v in VARS}
    top = {v: d[v + "_c"][idx] for v in VARS}
    srcs = {}
    for nm, b in [("strat", a.bundle)] + [(os.path.basename(x.rstrip("/")), x) for x in a.vs]:
        ext = StratExt(os.path.join(ROOT, b))
        srcs[nm] = {v: np.empty((len(idx), M, len(EXT_M)), np.float32) for v in VARS}
        for m in range(M):
            s = sample_ext(ext, d["lat"][idx], d["lon"][idx], d["time"][idx], d["elev"][idx], top, tab, seed=1000 + m)
            for v in VARS:
                srcs[nm][v][:, m] = s[v]
    cur = current_ext(top, d["elev"][idx])
    srcs["current"] = {v: np.repeat(cur[v][:, None, :], 10, 1) for v in VARS}
    srcs["clim"] = clim(d, d["st"][idx], d["time"][idx], rng, M)
    os.makedirs(out)
    pd.set_option("display.width", 220)
    y = yr[idx]
    for tag, k in (("all", np.ones(len(idx), bool)), ("2022", y == 2022), ("2023", y == 2023)):
        r, dd = score({n: {v: s[v][k] for v in VARS} for n, s in srcs.items()}, {v: obs[v][k] for v in VARS},
                      d["st"][idx][k], rng)
        r.to_csv(os.path.join(out, f"scores_{tag}.csv"), index=False)
        dd.to_csv(os.path.join(out, f"deltas_{tag}.csv"), index=False)
        print(f"\n== DEV {tag}: n {int(k.sum())}, stations {len(np.unique(d['st'][idx][k]))}\n{r.round(3).to_string(index=False)}"
              f"\n-- deltas (strat - base)\n{dd.round(3).to_string(index=False)}", flush=True)
    json.dump({"bundle": a.bundle, "vs": a.vs, "n": int(len(idx)), "members": M, "years": [2022, 2023],
               "cond": "balloon's own 16-18 km", "stations": "comparison stations (+1 deg), never trained on"},
              open(os.path.join(out, "manifest.json"), "w"), indent=1)


def gates(d2, r2):
    vs = lambda b: d2[d2.vs == b]
    beat_cur = bool((vs("current").hi < 0).all())
    not_worse_gram = bool((vs("gram").lo <= 0).all())
    cov = r2[r2.source == "strat"].cov90
    cov_ok = bool(((cov >= 0.8) & (cov <= 0.97)).all())
    return {"beats_current_every_var_band": beat_cur, "not_significantly_worse_than_gram": not_worse_gram,
            "cov90_in_0.80_0.97": cov_ok, "passed": beat_cur and not_worse_gram and cov_ok}


def selfcheck():
    y = np.array([[0.0]])
    ens = np.linspace(-1, 1, 101)[None, :, None]
    assert abs(crps(ens, y)[0, 0] - 1 / 6) < 0.01                   # uniform(-1, 1) at 0: 1/2 - 1/3 = 1/6
    from tempest_arknet.api import std_temperature
    cur = current_ext({"u": np.array([[1.0, 2, 3]]), "v": np.zeros((1, 3)), "T": np.array([[0, 0, 216.65]])}, 0.0)
    assert np.allclose(cur["u"], 3) and np.isclose(cur["T"][0, EXT_M == 30_000][0], std_temperature(np.array([30_000.0]))[0])


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    t = sp.add_parser("train")
    t.add_argument("--out", default="models/global/strat_v1")
    t.add_argument("--no-qbo", action="store_true")
    t.add_argument("--epochs", type=int, default=8)
    t.add_argument("--fit-end", type=int, default=None, help="s1.110: train <= Y-1, validate Y (Y <= 2021); default = strat_v1 split")
    v = sp.add_parser("dev")
    v.add_argument("--bundle", default="models/global/strat_v2_fit2021")
    v.add_argument("--vs", nargs="*", default=["models/global/strat_v1"])
    v.add_argument("--out", default="data/kit/v3/upper/strat_dev_s1_111")
    v.add_argument("--n-max", type=int, default=20000)
    e = sp.add_parser("test")
    e.add_argument("--bundle", default="models/global/strat_v1")
    e.add_argument("--model-file", default="site_elev/global_model_elev.npz")
    e.add_argument("--e1-max", type=int, default=20000)
    sp.add_parser("selfcheck")
    a = ap.parse_args()
    selfcheck()
    {"train": cmd_train, "test": cmd_test, "dev": cmd_dev, "selfcheck": lambda a: print("selfcheck ok")}[a.cmd](a)


if __name__ == "__main__":
    main()
