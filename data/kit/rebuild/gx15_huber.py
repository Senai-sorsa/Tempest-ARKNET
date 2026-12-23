"""GX15 (epoch1 Mode F P3 part): Huber clip (c 3) on the 10 m observation innovation, EnKF path of the obs conditioning.
Rule (MASTER_PLAN 0dt): on real ASOS 2023 pairs no u/v/T band worse, and with injected 8-sigma spikes on 5 % of cases the
low-band (50-1000 m) error grows less than half as much as without the clip. 2022 pairs are scored too (as a second look).
For one scalar observation the Huber M-estimate is the clipped innovation: y' = m + s clip((y - m) / s, -c, c),
m / s = prior-member mean / sqrt(R + member variance) at the observed level. sigma for the spikes = empirical obs-minus-truth sd.
The RA77b-head part (re-sample the arm on a clipped CSV) needs the GPU: run after GX5.
    python data/kit/rebuild/gx15_huber.py [year=2023] [c=3] [reps=20]
"""
import os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_obs_eval as OE
import rebuild_bench as RB
import earthgram_global as EG

PRIOR, BAND = "i5f_ft", [(50, 1000), (1000, 5000), (5000, 18000)]


def huber_obs(yo, Hx, R, c):
    """clip each observation's innovation at c prior-predictive sd (Huber psi for a scalar obs); c=inf -> yo unchanged."""
    m, s = Hx.mean(0), np.sqrt(np.diag(R) + Hx.var(0))
    return m + s * np.clip((yo - m) / s, -c, c)


REJECT = False   # opt-in (reject=1): gross-error check instead of the clip, |innovation| > c sd -> obs dropped (R huge)


def robust(yo, Hx, R, c):
    """(obs, R) for the EnKF: Huber clip (default) or, with REJECT, background-check rejection; c scalar or per-obs."""
    if not np.any(REJECT):
        return huber_obs(yo, Hx, R, c), R
    m, s = Hx.mean(0), np.sqrt(np.diag(R) + Hx.var(0))
    rej = np.broadcast_to(np.asarray(REJECT, bool), yo.shape)   # True, or one flag per obs (reject these, clip the rest)
    bad = rej & (np.abs(yo - m) > c * s)
    R2 = R.copy(); R2[bad, :] = 0.0; R2[:, bad] = 0.0; R2[bad, bad] = 1e12
    return np.where(bad, m, np.where(rej, yo, huber_obs(yo, Hx, R, c))), R2


SPIKE = 8.0   # spike size in obs-minus-truth sd (spike=..., opt-in; 8 = as before)
TNOX = False   # opt-in (tnox=1): in the robust arm, T observations do not update u / v (gain block zeroed); baseline EnKF unchanged


def update_masked(X, Hx, yo, R, rng, L2):
    """OE.update with a full (D, p) gain taper L2 (same rng order)."""
    M = len(X); xa, ha = X - X.mean(0), Hx - Hx.mean(0)
    K = (xa.T @ ha / (M - 1)) @ np.linalg.inv(ha.T @ ha / (M - 1) + R) * L2
    pert = rng.multivariate_normal(np.zeros(len(yo)), R, M)
    return X + (yo + pert - Hx) @ K.T


def _check():
    rng = np.random.default_rng(1)
    Hx = rng.normal(0, 1, (100, 3)); R = np.eye(3) * 0.25
    yo = np.array([0.5, 20.0, -20.0])
    y2 = huber_obs(yo, Hx, R, 3.0)
    s = np.sqrt(0.25 + Hx.var(0)); m = Hx.mean(0)
    assert np.isclose(y2[0], 0.5) and np.isclose(y2[1], m[1] + 3 * s[1]) and np.isclose(y2[2], m[2] - 3 * s[2])
    assert np.array_equal(huber_obs(yo, Hx, R, np.inf), yo)
    global REJECT
    REJECT, keep = True, REJECT
    y3, R3 = robust(yo, Hx, R, 3.0)
    assert y3[0] == 0.5 and R3[0, 0] == 0.25 and R3[1, 1] == 1e12 and np.isclose(y3[2], m[2])
    REJECT = np.array([False, True, True])
    y4, R4 = robust(yo, Hx, R, 3.0)
    assert np.isclose(y4[1], m[1]) and R4[1, 1] == 1e12 and np.isclose(y4[2], m[2]) and y4[0] == 0.5
    REJECT = keep
    rg = np.random.default_rng(3); X = rg.normal(size=(50, 4)); Hx = X[:, :2]; Rr = np.eye(2) * 0.3
    a1, _ = OE.update(X, Hx, np.ones(2), Rr, np.random.default_rng(5), np.full(4, 0.7))
    a2 = update_masked(X, Hx, np.ones(2), Rr, np.random.default_rng(5), np.full((4, 2), 0.7))
    assert np.allclose(a1, a2)


def run(year, c, reps):
    _check(); OE._check()
    ftab = RB.pd.read_csv(os.path.join(ROOT, "data", "kit", "rebuild", f"ra77_asos_pad_{year}.csv")).set_index("case")
    cs, y, _, _ = RB.load()
    H = np.asarray(EG.heights(), float); lev = np.flatnonzero(H <= 10)
    if np.ndim(c):   # per-variable c (u, v, T) -> one per observation
        c = np.repeat(np.asarray(c, float), len(lev))
    global REJECT
    if np.ndim(REJECT):
        REJECT = np.repeat(np.asarray(REJECT, bool), len(lev))
    p = RB.load_model(PRIOR, cs)
    sel = [i for i in np.flatnonzero(cs.time_utc.str[:4].astype(int).eq(year).to_numpy()) if cs.case.iloc[i] in ftab.index]
    sig = np.array([np.nanstd(ftab.loc[cs.case.iloc[sel], v].to_numpy() - y[v][sel, 0]) for v in EG.VARS])
    print(f"GX15 {year}: {len(sel)} paired cases, obs-minus-truth sd u/v/T " + " / ".join(f"{s:.2f}" for s in sig) + f", c {c}, {reps} spike draws", flush=True)
    loc = np.tile(np.exp(-np.clip(H - 10.0, 0, None) / 3000.0), 3)
    cases = []
    for i in sel:
        oc = RB.obs_file_case(ftab, cs.case.iloc[i], H)
        o, age = oc
        yo = np.concatenate([o[v][lev] for v in EG.VARS])
        if not np.isfinite(yo).all():
            continue
        X = np.concatenate([p[v][i] for v in EG.VARS], 1)
        Hx = np.concatenate([p[v][i][:, lev] for v in EG.VARS], 1)
        cases.append((i, X, Hx, yo, OE.obs_cov(age, len(lev))))
    n, M, nh = len(cases), cases[0][1].shape[0], len(H)
    u = np.full((nh, M), 1 / M)

    def score(spike_mask, spike_sign, cc, seed):
        """per-case band CRPS (n, 3 vars, 3 bands) of the EnKF with clip cc; spikes added on masked cases."""
        rng = np.random.default_rng(seed)
        out = np.full((n, 3, 3), np.nan); prior = np.full((n, 3, 3), np.nan)
        for j, (i, X, Hx, yo, R) in enumerate(cases):
            yj = yo + (SPIKE * sig * spike_sign[j] if spike_mask[j] else 0.0)
            if TNOX and not np.all(np.isinf(cc)):
                L2 = np.repeat(loc[:, None], len(yj), 1); L2[:2 * nh, 2 * len(lev):] = 0.0
                Xa = update_masked(X, Hx, *robust(yj, Hx, R, cc), rng, L2)
            else:
                Xa, _ = OE.update(X, Hx, *robust(yj, Hx, R, cc), rng, loc)
            for k, v in enumerate(EG.VARS):
                yt = y[v][i]; ok = np.isfinite(yt)
                ca = np.where(ok, OE.crps_w(np.nan_to_num(Xa[:, k * nh:(k + 1) * nh].T), np.nan_to_num(yt), u), np.nan)
                cp = np.where(ok, OE.crps_w(np.nan_to_num(p[v][i].T), np.nan_to_num(yt), u), np.nan)
                for b, (lo, hi) in enumerate(BAND):
                    jj = (H >= lo) & (H <= hi)
                    out[j, k, b] = np.nanmean(ca[jj]); prior[j, k, b] = np.nanmean(cp[jj])
        return out, prior

    none = np.zeros(n, bool); sg = np.ones((n, 3))
    base, prior = score(none, sg, np.inf, 7)
    clip, _ = score(none, sg, c, 7)
    rng = np.random.default_rng(0); bt = np.random.default_rng(3)
    print("clean pairs: CRPS % vs prior, EnKF / EnKF+Huber, and Huber vs EnKF % [90 % paired CI]")
    worse = False
    for k, v in enumerate(EG.VARS):
        for b, (lo, hi) in enumerate(BAND):
            a, h, pr = base[:, k, b], clip[:, k, b], prior[:, k, b]
            d, lo5, hi95 = OE.boot(h, a, bt)
            worse |= lo5 > 0
            print(f"  {v} {lo:5d}-{hi:<6d} {100 * (a.mean() / pr.mean() - 1):+6.1f} / {100 * (h.mean() / pr.mean() - 1):+6.1f}   Huber vs EnKF {d:+5.2f} [{lo5:+5.2f},{hi95:+5.2f}]", flush=True)
    gb, gh = [], []
    for r in range(reps):
        mask = np.zeros(n, bool); mask[rng.choice(n, max(1, round(0.05 * n)), replace=False)] = True
        sign = rng.choice([-1.0, 1.0], (n, 3))
        sb, _ = score(mask, sign, np.inf, 100 + r); sh, _ = score(mask, sign, c, 100 + r)
        gb.append(sb[:, :, 0].mean(0) - base[:, :, 0].mean(0)); gh.append(sh[:, :, 0].mean(0) - clip[:, :, 0].mean(0))
    gb, gh = np.array(gb), np.array(gh)
    ratio = gh.mean(0) / gb.mean(0)
    print(f"spikes ({SPIKE:g} sigma, 5 % of cases): growth of mean 50-1000 m CRPS, EnKF / EnKF+Huber, ratio (rule < 0.5)")
    for k, v in enumerate(EG.VARS):
        print(f"  {v}: +{gb[:, k].mean():.4f} / +{gh[:, k].mean():.4f}   ratio {ratio[k]:.2f}")
    ok = (not worse) and (ratio < 0.5).all()
    print(f"GX15 EnKF path {year}: {'PASS' if ok else 'FAIL'} (clean band worse: {worse}; ratios {np.round(ratio, 2).tolist()})", flush=True)


if __name__ == "__main__":
    a = dict(x.split("=", 1) for x in sys.argv[1:])
    yr = int(a.get("year", 2023)); assert yr in (2022, 2023), "DEV years only"
    TNOX = a.get("tnox", "0") == "1"
    SPIKE = float(a.get("spike", 8))
    rj = [v == "1" for v in a.get("reject", "0").split(",")]   # one flag, or u,v,T
    REJECT = rj[0] if len(rj) == 1 else rj
    c = [float(v) for v in a.get("c", "3").split(",")]   # one c, or u,v,T
    run(yr, c[0] if len(c) == 1 else c, int(a.get("reps", 20)))
