"""s1.226: the boundary-layer depth of gram_output against afternoon balloons 2010-21: today's scheme with its 1500 m cap, the ERA5 table that
bypasses the cap (gram_output.BL_CLIM_TABLE, 0r8), and higher caps.
Rule (V3_SPRINT_PLAN.md s1.226), decided on the ERA5 table: desert summer afternoon depth, median error halved; no zone over 5 % worse;
default bit for bit. The higher caps are shown, they do not decide.
Balloon depth: first height where potential temperature is 1 K above its value at 100 m, linear between heights (peer script r24_desert_bl.py).
Afternoon: solar hour 13 to 18. Error: median of |tool - balloon| in m. Zones, by station: desert = summer afternoon mean relative humidity
under 35 % at 100 m, below 45 degrees; the others tropics (< 23.5), middle (< 55), polar. Summer = June to August, or December to February in the south.
The table is a median over 2012-21, so it has seen most of these years: a climatology, not a forecast.
usage: python scripts/global/v3_s1226_blcap.py --years 2010 2021 --out <new.json> [--table <build_d22_clim table>] [--smoke]"""
import argparse, os, time

import numpy as np
import pandas as pd

import v3_served as S

TABLE = "data/kit/v3/bl/d22_clim_v1.npz"
ARMS = {"cap 1500 (default)": {}, "ERA5 table": {"BL_CLIM_TABLE": TABLE}, "cap 3000": {"BL_H_MAX_M": 3000.}, "cap 4000": {"BL_H_MAX_M": 4000.}, "no cap": {"BL_H_MAX_M": None}}


def depth(H, T):
    """(n, k) temperature in K at heights H above ground -> (n,) depth in m; NaN without a 100 m value, a gap below the crossing, or no crossing"""
    th = T + 9.8e-3 * H; j0 = int(np.argmin(np.abs(H - 100))); out = np.full(len(T), np.nan)
    for i, q in enumerate(th):
        up = np.flatnonzero(q[j0 + 1:] > q[j0] + 1)
        if not np.isfinite(q[j0]) or not len(up):
            continue
        j = j0 + 1 + up[0]
        if np.isfinite(q[j0:j + 1]).all():
            out[i] = np.interp(q[j0] + 1, [q[j - 1], q[j]], [H[j - 1], H[j]])
    return out


def cases(y0, y1, k, per, scan):
    """k stations a zone, per balloons a season half (summer, rest of the year) -> table with the balloon depth"""
    got, rows, rng = {}, [], np.random.default_rng(26)
    for n, (sid, la, lo, el, z) in enumerate(S.balloon_files(26)):
        if n >= scan or (len(got) == 4 and min(got.values()) >= k):
            break
        zone0 = "tropics" if abs(la) < 23.5 else "middle" if abs(la) < 55 else "polar"
        if got.get(zone0, 0) >= k and (abs(la) >= 45 or got.get("desert", 0) >= k):
            continue
        t = z["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970; sh = (t.astype("datetime64[h]").astype(int) % 24 + lo / 15) % 24; mo = t.astype("datetime64[M]").astype(int) % 12 + 1
        a = np.flatnonzero((yr >= y0) & (yr <= y1) & (sh >= 13) & (sh <= 18)); summer = np.isin(mo, (6, 7, 8) if la >= 0 else (12, 1, 2))
        if (summer[a]).sum() < per or (~summer[a]).sum() < per:
            continue
        H = z["heights"].astype(float); low = H <= 6000; rh = z["RH"][a[summer[a]], int(np.argmin(np.abs(H - 100)))].astype(float); rh = rh[rh > -9000] / 10
        zone = "desert" if abs(la) < 45 and len(rh) >= per and rh.mean() < 35 else zone0
        if got.get(zone, 0) >= k:
            continue
        pick = np.concatenate([rng.choice(q, min(len(q), 3 * per), replace=False) for q in (a[summer[a]], a[~summer[a]])]); T = np.where(z["T"][pick][:, low] < -9000, np.nan, z["T"][pick][:, low] / 10.)
        if np.nanmedian(T[:, 0]) < 100:
            raise SystemExit(f"{sid}: temperature is not in K")
        h = depth(H[low], T); use = [j for s in (True, False) for j in np.flatnonzero(np.isfinite(h) & (summer[pick] == s))[:per]]
        if len(use) < per:
            continue
        got[zone] = got.get(zone, 0) + 1
        rows += [dict(station=sid, zone=zone, summer=bool(summer[pick[j]]), lat=la, lon=lo, elev=el, t=pd.Timestamp(t[pick[j]]), balloon=float(h[j])) for j in use]
    return pd.DataFrame(rows), got


def median_change(a, b, station, n=1000):
    """change of the median error from a to b, % -> [change, low, high], whole stations redrawn"""
    f = lambda k: 100 * (np.median(b[k]) / np.median(a[k]) - 1); u = [np.flatnonzero(station == q) for q in np.unique(station)]; rng = np.random.default_rng(3)
    d = [f(np.concatenate([u[i] for i in rng.integers(0, len(u), len(u))])) for _ in range(n)]
    return [float(f(slice(None))), *(float(v) for v in np.percentile(d, (2.5, 97.5)))]


def tool_depth(go, mc, knobs):
    old = {k: getattr(go, k) for k in knobs}
    try:
        for k, v in knobs.items():
            setattr(go, k, v)
        return go.gram_output(mc)
    finally:
        for k, v in old.items():
            setattr(go, k, v)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--years", type=int, nargs=2, default=(2010, 2021)); ap.add_argument("--table", default=TABLE); ap.add_argument("--out", required=True)
    ap.add_argument("--smoke", action="store_true"); a = ap.parse_args(); t0 = time.time(); S.years_ok(*a.years)
    if not os.path.exists(a.table):
        raise SystemExit(f"{a.table} is missing (scripts/global/build_d22_clim.py)")
    from tempest_arknet import api, gram_output as go
    if go.BL_CLIM_TABLE is not None or go.BL_H_MAX_M != 1500:
        raise SystemExit("gram_output defaults are not the shipped ones")
    arms = dict(ARMS, **{"ERA5 table": {"BL_CLIM_TABLE": a.table}}); c, got = cases(*a.years, *((2, 4, 150) if a.smoke else (15, 20, 10_000)))
    print(f"stations {got}, {len(c)} balloons ({time.time() - t0:.0f} s)", flush=True); same = True; H = {n: [] for n in arms}
    for i, r in enumerate(c.itertuples()):
        mc = api.monte_carlo(api.LaunchSite("x", r.lat, r.lon, r.elev), str(r.t), "UTC", n=24, seed=i, top_m=r.elev + 6000., step_m=100., obs=False)
        first = go.gram_output(mc) if i < 5 else None
        for n, k in arms.items():
            H[n].append(float(tool_depth(go, mc, k).BoundaryLayerDepth_m.iloc[0]))
        same &= first is None or first.equals(go.gram_output(mc))
    e = {n: np.abs(np.array(h) - c.balloon.to_numpy()) for n, h in H.items()}; base = "cap 1500 (default)"; groups = {"desert summer": (c.zone == "desert") & c.summer}
    groups.update({f"{z} all year": c.zone == z for z in ("desert", "tropics", "middle", "polar")}); out = {}
    for g, k in groups.items():
        k = k.to_numpy()
        if k.any():
            out[g] = dict(n=int(k.sum()), balloon_median_m=float(c.balloon[k].median()), tool_median_m={n: float(np.median(np.array(h)[k])) for n, h in H.items()}, on_cap=float((np.array(H[base])[k] >= 1500).mean()),
                          median_error_m={n: float(np.median(q[k])) for n, q in e.items()})
            q = out[g]; print(f"  {g:16s} n {q['n']:4d} balloon {q['balloon_median_m']:.0f} m, on the cap {q['on_cap']:.2f} | median error m " + ", ".join(f"{n} {w:.0f}" for n, w in q["median_error_m"].items()))
    if "desert summer" not in out:
        raise SystemExit("no desert balloon found")
    sid = c.station.to_numpy(str); at = {g: groups[g].to_numpy() for g in out}
    rel = {n: {g: median_change(e[base][k], e[n][k], sid[k]) for g, k in at.items()} for n in arms if n != base}; d = {g: v[0] for g, v in rel["ERA5 table"].items()}; z = {g: v for g, v in d.items() if g != "desert summer"}; worst = max(z, key=z.get)
    part = dict(desert_halved=d["desert summer"] <= -50, no_zone_worse=z[worst] <= 5, default_same=bool(same), all_zones=len(got) == 4)
    S.finish(a.out, "s1.226", all(part.values()), f"ERA5 table: desert summer afternoon median error {out['desert summer']['median_error_m'][base]:.0f} -> {out['desert summer']['median_error_m']['ERA5 table']:.0f} m ({d['desert summer']:+.0f} %, needs -50), "
             f"worst zone {worst} {z[worst]:+.0f} % (limit +5), default {'the same' if same else 'CHANGED'}", {f"{n}: {g}": v for n, q in rel.items() for g, v in q.items()}, a.smoke, t0, parts=part, zones=out, stations=got)


if __name__ == "__main__":
    main()
