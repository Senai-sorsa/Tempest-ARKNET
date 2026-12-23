"""Served wind at 36-76 km against rocketsondes 1969-88 (23 stations; not used in any fit; no other wind reference exists there).
Usage: rocket_wind.py <rocket.npz>. Emulates the served chain as w2_noisy.run does: input column = rocket column at 18-34 km (gaps filled
with the F1a climatology + the lowest seen departure) + made-up 18-34 km errors, 8 members.
Arms: served; w = F1a weight with an honest spread; sd table A = MERRA-2 errors 2016-21 (|lat| zone x season, shrunk), table R = rocket errors
1969-78, scored on 1979-88 only. eq = MERRA-2 tropical climatology layer (0r1). rclim = station-month mean and sd of 1969-78 rockets.
RULE (set before the run), v, |lat| >= 15, 36-70 km: (1) sd table A alone beats served, (2) w .25 + table A beats table A alone; station-month
bootstrap CI < 0, and better at >= 80 % of stations with >= 200 soundings. Same two questions for |lat| < 15, reported with 4-5 stations, so weak.
u: w .25 / .5 / .75 with table A const, same rule against served; no choice is made here beyond pass or fail.
Known limits: launches near local noon (tide does not average out); real wind holds small waves and 1-3 m/s sensor noise; other decades."""
import os, sys
RK = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from common import load, crps_g, boot_ratio, bi, BANDS, ZO, np, uf
from w1_wind import join
from w2_noisy import run, arm

pick = lambda d, k: {a: v[::k] for a, v in d.items()}


def cell(d):
    z = np.digitize(np.abs(d["lat"]), [15, 40, 60])
    m = (d["month"].astype(int) + np.where(d["lat"] < 0, 6, 0)) % 12
    return z * 4 + ((m + 1) % 12) // 3


def table(d, e2):
    c = np.nanmean(e2, 0); k = cell(d)
    n = np.stack([np.isfinite(e2[k == j]).sum(0) for j in range(16)]); s = np.stack([np.nansum(e2[k == j], 0) for j in range(16)])
    return np.sqrt((s + 40 * c) / (n + 40)), np.sqrt(c)


def rockets():
    r = dict(np.load(RK, allow_pickle=False)); zg = r["Z"]; B = uf.load()
    t = r["t"]; day = t.astype("M8[D]"); y = t.astype("M8[Y]").astype(int) + 1970; mo = t.astype("M8[M]").astype(int) % 12
    d = dict(lat=r["lat"].astype(float), lon=(r["lon"].astype(float) + 180) % 360 - 180, month=mo, year=y,
             doy=(day - t.astype("M8[Y]").astype("M8[D]")).astype(int).astype(float), hour=(t - day.astype("M8[m]")).astype(int) / 60.0, st=r["station"], wsen=r["wsen"])
    c = uf._clim_cols(B["clim"], d["lat"], mo); q = uf.geometric(uf.Z)
    if q.max() > 1000: zq = q
    zz = zg * (1000.0 if zg.max() < 1000 else 1.0)
    X = np.full((len(t), 5, uf.Z.size), np.nan)
    for i, k in enumerate(("T", "U", "V")):
        for a in range(len(t)):
            X[a, i] = np.interp(zq, zz, r[k][a].astype(float))
        X[:, i][~np.isfinite(X[:, i])] = np.nan
    lp = np.array([np.interp(zq[uf.K34], zz, p.astype(float)) for p in r["LNP"]]) + np.log(100.0)      # LNP is ln hPa, F1a wants ln Pa (first run, rocket_wind.log, missed this: its F1a arms are invalid)
    assert 6.0 < np.nanmedian(lp) < 7.0
    Y = X[:, 1:3, uf.OUT_K].copy()
    ok = np.isfinite(X[:, 1, uf.K34]) & np.isfinite(X[:, 2, uf.K34]) & np.isfinite(Y[:, 0, :6]).all(1)
    for i in range(3):                                   # fill inputs downwards with the departure of the lowest seen level
        an = X[:, i, :9] - c[:, i, :9]
        for j in range(7, -1, -1):
            an[:, j] = np.where(np.isfinite(an[:, j]), an[:, j], an[:, j + 1])
        X[:, i, :9] = c[:, i, :9] + np.where(np.isfinite(an), an, 0.0)
    cell_o3 = {}
    for a in range(len(t)):
        k = (d["st"][a], mo[a], 6 <= d["hour"][a] < 18)
        if k not in cell_o3:
            cell_o3[k] = uf.o3_column(B, d["lat"][a], d["lon"][a], mo[a], d["hour"][a])
        X[a, 3, :9] = cell_o3[k]
    i34 = uf.features  # ln p: rocket value, else the median of the station-month
    miss = ~np.isfinite(lp)
    med = np.nanmedian(lp)
    for s in np.unique(d["st"]):
        for m in range(12):
            g = (d["st"] == s) & (mo == m)
            if g.any():
                v = lp[g][np.isfinite(lp[g])]; lp[g & miss] = np.median(v) if len(v) else med
    X[:, 4, :] = lp[:, None]
    X[:, :3, 9:] = np.where(np.isfinite(X[:, :3, 9:]), X[:, :3, 9:], 0.0)
    d.update(X=X, Y=Y)
    return {k: v[ok] for k, v in d.items()}


if __name__ == "__main__":
    d = rockets(); n = len(d["lat"]); print("soundings used", n, "| finite v by level", np.isfinite(d["Y"][:, 1]).sum(0).tolist(), flush=True)
    o = run(d, 3)
    tr = pick(join(load("saber", 2016, 2021), load("mls", 2016, 2021)), 5); ot = run(tr, 1)
    if "month" in tr: tr["month"] = tr["month"].astype(int)
    from tempest_arknet import api
    import pandas as pd
    from types import SimpleNamespace as NS
    clu = np.unique(np.char.add(np.char.add(d["st"].astype(str), "_"), (d["year"] * 12 + d["month"]).astype(str)), return_inverse=True)[1]
    q = bi(36, 70); early = d["year"] <= 1978; zg = uf.geometric(ZO); save = {}
    for i, c in ((1, "u"), (2, "v")):
        y, yt = d["Y"][:, i - 1], tr["X"][:, i, uf.OUT_K].astype(float); w0 = 0.5 if c == "u" else 0.0
        E = {"served": arm(o[c], w0)}
        for w in (0, .25, .5, .75, 1.0):
            m = arm(o[c], w)[0]; TA, CA = table(tr, (yt - arm(ot[c], w)[0]) ** 2); TR, _ = table({k: v[early] for k, v in d.items()}, (y - m)[early] ** 2)
            E[f"w{w:g}+A"] = (m, TA[cell(d)]); E[f"w{w:g}+Aconst"] = (m, np.broadcast_to(CA, m.shape)); E[f"w{w:g}+R"] = (m, TR[cell(d)])
        eqm = np.full_like(y, np.nan); L = o[c][2]; mk = {}
        for a in np.flatnonzero(np.abs(d["lat"]) < 15):
            k = (d["st"][a], d["month"][a], 6 <= d["hour"][a] < 18)
            if k not in mk:
                z, u, v, _ = api._upper_wind_eq(NS(lat=d["lat"][a], lon=d["lon"][a], elev_m=0.0), pd.Timestamp(f"2020-{d['month'][a]+1:02d}-15T{12 if k[2] else 0:02d}", tz="UTC"))
                x = u if c == "u" else v; mk[k] = (np.interp(zg, z, x), np.interp(uf.geometric(34e3), z, x))
            eqm[a] = mk[k][0] + (d["X"][a, i, 8] - mk[k][1]) * np.exp(-(zg - zg[0]) / 30e3)
        E["eq+Aconst"] = (eqm, E["w0+Aconst"][1])
        rm, rs = np.full_like(y, np.nan), np.full_like(y, np.nan)
        for s in np.unique(d["st"]):
            for m in range(12):
                g = (d["st"] == s) & (np.minimum((d["month"] - m) % 12, (m - d["month"]) % 12) <= 1) & early; h = (d["st"] == s) & (d["month"] == m)
                if g.sum() >= 30:
                    with np.errstate(all="ignore"):
                        k = np.isfinite(y[g]).sum(0) >= 20
                        rm[h] = np.where(k, np.nanmean(y[g], 0), np.nan); rs[h] = np.where(k, np.nanstd(y[g], 0), np.nan)
        E["rclim"] = (rm, rs)
        for zn, g0 in (("|lat|<15", np.abs(d["lat"]) < 15), ("15-40", (np.abs(d["lat"]) >= 15) & (np.abs(d["lat"]) < 40)), (">=40", np.abs(d["lat"]) >= 40), ("|lat|>=15", np.abs(d["lat"]) >= 15)):
            for per, g in (("all", g0), ("1979-88", g0 & ~early)):
                C = {k: np.where(np.isfinite(y[g]), crps_g(y[g], m[g], s[g]), np.nan) for k, (m, s) in E.items()}
                P = {k: np.nanmean(v[:, q], 1) for k, v in C.items()}; sv = E["served"]
                print(f"\n{c} {zn} {per} n {g.sum()} stations {len(np.unique(d['st'][g]))} | served sd", " ".join("%.1f" % np.sqrt((sv[1][g][:, bi(*B)] ** 2).mean()) for B in BANDS),
                      "| rms", " ".join("%.1f" % np.sqrt(np.nanmean((y - sv[0])[g][:, bi(*B)] ** 2)) for B in BANDS), "| bias served", " ".join("%.1f" % np.nanmean((sv[0] - y)[g][:, bi(*B)]) for B in BANDS),
                      "| f1a", " ".join("%.1f" % np.nanmean((E['w1+A'][0] - y)[g][:, bi(*B)]) for B in BANDS))
                for k, (m, s) in E.items():
                    if (k.endswith("+R") or k == "rclim") and per == "all" or (k.startswith("eq") and zn != "|lat|<15"): continue
                    if per != "all" and "A" in k and "const" not in k: continue
                    ref = "w0+A" if per == "all" else "w0+R"
                    st = [np.nanmean(P[k][d["st"][g] == x]) / np.nanmean(P["served"][(d["st"][g] == x)]) < 1 for x in np.unique(d["st"][g]) if (d["st"][g] == x).sum() >= 200]
                    cov = np.where(np.isfinite(y[g]), np.abs(y[g] - m[g]) < 1.645 * s[g], np.nan)
                    print(f"  {k:12s} vs served %6.1f [%6.1f, %6.1f]" % boot_ratio(P[k], P["served"], clu[g]), "vs spread only %6.1f [%6.1f, %6.1f]" % boot_ratio(P[k], P[ref], clu[g]), "|",
                          " ".join("%6.1f" % (100 * np.nanmean(np.where(np.isfinite(C[k]), C[k], np.nan)[:, bi(*B)]) / np.nanmean(np.where(np.isfinite(C[k]), C["served"], np.nan)[:, bi(*B)]) - 100) for B in BANDS),
                          "| cover90", " ".join("%.2f" % np.nanmean(cov[:, bi(*B)]) for B in BANDS), "| stations better %d/%d" % (sum(st), len(st)), flush=True)
        save[c] = np.stack([E[f"w{w:g}+A"][0] for w in (0, 1.0)]).astype("f4")
    np.savez_compressed(os.path.join(os.path.dirname(RK), "rocket_served2.npz"), u=save["u"], v=save["v"], Y=d["Y"].astype("f4"), X=d["X"][:, :5, :9].astype("f4"), **{k: d[k] for k in ("lat", "lon", "month", "year", "doy", "hour", "st", "wsen")})
