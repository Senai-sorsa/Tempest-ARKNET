"""mr.22 (iss.26): does a repair still help at a station its bank or table has never seen?
Each repair is scored twice on the same balloons of 2019-21: "known" = its normal bank or table (only the scored balloon itself, or that station's
balloons within 10 days, stay out) and "left out" = the scored station and every station within 200 km removed, one group at a time.
  s1231  SimSchaake reorder of u and v, 10-18 km (GX25b): mean % change of the u and v profile roughness score (variogram score)
  s1206  soft lapse limit: summed |log ratio| to the balloons of layers steeper than 9.0 and 9.5 K/km, 2-18 km
  s1214  template shrink on top of the reorder (stations below 23 deg): CRPS of the largest 1 km wind change at 12-18 km
  s1185  calm and stormy members at 20-34 km: pinball loss at the .1 / 99.9 % points, in units of the predicted spread
Banks and tables end in 2018 where they can. The analog bank of s1231 and s1214 needs the model's own mean, which exists for 2019-21 only: there
only the station rule holds, not the year rule. The 19-34 km net of s1185 (years to 2022) is not refitted, only its tail table.
Pass: left-out gain at least half the known gain, and its 95 % range (station bootstrap) clear of 0. A failed repair is not used by s1.211;
if s1231 fails, GX25b loses its high-level reorder.
  python scripts/global/v3_mr22_loso.py --repair s1231|s1206|s1214|s1185 --out F.json [--smoke]
"""
import argparse, sys, time

sys.path[:0] = [".", "scripts/global"]
import numpy as np
import pandas as pd

import v3_served as S

SEEDS = ("a", "b", "c")


def nets(seeds, frac):
    """b5 benches lr4nf4k_msw3<seed> (net + mean swap: the state the repairs meet in the recipe) -> cases, truth, H, members, kept rows"""
    import rebuild_bench as RB
    c, y, H = S.b5(); k = np.random.default_rng(22).random(len(c)) < frac; X = []
    for r in seeds:
        x = RB.load_model(f"b5_lr4nf4k_msw3{r}", c)
        X.append({v: np.asarray(x[v], np.float32) for v in S.VARS})
        k &= np.all([np.isfinite(X[-1][v]).all((1, 2)) for v in S.VARS], 0)
    return c, y, H, X, k


def reorder(r, c, H, tb, rows, shrink=None):
    """SimSchaake high on u, v for the given rows, {"known", "left out"} -> (rows, M, 2, 44); shrink = snap bank (<= 2018): the s1.214 step on top"""
    import v3_simschaake as SH
    from tempest.output import rank_repair as RR
    zl = np.flatnonzero((H >= 10000) & (H <= 18000)); za = int(np.flatnonzero(H == 9500)[0]); out = {q: [] for q in ("known", "left out")}
    where = c.drop_duplicates("station").set_index("station"); bla, blo = where.lat[tb["station"]].to_numpy(float), where.lon[tb["station"]].to_numpy(float); sub = {}
    for i in rows:
        w = c.iloc[i]; x0 = np.stack([r["u"][i], r["v"][i]], 1); tm = r["T"][i].mean(0); t = pd.Timestamp(w.time_utc)
        if w.station not in sub:
            k = S.far(bla, blo, w.lat, w.lon); sub = {w.station: (dict(SY=tb["SY"][k], SM=tb["SM"][k], SS=tb["SS"], station=tb["station"][k], time=tb["time"][k].reset_index(drop=True)),
                                                                None if shrink is None else {q: v[S.far(shrink["lat"], shrink["lon"], w.lat, w.lon)] for q, v in shrink.items()})}
        for q, b, sb in (("known", tb, shrink), ("left out", *sub[w.station])):
            if shrink is not None:
                h = t.tz_localize(None) if t.tzinfo else t; lst = ((h.hour + h.minute / 60) + w.lon / 15) % 24
                o = RR.high_rc6t(x0, tm, float(w.lat), float(w.lon), h.dayofyear, lst, b, sb, lim=2018, station=w.station, time=t, H=H)
            else:
                d = RR._deal_t(b, x0, tm, len(x0), w.station, t); o = x0.astype(float)
                for j in range(2):
                    o[:, j] = SH.shuffle(x0[:, j].astype(float), d[:, j], zl, za)
            out[q].append(o)
    return {q: np.array(v) for q, v in out.items()}


def s1231(a, seeds):
    import rebuild_exp as RE
    from tempest.output import rank_repair as RR
    c, y, H, X, k = nets(seeds, .25 if a.smoke else 1.); c = c.copy(); rows = np.flatnonzero(k); rows = rows[np.argsort(c.station.to_numpy()[rows], kind="stable")]; A = {"before": [], "known": [], "left out": []}
    for r, x in zip(seeds, X):
        z = {q: v for q, v in reorder(x, c, H, RR.template_bank(r), rows).items()}; z["before"] = np.stack([x["u"][rows], x["v"][rows]], 2)
        for q, v in z.items():
            A[q].append(np.stack([RE.vario(v[:, :, j].astype(float), y["uv"[j]][rows]) for j in range(2)], 1))
        print(f"  seed {r} done", flush=True)
    A = {q: np.mean(v, 0) for q, v in A.items()}; m = A["before"].mean(0); A = {q: (v / m).mean(1) for q, v in A.items()}
    return means(A, c.station.to_numpy()[rows])


def s1214(a, seeds):
    import v3_simschaake  # noqa: F401  (fails here, not in the loop, if the numerics are missing)
    from tempest.output import rank_repair as RR
    from tempest.output.member_snap import load_bank
    c, y, H, X, k = nets(seeds, 1.); j = np.flatnonzero((H >= 12000) & (H <= 18000)); at = lambda h: int(np.flatnonzero(H == h)[0]); up = np.array([(i, at(H[i] + 1000)) for i in j if H[i] <= 17000])
    ok = k & (abs(c.lat.to_numpy()) < 23) & np.all([np.isfinite(y[v][:, j]).all(1) for v in "uv"], 0); rows = np.flatnonzero(ok)
    if a.smoke:
        rows = np.sort(np.random.default_rng(1).permutation(rows)[:60])
    rows = rows[np.argsort(c.station.to_numpy()[rows], kind="stable")]
    B = load_bank(); q = B["year"] <= 2018; B = {n: v[q] for n, v in B.items()}
    big = lambda u, v: np.hypot(u[..., up[:, 1]] - u[..., up[:, 0]], v[..., up[:, 1]] - v[..., up[:, 0]]).max(-1)
    t = big(y["u"][rows], y["v"][rows]); P = {n: [] for n in ("known plain", "known", "left out plain", "left out")}
    for r, x in zip(seeds, X):
        tb = RR.template_bank(r)
        for tag, sb in ((" plain", None), ("", B)):
            for n, v in reorder(x, c, H, tb, rows, sb).items():
                P[n + tag].append(S.crps(big(v[:, :, 0], v[:, :, 1])[..., None], t[:, None])[:, 0])
        print(f"  seed {r} done", flush=True)
    P = {n: np.mean(v, 0) for n, v in P.items()}; st = c.station.to_numpy()[rows]      # each bank against the plain reorder with the same bank
    return {q: S.change(P[q + " plain"], P[q], st) for q in ("known", "left out")}, dict(cases=len(rows), stations=len(set(st)), crps={n: float(v.mean()) for n, v in P.items()})


def s1206(a, seeds):
    from tempest.output import soft_cap as SC
    from tempest.output.member_snap import load_bank
    from v3_post_stack import cap_T
    c, y, H, X, k = nets(seeds, .12 if a.smoke else 1.); B = load_bank(); q = (B["year"] >= 2010) & (B["year"] <= 2018); B = {n: v[q] for n, v in B.items()}
    lat, st = c.lat.to_numpy(float), c.station.to_numpy(); rows = np.flatnonzero(k); us = np.unique(st[rows]); P0 = SC.balloon_tails(B, H, 2018); al = abs(B["lat"]); size = {bl: int(((al >= bl[0]) & (al < bl[1])).sum()) for bl in SC.BELTS}
    lo = H[:-1]; bands = [np.flatnonzero((lo >= p) & (lo < r)) for p, r in ((2000, 4000), (4000, 8000), (8000, 12000), (12000, 18000))]

    def count(T):
        """T (n, m, L) -> steep layers and layers per case, (n, 8, 2)"""
        G = SC.lapse(T, H); return np.stack([np.stack([(G[..., b] > t).sum((1, 2)), np.isfinite(G[..., b]).sum((1, 2))], -1) for b in bands for t in (9., 9.5)], 1).astype(float)

    def tails(G):
        return np.array([(G > v).mean() for v in SC.GRID])
    C = {n: np.zeros((len(us), 8, 2)) for n in ("before", "known", "left out")}; Y = np.stack([count(y["T"][rows[st[rows] == s]][:, None]).sum(0) for s in us]); moved = 0.
    for r, x in zip(seeds, X):
        T = {s: cap_T(x["T"][rows[st[rows] == s]].astype(float), H) for s in us}; la = {s: abs(lat[st == s][0]) for s in us}; Pm = {}
        for bl in SC.BELTS:
            Q = [T[s] for s in us if bl[0] <= la[s] < bl[1]]
            G = SC.lapse(np.concatenate(Q), H) if Q else np.zeros((0, 1, len(lo))); Pm.update({(bl, bd): tails(G[..., (lo >= bd[0]) & (lo < bd[1])]) if len(G) else np.zeros(len(SC.GRID)) for bd in SC.BANDS})
        for n, s in enumerate(us):
            i = rows[st[rows] == s]; bl = next(b for b in SC.BELTS if b[0] <= la[s] < b[1]); near = ~S.far(B["lat"], B["lon"], lat[i[0]], c.lon.iloc[i[0]]) & (al >= bl[0]) & (al < bl[1]); m = int(near.sum())
            g, G = SC.lapse(T[s], H), SC.lapse(B["obs"][near][:, 2].astype(float), H); C["before"][n] += count(T[s]).sum(0)
            for q in ("known", "left out"):
                P = {}
                for bd in SC.BANDS:
                    kk = (lo >= bd[0]) & (lo < bd[1]); p = P0[bl, bd]
                    if q == "left out" and m:
                        p = (p * size[bl] - tails(G[:, kk]) * m) / (size[bl] - m)
                    P[bl, bd] = p * tails(g[..., kk]) / np.maximum(Pm[bl, bd], 1e-6)      # apply() divides by this group's own share: the whole belt's share is meant
                Z = SC.apply(T[s], lat[i], H, None, seed=11 + n, Pb={**{(b, d): np.zeros(len(SC.GRID)) for b in SC.BELTS for d in SC.BANDS}, **P}); C[q][n] += count(Z).sum(0)
                moved += abs(Z - T[s]).mean() / (2 * len(us) * len(seeds))
        print(f"  seed {r} done", flush=True)
    sh = lambda D, w: np.maximum(1e3 * (D[..., 0] * w[:, None]).sum(0) / np.maximum((D[..., 1] * w[:, None]).sum(0), 1), .1)      # per 1000 layers
    err = lambda D, w: abs(np.log(sh(D, w) / sh(Y, w))).sum(); one = np.ones(len(us)); rng = np.random.default_rng(3); W = rng.multinomial(len(us), one / len(us), 1000); out = {}
    for q in ("known", "left out"):
        f = lambda w: 100 * (err(C[q], w) / err(C["before"], w) - 1); b = [f(w) for w in W]; m = f(one); out[q] = [m, min(m, float(np.quantile(b, .025))), max(m, float(np.quantile(b, .975)))]
    return out, dict(cases=len(rows), stations=len(us), log_ratio_sum={q: float(err(v, one)) for q, v in C.items()}, mean_move_K=float(moved))


def s1185(a, seeds):
    from scipy.special import ndtr
    import tempest_arknet.api as api
    from tempest.geo.holdout import locked_mask
    from tempest.output import heavy_tails as HT
    from tempest.output import strat_ext as SX
    from v3_s1185_heavy_tails_judge import qbo_hard
    ne = len(SX.EXT_M); net = SX.StratExt(api.STRAT_BUNDLE); tab = api._qbo_table()
    with np.load("data/train/strat_rows.npz") as d:
        hj = [int(np.flatnonzero(d["heights"] == h)[0]) for h in (16e3, 17e3, 18e3, *SX.EXT_M)]; t = d["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970; k = (yr >= 2012) & (yr <= 2021)
        lat, lon = d["lat"][k].astype(float), d["lon"][k].astype(float); st, el, t, yr = d["st"][k], d["elev"][k].astype(float), t[k].astype("datetime64[m]"), yr[k]; Y = []
        for v in S.VARS:
            q = d[v][k][:, hj].astype(np.float32); q[q < -9000] = np.nan; Y.append(q / 10)
    Y = np.stack(Y, 1); us, first, ix = np.unique(st, return_index=True, return_inverse=True)
    ok = np.isfinite(Y[:, :, :3]).all((1, 2)) & np.isfinite(Y[:, :, 3:]).any((1, 2)) & ~np.asarray(locked_mask(lat[first], lon[first]), bool)[ix] & (t.astype("datetime64[M]") <= np.datetime64(tab.index[-1].to_period("M").to_timestamp(), "M"))
    if a.smoke:
        ok &= np.random.default_rng(2).random(len(ok)) < .15
    k = np.flatnonzero(ok); Z = np.empty((len(k), 3 * ne), np.float32)
    for i in range(0, len(k), 50_000):
        j = k[i:i + 50_000]; top = {v: Y[j, n, :3].astype(float) for n, v in enumerate(S.VARS)}; mu, sd = net.predict(SX.features(lat[j], lon[j], t[j], el[j], top, qbo_hard(tab, t[j])))
        Z[i:i + 50_000] = ((Y[j][:, :, 3:] - Y[j][:, :, 2:3]).reshape(len(j), -1) - mu) / sd
    ix, yr, lat, lon = ix[k], yr[k], lat[k], lon[k]; fit = yr <= 2018; belt = np.digitize(abs(lat), [25, 50]); print(f"  {len(k)} balloons, spread of (balloon - mean) / predicted spread: {np.nanstd(Z):.2f}", flush=True)
    M = np.zeros((len(us), 3, 3, 3 * ne))                                                   # per station: count, sum z2, sum z4
    for b in range(3):
        g = np.flatnonzero(fit & (belt == b)); z = np.clip(Z[g], -9, 9).astype(float); f = np.isfinite(z); z = np.where(f, z, 0)
        for j, q in enumerate((f.astype(float), z ** 2, z ** 4)):
            np.add.at(M[:, b, j], ix[g], q)

    def table(m):
        """moments (3 belts, 3, 42) -> {a, tau} as in t5_repair.py"""
        n = np.maximum(m[:, 0], 1); s2 = m[:, 1] / n; raw = np.sqrt(np.log1p(np.maximum(m[:, 2] / n / np.maximum(s2, 1e-9) ** 2 / 3 - 1, 0)) / 4)
        tau = np.concatenate([np.stack([np.convolve(np.pad(r, 1, "edge"), [.25, .5, .25], "valid") for r in raw[:, i * ne:(i + 1) * ne]]) for i in range(3)], 1); return dict(a=np.sqrt(s2), tau=tau)
    gg, wg = np.polynomial.hermite_e.hermegauss(15); wg = wg / wg.sum(); grid = np.linspace(0, .8, 81); cut = []
    for q in grid:                                                                          # upper .1 % point of m * N, m = exp(tau g - tau^2)
        lo, hi = 0., 20.
        for _ in range(50):
            mid = (lo + hi) / 2; lo, hi = (mid, hi) if (wg * ndtr(mid / np.exp(q * gg - q ** 2))).sum() < .999 else (lo, mid)
        cut.append(lo)
    use = np.tile(SX.EXT_M >= 20_000, 3); al = M.sum(0); T0 = table(al); test = np.flatnonzero(~fit); test = test[np.argsort(ix[test], kind="stable")]; A = {q: np.zeros(len(test)) for q in ("before", "known", "left out")}
    slat, slon = (np.bincount(ix, q, len(us)) / np.maximum(np.bincount(ix, minlength=len(us)), 1) for q in (lat, lon)); cnt = np.zeros(len(test))
    for s in np.unique(ix[test]):
        p = np.flatnonzero(ix[test] == s); z = Z[test[p]][:, use]; f = np.isfinite(z) & (abs(z) < 12); z = np.where(f, z, 0); near = ~S.far(slat, slon, slat[s], slon[s]); near[s] = True; cnt[p] = f.sum(1)
        for q, T in (("before", None), ("known", T0), ("left out", table(al - M[near].sum(0)))):
            if T is None:
                e = np.full((len(p), int(use.sum())), cut[0])
            else:
                x, tau = HT.tables(T, lat[test[p]]); e = (x * np.interp(tau, grid, cut))[:, use]
            pin = lambda w: np.maximum(.999 * (w - e), -.001 * (w - e))                     # noqa: E731
            A[q][p] = ((pin(z) + pin(-z)) * f).sum(1)
    g = cnt > 0; w = cnt[g] / cnt[g].mean(); r, more = means({q: v[g] / cnt[g] * w for q, v in A.items()}, ix[test][g]); return r, dict(more, table_scale_mean=float(T0["a"].mean()), table_tau_mean=float(T0["tau"].mean()))


def means(A, st):
    return {q: S.change(A["before"], A[q], st) for q in ("known", "left out")}, dict(cases=len(st), stations=len(set(st)), score={q: float(v.mean()) for q, v in A.items()})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repair", choices=("s1231", "s1206", "s1214", "s1185"), required=True); ap.add_argument("--out", required=True); ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(); t0 = time.time(); seeds = SEEDS[:1] if a.smoke else SEEDS
    r, more = globals()[a.repair](a, seeds); k, u = r["known"], r["left out"]; part = u[0] / k[0] if k[0] < 0 else float("nan"); good = bool(k[0] < 0 and part >= .5 and u[2] < 0)
    why = f"{a.repair}: change with the station known {k[0]:+.2f} % [{k[1]:+.2f}, {k[2]:+.2f}], left out {u[0]:+.2f} % [{u[1]:+.2f}, {u[2]:+.2f}]; part of the gain kept {part:.2f} (at least .5, range below 0)"
    S.finish(a.out, "mr.22", good, why, r, a.smoke, t0, repair=a.repair, kept_part=part, **more)


if __name__ == "__main__":
    main()
