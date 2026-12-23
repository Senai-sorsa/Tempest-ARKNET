"""s1.192 judge: daily tide in the north-south wind under the joint wind draw (api.UPPER_WIND_TIDE_V, tempest.output.upper_tide_v),
against s1.182 v3 as it stands, same seeds. Members and arms are those of v3_s1182_joint_wind_judge.py (v3 setting: 36-77 km,
no fade, fold refit with the w13_top.py steps, 9,000 rocket flights 1969-88, noisy 18-34 km inputs, 24 members):
  v3    v = layer (F1a v weight 0), joint bundle refit per fold on that mean (s1.182 v3)
  tide  v = .75 (layer + upper_tide_v.part) + .25 F1a v mean (served member sd .25 x F1a sd, as the api blends F1a draws),
        joint bundle refit per fold on that mean (the fit of w18_bundle.py)
The tide is evaluated by the served module (upper_tide_v.part) on the F1a output heights, knot table level 8 (34,183 m), as in
w18_bundle.py. Balance wind (MLS, DEV 2022-23, |lat| >= 15) is a daily mean, so there the tide is left out: v = .75 layer + .25
F1a v mean with the served bundle joint_wind_v4.npz against v = layer with joint_wind_v3.npz (both fit on rockets only).

RULE (V3_SPRINT_PLAN s1.192, set 2026-12-23 before any served run), tide against v3:
  1. v 36-70 km CRPS at least 5 % lower, bootstrap CI below 0, and lower at >= 80 % of the stations (stations with > 1000 values)
  2. night launches (20-06 local solar time) v 36-70 km not worse (CI lower end <= 0)
  3. 5-95 % range of v 40-66 km within .80-.90
  4. u 36-70 km within .3 %
  5. v 1 km step 36-70 km not worse by over .5 %
  6. balance wind (tide left out) v 36-70 km not worse by over .5 %
  7. largest change of the served mean (tide + joint conditional mean, bundle v4) over .2 deg of latitude, one day (all days,
     so every month border and the year end) at most .5 m/s
  8. nothing changed at or below the knot (34 km)
Usage: v3_s1192_tide_v_judge.py <rocket.npz> <rocket_served2.npz> <spread bundle dir> <tide_v.npz> <joint_wind_v4.npz> <out.json>"""
import json, os, sys, time
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
UL = os.path.join(ROOT, "docs", "ideas", "upper_levels_2026-12-22")
STEP_V, STA, RANGE_LO, RANGE_HI, U_TOL, ST1_TOL, BAL_TOL, JUMP, VW = -5.0, .8, .80, .90, .3, .5, .5, .5, .25


def main(rk, rs, spread_dir, tide_path, bundle4, out):
    t0 = time.time()
    assert not os.path.exists(out), f"{out} exists: new tag"
    R, V = (dict(np.load(p, allow_pickle=True)) for p in (rk, rs))
    sys.path[:0] = [os.path.join(UL, "scripts_upper_34_80"), ROOT]
    cwd = os.getcwd(); os.chdir(ROOT)
    from w2_noisy import eps as eps_, S0, S1, B0
    from w1_wind import layer, join
    from common import load
    from tempest.output import upper_f1a as uf
    from tempest.output import upper_wind_joint as uwj
    from tempest.output import upper_tide_v as utv
    from tempest_arknet import api
    os.chdir(cwd)
    TB = utv.load(tide_path)
    rng = np.random.default_rng(0)
    G = R["Z"].astype(int); gi = lambda hs: [int(np.where(G == h)[0][0]) for h in hs]
    lo, hi = np.arange(28, 35, 2), np.arange(36, 78); nl, nh = len(lo), len(hi); n = 24
    hx = hi; HT = int(hx[-1])
    st, lat = R["station"].astype(str), R["lat"].astype(float); t_ = R["t"]; dy = t_.astype("M8[D]"); yy = t_.astype("M8[Y]").astype(int) + 1970
    do = (dy - t_.astype("M8[Y]").astype("M8[D]")).astype(int); hr = (t_ - dy.astype("M8[m]")).astype(int); A = {}
    for i in range(len(st)): A.setdefault((st[i], yy[i], do[i], hr[i]), []).append(i)
    sv = V["st"].astype(str)
    idx = np.array([(lambda c: c[0] if len(c) == 1 else -1)(A.get((sv[j], int(V["year"][j]), int(round(V["doy"][j])), int(round(V["hour"][j] * 60))), [])) for j in range(len(sv))])
    J = np.where((idx >= 0) & (R["wsen"].astype(str)[np.maximum(idx, 0)] != "051"))[0]; J = np.sort(rng.permutation(J)[:int(os.environ.get("S1192_NFL", "9000"))]); K = idx[J]
    print("flights", len(J), "stations", len(set(st[K])), "years", int(yy[K].min()), int(yy[K].max()), flush=True)
    ZG = uf.geometric(uf.Z)[uf.OUT_K]; zo = ZG / 1000.
    f = lambda a, hh: np.apply_along_axis(lambda y: np.interp(hh, zo, y), -1, a)
    N = len(J); X0 = np.zeros((N, 5, uf.Z.size)); X0[:, :, :9] = V["X"][J]; X0[:, 4] = V["X"][J][:, 4, :1]
    dd0 = dict(lat=V["lat"][J], lon=V["lon"][J], month=V["month"][J].astype(int), year=V["year"][J], doy=V["doy"][J], hour=V["hour"][J].astype(float))

    def tide_rows(dd):
        return np.stack([utv.part(TB, float(a), float(o), float(q), float(h), ZG) for a, o, q, h in zip(dd["lat"], dd["lon"], dd["doy"], dd["hour"])])

    def build(dd, X0_, arm, nmem=n, seed=10):
        """member means / sds on hx and own noisy 28-34 km wind; arm v3 | tide | notide."""
        WT = tide_rows(dd) if arm == "tide" else 0.0

        def chain(X, hh):
            _, m, s = uf.predict(B0, dict(dd, X=X)); L = [layer(dd, c, X[:, i, 8])[0] for i, c in ((1, "u"), (2, "v"))]
            if arm == "v3":
                vm, vs = L[1], 0 * L[1]
            else:
                vm, vs = (1 - VW) * (L[1] + WT) + VW * m[:, 2], VW * s[:, 2]
            return f(np.stack([.5 * m[:, 1] + .5 * L[0], vm], 1), hh), f(np.stack([.5 * s[:, 1], vs], 1), hh)
        g = np.random.default_rng(seed); M = len(dd["lat"])
        mu, _ = chain(X0_, hi); com = {c: eps_(g, M) for c in "tuv"}; rr = np.linspace(0, 1, 9)
        MU, SD, LOW = np.empty((M, 2, nmem, hx.size)), np.empty((M, 2, nmem, hx.size)), np.empty((M, 2, nmem, nl))
        for m_ in range(nmem):
            X = X0_.copy()
            for i, c in ((0, "t"), (1, "u"), (2, "v")): X[:, i, :9] += (com[c] + eps_(g, M)) * (S0[c] + (S1[c] - S0[c]) * rr)
            MU[:, :, m_], SD[:, :, m_] = chain(X, hx); LOW[:, :, m_] = X[:, 1:3, 5:9]
        return mu, MU, SD, LOW

    yh = np.stack([R[c][K][:, gi(hi)] for c in "UV"], 1).astype(float); yl = np.stack([R[c][K][:, gi(lo)] for c in "UV"], 1).astype(float)
    yx = np.stack([R[c][K][:, gi(np.arange(28, HT + 1))] for c in "UV"], 1).astype(float)
    la, s_ = np.abs(lat[K]), st[K]; mon = t_[K].astype("M8[M]").astype(int) % 12; ms = (mon + np.where(lat[K] < 0, 6, 0)) % 12
    SE = np.where(np.isin(ms, [10, 11, 0, 1, 2]), 0, np.where(np.isin(ms, [4, 5, 6, 7, 8]), 1, 2)); be = np.digitize(la, [25, 50]); ce = 3 * be + SE
    S_ = sorted(set(s_), key=lambda s: (np.median(la[s_ == s]), s)); fo = np.array([{s: i % 5 for i, s in enumerate(S_)}[s] for s in s_])
    d = nl + nh; iL = np.r_[0:nl, d:d + nl]; iH = np.r_[nl:d, d + nl:2 * d]

    def pcov(x):
        m = np.isfinite(x); x0 = np.where(m, x, 0); c = m.T.astype(float) @ m; return (x0.T @ x0) / np.maximum(c, 1), c

    def psd(C):
        s = np.sqrt(np.diag(C)); w, Q = np.linalg.eigh(C / s[:, None] / s); return (Q * np.maximum(w, 1e-3)) @ Q.T * s[:, None] * s

    def lag(C):                                                        # w13_top.py LAG
        sd = np.sqrt(np.diag(C)); K_ = C / sd[:, None] / sd; Z = np.abs(hi[:, None] - hi); top = np.maximum(hi[:, None], hi) > 70; base = (np.minimum(hi[:, None], hi) >= 56) & ~top
        for p in (nl, d + nl):
            for q in (nl, d + nl):
                B = K_[p:p + nh, q:q + nh].copy(); L = np.array([B[base & (Z == l)].mean() if l <= 14 else 0. for l in range(nh)]); fz = np.clip((14 - Z) / 6., 0, 1)
                K_[p:p + nh, q:q + nh] = np.where(top, fz * L[Z] + (1 - fz) * B, B)
        return K_ * sd[:, None] * sd

    def fit(tr, W):                                                    # w13_top.py fit, stations of the scored fold left out
        Cb, cl = {}, {}
        for b in range(3):
            for s in range(3):
                m = tr & (be == b) & (SE == s); x = W[m].copy(); med = np.nanmedian(x, 0)
                mm = np.nanmean(np.where(np.abs(x - med) < 5 * 1.4826 * np.nanmedian(np.abs(x - med), 0), x, np.nan), 0); mm[iH] = 0
                rs_ = 1.4826 * np.nanmedian(np.abs(x - med), 0); x = np.where(np.abs(x - med) < 5 * rs_, x - mm, np.nan); cl[3 * b + s] = (mm, x)
            Cb[b] = pcov(np.concatenate([cl[3 * b + s][1] for s in range(3)]))
        Cg = pcov(np.concatenate([cl[c][1] for c in range(9)]))[0]; Cb = {b: (lambda C, cn: cn / (cn + 300.) * C + (1 - cn / (cn + 300.)) * Cg)(*Cb[b]) for b in Cb}
        bun = dict(lo=lo, hi=hi, C=np.empty((9, 2 * d, 2 * d)), mm=np.empty((9, 2 * d)), k2=np.empty((9, 199)))
        for c in range(9):
            mm, x = cl[c]; C, cnt = pcov(x); w = cnt / (cnt + 300.); C = psd(lag(w * C + (1 - w) * Cb[c // 3])); C = (C + C.T) / 2
            CL = C[np.ix_(iL, iL)] + 1.0 * np.eye(2 * nl); H = C[np.ix_(iH, iL)] @ np.linalg.inv(CL); Q = psd(C[np.ix_(iH, iH)] - H @ C[np.ix_(iL, iH)])
            al = np.where(np.isfinite(x[:, iL]), x[:, iL], 0); e = x[:, iH] - al @ H.T; k2 = np.nanmean((e / np.sqrt(np.diag(Q))) ** 2, 1); k2 = k2[(np.isfinite(e).sum(1) > 20) & np.isfinite(k2)]
            k2 = np.clip(k2, *np.quantile(k2, [.01, .99])); k2 = k2 / k2.mean()
            bun["C"][c], bun["mm"][c], bun["k2"][c] = C, mm, np.quantile(k2, np.linspace(.0025, .9975, 199)); bun["k2"][c] /= bun["k2"][c].mean()
        bun["C"] = bun["C"].astype("f4"); bun["mm"] = bun["mm"].astype("f4"); bun["k2"] = bun["k2"].astype("f4")
        return bun

    h = np.arange(28, HT + 1) * 1000.0
    sp = api._upper_wind_spread_bundle(spread_dir); keys = api.UPPER_WIND_SPREAD_KEYS
    zsm = hx.astype(float); Cs = np.exp(-.5 * ((zsm[:, None] - zsm) / 6.) ** 2) + 1e-6 * np.eye(zsm.size); Ls = np.linalg.cholesky(Cs)

    def prof(Xhi, L4):
        o_ = np.empty((Xhi.shape[0], h.size)); zz = np.r_[lo, hx].astype(float) * 1000.0
        for j in range(Xhi.shape[0]): o_[j] = np.interp(h, zz, np.r_[L4[j], Xhi[j]])
        return o_

    def arms_of(MU, SD, LOW, la_, mon_, doy_, bundles):
        """bundles: list of (rows, bundle dict) -> served joint draw (M, 2, n, h)."""
        M = MU.shape[0]; out_ = np.empty((M, 2, MU.shape[2], h.size))
        served = MU + SD * (np.random.default_rng(1).standard_normal((M, 2, MU.shape[2], zsm.size)) @ Ls.T)
        for rows, bun in bundles:
            for j in rows:
                p0 = [prof(MU[j, q], LOW[j, q]) for q in (0, 1)]; p1 = [prof(served[j, q], LOW[j, q]) for q in (0, 1)]
                p2 = [api.upper_wind_topup(p1[q], h, 34_000.0, float(la_[j]), int(mon_[j]), int(j), q, sp, keys[q]) if keys[q] is not None else p1[q] for q in (0, 1)]
                out_[j] = np.stack(uwj.served(p0[0], p0[1], p2[0], p2[1], h, float(la_[j]), float(doy_[j]), int(j), bun))
        return out_

    ARM = {}
    for arm in ("v3", "tide"):
        mu, MU, SD, LOW = build(dd0, X0, arm)
        r = yh - mu; a = yl - mu[:, :, :1]
        b2 = r[..., 2:] - 2 * r[..., 1:-1] + r[..., :-2]; spk = np.abs(b2) > 5 * 1.4826 * np.nanmedian(np.abs(b2), 0)
        r = r.copy(); r[..., 1:-1] = np.where(spk, np.nan, r[..., 1:-1]); W = np.concatenate([a, r], 2).reshape(N, -1)
        bl = [(np.where(fo == k)[0], uwj.load_dict(fit(fo != k, W))) for k in range(5)]
        ARM[arm] = arms_of(MU, SD, LOW, V["lat"][J], V["month"][J], V["doy"][J], bl)
        print("arm", arm, "built", round(time.time() - t0), "s | member mean v sd at 40/50/60 km", MU[:, 1].std(1).mean(0)[[4, 14, 24]].round(2).tolist(), flush=True)
    assert all(np.isfinite(x).all() for x in ARM.values())
    knot_same = bool(np.array_equal(ARM["tide"][..., h <= 34e3], ARM["v3"][..., h <= 34e3]))

    ih = lambda zs: [int(np.where(h == z * 1000.0)[0][0]) for z in zs]
    yk = yx
    blk = np.unique(np.array([f"{p}{q}" for p, q in zip(s_, mon)]), return_inverse=True)[1]; nb = blk.max() + 1; wB = rng.multinomial(nb, np.full(nb, 1 / nb), 1000)

    def crps(x, y):                                                    # x (M, n, k), y (M, k)
        x = np.sort(x, 1); w = 2 * np.arange(1, x.shape[1] + 1) - x.shape[1] - 1
        return np.abs(x - y[:, None]).mean(1) - (x * w[None, :, None]).sum(1) / (x.shape[1] * (x.shape[1] - 1))

    def ratio(a_, b_, rows=None, blk_=blk, wB_=wB, nb_=nb):
        q = np.isfinite(a_) & np.isfinite(b_)
        if rows is not None: q &= rows[:, None]
        sm = lambda v: np.bincount(blk_, np.where(q, v, 0).reshape(len(blk_), -1).sum(1), nb_)
        A_, B_ = sm(a_), sm(b_); t = (wB_ @ A_) / (wB_ @ B_) - 1
        return [round(float(100 * (A_.sum() / B_.sum() - 1)), 2), round(float(100 * np.quantile(t, .025)), 2), round(float(100 * np.quantile(t, .975)), 2)]

    g36 = np.array(ih(range(36, 71))); g40 = np.array(ih(range(40, 67)))
    lst = (dd0["hour"] + dd0["lon"] / 15) % 24; night = (lst >= 20) | (lst < 6)
    SC = {k: crps(x[:, 1][..., g36], yk[:, 1][:, g36]) for k, x in ARM.items()}
    SU = {k: crps(x[:, 0][..., g36], yk[:, 0][:, g36]) for k, x in ARM.items()}
    ST = {k: crps(np.diff(x[:, 1][..., g36], axis=-1), np.diff(yk[:, 1][:, g36], axis=-1)) for k, x in ARM.items()}
    res = {"flights": int(N), "stations": int(len(set(s_))), "years": [int(yy[K].min()), int(yy[K].max())], "night_flights": int(night.sum()),
           "spread_bundle": spread_dir, "tide_table": tide_path, "bundle_v4_served": bundle4, "f1a_v_weight": VW}
    res["v_36_70"] = ratio(SC["tide"], SC["v3"])
    sta = {}
    for q in np.unique(s_):
        m = s_ == q
        if np.isfinite(SC["v3"][m]).sum() > 1000:
            sta[str(q)] = round(float(100 * (np.nanmean(SC["tide"][m]) / np.nanmean(np.where(np.isfinite(SC["tide"][m]), SC["v3"][m], np.nan)) - 1)), 2)
    res["v_36_70_by_station"] = sta; res["station_share_better"] = round(float(np.mean([v < 0 for v in sta.values()])), 3) if sta else 0.0
    res["v_36_70_night"] = ratio(SC["tide"], SC["v3"], night); res["v_36_70_day"] = ratio(SC["tide"], SC["v3"], ~night)
    res["u_36_70"] = ratio(SU["tide"], SU["v3"]); res["v_step1_36_70"] = ratio(ST["tide"], ST["v3"])
    res["v_bands"] = {f"{z}_{z + 8}": ratio(SC["tide"][:, (hi36 >= z) & (hi36 < z + 8)], SC["v3"][:, (hi36 >= z) & (hi36 < z + 8)]) for hi36 in [np.arange(36, 71)] for z in range(36, 70, 8)}
    res["v_belts"] = {nm: ratio(SC["tide"], SC["v3"], m) for nm, m in (("lt15", la < 15), ("15_35", (la >= 15) & (la < 35)), ("35_55", (la >= 35) & (la < 55)), ("ge55", la >= 55))}
    res["v_seasons"] = {nm: ratio(SC["tide"], SC["v3"], SE == k) for k, nm in enumerate(("winter", "summer", "between"))}
    cov = {}
    for nm, x in ARM.items():
        q0, q1 = np.quantile(x[:, 1][..., g40], [.05, .95], 1); y = yk[:, 1][:, g40]; ok = np.isfinite(y)
        cov[nm] = round(float(((y >= q0) & (y <= q1))[ok].mean()), 3)
        cov[nm + "_night"] = round(float(((y >= q0) & (y <= q1))[night[:, None] & ok].mean()), 3)
    res["range90_v_40_66"] = cov
    print("v 36-70 tide vs v3", res["v_36_70"], "stations better", res["station_share_better"], "| night", res["v_36_70_night"], "| u", res["u_36_70"],
          "| 1 km step", res["v_step1_36_70"], "| range", cov, "\nbands", res["v_bands"], "\nbelts", res["v_belts"], "seasons", res["v_seasons"], flush=True)

    # balance wind (DEV 2022-23, |lat| >= 15): tide left out; served bundles (rockets only) v3 vs v4
    te = {a_: v_[::2] for a_, v_ in join(load("saber", 2022, 2023), load("mls", 2022, 2023)).items()}
    assert int(te["year"].min()) >= 2022 and int(te["year"].max()) <= 2023
    te["month"] = te["month"].astype(int); te["hour"] = te["hour"].astype(float)
    bw = {kk: v_ for kk, v_ in np.load(os.path.join(ROOT, "data/kit/v3/d8/balance_wind_dev_v2.npz"), allow_pickle=False).items()}
    pos = {int(a_): b_ for b_, a_ in enumerate(bw["day"])}
    lon_ = np.deg2rad(te["lon"].astype(float)); Bf = np.stack([np.ones_like(lon_), np.cos(lon_), np.sin(lon_), np.cos(2 * lon_), np.sin(2 * lon_)], 1)
    jb = np.argmin(np.abs(bw["lat"][:, None] - te["lat"][None]), 0); key_d = te["year"].astype(int) * 1000 + te["doy"].astype(int) + 1
    yb = np.full((len(te["lat"]), ZG.size), np.nan)
    for rr_ in np.flatnonzero(np.abs(te["lat"]) >= 15):
        p = pos.get(int(key_d[rr_]))
        if p is not None:
            x, z = bw["vc"][p, :, jb[rr_]] @ Bf[rr_], bw["z_km"][p, :, jb[rr_]] * 1e3; kk = np.isfinite(x) & np.isfinite(z)
            if kk.sum() > 3: yb[rr_] = np.interp(ZG, z[kk], x[kk], left=np.nan, right=np.nan)
    ok = np.where(np.isfinite(yb).sum(1) > 5)[0]; ok = np.sort(np.random.default_rng(2).permutation(ok)[:int(os.environ.get("S1192_NBAL", "6000"))])
    te = {a_: v_[ok] for a_, v_ in te.items()}; yb = yb[ok]; Mb = len(ok)
    ddb = dict(lat=te["lat"], lon=te["lon"], month=te["month"], year=te["year"], doy=te["doy"], hour=te["hour"])
    Xb = te["X"].astype(float); B3 = uwj.load(os.path.join(UL, "scripts_short_waves", "joint_wind_v3.npz")); B4 = uwj.load(bundle4)
    BAL = {}
    for arm, bun in (("v3", B3), ("notide", B4)):
        _, MU, SD, LOW = build(ddb, Xb, arm, seed=20)
        BAL[arm] = arms_of(MU, SD, LOW, ddb["lat"], ddb["month"], ddb["doy"], [(np.arange(Mb), bun)])
    zb = (ZG >= 36e3) & (ZG <= 70e3)
    on = lambda x: np.apply_along_axis(lambda y_: np.interp(ZG[zb], h + 0.0, y_), -1, x[:, 1])   # arm v on the F1a heights (rows at sea level)
    day = np.unique(key_d[ok], return_inverse=True)[1]; ndb = day.max() + 1; wD = np.random.default_rng(3).multinomial(ndb, np.full(ndb, 1 / ndb), 1000)
    CB = {k: crps(on(x), yb[:, zb]) for k, x in BAL.items()}
    res["balance_rows"] = int(Mb); res["balance_v_36_70_notide_vs_v3"] = ratio(CB["notide"], CB["v3"], None, day, wD, ndb)
    print("balance wind v 36-70 (tide left out, bundle v4 vs v3)", res["balance_v_36_70_notide_vs_v3"], "rows", Mb, round(time.time() - t0), "s", flush=True)

    # 7: largest change of the served mean: tide (hours 2, 8, 14, 20 UTC, lon 0) + joint conditional mean, bundle v4
    IL_, IH_ = uwj._idx(nh)

    def sweep(BB, with_tide):
        jump, where = 0.0, []
        for hemi in (1, -1):
            for kind in ("lat", "doy"):
                if kind == "lat":
                    la_s = hemi * np.arange(0.0, 90.01, 0.2); do_s = np.full(la_s.size, 15.0)
                else:
                    do_s = np.r_[np.arange(0.0, 365.0, 1.0), 0.0]; la_s = np.full(do_s.size, hemi * 45.0)
                wts = uwj.weights(la_s, do_s); q = np.round(wts, uwj.ROUND); q /= q.sum(1, keepdims=True)
                Hs = []
                for wj in q:
                    C = np.tensordot(wj, BB["C"].astype(float), 1); Hs.append((C[np.ix_(IH_, IL_)] @ np.linalg.inv(C[np.ix_(IL_, IL_)] + np.eye(2 * nl)), wj @ BB["mm"]))
                for Aoff in (0.0, 10.0, -10.0):
                    for hour in (2.0, 8.0, 14.0, 20.0):
                        tv = np.stack([utv.part(TB, float(a_), 0.0, float(q_), hour, hi * 1000.0, 34_000.0) for a_, q_ in zip(la_s, do_s)])
                        mean = np.empty((la_s.size, 2 * nh))
                        for j, (H, mm) in enumerate(Hs):
                            mh = np.zeros((2, nh)); mh[1] = tv[j] if with_tide else 0.0; low = np.full((2, nl), Aoff)
                            mean[j] = ((low - mh[:, :1]).reshape(-1) - mm[IL_]) @ H.T + mh.reshape(-1)
                        dj = np.abs(np.diff(mean, axis=0)).max(1); kj = int(dj.argmax())
                        where.append([hemi, kind, Aoff, hour, round(float(dj[kj]), 3), round(float(la_s[kj]), 1), round(float(do_s[kj]), 1)])
                        jump = max(jump, float(dj[kj]))
        return jump, where
    jump, where = sweep(B4, True); jump3, where3 = sweep(B3, False)   # v3 = reference only (cell steps of the joint draw that s1.182 already has)
    tj = max(float(np.abs(np.diff(np.stack([utv.part(TB, a_, 0.0, 15.0, 14.0, hi * 1000.0, 34_000.0) for a_ in np.arange(-90.0, 90.01, 0.2)]), axis=0)).max()),
             float(np.abs(np.diff(np.stack([utv.part(TB, 45.0, 0.0, q_, 14.0, hi * 1000.0, 34_000.0) for q_ in np.r_[np.arange(0.0, 365.0, 1.0), 0.0]]), axis=0)).max()))
    res["max_mean_jump_ms"] = round(jump, 3); res["tide_only_max_step_ms"] = round(tj, 3); res["mean_jump_where_hemi_kind_Aoff_hourUTC_ms_lat_doy"] = where
    res["ref_v3_no_tide_max_mean_jump_ms"] = round(jump3, 3); res["ref_v3_jump_where"] = where3
    print("largest change of the served mean (tide + joint mean, v4) over .2 deg / 1 day", res["max_mean_jump_ms"], "m/s | tide alone", res["tide_only_max_step_ms"], "| v3 reference (no tide, report only)", res["ref_v3_no_tide_max_mean_jump_ms"], flush=True)
    rules = {
        "1_v_36_70_at_least_5pct_lower_ci_below_0_80pct_stations": res["v_36_70"][0] <= STEP_V and res["v_36_70"][2] < 0 and res["station_share_better"] >= STA,
        "2_night_not_worse_ci_lower_le_0": res["v_36_70_night"][1] <= 0,
        "3_range_v_40_66_80_90": RANGE_LO <= cov["tide"] <= RANGE_HI,
        "4_u_within_0p3": abs(res["u_36_70"][0]) <= U_TOL,
        "5_v_step1_not_worse_0p5": res["v_step1_36_70"][0] <= ST1_TOL,
        "6_balance_v_tide_left_out_not_worse_0p5": res["balance_v_36_70_notide_vs_v3"][0] <= BAL_TOL,
        "7_mean_jump_le_0p5": res["max_mean_jump_ms"] <= JUMP,
        "8_nothing_changed_at_or_below_knot": knot_same}
    res["rules"] = {k: bool(v) for k, v in rules.items()}; res["verdict"] = "PASS" if all(rules.values()) else "FAIL"; res["secs"] = round(time.time() - t0)
    print("rules", res["rules"], "\nVERDICT s1192", res["verdict"], flush=True)
    tmp = out + ".tmp"
    with open(tmp, "w") as fh: json.dump(res, fh, indent=1)
    os.replace(tmp, out)
    return res   # s1.194 judge reuses it; CLI output unchanged


if __name__ == "__main__":
    main(*sys.argv[1:7])
