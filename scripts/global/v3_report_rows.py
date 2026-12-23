"""V3 s1.132 (dr.03, dr.12, dr.35): report-only rows printed beside the gate (v3_e_score.py). They never set or change a verdict.
Usage (repo root): python scripts/global/v3_report_rows.py BASE ARM [ARM ...]      DEV 2022-23 only, paired with BASE
               or: python scripts/global/v3_report_rows.py --selftest              synthetic check of the fair tail thresholds (dr.12)
Paired rows (arm vs BASE, % change of the mean, station-block 95 % CI as in the gate; lower is better):
  p18/p1, p12/p1, rho18/p1, rho12/p1 (hydrostatic layer ratios from T, 1 km up), column-mean T (1-18 km), T crps 10-100 m,
  tail cells with fair thresholds (leave-one-case-out from the station's other DEV cases, and 2019-21 truth of the same station),
  upper T (12-18 km mean) scored with members weighted by their fit to the observed lower T (1-5 km mean) (dr.35).
Per-model rows (not paired): member and observed low/high T correlation by zone, error/spread by variable and band,
  share of members (and of balloons) steeper than 10.5 K/km at 500-750 m and pooled 500-1000 m."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np

G0, RD = 9.80665, 287.05


def crps(t, o):
    """fair-free empirical CRPS, members t (n, m), obs o (n,) -> (n,)"""
    m = t.shape[1]
    return np.abs(t - o[:, None]).mean(1) - (np.sort(t, 1) * (2 * np.arange(1, m + 1) - m - 1)).sum(1) / m ** 2


def wcrps(t, o, w):
    """CRPS of a weighted ensemble: E_w|X - y| - 0.5 E_w E_w |X - X'| (w rows sum to 1)."""
    a = (w * np.abs(t - o[:, None])).sum(1)
    i = np.argsort(t, 1); ts, ws = np.take_along_axis(t, i, 1), np.take_along_axis(w, i, 1)
    cw = np.cumsum(ws, 1) - ws                                     # weight strictly below each sorted member
    b = (ws * ts * (cw - (1 - cw - ws))).sum(1)                    # sum_i w_i x_i (F_below - F_above) = 0.5 E|X - X'|
    return a - b


def selftest(reps=4000, seed=1):
    """dr.12 rule: a proper tail score with fair thresholds is lowest at spread 1.0 (within 0.2 %). Truth N(0,1), 100 members of
    sd s, 24 cases per station, threshold = q90 of the station's other 23 cases (leave-one-case-out), as the DEV rows use it."""
    rg = np.random.default_rng(seed); S = np.round(np.r_[.8:1.41:.1], 1); N, M = 24, 100
    acc = np.zeros((2, len(S)))
    for _ in range(reps):
        y = rg.normal(size=N); z = rg.normal(size=(N, M))
        loo = np.array([np.quantile(np.delete(y, i), .9) for i in range(N)]); own = np.full(N, np.quantile(y, .9))
        for k, th in enumerate((loo, own)):
            acc[k] += [crps(np.maximum(s * z, th[:, None]), np.maximum(y, th)).mean() for s in S]
    rel = 100 * (acc / acc[:, S == 1.0] - 1)
    print("selftest: tail score vs spread s, % relative to s = 1.0; s =", S.tolist())
    print("  leave-one-case-out thresholds  ", np.round(rel[0], 2).tolist())
    print("  thresholds from scored cases   ", np.round(rel[1], 2).tolist(), "(the gate's own, for reference)")
    ok = rel[0].min() >= -0.2
    print(f"selftest {'PASS' if ok else 'FAIL'}: lowest LOO score {rel[0].min():+.2f} % at s = {S[rel[0].argmin()]} (rule: >= -0.20 %)")
    return ok


if __name__ == "__main__" and sys.argv[1:2] == ["--selftest"]:
    sys.exit(0 if selftest() else 1)

import pandas as pd
import rebuild_bench as RB, rebuild_exp as RE, earthgram_global as EG
H = np.asarray(RE.H, float)


def lay(t, z1):
    j = (H >= 1000) & (H <= z1)
    return np.exp(-G0 / RD * np.trapezoid(1 / t[..., j], H[j], axis=-1))


DER = {"p18/p1": lambda t: lay(t, 18000), "p12/p1": lambda t: lay(t, 12000),
       "rho18/p1": lambda t: lay(t, 18000) / t[..., H == 18000][..., 0], "rho12/p1": lambda t: lay(t, 12000) / t[..., H == 12000][..., 0],
       "colmean T 1-18km": lambda t: t[..., (H >= 1000) & (H <= 18000)].mean(-1)}
LO, HI = (H >= 1000) & (H <= 5000), (H >= 12000) & (H <= 18000)
SURF = (H >= 10) & (H <= 100)
TAILS = (("spd>q90", .9, np.maximum), ("T>q90", .9, np.maximum), ("T<q10", .1, np.minimum))


def fair_thresholds(yy, st, q, ref=None, ref_st=None):
    """per case and height: q-quantile of the same station's truth; ref None -> its other DEV cases (leave-one-case-out),
    else 2019-21 truth of that station (needs >= 20 cases, else NaN)."""
    thr = np.full(yy.shape, np.nan)
    for k in np.unique(st):
        m = np.flatnonzero(st == k)
        if ref is None:
            for i in m:
                thr[i] = np.nanquantile(yy[m[m != i]], q, 0)
        else:
            r = ref[ref_st == k]
            if len(r) >= 20:
                thr[m] = np.nanquantile(r, q, 0)
    return thr


def rows(x, y, st, thr):
    """paired per-case metrics for one model (all on DEV-masked arrays)"""
    out = {}
    for k, f in DER.items():
        out[k] = crps(f(x["T"]), f(y["T"]))
    out["crps T 10-100m"] = np.nanmean(EG.crps(x["T"][..., SURF], y["T"][:, SURF]), 1)
    spd = lambda d: np.hypot(d["u"], d["v"])
    for nm, q, f in TAILS:
        xx, yy = (spd(x), spd(y)) if nm[0] == "s" else (x["T"], y["T"])
        for src, th in thr[nm].items():
            cr = EG.crps(f(xx, th[:, None]), f(yy, th))
            for b, j in RE.BAND.items():
                out[f"tw {nm} {b} ({src})"] = np.nanmean(cr[:, j], 1)
    # dr.35: upper T scored given the lower T (kernel weights on the members' standardised distance to the observed lower mean)
    tl, th_ = x["T"][..., LO].mean(-1), x["T"][..., HI].mean(-1); ol, oh = y["T"][:, LO].mean(1), y["T"][:, HI].mean(1)
    d = (tl - ol[:, None]) / tl.std(1, ddof=1, keepdims=True)
    w = np.exp(-0.5 * d ** 2); w /= w.sum(1, keepdims=True)
    ok = np.isfinite(ol) & np.isfinite(oh)
    out["upper T 12-18 | lower 1-5"] = np.where(ok, wcrps(th_, oh, np.nan_to_num(w, nan=1 / w.shape[1])), np.nan)
    out["upper T 12-18 (no cond.)"] = np.where(ok, crps(th_, oh), np.nan)
    return out


def describe(nm, x, y, zone):
    t = x["T"]; dv = t - t.mean(1, keepdims=True); o = y["T"] - t.mean(1)
    s = []
    for (a0, a1), (b0, b1) in (((5000, 10000), (12500, 17000)), ((1000, 5000), (12000, 18000))):
        lo, hi = (H >= a0) & (H <= a1), (H >= b0) & (H <= b1)
        for z, zn in enumerate(("trop", "mid", "polar")):
            k = zone == z; q = k & np.isfinite(o[:, lo | hi]).all(1)
            cm = np.corrcoef(dv[k][..., lo].mean(-1).ravel(), dv[k][..., hi].mean(-1).ravel())[0, 1]
            co = np.corrcoef(o[q][:, lo].mean(1), o[q][:, hi].mean(1))[0, 1] if q.sum() > 2 else np.nan
            s.append(f"{a0 // 1000}-{a1 // 1000}/{b0 / 1000:g}-{b1 // 1000} {zn} m{cm:+.2f} o{co:+.2f}")
    print(f"  {nm}: corr low/high T (m members, o balloons minus ens mean): " + "; ".join(s))
    es = []
    for v in RE.V:
        e2 = (x[v].mean(1) - y[v]) ** 2; sp = x[v].var(1, ddof=1)
        es.append(v + " " + " ".join(f"{b} {np.sqrt(np.nanmean(e2[:, j]) / np.nanmean(sp[:, j])):.2f}" for b, j in RE.BAND.items()))
    print(f"  {nm}: error/spread (rmse of ens mean / mean spread, 1 ideal): " + " | ".join(es))
    lr = lambda tt, a, b: -(tt[..., H == b][..., 0] - tt[..., H == a][..., 0]) / (b - a) * 1000
    sh = []
    for lab, pairs in (("500-750", ((500, 750),)), ("500-1000", ((500, 750), (750, 1000)))):
        m_ = np.concatenate([(lr(t, a, b) > 10.5).ravel() for a, b in pairs]).mean()
        ob = np.concatenate([lr(y["T"], a, b).ravel() for a, b in pairs]); ob = (ob[np.isfinite(ob)] > 10.5).mean()
        sh.append(f"{lab} m {100 * m_:.2f} % o {100 * ob:.2f} %")
    print(f"  {nm}: share steeper than 10.5 K/km: " + "; ".join(sh))


def main(base, arms):
    c = pd.read_csv(RB.CASES)
    z = np.load(os.path.join(RB.OUT, "dev_truth.npz")); assert list(z["case"]) == c.case.tolist()
    dev = c.year.isin([2022, 2023]).to_numpy()                     # DEV only; later rows are never read past this mask
    y = {v: z[v][dev].astype(float) for v in RE.V}
    c = c[dev].reset_index(drop=True); st = c.station.to_numpy(); zone = RE.zone(c)
    cb = pd.read_csv(os.path.join(RB.OUT, "b5_cases.csv")); zb = np.load(os.path.join(RB.OUT, "b5_truth.npz"))
    assert list(zb["case"]) == cb.case.astype(str).tolist()
    kb = (cb.year <= 2021).to_numpy(); yb = {v: zb[v][kb].astype(float) for v in RE.V}; sb = cb.station.to_numpy()[kb]
    spd = lambda d: np.hypot(d["u"], d["v"])
    thr = {}
    for nm, q, _ in TAILS:
        yy, rr = (spd(y), spd(yb)) if nm[0] == "s" else (y["T"], yb["T"])
        thr[nm] = {"loo": fair_thresholds(yy, st, q), "2019-21": fair_thresholds(yy, st, q, rr, sb)}
    print(f"V3 report rows (report-only, s1.132): {', '.join(arms)} vs {base} - DEV 2022-23, n {dev.sum()}, "
          f"2019-21 thresholds for {np.isfinite(thr['T>q90']['2019-21'][:, 0]).sum()} cases")
    mods = {}
    for k in [base] + arms:
        zz = np.load(os.path.join(RB.OUT, k + ".npz")); assert list(zz["case"]) == pd.read_csv(RB.CASES).case.tolist()
        mods[k] = {v: zz[v][dev].astype(float) for v in RE.V}
    sc = {k: rows(e, y, st, thr) for k, e in mods.items()}
    print(f"{'row':40s}" + "".join(f"{a[:30]:>32s}" for a in arms))
    for met in sc[base]:
        cells = []
        for a in arms:
            mu, lo, hi = EG.boot(sc[a][met] - sc[base][met], st, np.random.default_rng(3))
            b = np.nanmean(sc[base][met]); cells.append(f"{100 * mu / b:+.2f} [{100 * lo / b:+.2f},{100 * hi / b:+.2f}]")
        print(f"{met:40s}" + "".join(f"{q:>32s}" for q in cells), flush=True)
    for k in [base] + arms:
        g = 100 * (np.nanmean(sc[k]["upper T 12-18 | lower 1-5"]) / np.nanmean(sc[k]["upper T 12-18 (no cond.)"]) - 1)
        print(f"  {k}: upper T given lower vs unconditioned {g:+.2f} % (negative: members carry the low/high tie)")
        describe(k, mods[k], y, zone)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
