"""The upper network (34-76 km) carries the same calendar-month table twice (input departure and the state it relaxes to). Repair without
refit: slide = that table replaced by a line between mid-months; keep = same, nodes keep each month's average; two = average of two runs
of the network, one with each neighbouring month's table, weighted by the date (no input outside its habits beyond half a month).
Wind arms put the same choice in the wind layer too (b2_month_slide.py).
RULE, before the run (winner = lowest T CRPS near month ends on SABER 2016-21, then judged elsewhere): steps over a month end at most a
tenth of hard for T and u, 40-64 km; T CRPS 36-70 km on SABER, MLS and lidar 2019-21 and 2022-23 not worse by over .3 % (upper CI) and,
within 5 days of a month end, below hard with CI below 0 on SABER and MLS; rocket u MAE 40-64 km below hard, CI below 0."""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.abspath("docs/ideas/upper_levels_2026-12-22/scripts_upper_34_80"), "."]
import numpy as np
import common as cm
import b2_month_slide as b2
from tempest.output import upper_f1a as uf

B = uf.load(); plain = uf._clim_cols; CLIM = B["clim"].astype(float); LC = .5 * (uf.LAT_E[1:] + uf.LAT_E[:-1])


def run(d, arm):
    """-> mu, sd (n, 3, 21). d['doy'] 0-based, d['hour'] UTC."""
    d = dict(d, month=np.asarray(d["month"]).astype(int), hour=np.asarray(d["hour"], float)); n = len(d["lat"])
    out = []
    for i in range(0, n, 4000):
        q = {k: (v[i:i + 4000] if np.ndim(v) and len(v) == n else v) for k, v in d.items() if k in ("X", "lat", "lon", "month", "doy", "hour")}
        w = b2.weights(np.floor(q["doy"].astype(float)) + q["hour"] / 24, arm == "keep")
        if arm == "hard": out.append(uf.predict(B, q)[1:]); continue
        if arm == "two":
            mu = sd = 0
            top = np.argsort(-w, 1)[:, :2]
            for k in (0, 1):
                a = np.take_along_axis(w, top[:, [k]], 1)[:, :, None]; _, m, s = uf.predict(B, dict(q, month=top[:, k])); mu = mu + a * m; sd = sd + a * s
            out.append((mu, sd)); continue
        def slid(C, lat, month):
            j = np.clip(np.searchsorted(LC, lat) - 1, 0, len(LC) - 2); f = np.clip((lat - LC[j]) / (LC[j + 1] - LC[j]), 0, 1)
            r = 0
            for k in range(12): r = r + w[:, k, None, None] * ((1 - f)[:, None, None] * CLIM[k][j] + f[:, None, None] * CLIM[k][j + 1])
            return r
        uf._clim_cols = slid
        try: out.append(uf.predict(B, q)[1:])
        finally: uf._clim_cols = plain
    return [np.concatenate(x) for x in zip(*out)]


ARMS = ("hard", "slide", "keep", "two")
if __name__ == "__main__":
    z = cm.ZO / 1e3; g = (z >= 36) & (z <= 70)
    for kind in ("saber", "mls", "lidar"):
        for y0, y1 in ((2016, 2018), (2019, 2021), (2022, 2023)):
            try: d = cm.load(kind, y0, y1)
            except Exception as e: print(kind, y0, "none", type(e).__name__); continue
            if len(d["lat"]) > 60000: s = np.random.default_rng(0).permutation(len(d["lat"]))[:60000]; d = {k: v[s] for k, v in d.items()}
            t = d["doy"].astype(float) + d["hour"].astype(float) / 24; dist = np.abs(t[:, None] - np.r_[b2.start, 365.25]).min(1)
            c = {}
            for a in ARMS:
                m, s = run(d, a); c[a] = cm.crps_g(d["y"], m[:, 0], s[:, 0])[:, g]
            for nm, sel in (("all", dist >= 0), ("ends", dist < 5)):
                f = lambda x: np.where(sel, np.nanmean(x, 1), np.nan)
                print(f"{kind:5s} {y0}-{y1} {nm:4s} n {sel.sum():6d} T CRPS hard {np.nanmean(f(c['hard'])):.3f} | " + " | ".join(f"{a} " + "{:.2f} % [{:.2f},{:.2f}]".format(*cm.boot_ratio(f(c[a]), f(c["hard"]), d["day"])) for a in ARMS[1:]), flush=True)
    V = b2.V; doy = V["doy"] + V["hour"] / 24; dd = {k: V[k] for k in ("lat", "lon", "month", "year", "doy", "hour")}; n = b2.n
    X = np.zeros((n, 5, uf.Z.size)); X[:, :, :9] = V["X"]; X[:, 4] = V["X"][:, 4, :1]; zg = uf.geometric(cm.ZO) / 1e3; gw = (zg >= 40) & (zg <= 64)
    wt = lambda a, d, m: np.eye(12)[m] if a == "hard" else b2.weights(d, a == "keep")
    dist = np.abs(doy[:, None] - np.r_[b2.start, 365.25]).min(1); blk = np.array([f"{a}{b}" for a, b in zip(V["st"], V["month"])]); e = {}
    for a in ARMS: e[a] = np.abs(.5 * run(dict(dd, X=X), a)[0][:, 1] + .5 * b2.layer(dd, "u", X[:, 1, 8], wt(a, doy, V["month"].astype(int))) - V["Y"][:, 0])[:, gw]
    for nm, sel in (("all", dist >= 0), ("ends", dist < 5)):
        f = lambda x: np.where(sel, np.nanmean(x, 1), np.nan)
        print(f"rockets u MAE 40-64 {nm:4s} hard {np.nanmean(f(e['hard'])):.2f} | " + " | ".join(f"{a} " + "{:.2f} % [{:.2f},{:.2f}]".format(*cm.boot_ratio(f(e[a]), f(e["hard"]), blk)) for a in ARMS[1:]))
    rng = np.random.default_rng(0); s = rng.permutation(n)[:3000]; mb = rng.integers(0, 12, 3000); ds = {k: v[s] for k, v in dd.items()}
    for a in ARMS:
        r = {}
        for q, off in (("b", -.02), ("a", .02)):
            d = (b2.start[mb] + off) % 365.25; m = (mb if off > 0 else (mb - 1) % 12); ee = dict(ds, month=m, doy=np.floor(d), hour=(d % 1) * 24)
            mu, sd = run(dict(ee, X=X[s]), a); r[q] = (mu[:, 0], .5 * mu[:, 1] + .5 * b2.layer(ee, "u", X[s, 1, 8], wt(a, d, m)), sd[:, 0])
        print(f"step over a month end, {a:5s}", *(f"{l} {np.sqrt(((r['a'][i] - r['b'][i]) ** 2).mean(0))[::3].round(2)}" for i, l in enumerate(("T", "served u", "T sd"))))
