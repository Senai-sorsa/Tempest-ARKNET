"""V3 E8b (V3_FINAL_PLAN §4, tune after 0pm E8 FAIL): station random-effect variants on the served net, post hoc, 2-fold out-of-time
(fit one DEV year, score the other). E8 found no station-persistent mean bias (shrinkage near 0), yet the net loses to station
climatology at 0-1 km wind in several regions, so the variants target what a mean shift cannot:
  hour   - mean effect per station x launch hour (00 / 12 UTC; others joined to the nearest), shrunk as E8
  season - mean effect per station x season (DJF MAM JJA SON), shrunk as E8
  sd     - spread factor per station x variable x height: r = mean(res^2) / mean(ens var) in the fit year, log r shrunk to the
           pooled log r with weight n / (n + N0), members scaled about their mean by sqrt(r)
  sd01   - sd applied only below 1 km
Rule (as E8, set before the run): PASS if u and v 0-1 km CRPS better with station-block CI < 0 and no CRPS cell > 0.5 % worse
(CI > 0). Base E8_BASE (default gx22le_s100_cpu). DEV 2022-23 only. Run from the repo root: python scripts/global/v3_e8b_variants.py"""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import pandas as pd
from v3_e8_station_re import effects, VARS

N0 = 50.0


def grouped_shift(m, y, keys, years):
    out = {v: m[v].copy() for v in m}
    for fy, sy in ((2022, 2023), (2023, 2022)):
        fit, sco = years == fy, years == sy
        for v in VARS:
            res = y[v] - np.nanmean(m[v], 1)
            eff, _ = effects(res, keys, fit)
            for k in np.unique(keys[sco]):
                if k in eff:
                    r = sco & (keys == k)
                    out[v][r] = m[v][r] + eff[k][None, None, :]
    return out


def spread_scale(m, y, st, years, hmask=None):
    out = {v: m[v].copy() for v in m}
    for fy, sy in ((2022, 2023), (2023, 2022)):
        fit, sco = years == fy, years == sy
        for v in VARS:
            mu = np.nanmean(m[v], 1); var = np.nanvar(m[v], 1, ddof=1)
            res2 = (y[v] - mu) ** 2
            ok = np.isfinite(res2) & np.isfinite(var)
            with np.errstate(all="ignore"):
                lg = np.log(np.nansum(np.where(ok & fit[:, None], res2, 0), 0) / np.nansum(np.where(ok & fit[:, None], var, 0), 0))
            for k in np.unique(st[sco]):
                f = fit & (st == k)
                n = (ok & f[:, None]).sum(0)
                with np.errstate(all="ignore"):
                    ls = np.log(np.nansum(np.where(ok & f[:, None], res2, 0), 0) / np.nansum(np.where(ok & f[:, None], var, 0), 0))
                w = n / (n + N0)
                lr = np.where(np.isfinite(ls) & np.isfinite(lg), w * ls + (1 - w) * lg, 0.0)
                fac = np.sqrt(np.exp(lr))
                if hmask is not None:
                    fac = np.where(hmask, fac, 1.0)
                r = sco & (st == k)
                mm = mu[r][:, None, :]
                out[v][r] = mm + fac[None, None, :] * (m[v][r] - mm)
    return out


def selfcheck():
    rng = np.random.default_rng(1)
    n, M, H = 400, 50, 3
    st = np.repeat(np.arange(4), 100); years = np.tile(np.repeat([2022, 2023], 50), 4)
    sd_true = np.array([1.0, 1.5, 2.0, 3.0])[st]
    y = {v: rng.normal(0, 1, (n, H)) * sd_true[:, None] for v in VARS}
    m = {v: rng.normal(0, 1, (n, M, H)) for v in VARS}
    o = spread_scale(m, y, st, years)
    s = np.array([np.std(o["u"][st == k]) for k in range(4)])
    assert np.all(np.diff(s) > 0) and abs(s[3] - 3.0) < 0.6, s
    o1 = spread_scale(m, y, st, years, hmask=np.array([True, False, False]))
    assert np.allclose(o1["u"][..., 1:], m["u"][..., 1:], atol=1e-12)
    print("selfcheck ok")


def main():
    import rebuild_bench as RB, rebuild_exp as RE, earthgram_global as EG
    c, y, _, cl = RB.load()
    base = os.environ.get("E8_BASE", "gx22le_s100_cpu")
    m = RB.load_model(base, c)
    dev = c.year.isin([2022, 2023]).to_numpy()
    st, years = c.station.to_numpy(), c.year.to_numpy()
    t = pd.to_datetime(c.time_utc)
    hr = np.where((t.dt.hour >= 6) & (t.dt.hour < 18), "12", "00")
    se = np.array(["DJF", "DJF", "MAM", "MAM", "MAM", "JJA", "JJA", "JJA", "SON", "SON", "SON", "DJF"])[t.dt.month.to_numpy() - 1]
    h01 = EG.heights() < 1000
    arms = {"base": m,
            "hour": grouped_shift(m, y, np.char.add(st.astype(str), hr), years),
            "season": grouped_shift(m, y, np.char.add(st.astype(str), se), years),
            "sd": spread_scale(m, y, st, years),
            "sd01": spread_scale(m, y, st, years, hmask=h01)}
    RE.report(f"V3 E8b: station random-effect variants on {base} - DEV 2022-23 (2-fold out-of-time)", arms, y, dev, st, base="base", tw=True)
    rng = np.random.default_rng(3)
    sc = {k: RE.scores(e, y, dev) for k, e in arms.items()}
    best = None
    for a in arms:
        if a == "base":
            continue
        worse, low = [], {}
        for met in sc["base"]:
            if not met.startswith("crps"):
                continue
            mu, lo, hi = EG.boot(sc[a][met] - sc["base"][met], st[dev], rng)
            if lo > 0 and mu / np.nanmean(sc["base"][met]) > 0.005:
                worse.append(met)
            if met in ("crps u 0-1 km", "crps v 0-1 km"):
                low[met] = (mu / np.nanmean(sc["base"][met]), hi)
        ok = not worse and all(h < 0 for _, h in low.values())
        print(f"RESULT {a}: pass {ok}; 0-1 km {({k: f'{r:+.2%}' for k, (r, _) in low.items()})}; worse {worse}")
        if ok and best is None:
            best = a
    print(f"DONE best {best}")


if __name__ == "__main__":
    selfcheck() if "--selfcheck" in sys.argv else main()
