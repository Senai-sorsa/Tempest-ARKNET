"""V3 s2.09: DoL v2 on top of the 0sab pad update (stack_atmosphere.observe_pad: localised EnGMF, 10-14 km height taper).

v2 = the same hybrid update with
  * Huber QC per component before the mixture weights: the innovation of each kernel is whitened with eigh(S) and each
    whitened component contributes Huber rho (k = 1.345) instead of z^2 / 2, so one wild reading component cannot collapse
    the weights onto a few kernels;
  * eigh (1 thread: OMP/MKL/OPENBLAS pinned to 1 before numpy loads) in place of inv for S^-1, deterministic across machines;
  * RTPS alpha 0.45 (Whitaker & Hamill 2012): posterior anomalies scaled per dimension by 1 + alpha (sd_b - sd_a) / sd_a.
  DI-Cal before DoL: s1.52 closed without a ship, so there is nothing to apply (stated in the log).
Arms vs base = the 0sab observe_pad update: v2 (the plan's spec) and, after a 60-case DEV smoke showed RTPS undoing the pad
update at 10 m (post sd 2.9 vs reading sd 1.0), variants huber, rtps_aloft (RTPS alpha (1 - a): none where the EnGMF acts),
v2_aloft = huber + rtps_aloft. Rule (set before the full run): every arm scored on FIT B5 2021; the variant passing the gate
on FIT with the most better cells is picked; DEV 2022-23 once for v2 and the pick. PASS if v2 or the pick passes on DEV.
Gate (V3_SPRINT_PLAN s2.09), DEV 2022-23 (data/kit/cmp, the 0sa bench; FIT = b5 2021):
  cov90 of the posterior 5-95 % member interval over the unobserved truth (u, v, T, all levels above 10 m) in [0.85, 0.94];
  posterior sd at the observed level below the reading sd (OBS_SD) for u, v and T (median over cases);
  no u / v / T x band CRPS cell worse than base by more than 0.5 %.
    python -I scripts/global/v3_s209_dol_v2.py --tag s209 [--selfcheck] [--max N]"""
import os
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_k] = "1"
import sys, json, argparse
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
os.chdir(ROOT)
import numpy as np
import v3_10_lowwind as L
import v3_14_engmf as E14
import earthgram_global as EG
from tempest.calibrate.engmf import _prep, enkf_update
from tempest.output.stack_atmosphere import OBS_BETA, OBS_SD, OBS_Z, OBS_LOC_Z, _height_taper

H, V = L.H, L.V
NH = len(H)
OBS = [0, NH, 2 * NH]
A = np.tile(np.where(H <= OBS_Z[0], 1.0, np.where(H >= OBS_Z[1], 0.0,
                                                   0.5 * (1 + np.cos(np.pi * (H - OBS_Z[0]) / (OBS_Z[1] - OBS_Z[0]))))), 3)
LOC = _height_taper(H, OBS_LOC_Z)
HUBER_K, RTPS = 1.345, 0.45


def huber(z, k=HUBER_K):
    a = np.abs(z)
    return np.where(a <= k, 0.5 * z * z, k * a - 0.5 * k * k)


def engmf_v2(X, obs_idx, y, r, beta, rng, loc=None, qc=True):
    """tempest.calibrate.engmf.engmf_update with eigh for S^-1 and (qc) Huber weights; same rng draw order."""
    X, mu, Aa, PHt, HPHt = _prep(X, obs_idx, loc)
    M = len(X)
    r = np.asarray(r, float); y = np.asarray(y, float)
    S = beta * HPHt + np.diag(r ** 2)
    lam, Q = np.linalg.eigh(S)
    Si = (Q / lam) @ Q.T
    K = beta * PHt @ Si
    Hx = np.where(np.isfinite(X[:, obs_idx]), X[:, obs_idx], mu[obs_idx])
    d = y[None] - Hx
    z = (d @ Q) / np.sqrt(lam)                                # whitened innovations, components independent under S
    ll = -huber(z).sum(1) if qc else -0.5 * (z * z).sum(1)
    w = np.exp(ll - ll.max()); w /= w.sum()
    pick = np.searchsorted(np.cumsum(w), (rng.random() + np.arange(M)) / M).clip(0, M - 1)
    centre = X[pick] + d[pick] @ K.T
    j = rng.integers(0, M, M)
    eta = np.sqrt(beta) * Aa[j]
    e = rng.standard_normal((M, len(obs_idx))) * r
    return centre + eta - (eta[:, obs_idx] + e) @ K.T


def rtps(prior, post, alpha=RTPS):
    sb, sa = np.nanstd(prior, 0, ddof=1), np.nanstd(post, 0, ddof=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        f = np.where(sa > 0, 1 + alpha * (sb - sa) / sa, 1.0)
    m = np.nanmean(post, 0)
    return m + (post - m) * f


def hybrid_v2(X, obs_idx, y, r, beta, rng, a, loc=None, qc=True, alpha=RTPS, aloft=False):
    """stack_atmosphere.observe_pad's hybrid_update with engmf_v2 and RTPS on the blended result (alpha 0 = no RTPS;
    aloft: per-dimension alpha (1 - a), no relaxation where the EnGMF pad update acts)."""
    k = enkf_update(X, obs_idx, y, r, rng, loc=loc)
    g = engmf_v2(X, obs_idx, y, r, beta, rng, loc=loc, qc=qc)
    mg, mk = np.nanmean(g, 0), np.nanmean(k, 0)
    m = a * mg + (1 - a) * mk
    with np.errstate(invalid="ignore"):
        mid = m + (a * (g - mg) + (1 - a) * (k - mk)) / np.sqrt(a ** 2 + (1 - a) ** 2)
    out = np.where(a == 0, k, np.where(a == 1, g, mid))
    return rtps(X, out, alpha * (1 - a) if aloft else alpha) if alpha else out


ARMS = {"v2": dict(qc=True, alpha=RTPS), "huber": dict(qc=True, alpha=0.0), "rtps_aloft": dict(qc=False, alpha=RTPS, aloft=True),
        "v2_aloft": dict(qc=True, alpha=RTPS, aloft=True)}     # v2 = the plan's spec; the rest are variants picked on FIT


def arm(F, y, kw):
    if kw is None:
        from tempest.calibrate.engmf import hybrid_update
        return E14.run(F, y, lambda X, yi, g: hybrid_update(X, OBS, yi, OBS_SD, OBS_BETA, g, A, loc=LOC))
    return E14.run(F, y, lambda X, yi, g: hybrid_v2(X, OBS, yi, OBS_SD, OBS_BETA, g, A, loc=LOC, **kw))


def cov90(E, ys):
    hit = n = 0
    for v in V:
        lo, hi = np.nanpercentile(E[v], 5, 1), np.nanpercentile(E[v], 95, 1)
        t = ys[v]; ok = np.isfinite(t) & np.isfinite(lo)
        hit += int(((t >= lo) & (t <= hi) & ok).sum()); n += int(ok.sum())
    return hit / n


def obs_sd(E):
    return {v: float(np.nanmedian(np.nanstd(E[v][:, :, 0], 1, ddof=1))) for v in V}


def selfcheck():
    rng = np.random.default_rng(0)
    X = rng.standard_normal((100, 3 * NH)); y = np.array([0.5, -0.5, 0.2])
    from tempest.calibrate.engmf import engmf_update
    a = engmf_update(X, OBS, y, OBS_SD, OBS_BETA, np.random.default_rng(3))
    b = engmf_v2(X, OBS, y, OBS_SD, OBS_BETA, np.random.default_rng(3), qc=False)
    assert np.allclose(a, b, atol=1e-9), "eigh path != inv path without QC"
    z = np.linspace(-5, 5, 101)
    assert np.allclose(huber(z)[np.abs(z) <= HUBER_K], 0.5 * z[np.abs(z) <= HUBER_K] ** 2) and np.all(huber(z) <= 0.5 * z * z + 1e-12)
    P = rng.standard_normal((100, 5)); Q = 0.3 * P[:, :] + 1.0
    R = rtps(P, Q, 0.45); sb, sa, sr = P.std(0, ddof=1), Q.std(0, ddof=1), R.std(0, ddof=1)
    assert np.allclose(sr, 0.45 * sb + 0.55 * sa) and np.allclose(R.mean(0), Q.mean(0))
    assert np.allclose(rtps(P, P, 0.45), P)
    print("selfcheck ok", flush=True)


def score(label, cd, F, y, names, say):
    import io, contextlib
    ys = E14.unobs(y); st = cd.station.to_numpy()
    say(f"\n#### {label}: {len(cd)} cases, M {F['u'].shape[1]}")
    base = arm(F, y, None)
    res = {"base": {"cov90": cov90(base, ys), "obs_sd": obs_sd(base)}}
    say(f"base (0sab): cov90 {res['base']['cov90']:.3f}  post sd at 10 m " + str({v: round(s, 3) for v, s in res['base']['obs_sd'].items()}))
    cb = L.cells(base, ys)
    for name in names:
        E = arm(F, y, ARMS[name])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            better, worse = L.compare(base, E, ys, st, f"{label} {name} vs base (0sab)")
        say(buf.getvalue().rstrip().replace("% CRPS vs V2", "% CRPS vs base"))
        cc = L.cells(E, ys)
        rel = {f"{v}{b}": 100 * (float(np.nanmean(cc[(v, b)]) / np.nanmean(cb[(v, b)])) - 1) for v in V for b in L.BAND}
        r = {"cov90": cov90(E, ys), "obs_sd": obs_sd(E), "rel_pct": rel, "better": [f"{v}{b}" for v, b in better],
             "worse": [f"{v}{b}" for v, b in worse]}
        r["gate"] = {"cov90": 0.85 <= r["cov90"] <= 0.94, "sd_below_obs": all(r["obs_sd"][v] < s for v, s in zip(V, OBS_SD)),
                     "no_band_worse_0p5": max(rel.values()) <= 0.5}
        res[name] = r
        say(f"{name}: cov90 {r['cov90']:.3f}  post sd at 10 m " + str({v: round(s, 3) for v, s in r['obs_sd'].items()})
            + f"  max cell {max(rel.values()):+.2f} %  gate {r['gate']}")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="s209"); ap.add_argument("--selfcheck", action="store_true"); ap.add_argument("--max", type=int)
    a = ap.parse_args()
    selfcheck()
    if a.selfcheck:
        return
    log = f"data/kit/v3/{a.tag}.log"
    if os.path.exists(log):
        raise SystemExit(f"{log} exists: use a new --tag")
    lines = []
    def say(s=""):
        print(s, flush=True); lines.append(s)
    D = "data/kit/cmp/"
    cd, raw, C, y = L.load(D + "cmp_v2raw.npz", D + "cmp_clim.npz", D + "cmp_truth.npz", D + "cmp_cases.csv", (2022, 2023))
    assert set(cd.year) <= {2022, 2023}
    F = L.final(raw, C)
    if a.max:
        cd = cd.iloc[:a.max]; F = {v: F[v][:a.max] for v in V}; y = {v: y[v][:a.max] for v in V}
    say(f"V3 s2.09 DoL v2; Huber k {HUBER_K}, RTPS {RTPS}, eigh 1 thread; DI-Cal: s1.52 closed (no ship), nothing applied")
    res = {}
    B = "data/kit/rebuild/"
    cb_, rb, clb, yb = L.load(B + "b5_gx22le_s100.npz", B + "b5_clim.npz", B + "b5_truth.npz", B + "b5_cases.csv", (2021,))
    assert cb_.year.max() <= 2021
    Fb = L.final(rb, clb)
    if a.max:
        cb_ = cb_.iloc[:a.max]; Fb = {v: Fb[v][:a.max] for v in V}; yb = {v: yb[v][:a.max] for v in V}
    res["fit"] = score("FIT B5 2021", cb_, Fb, yb, list(ARMS), say)
    ok_fit = [n for n in ARMS if n != "v2" and all(res["fit"][n]["gate"].values())]
    pick = max(ok_fit, key=lambda n: (len(res["fit"][n]["better"]), n == "v2_aloft"), default=None)
    say(f"\nFIT pick: {pick} (variants passing the gate on FIT: {ok_fit})")
    res["fit_pick"] = pick
    res["dev"] = score("DEV 2022-23", cd, F, y, ["v2"] + ([pick] if pick else []), say)
    ok = any(all(res["dev"][n]["gate"].values()) for n in res["dev"] if n != "base")
    say(f"\nRULE {'PASS' if ok else 'FAIL'}: " + "; ".join(f"{n} {res['dev'][n]['gate']}" for n in res["dev"] if n != "base"))
    res["pass"] = ok
    os.makedirs("data/kit/v3", exist_ok=True)
    open(log, "w").write("\n".join(lines) + "\n")
    json.dump(res, open(f"data/kit/v3/{a.tag}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
