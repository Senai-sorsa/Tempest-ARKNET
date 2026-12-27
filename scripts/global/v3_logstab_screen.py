"""V3 iss.12 / dr.25 (2026-12-24): free test of `depart-log-stability` before any training.
The random-day balloon departure is added to ERA5 in kelvin and scaled x1.4, which makes most of the unstable T layers in the
training target (claude3, task_006 part 2). Arms, all with the same balloon of the same zone and month:
  cfg   as trained now (x1.4 on T, `depart_tables` with the i5e settings)
  x1    the same without the factor on T
  log   ratio of the two static stabilities G = dT/dz + g/cp instead of their difference, from 1500 m up (linear fade from 500 m)
  logm  log with one factor per cell and layer that keeps the mean G (a random ratio alone drifts the mean)
Departures and factors come from the bank through 2018, ERA5 rows and balloons are those of 2019-21. Rule, written before the
run, per belt (<30, 30-60, >60 deg), every line must hold:
  1 share of layers above 1 km steeper than 9.8 K/km within 2 per 1000 of the balloons
  2 lapse distance (W1 per layer, mean above 1 km) at least 20 % below its control (log, logm: x1; x1: cfg), range below 0
  3 T sd over balloons .95 to 1.10 at 0-1, 1-5 and 5-18 km
  4 mean T within .2 K of x1 at every height
  5 mean gap of the T layer links to the balloons at most .02 above x1
  6 poleward v-T tie 0-1 km, each hemisphere with 300 rows or more: gap at most .03 above x1
The first arm in the order x1, logm, log that passes goes to one base training. CPU, 4 threads.
The rule reads all balloon columns. Columns with gaps hold about twice the steep share of complete ones (likely errors of measurement),
seen after the smoke run, so the rule was left as it is and `--complete` repeats the table on complete columns as a diagnostic.
  python scripts/global/v3_logstab_screen.py --out data/kit/v3/q7/dr25_logstab.json"""
import argparse
import json
import time
import tomllib

import numpy as np

from tempest.generator.train import HEIGHTS, depart_key, depart_tables

H = np.asarray(HEIGHTS, np.float64)
DZ, ZM = np.diff(H), 0.5 * (H[1:] + H[:-1])
GCP = 9.80665 / 1004.0
W = np.clip((ZM - 500.0) / 1000.0, 0.0, 1.0)
FLOOR = 1e-3                                   # K/m: smallest static stability in the ratio
BELTS = ("under 30", "30-60", "over 60")
BANDS = ((0, 1000), (1000, 5000), (5000, 18000))
LAYERS = ((0, 1000), (1000, 5000), (5000, 10000), (10000, 12500), (12500, 17000))
EDGES = np.arange(-40.0, 80.01, 0.25)          # K/km
CFG = "configs/rebuild/i5e_base.toml"
ARMS = ("cfg", "x1", "log", "logm")
CTRL = {"x1": "cfg", "log": "x1", "logm": "x1"}


def stability(t):
    """T (n, 44) in K -> G = dT/dz + g/cp (n, 43) in K/m."""
    return np.diff(t, axis=1) / DZ + GCP


def col_mean(t):
    return (0.5 * (t[:, 1:] + t[:, :-1]) * DZ).sum(1) / DZ.sum()


def log_target(era, dep, q):
    """ERA5 T, a departure profile and its log stability ratio -> T with the ratio applied to G above, the difference added below."""
    g = stability(era)
    g = (W * np.maximum(g, FLOOR) + (1 - W) * g) * np.exp(W * q) + (1 - W) * np.diff(dep, axis=1) / DZ
    t = np.concatenate([np.zeros((len(era), 1)), np.cumsum((g - GCP) * DZ, axis=1)], 1)
    return t + (col_mean(era) + col_mean(dep) - col_mean(t))[:, None]


def bank_rows(pr, lat_of, bank):
    """The pair index of every bank row (balloon_cov.bank with its defaults), checked against the bank file."""
    y = pr["time"].astype("datetime64[Y]").astype(int) + 1970
    nf = np.zeros((len(y), 3), int)
    for s in range(0, len(y), 50_000):
        nf[s:s + 50_000] = np.isfinite(pr["obs"][s:s + 50_000, :3] - pr["era"][s:s + 50_000, :3]).sum(2)
    idx = np.flatnonzero((y <= 2018) & (nf >= 36).all(1))
    if len(idx) > 200_000:
        idx = np.sort(np.random.default_rng(0).choice(idx, 200_000, replace=False))
    assert len(idx) == len(bank["lat"]) and np.allclose(lat_of[pr["point"][idx]], bank["lat"], atol=1e-3), "bank rows not reproduced"
    d = pr["obs"][idx[:500], 2] - pr["era"][idx[:500], 2]
    assert np.nanmax(np.abs(d - bank["depart"][:500, 2])) < 1e-3, "bank departures not reproduced"
    return idx, y


def w1(h, ho):
    """Histograms (..., layers, bins) -> mean over layers of the W1 distance in K/km."""
    c = np.cumsum(h, -1) / np.maximum(h.sum(-1, keepdims=True), 1) - np.cumsum(ho, -1) / np.maximum(ho.sum(-1, keepdims=True), 1)
    return np.abs(c).sum(-1).mean(-1) * (EDGES[1] - EDGES[0])


def anomaly(x, key):
    """Column values minus their zone x month mean, NaN kept out."""
    ok = np.isfinite(x)
    n = np.bincount(key[ok], minlength=72)
    return x - (np.bincount(key[ok], x[ok], 72) / np.maximum(n, 1))[key]


def layer(t, lo, hi):
    return t[:, (H >= lo) & (H <= hi)].mean(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pairs", default="data/train/balloon_pairs.npz")
    ap.add_argument("--bank", default="data/train/depart_bank_le2018.npz")
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=400)
    ap.add_argument("--complete", action="store_true", help="diagnostic only, decides nothing: just the balloons without a gap in T")
    ap.add_argument("--smoke", action="store_true", help="every 10th row, 50 resamples; the numbers mean nothing")
    a = ap.parse_args()
    t0 = time.time()
    from tempest.geo import global_store as gs
    lat_of = np.asarray(gs.points()["lat"], np.float64)
    with np.load(a.pairs) as z:
        pr = {k: z[k] for k in z.files}
    with np.load(a.bank) as z:
        bank = {k: z[k] for k in z.files}
    bi, year = bank_rows(pr, lat_of, bank)
    assert year.max() <= 2021, "pairs after 2021 are not for this screen"
    e = np.flatnonzero(year >= 2019)
    e = e[np.isfinite(pr["era"][e][:, :3]).all((1, 2))]
    if a.complete:
        e = e[np.isfinite(pr["obs"][e, 2]).all(1)]
    e = e[::10] if a.smoke else e
    era, obs, pt, when = pr["era"][e].astype(np.float64), pr["obs"][e].astype(np.float64), pr["point"][e], pr["time"][e]
    lat = lat_of[pt]
    doy = (when.astype("datetime64[D]") - when.astype("datetime64[Y]").astype("datetime64[D]")).astype(int)
    key = depart_key(lat, doy)
    with open(CFG, "rb") as f:
        c = tomllib.load(f)
    nh = len(H)
    # the bank as trained: height differences in K and m/s, sorted by cell
    tab = depart_tables(a.bank, ["u", "v", "T"], np.ones(4 * nh), lat, doy, 4 * nh, var_scale=c["depart_var_scale"], scale_zmin=c["depart_scale_zmin"],
                        scale_anom=c["depart_scale_anom"], scale_zmax=c["depart_scale_zmax"], var_zmin=c["depart_var_zmin"])
    bk = depart_key(bank["lat"], (bank["month"] - 1) * 30.44 + 15)
    order = np.argsort(bk, kind="stable")      # the order inside depart_tables
    rng = np.random.default_rng(12)
    cnt = tab["cnt"][key]
    assert (cnt > 0).all(), "an empty bank cell"
    j = tab["start"][key] + (rng.random(len(e)) * cnt).astype(np.int64)
    # log stability ratio of every bank balloon and the factor that keeps the mean of G per cell and layer
    be = pr["era"][bi, 2].astype(np.float64)
    ge, go = stability(be), stability(be + bank["depart"][:, 2])
    q = np.log(np.maximum(go, FLOOR) / np.maximum(ge, FLOOR))
    fin = np.isfinite(q).all(1)
    nb = np.maximum(np.bincount(bk[fin], minlength=72), 1)[:, None]

    def cell(x):
        return np.stack([np.bincount(bk[fin], x[fin, k], 72) for k in range(x.shape[1])], 1) / nb

    lc = np.log(np.maximum(cell(go), FLOOR) / np.maximum(cell(np.maximum(ge, FLOOR)) * cell(np.exp(q)), 1e-9))
    keep = fin[order[j]]
    print(f"{len(e):,} rows of 2019-21 at {len(np.unique(pt))} stations, {len(bi):,} bank balloons through 2018, "
          f"{(~keep).sum()} rows without a ratio left out, mean factor {np.exp(lc).mean():.3f} ({time.time() - t0:.0f} s)", flush=True)
    era, obs, pt, lat, key, j = (x[keep] for x in (era, obs, pt, lat, key, j))
    qj, raw = q[order[j]], bank["depart"][order[j], 2].astype(np.float64)

    def prof(i):
        return np.cumsum(tab["bank"][j, i * nh:(i + 1) * nh].astype(np.float64), axis=1)

    T = {"cfg": era[:, 2] + prof(2), "x1": era[:, 2] + raw, "log": log_target(era[:, 2], raw, qj), "logm": log_target(era[:, 2], raw, qj + lc[key])}
    u, v = era[:, 0] + prof(0), era[:, 1] + prof(1)
    seen, belt = np.isfinite(obs[:, 2]), np.digitize(np.abs(lat), (30.0, 60.0))
    st, sid = np.unique(pt, return_inverse=True)
    up, lay = ZM >= 1000.0, np.isfinite(stability(obs[:, 2]))
    s2 = (np.diff(u, axis=1) / DZ) ** 2 + (np.diff(v, axis=1) / DZ) ** 2
    so = (np.diff(obs[:, 0], axis=1) / DZ) ** 2 + (np.diff(obs[:, 1], axis=1) / DZ) ** 2
    nb_ = len(EDGES) - 1

    def hist(t):
        """Lapse of one arm on the layers the balloon has -> counts (station, layer above 1 km, bin)."""
        x = 1000.0 * np.diff(t, axis=1) / DZ
        out = np.zeros((len(st), up.sum(), nb_), np.float32)
        for k, i in enumerate(np.flatnonzero(up)):
            m = lay[:, i]
            b = np.clip(((x[m, i] - EDGES[0]) / (EDGES[1] - EDGES[0])).astype(int), 0, nb_ - 1)
            out[:, k] = np.bincount(sid[m] * nb_ + b, minlength=len(st) * nb_).reshape(len(st), -1)
        return out

    hh = {n: hist(t) for n, t in {**T, "balloon": obs[:, 2]}.items()}
    sb, res = np.digitize(np.abs(lat_of[st]), (30.0, 60.0)), {}
    low = H <= 1000
    has_low = seen[:, low].all(1) & np.isfinite(obs[:, 1][:, low]).all(1)
    for b, name in enumerate(BELTS):
        m, s = belt == b, np.flatnonzero(sb == b)
        draws = np.stack([np.bincount(rng.integers(0, len(s), len(s)), minlength=len(s)) for _ in range(50 if a.smoke else a.boot)]).astype(np.float32)
        flat = {n: np.tensordot(draws, h[s], 1) for n, h in hh.items()}
        full = m & seen[:, H <= 17000].all(1)

        def links(t):
            return np.corrcoef(np.stack([anomaly(layer(t, *l), key)[full] for l in LAYERS]))[np.triu_indices(len(LAYERS), 1)]

        def shares(t, sh2):
            g, tm = stability(t)[m][:, up], 0.5 * (t[m][:, 1:] + t[m][:, :-1])[:, up]
            k = lay[m][:, up]
            k2 = k & np.isfinite(so[m][:, up])
            ri = 9.80665 / tm * g / np.maximum(sh2[m][:, up], 1e-10)
            return 1000 * float((g < 0)[k].mean()), 1000 * float((ri < .25)[k2].mean())

        def ties(vv, t):
            o = {}
            for hemi, sg in (("north", 1), ("south", -1)):
                k = m & (np.sign(lat) == sg) & has_low
                if k.sum() >= 300:
                    o[hemi] = float(np.corrcoef(sg * layer(vv, 0, 1000)[k] - _cell(sg * layer(vv, 0, 1000), key, k), layer(t, 0, 1000)[k] - _cell(layer(t, 0, 1000), key, k))[0, 1])
            return o

        def anom(t):
            return np.stack([anomaly(np.where(seen[:, i], t[:, i], np.nan), key) for i in range(nh)], 1)[m]

        lo_, ao = links(obs[:, 2]), anom(obs[:, 2])
        steep, lri = shares(obs[:, 2], so)
        bo = dict(steep=steep, low_ri=lri, links=lo_.round(3).tolist(), tie=ties(obs[:, 1], obs[:, 2]))
        r = {"rows": int(m.sum()), "stations": len(s), "balloon": bo, "arms": {}}
        for n, t in T.items():
            at, (sp, lr) = anom(t), shares(t, s2)
            x = dict(steep=sp, low_ri=lr, lapse=float(w1(hh[n][s].sum(0), hh["balloon"][s].sum(0))),
                     sd=[float(np.sqrt(np.nanmean(at[:, (H >= l) & (H <= h)] ** 2) / np.nanmean(ao[:, (H >= l) & (H <= h)] ** 2))) for l, h in BANDS],
                     drift=float(np.abs((t[m] - T["x1"][m]).mean(0)).max()), link_gap=float(np.abs(links(t) - lo_).mean()), tie=ties(v, t))
            if n in CTRL:
                p = float(w1(hh[CTRL[n]][s].sum(0), hh["balloon"][s].sum(0)))
                d = 100 * (w1(flat[n], flat["balloon"]) / w1(flat[CTRL[n]], flat["balloon"]) - 1)
                x["lapse_change"] = [100 * (x["lapse"] / p - 1), *map(float, np.quantile(d, (.025, .975)))]
            r["arms"][n] = x
        base = r["arms"]["x1"]
        for n in CTRL:
            x = r["arms"][n]
            x["ok"] = dict(steep=abs(x["steep"] - bo["steep"]) <= 2, lapse=x["lapse_change"][0] <= -20 and x["lapse_change"][2] < 0,
                           sd=all(.95 <= k <= 1.10 for k in x["sd"]), drift=x["drift"] <= .2, links=x["link_gap"] <= base["link_gap"] + .02,
                           tie=all(abs(x["tie"][k] - bo["tie"][k]) <= abs(base["tie"][k] - bo["tie"][k]) + .03 for k in bo["tie"]))
        res[name] = r
        print(f"\n{name}: {r['rows']:,} rows, {len(s)} stations; balloons steep {steep:.1f}, low Ri {lri:.1f} per 1000, tie {bo['tie']}")
        for n in ARMS:
            x = r["arms"][n]
            ch = "" if n not in CTRL else " ({:+.0f} % [{:+.0f}, {:+.0f}]".format(*x["lapse_change"]) + f" vs {CTRL[n]})"
            miss = "" if n not in CTRL else "  misses: " + (", ".join(k for k, g in x["ok"].items() if not g) or "none")
            print(f"  {n:5s} steep {x['steep']:5.1f}  low Ri {x['low_ri']:5.1f}  lapse {x['lapse']:.3f}{ch}  sd {' '.join(f'{k:.2f}' for k in x['sd'])}  drift {x['drift']:.2f} K  "
                  f"link gap {x['link_gap']:.3f}  tie {' '.join(f'{k:+.2f}' for k in x['tie'].values())}{miss}", flush=True)
    good = {n: all(all(r["arms"][n]["ok"].values()) for r in res.values()) for n in CTRL}
    best = next((n for n in ("x1", "logm", "log") if good[n]), None)
    verdict = ("SMOKE " if a.smoke else "") + ("DIAGNOSTIC " if a.complete else "") + (f"PASS: arm {best} goes to one base training" if best else "FAIL: no arm meets every line in every belt")
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(dict(verdict=verdict, passed=good, belts=res, smoke=a.smoke, seconds=round(time.time() - t0)), f, indent=1, default=float)
    print(f"\nVERDICT {verdict}\n-> {a.out} ({time.time() - t0:.0f} s)")


def _cell(x, key, k):
    """Zone x month mean over the rows k -> one value per row of k."""
    n = np.maximum(np.bincount(key[k], minlength=72), 1)
    return (np.bincount(key[k], x[k], 72) / n)[key[k]]


if __name__ == "__main__":
    main()
