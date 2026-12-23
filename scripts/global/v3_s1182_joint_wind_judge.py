"""s1.182 judge: one joint u-v wind draw 36-64 km (api.UPPER_WIND_JOINT, tempest.output.upper_wind_joint) against UPPER_WIND_SPREAD
(bundle v1b, keys u_const / v), at the rocket stations 1969-88, 40-64 km.

Members: the served-chain emulation of docs/ideas/upper_levels_2026-12-22/scripts_short_waves/w11_blend.py (same 9,000 flights, F1a
predict on the rocket's own 18-34 km column + made-up 18-34 km errors ('noisy', primary; 'clean' reported), u = .5 F1a + .5 layer,
v = layer, 24 members). Each arm is then made by the SERVED functions on a 1 km profile 28-70 km:
  spread  member draw (mean + F1a sd x smooth eps) -> api.upper_wind_topup (v1b, the served s1.158 a2 path), seed = flight index
  joint   upper_wind_joint.served(member mean wind, spread arm): draw 36-64 km, ramp 34-36, fade 64-68 km, seed = flight index
The joint bundle is refitted with the stations of the scored fold left out (5 station folds, fit code of w11_blend.py), so no
flight is scored with a bundle that saw its own station. The served bundle joint_wind.npz (all stations) is only used for check 5.

RULE (V3_SPRINT_PLAN s1.182, set 2026-12-23 before any served run), joint against spread, 40-64 km:
  1. CRPS of the 1 and 2 km wind steps at least 5 % lower (mean of u and v), bootstrap CI below 0
  2. 5 km step and wind not worse by over .5 %; energy score not worse
  3. 5-95 % ranges of wind and steps (1, 2, 5 km) within .78-.88
  4. roughness at 34, 36, 38 and 66 km, drawn / seen, within .8-1.25
  5. no jump over 0.5 m/s in the mean at latitude or month borders
v3 (env S1182_TOP=77, bundle joint_wind_v3.npz): draw 36-77 km with no fade, the fold refit gets the three steps of w13_top.py
(thin belts lean on all belts, single 1 km spikes left out, links above 70 km from the 56-70 km mean link at the same distance);
the arms agree only at and below 34 km; rules 1-5 unchanged (40-64 km; 34/36/38/66 km); 64-70 / 70-76 km and 68-74 km roughness
are reported, not judged.
Usage: v3_s1182_joint_wind_judge.py <rocket.npz> <rocket_served2.npz> <spread bundle dir> <out.json> [noisy|clean]"""
import json, os, sys, time
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
UL = os.path.join(ROOT, "docs", "ideas", "upper_levels_2026-12-22")
STEP_LO, RANGE_LO, RANGE_HI, ROUGH_LO, ROUGH_HI, JUMP = -5.0, .78, .88, .8, 1.25, 0.5


def main(rk, rs, spread_dir, out, mode="noisy"):
    t0 = time.time()
    R, V = (dict(np.load(p, allow_pickle=True)) for p in (rk, rs))
    sys.path[:0] = [os.path.join(UL, "scripts_upper_34_80"), ROOT]
    cwd = os.getcwd(); os.chdir(ROOT)
    from w2_noisy import eps as eps_, S0, S1, B0
    from w1_wind import layer
    from tempest.output import upper_f1a as uf
    from tempest.output import upper_wind_joint as uwj
    from tempest_arknet import api
    os.chdir(cwd)
    rng = np.random.default_rng(0)
    G = R["Z"].astype(int); gi = lambda hs: [int(np.where(G == h)[0][0]) for h in hs]
    TOP = int(os.environ.get("S1182_TOP", "64")); V3 = TOP == 77; assert TOP in (64, 77)
    lo, hi = np.arange(28, 35, 2), np.arange(36, TOP + 1); nl, nh = len(lo), len(hi); n = 24
    hx = np.arange(36, 78) if V3 else np.arange(36, 71)              # member mean / draw heights up to 70 km (fade 64-68) or 77 km (v3)
    HT = int(hx[-1])
    st, lat = R["station"].astype(str), R["lat"].astype(float); t_ = R["t"]; dy = t_.astype("M8[D]"); yy = t_.astype("M8[Y]").astype(int) + 1970
    do = (dy - t_.astype("M8[Y]").astype("M8[D]")).astype(int); hr = (t_ - dy.astype("M8[m]")).astype(int); A = {}
    for i in range(len(st)): A.setdefault((st[i], yy[i], do[i], hr[i]), []).append(i)
    sv = V["st"].astype(str)
    idx = np.array([(lambda c: c[0] if len(c) == 1 else -1)(A.get((sv[j], int(V["year"][j]), int(round(V["doy"][j])), int(round(V["hour"][j] * 60))), [])) for j in range(len(sv))])
    J = np.where((idx >= 0) & (R["wsen"].astype(str)[np.maximum(idx, 0)] != "051"))[0]; J = np.sort(rng.permutation(J)[:int(os.environ.get("S1182_NFL", "9000"))]); K = idx[J]
    print("flights", len(J), "stations", len(set(st[K])), "years", int(yy[K].min()), int(yy[K].max()), "inputs", mode, flush=True)
    zo = uf.geometric(uf.Z)[uf.OUT_K] / 1000.
    f = lambda a, hh: np.apply_along_axis(lambda y: np.interp(hh, zo, y), -1, a)
    N = len(J); X0 = np.zeros((N, 5, uf.Z.size)); X0[:, :, :9] = V["X"][J]; X0[:, 4] = V["X"][J][:, 4, :1]
    dd0 = dict(lat=V["lat"][J], lon=V["lon"][J], month=V["month"][J].astype(int), year=V["year"][J], doy=V["doy"][J], hour=V["hour"][J].astype(float))

    def chain(X, hh):
        _, m, s = uf.predict(B0, dict(dd0, X=X)); L = [layer(dd0, c, X[:, i, 8])[0] for i, c in ((1, "u"), (2, "v"))]
        return f(np.stack([.5 * m[:, 1] + .5 * L[0], L[1]], 1), hh), f(np.stack([.5 * s[:, 1], 0 * L[1]], 1), hh)
    mu, _ = chain(X0, hi); com = {c: eps_(rng, N) for c in "tuv"}; rr = np.linspace(0, 1, 9)
    MU, SD, LOW = np.empty((N, 2, n, hx.size)), np.empty((N, 2, n, hx.size)), np.empty((N, 2, n, nl))
    for m_ in range(n):
        X = X0.copy()
        if mode == "noisy":
            for i, c in ((0, "t"), (1, "u"), (2, "v")): X[:, i, :9] += (com[c] + eps_(rng, N)) * (S0[c] + (S1[c] - S0[c]) * rr)
        MU[:, :, m_], SD[:, :, m_] = chain(X, hx); LOW[:, :, m_] = X[:, 1:3, 5:9]
    print("members built", round(time.time() - t0), "s | member sd u/v at 36/50/64 km", MU.std(2).mean(0)[:, [0, 14, 28]].round(1).tolist(), flush=True)
    yh = np.stack([R[c][K][:, gi(hi)] for c in "UV"], 1).astype(float); yl = np.stack([R[c][K][:, gi(lo)] for c in "UV"], 1).astype(float)
    yx = np.stack([R[c][K][:, gi(np.arange(28, HT + 1))] for c in "UV"], 1).astype(float)
    la, s_ = np.abs(lat[K]), st[K]; mon = t_[K].astype("M8[M]").astype(int) % 12; ms = (mon + np.where(lat[K] < 0, 6, 0)) % 12
    SE = np.where(np.isin(ms, [10, 11, 0, 1, 2]), 0, np.where(np.isin(ms, [4, 5, 6, 7, 8]), 1, 2)); be = np.digitize(la, [25, 50]); ce = 3 * be + SE
    S_ = sorted(set(s_), key=lambda s: (np.median(la[s_ == s]), s)); fo = np.array([{s: i % 5 for i, s in enumerate(S_)}[s] for s in s_])
    r = yh - mu; a = yl - mu[:, :, :1]
    if V3:                                                             # w13_top.py SPIKE: single 1 km spikes left out of the fit
        b2 = r[..., 2:] - 2 * r[..., 1:-1] + r[..., :-2]; spk = np.abs(b2) > 5 * 1.4826 * np.nanmedian(np.abs(b2), 0)
        print("spikes left out of the fit, share", np.nanmean(np.where(np.isfinite(b2), spk, np.nan)).round(4), flush=True)
        r = r.copy(); r[..., 1:-1] = np.where(spk, np.nan, r[..., 1:-1])
    W = np.concatenate([a, r], 2).reshape(N, -1); d = nl + nh; iL = np.r_[0:nl, d:d + nl]; iH = np.r_[nl:d, d + nl:2 * d]

    def pcov(x):
        m = np.isfinite(x); x0 = np.where(m, x, 0); c = m.T.astype(float) @ m; return (x0.T @ x0) / np.maximum(c, 1), c

    def psd(C):
        s = np.sqrt(np.diag(C)); w, Q = np.linalg.eigh(C / s[:, None] / s); return (Q * np.maximum(w, 1e-3)) @ Q.T * s[:, None] * s

    def lag(C):                                                        # w13_top.py LAG (v3 only)
        if not V3: return C
        sd = np.sqrt(np.diag(C)); K_ = C / sd[:, None] / sd; Z = np.abs(hi[:, None] - hi); top = np.maximum(hi[:, None], hi) > 70; base = (np.minimum(hi[:, None], hi) >= 56) & ~top
        for p in (nl, d + nl):
            for q in (nl, d + nl):
                B = K_[p:p + nh, q:q + nh].copy(); L = np.array([B[base & (Z == l)].mean() if l <= 14 else 0. for l in range(nh)]); fz = np.clip((14 - Z) / 6., 0, 1)
                K_[p:p + nh, q:q + nh] = np.where(top, fz * L[Z] + (1 - fz) * B, B)
        return K_ * sd[:, None] * sd

    def fit(tr):                                                       # w11_blend.py fit (v3: w13_top.py), stations of the scored fold left out
        Cb, cl = {}, {}
        for b in range(3):
            for s in range(3):
                m = tr & (be == b) & (SE == s); x = W[m].copy(); med = np.nanmedian(x, 0)
                mm = np.nanmean(np.where(np.abs(x - med) < 5 * 1.4826 * np.nanmedian(np.abs(x - med), 0), x, np.nan), 0); mm[iH] = 0
                rs_ = 1.4826 * np.nanmedian(np.abs(x - med), 0); x = np.where(np.abs(x - med) < 5 * rs_, x - mm, np.nan); cl[3 * b + s] = (mm, x)
            Cb[b] = pcov(np.concatenate([cl[3 * b + s][1] for s in range(3)]))
        if V3:                                                         # thin belts lean on all belts
            Cg = pcov(np.concatenate([cl[c][1] for c in range(9)]))[0]; Cb = {b: (lambda C, cn: cn / (cn + 300.) * C + (1 - cn / (cn + 300.)) * Cg)(*Cb[b]) for b in Cb}
        else:
            Cb = {b: Cb[b][0] for b in Cb}
        bun = dict(lo=lo, hi=hi, C=np.empty((9, 2 * d, 2 * d)), mm=np.empty((9, 2 * d)), k2=np.empty((9, 199)))
        for c in range(9):
            mm, x = cl[c]; C, cnt = pcov(x); w = cnt / (cnt + 300.); C = psd(lag(w * C + (1 - w) * Cb[c // 3])); C = (C + C.T) / 2
            CL = C[np.ix_(iL, iL)] + 1.0 * np.eye(2 * nl); H = C[np.ix_(iH, iL)] @ np.linalg.inv(CL); Q = psd(C[np.ix_(iH, iH)] - H @ C[np.ix_(iL, iH)])
            al = np.where(np.isfinite(x[:, iL]), x[:, iL], 0); e = x[:, iH] - al @ H.T; k2 = np.nanmean((e / np.sqrt(np.diag(Q))) ** 2, 1); k2 = k2[(np.isfinite(e).sum(1) > 20) & (np.isfinite(k2) if V3 else True)]
            k2 = np.clip(k2, *np.quantile(k2, [.01, .99])); k2 = k2 / k2.mean()
            bun["C"][c], bun["mm"][c], bun["k2"][c] = C, mm, np.quantile(k2, np.linspace(.0025, .9975, 199)); bun["k2"][c] /= bun["k2"][c].mean()
        bun["C"] = bun["C"].astype("f4"); bun["mm"] = bun["mm"].astype("f4"); bun["k2"] = bun["k2"].astype("f4")   # as stored in the served bundle
        return bun

    # 1 km profile 28-70 km (v3: 28-77 km) for the served functions
    h = np.arange(28, HT + 1) * 1000.0
    sp = api._upper_wind_spread_bundle(spread_dir); keys = api.UPPER_WIND_SPREAD_KEYS
    rnd = np.random.default_rng(1)
    zsm = hx.astype(float); Cs = np.exp(-.5 * ((zsm[:, None] - zsm) / 6.) ** 2) + 1e-6 * np.eye(zsm.size); Ls = np.linalg.cholesky(Cs)
    served = MU + SD * (rnd.standard_normal((N, 2, n, zsm.size)) @ Ls.T)    # the member draw (F1a sd on u, none on v)

    def prof(Xhi, L4):                                                 # (n, h.size) on h: own 28-34 km wind, member wind 36-70, linear between
        out = np.empty((Xhi.shape[0], h.size))
        zz = np.r_[lo, hx].astype(float) * 1000.0
        for j in range(Xhi.shape[0]): out[j] = np.interp(h, zz, np.r_[L4[j], Xhi[j]])
        return out
    ARM = {k: np.empty((N, 2, n, h.size)) for k in ("served", "spread", "joint")}
    for k in range(5):
        te = np.where(fo == k)[0]; bun = fit(fo != k); bun = uwj.load_dict(bun)
        for j in te:
            mon0 = int(V["month"][J][j]); la_ = float(V["lat"][J][j]); doy = float(V["doy"][J][j])
            p0 = [prof(MU[j, q], LOW[j, q]) for q in (0, 1)]           # served mean wind
            p1 = [prof(served[j, q], LOW[j, q]) for q in (0, 1)]       # member draw
            ARM["served"][j] = np.stack(p1)
            p2 = [api.upper_wind_topup(p1[q], h, 34_000.0, la_, mon0, int(j), q, sp, keys[q]) if keys[q] is not None else p1[q] for q in (0, 1)]
            ARM["spread"][j] = np.stack(p2)
            ARM["joint"][j] = np.stack(uwj.served(p0[0], p0[1], p2[0], p2[1], h, la_, doy, int(j), bun))
        print("fold", k, "flights", len(te), round(time.time() - t0), "s", flush=True)
    assert all(np.isfinite(x).all() for x in ARM.values())
    assert np.array_equal(ARM["joint"][..., h <= 34e3], ARM["spread"][..., h <= 34e3]) and (V3 or np.array_equal(ARM["joint"][..., h >= 68e3], ARM["spread"][..., h >= 68e3]))

    # scores on 40-64 km
    ih = lambda zs: [int(np.where(h == z * 1000.0)[0][0]) for z in zs]
    yk = yx                                                            # (N, 2, h.size) rockets on h
    blk = np.unique(np.array([f"{p}{q}" for p, q in zip(s_, mon)]), return_inverse=True)[1]; nb = blk.max() + 1; wB = rng.multinomial(nb, np.full(nb, 1 / nb), 1000)

    def crps(x, y):
        x = np.sort(x, 2); w = 2 * np.arange(1, n + 1) - n - 1
        return np.abs(x - y[:, :, None]).mean(2) - (x * w[None, None, :, None]).sum(2) / (n * (n - 1))

    def sums(v):
        q = np.isfinite(v); return np.bincount(blk, np.where(q, v, 0).reshape(N, -1).sum(1), nb)

    def ratio(a_, b_):                                                 # % change, 95 % block bootstrap
        q = np.isfinite(a_) & np.isfinite(b_); A_, B_ = sums(np.where(q, a_, np.nan)), sums(np.where(q, b_, np.nan))
        t = (wB @ A_) / (wB @ B_) - 1; return [100 * (A_.sum() / B_.sum() - 1), 100 * np.quantile(t, .025), 100 * np.quantile(t, .975)], t
    res = {"mode": mode, "top_km": TOP, "flights": int(N), "stations": int(len(set(s_))), "years": [int(yy[K].min()), int(yy[K].max())],
           "north_share": float((lat[K] > 0).mean()), "spread_bundle": spread_dir, "spread_keys": list(map(str, keys)), "scores": {}}
    g40 = np.array(ih(range(40, 65)))
    for dz in (0, 1, 2, 5):
        g = g40[:len(g40) - dz] if dz else g40
        dd = (lambda x: x[..., g + dz] - x[..., g]) if dz else (lambda x: x[..., g]); y = dd(yk)
        sc = {nm: crps(dd(x), y) for nm, x in ARM.items()}; row = {}
        rq = []
        for q, c in enumerate("uv"):
            v_, t_q = ratio(sc["joint"][:, q], sc["spread"][:, q]); row[c] = [round(float(z), 2) for z in v_]; rq.append((v_[0], t_q))
        tm = (rq[0][1] + rq[1][1]) / 2 * 100; row["mean_uv"] = [round(float((rq[0][0] + rq[1][0]) / 2), 2), round(float(np.quantile(tm, .025)), 2), round(float(np.quantile(tm, .975)), 2)]
        row["served_vs_spread_mean_uv"] = round(float(np.mean([ratio(sc["served"][:, q], sc["spread"][:, q])[0][0] for q in (0, 1)])), 2)
        cov = {}
        for nm, x in ARM.items():
            q0, q1 = np.quantile(dd(x), [.05, .95], 2); ok = np.isfinite(y)
            cov[nm] = [round(float((((y >= q0) & (y <= q1))[:, c][ok[:, c]]).mean()), 3) for c in (0, 1)]
        row["range90"] = cov
        res["scores"]["wind" if dz == 0 else f"step{dz}"] = row
        print(f"40-64 km {'wind  ' if dz == 0 else f'step {dz}'} joint vs spread u {row['u']} v {row['v']} mean {row['mean_uv']} | served vs spread {row['served_vs_spread_mean_uv']} | 5-95 % range {cov}", flush=True)
    # energy score over 40-64 km heights seen in each flight
    yh_ = yk[..., g40]; m = np.isfinite(yh_); es = {}
    for nm, x in ARM.items():
        x = x[..., g40]; w_ = m[:, :, None, :]; cnt = np.maximum(m.sum((1, 2)), 1)
        t1 = np.sqrt((np.where(w_, x - np.where(m, yh_, 0)[:, :, None], 0) ** 2).sum((1, 3)) / cnt[:, None]).mean(1); t2 = 0
        for s in range(1, n): t2 = t2 + np.sqrt((np.where(w_, x - np.roll(x, s, 2), 0) ** 2).sum((1, 3)) / cnt[:, None]).mean(1)
        es[nm] = np.where(m.sum((1, 2)) > 15, t1 - t2 / (2 * (n - 1)), np.nan)
    res["energy"] = [round(float(z), 2) for z in ratio(es["joint"], es["spread"])[0]]
    print("energy score joint vs spread %", res["energy"], flush=True)
    # roughness drawn / seen
    rough = {}
    for nm in ("spread", "joint"):
        x = ARM[nm]; rough[nm] = {}
        for c in (0, 1):
            o = []
            for z in (34, 36, 38, 66):
                i0, i1, i2 = ih([z - 2, z, z + 2])
                dr = np.abs(x[:, c, :, i0] - 2 * x[:, c, :, i1] + x[:, c, :, i2]); se = np.abs(yk[:, c, i0] - 2 * yk[:, c, i1] + yk[:, c, i2])
                o.append(round(float(np.nanmedian(dr) / np.nanmedian(se)), 3))
            rough[nm]["uv"[c]] = o
    res["roughness_34_36_38_66"] = rough
    print("roughness drawn/seen at 34/36/38/66 km", rough, flush=True)
    if V3:                                                             # reported, not judged: the layer the fade used to hide
        info = {"roughness_68_70_72_74_75": {}, "above_64": {}}
        for nm in ("spread", "joint"):
            x = ARM[nm]; info["roughness_68_70_72_74_75"][nm] = {}
            for c in (0, 1):
                o = []
                for z in (68, 70, 72, 74, 75):
                    i0, i1, i2 = ih([z - 2, z, z + 2])
                    dr = np.abs(x[:, c, :, i0] - 2 * x[:, c, :, i1] + x[:, c, :, i2]); se = np.abs(yk[:, c, i0] - 2 * yk[:, c, i1] + yk[:, c, i2])
                    o.append(round(float(np.nanmedian(dr) / np.nanmedian(se)), 3))
                info["roughness_68_70_72_74_75"][nm]["uv"[c]] = o
        for a0, a1 in ((64, 70), (70, 76)):
            gg = np.array(ih(range(a0, a1 + 1)))
            for dz in (0, 1, 2):
                g = gg[:len(gg) - dz] if dz else gg
                dd = (lambda x: x[..., g + dz] - x[..., g]) if dz else (lambda x: x[..., g]); y = dd(yk)
                sj, ss = crps(dd(ARM["joint"]), y), crps(dd(ARM["spread"]), y)
                vv = [ratio(sj[:, q], ss[:, q])[0] for q in (0, 1)]
                q0, q1 = np.quantile(dd(ARM["joint"]), [.05, .95], 2); ok = np.isfinite(y)
                info["above_64"][f"{a0}_{a1}_{'wind' if dz == 0 else f'step{dz}'}"] = {"u": [round(float(z), 2) for z in vv[0]], "v": [round(float(z), 2) for z in vv[1]],
                    "mean_uv": round(float((vv[0][0] + vv[1][0]) / 2), 2), "range90_joint": [round(float((((y >= q0) & (y <= q1))[:, c][ok[:, c]]).mean()), 3) for c in (0, 1)]}
        pol = la >= 50; info["poleward_50_flights_with_data_above_66"] = int((pol & np.isfinite(yk[:, 0, ih([70])[0]])).sum())
        res["v3_info"] = info
        print("v3 info (not judged)", json.dumps(info), flush=True)
    # 5: jumps of the mean at latitude / month borders, served bundle (all stations)
    bb = uwj.load(os.path.join(UL, "scripts_short_waves", "joint_wind_v3.npz" if V3 else "joint_wind.npz")); jump = 0.0; where = []; IL_, IH_ = uwj._idx(nh)
    for Aoff in (0.0, 10.0, -10.0):
        for hemi in (1, -1):
            for kind in ("lat", "doy"):
                if kind == "lat":
                    la_s = hemi * np.arange(0.0, 90.01, 0.1); do_s = np.full(la_s.size, 15.0)
                else:
                    do_s = np.arange(0.0, 365.0, 0.1); la_s = np.full(do_s.size, hemi * 45.0)
                mh = np.zeros((la_s.size, 2, 1, nh)); low = np.full((la_s.size, 2, 1, nl), Aoff)
                wts = uwj.weights(la_s, do_s); q = np.round(wts, uwj.ROUND); q /= q.sum(1, keepdims=True); mean = np.empty((la_s.size, 2 * nh))
                for j, wj in enumerate(q):
                    C = np.tensordot(wj, bb["C"].astype(float), 1); mm = wj @ bb["mm"]
                    H = C[np.ix_(IH_, IL_)] @ np.linalg.inv(C[np.ix_(IL_, IL_)] + np.eye(2 * nl))
                    mean[j] = ((low - mh[..., :1])[j].transpose(1, 0, 2).reshape(-1) - mm[IL_]) @ H.T
                dj = np.abs(np.diff(mean, axis=0)).max(1); kj = int(dj.argmax())
                where.append([Aoff, hemi, kind, round(float(dj[kj]), 3), round(float(la_s[kj]), 1), round(float(do_s[kj]), 1)])
                jump = max(jump, float(dj[kj]))
    res["max_mean_jump_ms"] = round(jump, 3); res["mean_jump_where_Aoff_hemi_kind_ms_lat_doy"] = where
    print("mean jump by sweep [A offset, hemisphere, kind, m/s, lat, doy]:", where, flush=True)
    print("largest change of the mean over one 0.1 deg / 0.1 day step", res["max_mean_jump_ms"], "m/s", flush=True)
    S = res["scores"]
    rules = {
        "1_steps_1_2_at_least_5pct_lower_ci_below_0": all(S[k]["mean_uv"][0] <= STEP_LO and S[k]["mean_uv"][2] < 0 for k in ("step1", "step2")),
        "2_step5_wind_not_worse_0p5_energy_not_worse": all(S[k]["mean_uv"][0] <= 0.5 for k in ("step5", "wind")) and res["energy"][0] <= 0.0,
        "3_ranges_78_88": all(RANGE_LO <= v <= RANGE_HI for k in S for v in S[k]["range90"]["joint"]),
        "4_roughness_8_125": all(ROUGH_LO <= v <= ROUGH_HI for c in "uv" for v in rough["joint"][c]),
        "5_no_jump_over_0p5": res["max_mean_jump_ms"] <= JUMP}
    res["rules"] = rules; res["verdict"] = "PASS" if all(rules.values()) else "FAIL"; res["secs"] = round(time.time() - t0)
    print("rules", rules, "\nVERDICT s1182", res["verdict"], flush=True)
    tmp = out + ".tmp"
    with open(tmp, "w") as fh: json.dump(res, fh, indent=1)
    os.replace(tmp, out)
    return res, {"ARM": ARM, "yk": yk, "h": h, "blk": blk, "wB": wB}   # s1.194 judge reuses these; CLI output unchanged


if __name__ == "__main__":
    main(*sys.argv[1:6])
