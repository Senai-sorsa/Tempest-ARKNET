"""Lane E s1.158 (a) / s1.159: top-up spread for the served u, v above 34 km (api.UPPER_WIND_SPREAD, opt-in).

build <out_dir>: fits the top-up tables on MERRA-2 2016-21 (SABER + MLS rows, 1 in 5, as rocket_wind.py), emulated served chain
  (w2_noisy.run, seed 1): mean = served (v: layer, F1a weight 0; u: F1a weight 0.5). For each cell (|lat| zone [15, 40, 60] x
  season) and height: table A = shrunk rms error (rocket_wind.table, weight 40 to the column mean); served var = the same shrunk
  mean of the emulated served var over all fit rows of the cell (not one launch's members); top-up sd = sqrt(max(A^2 - var, 0)).
  u_const = the same from the column mean (constant per height). Height correlation of the added noise = correlation of the fit
  errors scaled by table A (2016-21 MERRA-2; bundle keys chol_u / chol_v, swappable). ramp_m = 2 km above the knot.
  Refuses to overwrite.
hold-top <src_bundle> <out_dir> <z_km>: copy of a bundle with every table row above geopotential z_km (ZO grid) set to the
  z_km row (v1b: 74, the 76 km row dropped in some cells). Refuses to overwrite; the source stays.
judge <bundle_dir> <rocket.npz> <out.json>: served members vs served + top-up members (api.upper_wind_topup, the served code)
  on rocketsondes 1969-88 (not in any fit) and DEV 2022-23 (MLS balance wind |lat| >= 15, MERRA-2 at all rows and 00 / 12 UTC rows).
  Fair CRPS of 8 members, 36-70 km; station-month (rockets) or day (DEV) bootstrap; stations better (>= 200 soundings);
  cov90 (Gaussian from member mean, sd) 40-66 km; 2 km step CRPS 36-48 and 36-70 km. Rules: plan rows s1.158, s1.159.
judge-a2 <bundle_dir> <rocket.npz> <out.json>: (a2) five numbers (g1_spread.py, fit 2016-21 on MERRA-2): top-up sd per row =
  sqrt(max(sd5^2 - served member var, 0)), same noise draws and chol as (a); scored against (a) (table keys v, u) and served.
judge-b <bundle_dir> <rocket.npz> <out.json>: s1.158 (b), v only: daily 24 h tide (MERRA-2 00 / 12 UTC month means 1991-2021,
  physics_instr rk.tide) on the layer mean, full size, anchored at 34 km (tide(z) - tide(34 km) exp(-(z - 36 km) / 30 km)). Arms on
  the same noise draws: A = (a) served + bundle table v; BT = tide mean + table and chol refit on the tide mean (fit rows as build,
  rows above 74 km held, as v1b); B5 = tide mean + five numbers x one factor k, k set so cov90 40-66 km = .90 on the fit rows
  (|lat| >= 15, MERRA-2 truth), before any rocket is read. BT vs A, B5 vs BT, B5 vs A on rockets, balance wind, MERRA-2 (all, 00/12).
judge-c <bundle_dir> <rocket.npz> <out.json>: s1.158 (c)/(d) without the tide (0wz FAIL): v mean = w x F1a + (1 - w) x layer,
  w 0.25 (c) and 0.5 (d); five numbers refitted for each mean (min Gaussian CRPS on the fit rows, Powell, as g1_spread.fit), top-up
  as (a2). Scored against (a2) as shipped (FIVE, w 0) and (d) against (c), same noise draws; w 0 refit shown as a control.
build-waves <sheet2.npz> <out_dir>: s1.175 wave bundle (api.UPPER_WIND_WAVES): u-u and v-v wave covariance = the SABER wave map
  W_s2 of smooth_waves.md (SABER T 2016-21, AR shape, wind by 5/3 energy ratio, no rocket number); u-v cross = sign(lat) x TURN x
  the quadrature (Hilbert) pair of that shape (s4_dev turning, c 0.5-0.6 fit on rockets 1969-78 x .9 -> 0.5). Joint (42 x 42) matrix
  per hemisphere, eigenvalues clipped at 0, Cholesky; ramp 2 km from the knot (fresh start at 36 km). Refuses to overwrite.
judge-w <spread_bundle> <waves_bundle> <rocket.npz> <out.json>: s1.175. Arms on the same draws: today (served), a2 (FIVE, w 0 v /
  .5 u), W1 = a2 + waves (api.upper_wind_waves, the served code), C = (c) v mean w .25 with its refit five numbers (0x0), W2 = C +
  waves. Rockets 1969-88 |lat| >= 15 (unseen stations; < 15 shown), members WITH rocket noise (1.5 exp(.027 (z - 40)) m/s, independent
  per member and level, same draw in every arm) for the rocket rules, without it also shown; DEV 2022-23 balance wind and MERRA-2
  without noise. Rules (plan s1.175, set before the run): cov90 .87-.93 in 40-46 / 48-56 / 58-66 / 68-70 km for u and v; 2 km step
  CRPS 36-70 km vs today <= -4 % (u) and <= -8 % (v); energy score (u, v column 36-60 km, complete rows) vs a2: KILL if CI lower > 0;
  variogram score (p .5) reported. W2 also: v level CRPS 36-70 km vs a2 not worse on rockets and balance wind (= CI lower end <= 0).
  Layers past 9.8 K/km: no T is drawn, served T unchanged (not applicable). Join at 34-36 km: separate step (s5_join with this draw).
CPU only. Fit years <= 2021; DEV 2022-23 look only; no 2024+ (common.load asserts)."""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
R = os.path.join(ROOT, "docs", "ideas", "upper_levels_2026-12-22")
sys.path[:0] = [os.path.join(R, "scripts_upper_34_80"), os.path.join(R, "scripts_main"), ROOT]


def fit_rows():
    from common import load
    from w1_wind import join
    tr = {a: v[::5] for a, v in join(load("saber", 2016, 2021), load("mls", 2016, 2021)).items()}
    tr["month"] = tr["month"].astype(int)
    return tr


def members(o, c, w, seed):
    """emulated served members (8, n, 21) of wind c at F1a weight w; F1a draws = mean + sd x corr_eps (as upper_f1a)."""
    from common import uf
    import numpy as np
    F, s, L = o[c]
    if w == 0.0:
        return L.copy()
    e = np.stack([uf.corr_eps(F.shape[1], seed * 100 + m) for m in range(F.shape[0])])
    return w * (F + s * e) + (1 - w) * L


def hold_top(src, out, z_km):
    import numpy as np
    from common import ZO
    assert not os.path.exists(out), f"{out} exists: new tag"
    B = {a: v for a, v in np.load(os.path.join(src, "upper_wind_spread.npz"), allow_pickle=False).items()}
    j = int(np.flatnonzero(np.isclose(np.asarray(ZO, float), z_km * 1e3))[0])
    for key in ("u", "u_const", "v"):
        B[key] = B[key].copy(); B[key][:, j + 1:] = B[key][:, j:j + 1]
    os.makedirs(out)
    np.savez(os.path.join(out, "upper_wind_spread.npz"), **B)
    with open(os.path.join(out, "README.txt"), "x") as f:
        f.write(f"hold-top of {os.path.basename(src)}: table rows above {z_km:g} km (ZO) = the {z_km:g} km row; rest as the source.\n")
    print("hold-top", src, "->", out, "row", j, flush=True)


def build(out):
    import numpy as np
    from common import uf, ZO
    from w2_noisy import run, arm
    from rocket_wind import table, cell
    assert not os.path.exists(out), f"{out} exists: new tag"
    tr = fit_rows(); ot = run(tr, 1); k = cell(tr)
    res, info = {}, {"fit": "SABER+MLS rows 2016-21 1 in 5, truth MERRA-2", "rows": int(len(tr["lat"]))}
    for i, c in ((1, "u"), (2, "v")):
        w = 0.5 if c == "u" else 0.0
        m, s = arm(ot[c], w); yt = tr["X"][:, i, uf.OUT_K].astype(float)
        e2 = (yt - m) ** 2; e2[~np.isfinite(e2)] = np.nan
        TA, CA = table(tr, e2); VA, VC = table(tr, np.where(np.isfinite(e2), s * s, np.nan))
        TA2, VA2 = TA ** 2, VA ** 2
        res[c] = np.sqrt(np.maximum(TA2 - VA2, 0.0)).astype("f4")
        info[f"{c}_cells_served_wider"] = int((VA2 > TA2).sum()); info[f"{c}_cells"] = int(TA2.size)
        info[f"{c}_table_sd_by_band"] = [round(float(np.sqrt((TA2[:, j]).mean())), 2) for j in (0, 5, 10, 15, 20)]
        info[f"{c}_served_sd_by_band"] = [round(float(np.sqrt((VA2[:, j]).mean())), 2) for j in (0, 5, 10, 15, 20)]
        if c == "u":
            res["u_const"] = np.broadcast_to(np.sqrt(np.maximum(CA ** 2 - VC ** 2, 0.0)), TA.shape).astype("f4").copy()
            info["u_const_heights_served_wider"] = int((VC > CA).sum())
        r = (yt - m) / TA[k]
        C = np.ma.corrcoef(np.ma.masked_invalid(r).T).filled(0.0)
        C = 0.5 * (C + C.T); ev, V = np.linalg.eigh(C); C = (V * np.maximum(ev, 1e-4)) @ V.T
        d = np.sqrt(np.diag(C)); C = C / d[:, None] / d[None]
        res["chol_" + c] = np.linalg.cholesky(C + 1e-9 * np.eye(len(C))).astype("f8")
        info[f"{c}_corr_2km_4km_10km"] = [round(float(np.mean(np.diag(C, j))), 3) for j in (1, 2, 5)]
    os.makedirs(out)
    np.savez_compressed(os.path.join(out, "upper_wind_spread.npz"), z_m=uf.geometric(ZO).astype("f8"), zone_edges=np.array([15.0, 40.0, 60.0]),
                        ramp_m=np.array(2000.0), **res)
    with open(os.path.join(out, "README.txt"), "x") as f:
        f.write(__doc__.split("judge")[0] + "\n" + json.dumps(info, indent=1) + "\n")
    print(json.dumps(info, indent=1))


def fair(X, y):
    """X (m, n, k) members, y (n, k) -> fair CRPS (n, k), nan where y is nan."""
    import numpy as np
    m = X.shape[0]
    a = np.abs(X - y[None]).mean(0)
    b = np.abs(X[:, None] - X[None]).sum((0, 1)) / (2 * m * (m - 1))
    return np.where(np.isfinite(y), a - b, np.nan)


def topup(X, lat, month, B, i, key, seed0, zk=34_000.0):
    import numpy as np
    from tempest_arknet import api
    z = B["z_m"].astype(float); out = np.empty_like(X)
    for r in range(X.shape[1]):
        out[:, r] = api.upper_wind_topup(X[:, r], z, zk, float(lat[r]), int(month[r]), seed0 + r, i, B, key)
    return out


def score(tag, X, Y, y, g, clu, st=None):
    """X served, Y arm (m, n, k), truth y, rows g -> dict."""
    import numpy as np
    from common import bi, boot_ratio, BANDS
    q, c4 = bi(36, 70), bi(40, 66)
    out = {"rows": int(g.sum())}
    Cs, Ca = fair(X[:, g], y[g]), fair(Y[:, g], y[g])
    with np.errstate(all="ignore"):
        Ps, Pa = np.nanmean(Cs[:, q], 1), np.nanmean(Ca[:, q], 1)
        out["crps_36_70_pct"] = [round(v, 2) for v in boot_ratio(Pa, Ps, clu[g], 2000)]
        out["crps_bands_pct"] = [round(float(100 * np.nanmean(Ca[:, bi(*b)]) / np.nanmean(np.where(np.isfinite(Ca[:, bi(*b)]), Cs[:, bi(*b)], np.nan)) - 100), 2) for b in BANDS]
        for nm, Z in (("served", X), ("arm", Y)):
            mu, sd = Z[:, g].mean(0), Z[:, g].std(0, ddof=1)
            cov = np.where(np.isfinite(y[g]), np.abs(y[g] - mu) < 1.645 * sd, np.nan)
            out[f"cov90_40_66_{nm}"] = round(float(np.nanmean(cov[:, c4])), 3)
            out[f"sd_by_band_{nm}"] = [round(float(np.sqrt(np.mean(sd[:, bi(*b)] ** 2))), 2) for b in BANDS]
            out[f"sd_36_38_40_{nm}"] = [round(float(np.sqrt(np.mean(sd[:, j] ** 2))), 2) for j in (0, 1, 2)]
        dy = np.diff(y[g], axis=1)
        for lo, hi in ((36, 48), (36, 70)):
            j = bi(lo, hi)[1:] & bi(lo, hi)[:-1]
            Ds, Da = fair(np.diff(X[:, g], axis=2), dy), fair(np.diff(Y[:, g], axis=2), dy)
            out[f"step2km_{lo}_{hi}_pct"] = [round(v, 2) for v in boot_ratio(np.nanmean(Da[:, j], 1), np.nanmean(Ds[:, j], 1), clu[g], 2000)]
        if st is not None:
            s = st[g]; ok = [x for x in np.unique(s) if (s == x).sum() >= 200]
            out["stations_better"] = [int(sum(np.nanmean(Pa[s == x]) < np.nanmean(Ps[s == x]) for x in ok)), len(ok)]
    print(tag, json.dumps(out), flush=True)
    return out


def judge(bundle, rk, out):
    import numpy as np
    assert not os.path.exists(out), f"{out} exists: new tag"
    sys.argv = [sys.argv[0], rk]                         # rocket_wind reads its npz path from argv at import
    from common import uf, load, ZO
    from w1_wind import join
    from w2_noisy import run
    import rocket_wind as rw
    from tempest_arknet import api
    B = api._upper_wind_spread_bundle(os.path.abspath(bundle))
    res = {"bundle": bundle, "keys": {"u": "u_const", "v": "v", "u_table": "u"}}
    d = rw.rockets(); o = rw.run(d, 3)
    clu = np.unique(np.char.add(np.char.add(d["st"].astype(str), "_"), (d["year"] * 12 + d["month"]).astype(str)), return_inverse=True)[1]
    ex = np.abs(d["lat"]) >= 15; al = np.ones_like(ex)
    for i, c, w, keys in ((2, "v", 0.0, ("v",)), (1, "u", 0.5, ("u_const", "u"))):
        X = members(o, c, w, 3); y = d["Y"][:, i - 1].astype(float)
        for key in keys:
            Y = topup(X, d["lat"], d["month"], B, i - 1, key, 0)
            for zn, g in (("lat>=15", ex), ("all", al), ("lat<15", ~ex)):
                res[f"rocket_{c}_{key}_{zn}"] = score(f"rocket {c} {key} {zn}", X, Y, y, g, clu, d["st"])
    te = {a: v[::2] for a, v in join(load("saber", 2022, 2023), load("mls", 2022, 2023)).items()}
    te["month"] = te["month"].astype(int); oe = run(te, 2)
    bw = {k: v for k, v in np.load(os.path.join(ROOT, "data/kit/v3/d8/balance_wind_dev_v2.npz"), allow_pickle=False).items()}
    pos = {int(a): b for b, a in enumerate(bw["day"])}
    lo = np.deg2rad(te["lon"].astype(float)); Bf = np.stack([np.ones_like(lo), np.cos(lo), np.sin(lo), np.cos(2 * lo), np.sin(2 * lo)], 1)
    jb = np.argmin(np.abs(bw["lat"][:, None] - te["lat"][None]), 0)
    key_d = te["year"].astype(int) * 1000 + te["doy"].astype(int) + 1
    day = np.unique(key_d, return_inverse=True)[1]
    h = te["hour"].astype(float); syn = (np.minimum(h % 12, 12 - h % 12) <= 1.5)
    exd = np.abs(te["lat"]) >= 15
    for i, c, w, keys in ((2, "v", 0.0, ("v",)), (1, "u", 0.5, ("u_const", "u"))):
        X = members(oe, c, w, 2); ym = te["X"][:, i, uf.OUT_K].astype(float)
        yb = np.full_like(ym, np.nan)
        for r in np.flatnonzero(exd):
            p = pos.get(int(key_d[r]))
            if p is not None:
                x, z = bw[c + "c"][p, :, jb[r]] @ Bf[r], bw["z_km"][p, :, jb[r]] * 1e3
                k = np.isfinite(x) & np.isfinite(z)
                if k.sum() > 3:
                    yb[r] = np.interp(uf.geometric(ZO), z[k], x[k], left=np.nan, right=np.nan)
        for key in keys:
            Y = topup(X, te["lat"], te["month"], B, i - 1, key, 10_000_000)
            res[f"balance_{c}_{key}_lat>=15"] = score(f"balance {c} {key}", X, Y, yb, exd, day)
            res[f"merra2_{c}_{key}_lat>=15"] = score(f"merra2 {c} {key}", X, Y, ym, exd, day)
            res[f"merra2_{c}_{key}_lat>=15_0012utc"] = score(f"merra2 00/12 {c} {key}", X, Y, ym, exd & syn, day)
    with open(out, "x") as f:
        json.dump(res, f, indent=1)


FIVE = {"v": (.326, -.024, .531, .039, .465), "u": (.848, -.127, .189, .053, .538)}   # g1_spread.py fit 2016-21, truth MERRA-2


def run_x(d, seed):
    """w2_noisy.run with the same random stream, plus the member-mean noisy 34 km u, v input (n, 2) the five numbers need."""
    import numpy as np
    import w2_noisy as w2
    from w1_wind import layer
    from common import uf
    rng = np.random.default_rng(seed); n = len(d["lat"])
    com = {c: w2.eps(rng, n) for c in "tuv"}
    r = np.linspace(0, 1, 9); acc = {c: [] for c in "uv"}; xm = np.zeros((n, 2))
    for m in range(w2.M):
        X = d["X"].astype(float).copy()
        for i, c in ((0, "t"), (1, "u"), (2, "v")):
            X[:, i, :9] += (com[c] + w2.eps(rng, n)) * (w2.S0[c] + (w2.S1[c] - w2.S0[c]) * r)
        _, mu, sd = uf.predict(w2.B0, dict(d, X=X, month=d["month"].astype(int), hour=d["hour"].astype(float)))
        for i, c in ((1, "u"), (2, "v")):
            acc[c].append((mu[:, i], sd[:, i], layer(d, c, X[:, i, 8])[0]))
        xm += X[:, 1:3, 8] / w2.M
    return {c: tuple(np.stack([a[k] for a in acc[c]]) for k in range(3)) for c in "uv"}, xm


def sd_five(o, xm, c):
    """five-number total sd (n, 21) of wind c (g1_spread.feat): F, L member means, S = rms net sd, xm 34 km u, v."""
    import numpy as np
    from common import ZO
    F, s, L = (a.astype(float) for a in o[c])
    Fm, Lm, S = F.mean(0), L.mean(0), np.sqrt((s * s).mean(0))
    h = np.broadcast_to((np.asarray(ZO, float) / 1e3 - 55) / 20, Fm.shape)
    sp = np.hypot(xm[:, 0], xm[:, 1])[:, None] / 30 * np.ones_like(Fm)
    A = np.stack([np.ones_like(Fm), h, np.log(np.abs(Fm - Lm) + 3), sp, np.log(S)], -1)
    return np.exp(np.clip(A @ np.asarray(FIVE[c]), -2, 5))


def topup_rows(X, sd_add, B, i, seed0, zk=34_000.0):
    """as api.upper_wind_topup (same rng stream, chol, ramp) with a per-row sd (n, 21) on B["z_m"] instead of a table cell."""
    import numpy as np
    z = B["z_m"].astype(float); ramp = np.clip((z - zk) / float(B["ramp_m"]), 0.0, 1.0)
    Lc = B["chol_" + "uv"[i]].astype(np.float64).T; out = np.array(X, np.float64, copy=True)
    for r in range(X.shape[1]):
        e = np.random.default_rng([seed0 + r, 1158, int(i)]).standard_normal((X.shape[0], z.size)) @ Lc
        out[:, r] += e * (sd_add[r] * ramp)[None, :]
    return out


def judge_a2(bundle, rk, out):
    """s1.158 (a2) v / s1.159 second arm u: top-up sd = sqrt(max(sd5^2 - served member var of the row, 0)); against (a) (same
    noise draws) and against served. Rockets 1969-88, MLS balance wind and MERRA-2 DEV 2022-23 (|lat| >= 15)."""
    import numpy as np
    assert not os.path.exists(out), f"{out} exists: new tag"
    sys.argv = [sys.argv[0], rk]
    from common import uf, load, ZO
    from w1_wind import join
    from w2_noisy import run
    import rocket_wind as rw
    from tempest_arknet import api
    B = api._upper_wind_spread_bundle(os.path.abspath(bundle))
    res = {"bundle": bundle, "arm": "a2 five numbers, per-row served var", "a_keys": {"u": "u", "v": "v"}, "five": FIVE}
    d = rw.rockets(); o, xm = run_x(d, 3)
    o0 = rw.run(d, 3)                                             # same stream as the (a) judge: F, s, L identical
    assert all(np.array_equal(o0[c][k], o[c][k]) for c in "uv" for k in range(3)); o0 = None
    clu = np.unique(np.char.add(np.char.add(d["st"].astype(str), "_"), (d["year"] * 12 + d["month"]).astype(str)), return_inverse=True)[1]
    ex = np.abs(d["lat"]) >= 15

    def arms(o, xm, d, seed_m, seed0):
        for i, c, w in ((2, "v", 0.0), (1, "u", 0.5)):
            X = members(o, c, w, seed_m)
            s5 = sd_five(o, xm, c)
            add = np.sqrt(np.maximum(s5 ** 2 - X.var(0, ddof=1), 0.0))
            Ya = topup(X, d["lat"], d["month"], B, i - 1, c, seed0)
            Y2 = topup_rows(X, add, B, i - 1, seed0)
            yield i, c, X, Ya, Y2, {"sd5_by_band": [round(float(np.sqrt(np.nanmean(s5[:, j] ** 2))), 2) for j in (0, 5, 10, 15, 20)],
                                     "rows_no_topup_pct_50km": round(float(100 * np.mean(add[:, 7] == 0)), 1)}

    for i, c, X, Ya, Y2, inf in arms(o, xm, d, 3, 0):
        y = d["Y"][:, i - 1].astype(float); res[f"rocket_{c}_info"] = inf
        for zn, g in (("lat>=15", ex), ("lat<15", ~ex)):
            res[f"rocket_{c}_a2_vs_a_{zn}"] = score(f"rocket {c} a2 vs a {zn}", Ya, Y2, y, g, clu, d["st"])
            res[f"rocket_{c}_a2_vs_served_{zn}"] = score(f"rocket {c} a2 vs served {zn}", X, Y2, y, g, clu, d["st"])
    te = {a: v[::2] for a, v in join(load("saber", 2022, 2023), load("mls", 2022, 2023)).items()}
    te["month"] = te["month"].astype(int); oe, xme = run_x(te, 2)
    bw = {k: v for k, v in np.load(os.path.join(ROOT, "data/kit/v3/d8/balance_wind_dev_v2.npz"), allow_pickle=False).items()}
    pos = {int(a): b for b, a in enumerate(bw["day"])}
    lo = np.deg2rad(te["lon"].astype(float)); Bf = np.stack([np.ones_like(lo), np.cos(lo), np.sin(lo), np.cos(2 * lo), np.sin(2 * lo)], 1)
    jb = np.argmin(np.abs(bw["lat"][:, None] - te["lat"][None]), 0)
    key_d = te["year"].astype(int) * 1000 + te["doy"].astype(int) + 1
    day = np.unique(key_d, return_inverse=True)[1]
    exd = np.abs(te["lat"]) >= 15
    for i, c, X, Ya, Y2, inf in arms(oe, xme, te, 2, 10_000_000):
        ym = te["X"][:, i, uf.OUT_K].astype(float); yb = np.full_like(ym, np.nan); res[f"dev_{c}_info"] = inf
        for r in np.flatnonzero(exd):
            p = pos.get(int(key_d[r]))
            if p is not None:
                x, z = bw[c + "c"][p, :, jb[r]] @ Bf[r], bw["z_km"][p, :, jb[r]] * 1e3
                k = np.isfinite(x) & np.isfinite(z)
                if k.sum() > 3:
                    yb[r] = np.interp(uf.geometric(ZO), z[k], x[k], left=np.nan, right=np.nan)
        for nm, yy in (("balance", yb), ("merra2", ym)):
            res[f"{nm}_{c}_a2_vs_a"] = score(f"{nm} {c} a2 vs a", Ya, Y2, yy, exd, day)
            res[f"{nm}_{c}_a2_vs_served"] = score(f"{nm} {c} a2 vs served", X, Y2, yy, exd, day)
    with open(out, "x") as f:
        json.dump(res, f, indent=1)


def judge_b(bundle, rk, out):
    """s1.158 (b), see the module doc. Rules: plan row s1.158 and the paired-arm agreement (B5 accepted only if v CRPS not worse
    than BT on rockets and balance wind and rocket cov90 40-66 km >= .80)."""
    import numpy as np
    assert not os.path.exists(out), f"{out} exists: new tag"
    sys.argv = [sys.argv[0], rk]
    sys.path.insert(0, os.path.join(R, "scripts_physics_instr"))
    from common import uf, load, ZO
    from w1_wind import join
    from rocket_wind import table, cell
    import rocket_wind as rw
    from tempest_arknet import api
    cwd = os.getcwd(); os.chdir(ROOT)
    import rk as rkm                                              # tide() reads data/kit/v3/d6/merra2_clim.npz (fit_last <= 2021)
    ftide, _ = rkm.tide("V"); os.chdir(cwd)
    ZG = uf.geometric(ZO)

    def wt(d):
        lst = (d["hour"].astype(float) + d["lon"].astype(float) / 15) % 24
        W = np.nan_to_num(ftide(d["month"].astype(int), d["lat"].astype(float), lst))
        return W[:, uf.OUT_K] - W[:, uf.K34][:, None] * np.exp(-(ZG - ZG[0]) / 30e3)

    B = api._upper_wind_spread_bundle(os.path.abspath(bundle))
    j74 = int(np.flatnonzero(np.isclose(np.asarray(ZO, float), 74e3))[0])
    res = {"bundle": bundle, "arms": "A (a) table; BT tide + refit table/chol (held 74 km); B5 tide + k x five numbers"}
    # ---- fit rows: refit table for the tide mean, set k (no rockets read yet)
    tr = fit_rows(); otr, xtr = run_x(tr, 1); k = cell(tr)
    X = members(otr, "v", 0.0, 1); Wtr = wt(tr); Xt = X + Wtr[None]
    m, s2 = Xt.mean(0), X.var(0, ddof=1)
    yt = tr["X"][:, 2, uf.OUT_K].astype(float)
    e2 = (yt - m) ** 2; e2[~np.isfinite(e2)] = np.nan
    TA, _ = table(tr, e2); VA, _ = table(tr, np.where(np.isfinite(e2), s2, np.nan))
    v_new = np.sqrt(np.maximum(TA ** 2 - VA ** 2, 0.0)); v_new[:, j74 + 1:] = v_new[:, j74:j74 + 1]
    r = (yt - m) / TA[k]
    C = np.ma.corrcoef(np.ma.masked_invalid(r).T).filled(0.0)
    C = 0.5 * (C + C.T); ev, V = np.linalg.eigh(C); C = (V * np.maximum(ev, 1e-4)) @ V.T
    dd = np.sqrt(np.diag(C)); C = C / dd[:, None] / dd[None]
    BT = dict(B, v=v_new.astype("f4"), chol_v=np.linalg.cholesky(C + 1e-9 * np.eye(len(C))))
    res["fit_tide_rms_by_band"] = [round(float(np.sqrt(np.mean(Wtr[:, j] ** 2))), 2) for j in (0, 5, 10, 15, 20)]
    res["fit_table_v_old_by_band"] = [round(float(np.sqrt(np.mean(B["v"][:, j].astype(float) ** 2))), 2) for j in (0, 5, 10, 15, 20)]
    res["fit_table_v_tide_by_band"] = [round(float(np.sqrt(np.mean(v_new[:, j] ** 2))), 2) for j in (0, 5, 10, 15, 20)]
    s5 = sd_five(otr, xtr, "v"); c4 = np.zeros(ZO.size, bool); c4[(np.asarray(ZO) >= 40e3) & (np.asarray(ZO) <= 66e3)] = True
    gf = np.abs(tr["lat"]) >= 15; ok = np.isfinite(yt)

    def cov_k(kk):
        tot = np.maximum(kk * s5, np.sqrt(s2))
        c = np.abs(yt - m) < 1.645 * tot
        return float(np.mean(c[gf][:, c4][ok[gf][:, c4]]))
    lo_, hi_ = 0.3, 4.0
    for _ in range(40):
        mid = 0.5 * (lo_ + hi_); lo_, hi_ = (mid, hi_) if cov_k(mid) < 0.90 else (lo_, mid)
    kf = round(0.5 * (lo_ + hi_), 4)
    res["five_factor_k"] = kf; res["fit_cov90_k"] = round(cov_k(kf), 3); res["fit_cov90_k1"] = round(cov_k(1.0), 3)
    print("fit done", json.dumps({a: res[a] for a in res if a.startswith("fit") or a == "five_factor_k"}), flush=True)
    otr = xtr = X = Xt = None

    def arms(o, xm, d, seed_m, seed0):
        X = members(o, "v", 0.0, seed_m); Xt = X + wt(d)[None]
        add5 = np.sqrt(np.maximum((kf * sd_five(o, xm, "v")) ** 2 - X.var(0, ddof=1), 0.0))
        Ya = topup(X, d["lat"], d["month"], B, 1, "v", seed0)
        Yt = topup(Xt, d["lat"], d["month"], BT, 1, "v", seed0)
        Y5 = topup_rows(Xt, add5, B, 1, seed0)
        if os.environ.get("LANEE_B_DIAG") == "1":                 # diagnostic only: BT spread on the mean without the tide
            return Ya, topup(X, d["lat"], d["month"], BT, 1, "v", seed0), Y5
        return Ya, Yt, Y5

    d = rw.rockets(); o, xm = run_x(d, 3)
    clu = np.unique(np.char.add(np.char.add(d["st"].astype(str), "_"), (d["year"] * 12 + d["month"]).astype(str)), return_inverse=True)[1]
    ex = np.abs(d["lat"]) >= 15; y = d["Y"][:, 1].astype(float)
    Ya, Yt, Y5 = arms(o, xm, d, 3, 0)
    for zn, g in (("lat>=15", ex), ("lat<15", ~ex)):
        for nm, P0, P1 in (("BT_vs_A", Ya, Yt), ("B5_vs_BT", Yt, Y5), ("B5_vs_A", Ya, Y5)):
            res[f"rocket_v_{nm}_{zn}"] = score(f"rocket v {nm} {zn}", P0, P1, y, g, clu, d["st"])
    o = xm = Ya = Yt = Y5 = None
    te = {a: v[::2] for a, v in join(load("saber", 2022, 2023), load("mls", 2022, 2023)).items()}
    te["month"] = te["month"].astype(int); oe, xme = run_x(te, 2)
    bw = {kk: v for kk, v in np.load(os.path.join(ROOT, "data/kit/v3/d8/balance_wind_dev_v2.npz"), allow_pickle=False).items()}
    pos = {int(a): b for b, a in enumerate(bw["day"])}
    lo = np.deg2rad(te["lon"].astype(float)); Bf = np.stack([np.ones_like(lo), np.cos(lo), np.sin(lo), np.cos(2 * lo), np.sin(2 * lo)], 1)
    jb = np.argmin(np.abs(bw["lat"][:, None] - te["lat"][None]), 0)
    key_d = te["year"].astype(int) * 1000 + te["doy"].astype(int) + 1
    day = np.unique(key_d, return_inverse=True)[1]
    h = te["hour"].astype(float); syn = (np.minimum(h % 12, 12 - h % 12) <= 1.5)
    exd = np.abs(te["lat"]) >= 15
    ym = te["X"][:, 2, uf.OUT_K].astype(float); yb = np.full_like(ym, np.nan)
    for rr in np.flatnonzero(exd):
        p = pos.get(int(key_d[rr]))
        if p is not None:
            x, z = bw["vc"][p, :, jb[rr]] @ Bf[rr], bw["z_km"][p, :, jb[rr]] * 1e3
            kk = np.isfinite(x) & np.isfinite(z)
            if kk.sum() > 3:
                yb[rr] = np.interp(uf.geometric(ZO), z[kk], x[kk], left=np.nan, right=np.nan)
    Ya, Yt, Y5 = arms(oe, xme, te, 2, 10_000_000)
    for nm0, yy, g in (("balance", yb, exd), ("merra2", ym, exd), ("merra2_0012utc", ym, exd & syn)):
        for nm, P0, P1 in (("BT_vs_A", Ya, Yt), ("B5_vs_BT", Yt, Y5), ("B5_vs_A", Ya, Y5)):
            res[f"{nm0}_v_{nm}"] = score(f"{nm0} v {nm}", P0, P1, yy, g, day)
    with open(out, "x") as f:
        json.dump(res, f, indent=1)


def design5(o, xm, c):
    """the five-number design (n, 21, 5) of sd_five."""
    import numpy as np
    from common import ZO
    F, s, L = (a.astype(float) for a in o[c])
    Fm, Lm, S = F.mean(0), L.mean(0), np.sqrt((s * s).mean(0))
    h = np.broadcast_to((np.asarray(ZO, float) / 1e3 - 55) / 20, Fm.shape)
    sp = np.hypot(xm[:, 0], xm[:, 1])[:, None] / 30 * np.ones_like(Fm)
    return np.stack([np.ones_like(Fm), h, np.log(np.abs(Fm - Lm) + 3), sp, np.log(S)], -1)


def judge_c(bundle, rk, out):
    """s1.158 (c)/(d) on (a2), no tide. Rules (plan row): (c) better than the base on rockets |lat| >= 15 and balance wind, CI < 0;
    (d) only if better than (c) on both; rocket cov90 40-66 km >= .80; kill: jump at 34-38 km, MERRA-2 00 / 12 UTC rows worse."""
    import numpy as np
    from scipy.optimize import minimize
    assert not os.path.exists(out), f"{out} exists: new tag"
    sys.argv = [sys.argv[0], rk]
    from common import uf, load, ZO, crps_g
    from w1_wind import join
    import rocket_wind as rw
    from tempest_arknet import api
    B = api._upper_wind_spread_bundle(os.path.abspath(bundle))
    WS = (0.0, 0.25, 0.5)
    res = {"bundle": bundle, "arms": "base a2 (FIVE, w 0); w0r/c/d = five numbers refit for mean w x F1a + (1-w) layer", "weights": WS}
    tr = fit_rows(); otr, xtr = run_x(tr, 1); A = design5(otr, xtr, "v"); yt = tr["X"][:, 2, uf.OUT_K].astype(float)
    coef = {}
    for w in WS:
        r = yt - members(otr, "v", w, 1).mean(0)
        ok = np.isfinite(r) & (np.arange(len(r)) % 3 == 0)[:, None]; Af, y = A[ok], r[ok]
        g = lambda b: crps_g(y, 0.0, np.exp(np.clip(Af @ b, -2, 5))).mean()
        coef[w] = minimize(g, np.asarray(FIVE["v"], float), method="Powell", options=dict(maxiter=40, xtol=1e-3, ftol=1e-6)).x
        res[f"five_w{w:g}"] = [round(float(v), 3) for v in coef[w]]
    print("fit done", json.dumps({a: res[a] for a in res if a.startswith("five")}), flush=True)
    otr = xtr = A = None

    def arms(o, xm, d, seed_m, seed0):
        D = design5(o, xm, "v"); Y = {}
        X0 = members(o, "v", 0.0, seed_m)
        Y["base"] = topup_rows(X0, np.sqrt(np.maximum(np.exp(np.clip(D @ np.asarray(FIVE["v"]), -2, 5)) ** 2 - X0.var(0, ddof=1), 0.0)), B, 1, seed0)
        for nm, w in (("w0r", 0.0), ("c", 0.25), ("d", 0.5)):
            X = members(o, "v", w, seed_m)
            Y[nm] = topup_rows(X, np.sqrt(np.maximum(np.exp(np.clip(D @ coef[w], -2, 5)) ** 2 - X.var(0, ddof=1), 0.0)), B, 1, seed0)
        return Y

    PAIRS = (("c_vs_base", "base", "c"), ("d_vs_base", "base", "d"), ("d_vs_c", "c", "d"), ("w0r_vs_base", "base", "w0r"))
    d = rw.rockets(); o, xm = run_x(d, 3)
    clu = np.unique(np.char.add(np.char.add(d["st"].astype(str), "_"), (d["year"] * 12 + d["month"]).astype(str)), return_inverse=True)[1]
    ex = np.abs(d["lat"]) >= 15; y = d["Y"][:, 1].astype(float); Y = arms(o, xm, d, 3, 0)
    for zn, g in (("lat>=15", ex), ("lat<15", ~ex)):
        for nm, a0, a1 in PAIRS:
            res[f"rocket_v_{nm}_{zn}"] = score(f"rocket v {nm} {zn}", Y[a0], Y[a1], y, g, clu, d["st"])
    o = xm = Y = None
    te = {a: v[::2] for a, v in join(load("saber", 2022, 2023), load("mls", 2022, 2023)).items()}
    te["month"] = te["month"].astype(int); oe, xme = run_x(te, 2)
    bw = {kk: v for kk, v in np.load(os.path.join(ROOT, "data/kit/v3/d8/balance_wind_dev_v2.npz"), allow_pickle=False).items()}
    pos = {int(a): b for b, a in enumerate(bw["day"])}
    lo = np.deg2rad(te["lon"].astype(float)); Bf = np.stack([np.ones_like(lo), np.cos(lo), np.sin(lo), np.cos(2 * lo), np.sin(2 * lo)], 1)
    jb = np.argmin(np.abs(bw["lat"][:, None] - te["lat"][None]), 0)
    key_d = te["year"].astype(int) * 1000 + te["doy"].astype(int) + 1
    day = np.unique(key_d, return_inverse=True)[1]
    h = te["hour"].astype(float); syn = (np.minimum(h % 12, 12 - h % 12) <= 1.5)
    exd = np.abs(te["lat"]) >= 15
    ym = te["X"][:, 2, uf.OUT_K].astype(float); yb = np.full_like(ym, np.nan)
    for rr in np.flatnonzero(exd):
        p = pos.get(int(key_d[rr]))
        if p is not None:
            x, z = bw["vc"][p, :, jb[rr]] @ Bf[rr], bw["z_km"][p, :, jb[rr]] * 1e3
            kk = np.isfinite(x) & np.isfinite(z)
            if kk.sum() > 3:
                yb[rr] = np.interp(uf.geometric(ZO), z[kk], x[kk], left=np.nan, right=np.nan)
    Y = arms(oe, xme, te, 2, 10_000_000)
    for nm0, yy, g in (("balance", yb, exd), ("merra2", ym, exd), ("merra2_0012utc", ym, exd & syn)):
        for nm, a0, a1 in PAIRS:
            res[f"{nm0}_v_{nm}"] = score(f"{nm0} v {nm}", Y[a0], Y[a1], yy, g, day)
    with open(out, "x") as f:
        json.dump(res, f, indent=1)


TURN = 0.5
NOISE_KM = lambda zk: 1.5 * np.exp(.027 * (zk - 40))           # rocket noise, s1b_noise.log (smooth_waves.md)
import numpy as np


def build_waves(src, out):
    from common import uf, ZO
    assert not os.path.exists(out), f"{out} exists: new tag"
    z = np.load(src, allow_pickle=False); W = z["W_s2"].astype(float); L = float(np.exp(z["pT"][2]))
    zk = np.asarray(ZO, float) / 1e3; WL = np.geomspace(3, 45, 36); mm = 2 * np.pi / (WL * 1e3); dm = np.abs(np.gradient(mm))
    F = dm / (1 + (mm * L * 1e3) ** 2); F = F / F.sum(); d = (zk[:, None] - zk[None])[..., None] * 1e3 * mm
    S = np.sin(d) @ F; sd = np.sqrt(np.diag(W)); X = TURN * sd[:, None] * sd[None] * S
    res, info = {}, {"src": os.path.basename(src), "length_km": round(L, 2), "turn": TURN,
                     "wave_sd_40_50_60_70": [round(float(sd[j]), 2) for j in (2, 7, 12, 17)]}
    for nm, sg in (("chol_n", 1.0), ("chol_s", -1.0)):
        C = np.block([[W, sg * X], [sg * X.T, W]]); C = 0.5 * (C + C.T); ev, V = np.linalg.eigh(C)
        info[nm + "_min_eig"] = round(float(ev.min()), 4); C = (V * np.maximum(ev, 0.0)) @ V.T
        res[nm] = np.linalg.cholesky(C + 1e-9 * np.eye(len(C)))
    os.makedirs(out)
    np.savez_compressed(os.path.join(out, "upper_wind_waves.npz"), z_m=uf.geometric(ZO).astype("f8"), ramp_m=np.array(2000.0), W=W, X=X, **res)
    with open(os.path.join(out, "README.txt"), "x") as f:
        f.write("s1.175 wave bundle (scripts/global/v3_laneE_spread.py build-waves).\n" + json.dumps(info, indent=1) + "\n")
    print(json.dumps(info, indent=1))


def waves_rows(U, V, lat, Bw, seed0, zk=34_000.0):
    from tempest_arknet import api
    z = Bw["z_m"].astype(float); U2, V2 = np.empty_like(U, dtype=float), np.empty_like(V, dtype=float)
    for r in range(U.shape[1]):
        U2[:, r], V2[:, r] = api.upper_wind_waves(U[:, r], V[:, r], z, zk, float(lat[r]), seed0 + r, Bw)
    return U2, V2


def es_vs(Xu, Xv, Yu, Yv, yu, yv, g, clu, k):
    """energy and variogram (p .5) score of the (u, v) column on levels k, complete rows of g: % of Y against X, CI."""
    from common import boot_ratio
    y = np.concatenate([yu[:, k], yv[:, k]], 1); ok = g & np.isfinite(y).all(1); y = y[ok]
    out = {"rows": int(ok.sum())}; S = {}
    for nm, (A, B_) in (("X", (Xu, Xv)), ("Y", (Yu, Yv))):
        Z = np.concatenate([A[:, ok][:, :, k], B_[:, ok][:, :, k]], 2); m = Z.shape[0]
        es = np.linalg.norm(Z - y[None], axis=2).mean(0) - sum(np.linalg.norm(Z[a] - Z[b], axis=1) for a in range(m) for b in range(m) if a != b) / (2 * m * (m - 1))
        iu = np.triu_indices(y.shape[1], 1)
        vy = np.abs(y[:, iu[0]] - y[:, iu[1]]) ** .5; vx = (np.abs(Z[:, :, iu[0]] - Z[:, :, iu[1]]) ** .5).mean(0)
        S[nm] = (es, ((vy - vx) ** 2).sum(1))
    out["energy_pct"] = [round(v, 2) for v in boot_ratio(S["Y"][0], S["X"][0], clu[ok], 2000)]
    out["variogram_pct"] = [round(v, 2) for v in boot_ratio(S["Y"][1], S["X"][1], clu[ok], 2000)]
    return out


def cov_bands(Y, y, g):
    from common import bi
    mu, sd = Y[:, g].mean(0), Y[:, g].std(0, ddof=1)
    c = np.where(np.isfinite(y[g]), np.abs(y[g] - mu) < 1.645 * sd, np.nan)
    return [round(float(np.nanmean(c[:, bi(a, b)])), 3) for a, b in ((40, 46), (48, 56), (58, 66), (68, 70))]


FIVE_C = (.250, -.080, .367, .033, .636)                         # 0x0 refit for v mean w .25


def judge_w(bundle, wbundle, rk, out):
    from common import uf, load, ZO, bi
    from w1_wind import join
    from tempest_arknet import api
    assert not os.path.exists(out), f"{out} exists: new tag"
    sys.argv = [sys.argv[0], rk]
    import rocket_wind as rw
    B = api._upper_wind_spread_bundle(os.path.abspath(bundle)); Bw = api._upper_wind_waves_bundle(os.path.abspath(wbundle))
    res = {"bundle": bundle, "waves": wbundle, "arms": "today, a2, W1 = a2 + waves, C = (c) w .25 + FIVE_C, W2 = C + waves", "five_c": FIVE_C}
    zk = np.asarray(ZO, float) / 1e3

    def arms(o, xm, d, seed_m, seed0):
        Y = {}
        for i, c, w in ((2, "v", 0.0), (1, "u", 0.5)):
            X = members(o, c, w, seed_m); Y["today", c] = X
            Y["a2", c] = topup_rows(X, np.sqrt(np.maximum(sd_five(o, xm, c) ** 2 - X.var(0, ddof=1), 0.0)), B, i - 1, seed0)
        X = members(o, "v", 0.25, seed_m)
        Y["C", "v"] = topup_rows(X, np.sqrt(np.maximum(np.exp(np.clip(design5(o, xm, "v") @ np.asarray(FIVE_C), -2, 5)) ** 2 - X.var(0, ddof=1), 0.0)), B, 1, seed0)
        Y["C", "u"] = Y["a2", "u"]
        for a, b in (("W1", "a2"), ("W2", "C")):
            Y[a, "u"], Y[a, "v"] = waves_rows(Y[b, "u"], Y[b, "v"], d["lat"], Bw, seed0)
        return Y

    d = rw.rockets(); o, xm = run_x(d, 3)
    clu = np.unique(np.char.add(np.char.add(d["st"].astype(str), "_"), (d["year"] * 12 + d["month"]).astype(str)), return_inverse=True)[1]
    ex = np.abs(d["lat"]) >= 15; Y = arms(o, xm, d, 3, 0)
    nz = np.random.default_rng([3, 1175, 99]).standard_normal(Y["today", "u"].shape) * NOISE_KM(zk)[None, None]
    nz2 = np.random.default_rng([3, 1175, 98]).standard_normal(Y["today", "u"].shape) * NOISE_KM(zk)[None, None]
    YN = {(a, c): Y[a, c] + (nz if c == "u" else nz2) for a, c in Y}
    yy = {c: d["Y"][:, i - 1].astype(float) for i, c in ((1, "u"), (2, "v"))}
    for zn, g in (("lat>=15", ex), ("lat<15", ~ex)):
        for nmz, YY in (("noise", YN), ("raw", Y)):
            for c in "uv":
                for a in ("W1", "W2", "C", "a2"):
                    res[f"rocket_{c}_{a}_vs_today_{nmz}_{zn}"] = score(f"rocket {c} {a} vs today {nmz} {zn}", YY["today", c], YY[a, c], yy[c], g, clu, d["st"])
                for a, b in (("W1", "a2"), ("W2", "a2"), ("W2", "W1"), ("C", "a2")):
                    res[f"rocket_{c}_{a}_vs_{b}_{nmz}_{zn}"] = score(f"rocket {c} {a} vs {b} {nmz} {zn}", YY[b, c], YY[a, c], yy[c], g, clu, d["st"])
                res[f"rocket_{c}_cov90_4bands_{nmz}_{zn}"] = {a: cov_bands(YY[a, c], yy[c], g) for a in ("today", "a2", "W1", "C", "W2")}
                print(f"rocket {c} cov90 4 bands {nmz} {zn}", json.dumps(res[f"rocket_{c}_cov90_4bands_{nmz}_{zn}"]), flush=True)
            k = bi(36, 60)
            for a, b in (("W1", "a2"), ("W2", "C"), ("W2", "a2"), ("a2", "today")):
                r_ = es_vs(YY[b, "u"], YY[b, "v"], YY[a, "u"], YY[a, "v"], yy["u"], yy["v"], g, clu, k)
                res[f"rocket_es_vs_{a}_vs_{b}_{nmz}_{zn}"] = r_; print(f"rocket ES/VS {a} vs {b} {nmz} {zn}", json.dumps(r_), flush=True)
    o = xm = Y = YN = None
    te = {a: v[::2] for a, v in join(load("saber", 2022, 2023), load("mls", 2022, 2023)).items()}
    te["month"] = te["month"].astype(int); oe, xme = run_x(te, 2)
    bw = {kk: v for kk, v in np.load(os.path.join(ROOT, "data/kit/v3/d8/balance_wind_dev_v2.npz"), allow_pickle=False).items()}
    pos = {int(a): b for b, a in enumerate(bw["day"])}
    lo = np.deg2rad(te["lon"].astype(float)); Bf = np.stack([np.ones_like(lo), np.cos(lo), np.sin(lo), np.cos(2 * lo), np.sin(2 * lo)], 1)
    jb = np.argmin(np.abs(bw["lat"][:, None] - te["lat"][None]), 0)
    key_d = te["year"].astype(int) * 1000 + te["doy"].astype(int) + 1
    day = np.unique(key_d, return_inverse=True)[1]; exd = np.abs(te["lat"]) >= 15
    Y = arms(oe, xme, te, 2, 10_000_000)
    for i, c in ((1, "u"), (2, "v")):
        ym = te["X"][:, i, uf.OUT_K].astype(float); yb = np.full_like(ym, np.nan)
        for rr in np.flatnonzero(exd):
            p = pos.get(int(key_d[rr]))
            if p is not None:
                x, z = bw[c + "c"][p, :, jb[rr]] @ Bf[rr], bw["z_km"][p, :, jb[rr]] * 1e3
                kk = np.isfinite(x) & np.isfinite(z)
                if kk.sum() > 3:
                    yb[rr] = np.interp(uf.geometric(ZO), z[kk], x[kk], left=np.nan, right=np.nan)
        for nm0, y_ in (("balance", yb), ("merra2", ym)):
            for a, b in (("W1", "a2"), ("W2", "a2"), ("W2", "C"), ("C", "a2"), ("W1", "today")):
                res[f"{nm0}_{c}_{a}_vs_{b}"] = score(f"{nm0} {c} {a} vs {b}", Y[b, c], Y[a, c], y_, exd, day)
    with open(out, "x") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "-1")
    if sys.argv[1] == "build":
        build(os.path.abspath(sys.argv[2]))
    elif sys.argv[1] == "hold-top":
        hold_top(os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]), float(sys.argv[4]))
    elif sys.argv[1] == "judge-a2":
        judge_a2(*[os.path.abspath(a) for a in sys.argv[2:5]])
    elif sys.argv[1] == "judge-b":
        judge_b(*[os.path.abspath(a) for a in sys.argv[2:5]])
    elif sys.argv[1] == "judge-c":
        judge_c(*[os.path.abspath(a) for a in sys.argv[2:5]])
    elif sys.argv[1] == "build-waves":
        build_waves(os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]))
    elif sys.argv[1] == "judge-w":
        judge_w(*[os.path.abspath(a) for a in sys.argv[2:6]])
    elif sys.argv[1] == "judge":
        judge(*[os.path.abspath(a) for a in sys.argv[2:5]])
    else:
        raise SystemExit(__doc__)
