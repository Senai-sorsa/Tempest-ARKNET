"""0if (2026-12-09): Mode F half of the 0h2 stack gate on RK2 2023 DEV (234 case-leads: 78 cases x 24 / 120 / 240 h). Nothing fitted on DEV.
Base = shipped Mode F balloon arm: v1 fc + mu + rep_bias, sd (+) rep_sd (2016-21). Layers (each passed alone):
  s150  BR10d u, v mean and sd x median(|obs| / |ERA5|) speed ratio at <= 150 m (2016-21)
  T10e  BR10e form A T-only: T mean + c(z), T sd x exp(d(z)), 500 m cosine taper, fit D28 2021 (rk2/br10e_params.npz)
  GX1   cosine moment router to the station balloon clim, ramp 8-14 d (only the 240 h lead moves)
DP2 head (RA77i obs-head) is not a Mode F layer and is left out. Same normal draws in every arm (common random numbers).
Rule (0h2, set before): full stack vs base: no lead x var x band cell worse with CI > 0; 240 h u 0-1 km and T 0-1 km CI < 0;
REV events spd>q90 (0-1, 1-5 km): |mean p - base rate| not further from 0 than base (all leads); leave-one-out keeps a layer only if
removing it costs >= 0.2 pt in some cell. Read-only, CPU. python -I stack_modef.py ROOT"""
import os, sys
R = sys.argv[1]; os.chdir(R)
OLD = "C:/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad"
sys.path[:0] = [R, os.path.join(R, "scripts", "global"), OLD]
import numpy as np
import rebuild_bench as RB
from br10_rev import events
from tempest.profiles.to_heights import HEIGHTS, PROFILE
from tempest.scoring.score import crps_fair
K = "data/kit/rebuild/"; H = np.asarray(HEIGHTS, float); nh = len(H); V = ("u", "v", "T")
BANDS = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
LAYERS = ("s150", "T10e", "GX1")
GX_A = float(os.environ.get("GX_A", 8))       # 0ig variants: ramp start day (default 8 = 0if)
GX_TOP = float(os.environ.get("GX_TOP", 1e9))  # 0ig variants: router only at heights <= GX_TOP m (default all = 0if)
MF_NPZ = os.environ.get("MF_NPZ", K + "rk2/modef_v1_gfs.npz")   # final combo (opt-in): net run by fc_mf_net.py; default = 0if v1
MF_NPZ_REF = os.environ.get("MF_NPZ_REF")   # final combo (opt-in): second net; adds full vs ref full and base vs ref base
MF_NO_REP = os.environ.get("MF_NO_REP", "")   # block D LOO (opt-in, 0nv): "sd" / "bias" / "sd,bias" drop rep_sd / rep_bias on MF_NPZ only (ref keeps them); default = all on


def ramp(lead_h, a, b):
    t = np.clip((lead_h / 24.0 - a) / (b - a), 0, 1)
    return 0.5 - 0.5 * np.cos(np.pi * t)


def router(f, c, w):   # as gx12 (GX1 0dn): variance-preserving moment mix toward clim; w = 0 where clim mean is NaN
    mf, mc = f.mean(1, keepdims=True), np.nanmean(c, 1, keepdims=True)
    W = np.where(np.isfinite(mc), w if np.ndim(w) == 3 else w[:, None, None], 0.0)
    dc = np.nan_to_num(c - mc); mc = np.nan_to_num(mc)
    return (1 - W) * mf + W * mc + np.sqrt(1 - W) * (f - mf) + np.sqrt(W) * dc


def s150():
    z = np.load("data/train/balloon_pairs.npz"); yr = z["time"].astype("datetime64[Y]").astype(int) + 1970
    i = np.flatnonzero((yr >= 2016) & (yr <= 2021)); iu, iv = PROFILE.index("u"), PROFILE.index("v")
    so = np.hypot(z["obs"][i, iu], z["obs"][i, iv]); se = np.hypot(z["era"][i, iu], z["era"][i, iv]); ok = np.isfinite(so) & np.isfinite(se)
    s = np.array([np.median(so[ok[:, k], k]) / np.median(se[ok[:, k], k]) for k in range(nh)])
    return np.where(H <= 150, s, 1.0)


def build(mu0, sd0, z, lead, clm, on, s, tp):
    """-> {v: (n, 100, nh)} for the layer set `on`."""
    mu, sd = mu0.copy(), sd0.copy(); cs = lambda v: slice(PROFILE.index(v) * nh, (PROFILE.index(v) + 1) * nh)
    if "s150" in on:
        for v in "uv":
            mu[:, cs(v)] *= s; sd[:, cs(v)] *= s
    if "T10e" in on:
        mu[:, cs("T")] += tp["c"]; sd[:, cs("T")] *= np.exp(tp["d"])
    g = mu[:, None] + sd[:, None] * z
    out = {v: g[:, :, cs(v)] for v in V}
    if "GX1" in on:
        w = ramp(lead, GX_A, 14)[:, None, None] * (H <= GX_TOP)[None, None, :]; out = {v: router(out[v], clm[v], w) for v in V}
    return out


def selfcheck():
    r = np.random.default_rng(0); n = 3
    mu0 = r.normal(size=(n, 5 * nh)); sd0 = np.abs(r.normal(size=(n, 5 * nh))) + .5; z = r.standard_normal((n, 50, 5 * nh))
    clm = {v: r.normal(size=(n, 50, nh)) for v in V}; lead = np.array([24., 120., 240.])
    tp = {"c": np.where(H < 500, 1.0, 0.0), "d": np.zeros(nh)}; s = np.where(H <= 150, 2.0, 1.0)
    b = build(mu0, sd0, z, lead, clm, (), s, tp); f = build(mu0, sd0, z, lead, clm, LAYERS, s, tp)
    k = H >= 500
    assert np.allclose(b["T"][:2][:, :, k], f["T"][:2][:, :, k]) and np.allclose(f["T"][:2][:, :, ~k], b["T"][:2][:, :, ~k] + 1)
    assert np.allclose(f["u"][:2][:, :, 0], 2 * b["u"][:2][:, :, 0]) and (ramp(np.array([240.]), GX_A, 14)[0] == 0 or not np.allclose(f["u"][2], b["u"][2] * np.where(H <= 150, 2, 1)))
    w3 = np.ones((n, 1, nh)) * (H <= 1000); g = router(b["u"], clm["u"], w3)
    assert np.allclose(g[:, :, H > 1000], b["u"][:, :, H > 1000]) and np.allclose(g[:, :, 0].mean(1), clm["u"][:, :, 0].mean(1))
    print("selfcheck ok")


def main():
    selfcheck(); print(f"GX1 ramp {GX_A:g}-14 d, top {GX_TOP:g} m")
    fg = np.load(MF_NPZ); c, y, _, cl = RB.load(); print(f"net {MF_NPZ}" + (f", ref {MF_NPZ_REF}" if MF_NPZ_REF else ""))
    ii = fg["idx"].astype(int); lead = fg["lead"].astype(float); assert set(c.year.to_numpy()[ii]) == {2023}
    rep = np.load(K + "rk2/rep_sd_2016_2021_uvtrh.npz")["rep_sd"].reshape(-1)
    b = np.load(K + "rk2/rep_bias_2016_2021_uvtrh.npz")["rep_bias"].reshape(-1)
    pz = np.load(K + "rk2/br10e_params.npz"); assert np.allclose(pz["heights"], H)
    tp = {"c": pz["A_Tonly_c"], "d": pz["A_Tonly_d"]}
    mu0 = fg["fc"] + fg["mu"] + (0 if "bias" in MF_NO_REP else b[None]); sd0 = np.sqrt(fg["sd"] ** 2 + (0 if "sd" in MF_NO_REP else rep[None] ** 2)); s = s150()
    if MF_NO_REP: print(f"MF_NO_REP {MF_NO_REP}: dropped on {MF_NPZ} only")
    n = len(ii); z = np.random.default_rng(11).standard_normal((n, 100, mu0.shape[1]))
    clm = {v: cl[v][ii] for v in V}; yy = {v: y[v][ii] for v in V}
    arms = {"base": (), "full": LAYERS, **{f"-{L}": tuple(x for x in LAYERS if x != L) for L in LAYERS}}
    sc, pb, ev_ = {}, {}, {}
    for name, on in arms.items():
        d = build(mu0, sd0, z, lead, clm, on, s, tp)
        sc[name] = {v: np.where(np.isfinite(yy[v]), crps_fair(d[v], np.nan_to_num(yy[v])), np.nan) for v in V}
        ev = events(d, clm, yy, np.ones(n, bool), H)
        pb[name] = {en: (p[ok].mean() - o[ok].mean()) for en, (p, o, ok) in ev.items()}; ev_[name] = ev
    boot = [np.random.default_rng(5 + j).integers(0, n, n) for j in range(400)]
    if MF_NPZ_REF:   # same cases, same normals; only the net's mu / sd differ
        fr = np.load(MF_NPZ_REF); assert np.array_equal(fr["idx"], fg["idx"]) and np.array_equal(fr["lead"], fg["lead"]) and np.allclose(fr["fc"], fg["fc"])
        m1, s1 = fr["fc"] + fr["mu"] + b[None], np.sqrt(fr["sd"] ** 2 + rep[None] ** 2)
        for name, on in (("ref_base", ()), ("ref_full", LAYERS)):
            d = build(m1, s1, z, lead, clm, on, s, tp)
            sc[name] = {v: np.where(np.isfinite(yy[v]), crps_fair(d[v], np.nan_to_num(yy[v])), np.nan) for v in V}

    def cmp(a, ref):
        out = {}
        for L in (24, 120, 240):
            sel = lead == L
            for v in V:
                for bn, (lo, hi) in BANDS.items():
                    k = (H >= lo) & (H < hi)
                    p, q = np.nanmean(sc[a][v][:, k], 1), np.nanmean(sc[ref][v][:, k], 1); ok = sel & np.isfinite(p) & np.isfinite(q)
                    est = 100 * (p[ok].mean() / q[ok].mean() - 1)
                    bs = [100 * (p[j][ok[j]].mean() / q[j][ok[j]].mean() - 1) for j in boot]
                    out[(L, v, bn)] = (est, *np.percentile(bs, [2.5, 97.5]))
        return out

    full = cmp("full", "base")
    if MF_NPZ_REF:
        for a_, r_ in (("full", "ref_full"), ("base", "ref_base")):
            x = cmp(a_, r_); w_ = [k for k, (e, lo, hi) in x.items() if hi < 0]; bd = [k for k, (e, lo, hi) in x.items() if lo > 0]
            print(f"\n== net swap: {a_} vs {r_}: % fair CRPS [95 % CI]; better CI<0 {len(w_)}/{len(x)}, worse CI>0 {len(bd)}: {bd or 'none'}")
            for L in (24, 120, 240):
                print(f"  {L:3d} h: " + "  ".join(f"{v}{bn} {e:+.1f}[{lo:+.1f},{hi:+.1f}]" for (LL, v, bn), (e, lo, hi) in x.items() if LL == L))
    print("\n== full stack vs base: % fair CRPS [95 % CI]")
    for L in (24, 120, 240):
        print(f"  {L:3d} h: " + "  ".join(f"{v}{bn} {e:+.1f}[{lo:+.1f},{hi:+.1f}]{'*' if hi < 0 else '!' if lo > 0 else ''}"
                                         for (LL, v, bn), (e, lo, hi) in full.items() if LL == L))
    worse = [f"{k} {e:+.1f}" for k, (e, lo, hi) in full.items() if lo > 0]
    win = all(full[(240, v, "0-1")][2] < 0 for v in ("u", "T"))
    print("\n== REV event probability bias (mean p - base rate), all leads")
    for name in arms:
        print(f"  {name:6s} " + "  ".join(f"{en} {x:+.4f}" for en, x in pb[name].items()))
    for en, (p, o, ok) in ev_["base"].items():   # case-bootstrap CI of the change in |bias|, full vs base
        pf = ev_["full"][en][0]; d = []
        for j in boot:
            k = ok[j]; d.append(abs(pf[j][k].mean() - o[j][k].mean()) - abs(p[j][k].mean() - o[j][k].mean()))
        print(f"  d|bias| full - base {en}: {pb['full'][en] and abs(pb['full'][en]) - abs(pb['base'][en]):+.4f} [{np.percentile(d, 2.5):+.4f},{np.percentile(d, 97.5):+.4f}]")
    revok = all(abs(pb["full"][en]) <= abs(pb["base"][en]) + 1e-9 for en in pb["base"] if en.startswith("spd"))
    print("\n== leave-one-out: removing a layer, % vs full (largest cost, cell)")
    keep = {}
    for L in LAYERS:
        d = cmp(f"-{L}", "full"); k_, (e, lo, hi) = max(d.items(), key=lambda t: t[1][0])
        keep[L] = e >= 0.2
        print(f"  -{L}: worst {k_} {e:+.2f} [{lo:+.2f},{hi:+.2f}]  -> {'keep' if keep[L] else 'DROP (< 0.2 pt)'}")
    ok = not worse and win and revok and all(keep.values())
    print(f"\ncells worse CI > 0: {worse or 'none'}; 240 h u/T 0-1 km CI < 0: {win}; REV spd bias not further from 0: {revok}; "
          f"LOO keeps all: {all(keep.values())}  RULE {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    main()
