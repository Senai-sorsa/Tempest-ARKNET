"""0ny (2026-12-12, block D "-mix" in the full stack; FINAL_VARIANT_TEST_PLAN §4): the D5 3-arm mix (0nu weights, fit on 2021)
judged inside the final stack, which the 0nu test (raw Mode F on ERA5 rows) did not do. stack_modef.py runs Gaussians, so the mix
enters as its moment-matched Gaussian per column: mu = sum w_k mu_k, sd^2 = sum w_k (sd_k^2 + mu_k^2) - mu^2 (the runtime samples the
mixture itself; the moments are what s150 / T10e / GX1 / rep act on). Arms on the RK2 2023 DEV case-leads, GFS inputs as fc_mf_net.py:
P / S = the stored mf_mf2r_rec_s0 / s1 npz, Q = mf2q_clim_s0 run here with the clim prior (clim_1deg_le2020, years <= 2020).
Rule (set before): stack_modef with MF_NPZ = this vs MF_NPZ_REF = mf_mf2r_rec_ens2.npz has 0 cells worse with CI > 0 on the
"net swap: full vs ref_full" line -> PASS = the mix stays on in the final model on top of the stack layers; better cells are info.
FAIL -> the mix ships for raw-sample use only or is dropped (decide from which cells lose).
Self-check (every run): weights (0.5, 0.5, 0) reproduce mf_mf2r_rec_ens2.npz (the 0nt moment match), and (1, 0, 0) gives P.
0ny-b: a weights file with w (L, V, bands, K) + lead_lo / lead_hi (mf2q_mix3L.py) picks the weights per row by its lead band
(variant 2, after the lead-shared weights failed on 24 h u12-18); the 3-D form runs as before.
  python -E mf_mix_mm.py ROOT <weights.npz> <out.npz>      (out must not exist)"""
import os, sys
R = sys.argv[1]; os.chdir(R); sys.path.insert(0, R)
import numpy as np, pandas as pd, torch
from tempest.forecast import modeF_global as mf
from tempest.geo import clim_global as cg
from tempest.geo.statics import statics
from tempest.profiles.to_heights import HEIGHTS, PROFILE
K = "data/kit/rebuild/"; F = K + "final_combo/"
H = np.asarray(HEIGHTS)
BANDS = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}   # as mf2q_mix3.py


def w_cols(wvb):
    """(V, bands, K) var x band simplex weights -> (K, D) per profile column (column = var * NH + height)."""
    w = np.zeros((wvb.shape[-1], len(PROFILE) * len(H)))
    for vi in range(len(PROFILE)):
        for bi, (lo, hi) in enumerate(BANDS.values()):
            w[:, vi * len(H) + np.where((H >= lo) & (H < hi))[0]] = wvb[vi, bi][:, None]
    assert np.allclose(w.sum(0), 1)
    return w


def mm(arms, w):
    """Moment-matched Gaussian of the per-column mixture: arms [(mu, sd) (n, D)], w (K, D)."""
    mu = sum(wk * m for wk, (m, _) in zip(w, arms))
    return mu, np.sqrt(np.maximum(sum(wk * (s ** 2 + m ** 2) for wk, (m, s) in zip(w, arms)) - mu ** 2, 0))


def main(wpath, out):
    assert not os.path.exists(out), f"{out} exists (never overwritten)"
    P, S, E = (np.load(F + f"mf_mf2r_rec_{t}.npz") for t in ("s0", "s1", "ens2"))
    for k in ("idx", "lead", "fc"):
        assert np.array_equal(P[k], S[k]) and np.array_equal(P[k], E[k]), k
    D = P["mu"].shape[1]
    m2, s2 = mm([(P["mu"], P["sd"]), (S["mu"], S["sd"])], np.full((2, D), 0.5))
    e = max(np.abs(m2 - E["mu"]).max(), np.abs(s2 - E["sd"]).max())
    m1, s1 = mm([(P["mu"], P["sd"]), (S["mu"], S["sd"])], np.stack([np.ones(D), np.zeros(D)]))
    print(f"selfcheck: (0.5, 0.5) vs rec_ens2 max |d| {e:.2e}; (1, 0) vs P {np.abs(s1 - P['sd']).max():.2e}")
    assert e < 1e-4 and np.allclose(m1, P["mu"]) and np.allclose(s1, P["sd"], atol=1e-6)
    z = np.load(wpath); assert int(z["fit_year"]) <= 2021
    if z["w"].ndim == 3:
        w = w_cols(z["w"])
    else:   # 0ny-b: lead-resolved, (K, n, D) per row
        lb = [np.flatnonzero((z["lead_lo"] <= h) & (h <= z["lead_hi"])) for h in P["lead"]]
        assert all(len(b) == 1 for b in lb), "a lead outside / in two lead bands"
        wl = np.stack([w_cols(x) for x in z["w"]]); w = np.moveaxis(wl[np.array([b[0] for b in lb])], 1, 0)
        print("lead bands used:", {int(h): int(b[0]) for h, b in zip(P["lead"], lb)})
    assert str(z["arms"][0]).endswith("mf2r_rec_s0.pt") and str(z["arms"][1]).endswith("mf2r_rec_s1.pt"), z["arms"]
    ck = torch.load(str(z["arms"][2]), map_location="cpu", weights_only=False); assert ck.get("clim")
    ck = {k: v for k, v in ck.items() if k not in ("rep_sd", "inflate")}   # stack_modef adds rep_sd itself (as fc_mf_net.py)
    clim = cg.load("models/global/clim_1deg_le2020.npz"); mf._clim_years_ok(clim)
    c = pd.read_csv(K + "dev_cases.csv"); ii = P["idx"].astype(int); assert (c.year.to_numpy()[ii] == 2023).all()
    lat, lon = c.lat.to_numpy()[ii], c.lon.to_numpy()[ii]; fc = P["fc"].astype(np.float32)
    s = dict(fc=fc, fc_lag=fc.copy(), has_lag=np.zeros(len(ii), bool), lat=lat, lon=lon, oro=statics(lat, lon)["oro_m"].astype(float),
             valid=pd.to_datetime(c.time_utc.to_numpy()[ii]).to_numpy().astype("datetime64[h]"), lead_h=P["lead"].astype(float))
    X = mf.lag_inputs(s, False, clim, ())
    o = [mf.predict(ck, X[i:i + 50_000]) for i in range(0, len(X), 50_000)]
    qm, qs = np.concatenate([a[0] for a in o]).astype(np.float32), np.concatenate([a[1] for a in o]).astype(np.float32)
    mu, sd = mm([(P["mu"], P["sd"]), (S["mu"], S["sd"]), (qm, qs)], w)
    assert np.isfinite(mu).all() and (sd > 0).all()
    print(f"Q arm: mean |mu_Q - mu_ens2| {np.abs(qm - E['mu']).mean():.3f}, sd ratio mix / ens2 {np.median(sd / E['sd']):.3f}")
    np.savez(out + ".tmp.npz", idx=P["idx"], lead=P["lead"], fc=P["fc"], mu=mu.astype(np.float32), sd=sd.astype(np.float32),
             ckpt=np.array(f"mix_mm {wpath}"))
    os.replace(out + ".tmp.npz", out); print(f"wrote {out} (n {len(ii)})")


if __name__ == "__main__":
    main(sys.argv[2], sys.argv[3])
