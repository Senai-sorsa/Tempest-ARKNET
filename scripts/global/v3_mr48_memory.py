"""mr.48 (C5): stateless memory in time and space (tempest.output.keyed_memory), one time and one length scale per height pattern.

fit: complete balloons to 2018 of all unlocked stations on fixed blocks of three days: departures from the station's own month mean, height
  patterns per |lat| belt, sizes per station, whitened with the belt's pattern-to-pattern matrix; then per pattern the time scale from the
  likeness 12, 24, 48 h apart (24 h counts three times) and the length scale from station pairs 100-2500 km apart (100-300 km counts three
  times). The latent form's two scales: the pair of a small grid whose member differences are nearest the balloons' (pairs of 2014-18).
judge (rule of the plan row), balloons of 2019-21, day pairs (24 h) and station pairs 100-300 km apart:
  (1) any order of calls and any number of members gives the same members;
  (2) size of the difference between two days and between two places (rms over members and cases, wind and T, four height bands) / the balloons': .90-1.10;
  (3) landing 5 km not worse (range above 0): its difference between days and places against the corridor tool as served, and in the single column
      against the column's own members;
  (4) single-column CRPS (u, v, T, four bands) within .2 % of the column's own members.
  Printed only: the other eight change quantities against the tool, and the tool's own sizes.
usage: v3_mr48_memory.py fit --last-year 2018 --table T.npz --out O.json | judge --form latent|corridor --years 2019 2021 --table T.npz --out O.json [--cases 300] [--smoke]
"""
import argparse, os, sys, time

sys.path[:0] = [".", "scripts/global"]
import numpy as np

import v3_served as S
from tempest.output import keyed_memory as K

BELTS = (0., 20., 50.); LAGS = (12, 24, 48); KMS = ((100, 300), (300, 600), (600, 1200), (1200, 2500)); N = 100


def heights():
    import earthgram_global as EG
    return np.asarray(EG.heights(), float)


def balloons(y0, y1, hours=None, cap=None, means=False):
    """[(station, lat, lon, elev, hours, x (n, 3, 44)[, month means (12, 3, 44)])] of complete columns"""
    H = heights(); D = []
    for s, la, lo, el, z in S.balloon_files(48):
        tm = z["time"].astype("M8[h]"); y = tm.astype("M8[Y]").astype(int) + 1970; q = tm.astype(int); k = (y >= y0) & (y <= y1); w = k if hours is None else k & np.isin(q, hours)
        if w.sum() < 20:
            continue
        ih = [int(np.argmin(abs(z["heights"] - h))) for h in H]; use = k if means else w
        x = np.stack([z[v][use][:, ih] for v in K.V], 1).astype(np.float32); ok = (x > -9000).all((1, 2)); x = x[ok] / 10; q = q[use][ok]
        if len(x) < 20:
            continue
        if x[:, 2].mean() < 100:
            x[:, 2] += 273.15
        r = [s, la, lo, el]
        if means:
            mo = q.astype("M8[h]").astype("M8[M]").astype(int) % 12; c = np.bincount(mo, minlength=12); mm = np.full((12, 3, 44), np.nan, np.float32)
            for m in np.where(c >= 10)[0]:
                mm[m] = x[mo == m].mean(0)
            i = np.isin(q, hours) & (c[mo] >= 10); q, x, mo = q[i], x[i], mo[i]; x = x - mm[mo]
            if len(x) < 20:
                continue
        _, u = np.unique(q, return_index=True); D.append((*r, q[u], x[u]))
        if cap and len(D) >= cap:
            break
    return D


def km_table(D):
    la, lo = np.radians([d[1] for d in D]), np.radians([d[2] for d in D]); hv = np.sin((la[:, None] - la) / 2) ** 2 + np.cos(la[:, None]) * np.cos(la) * np.sin((lo[:, None] - lo) / 2) ** 2
    return 2 * K.KM * np.arcsin(np.sqrt(np.clip(hv, 0, 1)))


def day_pairs(D, n, rng, lag=24, per=6):
    out = []
    for d in D:
        i, j = np.intersect1d(d[4], d[4] - lag, return_indices=True)[1:]
        for a in rng.permutation(len(i))[:per]:
            t = int(d[4][i[a]]); out.append((d[0], (d[1], d[2], d[3]), (d[1], d[2], d[3]), t, t + lag, d[5][i[a]], d[5][j[a]]))
    return [out[i] for i in rng.permutation(len(out))[:n]]


def place_pairs(D, n, rng, per=3):
    out = []; km = np.triu(km_table(D), 1); I, J = np.where((km >= 100) & (km < 300))
    for q in rng.permutation(len(I)):
        a, b = D[I[q]], D[J[q]]; c, i, j = np.intersect1d(a[4], b[4], return_indices=True)
        for w in rng.permutation(len(c))[:per]:
            out.append((f"{a[0]}-{b[0]}", a[1:4], b[1:4], int(c[w]), int(c[w]), a[5][i[w]], b[5][j[w]]))
        if len(out) >= n:
            break
    return out[:n]


when = lambda h: str(np.datetime64(int(h), "h"))[:13] + ":00"


def column(ga, p, h, seed, noise=None):
    from tempest.scoring.score import physical_names
    nm = physical_names(); col = [[nm.index(f"{v}_{int(z)}") for z in heights()] for v in K.V]
    x, _ = ga.sample(p[0], p[1], when(h), N, seed=seed, elevation=float(p[2]), noise=noise); return x[:, np.array(col)].astype(float)


def sizes(d, H):
    """d (..., 3, 44) differences -> mean square per case {cell: value}"""
    out = {}
    for b, (lo, hi) in S.BANDS.items():
        k = (H >= lo) & (H <= hi); out[f"wind {b}"], out[f"T {b}"] = float((d[..., :2, :][..., k] ** 2).mean() * 2), float((d[..., 2, :][..., k] ** 2).mean())
    return out


def fit(a, t0):
    if a.last_year > 2018:
        raise SystemExit("--last-year: the fit reads balloons up to 2018 only")
    H = heights(); rng = np.random.default_rng(48); d0 = int(np.datetime64("2009-01-01", "h").astype(int)); nd = 365 * (a.last_year - 2008) - 5
    hrs = np.concatenate([d0 + 24 * b + np.arange(0, 72, 6) for b in np.sort(rng.permutation(nd // 3)[:60 if a.smoke else 200]) * 3])
    D = balloons(2009, a.last_year, hrs, 150 if a.smoke else None, means=True); wt = np.sqrt(np.gradient(H) * np.exp(-H / 14400)); wt = wt / wt.max()
    bl = np.clip(np.searchsorted(BELTS, np.abs([d[1] for d in D]), "right") - 1, 0, 2); print(f"  {len(D)} stations {np.bincount(bl, minlength=3)}, {sum(len(d[4]) for d in D)} balloons, {time.time() - t0:.0f} s", flush=True)
    E, C, sh, Lk = np.zeros((3, 3, 44, 44)), np.zeros((3, 132, 132)), np.zeros((3, 3, 44)), np.zeros((3, 3, 44)); Z = [None] * len(D); why, info = [], {}
    sg_ = np.geomspace(3, 240, 45); Lg = np.geomspace(50, 5000, 60); rt = np.array([[np.mean([K.likeness_time(l, s, h) for h in (0., 12.)]) for l in LAGS] for s in sg_]); km = km_table(D)
    for b in range(3):
        ii = np.where(bl == b)[0]
        if len(ii) < 5:
            raise SystemExit(f"belt {b}: only {len(ii)} stations")
        x = np.concatenate([D[i][5] for i in ii]) * wt
        for v in range(3):
            E[b, v] = np.linalg.eigh(x[:, v].T.astype(float) @ x[:, v])[1][:, ::-1].T
        A = []
        for i in ii:
            q = np.einsum("nvh,vkh->nvk", D[i][5] * wt, E[b]).reshape(-1, 132); A.append(q / np.maximum(q.std(0), 1e-9))
        q = np.concatenate(A); R = np.corrcoef(q.T); R = .98 * R + .02 * np.eye(132); ev, U = np.linalg.eigh(R); C[b] = (U * np.sqrt(ev)) @ U.T; inv = (U / np.sqrt(ev)) @ U.T
        for i, q in zip(ii, A):
            z = q @ inv; Z[i] = (z / np.maximum(z.std(0), 1e-9)).astype(np.float32)
        r = np.zeros((len(LAGS), 132)); n = np.zeros(len(LAGS))
        for i in ii:
            for l, lag in enumerate(LAGS):
                _, p, q = np.intersect1d(D[i][4], D[i][4] - lag, return_indices=True); r[l] += (Z[i][p] * Z[i][q]).sum(0); n[l] += len(p)
        r = r / np.maximum(n, 1)[:, None]; w = np.array([1., 3., 1.]) * (n > 50)
        sh[b] = sg_[((rt[:, :, None] - r[None]) ** 2 * w[None, :, None]).sum(1).argmin(0)].reshape(3, 44)
        g, m, law = np.zeros((4, 132)), np.zeros(4), np.zeros((4, len(Lg)))
        for f, (lo, hi) in enumerate(KMS):
            I, J = np.where((np.triu(km, 1)[np.ix_(ii, ii)] >= lo) & (np.triu(km, 1)[np.ix_(ii, ii)] < hi))
            for u in rng.permutation(len(I))[:200 if a.smoke else 1500]:
                i, j = ii[I[u]], ii[J[u]]; c, p, q = np.intersect1d(D[i][4], D[j][4], return_indices=True)
                g[f] += (Z[i][p] * Z[j][q]).sum(0); m[f] += len(c); law[f] += len(c) * np.exp(-km[i, j] / Lg)
        g, law = g / np.maximum(m, 1)[:, None], law / np.maximum(m, 1)[:, None]; w = np.array([3., 2., 1., 1.]) * (m > 50)
        Lk[b] = Lg[((law[:, :, None] - g[:, None]) ** 2 * w[:, None, None]).sum(0).argmin(0)].reshape(3, 44)
        info[f"belt {b}"] = dict(stations=len(ii), day_pairs=int(n[1]), near_pairs=int(m[0]), r24=r[1].reshape(3, 44)[:, [0, 3, 8, 15]].round(3).tolist(), hours=sh[b][:, [0, 3, 8, 15]].round(1).tolist(), km=Lk[b][:, [0, 3, 8, 15]].round(0).tolist())
        print(f"  belt {b}: {len(ii)} stations, day pairs {int(n[1])}, 100-300 km pairs {int(m[0])}; hours of patterns 1 4 9 16 (u) {sh[b][0, [0, 3, 8, 15]].round(0)}, km {Lk[b][0, [0, 3, 8, 15]].round(0)}, {time.time() - t0:.0f} s", flush=True)
        if min(n[1], m[0]) < 50:
            why.append(f"belt {b}: fewer than 50 pairs one day or 100-300 km apart")
    M = dict(E=E, wt=wt, belts=np.array(BELTS), C=C, s_h=sh, L_km=Lk)
    from tempest.output.global_atmosphere import GlobalAtmosphere
    ga = GlobalAtmosphere(); nc = 4 if a.smoke else 60; raw = balloons(2014, a.last_year, hrs, 60 if a.smoke else None); best = {}
    for name, prs, grid in (("hours", day_pairs(raw, nc, rng), (12., 24., 48., 72.) if not a.smoke else (12., 48.)), ("km", place_pairs(raw, nc, rng), (300., 600., 1000., 1600.) if not a.smoke else (300., 1000.))):
        if len(prs) < 3:
            why.append(f"latent form, {name}: only {len(prs)} pairs"); best[name] = grid[1]; continue
        t = [sizes(p[6].astype(float) - p[5], H) for p in prs]; g = []
        for s in grid:
            sc = (s, 1000.) if name == "hours" else (24., s); e = []
            for i, p in enumerate(prs):
                x, y = (column(ga, q, h, i, K.latent(M, ga, i, when(h), q[0], q[1], N, sc)) for q, h in ((p[1], p[3]), (p[2], p[4]))); e.append(sizes(y - x, H))
            g.append(float(np.mean([np.log(np.mean([c[k] for c in e]) / np.mean([c[k] for c in t])) / 2 for k in e[0]])))
        o = np.argsort(grid); best[name] = float(np.exp(np.interp(0., np.array(g)[::-1], np.log(np.array(grid))[::-1]))) if g[0] > g[-1] else float(grid[int(np.argmin(np.abs(g)))])
        info[f"latent {name}"] = dict(grid=list(grid), log_size_ratio=g, chosen=best[name], pairs=len(prs)); print(f"  latent {name}: log size ratio {np.round(g, 3)} on {grid} -> {best[name]:.0f}, {time.time() - t0:.0f} s", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.table)), exist_ok=True)
    if os.path.exists(a.table):
        raise SystemExit(f"{a.table} exists: never overwritten")
    np.savez(a.table, **M, latent=np.array([best["hours"], best["km"]]), last_year=a.last_year, smoke=a.smoke)
    S.finish(a.out, "mr.48 fit", not why, why, {}, a.smoke, t0, laws=info, stations=len(D), last_year=a.last_year, table=a.table)


def judge(a, t0):
    import v3_s1198_window_memory_judge as J8
    import v3_s1199_corridor_pattern_judge as J9
    from tempest.output.global_atmosphere import GlobalAtmosphere
    S.years_ok(*a.years); M = K.load(a.table)
    if int(M["last_year"]) >= a.years[0] or (bool(M["smoke"]) and not a.smoke):
        raise SystemExit(f"{a.table}: fitted to {int(M['last_year'])} (smoke {bool(M['smoke'])}), not usable for a judge on {a.years}")
    H = heights(); rng = np.random.default_rng(148); ga = GlobalAtmosphere(); nc = 8 if a.smoke else a.cases
    h0, h1 = (int(np.datetime64(f"{y}-01-01", "h").astype(int)) for y in (a.years[0], a.years[1] + 1)); D = balloons(*a.years, np.arange(h0, h1, 6), 80 if a.smoke else None)
    sets = {"24 h": day_pairs(D, nc, rng), "100-300 km": place_pairs(D, nc, rng)}; why, cells, shown = [], {}, {}

    def on(p, h, seed, own):
        if a.form == "corridor":
            return np.take_along_axis(own, K.deal(M, own, seed, when(h), p[0], p[1]), 0)
        return column(ga, p, h, seed, K.latent(M, ga, seed, when(h), p[0], p[1], N))
    one = {"own": {}, "on": {}}; g1 = []; add = lambda d, k, v: d.setdefault(k, []).append(v); w5 = (np.gradient(H) / J8.w8)[J8.k5]
    for name, prs in sets.items():
        z2 = {"tool": [], "on": [], "balloon": []}; q9 = {"tool": {}, "on": {}}; g = []
        for i, (s, p0, p1, a0, a1, y0, y1) in enumerate(prs):
            try:
                tool = J8.window(p0[0], p0[1], p0[2], when(a0), [0, 24], False, N)[0] if name == "24 h" else (lambda z: np.stack([z[..., :44], z[..., 44:]]))(J9.track(p0, p1, when(a0), False, 0, N)[0])
            except Exception as e:
                print(f"  skip {s}: {type(e).__name__} {str(e)[:90]}", flush=True); continue
            own = [column(ga, p, h, i) for p, h in ((p0, a0), (p1, a1))]; x = [on(p, h, i, o) for (p, h), o in zip(((p0, a0), (p1, a1)), own)]
            if not (np.isfinite(tool).all() and np.isfinite(x).all()):
                print(f"  skip {s}: not finite"); continue
            g.append(s); T = J8.chg(y0[None].astype(float), y1[None].astype(float)); z2["balloon"].append(sizes(y1.astype(float) - y0, H))
            for arm, (e, f) in (("tool", tool), ("on", x)):
                z2[arm].append(sizes(f - e, H)); G = J8.chg(e, f)
                for k in G:
                    add(q9[arm], k, J8.crps(G[k], T[k][0]).mean())
            for arm, xx in (("own", own), ("on", x)):
                for e, y in zip(xx, (y0, y1)):
                    for k, v in S.cells({v: e[None, :, j] for j, v in enumerate(K.V)}, {v: y[None, j].astype(float) for j, v in enumerate(K.V)}, H).items():
                        add(one[arm], k, float(v[0]))
                    add(one[arm], "landing 5 km", float(J8.crps((e[:, :2, J8.k5] * w5).sum(2), (y[:2, J8.k5].astype(float) * w5).sum(1)).mean()))
            g1 += [s, s]
        if len(g) < 3:
            raise SystemExit(f"{name}: only {len(g)} usable pairs")
        us, iv = np.unique(g, return_inverse=True); bo = np.random.default_rng(3).multinomial(len(us), np.ones(len(us)) / len(us), 1000)
        for k in z2["on"][0]:
            f = lambda arm: np.bincount(iv, [c[k] for c in z2[arm]]); r = {arm: [float(np.sqrt(f(arm).sum() / f("balloon").sum())), *map(float, np.percentile(np.sqrt((bo @ f(arm)) / (bo @ f("balloon"))), [2.5, 97.5]))] for arm in ("on", "tool")}
            cells[f"size ratio {name} {k}"] = r["on"]; shown[f"tool size ratio {name} {k}"] = r["tool"]
            if not .9 <= r["on"][0] <= 1.1:
                why.append(f"{name} {k}: difference size {r['on'][0]:.2f} x the balloons'")
        for k in q9["on"]:
            c = S.change(q9["tool"][k], q9["on"][k], g); (cells if k == J8.LAND5 else shown)[f"{name} {k} against the tool"] = c
            if k == J8.LAND5 and c[1] > 0:
                why.append(f"{name}: landing 5 km worse than the tool ({c[0]:+.1f} %)")
        print(f"  {name}: {len(g)} pairs, {len(us)} places; size ratios " + ", ".join(f"{k} {cells[f'size ratio {name} {k}'][0]:.2f} (tool {shown[f'tool size ratio {name} {k}'][0]:.2f})" for k in z2["on"][0])
              + f"; landing 5 km {cells[f'{name} {J8.LAND5} against the tool'][0]:+.1f} %, {time.time() - t0:.0f} s", flush=True)
    for k in one["on"]:
        c = S.change(one["own"][k], one["on"][k], g1); cells[f"one column {k}"] = c
        if k == "landing 5 km" and c[1] > 0:
            why.append(f"one column: landing 5 km worse ({c[0]:+.2f} %)")
        if k[0] in "uvT" and abs(c[0]) > .2:
            why.append(f"one column {k}: {c[0]:+.2f} %, limit .2")
    print("  one column: " + ", ".join(f"{k} {cells[f'one column {k}'][0]:+.2f}" for k in one["on"]), flush=True)
    p = [(c[1], c[3]) for c in sets["24 h"][:2] + sets["100-300 km"][:2]]; own = [column(ga, q, h, 9) for q, h in p]; f = [on(q, h, 9, o) for (q, h), o in zip(p, own)]; b = [on(q, h, 9, o) for (q, h), o in list(zip(p, own))[::-1]][::-1]
    q, h = p[0]; k = K.patterns(M, 9, when(h), q[0], q[1], 150); same = all(np.array_equal(u, v) for u, v in zip(f, b)) and np.array_equal(k[:40], K.patterns(M, 9, when(h), q[0], q[1], 40)) and np.array_equal(k[:100], K.patterns(M, 9, when(h), q[0], q[1], 100))
    if not same:
        why.append("members change with the order of calls or the number of members")
    S.finish(a.out, f"mr.48 {a.form}", not why, why, cells, a.smoke, t0, order_free=same, shown=shown, latent=M["latent"].tolist(), table=a.table)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="do", required=True); f = sub.add_parser("fit"); f.add_argument("--last-year", type=int, default=2018)
    j = sub.add_parser("judge"); j.add_argument("--form", choices=("latent", "corridor"), required=True); j.add_argument("--years", type=int, nargs=2, default=(2019, 2021)); j.add_argument("--cases", type=int, default=300)
    for p in (f, j):
        p.add_argument("--table", required=True); p.add_argument("--out", required=True); p.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    (fit if a.do == "fit" else judge)(a, time.time())
