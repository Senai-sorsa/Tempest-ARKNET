"""0ot (2026-12-15): Mode F layer port check on the RK2 2023 DEV case-leads (234 = 78 cases x 24 / 120 / 240 h). Read-only, CPU.
1. Parity: tempest.output.global_forecast.apply_layers + gx1_router (the served code) == data/kit/rebuild/stack_modef.build
   (the evaluated code) on the same means, sds, normals and station launches, for the full stack and s150 + T10e only.
2. Scores (fair CRPS % vs V2base = modeF_v2_rep as served since 0os; 400 case-lead bootstraps, as cmp_modef):
   V2L  = V2base + s150 + T10e (what a layer bundle serves without a station: GX1 off)
   V2   = V2base + s150 + T10e + GX1 (with the station's balloons)
Rule (set before the run): V2L is served by default if no lead x var x band cell (0-1 / 1-5 / 5-12 / 12-18 km, u v T,
24 / 120 / 240 h) is worse with CI > 0 and the all-lead all-band mean is <= 0 in u, v and T. GX1 stays opt-in
(sample(clim=...)) either way: it needs a station. Nothing fitted; 2023 only.
  python -I scripts/global/mf_layer_port_check.py ROOT"""
import os, sys
R = sys.argv[1]; os.chdir(R)
sys.path[:0] = [R, os.path.join(R, "scripts", "global"), os.path.join(R, "data", "kit", "rebuild")]
import types
import numpy as np
if "br10_rev" not in sys.modules:   # stack_modef imports br10_rev.events (REV scores) from a scratchpad that no longer exists; unused here
    try:
        import br10_rev  # noqa: F401
    except ModuleNotFoundError:
        sys.modules["br10_rev"] = types.SimpleNamespace(events=None)
import stack_modef as SM
import rebuild_bench as RB
from tempest.output import global_forecast as G
K = "data/kit/rebuild/"; H = SM.H; V = SM.V; nh = len(H)
BANDS = {**SM.BANDS, "all": (0, 18001)}


def fair_crps(x, y):
    m = x.shape[1]
    a = np.mean(np.abs(x - y[:, None]), 1)
    xs = np.sort(x, 1); k = np.arange(1, m + 1)[None, :, None]
    out = a - np.sum((2 * k - m - 1) * xs, 1) / (m * (m - 1))
    return np.where(np.isfinite(y) & np.isfinite(x).all(1), out, np.nan)


def served(mu0, sd0, z, lead, clm, s, tp, gx):
    """the served path per case-lead: apply_layers, then gx1_router per variable (as GlobalForecast.sample)."""
    out = {v: np.empty((len(mu0), z.shape[1], nh)) for v in V}
    for i in range(len(mu0)):
        x = G.apply_layers(mu0[i], sd0[i], z[i], s, (tp["c"], tp["d"]))
        w = float(G.gx1_weight(lead[i], 8, 14))
        for v in V:
            sl = slice(SM.PROFILE.index(v) * nh, (SM.PROFILE.index(v) + 1) * nh)
            out[v][i] = G.gx1_router(x[None, :, sl], clm[v][i][None], w)[0] if gx and w > 0 else x[:, sl]
    return out


def main():
    c, y, _, cl = RB.load()
    f2 = dict(np.load(K + "final_combo/mf_mf2r_rec_ens2.npz"))
    ii = f2["idx"].astype(int); lead = f2["lead"].astype(float); n = len(ii)
    assert set(c.year.to_numpy()[ii]) == {2023}
    rep = np.load(K + "rk2/rep_sd_2016_2021_uvtrh.npz")["rep_sd"].reshape(-1)
    rb = np.load(K + "rk2/rep_bias_2016_2021_uvtrh.npz")["rep_bias"].reshape(-1)
    pz = np.load(K + "rk2/br10e_params.npz"); assert np.allclose(pz["heights"], H)
    tp = {"c": pz["A_Tonly_c"], "d": pz["A_Tonly_d"]}; s = SM.s150()
    z = np.random.default_rng(11).standard_normal((n, 100, f2["mu"].shape[1]))
    clm = {v: cl[v][ii] for v in V}; yy = {v: y[v][ii] for v in V}
    mu0, sd0 = f2["fc"] + f2["mu"] + rb[None], np.sqrt(f2["sd"] ** 2 + rep[None] ** 2)
    arms = {"V2base": SM.build(mu0, sd0, z, lead, clm, (), s, tp), "V2L": SM.build(mu0, sd0, z, lead, clm, ("s150", "T10e"), s, tp),
            "V2": SM.build(mu0, sd0, z, lead, clm, SM.LAYERS, s, tp)}
    for name, gx in (("V2L", False), ("V2", True)):
        p = served(mu0, sd0, z, lead, clm, s, tp, gx)
        d = max(float(np.nanmax(np.abs(p[v] - arms[name][v]))) for v in V)
        print(f"parity served vs stack_modef.build, {name}: max |diff| {d:.2e}")
        assert d < 1e-9, name
    sc = {a: {v: fair_crps(d[v], yy[v]) for v in V} for a, d in arms.items()}
    boot = [np.random.default_rng(5 + j).integers(0, n, n) for j in range(400)]
    worse, means = [], {}

    def ratio(a, sel, v, bn):
        k = (H >= BANDS[bn][0]) & (H < BANDS[bn][1])
        ok = sel & np.all([np.isfinite(sc[x][v][:, k]).any(1) for x in arms], 0)
        p, q = np.nanmean(sc[a][v][:, k], 1), np.nanmean(sc["V2base"][v][:, k], 1)
        est = 100 * (p[ok].mean() / q[ok].mean() - 1)
        lo, hi = np.percentile([100 * (p[j][ok[j]].mean() / q[j][ok[j]].mean() - 1) for j in boot], [2.5, 97.5])
        return est, lo, hi

    print("\n== fair CRPS % vs V2base (* CI < 0, ! CI > 0)")
    for L in (None, 24, 120, 240):
        sel = np.ones(n, bool) if L is None else lead == L
        print(f"-- lead {'all' if L is None else f'{L} h'} (n {sel.sum()})")
        for a in ("V2L", "V2"):
            row = []
            for v in V:
                for bn in BANDS:
                    e, lo, hi = ratio(a, sel, v, bn)
                    row.append(f"{v}{bn} {e:+.1f}{'*' if hi < 0 else '!' if lo > 0 else ''}")
                    if a == "V2L" and L is not None and bn != "all" and lo > 0:
                        worse.append((L, v, bn, round(e, 1)))
                    if L is None and bn == "all":
                        means[(a, v)] = e
            print(f"  {a:5s} " + "  ".join(row))
    ok = not worse and all(means[("V2L", v)] <= 0 for v in V)
    mm = " / ".join(f"{means[('V2L', v)]:+.2f}" for v in V)
    print(f"\nV2L cells worse with CI > 0: {worse or 'none'}; all-lead means u/v/T {mm}; "
          f"RULE {'PASS: serve s150 + T10e by default' if ok else 'FAIL'}")


if __name__ == "__main__":
    main()
