"""RV1 (data phase): shrink the ensemble mean toward the station climatology mean (GX25: on DEV the truth moves only
0.78-0.82 x as much as the v ensemble mean at 5-18 km). Members keep their spread: X' = X - (1 - k) (mean(X) - clim mean).
k is FIT on the B5 2019-21 cases (b5_ra78h_tz1k members, <= 2021) and JUDGED on DEV 2022-23.
Rule (set before the run): a variant PASSES if on DEV v 5-12 or v 12-18 km CRPS is >= 0.5 pt better with station-block
CI < 0, no u/v/T band is worse (CI > 0), and the DP0 leave-stations-out check on B5 (k fit on 4 folds, applied to the 5th,
DEV years never used) does not make v 5-18 km worse. Variants: V1 v one k (5-18 km); V2 v per band; V3 u + v per band;
V4 v 5-18 km per lat band; V5 V2 at half strength.
Note: the B5 climatology bank uses each station's 1991-2020 balloons, so a 2019-20 case can sit in its own bank (1 in ~30
per month); this pulls the B5 clim mean slightly toward truth, i.e. toward k < 1 being less needed (conservative).
    PYTHONPATH=. python -u data/kit/rebuild/rv1_vshrink.py"""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB, earthgram_global as EG
from tempest.profiles.to_heights import HEIGHTS
from tempest.geo.points import station_folds
K = "data/kit/rebuild/"
BANDS = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
LATB = [-30, 30, 60]
rng = np.random.default_rng(0)
MODEL = os.environ.get("RV1_MODEL", "ra78h_tz1k")   # S1 stack opt-in: another model (needs b5_<model>.npz); default as before
KMIN = float(os.environ.get("RV1_KMIN", "0.40"))   # RV1b: lower grid edge (V2/V3 k sat at 0.40)


def crps(X, y):   # fair ensemble CRPS per level, (n, M, L), (n, L) -> (n, L)
    M = X.shape[1]; Xs = np.sort(X, 1); w = (2 * np.arange(1, M + 1) - M - 1)[None, :, None]
    return np.mean(np.abs(X - y[:, None]), 1) - np.sum(w * Xs, 1) / (M * (M - 1))


def shrink(X, cm, k):   # k: scalar or (n,) or (L,) or (n, L)
    k = np.asarray(k, float)
    return X - ((1 - k) * (np.nanmean(X, 1) - cm))[:, None]


def band_mask(b):
    lo, hi = BANDS[b]; return (HEIGHTS >= lo) & (HEIGHTS < hi)


def fit_k(X, cm, y, cols, rows=None):
    rows = np.ones(len(y), bool) if rows is None else rows; grid = np.round(np.arange(KMIN, 1.21, 0.02), 2); best = (np.inf, 1.0)
    for k in grid:
        s = np.nanmean(crps(shrink(X[rows][:, :, cols], cm[rows][:, cols], k), y[rows][:, cols]))
        best = min(best, (s, k))
    return best[1]


def block_ci(a, b, st, B=1000):   # % change of mean a vs mean b, station-block bootstrap
    us = np.unique(st); idx = [np.flatnonzero(st == s) for s in us]; out = []
    for _ in range(B):
        j = np.concatenate([idx[i] for i in rng.integers(0, len(us), len(us))]); out.append(100 * (np.nanmean(a[j]) / np.nanmean(b[j]) - 1))
    return np.percentile(out, [2.5, 97.5])


def selfcheck():
    X = np.random.default_rng(1).normal(size=(4, 10, 3)) + 5; cm = np.zeros((4, 3))
    assert np.allclose(shrink(X, cm, 1.0), X)
    Z = shrink(X, cm, 0.0); assert np.allclose(Z.mean(1), 0) and np.allclose(Z.std(1), X.std(1))
    assert np.allclose(shrink(X, cm, 0.5).mean(1), X.mean(1) / 2)
    y = np.zeros((4, 3)); assert crps(np.zeros((4, 10, 3)), y).max() == 0
    print("selfcheck ok")


def main():
    selfcheck()
    # B5 fit set (<= 2021)
    cb = pd.read_csv(K + "b5_cases.csv"); assert (cb.year <= 2021).all()
    zb = np.load(K + f"b5_{MODEL}.npz"); tb = np.load(K + "b5_truth.npz")
    assert list(zb["case"]) == cb.case.tolist() == list(tb["case"])
    f = K + "b5_clim.npz"
    if not os.path.exists(f):
        bank = EG.clim_bank(cb, np.random.default_rng(1)); np.savez_compressed(f, case=cb.case.to_numpy(str), **bank)
    zc = np.load(f); assert list(zc["case"]) == cb.case.tolist()
    Xb = {v: zb[v].astype(float) for v in "uvT"}; yb = {v: tb[v].astype(float) for v in "uvT"}
    cmb = {v: np.nanmean(zc[v].astype(float), 1) for v in "uvT"}
    # DEV judge set
    c, y, _, cl = RB.load(); m = RB.load_model(MODEL, c); dev = c.year.isin([2022, 2023]).to_numpy()
    cd = c[dev].reset_index(drop=True); st = cd.station.to_numpy()
    Xd = {v: m[v][dev].astype(float) for v in "uvT"}; yd = {v: y[v][dev] for v in "uvT"}; cmd = {v: np.nanmean(cl[v][dev], 1) for v in "uvT"}
    ok_b = {v: np.isfinite(cmb[v]).all(1) for v in "uvT"}
    print(f"B5 cases {len(cb)} ({ok_b['v'].sum()} with clim); DEV cases {dev.sum()}, stations {len(np.unique(st))}")
    # premise on B5: regression slope of truth anomaly on ensemble-mean anomaly
    for v in "uv":
        for b in BANDS:
            k = band_mask(b); r = ok_b[v]
            a = (np.nanmean(Xb[v][r], 1) - cmb[v][r])[:, k].ravel(); t = (yb[v][r] - cmb[v][r])[:, k].ravel(); g = np.isfinite(a) & np.isfinite(t)
            ad = (np.nanmean(Xd[v], 1) - cmd[v])[:, k].ravel(); td = (yd[v] - cmd[v])[:, k].ravel(); gd = np.isfinite(ad) & np.isfinite(td)
            print(f"slope {v} {b:5s}: B5 {np.polyfit(a[g], t[g], 1)[0]:.3f}  DEV {np.polyfit(ad[gd], td[gd], 1)[0]:.3f}")
    # variants: per variable -> k profile (n, L) on B5 and DEV
    lat_b, lat_d = np.digitize(cb.lat, LATB), np.digitize(cd.lat, LATB)
    sea = lambda d: ((pd.to_datetime(d.time_utc).dt.month.to_numpy() + np.where(d.lat < 0, 6, 0)) % 12) // 3   # 0 DJF .. 3 SON, SH shifted
    sea_b, sea_d = sea(cb), sea(cd); hi = band_mask("5-12") | band_mask("12-18")
    V = {}
    def fitset(vs, bands_, per_lat=False, rows=None, half=False, per_sea=False):
        out = {}
        for v in vs:
            kb, kd = np.ones((len(cb), 44)), np.ones((len(cd), 44)); r0 = ok_b[v] if rows is None else ok_b[v] & rows
            for b in bands_:
                cols = hi if b == "5-18" else band_mask(b)
                if per_lat or per_sea:
                    gb_, gd_ = (sea_b, sea_d) if per_sea else (lat_b, lat_d)
                    for g in range(4):
                        kk = fit_k(Xb[v], cmb[v], yb[v], cols, r0 & (gb_ == g)) if (r0 & (gb_ == g)).sum() >= 30 else 1.0
                        kk = 1 - (1 - kk) / 2 if half else kk; kb[np.ix_(gb_ == g, cols)] = kk; kd[np.ix_(gd_ == g, cols)] = kk
                else:
                    kk = fit_k(Xb[v], cmb[v], yb[v], cols, r0); kk = 1 - (1 - kk) / 2 if half else kk; kb[:, cols] = kk; kd[:, cols] = kk
            out[v] = (kb, kd)
        return out
    V["V1 v one k 5-18"] = fitset("v", ["5-18"])
    V["V2 v per band"] = fitset("v", list(BANDS))
    V["V3 u+v per band"] = fitset("uv", list(BANDS))
    V["V4 v 5-18 per lat"] = fitset("v", ["5-18"], per_lat=True)
    V["V5 v per band half"] = fitset("v", list(BANDS), half=True)
    if os.environ.get("RV1_SEASON") == "1":   # V6 opt-in: V3 per season
        V["V6 u+v per band per season"] = fitset("uv", list(BANDS), per_sea=True)
    for name, d in V.items():
        print(f"{name}: " + "  ".join(f"{v} k[{','.join(f'{d[v][0][ok_b[v]][:, band_mask(b)].mean():.2f}' for b in BANDS)}]" for v in d))
    # DP0 leave-stations-out on B5 (DEV stations excluded)
    folds = station_folds(cb.station.to_numpy(), cb.year.to_numpy(), k=5, seed=0)   # B5 is all <= 2021 and shares its 44 stations with DEV: fold by station only
    print(f"DP0 folds: {np.bincount(folds[folds >= 0])} cases per fold; {(folds < 0).sum()} B5 cases at DEV stations left out")
    crb = {v: crps(Xb[v], yb[v]) for v in "uvT"}; crd = {v: crps(Xd[v], yd[v]) for v in "uvT"}
    for name, d in V.items():
        # out-of-station: refit the same variant without fold f, apply to fold f (v 5-18 km)
        spec = {"V1 v one k 5-18": ("v", ["5-18"], False, False), "V2 v per band": ("v", list(BANDS), False, False),
                "V3 u+v per band": ("uv", list(BANDS), False, False), "V4 v 5-18 per lat": ("v", ["5-18"], True, False),
                "V5 v per band half": ("v", list(BANDS), False, True), "V6 u+v per band per season": ("uv", list(BANDS), False, False, True)}[name]
        num = den = 0.0
        for fo in range(5):
            dd = fitset(spec[0], spec[1], per_lat=spec[2], rows=(folds >= 0) & (folds != fo), half=spec[3], per_sea=spec[4] if len(spec) > 4 else False)
            r = (folds == fo) & ok_b["v"]; kb = dd["v"][0]
            a = crps(shrink(Xb["v"][r], cmb["v"][r], kb[r]), yb["v"][r])[:, hi]; num += np.nansum(a); den += np.nansum(crb["v"][r][:, hi])
        oos = 100 * (num / den - 1)
        print(f"\n== {name}: DP0 out-of-station v 5-18 km on B5 {oos:+.2f} %")
        worse = 0; best_v_hi = (0, 0)
        for v in "uvT":
            Xs = shrink(Xd[v], np.where(np.isfinite(cmd[v]), cmd[v], np.nanmean(Xd[v], 1)), d[v][1]) if v in d else Xd[v]
            cs = crps(Xs, yd[v]); row = []
            for b in BANDS:
                k = band_mask(b); a, bb = np.nanmean(cs[:, k], 1), np.nanmean(crd[v][:, k], 1)
                pt = 100 * (np.nanmean(a) / np.nanmean(bb) - 1); lo, hi_ = block_ci(a, bb, st); worse += lo > 0
                if v == "v" and b in ("5-12", "12-18") and hi_ < 0 and pt <= -0.5:
                    best_v_hi = min(best_v_hi, (pt, 1))
                row.append(f"{v}{b} {pt:+.2f}[{lo:+.2f},{hi_:+.2f}]{'*' if hi_ < 0 else '!' if lo > 0 else ''}")
            print("  " + "  ".join(row))
        res = "PASS" if best_v_hi[1] and worse == 0 and oos <= 0 else "FAIL"
        print(f"  worse cells {worse}; v aloft >= 0.5 pt CI<0: {bool(best_v_hi[1])}; DP0 {oos:+.2f} % -> {res}")
    if os.environ.get("RV1_CLIMTAB") == "1":   # DP10 follow-up (opt-in): Tempest/clim CRPS ratio per DP10 band, raw vs V3
        tb = {"0-1": (0, 1000), "1-2": (1000, 2000), "2-5": (2000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
        d = V["V3 u+v per band"]
        for v in "uvT":
            cc = EG.crps(cl[v][dev].astype(float), yd[v]); Xs = shrink(Xd[v], np.where(np.isfinite(cmd[v]), cmd[v], np.nanmean(Xd[v], 1)), d[v][1]) if v in d else Xd[v]
            for lab, cs in (("raw", EG.crps(Xd[v], yd[v])), ("V3", EG.crps(Xs, yd[v]))):   # same scorer as DP10
                row = []
                for b, (lo_, hi2) in tb.items():
                    k = (HEIGHTS >= lo_) & (HEIGHTS < hi2); a, bb = np.nanmean(cs[:, k], 1), np.nanmean(cc[:, k], 1); g = np.isfinite(a) & np.isfinite(bb)
                    r_ = np.nanmean(a[g]) / np.nanmean(bb[g]); lo, hi_ = 1 + block_ci(a[g], bb[g], st[g]) / 100
                    row.append(f"{v}{b} {r_:.3f}[{lo:.3f},{hi_:.3f}]{' FLAG' if lo > 1 else ''}")
                print(f"CLIMTAB {MODEL} {lab}: " + "  ".join(row))


if __name__ == "__main__":
    main()
