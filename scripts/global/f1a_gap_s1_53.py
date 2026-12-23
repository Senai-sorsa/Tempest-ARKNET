"""V3 s1.53 gap check: do F1a's (36-76 km) errors follow the solar cycle (F10.7) or the QBO? Neither is an F1a input.

    PYTHONPATH=. python scripts/global/f1a_gap_s1_53.py [--pt models/global/f1a/f1a_s1_31_f16.pt] [--out data/kit/v3/f1a/gap_s1_53.json]
    PYTHONPATH=. python scripts/global/f1a_gap_s1_53.py --test

Per month: the mean residual (truth - F1a mean) of T at 56-76 km (global and by latitude band; years >= 2005 only, as the
model's --t-from) and of U at 36-50 km in the tropics (abs lat < 15). Each monthly series is deseasonalised (calendar-month
mean removed), then correlated with F10.7 and with QBO u30 / u50 lagged one month (the value known on launch day).
Null: the same r after circular shifts of the index by whole years (keeps both autocorrelations); p95 = 95th pct of abs r.
Years 1991-2021 only (fit and check years; no DEV, no locked year). Rule (sprint row): build if abs r >= 0.2 and above p95.
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("f1a_train", os.path.join(HERE, "f1a_train.py"))
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)

ZO = F.Z[F.OUT_K]
T_HI = (ZO >= 56_000) & (ZO <= 76_000)
U_LO = (ZO >= 36_000) & (ZO <= 50_000)
LATB = {"glob": (0, 90), "trop": (0, 20), "mid": (20, 55), "pol": (55, 90)}


def deseason(v, month):
    out = v.copy()
    for m in range(12):
        k = month == m
        out[k] -= np.nanmean(v[k])
    return out


def corr_null(x, y, shifts):
    ok = ~np.isnan(x) & ~np.isnan(y)
    r = np.corrcoef(x[ok], y[ok])[0, 1]
    null = []
    for s in shifts:
        ys = np.roll(y, s)
        k = ~np.isnan(x) & ~np.isnan(ys)
        null.append(abs(np.corrcoef(x[k], ys[k])[0, 1]))
    return float(r), float(np.quantile(null, 0.95)), int(ok.sum())


def selftest():
    rng = np.random.default_rng(0)
    n = 240
    month = np.arange(n) % 12
    idx = np.sin(np.arange(n) * 2 * np.pi / 130) + 0.1 * rng.standard_normal(n)
    res = 3 * np.cos(month) + 0.8 * idx + 0.3 * rng.standard_normal(n)
    d = deseason(res, month)
    assert abs(np.nanmean(d[month == 3])) < 1e-9
    r, p95, _ = corr_null(d, idx, range(12, n - 11, 12))
    assert r > 0.6, r
    r0, p0, _ = corr_null(rng.standard_normal(n), idx, range(12, n - 11, 12))
    assert abs(r0) < p0 + 0.15
    print("f1a_gap_s1_53 selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pt", default="models/global/f1a/f1a_s1_31_f16.pt")
    ap.add_argument("--cache", default="data/kit/v3/f1a/cache_f16_s1_31")
    ap.add_argument("--table", default="data/kit/v3/indices/qbo_f107_to2023.npz")
    ap.add_argument("--years", nargs=2, type=int, default=[1991, 2021])
    ap.add_argument("--out", default="data/kit/v3/f1a/gap_s1_53.json")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        return selftest()
    if a.years[1] > 2021:
        sys.exit("fit and check years only (<= 2021)")
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists: new name needed")
    rows = []   # (ym, series name, sum, count)
    for y in range(a.years[0], a.years[1] + 1):
        d, got = F.load(a.cache, [y, y])
        if not got:
            continue
        _, mu, _ = F.predict(a.pt, d, threads=8)
        r = d["X"][:, :3, F.OUT_K] - mu                                      # (n, 3, 21)
        alat = np.abs(d["lat"])
        tT = np.nanmean(r[:, 0][:, T_HI], 1)
        uU = np.nanmean(r[:, 1][:, U_LO], 1)
        for m in range(12):
            km = d["month"] == m
            for b, (lo, hi) in LATB.items():
                k = km & (alat >= lo) & (alat < hi)
                if y >= 2005:
                    rows.append((y * 12 + m, "T56_76_" + b, np.nansum(tT[k]), int(np.isfinite(tT[k]).sum())))
            k = km & (alat < 15)
            rows.append((y * 12 + m, "U36_50_trop", np.nansum(uU[k]), int(np.isfinite(uU[k]).sum())))
        print(y, len(d["lat"]), flush=True)
    tab = np.load(a.table)
    ym_t = tab["ym"]
    look = lambda key, ym: np.array([tab[key][ym_t == v][0] if (ym_t == v).any() else np.nan for v in ym], float)
    out = {"pt": a.pt, "years": a.years, "series": {}}
    for name in sorted({r[1] for r in rows}):
        rr = [r for r in rows if r[1] == name and r[3] > 0]
        ym = np.array([r[0] for r in rr])
        v = np.array([r[2] / r[3] for r in rr])
        dv = deseason(v, ym % 12)
        shifts = range(12, len(ym) - 11, 12)
        res = {"months": len(ym), "resid_sd": float(np.nanstd(dv))}
        for key, lag in (("f107", 0), ("u30", 1), ("u50", 1)):
            r, p95, n = corr_null(dv, look(key, ym - lag), shifts)
            res[key] = {"r": round(r, 3), "null_p95": round(p95, 3), "n": n, "build": bool(abs(r) >= 0.2 and abs(r) > p95)}
        out["series"][name] = res
        print(f"{name:14s} months {len(ym):3d} sd {res['resid_sd']:.3f}  " +
              "  ".join(f"{k} r {res[k]['r']:+.3f} (p95 {res[k]['null_p95']:.3f})" for k in ("f107", "u30", "u50")))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(out, open(a.out, "w"), indent=1)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
