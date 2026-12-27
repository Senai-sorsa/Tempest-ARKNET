"""mr.45 (iss.47, idea depart-by-flow-direction): does a departure drawn from donors with the row's own 10 m wind direction bring the calm nights back?
flow:   the ERA5 10 m u, v of every donor of a siteT10 bank, in the bank's row order, as a small file beside the bank (the bank and its checksum stay as they are).
        The row choice is that of fit_depart_cond.py --tropics-first-year; every row is checked against the bank's u, v departure.
screen: CPU target screen of the rule in plan row mr.45. Real depart_tables of the stack_base recipe; donors from half the places, judged on 2019-21 flights at
        the other half, then swapped, so every place is judged once and never by its own donors. Land places only, no locked station.
        The upper-level residual step of the bank (above 10 km) was fitted on all places; nothing below 10 km depends on it.
usage: v3_mr45_flow_screen.py flow --out F.npz | screen --flow F.npz --out O.json"""
import argparse
import json
import os
import sys

import numpy as np

sys.path[:0] = [".", "docs/ideas/deep_research_2026-12-21/scripts_pregrace_spec"]
from tempest.generator.train import _load_one, depart_key, depart_tables, file_sha256
from tempest.geo.global_store import STORE, points
from tempest.geo.holdout import locked_mask
from tempest.profiles.to_heights import HEIGHTS

PAIRS, SITE, BANK = "data/train/balloon_pairs.npz", "data/train/depart_bank_le2018_siteT10.npz", "data/train/depart_bank_le2018_siteT10_rw12f.npz"
H, NH, CALM, PROB, MIN_CELL = np.asarray(HEIGHTS, float), len(HEIGHTS), 1.5, .7, 30
LEV = [int(np.flatnonzero(H == h)[0]) for h in (10, 100, 1000, 3000, 10000)]


def octant(u, v):
    return np.floor((np.arctan2(v, u) + np.pi) / (np.pi / 4)).astype(int) % 8


def years(pr):
    return np.asarray(pr["time"]).astype("datetime64[Y]").astype(int) + 1970


def flow(a):
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; give a new name")
    pr = _load_one(PAIRS)
    year = years(pr)
    cand = np.flatnonzero(year <= 2018)
    ok = np.concatenate([(np.isfinite(pr["obs"][r][:, :3] - pr["era"][r][:, :3]).sum(2) >= 36).all(1) for r in np.array_split(cand, 40)])
    idx = cand[ok]
    if len(idx) > 200_000:
        idx = np.sort(np.random.default_rng(0).choice(idx, 200_000, replace=False))
    site = np.asarray(pr["point"])[idx]
    k = (np.abs(points(STORE)["lat"][site]) >= 30) | (year[idx] >= 2010)
    k &= np.bincount(site[k], minlength=site.max() + 1)[site] >= 20
    idx = idx[k]
    with np.load(SITE) as d:
        dep, lat, mon = d["depart"], d["lat"], d["month"]
    assert len(idx) == len(dep), (len(idx), len(dep))
    assert np.array_equal(np.asarray(pr["time"])[idx].astype("datetime64[M]").astype(int) % 12 + 1, mon), "months differ"
    worst, era = 0., np.empty((len(idx), 3, NH), np.float32)
    for r in np.array_split(np.arange(len(idx)), 20):
        era[r] = pr["era"][idx[r]][:, :3]
        x = pr["obs"][idx[r]][:, :2] - era[r][:, :2]
        f = np.isfinite(x)
        worst = max(worst, float(np.abs(x[f] - dep[r][:, :2][f]).max()))
    assert worst < 1e-4, f"departures differ by {worst}"
    assert np.isfinite(era[:, :2, 0]).all()
    np.savez(a.out, flow10=era[:, :2, 0], point=np.asarray(pr["point"])[idx], pair_row=idx, lat=lat, month=mon, site_bank_sha256=file_sha256(SITE))
    print(f"{len(idx)} donors, max departure difference {worst:.1e} -> {a.out}")


def screen(a):
    from fit_depart_cond import cell_mean, fit
    from tempest.geo.statics import statics
    pr, pts = _load_one(PAIRS), points(STORE)
    F = np.load(a.flow)
    fl, fp = F["flow10"], F["point"]
    with np.load(BANK) as d:
        B = {k: d[k] for k in d.files}
    assert str(F["site_bank_sha256"]) == file_sha256(SITE) and np.array_equal(B["month"], F["month"]) and np.array_equal(B["lat"], F["lat"])
    year, point = years(pr), np.asarray(pr["point"])
    plat, plon = np.asarray(pts["lat"]), np.asarray(pts["lon"])
    used = np.unique(point)
    land = np.zeros(len(plat), bool)
    land[used] = statics(plat[used], plon[used])["lsm"] > .5
    good = land & ~locked_mask(plat, plon)
    J = np.flatnonzero((year >= 2019) & (year <= 2021) & good[point])
    era, obs = pr["era"][J][:, :3], pr["obs"][J][:, :2]
    k = np.isfinite(era).all((1, 2)) & np.isfinite(obs[:, :, 0]).all(1)
    J, era, obs = J[k], era[k].astype(np.float64), obs[k].astype(np.float64)
    t = np.asarray(pr["time"])[J].astype("datetime64[h]")
    pj, mon = point[J], t.astype("datetime64[M]").astype(int) % 12
    lst = (t.astype(int) % 24 + plon[pj] / 15) % 24
    night = (lst < 6) | (lst >= 20)
    doy = mon * 30.44 + 15
    perm = np.random.default_rng(1).permutation(np.unique(np.r_[used, fp]))
    half = np.isin(np.arange(len(plat)), perm[:len(perm) // 2])
    names = ("today", "flow", "linear", "linear_faded", "flow_linear")     # flow_linear: shown only
    calm = {n: np.zeros(len(J)) for n in names}
    step = {n: np.zeros(len(J)) for n in names}
    uv = {n: [] for n in names}
    g10 = {n: np.zeros((a.draws, len(J), 2), np.float32) for n in names}
    fallback = 0
    tmp = a.out + ".half.npz"
    with np.load(SITE) as d:
        dep10 = d["depart"][:, :2, 0].astype(np.float64)
    era_d = np.concatenate([pr["era"][r][:, :3].reshape(len(r), -1) for r in np.array_split(F["pair_row"], 20)])
    for side in (True, False):
        don, q = np.flatnonzero(half[fp] == side), np.flatnonzero(half[pj] != side)
        np.savez(tmp, **{k: v[don] for k, v in B.items()})
        T = depart_tables(tmp, ["u", "v"], np.ones(4 * NH), plat[pj[q]], doy[q], 4 * NH, {"u": 1.3, "v": 1.3}, None, False, {"u": 1000., "v": 1000.}, True,
                          {"u": 10000., "v": 10000.}, None, {"u": [1000.] * 3, "v": [1000.] * 3})
        bkey = depart_key(B["lat"][don], (B["month"][don] - 1) * 30.44 + 15)
        o = np.argsort(bkey, kind="stable")                      # the order inside depart_tables
        ko = bkey[o] * 8 + octant(*fl[don][o].T)
        o2 = np.argsort(ko, kind="stable")
        kr = T["key"] * 8 + octant(era[q, 0, 0], era[q, 1, 0])
        s2, n2 = np.searchsorted(ko[o2], kr), np.bincount(ko, minlength=576)[kr]
        few = n2 < MIN_CELL
        fallback += int(few.sum())
        # linear dr.14 shift at 10 m, fitted on the same donors
        g = np.isfinite(era_d[don]).all(1)
        mu, sd = era_d[don][g].mean(0, dtype=float), era_d[don][g].std(0, dtype=float)
        Z = np.where(g[:, None], (era_d[don] - mu) / sd, 0.)
        A = Z - cell_mean(Z, bkey, 72)[bkey]
        P = np.linalg.eigh(A.T @ A / len(A))[1][:, ::-1][:, :20]
        X = Z @ P
        cm = cell_mean(X, bkey, 72)
        X = X - cm[bkey]
        W = fit(X, dep10[don], bkey, .01)
        res = (dep10[don] - np.einsum("np,nph->nh", X, W[bkey // 12]))[o]
        xr = ((era[q].reshape(len(q), -1) - mu) / sd) @ P - cm[T["key"]]
        shift = np.einsum("np,nph->nh", xr, W[T["key"] // 12])
        for s in range(a.draws):
            r = np.random.default_rng(100 * s + side)
            ru, on = r.random(len(q)), (r.random(len(q)) < PROB) & (T["cnt"][T["key"]] > 0)
            j0 = T["start"][T["key"]] + np.minimum((ru * T["cnt"][T["key"]]).astype(int), np.maximum(T["cnt"][T["key"]] - 1, 0))
            j0 = np.minimum(j0, len(don) - 1)
            j2 = np.where(few, j0, o2[np.minimum(s2 + np.minimum((ru * n2).astype(int), np.maximum(n2 - 1, 0)), len(o2) - 1)])
            for n in names:
                j = j2 if n.startswith("flow") else j0
                x = era[q, :2] + np.cumsum(T["bank"][j][:, :2 * NH].astype(float).reshape(-1, 2, NH), 2) * on[:, None, None]
                if "linear" in n:
                    x[:, :, 0] = era[q, :2, 0] + on[:, None] * (.5 * res[j] + shift * (.5 if n == "linear_faded" else 1.))
                g10[n][s, q] = x[:, :, 0]
                calm[n][q] += (np.hypot(x[:, 0, 0], x[:, 1, 0]) < CALM) / a.draws
                step[n][q] += np.hypot(x[:, 0, LEV[1]] - x[:, 0, 0], x[:, 1, LEV[1]] - x[:, 1, 0]) / a.draws
                if s < 2:
                    uv[n].append(x[:, :, LEV[2:]])
    co, ce = np.hypot(*obs[:, :, 0].T) < CALM, np.hypot(*era[:, :2, 0].T) < CALM
    so = np.hypot(*(obs[:, :, LEV[1]] - obs[:, :, 0]).T)
    f = np.isfinite(so)
    _, ip = np.unique(pj, return_inverse=True)
    rng = np.random.default_rng(2)
    pick = rng.integers(0, ip.max() + 1, (2000, ip.max() + 1))

    def rise(x, m):
        s, c = np.bincount(ip[m], x[m], ip.max() + 1), np.bincount(ip[m], minlength=ip.max() + 1)
        b = s[pick].sum(1) / c[pick].sum(1)
        return [round(float(v), 4) for v in (x[m].mean(), *np.quantile(b, [.025, .975]))]
    out = dict(flights=len(J), places=int(ip.max() + 1), night_flights=int(night.sum()), fallback_share=round(fallback / len(J), 4), draws=a.draws)
    out["calm"] = {n: dict(night=round(float(x[night].mean()), 4), day=round(float(x[~night].mean()), 4)) for n, x in dict(balloon=co, era5=ce, **calm).items()}
    lin = max(("linear", "linear_faded"), key=lambda n: calm[n][night].mean())
    out["night_rise"] = {"flow_minus_today": rise(calm["flow"] - calm["today"], night), f"flow_minus_{lin}": rise(calm["flow"] - calm[lin], night)}
    sds = {n: np.concatenate(uv[n]).std(0) for n in ("today", "flow")}
    out["sd_ratio_flow_today"] = {v: {h: round(float(r), 4) for h, r in zip(("1km", "3km", "10km"), sds["flow"][i] / sds["today"][i])} for i, v in enumerate("uv")}
    out["step_10_100m"] = dict(balloon=round(float(so[f].mean()), 3), **{n: round(float(step[n][f].mean()), 3) for n in ("today", "flow")})
    st = out["step_10_100m"]
    r1, r3 = out["night_rise"].values()
    # shown only, no say in the verdict: 10 m spread, speed distribution and the score of the 8 draws against the flight's own wind
    qs, sb = np.linspace(.02, .98, 49), np.hypot(*obs[:, :, 0].T)
    show = {}
    for n in names:
        g, v = g10[n], np.hypot(g10[n][..., 0], g10[n][..., 1])
        ss = np.sort(v, 0)
        m = len(ss)
        crps = np.abs(v - sb).mean(0) - (ss * (2 * np.arange(1, m + 1) - m - 1)[:, None]).sum(0) / (m * (m - 1))
        show[n] = dict(sd_u=round(float(g[..., 0].std() / obs[:, 0, 0].std()), 3), sd_v=round(float(g[..., 1].std() / obs[:, 1, 0].std()), 3),
                       speed_bias=round(float(v.mean() - sb.mean()), 3), quantile_gap=round(float(np.abs(np.quantile(v, qs) - np.quantile(sb, qs)).mean()), 3),
                       over_10ms=round(float((v > 10).mean() / (sb > 10).mean()), 3), fair_crps_speed=round(float(crps.mean()), 4))
    out["shown_10m_vs_balloon"] = show
    out["lines"] = {"1_night_calm_up_.04_clear": r1[0] >= .04 and r1[1] > 0,
                    "2_sd_within_2pct": all(abs(x - 1) <= .02 for v in out["sd_ratio_flow_today"].values() for x in v.values()),
                    "3_beats_linear_by_.02": r3[0] >= .02,
                    "4_step_no_further": abs(st["flow"] - st["balloon"]) <= abs(st["today"] - st["balloon"])}
    out["verdict"] = "PASS" if all(out["lines"].values()) else "FAIL"
    with open(a.out, "w", encoding="utf-8") as h:
        json.dump(out, h, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["flow", "screen"])
    ap.add_argument("--flow")
    ap.add_argument("--out", required=True)
    ap.add_argument("--draws", type=int, default=8)
    a = ap.parse_args()
    flow(a) if a.mode == "flow" else screen(a)
