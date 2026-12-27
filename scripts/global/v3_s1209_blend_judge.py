"""V3 s1.209 judge: site blend at the lowest levels (tempest.output.site_blend, step `site` of v3_post_stack_snap, after `inv`)
vs the recipe with s1.207 `pair` and s1.208 `inv` on, DEV 2022-23, once, seeds a b c, 1000 station resamplings.
Weights fixed (data/kit/v3/s1209/weights.json, fitted 2019-21 in z2_site_blend.log); past up to 2021 only.
Two arms, each named apart:
  balloon arm: balloon past, balloon truth, cases with an own past
  airport arm: the airport's own reports (data/raw/asos_dev_2016_21) as past, the airport report as truth (10 m wind, 2 m T vs
               the member 10 m level), cases with a report within 25 km (ra77_asos_pad_*_d25.csv) and an airport past
Rule set before the run (V3_SPRINT_PLAN s1.209), each seed:
  R1 (balloon arm) CRPS of 10 m speed, u, v, T lower; range below 0 for speed and T
  R2 (balloon arm) no height 10-1000 m worse with its range above 0, for u, v, T and speed
  R3 (balloon arm) CRPS of the speed and T steps 10-100 and 10-300 m not worse (change <= 0)
  R4 (BOTH arms) 5-95 % coverage of 10 m speed not further from .90 than before by more than .01
  R5 (balloon arm) share of 10 m wind < 2 m/s nearer the observed share (or equal)
  R6 with s1.207 and s1.208 on, each of their rules on the levels the blend touches that holds without the blend still holds
     with it: s1.207 R1 (Ri shares, the 1-2 km band uses 1000 m), R4 (u-T, v-T links incl. 0-1 km), R5 (near-ground links);
     s1.208 R1-R4 (rise 10-300 m, T 10-200 m, Brier with the 10 m wind). s1.207 R2 (2-18 km) and levels from 1.5 km up are
     untouched by construction (checked: equal bit for bit); s1.207 R3's 0-1 km T line is covered by R2 here.
  off (w = 0) = output unchanged: tests/test_v3_s1209_site_blend.py
Look lines (no rule): airport arm CRPS at 10 m; balloon past judged on airport truth (the offline miss).
  python scripts/global/v3_s1209_blend_judge.py OUT_PREFIX [--smoke]     (writes OUT_PREFIX.json, never overwrites)
"""
import os, sys, json, time
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd
from v3_s1206_lim_judge import crps, R, SRC
from v3_s1207_pair_judge import ri_shares, log_rule, links, ground

LAST = 2021


def boots(st, n=1000):
    sc = pd.factorize(st)[0]; k = sc.max() + 1; rng = np.random.default_rng(0)
    return np.stack([np.bincount(rng.integers(0, k, k), minlength=k) for _ in range(n)])[:, sc]


def line(log, name, a, b, keep, st):
    k = keep & np.isfinite(a) & np.isfinite(b); a, b = a[k], b[k]; W_ = boots(st[k])
    q = 100 * (b.sum() / a.sum() - 1); lo_, hi_ = np.quantile(100 * (W_ @ b / (W_ @ a) - 1), [.025, .975])
    log(f"  {name:34s} n{k.sum():5d} {q:+.2f} % [{lo_:+.2f}, {hi_:+.2f}]"); return [round(float(q), 3), round(float(lo_), 3), round(float(hi_), 3)]


def cov(E, t):
    k = np.isfinite(t); lo, hi = np.percentile(E[k], [5, 95], axis=1); return float(np.mean((t[k] >= lo) & (t[k] <= hi)))


def r208(P, Z, Y, lat, H, st):
    """s1.208 R1-R4 outcomes of Z against P on poleward cases"""
    i3 = int(np.argmin(abs(H - 300))); m = abs(lat) >= 23.5
    Tm, T2, Ty = P[m][:, :, 2], Z[m][:, :, 2], Y[m][:, 2]; gm, g2, gy = Tm[..., i3] - Tm[..., 0], T2[..., i3] - T2[..., 0], Ty[:, i3] - Ty[:, 0]
    e0 = sum(abs(np.log((gm > t).mean() / (gy > t).mean())) for t in (2, 4)); e1 = sum(abs(np.log((g2 > t).mean() / (gy > t).mean())) for t in (2, 4))
    a, b = crps(gm, gy), crps(g2, gy); q = 100 * (b.sum() / a.sum() - 1)
    W_ = boots(st[m]); hi = np.quantile(100 * (W_ @ b / (W_ @ a) - 1), .975)
    t3 = [100 * (crps(T2[..., k], Ty[:, k]).sum() / crps(Tm[..., k], Ty[:, k]).sum() - 1) for k in range(4)]
    w0 = np.hypot(P[m][:, :, 0, 0], P[m][:, :, 1, 0]); w2 = np.hypot(Z[m][:, :, 0, 0], Z[m][:, :, 1, 0]); wo = np.hypot(Y[m][:, 0, 0], Y[m][:, 1, 0])
    bs = lambda p, o: ((p.mean(1) - o) ** 2).mean(); oo = (wo < 2) & (gy > 2)
    return dict(R1=bool(e1 <= e0 / 2), R2=bool(q <= -.5 and hi < 0), R3=bool(all(x <= .1 for x in t3)),
                R4=bool(bs(g2 > 2, gy > 2) < bs(gm > 2, gy > 2) and bs((w2 < 2) & (g2 > 2), oo) < bs((w0 < 2) & (gm > 2), oo)),
                vals=dict(r1=[round(e0, 3), round(e1, 3)], crps_rise=round(float(q), 3), crps_T=[round(float(x), 3) for x in t3]))


def r207(X, Z, Y, H, al):
    """s1.207 R1, R4, R5 outcomes of Z against X"""
    a0, a1, worse, _ = log_rule(ri_shares(X, H), ri_shares(Z, H), ri_shares(Y, H), lambda m_: None, "Ri <")
    l0, l1 = links(X, Z, Y, H, al); g0, g1 = ground(X, Z, Y, H, al)
    return dict(R1=bool(a1 <= .5 * a0 and not worse), R4=bool(l1 - l0 <= .02), R5=bool(g1.mean() <= .5 * g0.mean() and not np.any(g1 - g0 > .05)),
                vals=dict(ri=[round(a0, 3), round(a1, 3)], links=[round(l0, 4), round(l1, 4)], ground=[round(float(g0.mean()), 4), round(float(g1.mean()), 4)]))


def judge(r, H, c, y, Bk, cf, Wt, Pb_all, Pa_all, air, smoke, log):
    from tempest.output import turb_pair as TP, inversion_stretch as IS, site_blend as SB
    z = np.load(R + SRC.format(r=r) + ".npz"); assert list(z["case"]) == c.case.astype(str).tolist()
    s = c.year.isin([2022, 2023]).to_numpy(); idx = np.flatnonzero(s)
    X = np.stack([z[v][s] for v in "uvT"], 2).astype(float); Y = np.stack([y[v][s] for v in "uvT"], 1).astype(float)
    ok = np.isfinite(X).all((1, 2, 3)) & np.isfinite(Y).all((1, 2)); k = np.flatnonzero(ok)
    if smoke:
        k = np.sort(np.random.default_rng(0).choice(k, min(400, len(k)), replace=False))
    X, Y, cc = X[k], Y[k], c.iloc[idx[k]].reset_index(drop=True)
    Pb = {v: q[k] for v, q in Pb_all.items()}; Pa = {v: q[k] for v, q in Pa_all.items()}; A = {v: q[k] for v, q in air.items()}
    lat = cc.lat.to_numpy(); al = abs(lat); st = cc.station.to_numpy(); t0 = time.time()
    P0 = TP.apply(X, lat, H, Bk, lim=2021); Z = P0.copy(); Z[:, :, 2] = IS.apply(P0[:, :, 2], lat, H, *cf)
    Zb, Za = SB.apply(Z, Pb, Wt), SB.apply(Z, Pa, Wt)
    hb = np.isfinite(Pb["speed"][:, 0, 0]) | np.isfinite(Pb["T"][:, 0, 0]); ha = np.isfinite(Pa["speed"][:, 0, 0]) & np.isfinite(A["speed"])
    log(f"seed {r}: cases {len(X)} at {cc.station.nunique()} stations; balloon past {hb.sum()}, airport arm {ha.sum()} at {pd.Series(A['site'][ha]).nunique()} airports; pair + inv + blend {time.time() - t0:.0f} s")
    up = np.array_equal(Zb[..., SB.NZ:], Z[..., SB.NZ:]) and np.array_equal(Za[..., SB.NZ:], Z[..., SB.NZ:])
    sp = lambda Q: np.hypot(Q[:, :, 0], Q[:, :, 1]); sy = np.hypot(Y[:, 0], Y[:, 1])
    get = lambda Q, v: sp(Q) if v == "speed" else Q[:, :, "uvT".index(v)]
    gy = lambda v: sy if v == "speed" else Y[:, "uvT".index(v)]
    i100, i300 = int(np.argmin(abs(H - 100))), int(np.argmin(abs(H - 300)))
    res = dict(cases=len(X), balloon_cases=int(hb.sum()), airport_cases=int(ha.sum()), upper_equal=bool(up))
    log(" balloon arm (blended minus recipe with pair + inv, CRPS)")
    L = {v: [line(log, f"{v} {H[j]:.0f} m", crps(get(Z, v)[..., j], gy(v)[:, j]), crps(get(Zb, v)[..., j], gy(v)[:, j]), hb, st) for j in range(SB.NZ)] for v in ("speed", "u", "v", "T")}
    r1 = bool(all(L[v][0][0] < 0 for v in L) and L["speed"][0][2] < 0 and L["T"][0][2] < 0)
    r2 = bool(not any(x[1] > 0 for v in L for x in L[v])); log(f"  R1 10 m: {'PASS' if r1 else 'FAIL'}; R2 10-1000 m: {'PASS' if r2 else 'FAIL'}")
    S = {}
    for v in ("speed", "T"):
        for j, nm in ((i100, "10-100"), (i300, "10-300")):
            d = lambda Q: get(Q, v)[..., j] - get(Q, v)[..., 0]
            S[f"{v} {nm}"] = line(log, f"step {v} {nm} m", crps(d(Z), gy(v)[:, j] - gy(v)[:, 0]), crps(d(Zb), gy(v)[:, j] - gy(v)[:, 0]), hb, st)
    r3 = bool(all(x[0] <= 0 for x in S.values())); log(f"  R3 steps: {'PASS' if r3 else 'FAIL'}")
    cb = [cov(sp(Q)[hb, :, 0], sy[hb, 0]) for Q in (Z, Zb)]; ca = [cov(sp(Q)[ha, :, 0], A["speed"][ha]) for Q in (Z, Za)]
    r4 = bool(abs(cb[1] - .9) <= abs(cb[0] - .9) + .01 and abs(ca[1] - .9) <= abs(ca[0] - .9) + .01)
    log(f"  R4 speed 5-95 % coverage balloon {cb[0]:.3f} -> {cb[1]:.3f}, airport {ca[0]:.3f} -> {ca[1]:.3f}: {'PASS' if r4 else 'FAIL'}")
    o = float((sy[hb, 0] < 2).mean()); sh = [float((sp(Q)[hb, :, 0] < 2).mean()) for Q in (Z, Zb)]
    r5 = bool(abs(sh[1] - o) <= abs(sh[0] - o)); log(f"  R5 share 10 m < 2 m/s observed {o:.3f}, before {sh[0]:.3f}, after {sh[1]:.3f}: {'PASS' if r5 else 'FAIL'}")
    log(" airport arm (look lines; R4 above)")
    AL = {v: line(log, f"airport past, {v} 10 m", crps(get(Z, v)[..., 0], A[v]), crps(get(Za, v)[..., 0], A[v]), ha, st) for v in ("speed", "u", "v", "T")}
    hab = hb & np.isfinite(A["speed"])
    BL_ = {v: line(log, f"balloon past on airport truth, {v}", crps(get(Z, v)[..., 0], A[v]), crps(get(Zb, v)[..., 0], A[v]), hab, st) for v in ("speed", "T")}
    oa = float((A["speed"][ha] < 2).mean()); sa = [float((sp(Q)[ha, :, 0] < 2).mean()) for Q in (Z, Za)]
    log(f"  airport share < 2 m/s observed {oa:.3f}, before {sa[0]:.3f}, after {sa[1]:.3f}")
    a7, b7 = r207(X, Z, Y, H, al), r207(X, Zb, Y, H, al); a8, b8 = r208(P0, Z, Y, lat, H, st), r208(P0, Zb, Y, lat, H, st)
    br = [f"s1.207 {q}" for q in ("R1", "R4", "R5") if a7[q] and not b7[q]] + [f"s1.208 {q}" for q in ("R1", "R2", "R3", "R4") if a8[q] and not b8[q]]
    r6 = bool(up and not br)
    log(f"  R6 s1.207 without/with blend {a7['vals']} / {b7['vals']}; s1.208 {a8['vals']} / {b8['vals']}")
    log(f"  R6 rules held without: s1.207 {[q for q in ('R1', 'R4', 'R5') if a7[q]]}, s1.208 {[q for q in ('R1', 'R2', 'R3', 'R4') if a8[q]]}; broken by the blend {br}; upper levels equal {up}: {'PASS' if r6 else 'FAIL'}")
    res.update(crps=L, steps=S, coverage=dict(balloon=cb, airport=ca), calm=dict(observed=o, shares=sh, airport_observed=oa, airport_shares=sa),
               airport=AL, balloon_past_on_airport=BL_, r6=dict(s1207=[a7, b7], s1208=[a8, b8], broken=br),
               R1=r1, R2=r2, R3=r3, R4=r4, R5=r5, R6=r6)
    res["ok"] = all(res[q] for q in ("R1", "R2", "R3", "R4", "R5", "R6"))
    return res


def main(pref, smoke=False, wpath=None):
    import earthgram_global as EG
    from tempest.output import member_snap as MS, inversion_stretch as IS, site_blend as SB
    js = pref + ".json"; assert not os.path.exists(js), f"{js} exists (never overwrite)"
    H = np.asarray(EG.heights(), float); cf = IS.load(); wpath = wpath or SB.WEIGHTS; Wt = SB.load(wpath)
    c = pd.read_csv(R + "dev_cases.csv"); t = np.load(R + "dev_truth.npz"); assert list(t["case"]) == c.case.astype(str).tolist()
    y = {v: t[v] for v in "uvT"}; Bk = MS.load_bank(); lines = []

    def log(m_):
        print(m_, flush=True); lines.append(m_)
    d = c[c.year.isin([2022, 2023])].reset_index(drop=True); M = np.load(R + SRC.format(r="a") + ".npz")["T"].shape[1]
    t0 = time.time(); Pb = SB.balloon_past(d.station, d.time_utc, LAST, H, M)
    p = pd.concat([pd.read_csv(R + f"ra77_asos_pad_{q}_d25.csv") for q in (2022, 2023)]).drop_duplicates("case")
    m = d[["case"]].merge(p, on="case", how="left"); assert m.case.tolist() == d.case.tolist()
    air = {v: m[v].to_numpy(float) for v in "uvT"}; air["speed"] = np.hypot(air["u"], air["v"]); air["site"] = m.asos.fillna("").to_numpy(str)
    Pa = SB.airport_past(air["site"], d.time_utc, LAST, M)
    log(f"weights {wpath}; past up to {LAST}; balloon and airport pasts {time.time() - t0:.0f} s")
    res = {r: judge(r, H, c, y, Bk, cf, Wt, Pb, Pa, air, smoke, log) for r in "abc"}
    v = dict(id="s1.209", verdict="PASS" if all(x["ok"] for x in res.values()) else "FAIL", smoke=smoke,
             seeds={r: {k: x[k] for k in ("R1", "R2", "R3", "R4", "R5", "R6", "coverage")} | {"speed10": x["crps"]["speed"][0], "T10": x["crps"]["T"][0]} for r, x in res.items()})
    print("s1.209 verdict:", json.dumps(v), flush=True)
    with open(js + ".tmp", "w", encoding="utf8") as f:
        json.dump(dict(**v, detail=res, log=lines), f, indent=1)
    os.replace(js + ".tmp", js)


if __name__ == "__main__":
    av = sys.argv[1:]; wp = None
    if "--weights" in av:   # V3 s1.209 variants (12-23): another weights json, e.g. data/kit/v3/s1209/weights_v1.json
        i = av.index("--weights"); wp = av[i + 1]; av = av[:i] + av[i + 2:]
    a = [x for x in av if not x.startswith("--")]
    if len(a) != 1:
        raise SystemExit(__doc__)
    main(a[0], "--smoke" in av, wp)
