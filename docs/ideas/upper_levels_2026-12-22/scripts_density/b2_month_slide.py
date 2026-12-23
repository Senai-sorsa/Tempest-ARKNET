"""Does sliding between mid-months (instead of jumping at month ends) also bring the served mean wind above 34 km nearer to the truth?
Arms: hard = served (one table per calendar month); slide = straight line between mid-month values; keep = the same line with nodes
changed so each month's own average stays that of the table. Same rockets (1969-88, never fitted) for every arm, no noise on inputs.
RULE, before the run, on 'slide' (keep is reported): day-to-day step at month ends at most a tenth of hard at 40-64 km (rms);
mean absolute error 40-64 km, u and v, not worse on all flights (upper CI <= +.3 %) and lower (CI below 0) for u on flights within
5 days of a month end. Blocks for the CI: station x month."""
import os, sys
sys.path[:0] = [os.path.abspath("docs/ideas/upper_levels_2026-12-22/scripts_upper_34_80"), "."]
import numpy as np
import w1_wind as w1
from tempest.output import upper_f1a as uf
from w2_noisy import B0

V = dict(np.load("data/kit/v3/upper/laneE/rocket_served2.npz", allow_pickle=True))
ok = V["wsen"].astype(str) != "051"; V = {k: (v[:, ok] if k in "uv" else v[ok]) for k, v in V.items()}
n = len(ok[ok]); C0 = {c: w1.W[f"mls_{c}"].astype(float) for c in "uv"}
ML = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]); start = np.r_[0, np.cumsum(ML)[:-1]]; mid = start + ML / 2


def weights(doy, keep=False):
    """(n, 12) shares of the monthly tables on day-of-year (0-based, with fraction)."""
    d = np.asarray(doy, float) % 365.25; x = np.r_[mid[-1] - 365.25, mid, mid[0] + 365.25]
    j = np.clip(np.searchsorted(x, d, side="right") - 1, 0, 12); f = (d - x[j]) / (x[j + 1] - x[j])
    w = np.zeros((len(d), 12)); i = np.arange(len(d)); w[i, (j - 1) % 12] += 1 - f; w[i, j % 12] += f
    return w @ KEEP if keep else w


fine = np.arange(0, 365.25, .05); own = np.searchsorted(start, fine, side="right") - 1
M = np.stack([weights(fine)[own == k].mean(0) for k in range(12)]); KEEP = np.linalg.inv(M)


def layer(dd, c, knot, w):
    out = 0
    for k in range(12):                                          # the layer is linear in the table
        p = w1.layer(dict(dd, month=np.full(len(knot), k)), c, 0 * knot)[0]
        out = out + w[:, [k]] * p
    return out + knot[:, None] * w1.layer(dict(dd, month=np.zeros(len(knot), int)), c, knot)[1]


if __name__ == "__main__":
    doy = V["doy"] + V["hour"] / 24; dd = {k: V[k] for k in ("lat", "lon", "month", "year", "doy", "hour")}
    X = np.zeros((n, 5, uf.Z.size)); X[:, :, :9] = V["X"]; X[:, 4] = V["X"][:, 4, :1]
    _, mu, _ = uf.predict(B0, dict(dd, X=X)); z = uf.geometric(w1.ZO) / 1e3
    own = np.eye(12)[V["month"].astype(int)]; Wt = {"hard": own, "slide": weights(doy), "keep": weights(doy, True)}
    P = {a: np.stack([.5 * mu[:, 1] + .5 * layer(dd, "u", X[:, 1, 8], w), layer(dd, "v", X[:, 2, 8], w)], 1) for a, w in Wt.items()}
    ck = np.stack([.5 * mu[:, 1] + .5 * w1.layer(dd, "u", X[:, 1, 8])[0], w1.layer(dd, "v", X[:, 2, 8])[0]], 1)
    print("flights", n, "| hard arm against the plain layer function, largest gap m/s", np.abs(ck - P["hard"]).max().round(4))
    # served steps at month ends: same flight inputs, clock moved over the border (the network's own change is included)
    rng = np.random.default_rng(0); s = rng.permutation(n)[:3000]; mb = rng.integers(0, 12, 3000); ds = {k: v[s] for k, v in dd.items()}; st = {}
    for q, off in (("before", -.02), ("after", .02)):
        d = (start[mb] + off) % 365.25; e = dict(ds, month=(mb if off > 0 else (mb - 1) % 12), doy=np.floor(d), hour=(d % 1) * 24)
        m = uf.predict(B0, dict(e, X=X[s]))[1]
        w_ = {"hard": np.eye(12)[e["month"]], "slide": weights(d), "keep": weights(d, True)}
        for a, w in w_.items(): st[a, q] = np.stack([.5 * m[:, 1] + .5 * layer(e, "u", X[s, 1, 8], w), layer(e, "v", X[s, 2, 8], w)], 1)
        st["net", q] = m[:, 1:3]; st["T", q] = m[:, :1]
    print("rms step of the served mean over a month end (.04 day), m/s; km", z.round(0)[::3])
    for a in ("hard", "slide", "keep", "net", "T"):
        r = np.sqrt(((st[a, "after"] - st[a, "before"]) ** 2).mean(0))
        for i in range(len(r)): print(f"  {a:6s} {'K' if a == 'T' else 'uv'[i]}", r[i, ::3].round(2))
    dist = np.abs(doy[:, None] - np.r_[start, 365.25]).min(1); Y = V["Y"]
    blk = np.unique([f"{a}{b}" for a, b in zip(V["st"], V["month"])], return_inverse=True)[1]; nb = blk.max() + 1; wB = rng.multinomial(nb, np.full(nb, 1 / nb), 1000)
    al = np.abs(V["lat"])
    for nm, sel in (("all", al >= 0), ("within 5 days of an end", dist < 5), ("middle", dist >= 10), ("ends, <25 deg", (dist < 5) & (al < 25)), ("ends, 25-50", (dist < 5) & (al >= 25) & (al < 50)), ("ends, >50", (dist < 5) & (al >= 50))):
        for i in (0, 1):
            for lo, hi in ((40, 64), (36, 50), (50, 64)):
                g = (z >= lo) & (z <= hi); e = {a: np.abs(P[a][:, i][:, g] - Y[:, i][:, g]) for a in P}; fin = np.isfinite(e["hard"]) & sel[:, None]
                f = lambda x: np.bincount(blk, np.where(fin, x, 0).sum(1), nb); H = f(e["hard"]); t = f"{nm:24s} {'uv'[i]} {lo}-{hi} km  MAE hard {H.sum()/fin.sum():5.2f}"
                for a in ("slide", "keep"):
                    A = f(e[a]); b = (wB @ A) / (wB @ H) - 1; t += f" | {a} {100*(A.sum()/H.sum()-1):6.2f} % [{100*np.quantile(b,.025):6.2f},{100*np.quantile(b,.975):6.2f}]"
                print(t)
