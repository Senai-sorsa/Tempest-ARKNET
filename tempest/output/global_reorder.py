"""V3 s1.189 (b), opt-in interim repair of the DEFAULT 0-18 km members (bundle_v3): only WHICH member holds which value
changes, so the set of values at every single height (u, v, T) stays exactly as drawn; each member's height order of u, v and T
is copied from the M nearest real balloons of b5 (2019-21), SimSchaake zone "full" (0-18 km, template j -> member j).
RH, t2m, sp, rh2m are not touched (as the bench, f4_default_repair.py "full").

Bank = b5 balloons with u, v, T at all 44 heights; their feature = member mean of the V3 recipe network on b5
(b5_gxs_lr4nf4k_s100: there is no b5 run of bundle_v3, a stand-in, the mean states are close). Fit on <= 2021 only.
api.GLOBAL_REORDER (default False) applies it in _global_climate_set; off = nothing here runs.

    python -m tempest.output.global_reorder --fit data/kit/v3/s1189/reorder_bank_lr4nf4k_s100.npz
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [p for p in (os.path.join(ROOT, "scripts", "global"),) if p not in sys.path]
import v3_simschaake as SS   # noqa: E402   shortcut, as v3_post: numerics from scripts/global

VARS = ("u", "v", "T")
KIT = os.path.join(ROOT, "data", "kit", "rebuild")
FEATBASE = "gxs_lr4nf4k_s100"
SNAP_BANK = os.path.join(ROOT, "data", "kit", "v3", "s1191", "snap_bank.npz")   # V3 s1.196: local balloons (u, v, T, <= 2021 used)
SHRINK_E = 6   # V3 s1.196 rc6: leading height patterns of the templates shrunk to the members' spread


def local_balloons(B, lat, doy, rng, n=2000, lim=2021):
    """V3 s1.196 (k1_default_reorder.py pick): up to n bank balloons (n, 3, L) within 6 deg latitude and 30 days, years <= lim."""
    dd = abs((B["doy"] - doy + 182.6) % 365.25 - 182.6)
    k = np.flatnonzero((abs(B["lat"] - lat) < 6) & (dd < 30) & (B["year"] <= lim))
    b = B["obs"][np.sort(rng.choice(k, min(n, len(k)), False))].astype(float)
    return b[np.isfinite(b).all((1, 2))]


def shrink_templates(t, x, b, E=SHRINK_E):
    """V3 s1.196 (k1 rc): t (M, 3, L) templates, x (M, 3, L) members, b (n, 3, L) local balloons. Per variable the E leading
    patterns (of b) of the templates are shrunk to the members' spread in them, never widened; the rest is untouched."""
    t = t.copy()
    for q in range(3):
        s = b[:, q].std(0); a = (b[:, q] - b[:, q].mean(0)) / s; e = np.linalg.eigh(a.T @ a)[1][:, ::-1][:, :E]
        d = t[:, q] - t[:, q].mean(0); pt, px = (d / s) @ e, ((x[:, q] - x[:, q].mean(0)) / s) @ e
        t[:, q] = t[:, q].mean(0) + d + ((pt * (np.minimum(px.std(0) / pt.std(0), 1) - 1)) @ e.T) * s
    return t


def fit_bank(out, featbase=FEATBASE):
    """Write the bank (never overwrites): templates t_u / t_v / t_T (nb, 44), feat (nb, 132), mu, sd (over the bank rows), station."""
    import pandas as pd
    assert not os.path.exists(out), f"{out} exists (new name needed)"
    cb = pd.read_csv(os.path.join(KIT, "b5_cases.csv")); assert cb.year.max() <= 2021
    yb = dict(np.load(os.path.join(KIT, "b5_truth.npz"))); zb = dict(np.load(os.path.join(KIT, f"b5_{featbase}.npz")))
    assert list(yb["case"]) == list(zb["case"]) == cb.case.tolist()
    ok = np.all([np.isfinite(yb[v]).all(1) for v in VARS], 0)
    mb = np.concatenate([zb[v].astype(float).mean(1) for v in VARS], 1); ok &= np.isfinite(mb).all(1)
    mu, sd = mb[ok].mean(0), mb[ok].std(0) + 1e-6
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    tmp = out + ".tmp.npz"
    np.savez_compressed(tmp, feat=mb[ok], mu=mu, sd=sd, station=cb.station.to_numpy()[ok].astype(str),
                        **{f"t_{v}": yb[v][ok].astype(float) for v in VARS})
    os.replace(tmp, out)


def load_bank(path):
    with np.load(path) as z:
        return {k: z[k] for k in z.files}


def reorder(x, bank, station=None, shrink=None):
    """x {u|v|T: (M, L)} one case's members -> (copy, used). used False (x returned unchanged) when a value is not finite
    or M exceeds the bank. station: bank templates from it are left out (bench use; the served path passes None).
    shrink (V3 s1.196, opt-in): (snap bank, lat, doy, rng) -> templates shrunk by shrink_templates first (skipped, plain
    s1.189b deal, when fewer than 2 E local balloons or a result is not finite); None = s1.189b exactly."""
    M = x["u"].shape[0]
    if not all(np.isfinite(x[v]).all() for v in VARS):
        return x, False
    fb = (bank["feat"] - bank["mu"]) / bank["sd"]
    q = (np.concatenate([np.asarray(x[v], float).mean(0) for v in VARS]) - bank["mu"]) / bank["sd"]
    d = ((fb - q) ** 2).sum(1)
    if station is not None:
        d = np.where(bank["station"] == str(station), np.inf, d)
    if M > np.isfinite(d).sum():
        return x, False
    nb = np.argsort(d, kind="stable")[:M]
    lev = np.arange(x["u"].shape[1])
    tp = {v: bank[f"t_{v}"][nb] for v in VARS}
    if shrink is not None:
        B, lat, doy, rng = shrink
        b = local_balloons(B, lat, doy, rng)
        if len(b) >= 2 * SHRINK_E:
            with np.errstate(divide="ignore", invalid="ignore"):
                t = shrink_templates(np.stack([np.asarray(tp[v], float) for v in VARS], 1),
                                     np.stack([np.asarray(x[v], float) for v in VARS], 1), b)
            if np.isfinite(t).all():
                tp = {v: t[:, k] for k, v in enumerate(VARS)}
    return {v: SS.shuffle(np.asarray(x[v]), tp[v], lev).astype(np.asarray(x[v]).dtype) for v in VARS}, True


def reorder_flat(x, nh, bank, shrink=None):
    """api layout: x (n, >= 3 nh) with u | v | T in the first three nh-blocks -> (copy, used). shrink: as reorder."""
    r, used = reorder({v: x[:, k * nh:(k + 1) * nh] for k, v in enumerate(VARS)}, bank, shrink=shrink)
    if not used:
        return x, False
    y = x.copy()
    for k, v in enumerate(VARS):
        y[:, k * nh:(k + 1) * nh] = r[v]
    return y, True


if __name__ == "__main__":
    if "--fit" in sys.argv:
        p = sys.argv[sys.argv.index("--fit") + 1]
        fit_bank(p)
        b = load_bank(p)
        print("bank", p, "templates", len(b["feat"]), "stations", len(np.unique(b["station"])))
