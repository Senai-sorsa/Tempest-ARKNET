"""V3-21b (0pg): a chain tau per code dimension (slow / fast classes) to follow the variable-dependent memory V3-21 found.

V3-21 (0pf): at ~25 h the truth's normal-score PIT memory is T 0.65-0.70, u 0.52 -> 0.73 with height, v 0.43-0.54,
RH 0.29-0.60, while one scalar tau gives a flat ~0.55. The generator has 32 code dimensions; each moves every variable,
but not equally. Steps (DEV 2022-23, ERA5 store, next store time 12-36 h):
  1 sensitivity (fit points): per case a random rho_d in U(0, 1) for every dimension; the members' normal-score memory
    per (variable, height group) is regressed on rho (32 + 1 coefficients).
  2 classes: dimension d is slow when sum_vg b[vg, d] gap[vg] > 0 (gap = truth - model at 57 h, from V3-21's json),
    else fast.
  3 grid (fit points): tau_slow x tau_fast in SLOW x FAST, err = mean |r_model - r_truth| over u v T x 3 groups.
  4 validation (fresh points, other seed): best pair vs scalar 57 h.
Decision rule (set before the run, V3_WORKPLAN V3-21b): adopt as an opt-in (corridor / chain tau per dimension) if on
the validation points err drops by >= 0.02 with the bootstrap CI of the drop above 0; else keep the scalar 57 h.

Run: PYTHONPATH=. python -I scripts/global/v3_21b_dim_tau.py <repo> [--selfcheck] [--tag T]
"""
import json
import os
import sys
import time

import numpy as np

ROOT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "."
os.chdir(ROOT)
sys.path.insert(0, os.path.abspath("."))
sys.path.insert(0, os.path.abspath("scripts/global"))

import v3_20_corridor as base  # noqa: E402
import v3_21_window_persistence as w21  # noqa: E402

OUT = "data/kit/v3"
TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "v3_21b_dim_tau"


def _arg(name, default):
    return [type(default[0])(v) for v in sys.argv[sys.argv.index(name) + 1].split(",")] if name in sys.argv else default


SLOW, FAST = _arg("--slow", [57.0, 90.0, 150.0, 300.0]), _arg("--fast", [24.0, 36.0, 57.0])   # V3-21c: --slow / --fast refine the grid
VARS = _arg("--vars", ["u", "v", "T"])                         # V3-21d: --vars u,v,T,RH scores RH too (classes and err)
N_SENS, N_FIT, N_VAL, NPAIR = 100, 60, 120, 6
GAIN = 0.02


def chain(z0, z1, rho):
    """Per-dimension chain: rho (D,) or scalar."""
    rho = np.asarray(rho, float)
    return (rho * z0 + np.sqrt(1 - rho * rho) * z1).astype(np.float32)


def err_of(rm, rt):
    return float(np.mean([abs(rm[v][g] - rt[v][g]) for v in VARS for g in w21.GROUPS]))


def classes(b, gap):
    """b (F', D) regression slopes per (var, group) row, gap (F',) -> slow mask (D,)."""
    return (gap[:, None] * b).sum(0) > 0


def selfcheck():
    rng = np.random.default_rng(0)
    z0, z1 = rng.standard_normal((2, 50000, 3))
    e = chain(z0, z1, np.array([0.0, 0.5, 0.9]))
    c = [np.corrcoef(z0[:, d], e[:, d])[0, 1] for d in range(3)]
    assert np.allclose(c, [0.0, 0.5, 0.9], atol=0.02) and np.allclose(e.std(0), 1, atol=0.02)
    b = np.array([[1.0, -1.0, 0.2], [0.5, -0.5, -1.0]])
    assert classes(b, np.array([1.0, 0.0])).tolist() == [True, False, True]
    assert classes(b, np.array([0.0, 1.0])).tolist() == [True, False, False]
    print("selfcheck ok")


def main():
    if "--selfcheck" in sys.argv:
        selfcheck()
        return
    selfcheck()
    path = os.path.join(OUT, f"{TAG}.log")
    if os.path.exists(path):
        raise SystemExit(f"{path} exists: new tag needed")
    fh = open(path, "w", encoding="utf-8")

    def log(s):
        line = f"{time.strftime('%H:%M:%S')} {s}"
        print(line, flush=True)
        fh.write(line + "\n")
        fh.flush()
    prev = json.load(open(os.path.join(OUT, "v3_21_window_persistence.json"), encoding="utf-8"))
    rt21, rm21 = prev["r_truth"], prev["r_model"]["57.0"]
    rows = [(v, g) for v in VARS for g in w21.GROUPS]
    gap = np.array([rt21[v][g] - rm21[v][g] for v, g in rows])
    log(f"grid slow {SLOW} fast {FAST} vars {VARS}")
    log(f"gap truth - model(57) from V3-21: " + " ".join(f"{v}{g} {x:+.2f}" for (v, g), x in zip(rows, gap)))
    pts = base.gs.points()
    gen = base.Gen()
    D = gen.g.noise_dim
    rng = np.random.default_rng(211)
    cand = np.flatnonzero(np.abs(pts["lat"]) <= 80)
    perm = rng.permutation(cand)
    sets = dict(sens=perm[:N_SENS], fit=perm[N_SENS:N_SENS + N_FIT], val=perm[N_SENS + N_FIT:N_SENS + N_FIT + N_VAL])
    months = [f"{y}-{m:02d}" for y in (2022, 2023) for m in range(1, 13)]

    def cases(idx, r):
        idx = sorted(int(i) for i in idx)
        x, times = base.load_truth(months, idx)
        dth = (times[1:] - times[:-1]) / np.timedelta64(1, "h")
        okt = np.flatnonzero((dth >= 12) & (dth <= 36))
        return [(k, pi, int(t), float(dth[t])) for k, pi in enumerate(idx) for t in r.choice(okt, NPAIR, replace=False)], x, times

    def mask(rv):
        """(4 NH,) member-memory vector -> (9,) per (u v T, group) means."""
        g = w21.grouped(rv)
        return np.array([g[v][k] for v, k in rows])

    # 1 sensitivity
    cs, x, times = cases(sets["sens"], rng)
    R, Y = [], []
    for c_i, (k, pi, t, dt) in enumerate(cs):
        rho = rng.uniform(0, 1, D)
        z, chi = gen.codes(rng, 2)
        e0 = gen(pts["lat"][pi], pts["lon"][pi], times[t], z[0], chi)
        e1 = gen(pts["lat"][pi], pts["lon"][pi], times[t + 1], chain(z[0], z[1], rho), chi)
        R.append(rho), Y.append(mask(w21.corr_cols(w21.member_ns(e0), w21.member_ns(e1))))
        if c_i % 100 == 0:
            log(f"sensitivity {c_i}/{len(cs)}")
    R, Y = np.array(R), np.array(Y)
    A = np.column_stack([np.ones(len(R)), R])
    coef, *_ = np.linalg.lstsq(A, Y, rcond=None)
    b = coef[1:].T                                                   # (9, D)
    fitted = A @ coef
    r2 = 1 - ((Y - fitted) ** 2).sum(0) / ((Y - Y.mean(0)) ** 2).sum(0)
    slow = classes(b, gap)
    log(f"sensitivity R2 per row {np.round(r2, 2).tolist()}; slow dims {int(slow.sum())} / {D}: {np.flatnonzero(slow).tolist()}")

    def evaluate(cs, x, times, arms, r):
        """arms: {name: rho_fn(dt) -> (D,)} -> {name: grouped model r}, grouped truth r (truth PIT on arm '57')."""
        tr0, tr1, mod = [], [], {a: [] for a in arms}
        for c_i, (k, pi, t, dt) in enumerate(cs):
            z, chi = gen.codes(r, 2)
            e0 = gen(pts["lat"][pi], pts["lon"][pi], times[t], z[0], chi)
            m0 = w21.member_ns(e0)
            tr0.append(w21.ns_rank(e0, x[t, k].astype(np.float64), r))
            for a, fn in arms.items():
                e1 = gen(pts["lat"][pi], pts["lon"][pi], times[t + 1], chain(z[0], z[1], fn(dt)), chi)
                mod[a].append(w21.corr_cols(m0, w21.member_ns(e1)))
                if a == "57":
                    tr1.append(w21.ns_rank(e1, x[t + 1, k].astype(np.float64), r))
            if c_i % 120 == 0:
                log(f"  eval {c_i}/{len(cs)}")
        return {a: np.array(mod[a]) for a in arms}, np.array(tr0), np.array(tr1)

    def arm(ts, tf):
        tau = np.where(slow, ts, tf)
        return lambda dt: np.exp(-dt / tau)
    # 3 grid on fit points
    cs, x, times = cases(sets["fit"], rng)
    arms = {"57": arm(57.0, 57.0)}
    arms.update({f"{ts:g}/{tf:g}": arm(ts, tf) for ts in SLOW for tf in FAST if not (ts == 57 and tf == 57)})
    mod, tr0, tr1 = evaluate(cs, x, times, arms, rng)
    rt = w21.grouped(w21.corr_cols(tr0, tr1))
    grid = {a: err_of(w21.grouped(np.nanmean(mod[a], 0)), rt) for a in arms}
    best = min(grid, key=grid.get)
    log("grid err: " + " ".join(f"{a} {e:.4f}" for a, e in sorted(grid.items(), key=lambda kv: kv[1])))
    # 4 validation
    cs, x, times = cases(sets["val"], np.random.default_rng(2112))
    rv = np.random.default_rng(2113)
    ts, tf = (float(v) for v in best.split("/")) if "/" in best else (57.0, 57.0)
    va = {"57": arm(57.0, 57.0), "best": arm(ts, tf)}
    mod, tr0, tr1 = evaluate(cs, x, times, va, rv)
    rtv = w21.grouped(w21.corr_cols(tr0, tr1))
    rmv = {a: w21.grouped(np.nanmean(mod[a], 0)) for a in va}
    ev = {a: err_of(rmv[a], rtv) for a in va}
    drops = []
    for _ in range(300):
        s = rv.integers(len(tr0), size=len(tr0))
        rtb = w21.grouped(w21.corr_cols(tr0[s], tr1[s]))
        drops.append(err_of(w21.grouped(np.nanmean(mod["57"][s], 0)), rtb) - err_of(w21.grouped(np.nanmean(mod["best"][s], 0)), rtb))
    ci = [float(np.quantile(drops, 0.025)), float(np.quantile(drops, 0.975))]
    drop = ev["57"] - ev["best"]
    adopt = drop >= GAIN and ci[0] > 0
    res = dict(slow_dims=np.flatnonzero(slow).tolist(), sens_r2=np.round(r2, 3).tolist(), grid=grid, best=best,
               tau_slow=ts, tau_fast=tf, val_err=ev, val_drop=drop, val_drop_ci=ci, adopt=bool(adopt),
               val_r_truth=rtv, val_r_model=rmv, cases=dict(sens=N_SENS * NPAIR, fit=N_FIT * NPAIR, val=N_VAL * NPAIR))
    log("RESULT " + json.dumps(res))
    with open(os.path.join(OUT, f"{TAG}.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    log(f"DONE best {best} (slow {ts:g} h on {int(slow.sum())} dims, fast {tf:g} h); val err 57 {ev['57']:.4f} best {ev['best']:.4f}, "
        f"drop {drop:.4f} CI {ci[0]:.4f}..{ci[1]:.4f}; adopt: {adopt}")


if __name__ == "__main__":
    main()
