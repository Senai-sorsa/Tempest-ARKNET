"""mr.43 (CP-BT-7, with s1.210): a physical wind curve between each member's own 10 m and 1000 m wind, with three fitted numbers.
Curve (Ekman spiral as complex wind): W(z) = G + (W10 - G) E(z), E falls from 1 at 10 m to 0 at 1000 m as exp(-(1 + i s) z / D), s = +1 north, -1 south,
so the wind turns right with height in the north and left in the south. D = D0 exp(-b dT) (|sin lat| / .7)^-.5: dT = the member's own T(200 m) - T(10 m)
+ 1.9 K, so a stable member has a shallow layer. Served value: (1 - w) member + w curve. Numbers: D0, b, w. 10 m, 1000 m and higher, and T, unchanged.
Between 10 and 50 m the straight line is replaced by a log curve (s1.210 form L; form S, with stability, is checked on the mast alone).
fit    ARM Lamont wind lidar (100-200 m) and balloons (0-1 km wind, turning), both up to --last-year. No mast: the tall-tower archive is for checking only.
judge  2019-21. Towers: Lindenberg, Karlsruhe, ARM Lamont. Balloons: the 2019-21 cases.
Rule (rule S): tower wind speed CRPS at 30-200 m at least 2 % better, range below 0 (site-months drawn together); turning in the lowest km with the right
sign and within 50 % of the balloons in both hemispheres (SH-3; not asked where the balloons' own turning is under .02); no balloon cell more than 1 % worse
with its range above 0. Limits: every mast is in the north; balloon values at 50-200 m are mostly interpolated.
  python scripts/global/v3_mr43_windlaw.py fit --last-year 2018 --table T.npz --out F.json [--smoke]
  python scripts/global/v3_mr43_windlaw.py judge --years 2019 2021 --table T.npz --out F.json [--smoke]
"""
import argparse, io, os, sys, time, zipfile
sys.path[:0] = [".", "scripts/global"]
import numpy as np
import pandas as pd
import v3_served as S

ZT = 1000.; D0 = (150., 250., 400., 600., 900.); B = (0., .1, .2, .35); W = (0., .15, .3, .5, .75, 1.); OFF = (400., 0., 0.); LOW = 16      # LOW: heights to 4 km
MASTS = {"lindenberg": (52.17, 14.12, 73., (10, 20, 40, 60, 80, 98), "10minutely", 6), "karlsruhe": (49.09, 8.42, 110., (30, 60, 100, 200), "hourly", 1)}      # lat, lon, elev, levels, folder, rows per hour


def law(x, lat, H, p):
    """{u, v, T: (n, m, k)} -> the same with u, v between 10 and 1000 m moved to the curve; p = (D0, b, w)"""
    d0, b, w = p; out = dict(x); k = (H > 10) & (H < ZT)
    if w == 0:
        return out
    at = lambda v, h: x[v][..., int(np.flatnonzero(H == h)[0])].astype(float); lat = np.asarray(lat, float)[:, None]
    f = np.clip(np.abs(np.sin(np.radians(lat))), .1, 1) / .7; D = np.clip(d0 * np.exp(-b * (at("T", 200) - at("T", 10) + 1.9)) * f ** -.5, 50., 3000.); q = -(1 + 1j * np.where(lat < 0, -1, 1)) / D
    e = np.exp(q[..., None] * (H[k] - 10)); et = np.exp(q * (ZT - 10))[..., None]; g, w10 = (at("u", h) + 1j * at("v", h) for h in (ZT, 10)); c = g[..., None] + (w10 - g)[..., None] * (e - et) / (1 - et)
    for v, r in (("u", c.real), ("v", c.imag)):
        out[v] = x[v].copy(); out[v][..., k] = (1 - w) * x[v][..., k] + w * r
    return out


def share(z, ri=None):
    """share of the 10-50 m wind change reached at height z: log curve, or with ri (bulk Richardson number of the layer) the stability form (Businger-Dyer)"""
    z = float(z)
    if ri is None:
        return np.log(z / 10) / np.log(5.)
    ri = np.clip(ri, -2., .15); L1 = np.where(ri > 0, ri / (1 - 5 * ri), ri) / 24.85      # 1/L; 24.85 m = log-mean height of 10-50 m
    un = lambda q: (1 - 16 * np.minimum(q, 0)) ** .25  # noqa: E731
    psi = lambda h: np.where(L1 > 0, -5 * h * L1, 2 * np.log((1 + un(h * L1)) / 2) + np.log((1 + un(h * L1) ** 2) / 2) - 2 * np.arctan(un(h * L1)) + np.pi / 2)  # noqa: E731
    return (np.log(z / 10) - psi(z) + psi(10)) / (np.log(5.) - psi(50) + psi(10))


def speed_at(x, H, zs, log):
    """member wind speed at tower heights zs -> (n, m, len(zs)); log: 10-50 m by the log curve, else straight lines as the tool draws them"""
    r = []
    for v in "uv":
        a, b = (x[v][..., int(np.flatnonzero(H == h)[0])].astype(float) for h in (10, 50)); line = lambda z: x[v][..., :10].astype(float) @ np.array([np.interp(z, H[:10], e) for e in np.eye(10)])
        r.append(np.stack([a + (b - a) * share(z) if log and 10 < z < 50 else line(z) for z in zs], -1))
    return np.hypot(*r)


def mast(name, y0, y1, n, rng):
    """n random hours of a mast -> (cases, speed (n, levels), T at 10 and 40 m (Lindenberg only), levels)"""
    from tempest.geo.holdout import locked_mask
    import h5py
    la, lo, el, zs, sub, per = MASTS[name]
    if bool(np.ravel(locked_mask(np.array([la]), np.array([lo])))[0]):
        raise SystemExit(f"{name} is a locked place")
    f = zipfile.ZipFile(f"data/raw/tall_towers/{name}.zip"); have = set(f.namelist()); rows, X, T = [], [], []
    path = lambda v, z, m: f"{name}/{sub}/{v}agl{z}S1/{v}agl{z}S1_{m}.nc"      # noqa: E731
    ms = [m for m in (f"{y}{q:02d}" for y in range(y0, y1 + 1) for q in range(1, 13)) if all(path("wind", z, m) in have for z in zs)]
    if not ms:
        raise SystemExit(f"{name}: no complete month in {y0}-{y1}")

    def read(v, z, m, lo_, hi_):
        with h5py.File(io.BytesIO(f.read(path(v, z, m))), "r") as h:
            a = np.ravel(h[f"{v}agl{z}S1"][:]).astype(float)
        a[(a < lo_) | (a > hi_)] = np.nan; return a[:len(a) // per * per].reshape(-1, per).mean(1)
    pick = rng.choice(ms, min(len(ms), 10 if n < 100 else 36), replace=False); each = -(-n // len(pick))
    for m in pick:
        s = np.stack([read("wind", z, m, 0, 60) for z in zs], 1); ok = np.flatnonzero(np.isfinite(s).all(1)); i = np.sort(rng.choice(ok, min(each, len(ok)), replace=False)); X.append(s[i])
        T.append(np.stack([read("ta", z, m, 200, 330)[i] for z in (10, 40)], 1) if name == "lindenberg" else np.full((len(i), 2), np.nan))
        rows += [dict(site=name, group=f"{name}{m}", lat=la, lon=lo, elev=el, time_utc=(pd.Timestamp(f"{m[:4]}-{m[4:]}-01") + pd.Timedelta(hours=int(q))).strftime("%Y-%m-%d %H:00")) for q in i]
    return pd.DataFrame(rows), np.concatenate(X), np.concatenate(T), zs


def lidar(y0, y1, n, rng):
    """the ARM Lamont wind lidar cases of 2016-21 already on disk, 100-200 m"""
    import earthgram_global as EG
    H = np.asarray(EG.heights(), float); c = pd.read_csv("data/kit/rebuild/armfit_cases.csv"); z = np.load("data/kit/rebuild/armfit_truth.npz"); zs = (100, 150, 200); j = [int(np.flatnonzero(H == h)[0]) for h in zs]
    s = np.hypot(z["u"].astype(float), z["v"].astype(float))[:, j]; k = np.flatnonzero(c.year.between(y0, y1).to_numpy() & np.isfinite(s).all(1)); k = np.sort(rng.choice(k, min(n, len(k)), replace=False)); c = c.iloc[k].reset_index(drop=True)
    return c.assign(site="arm", group="arm" + c.time_utc.str[:7])[["site", "group", "lat", "lon", "elev", "time_utc"]], s[k], None, zs


def drawn(ga, got):
    return [(*g, S.draw(ga, g[0], 4300 + 5000 * i)) for i, g in enumerate(got)]


def tower_scores(tw, H, p, log):
    """per-case speed CRPS, mean over the levels at 30-200 m, all sites after each other"""
    out = []
    for c, y, _, zs, x in tw:
        k = [i for i, z in enumerate(zs) if 30 <= z <= 200]; out.append(S.crps(speed_at(law(x, c.lat, H, p), H, [zs[i] for i in k], log), y[:, k]).mean(1))
    return np.concatenate(out)


def turn(x, y, lat, H):
    """turning of the lowest km (members, balloons) per hemisphere: v3_shadow_card.turning, its band 0-1, on the heights to 4 km that band uses"""
    x, y, sh = {v: x[v][..., :LOW].astype(float) for v in "uv"}, {v: y[v][:, :LOW] for v in "uv"}, np.asarray(lat) < 0; h = H[:LOW]; i, j = np.array([(i, j) for i in np.flatnonzero(h <= 1000) for j in range(LOW) if 1000 <= h[j] - h[i] <= 3000]).T
    e = {v: y[v] - x[v].mean(1) for v in "uv"}; s = {v: x[v].std(1) for v in "uv"}; d = {v: x[v][:, ::5] - x[v].mean(1, keepdims=True) for v in "uv"}; den = s["u"][:, i] * s["v"][:, j]
    o = np.nanmean((e["u"][:, i] * e["v"][:, j] - e["v"][:, i] * e["u"][:, j]) / den, 1); m = ((d["u"][..., i] * d["v"][..., j] - d["v"][..., i] * d["u"][..., j]).mean(1) / den).mean(1)
    return {k: [float(m[q].mean()), float(np.nanmean(o[q]))] for k, q in (("NH", ~sh), ("SH", sh))}


def balloons(last, n, seed=43):
    """n balloons up to `last`, half of them south of the equator, whole to 4 km, over 200 km from the 2019-21 stations -> (cases, truth)"""
    c0 = S.b5()[0].drop_duplicates("station"); rows, X = ([], []), ([], []); rng = np.random.default_rng(seed)
    for st, la, lo, el, z in S.balloon_files(seed):
        h = int(la < 0)
        if min(map(len, rows)) >= n // 2:
            break
        if len(rows[h]) >= n // 2 or not S.far(c0.lat, c0.lon, la, lo).all():
            continue
        t = z["time"]; k = np.flatnonzero(t.astype("datetime64[Y]").astype(int) + 1970 <= last); k = np.sort(rng.choice(k, min(80, len(k)), replace=False)); q = np.stack([z[v][k][:, :44].astype(float) for v in S.VARS], 1)
        for i in np.flatnonzero((q[:, :, :LOW] > -9000).all((1, 2)))[:8]:
            rows[h].append(dict(station=st, lat=la, lon=lo, elev=el, time_utc=str(t[k[i]].astype("datetime64[h]")).replace("T", " ")[:13] + ":00")); X[h].append(q[i])
    X = np.array(X[0] + X[1]); X[X < -9000] = np.nan
    return pd.DataFrame(rows[0] + rows[1]), {v: X[:, i] / 10 for i, v in enumerate(S.VARS)}


def fill_check(y0, y1, n):
    """s1.210 on the mast alone: its own 10 m and 50 m wind (50 m by a log line from 40 and 60 m) go in, 20 and 40 m speed are the truth -> error change %"""
    c, s, T, zs = mast("lindenberg", y0, y1, n, np.random.default_rng(210)); a = s[:, 0]; b = s[:, 2] + (s[:, 3] - s[:, 2]) * np.log(50 / 40) / np.log(60 / 40); d = np.maximum(np.abs(b - a), .3)
    ri = np.nan_to_num(9.81 / np.nanmean(T) * ((T[:, 1] - T[:, 0]) / 30 + .0098) * 40 ** 2 / d ** 2)
    e = {k: np.mean([np.abs(a + (b - a) * f(z) - s[:, zs.index(z)]) for z in (20, 40)], 0) for k, f in (("line", lambda z: (z - 10) / 40), ("L", share), ("S", lambda z: share(z, ri)))}
    return {f"mast fill 20-40 m, form {k} against the straight line": S.change(e["line"], e[k], c.group.to_numpy(str)) for k in "LS"}


def fit(a, t0):
    from tempest.output.global_atmosphere import GlobalAtmosphere
    import earthgram_global as EG
    if a.last_year > 2018:
        raise SystemExit("fit up to 2018: 2019-21 is the judge")
    if os.path.exists(a.table):
        raise SystemExit(f"{a.table} exists: never overwritten")
    H = np.asarray(EG.heights(), float); n = 40 if a.smoke else 240; ga = GlobalAtmosphere(); tw = drawn(ga, [lidar(2016, a.last_year, n, np.random.default_rng(43))]); c, y = balloons(a.last_year, 80 if a.smoke else 1000); x = S.draw(ga, c, 90000)
    print(f"  drawn: lidar {len(tw[0][0])}, balloons {len(c)} at {c.station.nunique()} stations ({time.time() - t0:.0f} s)", flush=True)
    x = {v: x[v][..., :LOW] for v in S.VARS}; y = {v: y[v][:, :LOW] for v in S.VARS}; h = H[:LOW]; lo = (h > 10) & (h < ZT)       # nothing at 1000 m or higher changes

    def wind(p):
        q = law(x, c.lat, h, p); return sum(float(np.mean(S.crps(q[v][..., lo], y[v][:, lo]))) for v in "uv"), q
    t_off, w_off = tower_scores(tw, H, OFF, True).mean(), wind(OFF)[0]; tries = []
    for p in [OFF] + [(d, b, w) for d in D0 for b in B for w in W if w]:
        s, q = wind(p); t = turn(q, y, c.lat, h); r = (float(tower_scores(tw, H, p, True).mean() / t_off - 1), s / w_off - 1); tries.append(dict(p=list(p), lidar=r[0], balloon=r[1], turning=t, cost=r[0] + r[1] + .05 * sum(min(abs(m - o), 1.) for m, o in t.values())))
    tries.sort(key=lambda q: q["cost"]); z = tries[0]; p, t = z["p"], z["turning"]; edge = [k for k, v, g in zip(("D0", "b", "w"), p, (D0, B, W)) if v in (g[0], g[-1])]; os.makedirs(os.path.dirname(os.path.abspath(a.table)), exist_ok=True)
    with open(a.table, "wb") as f:
        np.savez(f, law=np.array(p, float), last_year=a.last_year, smoke=a.smoke)
    S.finish(a.out, "mr.43 fit", p[2] > 0, f"D0 {p[0]:.0f} m, b {p[1]:.2f} /K, w {p[2]:.2f} of {len(tries)} tries: lidar speed {100 * z['lidar']:+.2f} %, balloon wind 0-1 km {100 * z['balloon']:+.2f} %, turning (members, balloons) north {t['NH'][0]:+.2f}, {t['NH'][1]:+.2f}, "
             f"south {t['SH'][0]:+.2f}, {t['SH'][1]:+.2f}; at the edge of its grid: {edge or 'none'}", {}, a.smoke, t0, law=p, table=a.table, tries=tries[:12])


def judge(a, t0):
    from tempest.output.global_atmosphere import GlobalAtmosphere
    S.years_ok(*a.years)
    with np.load(a.table) as z:
        p, last, sm = tuple(float(v) for v in z["law"]), int(z["last_year"]), bool(z["smoke"])
    if last >= a.years[0] or sm and not a.smoke:
        raise SystemExit(f"{a.table}: fitted to {last}{', a smoke table' if sm else ''}: cannot be judged on {a.years}")
    ga = GlobalAtmosphere(); n = 40 if a.smoke else 500; c, y, H = S.b5(.12 if a.smoke else 1., tuple(a.years)); st = c.station.to_numpy(str); rng = np.random.default_rng(44)
    tw = drawn(ga, [mast(m, *a.years, n, rng) for m in MASTS] + [lidar(*a.years, n, rng)]); x = S.draw(ga, c, 70000); q = law(x, c.lat, H, p); print(f"  drawn: towers {[(w[0].site[0], len(w[0])) for w in tw]}, balloons {len(c)} ({time.time() - t0:.0f} s)", flush=True)
    g, site = (np.concatenate([w[0][k].to_numpy(str) for w in tw]) for k in ("group", "site")); s0, s1, sL = tower_scores(tw, H, OFF, False), tower_scores(tw, H, p, True), tower_scores(tw, H, OFF, True); t = S.change(s0, s1, g); cells = {"tower speed 30-200 m": t}
    cells.update({f"tower speed 30-200 m, {k}": S.change(s0[site == k], s1[site == k], g[site == k]) for k in np.unique(site)}); more = {"tower speed, log fill alone": S.change(s0, sL, g), **fill_check(*a.years, 200 if a.smoke else 4000)}
    e0, e1 = S.cells(x, y, H), S.cells(q, y, H); bal = {f"balloon {k}": S.change(e0[k], e1[k], st) for k in e0}; cells.update(bal); b0, b1 = turn(x, y, c.lat, H), turn(q, y, c.lat, H)
    right = {h: bool(abs(o) < .02 or m * o > 0 and abs(m - o) <= .5 * abs(o)) for h, (m, o) in b1.items()}; keep = (H == 10) | (H >= ZT); same = np.array_equal(q["T"], x["T"]) and all(np.array_equal(q[v][..., keep], x[v][..., keep]) for v in "uv")
    bad = [k for k, v in bal.items() if v[0] > 1 and v[1] > 0]; part = dict(speed=bool(t[0] <= -2 and t[2] < 0), turning=all(right.values()), balloons=not bad, rest_same=bool(same))
    S.finish(a.out, "mr.43", all(part.values()), f"missed {[k for k, v in part.items() if not v] or 'nothing'}; tower speed 30-200 m {t[0]:+.2f} % ({t[1]:+.2f} .. {t[2]:+.2f}) (need -2); turning 0-1 km, before -> after against balloons: north {b0['NH'][0]:+.2f} -> {b1['NH'][0]:+.2f} against "
             f"{b1['NH'][1]:+.2f}, south {b0['SH'][0]:+.2f} -> {b1['SH'][0]:+.2f} against {b1['SH'][1]:+.2f}; balloon cells over 1 % worse: {bad or 'none'}", cells, a.smoke, t0, parts=part, law=list(p), turning=dict(before=b0, after=b1, right=right),
             diagnostic=more, towers={k: int((site == k).sum()) for k in np.unique(site)}, south_stations=int(c[c.lat < 0].station.nunique()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="do", required=True); p = sub.add_parser("fit"); p.add_argument("--last-year", type=int, default=2018)
    q = sub.add_parser("judge"); q.add_argument("--years", type=int, nargs=2, default=(2019, 2021))
    for w in (p, q):
        w.add_argument("--table", required=True); w.add_argument("--out", required=True); w.add_argument("--smoke", action="store_true")
    a = ap.parse_args(); (fit if a.do == "fit" else judge)(a, time.time())


if __name__ == "__main__":
    main()
