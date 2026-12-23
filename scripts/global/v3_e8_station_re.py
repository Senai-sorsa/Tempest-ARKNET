"""V3 E8 / E9 (V3_FINAL_PLAN §4): pooled balloon random effect on the served bundle_v3_gx22le DEV outputs (E8_BASE, default gx22le_s100_cpu), post hoc (no retrain).

E8: per station, variable (u v T) and height, the mean balloon-minus-ensemble-mean residual of one DEV year, shrunk to 0 by an
empirical-Bayes weight w = tau2 / (tau2 + s2 / n) (tau2 = between-station variance of the means beyond their noise, per variable
and height), is added to every member in the other DEV year. 2-fold out-of-time (fit 2022 -> score 2023, fit 2023 -> score 2022);
the score pools both folds. Rule (set before the run): PASS if u and v 0-1 km CRPS are better with station-block CI < 0, and no
CRPS cell is > 0.5 % worse with CI > 0.

E9 (unseen place): the same, but a station gets no effect of its own. It gets the inverse-distance mean of the shrunk effects of
the other stations within R_KM (none -> 0). Rule (set before): no latitude region where the corrected model is worse than station
climatology on 0-1 km wind CRPS while the uncorrected model was not, and the pooled 0-1 km wind CRPS not worse than base (CI > 0).

Truth is IGRA at the 44 comparison stations (no holdout sites, checked by rebuild_bench). DEV 2022-23 only; never 2024-26.
Run from the repo root: python scripts/global/v3_e8_station_re.py [--selfcheck]"""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np

VARS = ("u", "v", "T")
R_KM = 1000.0
REGIONS = ((-90, -60, "S polar"), (-60, -23.5, "S mid"), (-23.5, 23.5, "tropics"), (23.5, 60, "N mid"), (60, 90.1, "N polar"))


def effects(res, st, fit):
    """res (n, H) residuals, st (n,) station ids, fit (n,) bool -> {station: shrunk effect (H,)}, and the raw weights."""
    ids = np.unique(st[fit])
    d = np.full((len(ids), res.shape[1]), np.nan); n = np.zeros_like(d); s2 = np.full_like(d, np.nan)
    for i, k in enumerate(ids):
        r = res[fit & (st == k)]
        n[i] = np.isfinite(r).sum(0)
        with np.errstate(all="ignore"):
            d[i] = np.nanmean(r, 0); s2[i] = np.nanvar(r, 0, ddof=1)
    with np.errstate(all="ignore"):
        se2 = s2 / np.maximum(n, 1)
        tau2 = np.maximum(np.nanvar(d, 0, ddof=1) - np.nanmean(se2, 0), 0.0)
        w = tau2 / (tau2 + se2)
    w = np.where(np.isfinite(w) & (n >= 3), w, 0.0)
    eff = np.where(np.isfinite(d), w * d, 0.0)
    return {k: eff[i] for i, k in enumerate(ids)}, w


def gc_km(la1, lo1, la2, lo2):
    p1, p2, dl = np.radians(la1), np.radians(la2), np.radians(lo2 - lo1)
    return 6371.0 * np.arccos(np.clip(np.sin(p1) * np.sin(p2) + np.cos(p1) * np.cos(p2) * np.cos(dl), -1, 1))


def unseen(eff, loc, k):
    """Inverse-distance mean of the other stations' effects within R_KM of station k (none -> zeros)."""
    la, lo = loc[k]
    num, den = 0.0, 0.0
    for j, e in eff.items():
        if j == k:
            continue
        dkm = gc_km(la, lo, *loc[j])
        if dkm <= R_KM:
            wt = 1.0 / max(dkm, 50.0)
            num, den = num + wt * e, den + wt
    return num / den if den else np.zeros_like(next(iter(eff.values())))


def corrected(m, y, st, years, loc, mode):
    """-> member dict with the shift applied, 2-fold over the two DEV years (mode 'own' = E8, 'unseen' = E9)."""
    out = {v: m[v].copy() for v in m}
    for fy, sy in ((2022, 2023), (2023, 2022)):
        fit, sco = years == fy, years == sy
        for v in VARS:
            res = y[v] - np.nanmean(m[v], 1)
            eff, _ = effects(res, st, fit)
            for k in np.unique(st[sco]):
                sh = eff.get(k) if mode == "own" else unseen(eff, loc, k)
                if sh is None:
                    continue
                rows = sco & (st == k)
                out[v][rows] = m[v][rows] + sh[None, None, :]
    return out


def selfcheck():
    rng = np.random.default_rng(0)
    st = np.repeat(np.arange(10), 40); H = 5
    true = rng.normal(0, 1.0, (10, H))
    res = true[st] + rng.normal(0, 3.0, (400, H))
    eff, w = effects(res, st, np.ones(400, bool))
    e = np.array([eff[k] for k in range(10)])
    assert (w > 0).all() and (w < 1).all(), w
    assert np.mean((e - true) ** 2) < np.mean((np.array([res[st == k].mean(0) for k in range(10)]) - true) ** 2), "shrinkage must help"
    eff0, w0 = effects(rng.normal(0, 3.0, (400, H)), st, np.ones(400, bool))
    assert np.mean(w0) < 0.5, "pure noise should shrink hard"
    loc = {0: (40.0, -105.0), 1: (41.0, -104.0), 2: (-30.0, 20.0)}
    u = unseen({0: np.ones(2), 1: np.full(2, 3.0), 2: np.full(2, 9.0)}, loc, 0)
    assert np.allclose(u, 3.0), u
    assert np.allclose(unseen({0: np.ones(2), 2: np.full(2, 9.0)}, loc, 0), 0.0)
    print("selfcheck ok")


def main():
    import rebuild_bench as RB, rebuild_exp as RE, earthgram_global as EG
    c, y, m, cl = RB.load()
    base = os.environ.get("E8_BASE", "gx22le_s100_cpu")   # the served bundle_v3_gx22le net, CPU bench (0on device-matched)
    if base != "dev_model":
        m = RB.load_model(base, c)
    dev = c.year.isin([2022, 2023]).to_numpy()
    st, years = c.station.to_numpy(), c.year.to_numpy()
    loc = {k: (float(g.lat.iloc[0]), float(g.lon.iloc[0])) for k, g in c.groupby("station")}
    arms = {"base": m, "e8_own": corrected(m, y, st, years, loc, "own"), "e9_unseen": corrected(m, y, st, years, loc, "unseen")}
    RE.report(f"V3 E8 / E9: pooled balloon random effect on {base} - DEV 2022-23 (2-fold out-of-time)", arms, y, dev, st, base="base", tw=True)
    rng = np.random.default_rng(3)
    sc = {k: RE.scores(e, y, dev) for k, e in {**arms, "clim": cl}.items()}
    res = {}
    for a in ("e8_own", "e9_unseen"):
        worse, low = [], {}
        for met in sc["base"]:
            if not met.startswith("crps"):
                continue
            mu, lo, hi = EG.boot(sc[a][met] - sc["base"][met], st[dev], rng)
            if lo > 0 and mu / np.nanmean(sc["base"][met]) > 0.005:
                worse.append(met)
            if met in ("crps u 0-1 km", "crps v 0-1 km"):
                low[met] = (mu / np.nanmean(sc["base"][met]), lo, hi)
        res[a] = (worse, low)
        print(f"{a}: 0-1 km wind {({k: f'{r:+.2%} CI {l:+.4f}..{h:+.4f}' for k, (r, l, h) in low.items()})}; cells worse {worse}")
    lat = c.lat.to_numpy()[dev]
    reg_fail = []
    for lo_, hi_, nm in REGIONS:
        r = (lat >= lo_) & (lat < hi_)
        if not r.any():
            continue
        line = []
        for met in ("crps u 0-1 km", "crps v 0-1 km"):
            b, e, k = (np.nanmean(sc[x][met][r]) for x in ("base", "e9_unseen", "clim"))
            line.append(f"{met[5]} base {b:.3f} e9 {e:.3f} clim {k:.3f}")
            if e > k and not b > k:
                reg_fail.append(f"{nm} {met}")
        print(f"  region {nm:8s} (n {r.sum():4d}): " + "; ".join(line))
    w8, l8 = res["e8_own"]; w9, l9 = res["e9_unseen"]
    e8 = not w8 and all(h < 0 for _, _, h in l8.values())
    e9 = not reg_fail and not any(lo > 0 for _, lo, _ in l9.values())
    print(f"RESULT e8 pass {e8} (worse {w8}); e9 pass {e9} (region fails {reg_fail})")
    print(f"DONE E8 {'PASS' if e8 else 'FAIL'} E9 {'PASS' if e9 else 'FAIL'}")


if __name__ == "__main__":
    selfcheck() if "--selfcheck" in sys.argv else main()
