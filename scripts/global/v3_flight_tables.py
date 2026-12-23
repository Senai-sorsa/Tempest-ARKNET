"""V3 s1.189 (a), report only: flight tables for a 0-18 km bundle's bench file on the DEV balloons (2022-23, look only).
Maths copied from docs/ideas/upper_levels_2026-12-22/scripts_flight/f1_landing.py and f3_peaks.py (nothing imported from there):
  landing: a body under a parachute released at 1 / 3 / 5 / 12 / 18 km drifts with the wind, displacement = sum (u, v) / w dz,
           w = 8 m/s * exp(z / 14.4 km); fair energy score, share inside the drawn 90 % ellipse (Hotelling limit), error / spread;
  peaks:   largest wind change over 250 m (0-3 km), 500 m (0-5), 1 km (0-18, 8-18), 2 km (0-18), top wind 0-3 / 0-18, its height,
           load index; CRPS, share of balloons below / above the runs' 5-95 %.
Ratios to the first arm with a station bootstrap (2000 draws, seed 0). Earth-GRAM arms (name holds "gram") print no absolute values.

    python scripts/global/v3_flight_tables.py dev_model [other arms ...]     # names of data/kit/rebuild/<arm>.npz
Functions tables(arms) / tables_from(X) return the numbers for judges."""
import os
import sys

sys.path[:0] = [p for p in (".", os.path.dirname(os.path.abspath(__file__))) if p not in sys.path]
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import f as Fd  # noqa: E402

import earthgram_global as EG  # noqa: E402
import rebuild_bench as RB  # noqa: E402

TOPS = (1000, 3000, 5000, 12000, 18000)
SHEARS = ("shear 250 m, 0-3 km", "shear 500 m, 0-5 km", "shear 1 km, 0-18", "shear 1 km, 8-18", "shear 2 km, 0-18")


def _setup():
    c, y, _, _ = RB.load(); H = EG.heights(); yr = c.year.to_numpy(); dev = (yr == 2022) | (yr == 2023)
    assert yr[dev].max() == 2023 and yr[dev].min() == 2022
    Y = np.stack([y["u"][dev], y["v"][dev]], -1).astype(float)
    return c, H, dev, c.station.to_numpy()[dev], Y


def _es(x, t):
    a = np.linalg.norm(x - t[:, None], axis=-1).mean(1); M = x.shape[1]; s = np.zeros(len(x))
    for k in range(1, M):
        s += np.linalg.norm(x - np.roll(x, k, 1), axis=-1).mean(1)
    return a - .5 * s / (M - 1)


def _inside(x, t, q=.9):
    M = x.shape[1]; mu = x.mean(1); d = x - mu[:, None]; C = np.einsum("nmi,nmj->nij", d, d) / (M - 1); e = t - mu
    r = np.einsum("ni,nij,nj->n", e, np.linalg.inv(C), e)
    return r < 2 * (M * M - 1) / (M * (M - 2)) * Fd.ppf(q, 2, M - 2), np.sum(e * e, 1), np.trace(C, axis1=1, axis2=2) * (1 + 1 / M), e


def _ratio(v, b, st, us, rng):
    q = np.isfinite(v) & np.isfinite(b); A = np.array([v[q & (st == s)].sum() for s in us]); B = np.array([b[q & (st == s)].sum() for s in us])
    r = rng.integers(0, len(us), (2000, len(us))); h = 100 * (A[r].sum(1) / B[r].sum(1) - 1)
    return float(100 * (A.sum() / B.sum() - 1)), float(np.quantile(h, .025)), float(np.quantile(h, .975))


def tables_from(X, log=print):
    """X {arm: (n_dev, M, 44, 2) u, v on DEV rows, NaN rows skipped} (first arm = reference) -> {'landing': ..., 'peaks': ...}."""
    c, H, dev, st, Y = _setup(); arms = list(X); us = np.unique(st); out = {"landing": {}, "peaks": {}}
    w = 8 * np.exp(H / 14400.); dz = np.gradient(H)
    W = np.stack([np.where(H <= t, dz / w, 0) for t in TOPS]) / 1e3
    land = lambda x: np.einsum("...hk,th->...tk", x, W)
    fill = np.isfinite(Y).all(-1); ok = np.stack([(fill | (H > t)).all(1) for t in TOPS], 1); yl = land(np.nan_to_num(Y))
    rng = np.random.default_rng(0); S = {}
    log("landing: cases per top " + str(dict(zip(TOPS, ok.sum(0).tolist()))))
    for a in arms:
        x = X[a]; good = np.isfinite(x).all((1, 2, 3)); xl = land(np.nan_to_num(x))
        for i, t in enumerate(TOPS):
            k = ok[:, i] & good; e = np.full(len(k), np.nan); e[k] = _es(xl[k][:, :, i], yl[k][:, i]); S[a, t] = e
            n, er, sp, ev = _inside(xl[k][:, :, i], yl[k][:, i]); cs = pd.Series(n).groupby(st[k]).mean()
            row = dict(n=int(k.sum()), inside90=float(n.mean()), err_spread=float(np.sqrt(er.sum() / sp.sum())))
            line = f"{a[:40]:40s} top {t:6d} n {k.sum()} inside90 {n.mean():.3f} (stations 10-90 % {cs.quantile(.1):.2f}-{cs.quantile(.9):.2f}) err/spread {row['err_spread']:.2f}"
            if a != arms[0]:
                row["es_vs_first"] = _ratio(e, S[arms[0], t], st, us, rng); line += " | energy score vs first %+.1f %% [%+.1f,%+.1f]" % tuple(row["es_vs_first"])
            out["landing"][f"{a}|{t}"] = row; log(line)
    have = np.isfinite(Y).all(-1); full = have.all(1); rng = np.random.default_rng(0)
    lad = {d: [(i, int(np.argmin(abs(H - H[i] - d)))) for i in range(len(H)) if H[i] + d <= H[-1] and abs(H[int(np.argmin(abs(H - H[i] - d)))] - H[i] - d) < .1 * d]
           for d in (250, 500, 1000, 2000)}

    def sh(q, d, lo, hi):
        p = [(i, j) for i, j in lad[d] if H[i] >= lo and H[j] <= hi]; i, j = map(np.array, zip(*p))
        return (np.hypot(*np.moveaxis(q[..., j, :] - q[..., i, :], -1, 0)) / (H[j] - H[i]) * 1e3).max(-1)
    sp = lambda q: np.hypot(q[..., 0], q[..., 1]); Wq = H * np.exp(-H / 8000.)
    F = {SHEARS[0]: lambda q: sh(q, 250, 0, 3000), SHEARS[1]: lambda q: sh(q, 500, 0, 5000), SHEARS[2]: lambda q: sh(q, 1000, 0, 18001),
         SHEARS[3]: lambda q: sh(q, 1000, 8000, 18001), SHEARS[4]: lambda q: sh(q, 2000, 0, 18001),
         "top wind 0-3": lambda q: sp(q)[..., H <= 3000].max(-1), "top wind 0-18": lambda q: sp(q).max(-1),
         "height of top wind": lambda q: H[sp(q).argmax(-1)] / 1e3, "load index": lambda q: (Wq * sp(q)).max(-1) / Wq.max()}
    log(f"peaks: full balloons {int(full.sum())}"); S = {}
    for a in arms:
        x = X[a]; g = full & np.isfinite(x).all((1, 2, 3)); log(f"{a} n {int(g.sum())}"); gram = "gram" in a
        for m, f in F.items():
            p, t = f(x[g]), f(Y[g]); v = np.full(len(g), np.nan); v[g] = EG.crps(p[..., None], t[:, None])[:, 0]; S[a, m] = v
            r = ((p < t[:, None]).mean(1) + (p <= t[:, None]).mean(1)) / 2
            row = dict(n=int(g.sum()), below5=float(np.mean(r < .05)), above95=float(np.mean(r > .95)))
            line = f"  {m:20s} " + ("" if gram else f"balloon {t.mean():6.2f} runs {p.mean():6.2f} ") + f"| below 5 % {row['below5']:.3f} above 95 % {row['above95']:.3f}"
            if a != arms[0]:
                row["crps_vs_first"] = _ratio(v, S[arms[0], m], st, us, rng); line += " | score vs first %+.1f %% [%+.1f,%+.1f]" % tuple(row["crps_vs_first"])
            out["peaks"][f"{a}|{m}"] = row; log(line)
    return out


def load_arm(name):
    c, _, dev, _, _ = _setup()
    z = np.load(os.path.join(RB.OUT, f"{name}.npz")); assert list(z["case"]) == c.case.tolist(), name
    return np.stack([z["u"][dev], z["v"][dev]], -1).astype(float)


def tables(arms, log=print):
    return tables_from({a: load_arm(a) for a in arms}, log)


if __name__ == "__main__":
    tables(sys.argv[1:] or ["dev_model"])
