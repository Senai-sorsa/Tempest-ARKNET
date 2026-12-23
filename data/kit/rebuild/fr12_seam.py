"""FR-12 R11-S1 (2026-12-11): the 18 km seam. Read-only. Pass rule in docs/plans/FINISHING_PLAN.md (FR-12).

Members (climate mode, per-launch seed, heights above the launch level) at GRUAN launches; |dV| and |dT| over 18 -> 19 km
(the seam) and 17 -> 18 km (model only) vs the same GRUAN profiles (data/gruan_heights, non-holdout).
Arms for the member value at 19 km:
  A  default: wind held at 18 km, T on the 1976 shape (isothermal 11-20 km) - tempest_arknet.api._extend_top
  B  strat_ext: the scored balloon-trained extension (tempest.output.strat_ext), QBO from the observed index table
  C* R11-S1: x19 = c19 + rho (s19 / s18) (x18 - c18) + sqrt(1 - rho^2) s19 eps, c / s = GRUAN site-month (+-1) mean / sd
     C_fit: rho fitted (u, v pooled; T), C_L3 / C_L5: rho = exp(-1 / L km)
Fit <= 2019, choose the C variant on VAL 2020-21, refit <= 2021, score once on DEV 2022-23.

  python -E -P -W ignore data/kit/rebuild/fr12_seam.py check
  python -E -P -W ignore data/kit/rebuild/fr12_seam.py run
"""
import argparse
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.getcwd())
Z = (16000, 17000, 18000, 19000)
HOURS = set(range(12, 24)) | set(range(0, 5))           # the generator's UTC hours


def gruan():
    """-> dict of arrays per launch: site, time, lat, lon, elev, u/v/T (n, 4) at Z (NaN-free at 17-19 km)."""
    from tempest.ingest.gruan_to_heights import load
    out = {k: [] for k in ("site", "time", "lat", "lon", "elev", "u", "v", "T")}
    for f in sorted(glob.glob("data/gruan_heights/*.npz")):
        d = load(f)
        y = d["time"].astype("datetime64[Y]").astype(int) + 1970
        k = y <= 2023                                    # never read later years
        i = [int(np.flatnonzero(d["heights"] == h)[0]) for h in Z]
        x = {c: d[c][k][:, i].astype(np.float64) for c in ("u", "v", "T")}
        ok = np.all([np.isfinite(x[c][:, 1:]).all(1) for c in x], 0)
        site = os.path.basename(f).split("_")[1].split("-")[0]
        out["site"] += [site] * int(ok.sum())
        for c in ("time", "lat", "lon", "elev"):
            out[c].append(np.asarray(d[c])[k][ok])
        for c in x:
            out[c].append(x[c][ok])
    g = {c: (np.array(v) if c == "site" else np.concatenate(v)) for c, v in out.items()}
    g["year"] = g["time"].astype("datetime64[Y]").astype(int) + 1970
    g["month"] = g["time"].astype("datetime64[M]").astype(int) % 12
    return g


def climate(g, last_year):
    """site-month (+-1) mean / sd of u, v, T at 18 and 19 km, plus rho fitted per variable group, from years <= last_year."""
    fit = g["year"] <= last_year
    tab = {}
    for s in np.unique(g["site"]):
        for m in range(12):
            dm = np.minimum((g["month"] - m) % 12, (m - g["month"]) % 12)
            k = fit & (g["site"] == s) & (dm <= 1)
            if k.sum() < 20:
                continue
            tab[(s, m)] = {c: (g[c][k][:, 2:4].mean(0), g[c][k][:, 2:4].std(0) + 1e-6) for c in ("u", "v", "T")}
    za = {c: [] for c in ("u", "v", "T")}
    for j in np.flatnonzero(fit):
        t = tab.get((g["site"][j], g["month"][j]))
        if t:
            for c in za:
                za[c].append((g[c][j, 2:4] - t[c][0]) / t[c][1])
    rho = {c: float(np.corrcoef(np.array(za[c]).T)[0, 1]) for c in za}
    rho_uv = 0.5 * (rho["u"] + rho["v"])
    return tab, {"u": rho_uv, "v": rho_uv, "T": rho["T"]}


def members(g, j, n, seed):
    from tempest_arknet import api
    import pandas as pd
    when = pd.Timestamp(g["time"][j]).tz_localize("UTC")
    df, _ = api.global_atmosphere(float(g["lat"][j]), float(g["lon"][j]), when, n=n, seed=seed, elevation=float(g["elev"][j]))
    return {c: df[[f"{c}_{h}" for h in Z[:3]]].to_numpy(np.float64) for c in ("u", "v", "T")}, when


def arm19(arm, top, site, month, when, lat, lon, elev, tab, rho, rng):
    """top {c: (n, 3) at 16, 17, 18 km} -> {c: (n,)} at 19 km."""
    from tempest_arknet.api import std_temperature
    if arm == "A":
        return {"u": top["u"][:, 2], "v": top["v"][:, 2], "T": top["T"][:, 2] + std_temperature(elev + 19000.0) - std_temperature(elev + 18000.0)}
    if arm == "B":
        from tempest_arknet import api
        from tempest.output.strat_ext import EXT_M
        tq = api._qbo_table()
        q = np.tile(tq.loc[when.tz_convert(None).to_period("M").to_timestamp(), ["qbo30", "qbo50"]].to_numpy(float), (len(top["T"]), 1))
        s = api._strat_ext(api.STRAT_BUNDLE).sample(lat, lon, when.tz_convert(None).to_datetime64(), elev, top, q, seed=int(rng.integers(1 << 31)))
        i = int(np.flatnonzero(EXT_M == 19000.0)[0])
        return {c: s[c][:, i] for c in ("u", "v", "T")}
    t = tab.get((site, month))
    if t is None:
        return None
    out = {}
    for c in ("u", "v", "T"):
        (m18, m19), (s18, s19) = t[c]
        r = rho[c]
        x18 = top[c][:, 2]
        if arm == "I":     # variant: increment form, anomaly about the members' own 18 km mean (a model bias vs GRUAN climate is carried, not stepped)
            mm = x18.mean()
            out[c] = x18 + (m19 - m18) + (r * s19 / s18 - 1.0) * (x18 - mm) + np.sqrt(max(1 - r * r, 0.0)) * s19 * rng.standard_normal(len(x18))
        else:
            out[c] = m19 + r * (s19 / s18) * (x18 - m18) + np.sqrt(max(1 - r * r, 0.0)) * s19 * rng.standard_normal(len(x18))
    return out


def rhos(rho_fit, variant):
    if variant in ("C_fit", "I_fit"):
        return rho_fit
    if "_W" in variant:           # e.g. I_W5T10: wind L 5 km, T L 10 km
        lw, lt = variant.split("_W")[1].split("T")
        return {"u": float(np.exp(-1.0 / float(lw))), "v": float(np.exp(-1.0 / float(lw))), "T": float(np.exp(-1.0 / float(lt)))}
    L = float(variant.split("_L")[1])
    return {c: float(np.exp(-1.0 / L)) for c in ("u", "v", "T")}


def stats(dv, dt):
    return np.array([np.median(dv), np.percentile(dv, 90), np.median(dt), np.percentile(dt, 90)])


def evaluate(g, idx, tab, rho_fit, arms, n, seed):
    """-> {arm: ratio array (4,) for 18->19}, ref ratios 17->18, n launches used."""
    tv, tt, mv = [], [], {a: [] for a in arms}
    mt = {a: [] for a in arms}
    rv, rt, mrv, mrt = [], [], [], []
    used = 0
    for k, j in enumerate(idx):
        if (g["site"][j], g["month"][j]) not in tab:
            continue
        try:
            top, when = members(g, j, n, seed * 100003 + k)
        except Exception as e:                         # a launch the generator cannot serve: skip, counted below
            print(f"  skip launch {j}: {type(e).__name__}", flush=True)
            continue
        rng = np.random.default_rng([seed, k])
        res = {}
        for a in arms:
            r = arm19(a[0] if a in ("A", "B") else ("I" if a.startswith("I") else "C"), top, g["site"][j], g["month"][j], when, float(g["lat"][j]),
                      float(g["lon"][j]), float(g["elev"][j]), tab, rho_fit if a in ("A", "B") else rhos(rho_fit, a), rng)
            res[a] = r
        used += 1
        tv.append(np.hypot(g["u"][j, 3] - g["u"][j, 2], g["v"][j, 3] - g["v"][j, 2]))
        tt.append(abs(g["T"][j, 3] - g["T"][j, 2]))
        rv.append(np.hypot(g["u"][j, 2] - g["u"][j, 1], g["v"][j, 2] - g["v"][j, 1]))
        rt.append(abs(g["T"][j, 2] - g["T"][j, 1]))
        mrv.append(np.hypot(top["u"][:, 2] - top["u"][:, 1], top["v"][:, 2] - top["v"][:, 1]))
        mrt.append(np.abs(top["T"][:, 2] - top["T"][:, 1]))
        for a in arms:
            mv[a].append(np.hypot(res[a]["u"] - top["u"][:, 2], res[a]["v"] - top["v"][:, 2]))
            mt[a].append(np.abs(res[a]["T"] - top["T"][:, 2]))
    truth = stats(np.array(tv), np.array(tt))
    out = {a: stats(np.concatenate(mv[a]), np.concatenate(mt[a])) / np.maximum(truth, 1e-9) for a in arms}
    ref = stats(np.concatenate(mrv), np.concatenate(mrt)) / stats(np.array(rv), np.array(rt))
    return out, ref, truth, used


def fmt(r):
    return "  ".join(f"{k} {v:.2f}" for k, v in zip(("dV_med", "dV_p90", "dT_med", "dT_p90"), r))


def passes(r):
    return bool(np.all((r >= 0.85) & (r <= 1.15)))


def pick(g, years, m, rng):
    k = np.flatnonzero(np.isin(g["year"], years) & np.isin(g["time"].astype("datetime64[h]").astype(int) % 24, list(HOURS)))
    return np.sort(rng.choice(k, min(m, k.size), replace=False))


def run(a):
    g = gruan()
    print(f"GRUAN launches with 17-19 km: {len(g['year'])} (<= 2023 read)", flush=True)
    rng = np.random.default_rng(12)
    tab, rho = climate(g, 2019)
    print(f"fit <= 2019: {len(tab)} site-months, rho fitted {rho}", flush=True)
    val = pick(g, [2020, 2021], a.n_val, rng)
    out, ref, truth, used = evaluate(g, val, tab, rho, tuple(a.arms), a.n, 0)
    print(f"VAL 2020-21: {used} launches; truth 18->19 med/p90 |dV| {truth[0]:.2f}/{truth[1]:.2f} |dT| {truth[2]:.2f}/{truth[3]:.2f}; "
          f"ref 17->18 ratios: {fmt(ref)}", flush=True)
    for k, r in out.items():
        print(f"  {k:6s} {fmt(r)} -> {'PASS' if passes(r) else 'FAIL'}  dist {np.abs(np.log(r)).sum():.3f}", flush=True)
    c = min((k for k in out if k[0] in "CI"), key=lambda k: (not passes(out[k]), np.abs(np.log(out[k])).sum()))
    print(f"chosen C variant on VAL: {c}", flush=True)
    tab, rho = climate(g, 2021)
    print(f"refit <= 2021: {len(tab)} site-months, rho fitted {rho}", flush=True)
    dev = pick(g, [2022, 2023], a.n_dev, rng)
    verdict = {}
    for seed in (0, 1):
        out, ref, truth, used = evaluate(g, dev, tab, rho, ("A", "B", c), a.n, seed)
        print(f"DEV 2022-23 seed {seed}: {used} launches; truth 18->19 med/p90 |dV| {truth[0]:.2f}/{truth[1]:.2f} "
              f"|dT| {truth[2]:.2f}/{truth[3]:.2f}; ref 17->18 ratios: {fmt(ref)}", flush=True)
        for k, r in out.items():
            verdict.setdefault(k, []).append(passes(r))
            print(f"  {k:6s} {fmt(r)} -> {'PASS' if passes(r) else 'FAIL'}", flush=True)
    for k, v in verdict.items():
        print(f"verdict {k}: {'PASS' if all(v) else 'FAIL'} (seed-1 twin {'same' if v[0] == v[1] else 'differs'})")


def _check():
    rng = np.random.default_rng(0)
    tab = {("X", 0): {c: (np.array([10.0, 12.0]), np.array([2.0, 3.0])) for c in ("u", "v", "T")}}
    top = {c: np.tile([0.0, 0.0, 10.0], (2000, 1)) for c in ("u", "v", "T")}
    r = arm19("C", top, "X", 0, None, 0, 0, 0, tab, {"u": 1.0, "v": 1.0, "T": 1.0}, rng)
    assert np.allclose(r["u"], 12.0), "rho 1, x18 = clim: x19 = clim19"
    r = arm19("C", top, "X", 0, None, 0, 0, 0, tab, {"u": 0.0, "v": 0.0, "T": 0.0}, rng)
    assert abs(r["u"].mean() - 12) < 0.3 and abs(r["u"].std() - 3) < 0.3, "rho 0: clim draw"
    a = arm19("A", top, "X", 0, None, 0, 0, 0.0, tab, None, rng)
    assert np.allclose(a["u"], 10.0) and np.allclose(a["T"], 10.0), "A: held wind, isothermal T at 18-19 km"
    assert abs(rhos(None, "C_L3")["u"] - np.exp(-1 / 3)) < 1e-12
    q = rhos(None, "I_W5T10")
    assert abs(q["v"] - np.exp(-1 / 5)) < 1e-12 and abs(q["T"] - np.exp(-0.1)) < 1e-12
    b = {c: np.tile([0.0, 0.0, 30.0], (2000, 1)) for c in ("u", "v", "T")}
    r = arm19("I", b, "X", 0, None, 0, 0, 0, tab, {"u": 1.0, "v": 1.0, "T": 1.0}, rng)
    assert np.allclose(r["u"], 32.0), "I, rho 1: x19 = x18 + climate step, no pull to the climate mean"
    print("self-check ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "run"])
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--n-val", type=int, default=250)
    ap.add_argument("--n-dev", type=int, default=400)
    ap.add_argument("--arms", nargs="+", default=["A", "B", "C_fit", "C_L3", "C_L5"], help="variants: C_L<km>, I_fit, I_L<km>, I_W<km>T<km>")
    a = ap.parse_args()
    _check() if a.cmd == "check" else run(a)
