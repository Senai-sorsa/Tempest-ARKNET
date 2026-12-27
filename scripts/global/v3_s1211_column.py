"""mr.24 (s1.211): one 0-80 km call by C4 (api.set_column_recipe) against today's served column.
fit    table of real 19-34 km balloon columns up to --last-year (tempest.output.strat_columns), and which repairs held at unseen stations: the
       mr22_<repair>.json files in --loso-dir decide; a repair that failed is left out of the recipe.
judge  station-months of 2019-21, at least 200 km from the stations of the reorder bank; 100 members, both arms with the same random numbers.
Rule (V3_SPRINT_PLAN.md mr.24): SH-5 lower-upper likeness (16-19 and 17-20 km, the pairs across 18 km) within .1 of the balloons for u, v, T; T step at 18
and 76 km at most .5 K; spread kink at a join under 5 %; CRPS 16-36 km not over .5 % worse in any variable; hydrostatic error at most .1 % per 250 m; the same
call twice gives the same column; switching the recipe off gives the old column back to the bit.
14-17 km is printed only: both heights lie below the join, so this call cannot change it (known fault, too smooth in every belt).
Step: the mean T carried to the join by a line through 1 and 2 km above, less the same from below (an even bend cancels); at 18 km less the same number
of the balloons, averaged over station-months; at 76 km (no balloons, and the output is as fine as 250 m) points 250 and 500 m away, the largest of any station-month; its 1 and 2 km form is printed as
bend_76_K, a change of slope and not a step. Kink: spread at the join against the mean
of the spreads 1 km below and above, less the same number averaged at 2 and 3 km either side (a smooth bend of the spread is no kink).
--without PART: the recipe less one part (likeness, s1182v5, s1185, s1214). It explains the result and does not pick a winner; "vs full" cells show the part's own effect.
Limit: the 19-34 km net itself was trained on years to 2022; the table and its mapping are not.
  python scripts/global/v3_s1211_column.py fit --last-year 2018 --loso-dir data/kit/v3/q7 --table T.npz --out F.json [--smoke]
  python scripts/global/v3_s1211_column.py judge --years 2019 2021 --table T.npz [--without PART] --out F.json [--smoke]
"""
import argparse, json, os, time

import numpy as np
import pandas as pd

import v3_served as S

REPAIRS = ("s1231", "s1206", "s1214", "s1185"); PARTS = ("likeness", "s1182v5", "s1185", "s1214")
PAIRS = ((14, 17), (16, 19), (17, 20)); JOINS = ((18000., 0), (34000., 0), (76000., 1))       # height, 1 = above sea level


def loso(folder):
    """{repair: held at unseen stations}; a missing or unread file stops the fit"""
    kept, says = {}, {}
    for r in REPAIRS:
        p = os.path.join(folder, f"mr22_{r}.json")
        if not os.path.exists(p):
            raise SystemExit(f"{p} is missing: run mr.22 for {r} first")
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        if d.get("repair") != r or d.get("verdict") not in ("PASS", "FAIL", "SMOKE"):
            raise SystemExit(f"{p}: not a result of mr.22 for {r}")
        kept[r] = (d["would_be"] if d["verdict"] == "SMOKE" else d["verdict"]) == "PASS"; says[r] = d["why"]
        if d["smoke"]:
            says[r] = "SMOKE " + says[r]
    return kept, says


def fit(a, t0):
    import tempest_arknet.api as A
    from tempest.output import strat_columns as SC
    from tempest.output import strat_ext as SX
    from v3_s1185_heavy_tails_judge import qbo_hard
    S.years_ok(1991, a.last_year)
    if os.path.exists(a.table):
        raise SystemExit(f"{a.table} exists: never overwritten")
    kept, says = loso(a.loso_dir); smokes = [r for r in says if says[r].startswith("SMOKE")]
    if smokes and not a.smoke:
        raise SystemExit(f"{smokes}: smoke results cannot decide a real fit")
    net = SX.StratExt(A.STRAT_BUNDLE); tab = A._qbo_table(); rng = np.random.default_rng(24); R = {k: [] for k in ("lat", "doy", "state", "z", "st")}; per = 400; files = 0
    for st, la, lo, el, z in S.balloon_files(24):
        if a.smoke and files >= 200:
            break
        t = z["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970; k = yr <= a.last_year; files += 1
        if k.sum() < 200:
            continue
        H = z["heights"]; j = [int(np.flatnonzero(H == h)[0]) for h in (*SC.STATE_M, *SX.EXT_M)]; ns = len(SC.STATE_M)
        X = np.stack([z[v][k][:, j].astype(np.float32) for v in S.VARS], 1); X[X < -9000] = np.nan; X /= 10; t = t[k]; mo = t.astype("datetime64[M]").astype(int) % 12
        X[(np.abs(X[:, :2]) > 150).any((1, 2)) | (X[:, 2] < 150).any(1) | (X[:, 2] > 330).any(1)] = np.nan
        low = np.isfinite(X[:, :, :ns]).all((1, 2)); full = np.isfinite(X).all((1, 2)); g = np.full((12, 3, ns), np.nan)
        for m in range(12):
            q = low & (mo == m)
            if q.sum() >= 20:
                g[m] = X[q][:, :, :ns].mean(0)
        i = np.flatnonzero(full & np.isfinite(g[mo]).all((1, 2)))
        if not len(i):
            continue
        i = np.sort(rng.permutation(i)[:per]); tt = t[i].astype("datetime64[m]"); T3 = [ns - 3, ns - 2, ns - 1]; top = {v: X[i][:, n][:, T3].astype(float) for n, v in enumerate(S.VARS)}
        mu, sd = net.predict(SX.features(np.full(len(i), la), np.full(len(i), lo), tt, np.full(len(i), el), top, qbo_hard(tab, tt)))
        r = ((X[i][:, :, ns:] - X[i][:, :, ns - 1:ns]).reshape(len(i), -1) - mu) / sd; ok = (np.abs(r) < 12).all(1)      # as s1.185: beyond 12 spreads is a bad balloon
        for q, v in (("lat", np.full(len(i), la)), ("doy", (tt.astype("datetime64[D]") - tt.astype("datetime64[Y]")).astype(int) + 1.), ("state", X[i][:, :, :ns] - g[mo[i]]), ("z", r), ("st", np.full(len(i), files))):
            R[q].append(v[ok])
    R = {k: np.concatenate(v) for k, v in R.items()}; z = SC.normal(R["z"], R["lat"]); g = np.digitize(np.abs(R["lat"]), SC.BELTS); n = np.bincount(g, minlength=3); recipe = dict(kept=kept, why=says, last_year=a.last_year, smoke=a.smoke)
    os.makedirs(os.path.dirname(os.path.abspath(a.table)), exist_ok=True)
    with open(a.table, "wb") as f:
        np.savez_compressed(f, lat=R["lat"].astype(np.float32), doy=R["doy"].astype(np.float32), state=R["state"].astype(np.float32), z=z, recipe=json.dumps(recipe))
    # does likeness carry anything: link between a row's 19-20 km departure and the one its look-alikes have, against a random row of the pool
    B = SC.load(a.table); s = rng.choice(len(z), min(len(z), 300 if a.smoke else 1500), replace=False); lk = {}
    for tag, like in (("like", True), ("random", False)):
        got = []
        for i in s:
            k = SC.pool(B, R["lat"][i], R["doy"][i]); k = k[R["st"][k] != R["st"][i]]; q = B["state"][k].reshape(len(k), -1); sd = q.std(0); d = (((q - B["state"][i].ravel()) / sd) ** 2).sum(1)
            got.append(z[k[np.argsort(d)[:SC.NEAR]]].mean(0) if like else z[rng.choice(k, SC.NEAR)].mean(0))
        got = np.array(got); lk[tag] = {v: float(np.corrcoef(got[:, n * 14:n * 14 + 2].ravel(), z[s][:, n * 14:n * 14 + 2].ravel())[0, 1]) for n, v in enumerate(S.VARS)}
    good = bool((n >= SC.NEED).all() or a.smoke and len(z) >= SC.NEED); print(f"  repairs kept {kept}; look-alikes' 19-20 km link {lk}")
    S.finish(a.out, "mr.24 fit", good, f"{len(z)} complete columns up to {a.last_year} at {len(np.unique(R['st']))} stations, by |lat| belt {n.tolist()} (each at least {SC.NEED}); repairs left out: {[r for r in kept if not kept[r]] or 'none'}",
             {}, a.smoke, t0, table=a.table, kept=kept, lookalike_link=lk)


def months(y0, y1, k, seed=2411):
    """k station-months per |lat| belt, one hour of day each, >= 12 balloons -> dicts with u, v, T (n, heights)"""
    c = pd.read_csv(__import__("rebuild_bench").case_files("b5")[0]).drop_duplicates("station"); rng = np.random.default_rng(seed); out = {b: [] for b in range(3)}
    for st, la, lo, el, z in S.balloon_files(seed):
        b = min(int(abs(la) // 30), 2)
        if len(out[b]) >= k:
            if all(len(v) >= k for v in out.values()):
                break
            continue
        if not S.far(c.lat.to_numpy(), c.lon.to_numpy(), la, lo).all():
            continue
        t = z["time"]; mt = t.astype("datetime64[M]"); u = np.unique(mt[(mt >= np.datetime64(f"{y0}-01")) & (mt <= np.datetime64(f"{y1}-12"))]); got = 0
        for m in rng.permutation(u):
            q = np.flatnonzero(mt == m); h = t[q].astype("datetime64[h]").astype(int) % 24; hh = int(np.bincount(h).argmax()); q = q[h == hh]
            if len(q) < 12:
                continue
            X = {v: np.where(z[v][q] < -9000, np.nan, z[v][q] / 10.) for v in S.VARS}; H = z["heights"].astype(float)
            if np.isfinite(X["T"][:, H == 20000]).sum() < 12:
                continue
            out[b].append(dict(st=st, lat=la, lon=lo, elev=el, when=f"{m}-15 {hh:02d}:00", H=H, **X)); got += 1
            if got == 2 or len(out[b]) >= k:
                break
    return [s for v in out.values() for s in v]


jump = lambda b2, b1, a1, a2: (2 * a1 - a2) - (2 * b1 - b2)      # T at the join from above less from below, near points and points twice as far


def judge(a, t0):
    import tempest_arknet.api as A
    from v3_mr06_column import residual
    S.years_ok(*a.years)
    from tempest.output import strat_columns as SC
    B = SC.load(a.table)["recipe"]
    if B["last_year"] >= a.years[0] or B["smoke"] and not a.smoke:
        raise SystemExit(f"{a.table}: fitted to {B['last_year']}{', a smoke table' if B['smoke'] else ''}: cannot be judged on {a.years}")
    if a.without in ("s1185", "s1214") and not B["kept"][a.without]:
        return S.finish(a.out, "mr.24", False, f"{a.without} failed mr.22, so the recipe is already without it: nothing to take out", {}, a.smoke, t0, without=a.without, skipped=True)
    arms = {"served": None, "full": ()}
    if a.without:
        arms["part out"] = (a.without,)
    M_ = months(*a.years, 3 if a.smoke else 40); K = {n: [] for n in arms}; same = off = True; new = list(arms)[-1]
    for i, s in enumerate(M_):
        above = None
        for n, w in arms.items():
            if w is not None:
                A.set_column_recipe(a.table, w)
            try:
                f = lambda: A.monte_carlo(A.LaunchSite("x", s["lat"], s["lon"], s["elev"]), s["when"], "UTC", n=100, seed=2400 + i, top_m=80000., step_m=250., obs=False)
                mc = f(); X = {q: np.asarray(mc.values(c), float) for q, c in (("u", "u"), ("v", "v"), ("T", "temp"), ("p", "p"))}; zz = mc.mean["alt_m"].to_numpy(float)
                if i < 2 and w is not None:
                    again = f(); same &= all(np.array_equal(X[q], np.asarray(again.values(c), float)) for q, c in (("u", "u"), ("v", "v"), ("T", "temp"), ("p", "p")))
            finally:
                A.set_column_recipe(None)
            if i < 2 and w is not None:
                old = f(); off &= all(np.array_equal(K["served"][i]["raw"][q], np.asarray(old.values(c), float)) for q, c in (("u", "u"), ("v", "v"), ("T", "temp"), ("p", "p")))
            above = zz - s["elev"]; at = lambda v, h: np.stack([np.interp(h, above, r) for r in X[v]]); r = dict(raw=X if i < 2 else None)
            r["hyd"] = residual(zz, dict(temp=X["T"], p=X["p"]), s["elev"] + 18000.)
            r["link"] = {(v, p): tuple(q - np.nanmean(q) for q in (at(v, 1000. * p[0]), at(v, 1000. * p[1]))) for v in S.VARS for p in PAIRS}; r["step"], r["sd"] = {}, {}
            for h, msl in JOINS:
                h_ = h - (s["elev"] if msl else 0); r["step"][h] = jump(*(at("T", h_ + d).mean() for d in ((-500., -250., 250., 500.) if msl else (-2000., -1000., 1000., 2000.)))); r["bend"] = jump(*(at("T", h_ + d).mean() for d in (-2000., -1000., 1000., 2000.)))
                r["sd"][h] = {v: [at(v, min(h_ + d, above[-1])).var() for d in np.arange(-4000., 4001., 1000.)] for v in S.VARS}
            r["crps"] = {}
            hh = [h for h in s["H"] if 16000 <= h <= 36000]; j = [int(np.flatnonzero(s["H"] == h)[0]) for h in hh]
            for v in S.VARS:
                y = s[v][:, j]; x = np.stack([at(v, h) for h in hh], 1); r["crps"][v] = float(np.nanmean(S.crps(np.repeat(x[None], len(y), 0), y)))
            K[n].append(r)
        if i % 20 == 19:
            print(f"  {i + 1} of {len(M_)} station-months ({time.time() - t0:.0f} s)", flush=True)
    st = np.array([s["st"] for s in M_]); cor = lambda x, y: float((x * y).mean() / np.sqrt((x * x).mean() * (y * y).mean())); obs, res = {}, {}
    for v in S.VARS:
        for p in PAIRS:
            q = [s[v][:, [int(np.argmin(np.abs(s["H"] - 1000 * h))) for h in p]] for s in M_]; q = [w[np.isfinite(w).all(1)] for w in q]; q = np.concatenate([w - w.mean(0) for w in q if len(w) >= 8]); obs[f"{v} {p[0]}-{p[1]} km"] = cor(q[:, 0], q[:, 1])
    real = []
    for s in M_:
        q = np.stack([s["T"][:, int(np.argmin(np.abs(s["H"] - h)))] for h in (16000, 17000, 19000, 20000)], 1); q = q[np.isfinite(q).all(1)]; real.append(jump(*q.mean(0)) if len(q) >= 8 else np.nan)
    for n, r in K.items():
        link = {f"{v} {p[0]}-{p[1]} km": cor(*(np.concatenate([q["link"][v, p][e] for q in r]) for e in (0, 1))) for v in S.VARS for p in PAIRS}; kink = {}
        for h, _ in JOINS:
            for v in S.VARS:
                s = np.sqrt(np.mean([q["sd"][h][v] for q in r], 0)); f = lambda m: 100 * (s[m] / ((s[m - 1] + s[m + 1]) / 2) - 1); near = [f(m) for m in (1, 2, 6, 7) if h < 76000 or m < 7]; kink[f"{v} {h / 1000:.0f} km"] = float(f(4) - np.mean(near))
        res[n] = dict(link=link, link_gap={k: link[k] - obs[k] for k in link}, kink=kink, step_K={"18 km": float(abs(np.nanmean([q["step"][18000.] - w for q, w in zip(r, real)]))), "76 km": float(max(abs(q["step"][76000.]) for q in r))}, step_raw={f"{h / 1000:.0f} km": [float(q["step"][h]) for q in r] for h, _ in JOINS}, bend_76_K=[float(q["bend"]) for q in r], hydrostatic=max(q["hyd"] for q in r), crps={v: float(np.mean([q["crps"][v] for q in r])) for v in S.VARS})
        print(f"  {n:8s} largest likeness gap {max(map(abs, res[n]['link_gap'].values())):.3f}, kink {max(map(abs, kink.values())):.1f} %, step {res[n]['step_K']}, hydrostatic {res[n]['hydrostatic']:.1e}", flush=True)
    g = lambda p, q: {v: S.change(np.array([r["crps"][v] for r in K[p]]), np.array([r["crps"][v] for r in K[q]]), st) for v in S.VARS}
    cells = {f"crps {v} 16-36 km": q for v, q in g("served", new).items()}; worst = max(cells, key=lambda k: cells[k][0]); R = res[new]
    if a.without:
        cells.update({f"vs full, crps {v} 16-36 km": q for v, q in g("full", new).items()})
    top = lambda d: max(d, key=lambda k: abs(d[k])); lg, kk = top({k: v for k, v in R["link_gap"].items() if " 14-" not in k}), top(R["kink"])
    part = dict(likeness=abs(R["link_gap"][lg]) <= .1, step=max(R["step_K"]["18 km"], R["step_K"]["76 km"]) <= .5, kink=abs(R["kink"][kk]) < 5, crps=cells[worst][0] <= .5, hydrostatic=R["hydrostatic"] <= 1e-3, same_twice=bool(same), off_same=bool(off))
    S.finish(a.out, "mr.24", all(part.values()), f"{'recipe without ' + a.without if a.without else 'recipe'}: missed {[k for k, v in part.items() if not v] or 'nothing'}; likeness gap {lg} {R['link_gap'][lg]:+.2f} (limit .1), step {R['step_K']['18 km']:.2f} / {R['step_K']['76 km']:.2f} K "
             f"(limit .5), kink {kk} {R['kink'][kk]:+.1f} % (limit 5), {worst} {cells[worst][0]:+.2f} % (limit .5), hydrostatic {R['hydrostatic']:.1e} (limit 1e-3)", cells, a.smoke, t0, parts=part, balloons_link=obs, arms=res, without=a.without, kept=B["kept"],
             station_months=len(M_), stations=len(set(st)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="do", required=True)
    p = sub.add_parser("fit"); p.add_argument("--last-year", type=int, default=2018); p.add_argument("--loso-dir", required=True)
    q = sub.add_parser("judge"); q.add_argument("--years", type=int, nargs=2, default=(2019, 2021)); q.add_argument("--without", choices=PARTS)
    for w in (p, q):
        w.add_argument("--table", required=True); w.add_argument("--out", required=True); w.add_argument("--smoke", action="store_true")
    a = ap.parse_args(); (fit if a.do == "fit" else judge)(a, time.time())


if __name__ == "__main__":
    main()
