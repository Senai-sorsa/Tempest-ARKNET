"""V3 s1.191 member snap (opt-in last recipe step after `cap`, 0-18 km T only; u, v untouched).

Each member keeps the ensemble mean and its own large-scale departure (E leading T patterns of the local bank);
its fine departure is replaced by that of its own matched real balloon (one of the K nearest in those patterns).
Candidates: bank balloons to `lim` (year), same band of abs(lat) +-8 deg, +-30 days (hemisphere flipped, v negated),
local hour +-2.5 h, never within 1.8 deg (~200 km), widened (x1.6, x2.5, x5) to at least 2,500.
Then steps below 500 m are limited at the Q quantile of the candidates' steps (isotonic, layer mean kept) and
the recipe lapse cap is applied again.

The maths is copied from docs/ideas/upper_levels_2026-12-22/scripts_flight/{s0_bank.py, s1_member_snap.py}
(variant q8_k5_swap_cap_lim5) and cap_T from scripts/global/v3_post_stack.py; nothing is imported from them.
One change for a runtime: the random pick uses a per-case stream default_rng([seed, i]) instead of one stream
over the cases in order, so a case's result does not depend on which other cases are run.

  python -m tempest.output.member_snap --fit OUT.npz     bank from data/train/balloon_pairs.npz (training points, <= 2021)
"""
import os
import numpy as np

BANK = "data/kit/v3/s1191/snap_bank.npz"
VARIANT = "q8_k5_swap_cap_lim5"


def _cyc(a, b, p):
    return abs((a - b + p / 2) % p - p / 2)


def fit_bank(out, pairs="data/train/balloon_pairs.npz", seen="data/train/rebuild_balloon_ft_uvrhT1kdb_c8x.npz"):
    from tempest.profiles.to_heights import PROFILE
    from tempest.geo import global_store as gs
    assert not os.path.exists(out), f"{out} exists (never overwrite)"
    p = np.load(pairs); t = p["time"]; pt = p["point"]; yr = t.astype("datetime64[Y]").astype(int) + 1970
    sn = np.unique(np.load(seen)["row_point"]); assert yr.max() <= 2021
    o = p["obs"]; o = np.stack([o[:, PROFILE.index(v)] for v in ("u", "v", "T")], 1)
    k = np.isin(pt, sn) & np.isfinite(o).all((1, 2)); pts = gs.points()
    h = t[k].astype("datetime64[h]"); lat, lon = np.asarray(pts["lat"])[pt[k]], np.asarray(pts["lon"])[pt[k]]
    doy = (h.astype("datetime64[D]") - h.astype("datetime64[Y]").astype("datetime64[D]")).astype(int) + 1
    lst = ((h.astype(int) % 24) + lon / 15.) % 24
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True); tmp = out + ".tmp.npz"
    np.savez(tmp, obs=o[k].astype(np.float32), lat=lat, lon=lon, year=yr[k], doy=doy, lst=lst); os.replace(tmp, out)
    print("bank", out, "profiles", int(k.sum()), "of", len(k), "years", yr[k].min(), yr[k].max(), "points", len(np.unique(pt[k])))
    return out


def load_bank(path=BANK):
    with np.load(path) as d:
        return {k: d[k] for k in d.files}


def candidates(B, lat, lon, doy, lst, lim=2021, need=2500):
    """Indices of the bank candidates for one case and whether each is from the opposite hemisphere."""
    far = np.hypot(B["lat"] - lat, _cyc(B["lon"], lon, 360) * np.cos(np.radians(lat))) > 1.8
    d = _cyc(B["doy"], doy, 365.25); opp = _cyc(B["doy"], doy + 182.6, 365.25)
    s = np.where(B["lat"] * lat >= 0, d, opp); q = (B["year"] <= lim) & far; dl = abs(abs(B["lat"]) - abs(lat))
    for f in (1, 1.6, 2.5, 5):
        k = np.where(q & (dl < 8 * f) & (s < 30 * f) & (_cyc(B["lst"], lst, 24) < 2.5 * f))[0]
        if len(k) >= need:
            break
    return k, B["lat"][k] * lat < 0


def cap_T(T, h):
    """Copy of v3_post_stack.cap_T: lapse cap, isotonic, layer mean kept, 10.5 K/km 300-1000 m, 9.8 K/km above."""
    from scipy.optimize import isotonic_regression
    j = h >= 300; z = h[j]; mid = (z[1:] + z[:-1]) / 2
    g = np.r_[0, np.cumsum(np.where(mid < 1000, .0105, .0098) * np.diff(z))]; ww = np.gradient(z); s = T[..., j] + g; out = T.copy()
    for i in zip(*np.where((np.diff(s, axis=-1) < -1e-9).any(-1))):
        s[i] = isotonic_regression(s[i], weights=ww).x
    out[..., j] = s - g
    return out


def snap_case(x, b, flip, h, rng, E=8, K=5, Q=.05):
    """x (M, 3, L) members u, v, T of one case; b (n, 3, L) candidate balloons; returns new T (M, L) before the cap."""
    from scipy.optimize import isotonic_regression
    b = b.astype(float).copy(); b[flip, 1] *= -1; m = b.mean(0); s = b.std(0); xm = x.mean(0); XT = x[:, 2].astype(float)
    a = (b[:, 2] - m[2]) / s[2]; w, e = np.linalg.eigh(a.T @ a / len(a)); e = e[:, ::-1][:, :E]
    fb, fx = a @ e, ((XT - m[2]) / s[2]) @ e
    D = (fx ** 2).sum(1)[:, None] + (fb ** 2).sum(1)[None] - 2 * fx @ fb.T
    nn = np.argpartition(D, K, 1)[:, :K]; pick = nn[np.arange(len(nn)), rng.integers(0, K, len(nn))]
    w2, e2 = np.linalg.eigh(a.T @ a); e2 = e2[:, ::-1][:, :E]

    def fine(d):
        return d - ((d / s[2]) @ e2) @ e2.T * s[2]
    dx = XT - xm[2]; db = fine(b[pick, 2] - m[2]); db -= db.mean(0); Z = xm[2] + (dx - fine(dx)) + db
    j = h <= 500; ww = np.gradient(h[j])
    lim_ = np.quantile(np.diff(b[:, 2][:, j], axis=-1), Q, 0); G_ = np.r_[0, np.cumsum(-lim_)]; s_ = Z[:, j] + G_
    for k in np.where((np.diff(s_, axis=-1) < -1e-6).any(-1))[0]:
        s_[k] = isotonic_regression(s_[k], weights=ww).x
    Z[:, j] = s_ - G_
    return Z


def snap(T, u, v, lat, lon, doy, lst, h, B, lim=2021, seed=1, rows=None):
    """T, u, v (n, M, L); case lat, lon, doy, lst (n,). Returns a copy of T with the snap and the recipe cap applied
    on the chosen rows (default all) whose members are all finite; other rows are returned unchanged."""
    out = np.array(T, dtype=float, copy=True); h = np.asarray(h, float)
    rows = np.arange(len(T)) if rows is None else np.asarray(rows)
    done = np.zeros(len(T), bool)
    for i in rows:
        x = np.stack([u[i], v[i], T[i]], 1).astype(float)
        if not np.isfinite(x).all():
            continue
        k, flip = candidates(B, lat[i], lon[i], doy[i], lst[i], lim)
        if len(k) < 50:
            continue
        out[i] = snap_case(x, B["obs"][k], flip, h, np.random.default_rng([seed, int(i)])); done[i] = True
    if done.any():
        out[done] = cap_T(out[done], h)
    return out, done


if __name__ == "__main__":
    import sys
    a = sys.argv[1:]
    if a[:1] == ["--fit"]:
        fit_bank(a[1] if len(a) > 1 else BANK)
    else:
        raise SystemExit(__doc__)
