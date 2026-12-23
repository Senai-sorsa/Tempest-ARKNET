"""0mf (2026-12-11), coherence step 1 score: does OPTIONS["coherence_fine_law"] (R8-S1 law, 0me) make the Launch tool's
atmosphere_sequence decorrelate fine-scale wind in time like the lidar? Read-only. Plan: docs/plans/HANDOVER_PLAN_B_coherence.md.

Truth: SGP C1 Doppler lidar (sgpdlprofwind4newsC1.c1), DEV 2022-23 only, the 0m2 helpers (fr13_decor.py: thin to 15 min marks,
QC 1 m/s, 60 days / year, seed 3). The lidar is first COARSENED to the model grid: the mean of gates within +-30 m of each model
height (tempest_weather._core.HEIGHTS, levels inside the lidar range up to 3.25 km); the fine residual is then taken on that grid
(value - running mean over +-250 m, fr13_decor.residual) and lag correlations at 15 / 30 / 60 / 120 min are pooled per band
0-1 / 1-2 / 2-3 km (u and v pooled, fr13_decor.Acc). Primary truth = pairs starting 16:00-18:00 UTC (the model's 17-19 UTC window);
the whole-day truth (as 0m2) is printed for reference.
Model: api.atmosphere_sequence(31.95, -102.19, <truth day>T17:00Z, offsets (0, .25, .5, 1, 2) h, n 512), one call per truth day,
option off and on, the same residual and Acc over members (pairs: 15 min = (0,.25), (.25,.5); 30 = (0,.5); 60 = (0,1), (1,2);
120 = (0,2)). Two seed sets (seed base 0 and 1).
shortcut: the Launch assets are regional (West Texas, Denver); SGP lies outside, so the model runs at Midland (inside the West
Texas box, same southern-plains regime, same local solar time) against SGP truth. Upgrade with a lidar inside an asset region.

PASS (set before the run, 2026-12-11): with the option ON, |model - truth| <= 0.10 at every lag x band on DEV, on both seed sets.
The option-OFF numbers are reported too (expected to fail; otherwise the change has no point).

  python -W ignore data/kit/rebuild/fr13_coh_wire.py check
  python -W ignore data/kit/rebuild/fr13_coh_wire.py run > data/kit/rebuild/fr13_coh_wire.log
"""
import argparse
import importlib.util
import os
import sys

import numpy as np

sys.path.insert(0, ".")
_s = importlib.util.spec_from_file_location("fd", os.path.join(os.path.dirname(os.path.abspath(__file__)), "fr13_decor.py"))
fd = importlib.util.module_from_spec(_s); _s.loader.exec_module(fd)
fd.THIN, fd.QC_MS = True, 1.0

LAT, LON = 31.95, -102.19
OFFS = (0.0, 0.25, 0.5, 1.0, 2.0)
PAIRS = {15.0: [(0, 1), (1, 2)], 30.0: [(0, 2)], 60.0: [(0, 3), (3, 4)], 120.0: [(0, 4)]}
WIN = (16 * 60.0, 18 * 60.0)          # start-time window, minutes after 00 UTC


def coarse(z, x, H, half=30.0):
    """x (time, gates) -> (time, len(H)): nan-mean of the gates within +-half of each model height (NaN if none)."""
    out = np.full((x.shape[0], len(H)), np.nan)
    for j, h in enumerate(H):
        k = np.abs(z - h) <= half
        if k.any():
            f = np.isfinite(x[:, k])
            n = f.sum(1)
            out[n > 0, j] = np.where(f, x[:, k], 0.0).sum(1)[n > 0] / n[n > 0]
    return out


def band_of(H):
    return [np.flatnonzero((H >= lo) & (H < hi)) for lo, hi in fd.BANDS]


def truth(H, days, window):
    acc = fd.Acc(len(fd.BANDS), len(fd.LAGS))
    B = band_of(H)
    for f in days:
        try:
            t, z, u, v = fd.lidar_day(f)
        except Exception as e:
            print(f"  skip {os.path.basename(f)}: {type(e).__name__}", flush=True)
            continue
        k = fd.thin15(t)
        if k.size < 2:
            continue
        t, u, v = t[k], u[k], v[k]
        tm = (t - t[0].astype("datetime64[D]")) / np.timedelta64(1, "m")
        ru, rv = fd.residual(H, coarse(z, u, H)), fd.residual(H, coarse(z, v, H))
        for l, L in enumerate(fd.LAGS):
            i, j = np.nonzero(np.abs(tm[None, :] - tm[:, None] - L) <= 2.0)
            if window:
                s = (tm[i] >= WIN[0]) & (tm[i] <= WIN[1])
                i, j = i[s], j[s]
            for r in (ru, rv):
                for b, g in enumerate(B):
                    acc.add(b, l, r[i][:, g].ravel(), r[j][:, g].ravel())
    return acc.corr()


def model(H, Hidx, dates, fine, seed0, n=512):
    from tempest_weather import api
    api.OPTIONS["coherence_fine_law"] = fine
    acc = fd.Acc(len(fd.BANDS), len(fd.LAGS))
    B = band_of(H)
    try:
        for c, d in enumerate(dates):
            s, _ = api.atmosphere_sequence(LAT, LON, f"{d}T17:00:00Z", offsets=OFFS, n=n, seed=seed0 * 100000 + 10 * c)
            R = [(fd.residual(H, a["u"][:, Hidx]), fd.residual(H, a["v"][:, Hidx])) for a in s]
            for l, L in enumerate(fd.LAGS):
                for p, q in PAIRS[float(L)]:
                    for w in (0, 1):
                        for b, g in enumerate(B):
                            acc.add(b, l, R[p][w][:, g].ravel(), R[q][w][:, g].ravel())
    finally:
        api.OPTIONS["coherence_fine_law"] = False
    return acc.corr()


def grid(first_file):
    from tempest_weather import _core
    _, z, _, _ = fd.lidar_day(first_file)
    Hall = np.asarray(_core.HEIGHTS, float)
    Hidx = np.flatnonzero((Hall >= z.min() - 30.0) & (Hall <= 3250.0))
    return Hall[Hidx], Hidx


def show(name, ac):
    return f"{name}: " + " | ".join(f"{lo/1e3:.0f}-{hi/1e3:.0f} km " + " ".join(f"{x:.2f}" for x in ac[b]) for b, (lo, hi) in enumerate(fd.BANDS))


def check():
    H = np.array([100.0, 150, 200, 300, 500, 750, 1000])
    x = np.tile(2.0 * H, (5, 1))
    r = fd.residual(H, x)
    assert np.isfinite(r[:, 1:-1]).all(), "residual inside a full window"
    z = np.arange(90.0, 1100.0, 26.0)
    c = coarse(z, np.tile(3.0, (4, z.size)), H)
    assert np.allclose(c, 3.0), "coarse of a constant"
    acc = fd.Acc(1, 1); a = np.random.default_rng(0).normal(size=1000); acc.add(0, 0, a, a)
    assert abs(acc.corr()[0][0, 0] - 1) < 1e-9, "Acc of identical series"
    acc = fd.Acc(1, 1); acc.add(0, 0, a, np.random.default_rng(1).normal(size=1000))
    assert abs(acc.corr()[0][0, 0]) < 0.1, "Acc of independent series"
    assert sorted(sum(PAIRS.values(), [])) == sorted(set(sum(PAIRS.values(), [])))
    for L, ps in PAIRS.items():
        assert all(abs(60 * (OFFS[q] - OFFS[p]) - L) < 1e-9 for p, q in ps), L
    print("check ok")


def run(a):
    days = fd.files(fd.LIDAR, 2022, 2023, a.per_year, np.random.default_rng(3))
    assert all((".2022" in os.path.basename(f)) or (".2023" in os.path.basename(f)) for f in days), "DEV 2022-23 only"
    H, Hidx = grid(days[0])
    print(f"model heights used {H.astype(int).tolist()}; truth days {len(days)}; site {LAT}, {LON}", flush=True)
    tw, nw = truth(H, days, True)
    ta, _ = truth(H, days, False)
    print(show("truth 16-18 UTC starts", tw), "| pairs", nw[:, 0].astype(int).tolist(), flush=True)
    print(show("truth whole day (ref)", ta), flush=True)
    dates = sorted({os.path.basename(f).split(".")[2][:8] for f in days})
    dates = [f"{d[:4]}-{d[4:6]}-{d[6:]}" for d in dates][:a.max_days or None]
    ok_all = True
    for sd in (0, 1):
        for fine in (False, True):
            m, _ = model(H, Hidx, dates, fine, sd, a.n)
            err = np.abs(m - tw)
            ok = bool(err.max() <= 0.10)
            print(show(f"model seed {sd} fine_law {'ON ' if fine else 'OFF'}", m) + f" | max err {err.max():.3f} per band "
                  f"{err.max(1).round(3).tolist()} -> {'PASS' if ok else 'FAIL'}", flush=True)
            if fine:
                ok_all &= ok
    print(f"verdict (option ON, both seeds): {'PASS' if ok_all else 'FAIL'}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "run"])
    ap.add_argument("--per-year", type=int, default=60)
    ap.add_argument("--n", type=int, default=512)
    ap.add_argument("--max-days", type=int, default=0)
    a = ap.parse_args()
    check() if a.cmd == "check" else run(a)
