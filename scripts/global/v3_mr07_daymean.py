"""mr.07 (CP-BT-5): below 3 km the climatology blend pulls toward the table's day mean and keeps the model's own hour-of-day departure
(global_atmosphere.BLEND_DAY_MEAN = 1.0), against today's blend. Same random numbers, truth 2019-21 only.
Rule (V3_SPRINT_PLAN.md 2.12.10): airports: 10 m wind cycle ratio .2 or more, 2 m temperature cycle not worse (no further from 1 by over .01);
2019-21 balloons: CRPS 0-1 km not over .5 % worse in any variable (u, v, speed, T: the truth file has no humidity).
Cycle ratio = sum(obs x model) / sum(obs^2) of the 3-hourly departures from the day's mean, as in the shadow card (same 24 airports).
The raw model (blend off) is scored too, to show how much cycle there is to keep; it does not decide.
usage: python scripts/global/v3_mr07_daymean.py --years 2019 2021 --out <new.json> [--smoke]"""
import argparse, os, time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

import v3_served as S

ARMS = ("base", "day_mean", "raw")


def reports(sid, lon, years):
    """airport reports -> solar hour, day of year, speed m/s, T K; None without files"""
    fs = [f for f in (f"data/raw/asos_global/{sid}/{y}.csv" for y in years) if os.path.exists(f)]
    if not fs:
        return None
    o = pd.concat([pd.read_csv(f, na_values=["M", "T"], usecols=["valid", "sknt", "tmpf"], low_memory=False) for f in fs]); w = pd.to_datetime(o.valid, errors="coerce"); k = w.dt.year.between(years[0], years[-1]).to_numpy(); o, w = o[k], w[k]
    return ((w.dt.hour + w.dt.minute / 60).to_numpy() + lon / 15) % 24, w.dt.dayofyear.to_numpy(), pd.to_numeric(o.sknt, errors="coerce").to_numpy() * .514444, (pd.to_numeric(o.tmpf, errors="coerce").to_numpy() - 32) / 1.8 + 273.15


def ratio(d, obs, model):
    """d: rows id, mo, h; only months with all 8 hours count"""
    d = d[d.groupby(["id", "mo"]).h.transform("size") == 8]
    if not len(d):
        return float("nan")
    o, m = (d[q] - d.groupby(["id", "mo"])[q].transform("mean") for q in (obs, model))
    return float((o * m).sum() / (o ** 2).sum())


class arm:
    """the blend of one arm, put back afterwards"""
    def __init__(self, gam, name):
        self.g, self.n = gam, name

    def __enter__(self):
        self.old = self.g.BLEND_DAY_MEAN, self.g.blend_block
        if self.n == "day_mean":
            self.g.BLEND_DAY_MEAN = 1.0
        elif self.n == "raw":
            self.g.blend_block = lambda x, q, r, floor, end, col_band: (x, np.zeros(len(floor)))

    def __exit__(self, *e):
        self.g.BLEND_DAY_MEAN, self.g.blend_block = self.old


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--years", type=int, nargs=2, default=(2019, 2021)); ap.add_argument("--out", required=True); ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(); t0 = time.time(); S.years_ok(*a.years); yrs = list(range(a.years[0], a.years[1] + 1))
    from tempest.geo.holdout import locked_mask
    from tempest.output import global_atmosphere as gam
    if gam.BLEND_DAY_MEAN is not None:
        raise SystemExit("BLEND_DAY_MEAN is already on: no default to compare with")
    st = pd.read_csv("data/raw/asos_global/stations.csv"); st = list(st[~locked_mask(st.lat.to_numpy(), st.lon.to_numpy())].sample(2 if a.smoke else 24, random_state=1).itertuples())
    with ThreadPoolExecutor(4) as ex:
        obs = list(ex.map(lambda r: reports(r.id, r.lon, yrs), st))
    ga = gam.GlobalAtmosphere(); rows = []
    for r, o in zip(st, obs):
        if o is None:
            continue
        sh, dy, ws, T = o
        for mo in (1, 4, 7, 10):
            d0 = pd.Timestamp(yrs[len(yrs) // 2], mo, 15); dd = np.abs(dy - d0.dayofyear); dd = np.minimum(dd, 365 - dd)
            for h in range(0, 24, 3):
                dh = np.abs(sh - h); k = (dd <= 15) & (np.minimum(dh, 24 - dh) <= .75); kw, kt = k & np.isfinite(ws), k & np.isfinite(T)
                if kw.sum() < 25 or kt.sum() < 25:
                    continue
                q = dict(id=r.id, mo=mo, h=h, wo=ws[kw].mean(), To=T[kt].mean())
                for n in ARMS:
                    with arm(gam, n):
                        x = np.asarray(ga.sample(r.lat, r.lon, d0 + pd.Timedelta(hours=(h - r.lon / 15) % 24), 199, h + mo * 100)[0], float)
                    q["w_" + n], q["T_" + n] = np.hypot(x[:, 0], x[:, 44]).mean(), x[:, 176].mean()
                rows.append(q)
    d = pd.DataFrame(rows)
    if not len(d):
        raise SystemExit("no airport hour with 25 reports")
    cyc = {n: dict(wind_10m=ratio(d, "wo", "w_" + n), T_2m=ratio(d, "To", "T_" + n)) for n in ARMS}
    print(f"  airports {d.id.nunique()} ({time.time() - t0:.0f} s): " + "; ".join(f"{n} wind {q['wind_10m']:.3f}, T {q['T_2m']:.3f}" for n, q in cyc.items()), flush=True)
    c, y, H = S.b5(.05 if a.smoke else 1, a.years); low = {"0-1 km": S.BANDS["0-1 km"], "1-5 km": S.BANDS["1-5 km"], "5-18 km": (5000.01, 18000)}; s = {}
    for n in ARMS[:2]:
        with arm(gam, n):
            s[n] = S.cells(S.draw(ga, c), y, H, low)
    r = {m: S.change(s["base"][m], s["day_mean"][m], c.station.to_numpy(str)) for m in s["base"]}
    for m, q in r.items():
        print(f"  {m:16s} {q[0]:+.3f} % ({q[1]:+.3f} .. {q[2]:+.3f})")
    b, w = cyc["base"], cyc["day_mean"]; worst = max((m for m in r if m.endswith("0-1 km")), key=lambda m: r[m][0])
    part = dict(wind_cycle=w["wind_10m"] >= .2, T_cycle=abs(w["T_2m"] - 1) <= abs(b["T_2m"] - 1) + .01, crps_0_1km=r[worst][0] <= .5)
    S.finish(a.out, "mr.07", all(part.values()), f"10 m wind cycle ratio {b['wind_10m']:.3f} -> {w['wind_10m']:.3f} (needs .2), 2 m T {b['T_2m']:.3f} -> {w['T_2m']:.3f}, worst 0-1 km cell {worst} {r[worst][0]:+.2f} %",
             {f"crps {m}": q for m, q in r.items()}, a.smoke, t0, parts=part, cycle_ratio=cyc, airports=int(d.id.nunique()), cases=len(c))


if __name__ == "__main__":
    main()
