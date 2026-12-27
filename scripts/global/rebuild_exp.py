"""Post-hoc experiments for docs/plans/REBUILD_PLAN.md on the local bench (scripts/global/rebuild_bench.py). 0 SU.
Fit year 2022, select year 2023 (DEV), confirmation 2024 only with --confirm (once per chosen variant). Never 2025/2026.
  python scripts/global/rebuild_exp.py E1            # Schaake reorder with the station's balloon templates
  python scripts/global/rebuild_exp.py E2 E3 --confirm
Output: printed tables, appended to data/kit/rebuild/exp_<E>.log by the caller."""
import argparse, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
import rebuild_bench as RB

V = EG.VARS
H = EG.heights()
BAND = {b: (H >= lo) & (H < hi) for b, lo, hi in EG.BANDS}
JET, TROP = (H >= 5000) & (H < 16001), (H >= 5000) & (H < 18001)


def vario(x, y, p=0.5):
    """x (n, m, D), y (n, D) -> (n,) variogram score, weights 1/|i-j| (level index), NaN pairs skipped."""
    i, j = np.triu_indices(y.shape[1], 1); w = 1.0 / (j - i)
    t = w * (np.abs(y[:, i] - y[:, j]) ** p - np.nanmean(np.abs(x[:, :, i] - x[:, :, j]) ** p, 1)) ** 2
    return np.nanmean(t, 1) * len(i)


_y = np.random.default_rng(0).normal(size=(2, 5)); assert np.allclose(vario(np.repeat(_y[:, None], 3, 1), _y), 0)


def derived(e):
    """ensemble or truth dict -> {name: (..., 1)} of the quantities the GRAM comparison found weak."""
    spd = np.hypot(e["u"], e["v"])
    j0, j1 = 0, int(np.argmin(abs(H - 1000)))
    return {"minT_5_18": np.nanmin(e["T"][..., TROP], -1)[..., None],
            "jetmax_5_16": np.nanmax(spd[..., JET], -1)[..., None],
            "ushear_0_1": (e["u"][..., j1] - e["u"][..., j0])[..., None],
            "vshear_0_1": (e["v"][..., j1] - e["v"][..., j0])[..., None]}


_DZ = np.gradient(H)                                        # layer thickness (trapezoid) of each level
BW = {"low": np.exp(-H / 1500.0) * _DZ, "high": np.exp(-H / 6000.0) * _DZ}   # B7 / ideas V2 #4: generic ballistic-wind weightings (no vehicle data)
# shortcut: two exponential curves stand in for vehicle-specific weighting functions; swap in the vehicle's curve when the user supplies it


def ballistic(xv, yv, w, min_frac=0.9):
    """xv (n, m, D), yv (n, D), w (D,) -> (xb (n, m, 1), yb (n, 1)): weighted wind mean over the levels the truth has; NaN if < min_frac of the weight is observed."""
    ok = np.isfinite(yv)
    ww = w[None, :] * ok
    frac = ww.sum(1) / w.sum()
    yb = np.where(frac >= min_frac, np.nansum(yv * ww, 1) / np.maximum(ww.sum(1), 1e-12), np.nan)
    xb = np.nansum(xv * ww[:, None, :], 2) / np.maximum(ww.sum(1), 1e-12)[:, None]
    return xb[..., None], yb[:, None]


_xb, _yb = ballistic(np.ones((2, 3, len(H))), np.ones((2, len(H))), BW["low"]); assert np.allclose(_xb, 1) and np.allclose(_yb, 1)


def scores(x, y, sel):
    """-> dict of per-case arrays (n_sel,) for every metric."""
    out = {}
    for v in V:
        cr = EG.crps(x[v][sel], y[v][sel])
        for b, j in BAND.items():
            out[f"crps {v} {b}"] = np.nanmean(cr[:, j], 1)
        out[f"vario {v}"] = vario(x[v][sel], y[v][sel])
    dx, dy = derived({v: x[v][sel] for v in V}), derived({v: y[v][sel] for v in V})
    for k in dx:
        out[k] = EG.crps(dx[k], dy[k])[:, 0]
    for v in ("u", "v"):
        for nm, w in BW.items():
            out[f"bwind {v} {nm}"] = EG.crps(*ballistic(x[v][sel], y[v][sel], w))[:, 0]
    return out


def tails(x, y, sel, st, q=0.9, thr=None):
    """T44 / OPEN-05: threshold-weighted CRPS (chaining v(z) = max(z, t) or min(z, t)) for wind speed above, and T above and below, the
    station's q / 1-q quantile per height. Thresholds come from the scored truth itself, the same for every arm (a relative comparison only).
    thr (mr.01, I-00a, opt-in): frozen thresholds from tempest.scoring.tail_thresholds.load()["thresholds"]; None = the rule above. A station
    or height without a frozen threshold is left out of the cell for every arm."""
    xs, ys = (np.hypot(d["u"][sel], d["v"][sel]) for d in (x, y))
    out, s_ = {}, st[sel]
    for name, xx, yy, qq, f in (("spd>q90", xs, ys, q, np.maximum), ("T>q90", x["T"][sel], y["T"][sel], q, np.maximum),
                                ("T<q10", x["T"][sel], y["T"][sel], 1 - q, np.minimum)):
        t = np.full(yy.shape, np.nan)
        for k in np.unique(s_):
            m = s_ == k
            if thr is None:
                t[m] = np.nanquantile(yy[m], qq, 0)
            elif str(k) in thr[name]:
                t[m] = thr[name][str(k)]
        cr = EG.crps(f(xx, t[:, None]), f(yy, t))
        for b, j in BAND.items():
            out[f"tw {name} {b}"] = np.nanmean(cr[:, j], 1)
    return out


def coverage(x, y, sel):
    r = {}
    for v in V:
        xx, yy = x[v][sel], y[v][sel]; ok = np.isfinite(yy)
        for lo, hi in ((5, 95), (1, 99)):
            ql, qh = np.nanpercentile(xx, lo, 1), np.nanpercentile(xx, hi, 1)
            okq = ok & np.isfinite(ql) & np.isfinite(qh)   # audit AUD-030: an all-NaN arm is not a hit
            r[f"miss{lo}-{hi} {v}"] = np.mean(((yy < ql) | (yy > qh))[okq])
    return r


def report(name, cands, y, sel, st, base="model", tw=False):
    """cands {label: ensemble dict}; paired vs base with a station-block bootstrap. tw=True adds the T44 tail cells (default off)."""
    rng = np.random.default_rng(3)
    sc = {k: {**scores(e, y, sel), **(tails(e, y, sel, st) if tw else {})} for k, e in cands.items()}
    rows, log = [], []
    for met in sc[base]:
        r = {"metric": met, base: np.nanmean(sc[base][met])}
        for k in cands:
            if k == base:
                continue
            m, lo, hi = EG.boot(sc[k][met] - sc[base][met], st[sel], rng)
            verdict = 'better' if hi < 0 else 'worse' if lo > 0 else 'tie'
            r[k] = f"{m / r[base]:+.1%} {verdict}"
            log.append(dict(metric=met, variant=k, base_mean=float(r[base]), rel=float(m / r[base]), rel_lo=float(lo / r[base]),
                            rel_hi=float(hi / r[base]), verdict=verdict))
        rows.append(r)
    cov = pd.DataFrame({k: coverage(e, y, sel) for k, e in cands.items()})
    for k in cands:
        log += [dict(metric=met, variant=k, value=float(val)) for met, val in cov[k].items()]
    paper_log(name, base, int(sel.sum()), log)
    print(f"\n### {name}  (n = {sel.sum()})\n")
    print(pd.DataFrame(rows).to_string(index=False, float_format="%.3f"))
    m = next(iter(cands.values()))[V[0]].shape[1]
    exp = [2 * (p / 100 * (m - 1) + 1) / (m + 1) for p in (5, 1)]   # percentile index h -> P(rank <= h+1 of m+1), both sides
    print(f"\nmiss rates (nominal 0.10 / 0.02; a perfectly calibrated {m}-member ensemble misses {exp[0]:.3f} / {exp[1]:.3f})\n")
    print(cov.to_string(float_format="%.3f"))


def paper_log(name, base, n, rows):
    """B4: append every reported number to data/kit/rebuild/results.jsonl (append only; one source for paper tables/figures)."""
    import json, datetime
    from tempest import runinfo     # V3 0wi: which code produced each row (rows written before 2026-12-21 have no git field)
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    exp = name.split()[0]
    g = runinfo.git_state()
    with open(os.path.join(RB.OUT, "results.jsonl"), "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(dict(time=stamp, exp=exp, table=name, base=base, n=n, ci="95% station-block bootstrap", **r,
                                    git=g["commit"], git_dirty=g["dirty"])) + "\n")


def fill_levels(t):
    """(n, m, D) with NaN -> linearly filled along height (edge values held), for ranking only."""
    out = t.copy()
    for idx in np.ndindex(t.shape[:2]):
        r = t[idx]; ok = np.isfinite(r)
        if ok.sum() >= 2 and not ok.all():
            out[idx] = np.interp(np.arange(len(r)), np.flatnonzero(ok), r[ok])
        elif not ok.any():
            out[idx] = 0.0
    return out


def schaake(x, tmpl, joint=True):
    """Reorder members per height so their ranks follow the template members' ranks (Clark et al. 2004).
    joint: one template sounding per member for all variables (cross-variable structure too)."""
    out = {}
    for v in V:
        t = fill_levels(tmpl[v])
        rk = np.argsort(np.argsort(t + 1e-9 * np.random.default_rng(0).random(t.shape), 1), 1)   # rank of each template member
        xs = np.sort(x[v], 1)                                                  # NaN last
        out[v] = np.take_along_axis(xs, rk, 1)
    return out


def e1(c, y, m, cl, st, sel_dev, sel_conf, confirm):
    ok = np.isfinite(cl["u"]).any((1, 2))
    cands = {"model": m, "schaake_balloon": schaake(m, cl)}
    for v in V:
        assert np.allclose(np.nanmean(EG.crps(cands["schaake_balloon"][v][ok], y[v][ok])), np.nanmean(EG.crps(m[v][ok], y[v][ok])), equal_nan=True)
    cands = {k: {v: np.where(ok[:, None, None], e[v], m[v]) for v in V} for k, e in cands.items()}
    cands["station_clim"] = {v: np.where(ok[:, None, None], cl[v], m[v]) for v in V}
    report("E1 Schaake reorder with the station's 1991-2020 balloons (same month, hour +-2 h) - DEV 2022-23", cands, y, sel_dev & ok, st)
    if confirm:
        report("E1 confirmation 2024", cands, y, sel_conf & ok, st)


def pit_fit(x, y, groups):
    """NaN-aware version of tempest.calibrate.pit_recal.fit (that one counts a NaN truth as PIT 0)."""
    from tempest.calibrate import pit_recal as PR
    pit = PR.pit_values(x, y, np.random.default_rng(0))
    pit[~np.isfinite(y)] = np.nan
    ginv = np.zeros((int(groups.max()) + 1, len(PR.GRID)))
    for g in range(len(ginv)):
        p = pit[:, groups == g].ravel(); p = np.sort(p[np.isfinite(p)])
        cdf = np.maximum.accumulate(np.searchsorted(p, PR.GRID, "right") / len(p)); cdf[-1] = 1.0
        ginv[g] = np.interp(np.linspace(0, 1, len(PR.GRID)), cdf + 1e-9 * np.arange(len(PR.GRID)), PR.GRID)
    return dict(ginv=ginv, groups=groups, m=np.array(x.shape[1]))


def band_groups():
    g = np.zeros(len(H), int)
    for k, j in enumerate(BAND.values()):
        g[j] = k
    return g


def zone(c):
    a = np.abs(c.lat.to_numpy())
    return np.where(a < 23.5, 0, np.where(a < 60, 1, 2))


def e2(c, y, m, cl, st, sel_dev, sel_conf, confirm):
    """isotonic PIT recalibration per var x band (optionally x latitude zone), fit 2022, select on 2023."""
    from tempest.calibrate import pit_recal as PR
    fit, sel = (c.year == 2022).to_numpy(), (c.year == 2023).to_numpy()
    g, zn = band_groups(), zone(c)
    cands = {"model": m}
    for damp in (1.0, 0.5):
        cands[f"pit_band_d{damp}"] = {v: PR.apply(pit_fit(m[v][fit], y[v][fit], g), m[v], damp) for v in V}
        out = {v: m[v].copy() for v in V}
        for z in range(3):
            for v in V:
                t = pit_fit(m[v][fit & (zn == z)], y[v][fit & (zn == z)], g)
                out[v][zn == z] = PR.apply(t, m[v][zn == z], damp)
        cands[f"pit_band_zone_d{damp}"] = out
    report("E2 PIT recalibration, fit 2022 - SELECT 2023", cands, y, sel, st)
    if confirm:
        report("E2 confirmation 2024", cands, y, sel_conf, st)
    return cands


def e3(c, y, m, cl, st, sel_dev, sel_conf, confirm):
    """mixture: k of the M members replaced by station balloon-climatology members, weight per var x band fit on 2022 (grid 0-1),
    variants: free, capped at 0.5, and a single pooled weight per var; select on 2023."""
    fit, sel = (c.year == 2022).to_numpy(), (c.year == 2023).to_numpy()
    ok = np.isfinite(cl["u"]).any((1, 2))
    M = m["u"].shape[1]

    def mix(v, j, w, rows):
        k = int(round(w * M))
        return np.concatenate([m[v][rows][:, :M - k][..., j], cl[v][rows][:, :k][..., j]], 1)

    def best(v, j, grid):
        r = fit & ok
        return min(grid, key=lambda w: np.nanmean(EG.crps(mix(v, j, w, r), y[v][r][:, j])))
    cands = {"model": m}
    for name, grid, per_band in (("mix_free", np.arange(0, 1.01, 0.1), True), ("mix_cap05", np.arange(0, 0.51, 0.1), True),
                                 ("mix_pooled", np.arange(0, 1.01, 0.1), False)):
        out = {v: m[v].copy() for v in V}; ws = []
        for v in V:
            parts = list(BAND.values()) if per_band else [np.ones(len(H), bool)]
            for j in parts:
                w = best(v, j, grid); ws.append(f"{v}{w:.1f}")
                k = int(round(w * M))
                rows = ok
                blended = np.concatenate([m[v][rows][:, :M - k], cl[v][rows][:, :k]], 1)
                out[v][np.ix_(rows, np.arange(M), np.flatnonzero(j))] = blended[..., j]
        print(f"E3 {name} weights (u/v/T x bands): {' '.join(ws)}")
        cands[name] = out
    report("E3 balloon-climatology mixture, fit 2022 - SELECT 2023", cands, y, sel & ok, st)
    if confirm:
        report("E3 confirmation 2024", cands, y, sel_conf & ok, st)
    return cands


def e4(c, y, m, cl, st, sel_dev, sel_conf, confirm):
    """stacks of the E1-E3 picks: mix_cap05 (fit 2022) -> [PIT recal per var x band x zone, damp 0.5, refit on the mixed 2022] -> Schaake
    reorder with the balloon templates (last, so every member is one coherent profile again). Select on 2023."""
    import contextlib, io
    from tempest.calibrate import pit_recal as PR
    fit, sel = (c.year == 2022).to_numpy(), (c.year == 2023).to_numpy()
    ok = np.isfinite(cl["u"]).any((1, 2))
    with contextlib.redirect_stdout(io.StringIO()):
        mx = e3(c, y, m, cl, st, sel_dev, sel_conf, False)["mix_cap05"]
    g, zn = band_groups(), zone(c)
    pz = {v: mx[v].copy() for v in V}
    for z in range(3):
        for v in V:
            r = fit & (zn == z)
            pz[v][zn == z] = PR.apply(pit_fit(mx[v][r], y[v][r], g), mx[v][zn == z], 0.5)
    keep = lambda e: {v: np.where(ok[:, None, None], e[v], m[v]) for v in V}
    cands = {"model": m, "schaake": keep(schaake(m, cl)), "mix_cap05": mx, "mix_schaake": keep(schaake(mx, cl)),
             "mix_pitz_schaake": keep(schaake(pz, cl))}
    report("E4 stacks, fit 2022 - SELECT 2023", cands, y, sel & ok, st)
    if confirm:
        report("E4 confirmation 2024 (once)", cands, y, sel_conf & ok, st)


def t1(c, y, m, cl, st, sel_dev, sel_conf, confirm):
    """loss-term arms trained locally (scripts/global/rebuild_t1.sh), raw output, paired vs the local t1_base; DEV 2022-23."""
    import glob
    arms = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(RB.OUT, "t1_*.npz")))
    assert "t1_base" in arms, "run scripts/global/rebuild_t1.sh t1_base first"
    cands = {a: RB.load_model(a, c) for a in arms}
    report("T1 loss-term arms (local 1M-row build, 4000 steps, raw) vs t1_base - DEV 2022-23", cands, y, sel_dev, st, base="t1_base")
    if confirm:
        report("T1 confirmation 2024", cands, y, sel_conf, st, base="t1_base")


def tser(prefix):
    """T2-T8 model-side arms (configs/rebuild/<prefix>_*.toml, trained by rebuild_t1.sh <arm>), raw output, paired vs t1_base."""
    def run(c, y, m, cl, st, sel_dev, sel_conf, confirm):
        import glob
        ref = [a for a in ("t1_derived03",) if os.path.exists(os.path.join(RB.OUT, a + ".npz"))]   # the T1 pick, the base the later arms build on
        arms = ["t1_base"] + ref + sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(RB.OUT, prefix.lower() + "_*.npz")))
        assert len(arms) > 1 + len(ref) and os.path.exists(os.path.join(RB.OUT, "t1_base.npz")), f"no {prefix} arm benched yet"
        cands = {a: RB.load_model(a, c) for a in arms}
        report(f"{prefix} model-side arms (local 1M-row build, 4000 steps, raw) vs t1_base - DEV 2022-23", cands, y, sel_dev, st, base="t1_base")
        if confirm:
            report(f"{prefix} confirmation 2024", cands, y, sel_conf, st, base="t1_base")
    return run


def borrow(c, cl, far=False):
    """case -> template index from ANOTHER station (same month, launch hour within 3 h): nearest one, or with far=True a
    random station >= 3000 km away (control). Simulates a site with no balloon record of its own. -1 if none."""
    t = pd.to_datetime(c.time_utc); mon, hr = t.dt.month.to_numpy(), t.dt.hour.to_numpy()
    la, lo = np.radians(c.lat.to_numpy()), np.radians(c.lon.to_numpy())
    ok = np.isfinite(cl["u"]).any((1, 2)); st = c.station.to_numpy(); rng = np.random.default_rng(5)
    idx = np.full(len(c), -1)
    for i in range(len(c)):
        dh = np.abs(hr - hr[i]); dh = np.minimum(dh, 24 - dh)
        k = np.flatnonzero(ok & (st != st[i]) & (mon == mon[i]) & (dh <= 3))
        if not len(k):
            continue
        d = 6371 * np.arccos(np.clip(np.sin(la[i]) * np.sin(la[k]) + np.cos(la[i]) * np.cos(la[k]) * np.cos(lo[k] - lo[i]), -1, 1))
        if far:
            k, d = k[d >= 3000], d[d >= 3000]
            idx[i] = rng.choice(k) if len(k) else -1
        else:
            idx[i] = k[np.argmin(d)]
    return idx


def e5(c, y, m, cl, st, sel_dev, sel_conf, confirm):
    """Schaake for sites WITHOUT their own balloon record: templates borrowed from the nearest other station vs a random far
    station (control) vs the station's own (E1 reference). Nothing fitted -> DEV 2022-23."""
    ok = np.isfinite(cl["u"]).any((1, 2))
    near, far = borrow(c, cl), borrow(c, cl, far=True)
    d = 6371 * np.arccos(np.clip(np.sin(np.radians(c.lat)) * np.sin(np.radians(c.lat.to_numpy()[near])) + np.cos(np.radians(c.lat))
                                 * np.cos(np.radians(c.lat.to_numpy()[near])) * np.cos(np.radians(c.lon.to_numpy()[near] - c.lon)), -1, 1))
    use = ok & (near >= 0) & (far >= 0)
    print(f"nearest borrowed station: median {np.median(d[use]):.0f} km, 90th pct {np.percentile(d[use], 90):.0f} km")
    tmpl = lambda ix: {v: cl[v][np.where(ix >= 0, ix, 0)] for v in V}
    cands = {"model": m, "schaake_own": schaake(m, cl), "schaake_nearest": schaake(m, tmpl(near)), "schaake_far": schaake(m, tmpl(far))}
    cands = {k: {v: np.where(use[:, None, None], e[v], m[v]) for v in V} for k, e in cands.items()}
    report("E5 Schaake with borrowed templates (no own balloon record) - DEV 2022-23", cands, y, sel_dev & use, st)
    near_close = use & (d < 1000)
    report("E5 subset: nearest station < 1000 km - DEV 2022-23", cands, y, sel_dev & near_close, st)
    if confirm:
        report("E5 confirmation 2024", cands, y, sel_conf & use, st)


def e6(c, y, m, cl, st, sel_dev, sel_conf, confirm):
    """the E4 pick at sites WITHOUT their own balloon record: mixture (cap 0.5, weights refit on 2022) + Schaake, both from the
    nearest other station's balloon climatology; variant: only where that station is < 1000 km, else the model. Select 2023."""
    import contextlib, io
    near = borrow(c, cl)
    la, lo = np.radians(c.lat.to_numpy()), np.radians(c.lon.to_numpy()); nn = np.where(near >= 0, near, 0)
    d = 6371 * np.arccos(np.clip(np.sin(la) * np.sin(la[nn]) + np.cos(la) * np.cos(la[nn]) * np.cos(lo[nn] - lo), -1, 1))
    own = np.isfinite(cl["u"]).any((1, 2))
    sel = (c.year == 2023).to_numpy() & own & (near >= 0)      # same cases as E4, so the own-record pick is comparable
    cands = {"model": m}
    for tag, use in (("near", near >= 0), ("near1000", (near >= 0) & (d < 1000))):
        cn = {v: np.where(use[:, None, None], cl[v][nn], np.nan) for v in V}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            mx = e3(c, y, m, cn, st, sel_dev, sel_conf, False)["mix_cap05"]
        print(tag, [l for l in buf.getvalue().splitlines() if "mix_cap05 weights" in l][0])
        cands[f"{tag}_mix_schaake"] = {v: np.where(use[:, None, None], schaake(mx, cn)[v], m[v]) for v in V}
    with contextlib.redirect_stdout(io.StringIO()):
        mo = e3(c, y, m, cl, st, sel_dev, sel_conf, False)["mix_cap05"]
    cands["own_mix_schaake"] = {v: np.where(own[:, None, None], schaake(mo, cl)[v], m[v]) for v in V}
    report("E6 mixture + Schaake from the NEAREST OTHER station's balloons, fit 2022 - SELECT 2023", cands, y, sel, st)
    if confirm:
        report("E6 confirmation 2024", cands, y, (c.year == 2024).to_numpy() & own & (near >= 0), st)

def mix_pick(c, y, m, cl, st, sel_dev, sel_conf):
    """the E3/E4 pick's marginals (mix_cap05, weights fit on 2022) without printing."""
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        return e3(c, y, m, cl, st, sel_dev, sel_conf, False)["mix_cap05"]


def tail_stretch(x, s, q):
    """push the members beyond the case's q / 100-q ensemble percentiles away from them by factor s (core untouched, monotone)."""
    ql, qh = np.nanpercentile(x, q, 1)[:, None], np.nanpercentile(x, 100 - q, 1)[:, None]
    return np.where(x > qh, qh + s * (x - qh), np.where(x < ql, ql + s * (x - ql), x))


def pinball(x, y, tau):
    """quantile score of the ensemble tau-quantile, (n, D)."""
    qx = np.nanpercentile(x, 100 * tau, 1)
    return np.where(y >= qx, tau * (y - qx), (1 - tau) * (qx - y))


def p7(c, y, m, cl, st, sel_dev, sel_conf, confirm):
    """tail-only stretch on top of the pick (mix_cap05 -> Schaake): factor per var x band fit on 2022 by the 1 % + 99 % quantile
    score (a proper score for the tails), q = 5 or 10; select on 2023 (paired vs mix_schaake)."""
    fit, sel = (c.year == 2022).to_numpy(), (c.year == 2023).to_numpy()
    ok = np.isfinite(cl["u"]).any((1, 2))
    mx = mix_pick(c, y, m, cl, st, sel_dev, sel_conf)
    keep = lambda e: {v: np.where(ok[:, None, None], e[v], m[v]) for v in V}
    cands = {"mix_schaake": keep(schaake(mx, cl))}
    for q in (5, 10):
        out, ws = {v: mx[v].copy() for v in V}, []
        for v in V:
            for b, j in BAND.items():
                r = fit & ok
                loss = lambda s_: np.nanmean(pinball(tail_stretch(mx[v][r][..., j], s_, q), y[v][r][:, j], 0.01)
                                             + pinball(tail_stretch(mx[v][r][..., j], s_, q), y[v][r][:, j], 0.99))
                s_ = min((1.0, 1.25, 1.5, 2.0, 2.5, 3.0), key=loss); ws.append(f"{v}{s_:g}")
                out[v][..., j] = tail_stretch(mx[v][..., j], s_, q)
        print(f"P7 q{q} stretch (u/v/T x bands): {' '.join(ws)}")
        cands[f"tail{q}_schaake"] = keep(schaake(out, cl))
    report("P7 tail-only stretch on the pick, fit 2022 - SELECT 2023", cands, y, sel & ok, st, base="mix_schaake")
    if confirm:
        report("P7 confirmation 2024", cands, y, sel_conf & ok, st, base="mix_schaake")


def support_points(z, n):
    """z (M, F) -> indices of n members chosen greedily to minimise the energy distance to all M (Mak & Joseph 2018 style)."""
    d = np.sqrt(((z[:, None] - z[None]) ** 2).sum(-1))
    a = d.mean(1); pick = []; A = B = 0.0; ds = np.zeros(len(z))
    for k in range(n):
        cost = 2 * (A + a) / (k + 1) - (B + 2 * ds + 0) / (k + 1) ** 2
        cost[pick] = np.inf
        i = int(np.argmin(cost)); pick.append(i)
        A += a[i]; B += 2 * ds[i]; ds += d[i]
    return np.array(pick)


_z = np.random.default_rng(1).normal(size=(60, 3)); _p = support_points(_z, 10)
assert len(set(_p)) == 10 and abs(_z[_p].mean(0)).max() < abs(_z[:10].mean(0)).max() + 0.5


def p8(c, y, m, cl, st, sel_dev, sel_conf, confirm):
    """representative members: n of the M joint profiles by energy-distance support points vs n random members (what a user
    with a small Monte Carlo budget gets); joint vector = u, v, T at all heights, standardised per case and column. DEV 2022-23."""
    rng = np.random.default_rng(5)
    f = {v: fill_levels(m[v]) for v in V}
    for n in (10, 20):
        sp, rd = {v: np.empty(m[v].shape[:1] + (n,) + m[v].shape[2:]) for v in V}, {v: np.empty(m[v].shape[:1] + (n,) + m[v].shape[2:]) for v in V}
        for i in range(len(c)):
            z = np.concatenate([(f[v][i] - np.nanmean(f[v][i], 0)) / (np.nanstd(f[v][i], 0) + 1e-6) for v in V], 1)
            z = np.nan_to_num(z)
            ip, ir = support_points(z, n), rng.choice(len(z), n, replace=False)
            for v in V:
                sp[v][i], rd[v][i] = m[v][i, ip], m[v][i, ir]
        report(f"P8 {n} representative members (support points) vs {n} random, of 100 - DEV 2022-23",
               {f"rand{n}": rd, f"support{n}": sp}, y, sel_dev, st, base=f"rand{n}")


def p5(c, y, m, cl, st, sel_dev, sel_conf, confirm):
    """ECC / Schaake hybrid: the model's own member order kept in one band, balloon-template order elsewhere. DEV 2022-23."""
    ok = np.isfinite(cl["u"]).any((1, 2))
    sch = schaake(m, cl)
    cands = {"model": m, "schaake": sch}
    for b, j in BAND.items():
        cands[f"own_{b.replace(' ', '')}"] = {v: np.where(j, m[v], sch[v]) for v in V}
    cands["own_0-5km"] = {v: np.where(BAND["0-1 km"] | BAND["1-5 km"], m[v], sch[v]) for v in V}
    report("P5 ECC/Schaake hybrid (model order kept in one band) - DEV 2022-23", cands, y, sel_dev & ok, st, base="schaake")


def analog_bank(c, m, kind):
    """station's 1991-2020 balloons (same month, hour +-2 h) nearest to the model's ensemble-mean profile (u, v, T standardised
    by the pool's spread; the truth is never used). kind 'near': the M nearest; 'wide': M at random from the 3M nearest.
    Cached in data/kit/rebuild/dev_clim_analog_<kind>.npz (never overwritten)."""
    f = os.path.join(RB.OUT, f"dev_clim_analog_{kind}.npz")
    if not os.path.exists(f):
        rng = np.random.default_rng(11)
        M = EG.M
        out = {v: np.full((len(c), M, len(H)), np.nan, np.float32) for v in V}
        for s_, g in c.groupby("station"):
            t, *_, pr = EG.load_station(os.path.join(ROOT, "data", "igra_heights", s_ + ".npz"))
            base = t.year <= 2020
            for i, r in zip(g.index, g.itertuples()):
                tc = pd.Timestamp(r.time_utc)
                dh = np.abs(((t.hour - tc.hour) + 12) % 24 - 12)
                idx = np.flatnonzero(base & (t.month == tc.month) & (dh <= 2))
                if len(idx) < 10:
                    continue
                dist = np.zeros(len(idx)); cnt = np.zeros(len(idx))
                for v in V:
                    pool = pr[v][idx]; sd = np.nanstd(pool, 0) + 1e-6
                    dd = ((pool - np.nanmean(m[v][i], 0)) / sd) ** 2
                    dist += np.nansum(dd, 1); cnt += np.isfinite(dd).sum(1)
                dist = np.where(cnt > 0, dist / np.maximum(cnt, 1), np.inf)
                order = idx[np.argsort(dist)]
                if kind == "near":
                    pick = order[:M] if len(order) >= M else rng.choice(order, M)
                else:
                    top = order[:3 * M]
                    pick = rng.choice(top, M, replace=len(top) < M)
                for v in V:
                    out[v][i] = pr[v][pick]
        np.savez_compressed(f, case=c.case.to_numpy(str), **out)
    z = np.load(f); assert list(z["case"]) == c.case.tolist()
    return {v: z[v].astype(float) for v in V}


def p4(c, y, m, cl, st, sel_dev, sel_conf, confirm):
    """analog Schaake: templates (and mixture members) from the station's past soundings nearest to the model's ensemble mean,
    not random same-month dates. Mixture weights refit on 2022 for each bank; select on 2023 (paired vs the current pick)."""
    sel = (c.year == 2023).to_numpy()
    ok = np.isfinite(cl["u"]).any((1, 2))
    keep = lambda e: {v: np.where(ok[:, None, None], e[v], m[v]) for v in V}
    mx = mix_pick(c, y, m, cl, st, sel_dev, sel_conf)
    cands = {"mix_schaake": keep(schaake(mx, cl)), "schaake": keep(schaake(m, cl))}
    for kind in ("near", "wide"):
        ca = analog_bank(c, m, kind)
        cands[f"schaake_an{kind}"] = keep(schaake(m, ca))
        cands[f"mix_schaake_an{kind}"] = keep(schaake(mx, ca))
        mxa = mix_pick(c, y, m, ca, st, sel_dev, sel_conf)
        cands[f"mixan_schaake_an{kind}"] = keep(schaake(mxa, ca))
    report("P4 analog Schaake / analog mixture (templates nearest the model mean), fit 2022 - SELECT 2023", cands, y, sel & ok, st,
           base="mix_schaake")
    if confirm:
        report("P4 confirmation 2024", cands, y, (c.year == 2024).to_numpy() & ok, st, base="mix_schaake")


EXPS = {"E1": e1, "E2": e2, "E3": e3, "E4": e4, "E5": e5, "E6": e6, "T1": t1, "T3": tser("T3"), "T4": tser("T4"), "T6": tser("T6"), "T6A": tser("T6A"), "T1F": tser("T1_fair"), "T19": tser("T19"), "T7": tser("T7"), "T8": tser("T8"), "P4": p4, "P5": p5, "P7": p7, "P8": p8}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("exp", nargs="+", choices=sorted(EXPS))
    ap.add_argument("--confirm", action="store_true", help="also score 2024 (once per chosen variant)")
    a = ap.parse_args()
    c, y, m, cl = RB.load()
    assert c.year.max() <= 2024
    st = c.station.to_numpy()
    for e in a.exp:
        EXPS[e](c, y, m, cl, st, c.year.isin([2022, 2023]).to_numpy(), (c.year == 2024).to_numpy(), a.confirm)
