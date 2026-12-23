"""SpaceX-style audit tests (tempest_arknet_conceptual_spacex_audit.md, 2026-12-11) on the local DEV bench, 2022-23 rows only. 0 SU, read-only
(prints; the caller tees to data/kit/rebuild/aud_sx_<test>_<tag>.log). Never scores 2024+ (the DEV mask is applied before any score).
  python scripts/global/aud_spacex_dev.py X1 X2 X3 X5 X6 X7 --arms gx22k_tfade3 s2_gx19b_i17c
Rules (set before the first run; the first arm is the one judged, the second arm is the paired reference where a test is paired):
  X1 CON-28 3-sigma tails. (a) ensemble-range exceedance per var x band within 0.5x-2x of the nominal 2/(M+1);
     (b) Gaussian-extrapolated +-3 sigma (99.73 %) miss rate per var within 0.5x-2x of 0.0027. PASS = both in >= 10/12 var x band cells
     (a) and 3/3 vars (b). FAIL -> known limit: tail coverage beyond M=100 is not supported (needs M >= 1000 or the EGPD tail, CON-30).
  X2 CON-29 multivariate: average-rank (Thorarinsdottir 2016) multivariate rank histogram of whole 0-18 km u, v, T profiles; PASS if the
     histogram's |slope| and U-shape stay inside the 95 % band of a calibrated ensemble (simulated) for >= 2/3 vars, and the
     profile energy score (u, v jointly) is not worse than the reference arm (CI > 0).
  X3 CON-29 aerodynamic coupling: density rho (hydrostatic from T, p0 fixed: isolates the T path; CON-12 sp spread is out of scope) and
     dynamic-pressure proxy q = rho |V|^2 / 2 in the 8-14 km max-q band. PASS if the q 5-95 miss rate is within +-0.03 of the
     M-member nominal and q CRPS is not worse than the reference arm (CI > 0).
  X5 CON-07 OOD score: does flow unusualness predict error? Per case, Mahalanobis (fit on 2022 truth, Ledoit-Wolf shrinkage) vs
     Euclidean distance of the ensemble mean from the station climatology mean; Spearman rho with the case CRPS on 2023.
     PASS if rho_maha > rho_eucl with the bootstrap CI of the difference > 0 (Mahalanobis is the better OOD trust signal).
  X6 CON-04 winner's curse: split-half replication of the first arm's gain vs the reference: 2022 vs 2023, and even vs odd station
     index. PASS if >= 80 % of the cells better (CI < 0) on full DEV keep the same sign (point estimate < 0) in all 4 halves.
  X7 BS-04 vertical wavenumber PSD (u, v, T anomalies, 2-18 km on the 500 m grid: wavelengths 1-16 km; 100-1000 m is below the aloft
     grid, a known limit, CON-14). PASS if the member PSD / truth PSD is within +-3 dB at every resolved wavelength <= 4 km."""
import argparse, os, sys
import numpy as np
from scipy import stats
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
import rebuild_bench as RB
import rebuild_exp as RE

V, H = EG.VARS, EG.heights()
BAND = RE.BAND
RNG = np.random.default_rng(11)


def x1(a, x, y, st, ref):
    e = x[a[0]]; m = e["u"].shape[1]; nom = 2 / (m + 1)
    ok_a, rows = 0, []
    for v in V:
        lo, hi = np.nanmin(e[v], 1), np.nanmax(e[v], 1)
        out = (y[v] < lo) | (y[v] > hi)
        for b, j in BAND.items():
            okc = np.isfinite(y[v][:, j]) & np.isfinite(lo[:, j])
            r = out[:, j][okc].mean(); ok_a += 0.5 * nom <= r <= 2 * nom
            rows.append(f"{v} {b}: range miss {r:.4f} (nominal {nom:.4f})")
    ok_b = 0
    for v in V:
        mu, sd = np.nanmean(e[v], 1), np.nanstd(e[v], 1, ddof=1)
        z = np.abs(y[v] - mu) / np.maximum(sd, 1e-9); okc = np.isfinite(z)
        r = (z[okc] > 3).mean(); ok_b += 0.00135 <= r <= 0.0054
        rows.append(f"{v}: |z| > 3 miss {r:.4f} (nominal 0.0027)")
    print("\n".join(rows))
    return ok_a >= 10 and ok_b == 3, f"range cells ok {ok_a}/12, 3-sigma vars ok {ok_b}/3"


def avg_rank(ens, obs):
    """ens (m, D), obs (D,) -> average-rank pre-rank of the obs among the m+1 vectors (Thorarinsdottir et al. 2016), 1..m+1."""
    allv = np.vstack([obs[None], ens])
    r = np.argsort(np.argsort(allv, 0), 0).astype(float) + 1        # per-level rank
    s = r.mean(1)
    return 1 + np.sum(s[1:] < s[0]) + RNG.integers(0, np.sum(s[1:] == s[0]) + 1)


def hist_shape(rk, m):
    """-> (slope, ushape) of the rank histogram on [0, 1]: linear and quadratic Legendre coefficients."""
    u = (rk - 0.5) / (m + 1); u = 2 * u - 1
    return np.mean(u) * 3 / 2, np.mean(1.5 * u ** 2 - 0.5) * 5 / 2


def x2(a, x, y, st, ref):
    e = x[a[0]]; m = e["u"].shape[1]; okv = 0; out = []
    for v in V:
        full = np.isfinite(y[v]).all(1) & np.isfinite(e[v]).all((1, 2))
        rk = np.array([avg_rank(e[v][i], y[v][i]) for i in np.where(full)[0]])
        s, q = hist_shape(rk, m)
        sim = [hist_shape(RNG.integers(1, m + 2, len(rk)), m) for _ in range(500)]
        bs, bq = np.percentile(np.abs([t[0] for t in sim]), 95), np.percentile(np.abs([t[1] for t in sim]), 95)
        okv += abs(s) <= bs and abs(q) <= bq
        out.append(f"{v}: n {len(rk)} slope {s:+.3f} (95 % |.| {bs:.3f}) U {q:+.3f} (95 % |.| {bq:.3f})")
    def es(ee):                                                         # energy score of the joint (u, v) profile, NaN levels skipped
        xx = np.concatenate([ee["u"], ee["v"]], 2); yy = np.concatenate([y["u"], y["v"]], 1)
        ok = np.isfinite(yy)
        d1 = np.sqrt(np.nansum(((xx - yy[:, None]) * ok[:, None]) ** 2, 2)).mean(1)
        k = xx.shape[1] // 2
        d2 = np.sqrt(np.nansum(((xx[:, :k] - xx[:, k:2 * k]) * ok[:, None]) ** 2, 2)).mean(1)
        return d1 - 0.5 * d2
    d = es(e) - es(x[ref])
    mm, lo, hi = EG.boot(d, st, RNG)
    out.append(f"energy score (u, v profile) {a[0]} - {ref}: {mm:+.3f} [{lo:+.3f}, {hi:+.3f}] ({mm / np.mean(es(x[ref])):+.2%})")
    print("\n".join(out))
    return okv >= 2 and lo <= 0, f"rank hist ok {okv}/3, ES CI lo {lo:+.3f}"


def rho_q(ee):
    """T (K) on H -> rho (kg m-3) by hydrostatic integration from p0 = 1013.25 hPa, and q = rho |V|^2 / 2 (Pa)."""
    T = ee["T"]; Tf = np.where(np.isfinite(T), T, np.nan)
    dz = np.diff(H); Tm = 0.5 * (Tf[..., 1:] + Tf[..., :-1])
    lnp = np.concatenate([np.zeros(T.shape[:-1] + (1,)), np.cumsum(-9.80665 * dz / (287.05 * Tm), -1)], -1)
    rho = 101325.0 * np.exp(lnp) / (287.05 * Tf)
    return rho, 0.5 * rho * (ee["u"] ** 2 + ee["v"] ** 2)


assert abs(rho_q({"T": np.full((1, 44), 288.15), "u": np.zeros((1, 44)), "v": np.zeros((1, 44))})[0][0, 0] - 1.2247) < 0.01


def x3(a, x, y, st, ref):
    j = (H >= 8000) & (H <= 14000); m = x[a[0]]["u"].shape[1]
    nom = 2 * (0.05 * (m - 1) + 1) / (m + 1)
    _, qy = rho_q(y); res = {}
    for k in (a[0], ref):
        _, qx = rho_q(x[k])
        qx_, qy_ = qx[..., j], qy[..., j]
        ql, qh = np.nanpercentile(qx_, 5, 1), np.nanpercentile(qx_, 95, 1); okc = np.isfinite(qy_) & np.isfinite(ql)
        miss = ((qy_ < ql) | (qy_ > qh))[okc].mean()
        res[k] = (miss, np.nanmean(EG.crps(qx_, qy_), 1))
        print(f"{k}: q 8-14 km 5-95 miss {miss:.3f} (nominal {nom:.3f}), mean q CRPS {np.nanmean(res[k][1]):.1f} Pa")
    mm, lo, hi = EG.boot(res[a[0]][1] - res[ref][1], st, RNG)
    print(f"q CRPS {a[0]} - {ref}: {mm:+.2f} [{lo:+.2f}, {hi:+.2f}] Pa ({mm / np.nanmean(res[ref][1]):+.2%})")
    return abs(res[a[0]][0] - nom) <= 0.03 and lo <= 0, f"q miss {res[a[0]][0]:.3f} vs {nom:.3f}, CRPS CI lo {lo:+.2f}"


def x5(a, x, y, st, ref, c=None, cl=None):
    e = x[a[0]]; yr = c.year.to_numpy()
    f = lambda d: np.concatenate([d[v] for v in V], -1)
    em, cm, yy = f({v: np.nanmean(e[v], 1) for v in V}), f({v: np.nanmean(cl[v], 1) for v in V}), f(y)
    cr = np.nanmean(np.concatenate([EG.crps(e[v], y[v]) / np.nanstd(y[v], 0) for v in V], -1), 1)   # case CRPS, per-level standardised
    fit = (yr == 2022) & np.isfinite(yy).all(1) & np.isfinite(cm).all(1)
    an = yy[fit] - cm[fit]
    from sklearn.covariance import LedoitWolf
    P = LedoitWolf().fit(an).precision_
    sc = np.nanstd(an, 0)
    d = em - cm; ok = (yr == 2023) & np.isfinite(d).all(1) & np.isfinite(cr)
    dm = np.sqrt(np.einsum("ni,ij,nj->n", d[ok], P, d[ok])); de = np.sqrt(((d[ok] / sc) ** 2).sum(1))
    r_m, r_e = stats.spearmanr(dm, cr[ok])[0], stats.spearmanr(de, cr[ok])[0]
    s_ok = st[ok]; us = np.unique(s_ok); bd = []
    for _ in range(500):
        pick = np.concatenate([np.where(s_ok == k)[0] for k in RNG.choice(us, len(us))])
        bd.append(stats.spearmanr(dm[pick], cr[ok][pick])[0] - stats.spearmanr(de[pick], cr[ok][pick])[0])
    lo, hi = np.percentile(bd, [2.5, 97.5])
    print(f"2023 n {ok.sum()}: Spearman(case CRPS, Mahalanobis) {r_m:+.3f}, (Euclidean, std-scaled) {r_e:+.3f}, diff CI [{lo:+.3f}, {hi:+.3f}]")
    return lo > 0, f"rho maha {r_m:+.3f} eucl {r_e:+.3f} diff CI lo {lo:+.3f}"


def x6(a, x, y, st, ref, c=None, cl=None):
    yr = c.year.to_numpy(); si = np.searchsorted(np.unique(st), st)
    halves = {"2022": yr == 2022, "2023": yr == 2023, "even st": si % 2 == 0, "odd st": si % 2 == 1}
    sa, sr = RE.scores(x[a[0]], y, np.ones(len(yr), bool)), RE.scores(x[ref], y, np.ones(len(yr), bool))
    win, kept = 0, 0
    for met in sa:
        d = sa[met] - sr[met]
        mm, lo, hi = EG.boot(d, st, RNG)
        if hi >= 0:
            continue
        win += 1; sig = [np.nanmean(d[h]) < 0 for h in halves.values()]; kept += all(sig)
        print(f"{met}: full {mm / np.nanmean(sr[met]):+.2%}; halves " + " ".join(f"{k} {np.nanmean(d[h]) / np.nanmean(sr[met][h]):+.2%}"
                                                                          for k, h in halves.items()))
    return win > 0 and kept >= 0.8 * win, f"{kept}/{win} full-DEV wins replicate in all 4 halves"


def psd(z):
    """(..., n) on a uniform grid -> one-sided power per wavenumber (linear detrend, Hann window)."""
    t = np.arange(z.shape[-1]); A = np.vstack([t, np.ones_like(t)]).T
    co = np.linalg.lstsq(A, z.reshape(-1, z.shape[-1]).T, rcond=None)[0]
    r = z - (A @ co).T.reshape(z.shape)
    return np.abs(np.fft.rfft(r * np.hanning(z.shape[-1]), axis=-1)) ** 2


def x7(a, x, y, st, ref):
    j = H >= 2000; assert np.allclose(np.diff(H[j]), 500)
    wl = 500.0 * j.sum() / np.arange(1, j.sum() // 2 + 1); ok_all = True
    for v in V:
        yy = y[v][:, j]; full = np.isfinite(yy).all(1) & np.isfinite(x[a[0]][v][:, :, j]).all((1, 2))
        py = psd(yy[full]).mean(0)[1:]; px = psd(x[a[0]][v][full][:, :, j]).mean((0, 1))[1:]
        db = 10 * np.log10(px / py); sel = wl <= 4000
        ok_all &= bool(np.all(np.abs(db[sel]) <= 3))
        print(f"{v}: n {full.sum()} member/truth PSD dB at " + " ".join(f"{w / 1000:.1f}km {d:+.1f}" for w, d in zip(wl, db) if w <= 8000))
    return ok_all, "all |dB| <= 3 at <= 4 km" if ok_all else "some wavelength <= 4 km outside +-3 dB"


TESTS = {"X1": x1, "X2": x2, "X3": x3, "X5": x5, "X6": x6, "X7": x7}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("tests", nargs="+", choices=sorted(TESTS))
    ap.add_argument("--arms", nargs=2, default=["gx22k_tfade3", "s2_gx19b_i17c"])
    a = ap.parse_args()
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy()
    assert dev.any() and not (c.year[dev] > 2023).any()
    c = c[dev].reset_index(drop=True); y = {v: y[v][dev] for v in V}; cl = {v: cl[v][dev] for v in V}   # 2024 rows dropped here
    x = {k: {v: RB.load_model(k, RB.pd.read_csv(RB.CASES))[v][dev] for v in V} for k in a.arms}
    st = c.station.to_numpy()
    for t in a.tests:
        print(f"\n### {t} arms {a.arms} (DEV 2022-23, n = {len(c)})")
        kw = {"c": c, "cl": cl} if t in ("X5", "X6") else {}
        ok, why = TESTS[t](a.arms, x, y, st, a.arms[1], **kw)
        print(f"{t} {'PASS' if ok else 'FAIL'}: {why}")
