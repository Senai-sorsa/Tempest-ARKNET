"""RA77 (user idea 3): learned observation conditioning vs the post-hoc updates, DEV 2022 only (fit year; 2023 = selection, 2024 never).

For each scenario (pad = 10 m, quad = 10-300 m, sonde = whole profile 2 h old; rebuild_bench.OBS_SCEN / obs_case, so the
observations are bit-identical to what the obs-conditioned bench arm saw) it scores, against the unconditioned prior arm:
  RA77  : the obs_head model's arm sampled with --obs <scenario> (rebuild_bench.py model --pt ... --obs ...)
  EnKF  : perturbed-observation ensemble Kalman update of the prior members (linear-Gaussian, what Launch.observe does in spirit),
          gain tapered by exp(-(height above the observed top) / 3 km) (localisation; without it 100 members spread noise aloft)
  rw    : member reweighting, likelihood N(obs; member, R + member variance) (kernel dressing so weights do not collapse)
CRPS % vs the prior per variable x height band (bands above the observed top only, except sonde), 90 % paired-bootstrap CI over
cases, and the 0-1 km wind split by low-level inversion (truth T(300 m) > T(10 m)).
    python scripts/global/rebuild_obs_eval.py PRIOR pad=ARM [quad=ARM] [sonde=ARM]
RA77r, real observations: add file=CSV (ra77_asos_pairs.py output; pad only, the arm benched with --obs-file on the same CSV).
Then only paired cases are scored, and an extra EnKFe column uses R = the empirical obs-minus-truth variance (in-sample, an upper
bound on what a tuned EnKF could do); EnKF keeps the nominal R the head was trained with.
Opt-in year=2023 scores the selection year instead (only 2022 / 2023; 2024+ never).
"""
import os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
import rebuild_bench as RB
from tempest.generator.train import OBS_AGE_SD, OBS_SD

YEAR = 2022
BANDS = dict(pad=[(50, 1000), (1000, 5000), (5000, 18000)], quad=[(500, 3000), (3000, 10000), (10000, 18000)],
             sonde=[(0, 1000), (1000, 5000), (5000, 18000)])


def crps_w(x, y, w):
    """weighted-ensemble CRPS, x (n, M), y (n,), w (n, M) rows summing to 1 -> (n,)."""
    a = (w * np.abs(x - y[:, None])).sum(1)
    b = 0.5 * (w[:, :, None] * w[:, None, :] * np.abs(x[:, :, None] - x[:, None, :])).sum((1, 2))
    return a - b


def obs_cov(age, nlev):
    """R for the observed vector [u levels, v levels, T levels]: instrument error per level + the age error, shared over a variable's levels."""
    blocks = [np.eye(nlev) * OBS_SD[v] ** 2 + (age * OBS_AGE_SD[v]) ** 2 * np.ones((nlev, nlev)) for v in EG.VARS]
    R = np.zeros((3 * nlev, 3 * nlev))
    for k, b in enumerate(blocks):
        R[k * nlev:(k + 1) * nlev, k * nlev:(k + 1) * nlev] = b
    return R


def update(X, Hx, yo, R, rng, loc=None):
    """X (M, D) prior members (all variables x heights), Hx (M, p) their observed part, yo (p,), R (p, p), loc (D,) gain taper ->
    EnKF analysis members (M, D) and reweighting weights (M,)."""
    M = len(X)
    xa, ha = X - X.mean(0), Hx - Hx.mean(0)
    K = (xa.T @ ha / (M - 1)) @ np.linalg.inv(ha.T @ ha / (M - 1) + R)
    if loc is not None:
        K = K * loc[:, None]
    pert = rng.multivariate_normal(np.zeros(len(yo)), R, M)
    Xa = X + (yo + pert - Hx) @ K.T
    d = Hx - yo
    lw = -0.5 * np.einsum("mp,pq,mq->m", d, np.linalg.inv(R + np.diag(Hx.var(0))), d)
    w = np.exp(lw - lw.max())
    return Xa, w / w.sum()


def _check():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(4, 50)); w = np.full((4, 50), 1 / 50)
    assert np.allclose(crps_w(x, np.zeros(4), w), np.abs(x).mean(1) - 0.5 * np.abs(x[:, :, None] - x[:, None, :]).mean((1, 2)))
    X = rng.normal(size=(400, 2)) @ np.array([[1.0, 0.9], [0.0, 0.44]])   # two correlated states, observe the first
    Xa, w = update(X, X[:, :1], np.array([2.0]), np.eye(1) * 0.01, rng)
    assert abs(Xa[:, 0].mean() - 2.0) < 0.1 and Xa[:, 1].mean() > 1.2 and Xa[:, 0].std() < 0.2   # pulled to the obs, the correlated state follows
    assert abs(w.sum() - 1) < 1e-12 and (w * X[:, 0]).sum() > 0.7   # dressed kernel: about halfway to the obs
    assert np.allclose(obs_cov(0.0, 2), np.diag([0.25, 0.25, 0.25, 0.25, 0.09, 0.09]))


def boot(a, b, rng, n=500):
    """mean % change a vs b (per-case scores) with a 90 % paired bootstrap CI."""
    i = rng.integers(0, len(a), (n, len(a)))
    r = 100 * (a[i].mean(1) / b[i].mean(1) - 1)
    return 100 * (a.mean() / b.mean() - 1), np.quantile(r, 0.05), np.quantile(r, 0.95)


def main(prior, arms):
    _check()
    c, y, _, _ = RB.load()
    fpath = arms.pop("file", None)
    year = int(arms.pop("year", YEAR))
    assert year in (2022, 2023), "DEV 2022 or selection 2023 only"
    ftab = None
    if fpath:
        assert set(arms) == {"pad"}, "file= holds 10 m observations: pad only"
        ftab = RB.pd.read_csv(fpath).set_index("case")
    H = np.asarray(EG.heights(), float)
    sel = np.flatnonzero(c.time_utc.str[:4].astype(int).eq(year).to_numpy())
    p = RB.load_model(prior, c)
    inv = y["T"][:, H == 300][:, 0] > y["T"][:, 0]
    for scen, arm in arms.items():
        ztop, _ = RB.OBS_SCEN[scen]
        q = RB.load_model(arm, c)
        lev = np.flatnonzero(H <= ztop)
        rng = np.random.default_rng(7)
        keys = ("RA77", "EnKF", "rw") + (("EnKFe",) if ftab is not None else ())
        sc = {k: {v: [] for v in EG.VARS} for k in ("prior",) + keys}
        if ftab is not None:   # empirical R: obs minus truth at 10 m over the paired cases
            pi = [i for i in sel if c.case.iloc[i] in ftab.index]
            Re = np.diag([np.nanvar(ftab.loc[c.case.iloc[pi], v].to_numpy() - y[v][pi, 0]) for v in EG.VARS])
            print(); print(f"real obs {fpath}: {len(pi)} paired cases; empirical obs-error sd u/v/T " + " / ".join(f"{s:.2f}" for s in np.sqrt(np.diag(Re))))
        used, ess = [], []
        for i in sel:
            if ftab is not None:
                oc = RB.obs_file_case(ftab, c.case.iloc[i], H)
                if oc is None:
                    continue
                o, age = oc
            else:
                o, age = RB.obs_case(y, i, scen, H)
            yo = np.concatenate([o[v][lev] for v in EG.VARS])
            yt = np.stack([y[v][i] for v in EG.VARS])                                  # (3, nh)
            if not (np.isfinite(yo).all() and np.isfinite(q["u"][i]).all()):
                continue
            X = np.concatenate([p[v][i] for v in EG.VARS], 1)                        # (M, 3 nh)
            Hx = np.concatenate([p[v][i][:, lev] for v in EG.VARS], 1)
            loc = np.tile(np.exp(-np.clip(H - min(ztop, H[-1]), 0, None) / 3000.0), 3)
            Xa, w = update(X, Hx, yo, obs_cov(age, len(lev)), rng, loc)
            if ftab is not None:
                Xe, _ = update(X, Hx, yo, Re, rng, loc)
            used.append(i); ess.append(1 / (w ** 2).sum())
            M = X.shape[0]; u = np.full((len(H), M), 1 / M)
            for k, v in enumerate(EG.VARS):
                ok = np.isfinite(yt[k])
                cr = lambda ens, wt: np.where(ok, crps_w(np.nan_to_num(ens.T), np.nan_to_num(yt[k]), wt), np.nan)   # (nh,)
                sc["prior"][v].append(cr(p[v][i], u)); sc["RA77"][v].append(cr(q[v][i], u))
                sc["EnKF"][v].append(cr(Xa[:, k * len(H):(k + 1) * len(H)], u)); sc["rw"][v].append(cr(p[v][i], np.broadcast_to(w, (len(H), M))))
                if ftab is not None:
                    sc["EnKFe"][v].append(cr(Xe[:, k * len(H):(k + 1) * len(H)], u))
        used = np.asarray(used)
        print(f"\n== {scen} (obs <= {ztop:g} m), arm {arm}, {len(used)} cases {year}; reweighting ESS median {np.median(ess):.0f} of {M}")
        print("var  band            RA77 % [90 % CI]          EnKF % [CI]               reweight % [CI]" + ("          EnKF emp-R % [CI]" if ftab is not None else ""))
        for v in EG.VARS:
            S = {k: np.asarray(sc[k][v]) for k in sc}                                 # (n, nh)
            for lo, hi in BANDS[scen]:
                j = (H >= lo) & (H <= hi)
                b = {k: np.nanmean(S[k][:, j], 1) for k in S}
                okc = np.isfinite(b["prior"])
                row = "  ".join("{:+6.1f} [{:+5.1f},{:+5.1f}]".format(*boot(b[k][okc], b["prior"][okc], rng)) for k in keys)
                print(f"{v:4s} {lo:5d}-{hi:<6d}  {row}")
        if scen != "sonde":
            lo, hi = BANDS[scen][0]
            j = (H >= lo) & (H <= hi)
            print(f"  wind {lo}-{hi} m by regime (u and v pooled):")
            for name, m_ in (("inversion", inv[used]), ("no inversion", ~inv[used])):
                b = {k: np.nanmean(np.concatenate([np.asarray(sc[k][v])[:, j] for v in ("u", "v")], 1), 1)[m_] for k in sc}
                okc = np.isfinite(b["prior"])
                print(f"    {name:13s} n {okc.sum():4d}  " + "  ".join(f"{k} {boot(b[k][okc], b['prior'][okc], rng)[0]:+6.1f} %" for k in keys))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        _check(); print("self-check ok"); sys.exit()
    main(sys.argv[1], dict(a.split("=", 1) for a in sys.argv[2:]))
