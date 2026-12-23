"""PX2 (2026-12-09, premise for GX18 4-anchor BL basis, set before any GX18 retrain): does S2's cumsum profile build leak
boundary-layer (<= 2.5 km) member noise to 12-18 km beyond what the observations show?
Per variable u, v, T on DEV 2022-23: member-deviation correlation = corr over (case, member) of (member - ensemble mean)
averaged over <= 2.5 km vs over 12-18 km; obs residual correlation = corr over cases of (obs - ensemble mean), same layers.
A reliable ensemble has the two equal. Leak excess = |member corr| - |obs corr|, station-block bootstrap CI.
Rule: premise holds (GX18 worth a GPU retrain) if leak excess >= 0.10 with CI > 0 for at least one of u, v, T.
Context only: 11 km seam roughness = mean |2nd difference| of the profile at the level nearest 11 km, members / obs.
Read-only, CPU; DEV only, no 2024-26 data."""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB
from tempest.profiles.to_heights import HEIGHTS
H = np.asarray(HEIGHTS, float); BL, UP = H <= 2500, (H >= 12000) & (H <= 18000)
MODEL = os.environ.get("PX2_MODEL", "s2_gx19b_i17c")


def corr(a, b):
    k = np.isfinite(a) & np.isfinite(b); a, b = a[k] - a[k].mean(), b[k] - b[k].mean()
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()))


def stats(X, Y):
    """X (n, M, L) members, Y (n, L) obs -> per-case arrays for the two correlations."""
    m = np.nanmean(X, 1)
    d = X - m[:, None]
    return np.nanmean(d[..., BL], 2), np.nanmean(d[..., UP], 2), np.nanmean((Y - m)[:, BL], 1), np.nanmean((Y - m)[:, UP], 1)


def excess(db, du, ob, ou):
    return abs(corr(db.ravel(), du.ravel())) - abs(corr(ob, ou))


def main():
    rng = np.random.default_rng(0)
    a = rng.normal(size=(300, 20)); assert abs(corr(a.ravel(), (a + 0.01 * rng.normal(size=a.shape)).ravel()) - 1) < 1e-3   # selfcheck
    c, y, _, _ = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c.station.to_numpy()[dev]; u_ = np.unique(st); idx = {s: np.flatnonzero(st == s) for s in u_}
    E = RB.load_model(MODEL, c)
    j11 = int(np.argmin(abs(H - 11000)))
    print(f"PX2 {MODEL}, DEV 2022-23, n {dev.sum()}; BL levels {BL.sum()}, 12-18 km levels {UP.sum()}, seam level {H[j11]:.0f} m")
    hold = False
    for v in ("u", "v", "T"):
        X, Y = E[v][dev].astype(float), y[v][dev].astype(float)
        db, du, ob, ou = stats(X, Y)
        ok = np.isfinite(ob) & np.isfinite(ou) & np.isfinite(db).all(1) & np.isfinite(du).all(1)
        db, du, ob, ou, s_ = db[ok], du[ok], ob[ok], ou[ok], st[ok]
        ix = {s: np.flatnonzero(s_ == s) for s in np.unique(s_)}; keys = list(ix)
        e0 = excess(db, du, ob, ou); bs = []
        for _ in range(1000):
            k = np.concatenate([ix[s] for s in rng.choice(keys, len(keys))]); bs.append(excess(db[k], du[k], ob[k], ou[k]))
        lo, hi = np.percentile(bs, [2.5, 97.5])
        rm = np.nanmean(abs(X[..., j11 - 1] - 2 * X[..., j11] + X[..., j11 + 1])); ro = np.nanmean(abs(Y[:, j11 - 1] - 2 * Y[:, j11] + Y[:, j11 + 1]))
        print(f"{v}: member corr {corr(db.ravel(), du.ravel()):+.3f}  obs resid corr {corr(ob, ou):+.3f}  excess {e0:+.3f} [{lo:+.3f}, {hi:+.3f}]  seam rough members/obs {rm / ro:.2f}")
        hold |= e0 >= 0.10 and lo > 0
    print("PX2", "PASS (premise holds)" if hold else "FAIL (no leak beyond obs)")


if __name__ == "__main__":
    main()
