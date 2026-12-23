"""Slope of truth on ensemble mean, member-noise free (split-half instrument), and a mean-shrink check.
Fit: b5 (2019-21). DEV 2022-23 is only looked at. 2024 rows are dropped straight after load."""
import sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import earthgram_global as EG
R = "data/kit/rebuild/"; V = EG.VARS; H = EG.heights()
BD = [(n, (H >= lo) & (H < hi)) for n, lo, hi in EG.BANDS]
rng = np.random.default_rng(0)

def load(split, name):
    c = pd.read_csv(R + split + "_cases.csv"); z = np.load(R + name + ".npz")
    k = c.year.isin([2022, 2023] if split == "dev" else [2019, 2020, 2021]).to_numpy()
    assert list(z["case"]) == c.case.tolist()
    return c[k].reset_index(drop=True), {v: z[v][k].astype(np.float32) for v in V}

def halves(x):
    return np.nanmean(x[:, ::2], 1), np.nanmean(x[:, 1::2], 1)

def iv(y, a, b, g):                                   # per-station sums, so the bootstrap is a re-sum
    """sum(y*b)/sum(a*b), symmetrised; g station codes -> slope, lo, hi"""
    n = .5 * np.nansum(y * (a + b), 1); d = np.nansum(np.where(np.isfinite(y), a * b, np.nan), 1)
    N = np.bincount(g, n); D = np.bincount(g, d); i = rng.integers(0, len(N), (1000, len(N)))
    q = N[i].sum(1) / D[i].sum(1)
    return N.sum() / D.sum(), *np.percentile(q, [2.5, 97.5])

def dem(x, key):                                       # demean in group; groups of 1 become 0; NaN stays
    return x - pd.DataFrame(x).groupby(key).transform("mean").to_numpy()

def prep(split, name):
    c, m = load(split, name); _, t = load(split, split + "_truth"); _, cl = load(split, split + "_clim")
    return c, m, t, cl

_y = np.random.default_rng(1).normal(size=(4000, 1)); _e = np.random.default_rng(2).normal(size=(4000, 3))
assert abs(iv(.5 * _y + .1 * _e[:, :1], _y + _e[:, 1:2], _y + _e[:, 2:], np.arange(4000) % 40)[0] - .5) < .08  # toy: noise in m must not attenuate

if __name__ == "__main__":
    for split, name in [("b5", "b5_t46c_le2018"), ("b5", "b5_t59p_b5f"), ("b5", "b5_t59p_balloon_wbank_t17s500"), ("b5", "b5_gxs_lr4nf4k_s100"),
                        ("dev", "t59p_balloon_wbank_t17s500"), ("dev", "gxs_lr4nf4k_s100"), ("dev", "lr4nf4k_msw3a")]:
        c, m, t, cl = prep(split, name); g = pd.factorize(c.station)[0]
        mon = pd.to_datetime(c.time_utc).dt.month.to_numpy(); sm = g * 12 + mon
        for v in V:
            ma, mb = halves(m[v]); ca, cb = halves(cl[v]); s2 = m[v].var(1)
            bad = ~np.isfinite(t[v] + ca + cb); y = np.where(bad, np.nan, t[v])
            A, B = np.where(bad, np.nan, ma), np.where(bad, np.nan, mb)
            for key, lab in ((None, "clim"), (sm, "within")):
                if key is None:
                    f = lambda x, k: x - np.nanmean(x, 0)
                    yy, aa, bb = f(y - .5 * (ca + cb), 0), f(A - ca, 0), f(B - cb, 0)
                else:
                    yy, aa, bb = dem(y, key), dem(A, key), dem(B, key)
                out = []
                for n, L in BD:
                    b, lo, hi = iv(yy[:, L], aa[:, L], bb[:, L], g)
                    r = np.nanmean(aa[:, L] * bb[:, L]) / np.nanmean(s2[:, L])
                    out.append(f"{b:.2f}[{lo:.2f},{hi:.2f}] {r:.3f}")
                print(f"{split} {name[:26]:26s} {v} {lab:6s} " + " | ".join(out), flush=True)
            if v == "T" or v == "u":                          # per year, 12-18 km, clim centre
                L = BD[3][1]; yy, aa, bb = (x - np.nanmean(x, 0) for x in (y - .5 * (ca + cb), A - ca, B - cb))
                print("    by year 12-18:", {int(Y): round(float(iv(yy[c.year == Y][:, L], aa[c.year == Y][:, L], bb[c.year == Y][:, L], pd.factorize(g[c.year == Y])[0])[0]), 2) for Y in sorted(c.year.unique())},
                      "lat:", {n: round(float(iv(yy[k][:, L], aa[k][:, L], bb[k][:, L], pd.factorize(g[k])[0])[0]), 2) for n, k in (("trop", (abs(c.lat) < 25).to_numpy()), ("mid", ((abs(c.lat) >= 25) & (abs(c.lat) < 55)).to_numpy()), ("high", (abs(c.lat) >= 55).to_numpy())) if k.sum() > 30},
                      "season:", {n: round(float(iv(yy[k][:, L], aa[k][:, L], bb[k][:, L], pd.factorize(g[k])[0])[0]), 2) for n, k in (("DJF", np.isin(mon, (12, 1, 2))), ("JJA", np.isin(mon, (6, 7, 8))), ("eq", ~np.isin(mon, (12, 1, 2, 6, 7, 8))))})
