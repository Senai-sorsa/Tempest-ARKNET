"""mr.06 (U2 + U6): one pressure integration on a fixed 250 m grid above the model top (api.HYDRO_COLUMN_M = 250) against today's column.
Rule (V3_SPRINT_PLAN.md mr.06): hydrostatic residual 1e-6 in ln p or less; ln p at 100 m, 250 m and 1 km output steps agrees within 1e-4; 0-18 km
unchanged; density against SABER not over .5 % worse in any 10 km band.
Residual: the largest step of ln p, 18-80 km on the 250 m output, against the output's own T with the tool's gravity. The first step above
the model top starts between grid heights, so it is left out. Density: CRPS of ln rho on SABER profiles 2019-21 (20-80 km); the two arms use
the same random numbers. The change itself decides, its 95 % range by day is printed beside it.
usage: python scripts/global/v3_mr06_column.py --years 2019 2021 --out <new.json> [--smoke]"""
import argparse, glob, os, time

import numpy as np
import pandas as pd

import v3_served as S

AIR = 28.9644e-3 / 6.02214076e23 * 1e6          # molecules per cm3 -> kg/m3 of air
STEPS = (100., 250., 1000.)


def saber(y0, y1, n, seed=6):
    """n profiles spread over the days of y0-y1 -> cases, ln rho (n, 61) at 20, 21 .. 80 km"""
    from tempest.geo.holdout import locked_mask
    fs = [f for f in sorted(glob.glob("data/raw/sat_d8/saber/*.npz")) if y0 <= int(os.path.basename(f)[:4]) <= y1]
    if not fs:
        raise SystemExit("no SABER files for these years")
    rng = np.random.default_rng(seed); fs = [fs[i] for i in np.sort(rng.choice(len(fs), min(n, len(fs)), replace=False))]; per = int(np.ceil(n / len(fs))); rows, Y = [], []
    for f in fs:
        with np.load(f) as z:
            i = [int(np.argmin(np.abs(z["z_km"] - k))) for k in range(20, 81)]; q = z["lnrho_cm3"][:, i].astype(float) + np.log(AIR); lon = (z["lon"] + 180) % 360 - 180
            if np.abs(z["z_km"][i] - np.arange(20, 81)).max() > .01 or not np.isin(z["yyyyddd"] // 1000, range(y0, y1 + 1)).all():
                raise SystemExit(f"{f}: heights or years are not as named")
            ok = np.flatnonzero(np.isfinite(q).all(1) & ~locked_mask(z["lat"], lon))
            for j in rng.choice(ok, min(per, len(ok)), replace=False):
                t = pd.Timestamp(str(z["yyyyddd"][j] // 1000)) + pd.Timedelta(days=int(z["yyyyddd"][j] % 1000) - 1, seconds=float(z["sec"][j]))
                rows.append(dict(lat=float(z["lat"][j]), lon=float(lon[j]), t=t.floor("min"), day=int(z["yyyyddd"][j]))); Y.append(q[j])
    return pd.DataFrame(rows)[:n], np.array(Y)[:n]


def call(A, hydro, la, lo, elev, t, step, seed, n=60):
    old = A.HYDRO_COLUMN_M; A.HYDRO_COLUMN_M = hydro
    try:
        mc = A.monte_carlo(A.LaunchSite("x", la, lo, elev), str(t), "UTC", n=n, seed=seed, top_m=80000., step_m=step, obs=False)
    finally:
        A.HYDRO_COLUMN_M = old
    return mc.mean["alt_m"].to_numpy(float), {k: np.asarray(mc.values(k), float) for k in ("temp", "p", "rho", "u", "v")}


def residual(z, x, base):
    """largest |ln p step - hydrostatic step| above base + one step, in ln p, per layer"""
    from tempest_weather import _core
    g = _core.G0 * (_core.R_EARTH / (_core.R_EARTH + (z[1:] + z[:-1]) / 2)) ** 2; T = x["temp"]
    e = np.abs(np.diff(np.log(x["p"]), axis=1) + g * np.diff(z) / (_core.RD * (T[:, 1:] + T[:, :-1]) / 2)); k = z[:-1] > base + 1
    return float(e[:, k].max())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--years", type=int, nargs=2, default=(2019, 2021)); ap.add_argument("--out", required=True); ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(); t0 = time.time(); S.years_ok(*a.years)
    import tempest_arknet.api as A
    if A.HYDRO_COLUMN_M is not None:
        raise SystemExit("HYDRO_COLUMN_M is already on: no default to compare with")
    res = {"off": [], "on": []}; agree, same = [], []
    for i, (la, lo, el, t) in enumerate(((32.99, -106.97, 1400., "2020-07-15 18:00"), (52.2, 14.1, 73., "2020-01-15 12:00"), (5., 10., 300., "2021-04-15 06:00"), (-65., 100., 50., "2019-10-15 00:00"), (70., 25., 100., "2021-01-15 12:00"))[:2 if a.smoke else 5]):
        z, off = call(A, None, la, lo, el, t, 250., i); got = {s: call(A, 250., la, lo, el, t, s, i) for s in STEPS}; on = got[250.][1]; top = el + 18000.
        low = z <= top; same.append(all(np.array_equal(off[k][:, low], on[k][:, low]) for k in off)); res["off"].append(residual(z, off, top)); res["on"].append(residual(z, on, top))
        zq = np.arange(np.ceil((top + 1000) / 1000) * 1000, 79001., 1000.); at = {s: np.stack([np.interp(zq, q[0], w) for w in np.log(q[1]["p"])]) for s, q in got.items()}
        on_grid = {s: np.array([np.abs(q[0] - h).min() < 1e-6 for h in zq]) for s, q in got.items()}; k = np.all(list(on_grid.values()), 0)      # heights that every step has, so nothing is interpolated
        if not k.any():                                  # the output starts at the pad: compare at pad + whole kilometres
            zq = el + np.arange(19000., 79000. - el, 1000.); at = {}
            for s, q in got.items():
                j = [int(np.argmin(np.abs(q[0] - h))) for h in zq]
                if np.abs(q[0][j] - zq).max() > 1e-6:
                    raise SystemExit(f"step {s:g} m has no output at the shared heights")
                at[s] = np.log(q[1]["p"][:, j])
            k = np.ones(len(zq), bool)
        agree.append(max(float(np.abs(at[s] - at[250.])[:, k].max()) for s in STEPS))
    print(f"  residual off {max(res['off']):.2e}, on {max(res['on']):.2e}; steps agree within {max(agree):.2e}; 0-18 km same: {all(same)} ({time.time() - t0:.0f} s)", flush=True)
    c, y = saber(*a.years, 12 if a.smoke else 600); zk = 1000. * np.arange(20, 81); m = {k: np.empty((len(c), 60, len(zk))) for k in res}
    for i, r in enumerate(c.itertuples()):
        for k, h in (("off", None), ("on", 250.)):
            z, x = call(A, h, r.lat, r.lon, 0., r.t, 1000., 1000 + i)
            m[k][i] = np.stack([np.interp(zk, z, w) for w in np.log(x["rho"])])
    s = {k: S.crps(m[k], y) for k in m}; b = {f"{q}-{q + 10} km": (zk >= 1000 * q) & (zk < 1000 * (q + 10) + (q == 70)) for q in range(20, 80, 10)}
    r = {n: S.change(s["off"][:, k].mean(1), s["on"][:, k].mean(1), c.day.to_numpy()) for n, k in b.items()}; bias = {n: {q: float((m[q].mean(1) - y)[:, k].mean()) for q in m} for n, k in b.items()}
    for n, q in r.items():
        print(f"  ln density {n:9s} {q[0]:+.2f} % ({q[1]:+.2f} .. {q[2]:+.2f}), mean error {bias[n]['off']:+.4f} -> {bias[n]['on']:+.4f}")
    worst = max(r, key=lambda n: r[n][0]); part = dict(residual=max(res["on"]) <= 1e-6, steps=max(agree) <= 1e-4, below_18km=all(same), saber=r[worst][0] <= .5)
    S.finish(a.out, "mr.06", all(part.values()), f"residual {max(res['off']):.1e} -> {max(res['on']):.1e} (needs 1e-6), output steps agree within {max(agree):.1e} (needs 1e-4), 0-18 km {'the same' if all(same) else 'CHANGED'}, "
             f"worst SABER density band {worst} {r[worst][0]:+.2f} % (limit .5)", {f"crps ln density {n}": q for n, q in r.items()}, a.smoke, t0, parts=part, ln_density_mean_error=bias, profiles=len(c))


if __name__ == "__main__":
    main()
