"""V3-07 (2026-12-15): tau-DACI, delayed adaptive conformal sd scale for Mode F (Gibbs and Candes ACI with the outcome delay
tau = lead). Served full stack (s150 + T10e + GX1, as with station=) on the RK2 2023 DEV case-leads. Per variable x lead one
scale s: members -> mean + s (members - mean). Cases in valid-time order; a case's miss (share of heights outside the central
90 % member interval) is used only once its valid time <= the current issue time (valid - lead). log s += GAMMA (miss - 0.10),
GAMMA 0.05, s0 = 1 (set before). Nothing fitted offline; uses only past outcomes.
Rule (set before, V3_WORKPLAN; RH has no truth in the bench, so 3 of 3 instead of 3 of 4): cov90 closer to 0.90 in u, v and T
(pooled leads and heights) and fair CRPS not worse by > 0.5 % in any variable -> serve as opt-in.
  python -I scripts/global/v3_07_tau_daci.py ROOT"""
import os, sys
R = sys.argv[1]
sys.path[:0] = [os.path.join(R, "scripts", "global")]
import numpy as np
import pandas as pd
import mf_layer_port_check as P
SM, RB = P.SM, P.RB
H, V, nh = P.H, P.V, P.nh
GAMMA = float(os.environ.get("DACI_GAMMA", 0.05)); ALPHA = 0.10


def miss(x, y):
    """x (M, L), y (L,) -> share of finite heights outside the central 90 % member interval (nan if none)."""
    lo, hi = np.nanpercentile(x, 5, 0), np.nanpercentile(x, 95, 0)
    ok = np.isfinite(y) & np.isfinite(lo)
    return float(np.mean((y[ok] < lo[ok]) | (y[ok] > hi[ok]))) if ok.any() else np.nan


def daci(x, y, valid, lead_h, gamma=GAMMA):
    """x (n, M, L) members, y (n, L), valid (n,) datetime64, one lead -> scaled members and the scale used per case."""
    order = np.argsort(valid, kind="stable")
    issue = valid - np.timedelta64(int(lead_h), "h")
    out, used = x.copy(), np.ones(len(x))
    logs, seen = 0.0, np.zeros(len(x), bool)
    for k in order:
        new = (~seen) & (valid <= issue[k]) & np.isfinite(used)
        for j in np.flatnonzero(new):
            m = miss(out[j], y[j])          # out[j] already scaled with the s of its own issue time
            if np.isfinite(m):
                logs += gamma * (m - ALPHA)
        seen |= new
        s = np.exp(logs); used[k] = s
        mu = x[k].mean(0, keepdims=True)
        out[k] = mu + s * (x[k] - mu)
    return out, used


def selfcheck():
    r = np.random.default_rng(0); n, M, L = 200, 100, 5
    t = np.datetime64("2023-01-01T00") + np.arange(n) * np.timedelta64(24, "h")
    x = r.standard_normal((n, M, L)) * 0.5; y = r.standard_normal((n, L))     # over-confident by 2x
    o, s = daci(x, y, t, 24)
    late = np.mean([miss(o[k], y[k]) for k in range(100, n)])
    assert s[0] == 1 and s[-1] > 1.5 and abs(late - ALPHA) < 0.05, (s[-1], late)
    o2, s2 = daci(x, y, t, 24 * 400)                                             # delay longer than the record: never updates
    assert np.all(s2 == 1) and np.allclose(o2, x, atol=1e-12)
    print("selfcheck ok")


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    f2 = dict(np.load(P.K + "final_combo/mf_mf2r_rec_ens2.npz"))
    ii = f2["idx"].astype(int); lead = f2["lead"].astype(float); n = len(ii)
    assert set(c.year.to_numpy()[ii]) == {2023}   # DEV 2023 only (as v3_06_dk_router)
    valid = pd.to_datetime(c.time_utc.to_numpy()[ii]).to_numpy().astype("datetime64[h]")
    rep = np.load(P.K + "rk2/rep_sd_2016_2021_uvtrh.npz")["rep_sd"].reshape(-1)
    rb = np.load(P.K + "rk2/rep_bias_2016_2021_uvtrh.npz")["rep_bias"].reshape(-1)
    pz = np.load(P.K + "rk2/br10e_params.npz")
    tp = {"c": pz["A_Tonly_c"], "d": pz["A_Tonly_d"]}; s = SM.s150()
    z = np.random.default_rng(11).standard_normal((n, 100, f2["mu"].shape[1]))
    clm = {v: cl[v][ii] for v in V}; yy = {v: y[v][ii] for v in V}
    mu0, sd0 = f2["fc"] + f2["mu"] + rb[None], np.sqrt(f2["sd"] ** 2 + rep[None] ** 2)
    base = SM.build(mu0, sd0, z, lead, clm, SM.LAYERS, s, tp)
    adj = {v: base[v].copy() for v in V}
    for v in V:
        for L in (24, 120, 240):
            k = np.flatnonzero(lead == L)
            o, sc_ = daci(base[v][k], yy[v][k], valid[k], L)
            adj[v][k] = o
            print(f"  {v} {L:3d} h: final scale {sc_[np.argmax(valid[k])]:.3f}, range {sc_.min():.3f}-{sc_.max():.3f}")
    res, ok = {}, True
    print("\n== pooled leads and heights")
    for v in V:
        cov = {}
        for a, d in (("base", base), ("daci", adj)):
            lo, hi = np.nanpercentile(d[v], 5, 1), np.nanpercentile(d[v], 95, 1)
            g = np.isfinite(yy[v]) & np.isfinite(lo)
            cov[a] = float(np.mean((yy[v][g] >= lo[g]) & (yy[v][g] <= hi[g])))
        cb, ca = np.nanmean(P.fair_crps(base[v], yy[v])), np.nanmean(P.fair_crps(adj[v], yy[v]))
        dc = 100 * (ca / cb - 1)
        closer = abs(cov["daci"] - 0.9) < abs(cov["base"] - 0.9)
        ok &= closer and dc <= 0.5
        print(f"  {v}: cov90 base {cov['base']:.3f} -> daci {cov['daci']:.3f} ({'closer' if closer else 'not closer'}); CRPS {dc:+.2f} %")
    print(f"\nRULE {'PASS: serve tau-DACI as opt-in' if ok else 'FAIL'} (gamma {GAMMA:g})")


if __name__ == "__main__":
    main()
