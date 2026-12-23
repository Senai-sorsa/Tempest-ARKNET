"""PX3 (2026-12-09, follow-up of the PX2 side finding 0iy): where across heights do S2 members lack the coupling the observations show?
Bands 0-1, 1-5, 5-12, 12-18 km. For each variable and band pair: member-deviation corr (member - ens mean, band means, pooled over
case x member) vs obs-residual corr (obs - ens mean). Under exchangeability (a reliable ensemble) both estimate the same number, so
excess = |member corr| - |obs corr| < 0 means missing cross-height coupling. Station-block bootstrap CI.
Run on DEV 2022-23 and, separately, on B5 (<= 2021 cases, fit side) to see whether a fix could be fit on <= 2021 data.
Rule (set before): the deficit is "actionable" if, for some variable, >= 2 of the 6 band pairs have excess <= -0.10 with CI < 0 on
DEV AND the same pairs have excess < 0 with CI < 0 on B5. Diagnostic only; read-only, CPU; DEV + <= 2021, no 2024-26 data."""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB
from tempest.profiles.to_heights import HEIGHTS
H = np.asarray(HEIGHTS, float); K = "data/kit/rebuild/"
BANDS = {"0-1": H < 1000, "1-5": (H >= 1000) & (H < 5000), "5-12": (H >= 5000) & (H < 12000), "12-18": (H >= 12000) & (H <= 18000)}
PAIRS = [(a, b) for i, a in enumerate(BANDS) for b in list(BANDS)[i + 1:]]
MODEL = os.environ.get("PX3_MODEL", "s2_gx19b_i17c")


def corr(a, b):
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()))


def band_means(X, Y):
    m = np.nanmean(X, 1); d = X - m[:, None]; r = Y - m
    return ({k: np.nanmean(d[..., w], 2) for k, w in BANDS.items()}, {k: np.nanmean(r[:, w], 1) for k, w in BANDS.items()})


def table(X, Y, st, rng, nb=500):
    D, R = band_means(X, Y)
    ok = np.all([np.isfinite(R[k]) & np.isfinite(D[k]).all(1) for k in BANDS], 0)
    D = {k: v[ok] for k, v in D.items()}; R = {k: v[ok] for k, v in R.items()}; s_ = st[ok]
    ix = [np.flatnonzero(s_ == s) for s in np.unique(s_)]
    ex = lambda k, a, b: abs(corr(D[a][k].ravel(), D[b][k].ravel())) - abs(corr(R[a][k], R[b][k]))
    allk = np.arange(ok.sum()); out = {}
    boot = [np.concatenate([ix[j] for j in rng.integers(len(ix), size=len(ix))]) for _ in range(nb)]
    for a, b in PAIRS:
        bs = [ex(k, a, b) for k in boot]
        out[(a, b)] = (corr(D[a].ravel(), D[b].ravel()), corr(R[a], R[b]), ex(allk, a, b), *np.percentile(bs, [2.5, 97.5]))
    return out, int(ok.sum())


def main():
    rng = np.random.default_rng(0)
    # selfcheck: exchangeable synthetic (obs drawn like a member) -> excess CI covers 0
    n, M = 400, 50; base = rng.normal(size=(n, 1, 44)); Z = base + rng.normal(size=(n, M + 1, 1)) * np.linspace(1, 2, 44)
    o, _ = table(Z[:, :M], Z[:, M], np.repeat(np.arange(40), 10), rng, 200)
    assert all(lo < 0.05 and hi > -0.05 for *_, lo, hi in o.values()), o
    c, y, _, _ = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    E = RB.load_model(MODEL, c)
    zb, tb = np.load(K + f"b5_{MODEL}.npz"), np.load(K + "b5_truth.npz"); assert list(zb["case"]) == list(tb["case"])
    yrs = np.array([int(s.split("|")[1][:4]) for s in tb["case"]]); assert yrs.max() <= 2021
    stb = np.array([s.split("|")[0] for s in tb["case"]])
    res = {}
    for v in ("u", "v", "T"):
        res[v] = (table(E[v][dev].astype(float), y[v][dev].astype(float), c.station.to_numpy()[dev], rng),
                  table(zb[v].astype(float), tb[v].astype(float), stb, rng))
    act = False
    for v, ((d, nd), (b, nb_)) in res.items():
        print(f"\n{v} (DEV n {nd}, B5 <= 2021 n {nb_}): pair  member / obs corr, excess [CI]  |  B5 excess [CI]")
        hits = []
        for p in PAIRS:
            md, od, ed, lo, hi = d[p]; _, _, eb, lb, hb = b[p]
            flag = bool(ed <= -0.10 and hi < 0 and eb < 0 and hb < 0)
            hits += [p] * flag
            print(f"  {p[0]:>5}/{p[1]:<5} {md:+.3f} / {od:+.3f}  {ed:+.3f} [{lo:+.3f}, {hi:+.3f}]  |  {eb:+.3f} [{lb:+.3f}, {hb:+.3f}]{'  *' if flag else ''}")
        act |= len(hits) >= 2
    print("\nPX3", "ACTIONABLE (deficit on DEV and on <= 2021)" if act else "NOT ACTIONABLE")


if __name__ == "__main__":
    main()
