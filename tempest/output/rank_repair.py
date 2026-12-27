"""V3 s1.195 (opt-in runtime; nothing imports it by default, so default products are unchanged): repair `low_rc6t` of the
recipe's wind rank-order step (SimSchaake high, 10-18 km, u and v each, anchor 9.5 km), the served form of
docs/ideas/upper_levels_2026-12-22/scripts_flight/j2_rank_templates.py variant low_rc6t (with NOSS=1: the step is redone, not stacked).
  1. below 10 km each member's wind takes the fine shape of a real past balloon: 8 joint u-v height patterns of the case's
     candidate balloons (member_snap.candidates), one of the 5 nearest by pattern drawn, then half swap and half deal by rank;
  2. the 100 template balloons (nearest b5 2019-21 balloons by member-mean state) get their 6 leading height patterns at
     9.5-18 km shrunk to the members' spread (never widened; full below 23 deg, none from 35 deg), then the members are
     dealt by rank at 10-18 km as before. Values at each height at 10-18 km stay as they are.
Fit pieces: b5 (2019-21) balloons and b5_lr4nf4k_msw3<r> means (template_bank), the snap bank of s1.191 (balloons <= lim year).
The arithmetic mirrors j2 line for line (same dtypes, same order), so offline == served bit for bit with the same seed
(scripts/global/v3_s1195_rank_repair_judge.py checks it on every case). shortcut: imports from scripts/global, as v3_post.

    from tempest.output import rank_repair as RR
    tb = RR.template_bank("a"); sb = member_snap.load_bank()
    out = RR.low_rc6t(x0, tmean, lat, lon, doy, lst, tb, sb, np.random.default_rng([1, i]))   # x0 (M, 2, 44) u, v
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [p for p in (os.path.join(ROOT, "scripts", "global"),) if p not in sys.path]
import v3_simschaake as SH   # noqa: E402   shortcut, as v3_post: numerics from scripts/global

KIT = os.path.join(ROOT, "data", "kit", "rebuild")
E_LOW, K_LOW, E_RC = 8, 5, 6


def heights():
    import earthgram_global as EG
    return np.asarray(EG.heights(), float)


def template_bank(r, kit=KIT):
    """b5 (2019-21) templates for recipe seed r: SY (n, 2, 44) gap-filled balloon u, v; SM (n, 132) member means u | v | T of
    b5_lr4nf4k_msw3<r>; SS its spread; station, time (pandas Timestamps) to keep a case's own station-days out."""
    import pandas as pd
    H = heights()
    SC = pd.read_csv(os.path.join(kit, "b5_cases.csv")); assert SC.year.max() <= 2021
    ST = pd.to_datetime(SC.time_utc); yb = dict(np.load(os.path.join(kit, "b5_truth.npz")))
    zb = dict(np.load(os.path.join(kit, f"b5_lr4nf4k_msw3{r}.npz")))
    fy = {q: SH.fill_h(yb[q].astype(float), H) for q in "uvT"}
    g = np.all([np.isfinite(fy[q]).all(1) for q in "uvT"], 0) & np.all([np.isfinite(zb[q]).all((1, 2)) for q in "uv"], 0)
    SC = SC[g].reset_index(drop=True); ST = ST[g].reset_index(drop=True)
    SY = np.stack([fy["u"], fy["v"]], 1)[g]; SM = np.concatenate([zb[q].mean(1) for q in "uvT"], 1)[g]; SS = SM.std(0) + 1e-6
    return dict(SY=SY, SM=SM, SS=SS, station=SC.station.to_numpy(), time=ST)


def _deal_t(tb, x0, tmean, M, station, time):
    ms = np.concatenate([x0.mean(0).ravel(), tmean])
    q = np.linalg.norm((tb["SM"] - ms) / tb["SS"], axis=1)
    if station is not None:
        q = q + 1e9 * ((tb["station"] == station) & (abs((tb["time"] - time).dt.days) < 10))
    return tb["SY"][np.argsort(q)[:M]]


def _recolour(t, x, b, E, f, za, zl):
    t = t.copy(); l = np.r_[za, zl]
    for q in range(2):
        s = b[:, q][:, l].std(0); a = (b[:, q][:, l] - b[:, q][:, l].mean(0)) / s; e = np.linalg.eigh(a.T @ a)[1][:, ::-1][:, :E]; d = t[:, q][:, l] - t[:, q][:, l].mean(0)
        pt, px = (d / s) @ e, ((x[:, q][:, l] - x[:, q][:, l].mean(0)) / s) @ e; t[:, q, l] = (d + ((pt * (np.minimum(px.std(0) / pt.std(0), 1) ** f - 1)) @ e.T) * s)
    return t


def low_rc6t(x0, tmean, lat, lon, doy, lst, tb, sb, rng, lim=2021, station=None, time=None, H=None):
    """x0 (M, 2, L) one case's u, v members before the rank-order step (the recipe's dtype, float32); tmean (L,) member-mean T of
    the recipe; tb template_bank(r); sb member_snap.load_bank(); rng np.random.Generator. -> (M, 2, L) in x0's dtype.
    station / time: templates of that station within 10 days are left out (bench use; the served path passes None)."""
    from tempest.output import member_snap as MS
    H = heights() if H is None else H
    zl = np.flatnonzero((H >= 10000) & (H <= 18000)); za = int(np.flatnonzero(H == 9500)[0])
    k, fl = MS.candidates(sb, lat, lon, doy, lst, lim)
    b = sb["obs"][k][:, :2].astype(float); b[fl, 1] *= -1
    xi = x0; mi = xi.mean(0); M = len(xi)
    m, sd = b.mean(0), b.std(0); a = ((b - m) / sd).reshape(len(b), -1); e = np.linalg.eigh(a.T @ a / len(a))[1][:, ::-1][:, :E_LOW]
    fb, fx = a @ e, ((xi - m) / sd).reshape(M, -1) @ e; D = (fx ** 2).sum(1)[:, None] + (fb ** 2).sum(1)[None] - 2 * fx @ fb.T
    nn = np.argpartition(D, K_LOW, 1)[:, :K_LOW]; pick = nn[np.arange(M), rng.integers(0, K_LOW, M)]
    fine = lambda d: d - (((d / sd).reshape(len(d), -1) @ e) @ e.T).reshape(d.shape) * sd   # noqa: E731
    db = fine(b[pick] - m); db -= db.mean(0); n = xi - fine(xi - mi) + db
    n = .5 * n + .5 * np.take_along_axis(np.sort(xi, 0), n.argsort(0).argsort(0), 0); xi = np.concatenate([n[..., :zl[0]], xi[..., zl[0]:]], -1)
    t = _recolour(_deal_t(tb, x0, tmean, M, station, time), xi, b, E_RC, float(np.clip((35 - abs(lat)) / 12, 0, 1)), za, zl)
    o = xi.astype(float).copy()
    for q in range(2):
        o[:, q] = SH.shuffle(xi[:, q].astype(float), t[:, q], zl, za)
    return o.astype(x0.dtype)


def high_rc6t(x0, tmean, lat, lon, doy, lst, tb, sb, lim=2021, station=None, time=None, H=None):
    """V3 s1.214 (PASS 0x1b, opt-in): the high part of low_rc6t alone = j2 variant rc6t (NOSS=1). Nothing below 10 km moves; the
    100 templates' 6 leading patterns at 9.5-18 km are shrunk to the members' spread (tropical taper), then u and v are dealt by
    rank at 10-18 km (anchor 9.5 km). Same inputs as low_rc6t, no rng (the step draws nothing). -> (M, 2, L) in x0's dtype."""
    from tempest.output import member_snap as MS
    H = heights() if H is None else H
    zl = np.flatnonzero((H >= 10000) & (H <= 18000)); za = int(np.flatnonzero(H == 9500)[0])
    k, fl = MS.candidates(sb, lat, lon, doy, lst, lim)
    b = sb["obs"][k][:, :2].astype(float); b[fl, 1] *= -1
    xi = x0; M = len(xi)
    t = _recolour(_deal_t(tb, x0, tmean, M, station, time), xi, b, E_RC, float(np.clip((35 - abs(lat)) / 12, 0, 1)), za, zl)
    o = xi.astype(float).copy()
    for q in range(2):
        o[:, q] = SH.shuffle(xi[:, q].astype(float), t[:, q], zl, za)
    return o.astype(x0.dtype)


def _test():
    """Shapes, dtype, finite output, values at each height at 10-18 km unchanged, same seed -> same output (synthetic bank)."""
    rng = np.random.default_rng(0); H = heights(); L = len(H); M = 20
    sb = dict(obs=rng.normal(size=(3000, 3, L)).cumsum(-1).astype(np.float32), lat=rng.uniform(-20, 20, 3000), lon=rng.uniform(0, 360, 3000),
              doy=rng.uniform(1, 365, 3000), lst=rng.uniform(0, 24, 3000), year=np.full(3000, 2015))
    import pandas as pd
    tb = dict(SY=rng.normal(size=(500, 2, L)).cumsum(-1), SM=rng.normal(size=(500, 3 * L)).astype(np.float32), SS=np.ones(3 * L, np.float32),
              station=np.array(["X"] * 500), time=pd.Series(pd.to_datetime(["2020-01-01"] * 500)))
    x0 = rng.normal(size=(M, 2, L)).cumsum(-1).astype(np.float32); tm = rng.normal(size=L).astype(np.float32)
    o1 = low_rc6t(x0, tm, 5., 30., 100, 12., tb, sb, np.random.default_rng([1, 0]), H=H)
    o2 = low_rc6t(x0, tm, 5., 30., 100, 12., tb, sb, np.random.default_rng([1, 0]), H=H)
    assert o1.shape == x0.shape and o1.dtype == x0.dtype and np.isfinite(o1).all() and np.array_equal(o1, o2)
    j = H >= 10000
    assert np.allclose(np.sort(o1[..., j], 0), np.sort(x0[..., j], 0), atol=1e-5), "10-18 km values changed"
    h1 = high_rc6t(x0, tm, 5., 30., 100, 12., tb, sb, H=H)
    assert h1.shape == x0.shape and h1.dtype == x0.dtype and np.isfinite(h1).all() and np.array_equal(h1, high_rc6t(x0, tm, 5., 30., 100, 12., tb, sb, H=H))
    assert np.array_equal(h1[..., ~j], x0[..., ~j]), "high_rc6t moved a level below 10 km"
    assert np.allclose(np.sort(h1[..., j], 0), np.sort(x0[..., j], 0), atol=1e-5), "high_rc6t changed 10-18 km values"
    print("rank_repair test ok")


if __name__ == "__main__":
    _test()
